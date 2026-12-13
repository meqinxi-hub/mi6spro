#!/usr/bin/env python3
"""Add 20-byte SHA1 CDHashes into the owner module (last module) of kernel.macho.trustcache."""
import argparse
import pathlib
import struct


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=pathlib.Path, help="Input kernel.macho.trustcache")
    ap.add_argument("output", type=pathlib.Path, help="Output trustcache")
    ap.add_argument("--cdhash", action="append", required=True,
                    help="40-hex-char CDHash to add (repeatable)")
    args = ap.parse_args()

    tc = args.input.read_bytes()
    nmods = struct.unpack_from("<I", tc, 0)[0]
    offs = list(struct.unpack_from(f"<{nmods}I", tc, 4))
    mod = tc[offs[-1]:]
    ver = struct.unpack_from("<I", mod, 0)[0]
    if ver not in (1, 2):
        raise SystemExit(f"Unsupported trustcache version: {ver}")
    num_ent = struct.unpack_from("<I", mod, 20)[0]
    ent_size = (len(mod) - 24) // num_ent
    if len(mod) != 24 + num_ent * ent_size:
        raise SystemExit("Unexpected trustcache entry size")

    ent_map = {}
    sample_suffix = b"\x02\x00\x00\x00"[:ent_size - 20]
    for i in range(num_ent):
        e = mod[24 + i * ent_size: 24 + (i + 1) * ent_size]
        ent_map[e[:20]] = e
        sample_suffix = e[20:]

    for h in args.cdhash:
        raw_h = bytes.fromhex(h.strip())
        if len(raw_h) != 20:
            raise SystemExit(f"CDHash must be 20 bytes (40 hex chars): {h}")
        if raw_h not in ent_map:
            ent_map[raw_h] = raw_h + sample_suffix

    sorted_ents = [ent_map[k] for k in sorted(ent_map.keys())]
    new_mod = mod[:20] + struct.pack("<I", len(sorted_ents)) + b"".join(sorted_ents)
    args.output.write_bytes(tc[:offs[-1]] + new_mod)
    print(f"Trustcache owner module entries: {num_ent} -> {len(sorted_ents)}")


if __name__ == "__main__":
    main()
