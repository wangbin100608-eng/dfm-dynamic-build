# 阶段3工具链端到端接口一致性审查报告

- 审查成员：ChainAuditor
- 目标：goal-cd47f286 阶段3
- 审查对象：`/root/三角洲/dfm-dynamic-build` @ HEAD `1d707ee`（工作树干净）
- 审查时间：2026-11-28（UTC）
- 审查性质：本地只读审查。仅运行 `--help` / `node --check` / 离线自检 / 在 `/tmp` 构造的临时夹具；**未发包、未联网到游戏服务器、未修改仓库任何现有文件、未改目标**。
- 生成物：本报告 `/root/三角洲/goal-stage3-工具链端到端审查.md`（新文件，位于仓库之外）。

---

## 一、审查方法与已执行命令

| 检查项 | 命令 | 结果 |
|---|---|---|
| JS 语法 | `node --check find_descriptor.js` / `dump_traffic.js` / `sign_rpc.example.js` | 三者均 `exit=0`，无语法错误（node v22.23.5） |
| 脚本参数 | 四个 Python 脚本 `--help` | 均正常输出，参数清单见 §四 |
| 自检-干跑 | `validate_capture.py --capture capture.dryrun.example.json --config field_map.dryrun.example.json` | `exit=0`（与手册 §4 期望一致） |
| 自检-缺参 | `validate_capture.py --capture capture.example.json --config field_map.example.json --message CSMallBuyReq` | `exit=2`，8 项 MISSING（与手册期望一致） |
| 端到端-READY 对照 send | 在 `/tmp` 构造夹具跑 validate 与 `probe_gateway --mode send` | **暴露关键矛盾，见 F1/F2/F3** |
| pcap→草稿→validate | 用 scapy 造合成 pcap，`pcap_extract.py --capture-draft` 后喂 validate | **暴露字段错位，见 F5** |

---

## 二、结论摘要（按严重度排序）

| # | 严重度 | 一句话结论 | 是否"给了真机输入仍失败" |
|---|---|---|---|
| F1 | **Critical** | seed_hex/session_key_hex 缺失：validate 判 WARN 放行（exit=0），probe_gateway 判 warning 后 exit=2 拒绝 | **是**（直接卡死） |
| F2 | **Critical** | `frame.order.signature.enabled=false` 默认：frida 签名脚本根本不被调用、签名字节不进帧，而 validate 完全不检查该开关 | **是**（静默失败，最危险） |
| F3 | **Critical** | frida 模式要求 `signature_hex_source=="frida_rpc"`，但 SOP 与 `capture.example.json` 用 `capture_runtime` 且从不提及，推荐路径 validate 直接 MISSING | **是**（直接卡死） |
| F4 | High | `sign_rpc.example.js` 的 `lastSignature` 赋值被注释、且 `sign()` 同步调用无等待 hook 机制，frida 签名必然抛错 | **是** |
| F5 | High | `pcap_extract` 草稿字段（`gateway_*_draft`、无 `*_source`）与 validate/gateway 期望（`field_map.gateway.host/port` + `capture.*_source`）错位，SOP 路径 B 未引用该工具 | 是（路径 B 无法对接） |
| F6 | Medium | `validate_price_response.py` 成孤儿工具：probe_gateway 只打印截断 hex 且不落盘，SOP §6 未引用判定器 | 否（流程缺口） |
| F7 | Medium | `signature.mode` 判据来源错位：validate 只读 `field_map.json`、无 CLI 覆盖；SOP §4 与 §5.2 模式来源不一致 | 是（潜在卡死） |
| F8 | Low | `find_descriptor.js` 用已废弃的 `Memory.readUInt`（Frida 16+）；策略 A 实际未调用，影响有限 | 否 |

JS 三文件语法、四个脚本 `--help`、手册自检命令本身均**无问题**；问题集中在**跨组件的数据/判据语义错位**。

---

## 三、详细发现

### F1【Critical】validate_capture 的 READY 与 probe_gateway send 的必需参数双向矛盾

**现象**：两套脚本对"哪些参数必需"定义不一致，导致 `validate_capture exit=0` 之后 `probe_gateway --mode send` 仍 `exit=2`。

**证据**：
- `validate_capture.py:49` `REQUIRED_CAPTURE_FIELDS = ("cmd_id", "seq_id", "device_fingerprint", "uin")`
- `validate_capture.py:51` `OPTIONAL_CAPTURE_FIELDS = ("seed_hex", "session_key_hex")`
- `validate_capture.py:274-283` 可选字段缺失仅记 `WARN`，不进入 `missing` 汇总（`:311` 只统计 `MISSING`）
- `probe_gateway.py:455-458` 对 `("seed_hex", "session_key_hex", "device_fingerprint", "uin")` **四个键全部**追加 warning，文案写"仅提示；部分网关可能不强校验"
- `probe_gateway.py:604-606` `if warnings: print("[send] 会话参数不完整，拒绝发送"); return 2` —— 把上述"仅提示"的 warning 一刀切当作阻断条件

**实测（`/tmp/cap_test.json`：cmd_id/seq_id/device_fingerprint/uin/signature_hex 全部真值，仅 seed_hex、session_key_hex 为 null）**：
```
validate_capture exit=0   # seed/session_key 只 WARN，判 READY
probe_gateway --mode send exit=2
  [session WARN] session.seed_hex 未提供
  [session WARN] session.session_key_hex 未提供
  [send] 会话参数不完整，拒绝发送。
```
反向（fingerprint/uin 为 null）：validate `exit=2`、gateway 也 `exit=2`，方向一致——但这暴露 gateway 的设计自相矛盾：它声称 fingerprint/uin "仅提示"，实际却硬阻断。

**影响**：手册 §4 明定"exit=0 才允许进入 send"（`手册:11,155-156`）。真机若不强校验 seed/session_key，operator 自然不填这两项，validate 放行后发包必然被 gateway 拒绝，且报错只说"会话参数不完整"，不指出是哪两项，operator 会反复排查。这是"给了真机输入后仍失败"的最直接原因。

**修复建议**：统一判据源头。让 `probe_gateway.validate_session` 采用与 validate_capture 相同的 REQUIRED/OPTIONAL 划分——只把 `cmd_id`/`seq_id`（及按需的 signature）作为阻断项，`seed_hex`/`session_key_hex`/`device_fingerprint`/`uin` 缺失改为非阻断的 `[session INFO]`；或反过来把 validate_capture 的 OPTIONAL 提升为 REQUIRED。二选一，两侧必须一致。

---

### F2【Critical】签名元素默认关闭 → frida 签名脚本不被调用、签名不进帧，validate 不检查

**现象**：`field_map.example.json` 中 `frame.order` 的 `signature` 元素默认 `enabled:false`。probe_gateway 据此判定 `signature_enabled=False`，于是**既不会调用 frida 签名脚本，也不会把签名写入帧**；validate_capture 从未检查这个开关，`exit=0` 照常放行。

**证据**：
- `field_map.example.json:92-102`（及 `field_map.dryrun.example.json:92-102`）`"id":"signature", ..., "enabled": false`，注释"默认关闭；确认签名在帧中的位置/长度后启用"
- `probe_gateway.py:568-570` `signature_enabled = any(el.get("id")=="signature" and el.get("enabled", True) ...)`
- `probe_gateway.py:571` `need_signature = signature_enabled and mode=="file"` → `False`
- `probe_gateway.py:575-581` `if signature_enabled:` 才调用 `obtain_signature()` → 不进入，frida `sign()` **完全不被调用**
- `probe_gateway.py:355-360` `build_frame` 对 `enabled=False` 元素写 `pieces[eid]=b""` 并在 `:399` 跳过 → 签名字节不进帧
- `validate_capture.py:160-176` `_check_frame_refs` 只检查 `session.cmd_id` / `session.seq_id` 引用，**不检查 signature 元素 enabled 状态**
- `validate_capture.py:210-231` `_check_signature_script` 只检查脚本文件存在与 `rpc.exports` 声明，不看帧开关

**影响**：这是静默失败——operator 按手册用 frida 模式（`手册:183-190`），`validate exit=0`，`probe_gateway` 正常打印 `[build]`/`[frame]`，但发出的帧**没有签名**，服务端 TSS 校验必然丢包/拒绝，且本地无任何错误提示。这是最难排查的一类错位。

**修复建议**：在 `validate_capture._check_frame_refs` 或 `_check_signature_script` 增加检查：当 `signature.mode=="frida"`（或 file 且需要签名）时，若 `frame.order` 中不存在 `id=="signature" and enabled==True` 的元素，则判 `MISSING`，提示 operator 校准后打开该元素。

---

### F3【Critical】frida 模式 `signature_hex_source` 期望值与示例/手册不一致

**现象**：validate 在 frida 模式下要求 `capture.signature_hex_source=="frida_rpc"`（或 hexsig 有真值），否则判 MISSING；但 `capture.example.json` 给的是 `capture_runtime`，手册全文从未提及要改成 `frida_rpc`。

**证据**：
- `validate_capture.py:107-114`：`if mode == "frida": if source == "frida_rpc" or _has_real_value(hexsig): READY else MISSING`
- `capture.example.json:39` `"signature_hex_source": "capture_runtime"`
- `capture.dryrun.example.json:8` `"signature_hex_source": "frida_rpc"` —— 正确值只存在于 dryrun 样例，未传导到正式模板与手册
- `手册:86`（§A4）只说填 `signature_hex`（若 file 模式），`手册:183-190`（§5.2）frida 发包命令，**均未提 `signature_hex_source`**
- grep 确认手册全文无 `frida_rpc` / `signature_hex_source` 字样

**实测**：frida 模式 + `capture.example.json` 原样 `signature_hex_source="capture_runtime"` + 合法签名脚本 + 其余齐全：
```
validate_capture exit=2
  [MISSING] capture.signature_source: mode=frida 但 signature_hex_source='capture_runtime'
```
**影响**：手册推荐的 frida 现算路径（`手册:88-93,183-190`）在 §4 校验就被拦死。operator 照模板填真机值后百思不得其解，因为报错里的 `signature_hex_source` 字段在手册里根本没出现过。

**修复建议**：把 `capture.example.json` 的 `signature_hex_source` 默认改为 `frida_rpc`（并在 `_how_to_fill` 注明 frida 模式保持此值、file 模式改 `capture_runtime`）；同时在手册 §A4/§5.2 明确"frida 模式必须保持 `signature_hex_source=frida_rpc`"。

---

### F4【High】`sign_rpc.example.js` 的 `lastSignature` 永远为 null，且 `sign()` 同步调用无等待机制

**现象**：模板的 `sign()` 只在 `lastSignature` 非空时返回签名，否则抛错；而给 `lastSignature` 赋值的语句被注释掉，hook 的 `onEnter` 只打日志。即便 operator 补齐赋值，也存在同步调用早于异步 hook 命中的时序缺陷。

**证据**：
- `sign_rpc.example.js:99` `var lastSignature = null;`
- `sign_rpc.example.js:103-111` hook `TssSDKOnRecvSignature` 的 `onEnter` —— 唯一赋值语句 `:108` 是注释 `// lastSignature = Memory.readByteArray(p, len);`，实际只 `log(...)`
- `sign_rpc.example.js:138-149` `sign()`：仅 `if (lastSignature)` 返回 hex，否则 `throw new Error('[HOOK-3] 未获得签名...')`
- `sign_rpc.example.js:167` 加载时 `hookTssSignature()` —— hook 已安装但永不产出 `lastSignature`
- `probe_gateway.py:486` `result = script.exports_sync.sign(body.hex())` —— **同步调用**，无轮询/等待
- `手册:90-93,183-190` 让 operator "按 HOOK-1..5 补齐"，但未提示"必须在调用 sign 前先在 UI 触发签名让 hook 命中，且需实现等待"

**影响**：即便 operator 按模板改好 hook 偏移，若不实现 `lastSignature` 赋值与等待逻辑，`sign()` 必抛错，`probe_gateway` 在 `obtain_signature` 处向上抛 `ConfigError`/异常退出（`:476-494`），发包失败。签名 hook 是异步事件而 RPC 是同步请求，缺少"等待签名就绪"的桥接是结构性缺陷。

**修复建议**：在 `sign()` 中实现"触发签名 → 轮询/等待 `lastSignature`（带超时）"；或改为 `rpc.exports.sign` 内部直接同步调用 `RSA_sign`/`EVP_PKEY_sign` 现算（路径 B），不依赖异步 hook 结果。并在手册标注这一时序要求。

---

### F5【High】pcap_extract 草稿字段与下游期望错位，SOP 路径 B 未串联该工具

**现象**：`pcap_extract.py` 产出的 `capture_draft` 使用 `gateway_host_draft`/`gateway_port_draft` 键，且所有字段没有 `*_source`；而 validate_capture 与 probe_gateway 的网关读自 `field_map.json` 的 `gateway.host`/`gateway.port`，capture 字段还依赖 `*_source` 判定。草稿无法直接对接任一下游工具。

**证据**：
- `pcap_extract.py:128-135` 草稿键：`cmd_id/seq_id/signature_hex/session_key_hex/device_fingerprint/uin`（全 null）+ `gateway_host_draft`/`gateway_port_draft`
- `validate_capture.py:133-157` 网关从 `cfg.get("gateway")` 读 `host`/`port`，从不读 capture 里的 `gateway_*_draft`
- `probe_gateway.py:599-603` 网关同样从 `cfg.get("gateway")` 读
- `validate_capture.py:93-95` `_source_of` 缺省返回 `"unknown"`
- `手册:97-121`（路径 B）只讲 tshark 手工提取，**全文未引用 `pcap_extract.py`**（grep 确认仅在 §1 tshark 提到网关）

**实测**（合成 pcap → 草稿 → validate）：
```
capture_draft keys = [..., 'gateway_host_draft', 'gateway_port_draft', ...]   # 网关在草稿里
validate_capture exit=2: capture.cmd_id 值为 None，来源='unknown'  # 无 *_source
```
草稿里的网关值（实测 `1.2.3.4:7777`）被放在 `gateway_host_draft`，validate/gateway 都不会读取；operator 必须手工跨两个 JSON、跨嵌套层级搬运，手册没有任何指引。

**修复建议**：让 `pcap_extract.py` 同时输出可直接落盘的 `field_map` 片段（把 `gateway_host_draft`/`gateway_port_draft` 写成 `gateway.host`/`gateway.port`），并为 capture 草稿字段补 `*_source="pcap_draft"`；在手册 §2 增加 `pcap_extract.py --pcap ... --capture-draft ... --out ...` 的串联步骤与"草稿仅网关可信、其余必须真机补齐"的说明。

---

### F6【Medium】价格判定器未接入流程，probe_gateway 输出无法直接喂给它

**现象**：`validate_price_response.py` 被设计为孤儿工具；probe_gateway 只打印截断的响应 hex 且不落盘，手册 §6 也完全未引用判定器。

**证据**：
- `probe_gateway.py:612` `print(f"[recv] {len(raw)} bytes; hex={raw.hex()[:256]}")` —— **仅前 256 字符**（128 字节），且无文件落盘
- `validate_price_response.py:117-125` 需 `--raw-hex`（完整）或 `--raw-file`
- `手册:200-222`（§6）只描述手工判读 `decode_raw`，**未引用 `validate_price_response.py`**（grep 确认）
- `validate_price_response.py:128` 默认 `frame-offsets=[0,12,16,20]` 假设有帧头，而 `field_map.example.json:113` `length_prefix_size=0`（recv_response 返回的已是纯 body，`:402-433`），偏移假设与实际输出轻微不一致

**影响**：operator 拿到的 `[recv] hex=` 是被截断的字符串，长度可能不足以覆盖完整 protobuf body，也没有原始字节文件，无法直接喂给判定器；即使喂进去，默认偏移试 0/12/16/20 也可能错过正确解析点。价格有效性判定形同虚设。

**修复建议**：probe_gateway 增加 `--dump-response FILE` 把完整 `raw` 落盘（或打印完整 hex）；手册 §6 增加 `validate_price_response.py --raw-file response.bin --frame-offsets 0` 的步骤；判定器默认偏移与 `length_prefix_size` 对齐。

---

### F7【Medium】`signature.mode` 判据来源错位：validate 不认 CLI 覆盖

**现象**：validate_capture 只从 `field_map.json.signature.mode` 读签名模式，没有 `--signature-mode` 参数；而 probe_gateway 支持 `--signature-mode` 覆盖配置。手册 §4 校验与 §5.2 发包的模式来源可能不同。

**证据**：
- `validate_capture.py:101-102` `mode = str(sig_cfg.get("mode", "file"))`（仅来自 cfg）
- `validate_capture.py:339-351` 参数列表无 `--signature-mode`（`--help` 已确认）
- `probe_gateway.py:517` `--signature-mode` CLI 参数；`:565-566` 覆盖 `sig_cfg["mode"]`
- `手册:150-154`（§4）校验命令不含 `--signature-mode`；`:185-190`（§5.2）发包命令含 `--signature-mode frida`

**影响**：若 operator 的 `field_map.json` 从 `field_map.example.json` 复制（mode=`file`，`:119`），只在发包时加 `--signature-mode frida`（按手册 §5.2），那么 §4 校验是按 file 模式做的（要求真实 `signature_hex`），与实际发包模式不符：要么 file 模式校验因无静态签名而 MISSING（误拦），要么校验通过但发包模式切换带来 F2/F3 的连锁问题。

**修复建议**：给 validate_capture 增加 `--signature-mode` 参数并与 probe_gateway 共用；或手册明确要求"先改 `field_map.json.signature.mode`，validate 与 send 用同一份配置，不依赖 CLI 覆盖"。

---

### F8【Low】`find_descriptor.js` 使用已废弃的 Frida API

**证据**：`find_descriptor.js:44` `Memory.readUInt(ptr.add(Process.pointerSize * 2))` —— `Memory.readUInt` 在 Frida 16+ 已移除（应改用 `ptr.readU32()`）。`readStdString` 在 `tryExportedSymbols` 中未被实际调用（`:136-156` 直接返回空数组），故当前运行不受影响。

**影响**：低，仅当未来实现策略 A 真实调用时会抛错。建议改为 `ptr.add(...).readU32()`。

---

## 四、已验证对齐的项（正面结论）

| 接口 | 结论 | 证据 |
|---|---|---|
| JS 语法 | 三个 Frida 脚本 `node --check` 全通过，无语法错误、`rpc.exports` 定义合法 | `find_descriptor.js:27-34`、`dump_traffic.js:174-186`、`sign_rpc.example.js:130-164` |
| 四个 Python 脚本 `--help` | 参数与手册引用一致，无拼错的参数名 | 实测 `--help` 全部 exit=0 |
| validate 干跑自检 | dryrun 样例 `exit=0`、example 样例 `exit=2`，与手册 §4 期望一致 | `手册:155-162`；实测 |
| validate 必需字段判据 | `cmd_id/seq_id/device_fingerprint/uin` 确实被强制，占位/0/null 被判 MISSING | `validate_capture.py:62-79,243-268`；实测 |
| 签名字节隐藏 | validate 只打印签名来源/长度，不打印全文 | `validate_capture.py:124-130,327-328` |
| probe_gateway send 硬闸门 | host/port 占位或 0、`cmd_id/seq_id` 空会 exit=2 | `probe_gateway.py:599-606`；实测 |
| 帧格式 ↔ dump_traffic 帧 | probe_gateway 输出的完整帧字节与 dump_traffic 的 `socket_send-*.bin` 同为完整帧，格式由 `frame.order` 配置驱动，无硬编码错位（前提是 operator 按 dump 校准 order） | `probe_gateway.py:340-399`、`dump_traffic.js:137-172`、`README.md:59` |
| pcap_extract 帧候选 | 三种帧布局假设（len4+cmd4+seq4 / cmd4+seq4+len4 / raw-protobuf）与 probe_gateway `frame.order` 可配置能力相容 | `pcap_extract.py:64-96`、`probe_gateway.py:340-399` |

---

## 五、给 parent 的行动建议（按优先级）

1. **先修 F1、F2、F3**（三个 Critical）：它们会让 operator 拿到真机输入后依然卡死或静默发出无签名帧。F2 尤其危险——表面一切正常但签名缺失。
2. 再修 F4、F5（High）：frida 签名模板的时序/赋值、pcap 草稿的下游对接。
3. 手册需同步更新：§A4/§5.2 补 `signature_hex_source=frida_rpc`（F3）、signature 元素启用（F2）、seed/session_key 判据（F1）；§2 串联 pcap_extract（F5）；§6 串联价格判定器（F6）。
4. 修复后重跑本报告 §一的四个自检命令 + F1/F2/F3 的对照夹具，确认两侧判据一致。
5. 所有修复**仅限代码/文档**，仍不发包；真实发包由持有真机的 operator 在修复验证后手动执行。

> 审查边界声明：本次未发包、未连接游戏服务器、未修改仓库任何现有文件；`/tmp` 下的夹具均为本次临时构造，审查结束可弃用。报告为新写文件，位于仓库外 `/root/三角洲/`。
