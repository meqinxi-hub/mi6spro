#!/usr/bin/env python3
"""Patch VROOTKEY (395B) and APFS Data Volume UUID inside a freshly built kernel.macho."""
import argparse
import pathlib


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--kernel", type=pathlib.Path, required=True, help="Input kernel.macho")
    ap.add_argument("--vroot-from", type=pathlib.Path, required=True,
                    help="Reference release kernel.macho to copy 395B VROOTKEY from")
    ap.add_argument("--old-data-uuid", required=True, help="Built-in Data Volume UUID to replace")
    ap.add_argument("--new-data-uuid", required=True, help="Target partition Data Volume UUID")
    ap.add_argument("--output", type=pathlib.Path, required=True, help="Output kernel.macho")
    args = ap.parse_args()

    ref = args.vroot_from.read_bytes()
    kern = bytearray(args.kernel.read_bytes())

    rpos = ref.find(b"VROOTKEY")
    kpos = kern.find(b"VROOTKEY")
    if rpos == -1 or kpos == -1:
        raise SystemExit("VROOTKEY marker not found")
    kern[kpos:kpos + 395] = ref[rpos:rpos + 395]

    old_b = args.old_data_uuid.encode("ascii")
    new_b = args.new_data_uuid.encode("ascii")
    if len(old_b) != 36 or len(new_b) != 36:
        raise SystemExit("UUID must be 36 ASCII characters")
    cnt = kern.count(old_b)
    if cnt == 0:
        raise SystemExit(f"UUID {args.old_data_uuid} not found in kernel")
    out = bytes(kern).replace(old_b, new_b)
    args.output.write_bytes(out)
    print(f"Patched VROOTKEY + {cnt} UUID occurrence(s): {args.old_data_uuid} -> {args.new_data_uuid}")


if __name__ == "__main__":
    main()
