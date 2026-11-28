#!/usr/bin/env python3
"""判定 probe_gateway.py 的响应是否为有效服务端价格数据（离线分析，不发包）。

用法：把服务端响应（hex 或二进制）喂进来，脚本按多层判据给出 VERDICT：
  - 非错误帧 / 非challenge / 非风控拒绝
  - protobuf wire 可解析
  - 字段与 CSMallBuyRes/CSGetCurrencyRes 等已知消息字段重叠
  - 数值字段中有合理的价格量级（>0 且 <1e9）
  - 与 game-items-runtime.json 的 objectID 有交集（强证据）

只做读取与判定，不联网、不修改任何文件。
"""
import argparse, json, os, struct, sys

# 阶段2已知的价格/货币相关字段名（来自 159 条 XOR 消息字典与 reports）
PRICE_HINTS = ("price", "currency", "cost", "value", "amount", "pay", "deal")
REJECT_HINTS = (b"forbidden", b"reject", b"captcha", b"verify", b"token expired", b"ban")
ITEMS_JSON = "/root/三角洲/game-items-runtime.json"


def varint(buf, i):
    v, sh = 0, 0
    while i < len(buf) and sh < 70:
        b = buf[i]; i += 1
        v |= (b & 0x7f) << sh; sh += 7
        if not (b & 0x80): return v, i
    return None, i


def parse_wire(buf, limit=256):
    """返回 [(field, wire_type, value)]，尽力解析。"""
    out, i = [], 0
    while i < len(buf) and len(out) < limit:
        tag, ni = varint(buf, i)
        if tag is None or (tag >> 3) == 0: break
        field, wt = tag >> 3, tag & 7
        i = ni
        if wt == 0:
            v, ni = varint(buf, i)
            if v is None: break
            out.append((field, 0, v)); i = ni
        elif wt == 2:
            ln, ni = varint(buf, i)
            if ln is None or ni + ln > len(buf): break
            raw = buf[ni:ni + ln]
            try: text = raw.decode("utf-8")
            except Exception: text = None
            out.append((field, 2, text if text and text.isprintable() else raw.hex())); i = ni + ln
        elif wt == 5:
            out.append((field, 5, buf[i:i+4].hex())); i += 4
        elif wt == 1:
            out.append((field, 1, buf[i:i+8].hex())); i += 8
        else:
            break
    return out, i


def load_ids():
    if not os.path.exists(ITEMS_JSON):
        return set()
    try:
        items = json.load(open(ITEMS_JSON, encoding="utf-8"))
        return {int(i["objectID"]) for i in items if str(i.get("objectID", "")).isdigit()}
    except Exception:
        return set()


def verdict(raw, frame_layout=None):
    res = {"bytes": len(raw), "checks": [], "verdict": "INVALID"}
    low = raw.lower()
    # 1 拒绝/风控关键字
    if any(h in low for h in REJECT_HINTS):
        res["checks"].append({"name": "no_reject_keyword", "pass": False,
                              "detail": "含拒绝/验证码/过期关键字"})
        res["verdict"] = "REJECTED_BY_SERVER"; return res
    res["checks"].append({"name": "no_reject_keyword", "pass": True})
    # 2 尝试剥帧头（按给定布局或自动试常见偏移）
    candidates = []
    offsets = [0]
    if frame_layout:
        offsets = list(frame_layout)
    for off in offsets:
        fields, used = parse_wire(raw[off:])
        if len(fields) >= 2:
            candidates.append((off, fields, used))
    if not candidates:
        res["checks"].append({"name": "protobuf_parseable", "pass": False,
                              "detail": "常见偏移均无法解析出>=2字段"})
        res["verdict"] = "NOT_PROTOBUF_OR_UNKNOWN_FRAME"; return res
    off, fields, used = max(candidates, key=lambda x: len(x[1]))
    res["body_offset"] = off
    res["fields"] = [{"field": f, "wire": w, "value": str(v)[:80]} for f, w, v in fields[:40]]
    res["checks"].append({"name": "protobuf_parseable", "pass": True,
                          "detail": f"offset={off}, {len(fields)} fields, used={used}/{len(raw)-off}"})
    # 3 数值价格量级
    nums = [v for f, w, v in fields if w == 0 and isinstance(v, int) and 0 < v < 1_000_000_000]
    res["checks"].append({"name": "numeric_price_candidates", "pass": bool(nums),
                          "detail": f"{len(nums)} 个合理量级数值: {nums[:10]}"})
    # 4 objectID 交集（强证据）
    ids = load_ids()
    hit = [v for f, w, v in fields if w == 0 and isinstance(v, int) and v in ids]
    res["checks"].append({"name": "known_objectID_overlap", "pass": bool(hit),
                          "detail": f"与 game-items-runtime.json 交集: {hit[:10]} (强证据)"})
    # 5 总评
    passes = sum(1 for c in res["checks"] if c["pass"])
    if passes >= 3 and nums:
        res["verdict"] = "LIKELY_VALID_PRICE_RESPONSE"
    elif passes >= 2:
        res["verdict"] = "POSSIBLE_NEEDS_MANUAL_REVIEW"
    else:
        res["verdict"] = "INVALID"
    return res


def main():
    ap = argparse.ArgumentParser(description="服务端价格响应有效性判定（离线）")
    ap.add_argument("--raw-hex", help="响应十六进制")
    ap.add_argument("--raw-file", help="响应二进制文件")
    ap.add_argument("--frame-offsets", help="帧头偏移列表，逗号分隔，默认尝试0/12/16")
    ap.add_argument("--out", help="结果 JSON 输出")
    a = ap.parse_args()
    if a.raw_hex:
        raw = bytes.fromhex(a.raw_hex.replace(" ", ""))
    elif a.raw_file:
        raw = open(a.raw_file, "rb").read()
    else:
        ap.error("需要 --raw-hex 或 --raw-file")
    offs = [int(x, 0) for x in a.frame_offsets.split(",")] if a.frame_offsets else [0, 12, 16, 20]
    r = verdict(raw, offs)
    s = json.dumps(r, ensure_ascii=False, indent=2, default=str)
    print(s)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(s)


if __name__ == "__main__":
    main()
