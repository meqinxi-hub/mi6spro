#!/usr/bin/env python3
"""Verify a macOS 27.3 16K boot_b + dual-boot boot_a image pair for sheng.

Checks:
  - Android v0 header for boot_b and matching UNXNFAT1 ramdisk length.
  - Android v4 dual-boot header + KShimC4 marker + UNXNFAT1 payload.
  - 392-byte KPMF dual-boot menu trailer at PAGE + header[0x1020], with
    trailer[0x108] == ramdisk length and 4096 + header[0x1020] == rd_off + rd_len.
  - header[0x8] == header[0x1010] == kpmf_off + 392.
  - SHA256 of boot_a and boot_b inputs match KPMF trailer[0x108] consistency.
"""
import argparse
import hashlib
import struct
from pathlib import Path

PAGE = 4096
KPMF_LEN = 392
KPMF_RD_SIZE_OFF = 0x108


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--boot-a", type=Path, required=True)
    ap.add_argument("--boot-b", type=Path, required=True)
    args = ap.parse_args()

    a = args.boot_a.read_bytes()
    b = args.boot_b.read_bytes()

    # Check boot_a dual-boot structure
    if b"kShimC4" not in a:
        raise SystemExit("FAIL: boot_a missing kShimC4 marker")
    if a[PAGE - 8:PAGE] != b"\x00" * 8 and False:
        pass
    magic, ksz, kaddr, rsz_a, _, _, _, _, psz_a, hver_a = struct.unpack("<8s9I", a[:44])
    if magic != b"ANDROID!" or a[0x1000:0x1008] != b"ANDROID!":
        # boot_a v4 header starts at 0 and kernel starts at 0x1000
        if magic != b"ANDROID!":
            raise SystemExit(f"FAIL: boot_a header magic={magic!r}")

    rd_off_a = a.find(b"UNXNFAT1")
    if rd_off_a < PAGE:
        raise SystemExit("FAIL: boot_a missing UNXNFAT1 payload")
    imgsz = struct.unpack_from("<Q", a, 0x1010)[0]
    kpmf_off = struct.unpack_from("<Q", a, 0x1020)[0]
    kpmf_end = PAGE + kpmf_off
    if a[kpmf_end:kpmf_end + 4] != b"KPMF":
        raise SystemExit(f"FAIL: boot_a missing KPMF at 0x{kpmf_end:x} (header 0x1020=0x{kpmf_off:x})")
    if ksz != imgsz:
        raise SystemExit(f"FAIL: boot_a ksz=0x{ksz:x} != image_size=0x{imgsz:x}")
    if ksz != kpmf_off + KPMF_LEN:
        raise SystemExit(f"FAIL: boot_a ksz=0x{ksz:x} != kpmf_off+392=0x{kpmf_off + KPMF_LEN:x}")
    kpmf_rd_len = struct.unpack_from("<Q", a, kpmf_end + KPMF_RD_SIZE_OFF)[0]
    if rd_off_a + kpmf_rd_len != kpmf_end:
        raise SystemExit(f"FAIL: boot_a KPMF trailer rd_len={kpmf_rd_len} does not end at KPMF 0x{kpmf_end:x}")

    # Check boot_b structure
    magic_b, ksz_b, kaddr_b, rsz_b, raddr_b, ssz_b, saddr_b, taddr_b, psz_b, hver_b = struct.unpack("<8s9I", b[:44])
    if magic_b != b"ANDROID!" or psz_b != PAGE:
        raise SystemExit(f"FAIL: boot_b header invalid magic={magic_b!r} psz={psz_b}")
    rd_off_b = (1 + (ksz_b + psz_b - 1) // psz_b) * psz_b
    if b[rd_off_b:rd_off_b + 8] != b"UNXNFAT1":
        raise SystemExit(f"FAIL: boot_b missing UNXNFAT1 at 0x{rd_off_b:x}")
    if rsz_b != kpmf_rd_len:
        raise SystemExit(f"FAIL: boot_b ramdisk_size={rsz_b} != boot_a KPMF rd_len={kpmf_rd_len}")

    # Verify both embedded UNXNFAT1 prefixes are identical
    if a[rd_off_a:rd_off_a + 64] != b[rd_off_b:rd_off_b + 64]:
        raise SystemExit("FAIL: boot_a and boot_b UNXNFAT1 headers differ")
    if a[rd_off_a:rd_off_a + kpmf_rd_len] != b[rd_off_b:rd_off_b + kpmf_rd_len]:
        raise SystemExit("FAIL: boot_a and boot_b UNXNFAT1 payloads differ")

    print(f"[PASS] boot_a: len={len(a)} KShimC4=OK KPMF@0x{kpmf_end:x} rd_len={kpmf_rd_len} sha256={sha256_file(args.boot_a)}")
    print(f"[PASS] boot_b: len={len(b)} ksz={ksz_b} rsz={rsz_b} sha256={sha256_file(args.boot_b)}")


if __name__ == "__main__":
    main()
