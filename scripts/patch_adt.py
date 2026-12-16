#!/usr/bin/env python3
"""Patch Apple Device Tree (kernel.macho.adt) for Xiaomi Pad 6S Pro (sheng).

Injects:
  - /defaults/insecure_hpr = 1 (eliminates 12-min ACM SEP timeout on login)
  - /defaults/fp-identity-scrambler-version = 2
  - /product/product-soc-name = <soc_name> (e.g. "Qualcomm Snapdragon 8 Gen 2")

Note: Do NOT inject /SupportsSiriKey into ADT. DeviceTree properties are raw
OSData/CFData blobs, which override HIDEventServiceProperties' CFBooleanFalse
and crash com.apple.hiservices-xpcservice with -[__NSCFData boolValue].
"""
import argparse
import pathlib
import struct


def parse_node(buf, off):
    nprops, nchild = struct.unpack_from("<II", buf, off)
    off += 8
    props = []
    for _ in range(nprops):
        name = buf[off:off + 32].split(b"\x00", 1)[0].decode("ascii")
        plen = struct.unpack_from("<I", buf, off + 32)[0]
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
    args = ap.parse_args()

    raw = args.input.read_bytes()
    root, end = parse_node(raw, 0)
    if end != len(raw):
        raise SystemExit(f"ADT parse mismatch: {end} != {len(raw)}")

    # Strip SupportsSiriKey if present so HID services keep their CFBoolean value
    root["props"] = [(k, v) for k, v in root["props"] if k != "SupportsSiriKey"]

    found_defaults = found_product = False
    for ch in root["children"]:
        nm = get_name(ch)
        if nm == "defaults":
            set_prop(ch, "insecure_hpr", struct.pack("<I", 1))
            set_prop(ch, "fp-identity-scrambler-version", struct.pack("<I", 2))
            found_defaults = True
        elif nm == "product":
            set_prop(ch, "product-soc-name", args.soc_name.encode("utf-8") + b"\x00")
            found_product = True

    if not (found_defaults and found_product):
        raise SystemExit("Missing /defaults or /product node in ADT")

    out = serialize_node(root)
    _, end2 = parse_node(out, 0)
    assert end2 == len(out)
    args.output.write_bytes(out)
    print(f"Patched ADT: {len(raw)} -> {len(out)} bytes (soc-name={args.soc_name!r})")


if __name__ == "__main__":
    main()
