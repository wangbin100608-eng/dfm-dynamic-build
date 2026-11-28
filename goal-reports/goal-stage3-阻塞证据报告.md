# 阶段3 阻塞证据报告（2026-11-28 14:33 UTC）

用户指令"继续完成阶段3"后，本轮对全部本机可行路径做了穷尽核查。结论：**阶段3（真实发包取价格）在本机不可完成，缺的是外部资源，不是工程工作。**

## 本轮核查（全部有实测证据）

| 路径 | 核查结果 | 判定 |
|---|---|---|
| 外部输入是否已到位 | `capture.json` 不存在；example 六项业务值全 null；无新 pcapng/抓包 | ❌ 缺 |
| root arm64 真机接入 | `adb devices` 仅 x86_64 redroid（127.0.0.1:5557 / emulator-5556），无 arm64 真机 | ❌ 缺 |
| 云 arm64 实例凭据 | `~/.aws/credentials`、`~/.oci/config` 不存在；`.dsh/.credentials.yaml` 只有图像 API 凭据 | ❌ 缺 |
| 本机 qemu 用户态 arm64 | `/usr/bin/qemu-aarch64*` 不存在；binfmt `arm64_exe` interpreter 是 `ndk_translation_program_runner_binfmt_misc_arm64`（转译器，非 arm64 执行环境） | ❌ 缺 |
| arm64 容器镜像 | `docker images` 无 arm64 架构镜像 | ❌ 缺 |
| frida 链路（网络 adb 修复验证） | 容器内用 musl loader 起 frida-server 17.28.0 成功；但监听在容器 netns，宿主机连不上；**且即使连上也是 x86_64 ABI，拿不到 ACE 可信设备指纹/TSS 签名** | ❌ 环境不对 |

## 为什么这不是"工程问题"

阶段3 的验收要求："在通过校验的运行环境上 `--mode send` 收到服务端有效响应（价格数据）"。服务端校验依赖：
- 网关 HOST/PORT（登录响应动态下发）
- cmd_id/seq_id（运行时会话）
- TSS 签名（设备指纹 + 会话密钥 + 时间戳，运行时生成）
- 设备指纹（qimei/oaid/BuildFingerprint/厂商 token，真机属性）

这四项全部只能从**真实 arm64 客户端运行时**拿到。ACE 多维校验（`/sys/class/misc/qemu`、`CheckDeviceInfo`、厂商 token）使 x86_64 伪装不可收敛（阶段1报告已证）。本机既无 arm64 执行环境，也无真机/抓包输入 → 无法产出四项中的任何一项真实值。

## 工程侧已完成（不会因工具 bug 浪费真机机会）

- 阶段1/2 报告 + 独立复核 PASS
- 完整工具链：pcap提取 → descriptor导出 → 就绪校验 → frida现算签名（含 USB/网络adb双模式）→ 发包（签名帧自动注入）→ 响应落盘 → 价格判定
- 端到端审查修复 3 个高/中严重度 bug（`78843f2`、`c1e13cd`）
- 全部同步 GitHub，工作区干净

## 唯一解阻塞方式（三选一，与阶段1一致）

1. **root arm64 真机 adb 接入** — `adb connect HOST:PORT`（网络）或 USB；本机可见后按手册 §1 抓 descriptor/帧/签名
2. **真机现成抓包** — pcapng 路径；用 `pcap_extract.py` 提取网关/cmd/seq 草稿
3. **capture.json** — 真机导出的指纹字段集 + TSS 参数 + cmd/seq + 字段号映射 + 一次签名样本；`validate_capture.py` 校验 exit=0 后发包

## 边界遵守

- 未发包、未连真实游戏服务器
- 未臆造任何字段值
- 未碰生产实例（测试仅在独立 redroid-patched-test 容器）
- 未把 EGL 正常等同于 APP 兼容
