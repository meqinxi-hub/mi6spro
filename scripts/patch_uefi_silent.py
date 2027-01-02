#!/usr/bin/env python3
"""Patch UEFI kernel FD for completely silent, zero-delay seamless dual-boot handoff.

Applies 6 surgical binary patches to the UEFI FD (keeping the 16GB RAM patch,
16K Apple-Logo DarwinBoot, and all hardware drivers intact) and validates both
inner and outer Firmware Volumes recursively with EDK2 VolInfo:
  1. Sec ClearFrameBuffer ZeroMem -> NOP (preserves kShimC4 framebuffer image)
  2. All 46 FrameBufferSerialPortLib::SerialPortWrite loops (1 Sec + 45 DXE) -> skip
     (eliminates left-edge white debug scroll and SetupKeypad console output)
  3. UniXNUMenuSelect -> immediate return Config->DefaultIndex (skips UniXNU 0.1.0 menu)
  4. BootLogo.bmp FFS GUID disabled (skips [Si] Project Silicium splash logo)
  5. GraphicsConsoleDxe::OutputString & ClearScreen -> mov x0, #0; ret
     (eliminates centered DARWINBOOT summary text box and screen clear)
  6. BdsDxe::BdsWait TimeoutRemain (PcdPlatformBootTimeOut=3) -> 0
     (eliminates 3.0s dead BDS wait and "[Volume Up] Boot Manager" text)
"""

import argparse
import gzip
import os
import struct
import subprocess
import tempfile
from pathlib import Path


def ffs_header_checksum(hdr24: bytes) -> int:
    b = bytearray(hdr24)
    b[16] = 0
    b[17] = 0
    b[23] = 0
    return (0x100 - (sum(b) & 0xFF)) & 0xFF


def silence_serial_loops(buf: bytearray, start: int, end: int) -> int:
    sig = bytes.fromhex("8b164038cc0640b97ff901718499413a")
    p = start
    cnt = 0
    while True:
        p = buf.find(sig, p, end)
        if p < 0:
            break
        prev = struct.unpack_from("<I", buf, p - 4)[0]
        assert (prev & 0xFF00001F) == 0x54000000, f"Expected b.eq at 0x{p - 4:x}, got 0x{prev:08x}"
        imm19 = (prev >> 5) & 0x7FFFF
        if imm19 & 0x40000:
            imm19 -= 0x80000
        struct.pack_into("<I", buf, p - 4, 0x14000000 | (imm19 & 0x03FFFFFF))
        cnt += 1
        p += 4
    return cnt


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--in", dest="inp", type=Path, required=True, help="Input v12-uefi-kernel-16k.bin")
    ap.add_argument("--out", type=Path, required=True, help="Output silent UEFI kernel binary")
    ap.add_argument("--edk2-bin", type=Path, required=True, help="Path to Mu_Basecore/BaseTools/Source/C/bin")
    args = ap.parse_args()

    raw = args.inp.read_bytes()
    dtb_off = raw.find(b"\xd0\x0d\xfe\xed")
    assert dtb_off > 0, "Appended DTB not found"
    fd = bytearray(gzip.decompress(raw[:dtb_off]))
    dtb_part = raw[dtb_off:]

    # Verify 16GB RAM patch intact
    assert struct.unpack_from("<I", fd, 0x2650)[0] == 0x1400000F, "Missing 16GB RAM patch at 0x2650"

    # 1. NOP Sec ClearFrameBuffer ZeroMem
    sec_zeromem_off = 0xC0 + 0x160C
    assert struct.unpack_from("<I", fd, sec_zeromem_off)[0] == 0x94000E55
    struct.pack_into("<I", fd, sec_zeromem_off, 0xD503201F)

    # 2a. Silence FrameBufferSerialPortLib in Sec
    assert silence_serial_loops(fd, 0, 0x140C0) == 1

    outer_ffs_off = 0x140C0
    outer_hdr = bytes(fd[outer_ffs_off : outer_ffs_off + 24])
    sec_off = outer_ffs_off + 24
    sec_size = int.from_bytes(fd[sec_off : sec_off + 3], "little")
    guid_sec_hdr = bytes(fd[sec_off : sec_off + 24])
    lzma_blob = bytes(fd[sec_off + 0x18 : sec_off + sec_size])

    with tempfile.TemporaryDirectory() as tmp:
        in_lzma = Path(tmp) / "in.lzma"
        inner_bin = Path(tmp) / "inner.bin"
        in_lzma.write_bytes(lzma_blob)
        subprocess.run([str(args.edk2_bin / "LzmaCompress"), "-d", "-o", str(inner_bin), str(in_lzma)], check=True)
        inner = bytearray(inner_bin.read_bytes())

        # 2b. Silence all 45 FrameBufferSerialPortLib copies in inner DXE FV
        assert silence_serial_loops(inner, 0, len(inner)) == 45

        # 3. UniXNUMenuSelect immediate return Config->DefaultIndex
        uni_menu_off = 0x37C940 + 0xA394
        assert struct.unpack_from("<II", inner, uni_menu_off) == (0xA9BA53F3, 0xA9015BF5)
        struct.pack_into("<II", inner, uni_menu_off, 0xF9400420, 0xD65F03C0)

        # 4. Disable [Si] Project Silicium BootLogo.bmp FFS GUID
        logo_ffs_off = 8 + 0x4F0438
        assert inner[logo_ffs_off] == 0x99 and inner[logo_ffs_off + 1] == 0x8B
        inner[logo_ffs_off] = 0x98
        inner[logo_ffs_off + 16] = ffs_header_checksum(bytes(inner[logo_ffs_off : logo_ffs_off + 24]))

        # 5. GraphicsConsoleDxe::OutputString & ClearScreen -> mov x0, #0; ret
        gcon_pe = 0x33F6D4
        for foff in (0x8F0, 0x13EC):
            pos = gcon_pe + foff
            struct.pack_into("<II", inner, pos, 0xD2800000, 0xD65F03C0)

        # 6. BdsDxe::BdsWait TimeoutRemain (PcdPlatformBootTimeOut=3) -> 0 (shaves 3.0s dead wait)
        # BdsDxe PE32 at inner+0x2BA8DC, .text va=0x1000 raw=0x400, mov w23, #0x3 at va=0x702c (raw=0x642c)
        bds_wait_off = 0x2BA8DC + 0x642C
        assert struct.unpack_from("<I", inner, bds_wait_off)[0] == 0x52800077, (
            f"Unexpected BdsWait opcode at 0x{bds_wait_off:x}: 0x{struct.unpack_from('<I', inner, bds_wait_off)[0]:08x}"
        )
        struct.pack_into("<I", inner, bds_wait_off, 0x52800017)  # mov w23, #0x0

        inner_new = Path(tmp) / "inner_new.bin"
        out_lzma = Path(tmp) / "out.lzma"
        inner_new.write_bytes(inner)
        subprocess.run([str(args.edk2_bin / "LzmaCompress"), "-e", "-o", str(out_lzma), str(inner_new)], check=True)
        new_lzma = out_lzma.read_bytes()

        new_sec_size = 24 + len(new_lzma)
        new_guid_hdr = bytearray(guid_sec_hdr)
        new_guid_hdr[0:3] = new_sec_size.to_bytes(3, "little")
        new_outer_body = bytes(new_guid_hdr) + new_lzma
        new_outer_size = 24 + len(new_outer_body)
        outer_fv_end = 0xC0 + 0x300000
        assert outer_ffs_off + ((new_outer_size + 7) & ~7) <= outer_fv_end

        new_outer_hdr = bytearray(outer_hdr)
        new_outer_hdr[20:23] = new_outer_size.to_bytes(3, "little")
        new_outer_hdr[16] = ffs_header_checksum(bytes(new_outer_hdr))
        new_outer_ffs = bytes(new_outer_hdr) + new_outer_body

        fd[outer_ffs_off:outer_fv_end] = b"\xFF" * (outer_fv_end - outer_ffs_off)
        fd[outer_ffs_off : outer_ffs_off + len(new_outer_ffs)] = new_outer_ffs

        outer_fv = Path(tmp) / "outer.fv"
        outer_fv.write_bytes(fd[0xC0:outer_fv_end])
        gst = Path(tmp) / "GuidedSectionTools.txt"
        gst.write_text(f"ee4e5898-3914-4259-9d6e-dc7bd79403cf LZMA {args.edk2_bin / 'LzmaCompress'}\n")
        vi = subprocess.run(
            [str(args.edk2_bin / "VolInfo"), "--tooldef", str(gst), str(outer_fv)],
            capture_output=True, text=True, check=True,
        )
        assert "DarwinBoot" in vi.stdout and "GraphicsConsoleDxe" in vi.stdout and "ERROR" not in vi.stdout.upper()

    out_gz = gzip.compress(bytes(fd), compresslevel=9, mtime=0)
    args.out.write_bytes(out_gz + dtb_part)
    print(f"PASS: wrote silent UEFI kernel {args.out} ({len(out_gz) + len(dtb_part):,} B)")


if __name__ == "__main__":
    main()
