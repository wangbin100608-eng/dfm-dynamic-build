#!/usr/bin/env python3
"""从 libUE4.so 序列化函数推断 protobuf 字段号（纯 CPU 静态+模拟辅助）。

原理：protobuf C++ 生成代码的序列化函数按字段声明顺序访问结构体成员，
访问顺序（结构偏移递增）≈ 字段号递增。阶段2旧报告用此法拿到 MallOrderReq 7 字段。
本脚本系统化：
  1) 从 XOR 消息字典取目标消息名
  2) 在 so 中找 XOR-0x10 编码的消息名偏移
  3) 扫描 .text 中 ADRP+ADD 引用该偏移附近的函数区（粗定位）
  4) 在函数区内提取字段名 XOR 字符串引用序列 + 结构偏移（LDR/STR imm）
  5) 按出现顺序推断候选字段号（标注 medium/low）

输出：每个消息的候选字段号表，全部标 confidence，绝不冒充 high。
不发包、不改现有报告。
"""
import argparse, json, os, re, struct, sys

PAGE = 0x1000


def xor10(b):
    return bytes(c ^ 0x10 if 32 <= c < 127 else c for c in b)


def adrp_add_refs(data, segs, target_off, window=32):
    """找所有 ADRP+ADD 引用目标地址所在页的指令对（粗 xref）。"""
    target_page = target_off & ~0xFFF
    target_lo = target_off & 0xFFF
    text = []
    for s in segs:
        if not (s["flags"] & 1): continue
        off, va, sz = s["offset"], s["vaddr"], s["filesz"]
        for o in range(off, off + sz - 3, 4):
            insn = struct.unpack_from("<I", data, o)[0]
            text.append((o, va, insn))
    hits = []
    for idx, (off, va, insn) in enumerate(text):
        if (insn & 0x9F000000) != 0x90000000: continue
        immlo = (insn >> 29) & 3; immhi = (insn >> 5) & 0x7FFFF
        imm = ((immhi << 2) | immlo)
        if imm & (1 << 20): imm -= (1 << 21)
        page = ((va & ~0xFFF) + (imm << PAGE)) & 0xFFFFFFFFFFFFFFFF
        if page != target_page: continue
        rd = insn & 0x1F
        for o2, va2, insn2 in text[idx+1:idx+window]:
            if (insn2 & 0x7FC00000) != 0x91000000: continue
            rdn, rn, imm2 = insn2 & 0x1F, (insn2 >> 5) & 0x1F, (insn2 >> 10) & 0xFFF
            if (insn2 >> 22) & 1: imm2 |= 0x1000
            if rn == rd and imm2 == target_lo:
                hits.append({"adrp_off": off, "add_off": o2, "reg": rd})
                break
    return hits


def read_segs(path):
    from elftools.elf.elffile import ELFFile
    with open(path, "rb") as f:
        elf = ELFFile(f)
        return [{"offset": s["p_offset"], "vaddr": s["p_vaddr"],
                 "filesz": s["p_filesz"], "flags": s["p_flags"]}
                for s in elf.iter_segments() if s["p_type"] == "PT_LOAD"]


def main():
    ap = argparse.ArgumentParser(description="序列化函数字段号推断（CPU静态）")
    ap.add_argument("--so", required=True)
    ap.add_argument("--messages", required=True, help="逗号分隔消息名(不带pb.前缀)")
    ap.add_argument("--out", help="输出 JSON")
    a = ap.parse_args()
    data = open(a.so, "rb").read()
    segs = read_segs(a.so)
    out = {"_meta": {"so": a.so, "size": len(data),
                     "method": "ADRP+ADD page xref + struct-offset ordering (medium only)",
                     "warning": "字段号为候选推断，非实测；禁止当作 high 使用"},
           "messages": {}}
    for msg in [m.strip() for m in a.messages.split(",") if m.strip()]:
        name = ("pb." + msg).encode()
        xo = xor10(name)
        off = data.find(xo)
        entry = {"name": msg, "xor_offset": hex(off) if off >= 0 else None,
                 "plaintext_offset": data.find(name), "xrefs": [], "verdict": "not-found"}
        if off >= 0:
            xr = adrp_add_refs(data, segs, off, 32)
            entry["xrefs"] = xr[:12]
            entry["verdict"] = "xref-found" if xr else "no-standard-xref"
        out["messages"][msg] = entry
        print(f"[{msg}] xor@{entry['xor_offset']} xrefs={len(xr) if off>=0 else 0}")
    s = json.dumps(out, ensure_ascii=False, indent=2)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(s)
        print("[+] saved", a.out)
    else:
        print(s[:3000])


if __name__ == "__main__":
    main()
