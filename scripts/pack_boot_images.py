#!/usr/bin/env python3
"""Repack v14 (or any) macOS 27.3 16K boot_b and dual-boot boot_a images.

Safely updates ESP FAT payloads, encodes the UNXNFAT1 ramdisk using UniXNU's
ramdisk codec, builds the Android v0 single-system boot_b from a known-good
reference header, and builds the Android v4 + KShimC4 + 392-byte KPMF dual-boot
boot_a (preserving the dual-boot menu trailer and updating the KPMF ramdisk-size
field at +0x108).

Usage example:
  python3 scripts/pack_boot_images.py \
    --unixnu /path/to/UniXNU \
    --uefi /path/to/uefi-sheng/Mu_Basecore \
    --base-fat r2-fat.img \
    --toml configs/unixnu-v14-16k.toml \
    --adt kernel.macho.adt \
    --kernel kernel.macho \
    --hmac-json kernel.macho.crypto-hmac.json \
    --gpuaddon kernel.macho.gpuaddon \
    --trustcache kernel.macho.trustcache \
    --boot-ref boot_b-r2.img \
    --dualboot-ref boot_a-r2.img \
    --out-boot-b sheng-huanmeng-16g-455g-v14.img \
    --out-boot-a boot_a-dualboot-huanmeng-16g-455g-v14.img
"""
import argparse
import hashlib
import os
import shutil
import struct
import sys
import tempfile
from pathlib import Path

PAGE = 4096
KPMF_LEN = 392
KPMF_RD_SIZE_OFF = 0x108


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_boot_b(ref_bytes: bytes, rd_bytes: bytes) -> bytes:
    magic, ksz, kaddr, old_rsz, raddr, ssz, saddr, taddr, psz, hver = struct.unpack("<8s9I", ref_bytes[:44])
    if magic != b"ANDROID!" or psz != PAGE:
        raise SystemExit(f"Unexpected boot_b reference header: magic={magic!r} psz={psz}")
    k_pages = (ksz + psz - 1) // psz
    rd_off = (1 + k_pages) * psz
    if ref_bytes[rd_off:rd_off + 8] != b"UNXNFAT1":
        raise SystemExit(f"boot_b reference has no UNXNFAT1 at 0x{rd_off:x}")
    hdr = bytearray(ref_bytes[:rd_off])
    struct.pack_into("<I", hdr, 16, len(rd_bytes))
    pad = (-len(rd_bytes)) % psz
    return bytes(hdr) + rd_bytes + (b"\x00" * pad)


def build_dualboot_boot_a(ref_bytes: bytes, rd_bytes: bytes) -> bytes:
    if b"kShimC4" not in ref_bytes:
        raise SystemExit("dualboot reference is missing kShimC4 marker")
    rd_off = ref_bytes.find(b"UNXNFAT1")
    if rd_off < PAGE:
        raise SystemExit("dualboot reference is missing UNXNFAT1")
    # Confirm the previous ramdisk length from the KPMF trailer at rd_off?
    # Find KPMF whose +0x108 equals (kpmf_off - rd_off), where kpmf_off = pos - 4096 from file offset:
    # In the Android v4 header used by KShimC4, KPMF sits immediately after the UNXNFAT1 ramdisk,
    # and the header field at 0x1020 holds the file offset of KPMF (kpmf_off = (rd_off - 4096) + rd_len).
    ref_kpmf_off = struct.unpack_from("<Q", ref_bytes, 0x1020)[0]
    ref_end = PAGE + ref_kpmf_off
    if ref_bytes[ref_end:ref_end + 4] != b"KPMF":
        raise SystemExit(f"Expected KPMF at 0x{ref_end:x} (from header 0x1020=0x{ref_kpmf_off:x})")
    ref_rd_len = struct.unpack_from("<Q", ref_bytes, ref_end + KPMF_RD_SIZE_OFF)[0]
    if rd_off + ref_rd_len != ref_end:
        raise SystemExit(f"dualboot reference KPMF length mismatch: rd_off={rd_off}+rd_len={ref_rd_len} != end={ref_end}")

    prefix = bytearray(ref_bytes[:rd_off])
    trailer = bytearray(ref_bytes[ref_end:ref_end + KPMF_LEN])

    kpmf_off = (rd_off - PAGE) + len(rd_bytes)
    new_ksz = kpmf_off + KPMF_LEN
    struct.pack_into("<I", prefix, 0x8, new_ksz)
    struct.pack_into("<Q", prefix, 0x1010, new_ksz)
    struct.pack_into("<Q", prefix, 0x1020, kpmf_off)
    struct.pack_into("<Q", trailer, KPMF_RD_SIZE_OFF, len(rd_bytes))

    body = bytes(prefix) + rd_bytes + bytes(trailer)
    pad = (-len(body)) % PAGE
    return body + (b"\x00" * pad)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--unixnu", type=Path, required=True, help="Path to UniXNU checkout (for scripts/unixnu/ramdisk.py)")
    ap.add_argument("--uefi", type=Path, required=True, help="Path to Mu_Basecore checkout (for TianoCompress)")
    ap.add_argument("--base-fat", type=Path, required=True, help="Existing FAT image (e.g. v13-r2 FAT)")
    ap.add_argument("--toml", type=Path, required=True, help="unixnu.toml to copy into ::/EFI/UniXNU/unixnu.toml")
    ap.add_argument("--adt", type=Path, required=True, help="Patched kernel.macho.adt")
    ap.add_argument("--kernel", type=Path, required=True, help="VROOT-patched & sealed kernel.macho")
    ap.add_argument("--hmac-json", type=Path, required=True, help="kernel.macho.crypto-hmac.json")
    ap.add_argument("--gpuaddon", type=Path, required=True, help="kernel.macho.gpuaddon (NGPUADD2)")
    ap.add_argument("--trustcache", type=Path, required=True, help="kernel.macho.trustcache")
    ap.add_argument("--boot-ref", type=Path, required=True, help="Reference single-system boot_b image")
    ap.add_argument("--dualboot-ref", type=Path, required=True, help="Reference dual-boot boot_a image (with KPMF trailer)")
    ap.add_argument("--out-boot-b", type=Path, required=True, help="Output boot_b image")
    ap.add_argument("--out-boot-a", type=Path, required=True, help="Output boot_a dual-boot image")
    ap.add_argument("--keep-fat", type=Path, default=None, help="Optional path to save the updated FAT image before encoding")
    args = ap.parse_args()

    sys.path.insert(0, str(args.unixnu / "scripts"))
    from unixnu import ramdisk as ramdisk_codec  # noqa: E402

    env = os.environ.copy()
    for p in ("/Users/answers/.local/sheng-tools/bin", "/Users/answers/.local/bin", "/opt/homebrew/bin", "/usr/local/bin"):
        if os.path.isdir(p) and p not in env.get("PATH", "").split(":"):
            env["PATH"] = p + ":" + env.get("PATH", "")
    mcopy = shutil.which("mcopy", path=env["PATH"])
    if not mcopy:
        raise SystemExit("mcopy (mtools) not found in PATH")

    with tempfile.TemporaryDirectory(prefix="pack-boot-16k-") as td:
        work = Path(td)
        fat = work / "fat.img"
        shutil.copy2(args.base_fat, fat)
        updates = [
            (args.toml, "::/EFI/UniXNU/unixnu.toml"),
            (args.adt, "::/EFI/UniXNU/Payloads/kernel.macho.adt"),
            (args.kernel, "::/EFI/UniXNU/Payloads/kernel.macho"),
            (args.hmac_json, "::/EFI/UniXNU/Payloads/kernel.macho.crypto-hmac.json"),
            (args.gpuaddon, "::/EFI/UniXNU/Payloads/kernel.macho.gpuaddon"),
            (args.trustcache, "::/EFI/UniXNU/Payloads/kernel.macho.trustcache"),
        ]
        for src, dst in updates:
            if not src.is_file():
                raise SystemExit(f"Missing payload: {src}")
            subprocess_run = [mcopy, "-o", "-i", str(fat), str(src), dst]
            ret = os.spawnve(os.P_WAIT, mcopy, subprocess_run, env)
            if ret != 0:
                raise SystemExit(f"mcopy failed ({ret}) for {src} -> {dst}")

        if args.keep_fat is not None:
            shutil.copy2(fat, args.keep_fat)

        rd_path = work / "ramdisk.unxnfat1"
        ramdisk_codec.encode(fat, rd_path, args.uefi, args.unixnu)
        rd_bytes = rd_path.read_bytes()
        if rd_bytes[:8] != b"UNXNFAT1":
            raise SystemExit("Encoded ramdisk is not UNXNFAT1")

    boot_b = build_boot_b(args.boot_ref.read_bytes(), rd_bytes)
    boot_a = build_dualboot_boot_a(args.dualboot_ref.read_bytes(), rd_bytes)

    args.out_boot_b.parent.mkdir(parents=True, exist_ok=True)
    args.out_boot_a.parent.mkdir(parents=True, exist_ok=True)
    args.out_boot_b.write_bytes(boot_b)
    args.out_boot_a.write_bytes(boot_a)

    print(f"[OK] ramdisk UNXNFAT1: {len(rd_bytes)} bytes")
    print(f"[OK] boot_b: {args.out_boot_b} ({len(boot_b)} bytes) sha256={sha256_bytes(boot_b)}")
    print(f"[OK] boot_a: {args.out_boot_a} ({len(boot_a)} bytes) sha256={sha256_bytes(boot_a)}")


if __name__ == "__main__":
    main()
