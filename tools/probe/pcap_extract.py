#!/usr/bin/env python3
"""从真机 pcap 离线提取网关连接 + CS 帧候选 + capture 草稿（不发包、不解密签名）。

用途：当外部提供"现成抓包"时，离线定位：
  - 网关 HOST/PORT（按流量排序的 TCP 连接）
  - 每条流载荷的长度前缀候选、cmd_id/seq_id 位置候选、protobuf body 候选
  - 可直接喂给 validate_capture.py 的 capture 草稿（缺项留 null，不臆造）

所有结论标注来源与置信度；不修改抓包；不发包。
"""
import argparse, json, struct, sys
from collections import defaultdict

try:
    from scapy.all import rdpcap, TCP, IP, Raw
except ImportError:
    print("需要 scapy: pip3 install scapy", file=sys.stderr); sys.exit(2)


def wire_scan(buf, limit=24):
    """轻量 protobuf wire 扫描：返回可解码的 (field_no, wire_type, value) 前缀候选。"""
    out = []
    i = 0
    while i < len(buf) and len(out) < limit:
        try:
            tag = buf[i]; i += 1
            field, wt = tag >> 3, tag & 7
            if field == 0:
                break
            if wt == 0:  # varint
                v, shift, j = 0, 0, i
                while j < len(buf) and j - i < 10:
                    b = buf[j]; j += 1
                    v |= (b & 0x7F) << shift; shift += 7
                    if not (b & 0x80): break
                out.append({"field": field, "wire": 0, "value": v})
                i = j
            elif wt == 2:  # length-delimited
                ln, shift, j = 0, 0, i
                while j < len(buf) and j - i < 5:
                    b = buf[j]; j += 1
                    ln |= (b & 0x7F) << shift; shift += 7
                    if not (b & 0x80): break
                if ln <= 0 or j + ln > len(buf):
                    break
                raw = buf[j:j + ln]
                try: text = raw.decode("utf-8")
                except Exception: text = None
                out.append({"field": field, "wire": 2, "len": ln,
                            "utf8": text if text and text.isprintable() else None,
                            "hex": raw[:16].hex()})
                i = j + ln
            elif wt == 5:
                out.append({"field": field, "wire": 5, "hex": buf[i:i + 4].hex()}); i += 4
            elif wt == 1:
                out.append({"field": field, "wire": 1, "hex": buf[i:i + 8].hex()}); i += 8
            else:
                break
        except Exception:
            break
    return out


def frame_candidates(payload):
    """对单条载荷给出帧结构候选（4 字节 LE 长度 / cmd_id / seq_id / protobuf body）。"""
    res = []
    if len(payload) < 8:
        return res
    # 假设1: [len:4][cmd:4][seq:4][body...]
    if len(payload) >= 12:
        ln = struct.unpack_from("<I", payload, 0)[0]
        if 8 <= ln <= len(payload) - 4:
            cmd = struct.unpack_from("<I", payload, 4)[0]
            seq = struct.unpack_from("<I", payload, 8)[0]
            res.append({"layout": "len4+cmd4+seq4+body", "len": ln,
                        "cmd_id": cmd, "seq_id": seq,
                        "body_hex": payload[12:12 + min(ln, 64)].hex(),
                        "body_wire": wire_scan(payload[12:12 + min(ln, 64)]),
                        "_confidence": "medium(需真实字节校准帧布局)"})
    # 假设2: [cmd:4][seq:4][len:4][body...]
    if len(payload) >= 12:
        cmd = struct.unpack_from("<I", payload, 0)[0]
        seq = struct.unpack_from("<I", payload, 4)[0]
        ln = struct.unpack_from("<I", payload, 8)[0]
        if 0 < ln <= len(payload) - 12:
            res.append({"layout": "cmd4+seq4+len4+body", "len": ln,
                        "cmd_id": cmd, "seq_id": seq,
                        "body_hex": payload[12:12 + min(ln, 64)].hex(),
                        "body_wire": wire_scan(payload[12:12 + min(ln, 64)]),
                        "_confidence": "medium(需真实字节校准帧布局)"})
    # 假设3: 载荷本身就是 protobuf
    w = wire_scan(payload[:64])
    if len(w) >= 2:
        res.append({"layout": "raw-protobuf", "body_wire": w,
                    "_confidence": "low(可能只是 SDK 元数据)"})
    return res


def extract(pcap, top=20):
    pkts = rdpcap(pcap)
    conns = defaultdict(lambda: {"pkts": 0, "bytes": 0, "payloads": []})
    for p in pkts:
        if not p.haslayer(IP) or not p.haslayer(TCP):
            continue
        ip, tcp = p[IP], p[TCP]
        key = (ip.dst, tcp.dport, ip.src, tcp.sport)
        payload = bytes(tcp.payload) if p.haslayer(Raw) else b""
        c = conns[key]
        c["pkts"] += 1; c["bytes"] += len(payload)
        if payload:
            c["payloads"].append(payload)
    out = []
    for (dst, dport, src, sport), c in sorted(conns.items(), key=lambda x: -x[1]["bytes"]):
        frames = []
        for pl in c["payloads"][:8]:
            fc = frame_candidates(pl)
            if fc:
                frames.append({"payload_len": len(pl), "candidates": fc})
        out.append({
            "dst": dst, "dport": dport, "src": src, "sport": sport,
            "packets": c["pkts"], "payload_bytes": c["bytes"],
            "frame_candidates": frames,
            "_source": f"pcap:{pcap}", "_confidence": "high(网络层事实)/medium(帧语义)",
            "_note": "网关候选需结合登录时序确认；cmd/seq 为布局假设，须真机校准",
        })
    # capture 草稿：只放能从 pcap 确定的网关；其它一律 null
    top_conn = out[0] if out else {}
    draft = {
        "cmd_id": None, "seq_id": None, "signature_hex": None,
        "session_key_hex": None, "device_fingerprint": None, "uin": None,
        "gateway_host_draft": top_conn.get("dst"),
        "gateway_port_draft": top_conn.get("dport"),
        "_source": f"pcap:{pcap} 草稿，仅网关来自网络层事实，其余必须真机/Frida提供",
        "_confidence": "gateway=high; 其余=null(禁止臆造)",
    }
    return {"file": pcap, "total_packets": len(pkts),
            "tcp_connections": len(conns), "top_connections": out[:top],
            "capture_draft": draft}


def main():
    ap = argparse.ArgumentParser(description="离线 pcap 网关/帧/capture草稿提取器")
    ap.add_argument("--pcap", required=True)
    ap.add_argument("--out", help="结果 JSON 输出")
    ap.add_argument("--capture-draft", help="capture 草稿输出路径")
    ap.add_argument("--top", type=int, default=20)
    a = ap.parse_args()
    r = extract(a.pcap, a.top)
    s = json.dumps(r, ensure_ascii=False, indent=2, default=str)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(s)
        print("[+] saved", a.out)
    else:
        print(s[:5000])
    if a.capture_draft:
        json.dump(r["capture_draft"], open(a.capture_draft, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        print("[+] capture draft", a.capture_draft)


if __name__ == "__main__":
    main()
