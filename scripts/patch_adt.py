#!/usr/bin/env python3
"""Patch Apple Device Tree (kernel.macho.adt) for Xiaomi Pad 6S Pro (sheng).

Injects:
  - /defaults/insecure_hpr = 1 (eliminates 12-min ACM SEP timeout on login)
  - /defaults/fp-identity-scrambler-version = 2
  - /product/product-soc-name = <soc_name> (e.g. "Qualcomm Snapdragon 8 Gen 2")
  - optional /chosen/text-fixups (--apply-text-fixups / --text-fixup):
      4 iOS/macOS 27.3 26C5035r signed-text fixups including AppPredictionClient
      (dyld_shared_cache_arm64e.11+0x7389ac4) so Apps.app lists user apps & Safari.

Note: Do NOT inject /SupportsSiriKey into ADT. DeviceTree properties are raw
OSData/CFData blobs, which override HIDEventServiceProperties' CFBooleanFalse
and crash com.apple.hiservices-xpcservice with -[__NSCFData boolValue].
"""
import argparse
import pathlib
import struct

DEFAULT_V14_TEXT_FIXUPS = [
    "dyld_shared_cache_arm64e.03,5de1134,08060037,1f2003d5",
    "dyld_shared_cache_arm64e.03,5dfde50,c332082a,e303162a",
    "appstoreagent,6d3388,412a009021801f91,c12a009021803391",
    "dyld_shared_cache_arm64e.11,7389ac4,cbce2794,7bd32294",
]


def parse_node(buf, off):
    nprops, nchild = struct.unpack_from("<II", buf, off)
    off += 8
    props = []
    for _ in range(nprops):
        name = buf[off:off + 32].split(b"\x00", 1)[0].decode("ascii")
        raw_len = struct.unpack_from("<I", buf, off + 32)[0]
        plen = raw_len & 0x7fffffff
        off += 36
        pval = buf[off:off + plen]
        off += (plen + 3) & ~3
        props.append((name, pval))
    children = []
    for _ in range(nchild):
        ch, off = parse_node(buf, off)
        children.append(ch)
    return {"props": props, "children": children}, off


def serialize_node(node):
    out = bytearray()
    out += struct.pack("<II", len(node["props"]), len(node["children"]))
    for name, val in node["props"]:
        nb = name.encode("ascii")
        if len(nb) >= 32:
            raise ValueError(f"ADT property name too long: {name}")
        out += nb + b"\x00" * (32 - len(nb))
        out += struct.pack("<I", len(val)) + val
        pad = (-len(val)) & 3
        if pad:
            out += b"\x00" * pad
    for ch in node["children"]:
        out += serialize_node(ch)
    return bytes(out)


def set_prop(node, key, val):
    for i, (k, _) in enumerate(node["props"]):
        if k == key:
            node["props"][i] = (key, val)
            return
    node["props"].append((key, val))


def get_name(node):
    for k, v in node["props"]:
        if k == "name":
            return v.split(b"\x00", 1)[0].decode("ascii")
    return ""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=pathlib.Path, help="Input kernel.macho.adt")
    ap.add_argument("output", type=pathlib.Path, help="Output patched ADT")
    ap.add_argument("--soc-name", default="Qualcomm Snapdragon 8 Gen 2",
                    help="Chip name shown in About This Mac")
    ap.add_argument("--apply-text-fixups", action="store_true",
                    help="Write the 4 standard macOS 27.3 text-fixups into /chosen/text-fixups")
    ap.add_argument("--text-fixup", action="append", default=[],
                    help="Custom /chosen/text-fixups entry (repeatable; implies applying text-fixups)")
    args = ap.parse_args()

    raw = args.input.read_bytes()
    root, end = parse_node(raw, 0)
    if end != len(raw):
        raise SystemExit(f"ADT parse mismatch: {end} != {len(raw)}")

    # Strip SupportsSiriKey if present so HID services keep their CFBoolean value
    root["props"] = [(k, v) for k, v in root["props"] if k != "SupportsSiriKey"]

    found_defaults = found_product = found_chosen = False
    for ch in root["children"]:
        nm = get_name(ch)
        if nm == "defaults":
            set_prop(ch, "insecure_hpr", struct.pack("<I", 1))
            set_prop(ch, "fp-identity-scrambler-version", struct.pack("<I", 2))
            found_defaults = True
        elif nm == "product":
            set_prop(ch, "product-soc-name", args.soc_name.encode("utf-8") + b"\x00")
            found_product = True
        elif nm == "chosen":
            found_chosen = True
            for k, v in ch["props"]:
                if k == "darwinboot-memory-size" and len(v) == 8:
                    memsz = struct.unpack("<Q", v)[0]
                    print(f"  /chosen/darwinboot-memory-size = 0x{memsz:x}")
            if args.apply_text_fixups or args.text_fixup:
                entries = args.text_fixup if args.text_fixup else DEFAULT_V14_TEXT_FIXUPS
                joined = b"\x00".join(e.encode("ascii") for e in entries) + b"\x00"
                set_prop(ch, "text-fixups", joined)
                print(f"  /chosen/text-fixups updated with {len(entries)} entries")

    if not (found_defaults and found_product):
        raise SystemExit("Missing /defaults or /product node in ADT")
    if (args.apply_text_fixups or args.text_fixup) and not found_chosen:
        raise SystemExit("Missing /chosen node in ADT")

    out = serialize_node(root)
    _, end2 = parse_node(out, 0)
    assert end2 == len(out)
    args.output.write_bytes(out)
    print(f"Patched ADT: {len(raw)} -> {len(out)} bytes (soc-name={args.soc_name!r})")


if __name__ == "__main__":
    main()
