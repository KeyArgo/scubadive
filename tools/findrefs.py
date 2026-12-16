#!/usr/bin/env python3
"""Find ARM64 code references (adrp+add or adrp+ldr) in the original app's Mach-O."""

import struct, sys, json, subprocess, bisect

BIN = "/Applications/ChatGPT.app/Contents/Resources/Skydive.app/Contents/MacOS/Skydive"


def load(path=BIN):
    data = open(path, "rb").read()
    out = subprocess.run(["otool", "-l", path], capture_output=True, text=True).stdout
    lines = out.splitlines()
    text_off = text_addr = text_size = None
    for i, l in enumerate(lines):
        if "sectname __text" in l:
            blk = "\n".join(lines[i : i + 8])
            for b in lines[i : i + 8]:
                b = b.strip()
                if b.startswith("addr "):
                    text_addr = int(b.split()[1], 16)
                if b.startswith("size "):
                    text_size = int(b.split()[1], 16)
                if b.startswith("offset "):
                    text_off = int(b.split()[1])
            break
    return data, text_off, text_addr, text_size


def scan_refs(data, text_off, text_addr, text_size, targets):
    """targets: set of addresses. returns dict target -> list of (pc, rd)"""
    text = data[text_off : text_off + text_size]
    result = {t: [] for t in targets}
    targets = set(targets)
    pages = {}
    for t in targets:
        pages.setdefault(t & ~0xFFF, set()).add(t)
    n = len(text)
    for i in range(0, n - 4, 4):
        w = struct.unpack_from("<I", text, i)[0]
        if (w & 0x9F000000) == 0x90000000:  # ADRP
            immlo = (w >> 29) & 3
            immhi = (w >> 5) & 0x7FFFF
            imm = (immhi << 2) | immlo
            if imm & (1 << 20):
                imm -= 1 << 21
            pc = text_addr + i
            addr = (pc & ~0xFFF) + (imm << 12)
            if addr in pages:
                adrp_rd = w & 0x1F
                for j in range(4, 24, 4):
                    if i + j + 4 > n:
                        break
                    w2 = struct.unpack_from("<I", text, i + j)[0]
                    # ADD Xd, Xn, #imm12
                    if (w2 & 0xFF800000) == 0x91000000 and (
                        (w2 >> 5) & 0x1F
                    ) == adrp_rd:
                        # allow same reg (add x, x, #imm) or any dest
                        a = addr + ((w2 >> 10) & 0xFFF)
                        if a in targets:
                            result[a].append((pc, w2 & 0x1F))
                    # LDR Xd, [Xn, #imm12] (64-bit unsigned offset) 1111100101 imm12 Rn Rt
                    elif (w2 & 0xFFC00000) == 0xF9400000 and (
                        (w2 >> 5) & 0x1F
                    ) == adrp_rd:
                        a = addr + (((w2 >> 10) & 0xFFF) << 3)
                        if a in targets:
                            result[a].append((pc, w2 & 0x1F))
    return result


def funcs_containing(pcs, funcs):
    # funcs: list of (addr, size, name)
    addrs = [f[0] for f in funcs]
    out = set()
    for pc in pcs:
        idx = bisect.bisect_right(addrs, pc) - 1
        if idx >= 0:
            a, sz, name = funcs[idx]
            if a <= pc < a + sz:
                out.add((a, name))
    return sorted(out)


def load_funcs(path="rea-evidence/func-index.json"):
    fs = [tuple(x) for x in json.load(open(path))]
    return fs


if __name__ == "__main__":
    targets = [int(x, 16) for x in sys.argv[1:]]
    data, to, ta, ts = load()
    refs = scan_refs(data, to, ta, ts, set(targets))
    fs = load_funcs()
    for t in targets:
        print(f"== target {t:#x}: {len(refs[t])} refs")
        fset = funcs_containing([pc for pc, _ in refs[t]], fs)
        for a, name in fset:
            print(f"   func {name} @ {a:#x}")
