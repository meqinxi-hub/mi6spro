#!/usr/bin/env python3
"""Drop obsolete entries (default: m2v ShaderCache plists) from an NGPUADD2 gpuaddon and
merge owner trustcache entries from several trustcache files (union of CDHashes)."""
import argparse, pathlib, struct


def strip_gpuaddon(src, dst, needles):
    data = src.read_bytes()
    if data[:8] != b"NGPUADD2":
        raise SystemExit("Not an NGPUADD2 archive")
    count, flags = struct.unpack_from("<II", data, 8)
    at, entries, dropped = 24, [], []
    for _ in range(count):
        length, mode, size, packed = struct.unpack_from("<IIQQ", data, at)
        at += 24
        name = data[at:at + length - 1].decode()
        at += (length + 7) & ~7
        body = data[at:at + packed]
        at += (packed + 7) & ~7
        if any(n in name for n in needles):
            dropped.append(name)
            continue
        entries.append((name, mode, size, body))
    out = bytearray(b"NGPUADD2" + struct.pack("<IIQ", len(entries), flags, 0))
    for name, mode, size, body in entries:
        nb = name.encode() + b"\x00"
        out += struct.pack("<IIQQ", len(nb), mode, size, len(body))
        out += nb + b"\x00" * ((-len(nb)) & 7)
        out += body + b"\x00" * ((-len(body)) & 7)
    struct.pack_into("<Q", out, 16, len(out))
    dst.write_bytes(out)
    print(f"gpuaddon: {len(entries)} entries, dropped {dropped}")


def read_owner(tc):
    n = struct.unpack_from("<I", tc, 0)[0]
    offs = list(struct.unpack_from(f"<{n}I", tc, 4))
    mod = tc[offs[-1]:]
    num = struct.unpack_from("<I", mod, 20)[0]
    sz = (len(mod) - 24) // num
    ents = {mod[24 + i * sz:24 + i * sz + 20]: mod[24 + i * sz:24 + (i + 1) * sz] for i in range(num)}
    return tc[:offs[-1]], mod[:20], ents


def merge_trustcache(files, dst):
    prefix, hdr, merged = read_owner(files[0].read_bytes())
    for f in files[1:]:
        for k, v in read_owner(f.read_bytes())[2].items():
            merged.setdefault(k, v)
    ents = [merged[k] for k in sorted(merged)]
    dst.write_bytes(prefix + hdr + struct.pack("<I", len(ents)) + b"".join(ents))
    print(f"trustcache: {len(ents)} owner entries")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gpuaddon-in", type=pathlib.Path)
    ap.add_argument("--gpuaddon-out", type=pathlib.Path)
    ap.add_argument("--drop", action="append", default=["ShaderCache", "shader-cache.install", "Shader Cache.app"])
    ap.add_argument("--trustcache", action="append", type=pathlib.Path, help="repeat; first is the base")
    ap.add_argument("--trustcache-out", type=pathlib.Path)
    a = ap.parse_args()
    if a.gpuaddon_in:
        strip_gpuaddon(a.gpuaddon_in, a.gpuaddon_out, a.drop)
    if a.trustcache:
        merge_trustcache(a.trustcache, a.trustcache_out)


if __name__ == "__main__":
    main()
