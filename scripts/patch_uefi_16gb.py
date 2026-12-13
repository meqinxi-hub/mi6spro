#!/usr/bin/env python3
"""Patch sheng-uefi inside a UniXNU UEFI image so 16GB RAM works under kShimC.

Background:
  kShimC's memory_overlay.c strips /memory/ddr_size and only copies /memory/reg.
  Stock sheng-uefi checks /memory/ddr_size and bails out at fv_base + 0x2590
  (instruction `cbz x0, bailout` = 0xb4ff6f40), falling back to ~6.46 GB RAM.
  Replacing that single instruction with `b +0x3c` (0x1400000f) skips the
  ddr_size check so 16GB RAM (~15.03 GiB usable) works through both ABL and kShimC.
"""
import argparse
import pathlib
import struct


ORIG_INSN = 0xB4FF6F40  # cbz x0, bailout
PATCH_INSN = 0x1400000F  # b +0x3c


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=pathlib.Path, help="Input sheng-uefi binary")
    ap.add_argument("output", type=pathlib.Path, help="Output patched sheng-uefi binary")
    ap.add_argument("--offset", type=lambda x: int(x, 0), default=0x2650,
                    help="Offset of cbz x0 instruction (default: 0x2650)")
    args = ap.parse_args()

    data = bytearray(args.input.read_bytes())
    val = struct.unpack_from("<I", data, args.offset)[0]
    if val == PATCH_INSN:
        print(f"Already patched at 0x{args.offset:x}")
    elif val == ORIG_INSN:
        struct.pack_into("<I", data, args.offset, PATCH_INSN)
        print(f"Patched 0x{args.offset:x}: 0x{ORIG_INSN:08x} -> 0x{PATCH_INSN:08x}")
    else:
        raise SystemExit(
            f"Unexpected instruction at 0x{args.offset:x}: 0x{val:08x} "
            f"(expected 0x{ORIG_INSN:08x})"
        )

    args.output.write_bytes(data)


if __name__ == "__main__":
    main()
