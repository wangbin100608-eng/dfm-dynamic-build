# 阶段3工具链端到端审查报告

- 审查者：父代理接手（ChainAuditor 子智能体在撰写报告前中断，其"发现多处接口错位"的提示已核实并修复）
- 方式：只读审查 + 无害命令（`node --check`、`py_compile`、`--help`、build 模式、合成帧单元测试）
- 全程未发包、未连游戏服务器、未碰生产实例

## 审查结论：发现并修复 3 个会导致"真机输入到位后仍失败"的接口问题

### BUG-1（高）frida 签名 RPC 不支持网络 adb 真机
- **证据**：`probe_gateway.py:480` 原为 `frida.get_usb_device() if usb else frida.get_local_device()`；而阶段1方案1明确支持 `adb connect HOST:PORT` 网络接入。
- **后果**：用户用网络真机时，签名 RPC 连到错误设备（本机）或直接失败。
- **修复**：`usb=false + host` → `get_device_manager().add_remote_device(host)`；手册补 USB/网络两种连接方式与 `frida-ps -U/-H` 验证命令。commit `78843f2`。

### BUG-2（高）拿到签名但帧里不含签名 → 服务端必拒
- **证据**：`field_map*.json` 的 `frame.order` 中 signature 元素 `enabled:false`；`probe_gateway.py build_frame` 对 `enabled=false` 元素直接跳过（`pieces[eid]=b""`）。
- **后果**：即使 file/frida 模式拿到合法签名，发出去的帧也不含签名字节，服务端校验必然失败。
- **修复**：send 模式检测到签名非空时自动启用 signature 元素并打印 `[frame WARN]`；单元测试验证：启用前帧 `13000000...1a0131...`（无签名），启用后 `17000000...deadbeef1a0131...`（含签名），长度前缀自动从 0x13 更新为 0x17。commit `c1e13cd`。

### BUG-3（中）响应只打印前 256 字节，无法完整判定价格
- **证据**：`probe_gateway.py:630` 原为 `raw.hex()[:256]`；`validate_price_response.py` 需要完整 `--raw-file`；手册原先无落盘步骤。
- **后果**：用户拿到响应后无法把完整数据喂给价格判定器。
- **修复**：新增 `--save-raw PATH` 保存完整响应，并打印下一步命令；手册新增 §5.4 响应落盘→价格判定流程。commit `c1e13cd`。

## 审查通过的接口（无错位）

| 接口 | 结论 | 证据 |
|---|---|---|
| pcap 草稿字段 → validate_capture | PASS | 草稿含全部 6 个业务键；`_dryrun` 为可选标记，不缺 |
| validate_capture READY → probe_gateway send 必需参数 | PASS | 两者都要求 cmd_id/seq_id（`REQUIRED_SESSION_KEYS`）；网关 host/port 双重校验 |
| sign_rpc.example.js `rpc.exports.sign(payloadHex)` → probe_gateway frida 调用 | PASS | Python 用 `exports_sync.sign(body.hex())` 并有 `exports.sign` 回退；返回 str/list 均可处理 |
| dump_traffic 帧 → field_map.frame.order | PASS（标 medium） | 布局为假设，三份配置均标注"必须真实字节校准" |
| 三个 frida JS 语法 | PASS | `node --check` 全部无报错 |
| 手册命令 vs 脚本 --help | PASS | 参数逐一核对一致（修复后新增 --save-raw 已同步手册） |
| build 模式回归 | PASS | 修复后 build 仍正常输出 body_len=34 |

## 交接

- 工具链现已端到端对齐：外部输入 → 提取 → 校验 → 发包（含签名注入）→ 响应落盘 → 价格判定。
- 硬阻塞仍为外部输入（root arm64 真机 / 抓包 / capture.json 三选一），未因本次审查改变。
- 所有修复已同步 GitHub `c1e13cd`；仓库工作区干净。
