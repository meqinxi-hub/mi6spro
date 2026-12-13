#!/usr/bin/env python3
"""Replace NativeAdrenoMetal.bundle and/or ShengAudio.driver inside NGPUADD2 gpuaddon."""
import argparse
import pathlib
import struct
import zlib


def pack_dir(root: pathlib.Path, prefix: str):
    items = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        raw = p.read_bytes()
        is_exec = (p.stat().st_mode & 0o111) != 0 or rel.endswith(("NativeAdrenoMetal", "ShengAudio"))
        mode = 0o755 if is_exec else 0o644
        items.append((f"{prefix}/{rel}", mode, len(raw), zlib.compress(raw, 9)))
    return items


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=pathlib.Path, help="Input kernel.macho.gpuaddon (NGPUADD2)")
    ap.add_argument("output", type=pathlib.Path, help="Output gpuaddon")
    ap.add_argument("--metal-bundle", type=pathlib.Path, help="Path to NativeAdrenoMetal.bundle")
    ap.add_argument("--audio-driver", type=pathlib.Path, help="Path to ShengAudio.driver")
    args = ap.parse_args()

    data = args.input.read_bytes()
    if data[:8] != b"NGPUADD2":
        raise SystemExit("Not an NGPUADD2 archive")
    count, flags = struct.unpack_from("<II", data, 8)
    at = 24
    entries = []
    for _ in range(count):
        length, mode, size, packed = struct.unpack_from("<IIQQ", data, at)
        at += 24
        name = data[at:at + length - 1].decode()
        at += (length + 7) & ~7
        body = data[at:at + packed]
        at += (packed + 7) & ~7
        if args.metal_bundle and name.startswith("GPUBundles/NativeAdrenoMetal.bundle/"):
            continue
        if args.audio_driver and name.startswith("Library/Audio/Plug-Ins/HAL/ShengAudio.driver/"):
            continue
        entries.append((name, mode, size, body))

    if args.metal_bundle:
        entries.extend(pack_dir(args.metal_bundle, "GPUBundles/NativeAdrenoMetal.bundle"))
    if args.audio_driver:
        entries.extend(pack_dir(args.audio_driver, "Library/Audio/Plug-Ins/HAL/ShengAudio.driver"))

    out = bytearray(b"NGPUADD2" + struct.pack("<IIQ", len(entries), flags, 0))
    for name, mode, size, body in entries:
        nb = name.encode() + b"\x00"
        out += struct.pack("<IIQQ", len(nb), mode, size, len(body))
        out += nb + b"\x00" * ((-len(nb)) & 7)
        out += body + b"\x00" * ((-len(body)) & 7)
    struct.pack_into("<Q", out, 16, len(out))
    args.output.write_bytes(out)
    print(f"Wrote {args.output}: {len(out)} bytes ({len(entries)} entries)")


if __name__ == "__main__":
    main()
