#!/usr/bin/env python3
"""Losslessly update /chosen/text-fixups in an Apple Device Tree (kernel.macho.adt).

Unlike a full ADT rewrite, this tool preserves every other node and property
bit-for-bit (including 16GB darwinboot-memory-size = 0x340000000) and verifies
that /chosen/text-fixups is the ONLY property changed.

Usage:
  python3 scripts/patch_chosen_text_fixups.py input.adt output.adt [--verify-only]
"""
import argparse
import pathlib
import struct

DEFAULT_V21_TEXT_FIXUPS = [
    "dyld_shared_cache_arm64e.03,5de1134,08060037,1f2003d5",
    "dyld_shared_cache_arm64e.03,6fcd28c,3f270071,3f230071",
    "dyld_shared_cache_arm64e.03,6fcd7b4,400900b4,4a000014",
    "dyld_shared_cache_arm64e.03,5dfde50,c332082a,e303162a",
    "appstoreagent,6d3388,412a009021801f91,c12a009021803391",
    "dyld_shared_cache_arm64e.11,7389ac4,cbce2794,7bd32294",
    "Finder,70cbc8,68f90737,cbffff17",
]
DEFAULT_V18_4_TEXT_FIXUPS = DEFAULT_V21_TEXT_FIXUPS[:6]
DEFAULT_V14_TEXT_FIXUPS = DEFAULT_V21_TEXT_FIXUPS


def parse_node(blob, at):
    nprops, nchildren = struct.unpack_from("<II", blob, at)
    at += 8
    props = []
    for _ in range(nprops):
        raw_name, raw_len = struct.unpack_from("<32sI", blob, at)
        at += 36
        flags = raw_len & 0x80000000
        length = raw_len & 0x7FFFFFFF
        val = blob[at:at + length]
        at += length + (-length % 4)
        props.append((raw_name, flags, val))
    children = []
    for _ in range(nchildren):
        ch, at = parse_node(blob, at)
        children.append(ch)
    return {"props": props, "children": children}, at


def serialize_node(node):
    props, children = node["props"], node["children"]
    out = bytearray(struct.pack("<II", len(props), len(children)))
    for raw_name, flags, val in props:
        out += struct.pack("<32sI", raw_name, flags | len(val))
        out += val
        pad = (-len(val)) % 4
        if pad:
            out += b"\x00" * pad
    for ch in children:
        out += serialize_node(ch)
    return bytes(out)


def node_name(node):
    for raw_name, _, val in node["props"]:
        if raw_name.split(b"\x00", 1)[0] == b"name":
            return val.split(b"\x00", 1)[0].decode("ascii", "replace")
    return ""


def decode_text_fixups(blob):
    return [e.decode("ascii", "replace") for e in blob.split(b"\x00") if e]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=pathlib.Path, help="Input kernel.macho.adt")
    ap.add_argument("output", type=pathlib.Path, nargs="?", help="Output ADT")
    ap.add_argument("--verify-only", action="store_true",
                    help="Read input and print /chosen properties without writing")
    ap.add_argument("--text-fixup", action="append", default=None,
                    help="Custom text-fixup entry (repeatable; default: 4 standard 26C5035r entries)")
    args = ap.parse_args()

    entries = args.text_fixup if args.text_fixup else DEFAULT_V14_TEXT_FIXUPS
    new_blob = b"\x00".join(e.encode("ascii") for e in entries) + b"\x00"

    raw = args.input.read_bytes()
    root, end_at = parse_node(raw, 0)
    if end_at != len(raw):
        raise SystemExit(f"ADT parse mismatch: {end_at} != {len(raw)}")
    if serialize_node(root) != raw:
        raise SystemExit("Refusing to edit: ADT round-trip is not byte-exact")

    def find_named(node, target, path=""):
        cur = f"{path}/{node_name(node)}"
        if node_name(node) == target:
            return node, cur
        for ch in node["children"]:
            res = find_named(ch, target, cur)
            if res:
                return res
        return None

    found = find_named(root, "chosen")
    if not found:
        raise SystemExit("ADT has no /chosen node")
    chosen, chosen_path = found

    for raw_name, flags, val in chosen["props"]:
        k = raw_name.split(b"\x00", 1)[0].decode("ascii", "replace")
        if k == "darwinboot-memory-size" and len(val) == 8:
            memsz = struct.unpack("<Q", val)[0]
            print(f"{chosen_path}/{k} = 0x{memsz:x}")

    if args.verify_only:
        for raw_name, flags, val in chosen["props"]:
            k = raw_name.split(b"\x00", 1)[0].decode("ascii", "replace")
            if k == "text-fixups":
                print(f"{chosen_path}/text-fixups ({len(decode_text_fixups(val))} entries):")
                for i, e in enumerate(decode_text_fixups(val)):
                    print(f"  [{i}] {e}")
        return

    if not args.output:
        raise SystemExit("output path required unless --verify-only is given")

    def flatten(node, path=""):
        cur = f"{path}/{node_name(node)}"
        d = {cur: {}}
        for raw_name, flags, val in node["props"]:
            k = raw_name.split(b"\x00", 1)[0].decode("ascii", "replace")
            d[cur][k] = (flags, val)
        for ch in node["children"]:
            d.update(flatten(ch, cur))
        return d

    before = flatten(root)

    patched = False
    new_props = []
    for raw_name, flags, val in chosen["props"]:
        k = raw_name.split(b"\x00", 1)[0].decode("ascii", "replace")
        if k == "text-fixups":
            new_props.append((raw_name, flags, new_blob))
            patched = True
        else:
            new_props.append((raw_name, flags, val))
    if not patched:
        new_props.append((b"text-fixups", 0, new_blob))
    chosen["props"] = new_props

    out = serialize_node(root)
    _, end2 = parse_node(out, 0)
    assert end2 == len(out)

    # Verify only /chosen/text-fixups changed
    new_root, _ = parse_node(out, 0)
    after = flatten(new_root)
    assert before.keys() == after.keys(), "Tree structure changed!"
    diffs = []
    for path in before:
        assert before[path].keys() == after[path].keys(), f"Property keys changed at {path}"
        for k in before[path]:
            if before[path][k] != after[path][k]:
                diffs.append((path, k))
    assert diffs == [(chosen_path, "text-fixups")], f"Unexpected diffs: {diffs}"

    args.output.write_bytes(out)
    print(f"Patched {args.input} -> {args.output}: {len(raw)} -> {len(out)} bytes "
          f"(only {chosen_path}/text-fixups changed, {len(entries)} entries)")


if __name__ == "__main__":
    main()
