# 调研报告：`wangbin100608-eng/dfm-dynamic-build`（公开后完整分析）

- 调研时间：2026-11-27（UTC，本地授权沙箱）。
- 目标仓库：<https://github.com/wangbin100608-eng/dfm-dynamic-build>（GitHub API id `1470377954`）。
- 一手资料范围：GitHub REST API（`repo`/`releases`/`tags`/`branches`/`events`/`git trees`）、`git fetch && git reset --hard origin/main`、raw.githubusercontent.com 原始文件、本地 README/源码/commit/tag。未用二手博客。
- 本地仓库：`/root/三角洲/dfm-dynamic-build`，已更新到 `main@91ff0c3`（`Add gateway key analysis: exhaustive static/emulation paths ruled out`，2026-11-25T14:50:07Z）。
- 重要更正：此前报告 `research-dfm-dynamic-build.md` 记录的是仓库公开前 404 状态；本次抓到 `PublicEvent`（2026-11-24T15:44:30Z，[Events API](https://api.github.com/users/wangbin100608-eng/events/public?per_page=100)）与 repo API HTTP 200，确认仓库已公开。本报告替代旧结论。

---

## 一、结论摘要

1. **项目是什么**：中文名《DFM 国服官服 APK 动态编译 / 分析工具链》，是对《三角洲行动》国服官服 `com.tencent.tmgp.dfm` APK 的一套逆向研究与重打包工具链；产物包括 APK 抓取、元信息提取、apktool/jadx 反编译、Frida + mitmproxy 动态 hook、签名 RPC、请求重放、重签名打包，以及针对 UE4 私有网关/protobuf CS 消息的探针和 Unicorn 无设备模拟工具。[README.md:1-19](/root/三角洲/dfm-dynamic-build/README.md#L1-L19)

2. **"dynamic build" 的确切含义**：不是 Android 动态加载模块、不是运行时生成代码、也不是热更新。作者在 README 明确定义：指「反编译 → hook 运行时 → 还原签名/接口 → 重放验证 → 重签名打包」的完整动态分析闭环；不把官服客户端改造成可用第三方客户端。[README.md:21-35](/root/三角洲/dfm-dynamic-build/README.md#L21-L35) 随研究推进，仓库后期新增第二类"动态"能力：用 Unicorn 指令级模拟 CPU 直接执行 `libUE4.so` 机器码（"无设备动态反编译"），在纯 Linux 服务器上观察 native 函数运行时行为；这是对真机 Frida 的补充，而非 Android 动态加载。[tools/emu/README.md:1-7](/root/三角洲/dfm-dynamic-build/tools/emu/README.md#L1-L7)、[reports/DYNAMIC_EMULATION.md:6-13](/root/三角洲/dfm-dynamic-build/reports/DYNAMIC_EMULATION.md#L6-L13)

3. **核心目标/问题**：定位"哈弗币购买战备/弹药"的游戏接口，解决"能否不进游戏直接调接口读商品信息/模拟购买"的问题。结论是该接口不走 REST URL，而是 UE4 自研网关 + protobuf CS 消息（`CSMallBuyReq/Res` 等）+ `cmd_id/seq_id`；字段号、网关地址、会话密钥、设备指纹、TSS 签名均依赖真实客户端运行时，纯静态无法生成合法请求。[reports/HAVAL_PURCHASE_API.md:25-41](/root/三角洲/dfm-dynamic-build/reports/HAVAL_PURCHASE_API.md#L25-L41)、[reports/HAVAL_PURCHASE_API.md:121-134](/root/三角洲/dfm-dynamic-build/reports/HAVAL_PURCHASE_API.md#L121-L134)

4. **技术栈**：Bash 编排、Python（requests/frida-tools/mitmproxy；Unicorn+pyelftools+capstone）、Frida JS（Java 层 hook、native Interceptor、RPC）、apktool/jadx/apksigner/aapt/zipalign/keytool、mitmdump；手写 protobuf wire 编解码、按配置组装网关帧。[README.md:83-99](/root/三角洲/dfm-dynamic-build/README.md#L83-L99)、[tools/probe/probe_gateway.py:44-57](/root/三角洲/dfm-dynamic-build/tools/probe/probe_gateway.py#L44-L57)

5. **仓库规模与状态**：GitHub API `size: 783` KB、language Python、默认分支 main；6 个 commit，0 tag、0 release（API 空数组）。本地检出约 2.9 MB（不含 .git），主体是两份 DEX 字符串池（`classes.dex.strings.txt` 73,379 行、`classes2.dex.strings.txt` 34,470 行）与报告；APK/so/构建产物被 `.gitignore` 排除。[repo API](https://api.github.com/repos/wangbin100608-eng/dfm-dynamic-build)、[.gitignore:1-10](/root/三角洲/dfm-dynamic-build/.gitignore#L1-L10)

6. **与 `df-browse-decompiled` 的关系**：同一作者、同属三角洲行动主题、时间上连续（后者创建于 11-23，前者 11-24），但**代码层无交叉引用**（全仓 grep `df-browse|DeltaInventory|wasm|playable` 无命中）。关系停在"同一逆向工程工作流的上/下游题材"：本仓攻游戏 client/网关协议与 APK 重编译，另一仓做物资/背包视觉识别与本地 Android 应用；两者都围绕同一游戏数据生态，但没有导入/依赖/共享模块证据。详见第七节。

---

## 二、仓库元信息与历史（一手证据）

| 项 | 值 | 来源 |
|---|---|---|
| 是否公开 | 本次 `repo` API HTTP 200，`private:false`, `visibility:"public"` | [repo API](https://api.github.com/repos/wangbin100608-eng/dfm-dynamic-build) |
| 创建 / 推送 | `created_at 2026-11-24T15:44:30Z` / `pushed_at 2026-11-25T14:50:08Z` | 同上 |
| 默认分支 / 语言 / 大小 | `main` / Python / 783 KB | 同上 |
| tag / release | 均无（API 返回 `[]`） | [tags](https://api.github.com/repos/wangbin100608-eng/dfm-dynamic-build/tags)、[releases](https://api.github.com/repos/wangbin100608-eng/dfm-dynamic-build/releases) |
| 公开事件 | `PublicEvent` 2026-11-24T15:44:30Z | [Events API](https://api.github.com/users/wangbin100608-eng/events/public?per_page=100) |

commit 序列（`git log --reverse`，全部作者 wangbin100608-eng）：

1. `265fa07` 2026-11-24 `Add HAVAL purchase API reverse-engineering + gateway probe toolkit` —— 初始提交，33 文件，约 112k 行，含 README、全部脚本、probe 工具、历史报告与 dex 字符串池。[本地 git 历史](/root/三角洲/dfm-dynamic-build)
2. `5556084` 2026-11-25 `Add environment record for new workstation 45.63.100.185` —— 记录 Vultr Hyper-V 无 `/dev/kvm`、无 ashmem，模拟器不可行。
3. `ee21753` 2026-11-25 `Add Unicorn-based no-device dynamic emulation toolkit + verified findings` —— 新增 tools/emu 8 个文件与实测报告（约 1039 行）。
4. `bf60fc9` 2026-11-25 `Extract protobuf field sets and inferred field numbers from serialization code` —— 新增 `dyn_field_extract.py`、`extract_field_sets.py` 与突破报告。
5. `63b7d73` 2026-11-25 `Add extracted protobuf field data (field_sets + inferred field map)` —— 落盘 `field_sets.json`、`field_map.inferred.json`。
6. `91ff0c3` 2026-11-25 `Add gateway key analysis: exhaustive static/emulation paths ruled out` —— 当前 HEAD，新增网关钥匙全路径排查。

raw 一致性校验（SHA256 本地==raw，均 HTTP 200）：`README.md`、`reports/HAVAL_PURCHASE_API.md`、`tools/probe/probe_gateway.py`、`tools/emu/emu_native_trace.py`。示例：[raw README](https://raw.githubusercontent.com/wangbin100608-eng/dfm-dynamic-build/main/README.md)。

---

## 三、项目定位：解决什么问题、什么场景用

### 3.1 场景与目标样本

- 目标：三角洲行动国服官服 `com.tencent.tmgp.dfm`，版本 `1.201.1035.13`（当前抓取，约 1.3GB），同时保留历史 `1.201.37119.49`（versionCode 2362，1.51GiB，SHA256 前缀 `1ce71a21…f44a`）的深度报告用于交叉验证。[README.md:3-6](/root/三角洲/dfm-dynamic-build/README.md#L3-L6)、[reports/SHA256SUMS.txt](/root/三角洲/dfm-dynamic-build/reports/SHA256SUMS.txt#L1)
- APK 来源：`df.qq.com` 官网移动页 → 应用宝 CDN 直链；下载脚本带重试、断点续传、SHA256 记录。[scripts/00_fetch_apk.sh:2-18](/root/三角洲/dfm-dynamic-build/scripts/00_fetch_apk.sh#L2-L18)
- 历史样本结构：960 个 zip 条目，`classes.dex` 11.78MB、`classes2.dex` 5.09MB、`lib/arm64-v8a/libUE4.so` 535.58MB（UE4 游戏核心/protobuf/经济系统）、`assets/main.obb.png` 1326MB（伪装 PNG 的 OBB）、90 个 so。[reports/REPORT.md:9-31](/root/三角洲/dfm-dynamic-build/reports/REPORT.md#L9-L31)、[reports/zip_listing.txt:3](/root/三角洲/dfm-dynamic-build/reports/zip_listing.txt#L3)、[reports/zip_listing.txt:68](/root/三角洲/dfm-dynamic-build/reports/zip_listing.txt#L68)、[reports/zip_listing.txt:118](/root/三角洲/dfm-dynamic-build/reports/zip_listing.txt#L118)

### 3.2 它要回答的实际问题

1. 官服 APK 的签名、Manifest、DEX/SO 结构是什么？（静态信息提取）
2. HTTPS 请求如何抓明文？native 层 body 加密如何捞明文？签名函数在哪？（Frida hook）
3. 哈弗币购买装备/弹药走哪个接口？消息名、字段、签名机制是什么？（协议逆向）
4. 没有 root 真机、没有 KVM 的服务器上还能否做"动态"分析？（Unicorn 指令级模拟）
5. 拿到字段号和会话后，能否离线构造并发送请求验证？（probe 原型；缺参拒绝发送）

### 3.3 明确的能力边界（作者自己写的工程事实）

- 重签名包无法通过 ACE 反作弊登录官服；工具链目标是本地分析，不是造第三方客户端。[README.md:25-34](/root/三角洲/dfm-dynamic-build/README.md#L25-L34)
- 模拟器路线失败：REDroid 缺 ashmem、QEMU/KVM 无嵌套虚拟化，且 ACE + 设备指纹使模拟器登录官服不可行；动态参数导出需已 root 真机。[README.md:238](/root/三角洲/dfm-dynamic-build/README.md#L238)、[reports/ENVIRONMENT.md:26-38](/root/三角洲/dfm-dynamic-build/reports/ENVIRONMENT.md#L26-L38)

---

## 四、技术架构：核心模块、类/函数、数据流、关键算法

仓库可以分为四层：静态编译层（Bash 脚本）、动态 hook 层（Frida JS + Python 重放）、协议探针层（Python 网关原型 + Frida descriptor/traffic 脚本）、无设备模拟层（tools/emu）。

### 4.1 静态编译/反编译层（scripts/00-02、run_all.sh）

| 文件 | 机制 | 关键位置 |
|---|---|---|
| `00_fetch_apk.sh` | `curl -L --retry 5 -C -` 断点续传下载官网 CDN APK；`sha256sum` 写入 `reports/apk_sha256.txt` | [L6-L18](/root/三角洲/dfm-dynamic-build/scripts/00_fetch_apk.sh#L6-L18) |
| `01_meta.sh` | SDK build-tools 的 `aapt dump badging/permissions/xmltree` + `apksigner verify --print-certs` + `unzip -l` 生成 dex/so 清单 | [L13-L26](/root/三角洲/dfm-dynamic-build/scripts/01_meta.sh#L13-L26) |
| `02_decompile.sh` | `java -jar tools/apktool.jar decode` 产出 smali；解压/查找 jadx 后 `-d build/jadx` 产出 Java；从 Java 源码正则提取 URL 到 `reports/dex_urls.txt` | [L13-L31](/root/三角洲/dfm-dynamic-build/scripts/02_decompile.sh#L13-L31) |
| `run_all.sh` | 一键只跑上述不依赖真机的静态三步 | [L1-L15](/root/三角洲/dfm-dynamic-build/scripts/run_all.sh#L1-L15) |

产物约定：`build/apktool/`（smali + 资源）、`build/jadx/`（Java）、`reports/{apk_meta.txt,signature_cert.txt,manifest.xml,dex_urls.txt}`。[README.md:121-127](/root/三角洲/dfm-dynamic-build/README.md#L121-L127)

### 4.2 动态 hook 层（scripts/03-07、08、09）

- **SSL Pinning bypass**（`03_hook_ssl.js`）：`Java.perform` 内三路 hook —— 替换 `com.android.org.conscrypt.TrustManagerImpl.verifyChain` 返回未信任链；`Java.registerClass` 注册空实现 `X509TrustManager` 并劫持 `SSLContext.init`；hook `okhttp3.CertificatePinner.check/check$okhttp`；hook `WebViewClient.onReceivedSslError` 调 `handler.proceed()`。每路 try/catch，失败只打印不静默。[scripts/03_hook_ssl.js:6-62](/root/三角洲/dfm-dynamic-build/scripts/03_hook_ssl.js#L6-L62)
- **native libcurl 明文捕获**（`04_hook_libcurl.js`）：定义 `CURLOPT_URL=10002`、`POSTFIELDS=10015`、`POSTFIELDSIZE=60`、`HTTPHEADER=10023`；`Module.findExportByName` 对多模块名模式 `/UE4|libcurl|gamemaster|tapsdk|curl/i` 扫描 `curl_easy_setopt` 变体，`Interceptor.attach` 在 `onEnter` 按 opt 打印 URL/BODY（截断 2000 字符）；对 so 延迟加载做 30 次 1 秒轮询。README 明确"拿不到导出时打印未导出"。[scripts/04_hook_libcurl.js:9-62](/root/三角洲/dfm-dynamic-build/scripts/04_hook_libcurl.js#L9-L62)、[README.md:160-169](/root/三角洲/dfm-dynamic-build/README.md#L160-L169)
- **MidasPay 观察**（`05_hook_midas.js`）：`Java.enumerateLoadedClasses` 扫 `/midas|pay/i`；占位已实证回填为 `com.pay.api.APPayGameService` 的 `LaunchMp/setCommParams/startMpNetWork`，遍历 overloads 打印入参与返回值。[scripts/05_hook_midas.js:11-46](/root/三角洲/dfm-dynamic-build/scripts/05_hook_midas.js#L11-L46)、[reports/HOOK_TARGETS.md:7-17](/root/三角洲/dfm-dynamic-build/reports/HOOK_TARGETS.md#L7-L17)
- **签名 RPC**（`06_sign_rpc.js`）：导出 `rpc.exports.findSign/sign/version`；`findSign` 枚举类加载名匹配 `/sign|crypto|signutil|aputil|security|signhelper/i` 帮助回填 `TARGET_CLASS/TARGET_METHOD`；`sign(params)` 在 `Java.perform` 中调用目标方法现算签名。占位为 `com.tencent.midas.comm.APUtil.getSign`。[scripts/06_sign_rpc.js:9-51](/root/三角洲/dfm-dynamic-build/scripts/06_sign_rpc.js#L9-L51)
- **重放**（`07_replay.py`）：Frida `get_device_manager().attach(device)` 或 `get_usb_device()`，attach 包名，加载 `scripts/06_sign_rpc.js` 调 `script.exports.sign(body)`；再 `requests.post(url, data=body, headers={Content-Type, User-Agent: okhttp/4.9.3, sign, ts, nonce})` 打印状态码和响应前 4000 字符。[scripts/07_replay.py:17-50](/root/三角洲/dfm-dynamic-build/scripts/07_replay.py#L17-L50)
- **抓包/重打包**（`08_capture.sh`、`09_rebuild.sh`）：mitmdump 写 `reports/capture/flow.mitm`；`keytool` 生成 debug.jks → `zipalign -f -p 4` → `apksigner sign --v1-signing-enabled true --v2-signing-enabled true` → 产物 `build/rebuilt/dfm_rebuilt_signed.apk`。[scripts/08_capture.sh:6-13](/root/三角洲/dfm-dynamic-build/scripts/08_capture.sh#L6-L13)、[scripts/09_rebuild.sh:13-33](/root/三角洲/dfm-dynamic-build/scripts/09_rebuild.sh#L13-L33)

数据流：设备代理/mitmdump 拿网络流 → Frida 绕 SSL 与 hook native 拿明文 → 定位签名函数并 RPC 现算 → Python 重放验证 → zipalign/apksigner 重打包（仅本地分析）。[README.md:130-199](/root/三角洲/dfm-dynamic-build/README.md#L130-L199)

### 4.3 协议探针层（tools/probe）——数据流与算法

核心文件 `probe_gateway.py`（627 行，纯标准库）：

1. **protobuf wire 层**：`WIRE_VARINT=0/FIXED64=1/LEN=2/FIXED32=5`；`encode_varint/decode_varint` base-128 非 zigzag，负值按 64 位补码 10 字节；`zigzag_encode/decode`；`encode_field` 生成 tag=`(number<<3)|wire` 并按 wire 编码值；`decode_raw` 以 `field/wire/value/hex` 打印，LEN 字段尝试 UTF-8 与递归嵌套解析（标注 low confidence）。[tools/probe/probe_gateway.py:44-57](/root/三角洲/dfm-dynamic-build/tools/probe/probe_gateway.py#L44-L57)、[L68-L211](/root/三角洲/dfm-dynamic-build/tools/probe/probe_gateway.py#L68-L211)
2. **配置驱动消息构造**：`FieldSpec.from_dict` 把 JSON 字段（name/number/wire/value/confidence/evidence）转对象；`MessageBuilder.from_config(cfg, name)` 从 `field_map.json.messages.<name>` 装配；`build(overrides)` 对未设置字段跳过，字段号 `null` 时记录 `BLOCKED` 而不是臆造。[tools/probe/probe_gateway.py:239-304](/root/三角洲/dfm-dynamic-build/tools/probe/probe_gateway.py#L239-L304)
3. **帧构造**：`build_frame` 按 `frame.order` 处理 `int/bytes/length` 元素；`_resolve_source` 支持 `@body`、`session.key`、`config.key`、`literal:`；`length` 元素第二遍回填其覆盖区间长度（默认 little-endian 4 字节）。[tools/probe/probe_gateway.py:320-399](/root/三角洲/dfm-dynamic-build/tools/probe/probe_gateway.py#L320-L399)
4. **会话/签名外部注入**：`REQUIRED_SESSION_KEYS=("cmd_id","seq_id")`；`validate_session` 检查签名/seeds/session_key/device_fingerprint/uin；`obtain_signature` 的 `file` 模式读 `capture.json.signature_hex`，`frida` 模式 attach 后调用外部 JS 的 `rpc.exports.sign(body.hex())`。[tools/probe/probe_gateway.py:440-495](/root/三角洲/dfm-dynamic-build/tools/probe/probe_gateway.py#L440-L495)
5. **CLI 安全闸门**：`--mode build/send/decode`；`send` 在 socket 连接前检查 `gateway.host/port` 与会话，缺参打印"拒绝臆造地址"并 `return 2`。[tools/probe/probe_gateway.py:502-513](/root/三角洲/dfm-dynamic-build/tools/probe/probe_gateway.py#L502-L513)、[L599-L606](/root/三角洲/dfm-dynamic-build/tools/probe/probe_gateway.py#L599-L606)

配套 Frida 脚本：

- `find_descriptor.js`：目标是运行期从 `google::protobuf::DescriptorPool` 导出 `cs_mall.proto` 的 `FileDescriptorProto`，给出字段名+字段号+类型。策略 A 检测 `generated_pool`/`FindFileByName` C++ 导出符号但承认 `std::string` ABI 构造复杂；策略 C hook `CodedInputStream::ReadTag` 记录实际解析 tag（只能看到已发送字段）；导出 `rpc.exports.dump/listFiles`。字段解析用自写 varint + DescriptorProto wire 解析（message_type=4、name=1、field=2、number=3）。[tools/probe/find_descriptor.js:1-23](/root/三角洲/dfm-dynamic-build/tools/probe/find_descriptor.js#L1-L23)、[L61-L133](/root/三角洲/dfm-dynamic-build/tools/probe/find_descriptor.js#L61-L133)、[L135-L242](/root/三角洲/dfm-dynamic-build/tools/probe/find_descriptor.js#L135-L242)
- `dump_traffic.js`：hook `UDFMGameTss::SendTssData`@0x5c32655 与 `TssSDKOnRecvSignature`@0x4d7c3de（native Interceptor），并 hook libc `send/recv` 抓帧；明确标注 0x15f9xxxx 段是 JS(WebPack) 数据字符串而非函数入口；dump 到 `/data/local/tmp/dfm_dump/*.bin+.json`。[tools/probe/dump_traffic.js:1-21](/root/三角洲/dfm-dynamic-build/tools/probe/dump_traffic.js#L1-L21)、[L31-L37](/root/三角洲/dfm-dynamic-build/tools/probe/dump_traffic.js#L31-L37)、[L85-L194](/root/三角洲/dfm-dynamic-build/tools/probe/dump_traffic.js#L85-L194)
- 配置模板：`field_map.example.json` 记录消息名/字段名 so 偏移与 high/medium/unknown 可信度，所有 `number:null`、网关 `null`；`capture.example.json` 的 cmd_id/seq_id/signature_hex/设备指纹等全为 `null`。[tools/probe/field_map.example.json:2-6](/root/三角洲/dfm-dynamic-build/tools/probe/field_map.example.json#L2-L6)、[L52-L107](/root/三角洲/dfm-dynamic-build/tools/probe/field_map.example.json#L52-L107)、[tools/probe/capture.example.json:2-19](/root/三角洲/dfm-dynamic-build/tools/probe/capture.example.json#L2-L19)

### 4.4 无设备模拟层（tools/emu）——关键算法

| 脚本 | 机制 | 关键位置 |
|---|---|---|
| `elf_util.py` | `ELFMapper` 解析 AArch64 ELF 的 PT_LOAD 段与 `.dynsym`；`va(file_offset)` 完成文件偏移→虚拟地址；`map_into(uc)` 把段写进 Unicorn 内存（base `0x100000000`），映射 2MB 栈 | [tools/emu/elf_util.py:26-101](/root/三角洲/dfm-dynamic-build/tools/emu/elf_util.py#L26-L101) |
| `emu_native_trace.py` | 注册 `UC_HOOK_CODE`/`UC_HOOK_MEM_INVALID`/`UC_HOOK_INTR`，capstone 逐指令反汇编，记录地址/mnemonic/op_str/x0；设置 x0-x3 等初值、SP、LR 哨兵 `0xdead0000`；`uc.emu_start(start,end,count)` 后 dump PC/LR/寄存器/栈 | [tools/emu/emu_native_trace.py:29-33](/root/三角洲/dfm-dynamic-build/tools/emu/emu_native_trace.py#L29-L33)、[L75-L144](/root/三角洲/dfm-dynamic-build/tools/emu/emu_native_trace.py#L75-L144) |
| `emu_descriptor.py` | 路径 A：在 so 中消息名附近 ±8KB 滑窗扫描疑似 `FileDescriptorProto` blob，按 descriptor.proto 字段号（FileDescriptorProto.message_type=4、DescriptorProto.name/field=1/2、FieldDescriptorProto.name/number/type=1/3/5）解析；路径 B：Unicorn 模拟 `CodedInputStream::ReadTag`，从 x0 序列反推 field number | [tools/emu/emu_descriptor.py:34-83](/root/三角洲/dfm-dynamic-build/tools/emu/emu_descriptor.py#L34-L83)、[L94-L147](/root/三角洲/dfm-dynamic-build/tools/emu/emu_descriptor.py#L94-L147)、[L150-L180](/root/三角洲/dfm-dynamic-build/tools/emu/emu_descriptor.py#L150-L180) |
| `find_xrefs.py` | 纯位运算解码 ADRP（`0x90000000` 掩码）与 ADD immediate；两遍扫描：先找指向目标页的 ADRP，再在 16 条指令窗内找 `ADD Rd,Rn,#imm` 且 `Rn==ADRP.Rd`、`imm==target_lo`，产出候选代码入口 | [tools/emu/find_xrefs.py:22-47](/root/三角洲/dfm-dynamic-build/tools/emu/find_xrefs.py#L22-L47)、[L61-L92](/root/三角洲/dfm-dynamic-build/tools/emu/find_xrefs.py#L61-L92) |
| `xor_string_harvest.py` | 滑动窗口把每字节 XOR 0x10，按可打印比例+常见英文片段打分；`--verify` 对给定词精确计数 XOR 编码与明文出现次数 | [tools/emu/xor_string_harvest.py:27-73](/root/三角洲/dfm-dynamic-build/tools/emu/xor_string_harvest.py#L27-L73)、[L88-L96](/root/三角洲/dfm-dynamic-build/tools/emu/xor_string_harvest.py#L88-L96) |
| `emu_string_decrypt.py` | 两种模式：直接 XOR 解码；或把输入写到栈、设 x0=input/x1=len/x2=out、`emu_start` 执行 so 内真实解密函数后读回输出 | [tools/emu/emu_string_decrypt.py:22-48](/root/三角洲/dfm-dynamic-build/tools/emu/emu_string_decrypt.py#L22-L48) |
| `extract_field_sets.py` | 从序列化函数反汇编里识别 `adrp`+`add` 加载字段名字符串、`ldr x1,[x20,#struct_off]` 取结构偏移；按结构偏移递增推断候选字段号；内置 4 个函数地址 `0xc4d3520/0xc4f6800/0xc514000/0xc506200` | [tools/emu/extract_field_sets.py:23-50](/root/三角洲/dfm-dynamic-build/tools/emu/extract_field_sets.py#L23-L50) |
| `dyn_field_extract.py` | Unicorn 执行序列化函数，hook BL 前读 x2 指向字符串与 w1 值，记录 `FIELD` 事件；同时记录 `mov` 立即数候选 | [tools/emu/dyn_field_extract.py:24-76](/root/三角洲/dfm-dynamic-build/tools/emu/dyn_field_extract.py#L24-L76) |

实测结果（作者报告）：`_Znwm`（operator new thunk，vaddr `0xab12f98`）被成功模拟：thunk `mov w1,wzr` → `b #0x1104b4034` → 序言 `str x21,[sp,#-0x30]!` 等；7 个 PT_LOAD 段映射成功，冒烟测试 `mov x0,#42` 通过。[reports/DYNAMIC_EMULATION.md:15-38](/root/三角洲/dfm-dynamic-build/reports/DYNAMIC_EMULATION.md#L15-L38)

---

## 五、"dynamic build" 的精确定义与机制拆解

用户问：是动态加载模块？动态生成代码？运行时构建？热更新？答案逐项如下：

- **不是动态加载模块**：仓库没有任何 `dlopen`/`Class.forName` 动态插件机制，也没把官服 APK 拆成按需加载模块；`build/` 只是反编译产物目录。[README.md:38-79](/root/三角洲/dfm-dynamic-build/README.md#L38-L79)
- **不是动态生成代码后编译运行**：没有代码生成器/模板引擎；"build" 指 APK 的构建/重打包（`zipalign`+`apksigner`）與分析产物生成。[scripts/09_rebuild.sh:21-33](/root/三角洲/dfm-dynamic-build/scripts/09_rebuild.sh#L21-L33)
- **不是热更新**：没有在线下发 patch/增量更新逻辑。唯一"下发"是游戏服务端在登录响应里下发网关 URL（这是目标游戏的机制，不是本工具的机制）。[reports/GATEWAY_KEY_ANALYSIS.md:36-47](/root/三角洲/dfm-dynamic-build/reports/GATEWAY_KEY_ANALYSIS.md#L36-L47)
- **确切机制一（项目自称）**：README 原文定义"动态编译"=反编译→hook 运行时→还原签名/接口→重放验证→重签名打包的闭环，核心是"让 APP 真正跑起来，在运行时 hook 出明文请求与签名函数"。[README.md:34](/root/三角洲/dfm-dynamic-build/README.md#L34)、[README.md:130-132](/root/三角洲/dfm-dynamic-build/README.md#L130-L132)
- **确切机制二（后期新增）**：Unicorn 指令级模拟，即把 ARM64 机器码加载进模拟 CPU 逐指令执行，观察运行时值。这是"无设备动态反编译/动态执行"，用来补静态反汇编看不到运行时计算值的缺口，尤其针对 protobuf 字段号、字符串解密、签名中间结果。[tools/emu/README.md:3-7](/root/三角洲/dfm-dynamic-build/tools/emu/README.md#L3-L7)、[reports/DYNAMIC_EMULATION.md:6-13](/root/三角洲/dfm-dynamic-build/reports/DYNAMIC_EMULATION.md#L6-L13)

因此，`dfm-dynamic-build` 中的 "dynamic build" 是作者自定义的逆向工程术语，应理解为"以动态分析驱动的 APK 反编译/重编译工作流"，而非软件工程里的动态构建/热更新概念。

---

## 六、与 Delta Force / 三角洲行动的关系及关键研究发现

### 6.1 直接关系

目标明确是腾讯《三角洲行动》国服官服 `com.tencent.tmgp.dfm`，包名、下载直链、版本、`df.qq.com` 来源均在 README 与历史报告中写明。[README.md:3-6](/root/三角洲/dfm-dynamic-build/README.md#L3-L6)、[reports/REPORT.md:9-19](/root/三角洲/dfm-dynamic-build/reports/REPORT.md#L9-L19)

### 6.2 协议逆向的核心结论（带证据）

1. **接口形态**：不是 REST URL；DEX 17 条 `/api` 路径里无哈弗币购买端点（只有优惠券兑换 `/api/v2/%s/users/%s/coupons/%s` 与米大师支付 `/api/v1/%s/orders/%s/payment`）。游戏经济走 UE4 私有网关 protobuf CS 消息 + `cgi info:`/`requestCallback`/`cmd_id`/`seq_id`/`cs_gateway.pb.cpp`。[reports/HAVAL_PURCHASE_API.md:25-42](/root/三角洲/dfm-dynamic-build/reports/HAVAL_PURCHASE_API.md#L25-L42)、[reports/dex_paths.txt](/root/三角洲/dfm-dynamic-build/reports/dex_paths.txt)
2. **消息候选**：`pb.CSMallBuyReq`@`0x5b6cd50`、`CSMallBuyRes`@`0x5abd4ec`（`cs_mall.pb.cpp`@`0x5e33b45`，high）；`CSMarketBuyTRes`（medium）；`CSGetCurrencyReq/Res`、`CSCurrencyExchangeReq`、`CSCurrencyChangeNtf`（`cs_currency.pb.cpp`，high）。[reports/HAVAL_PURCHASE_API.md:46-63](/root/三角洲/dfm-dynamic-build/reports/HAVAL_PURCHASE_API.md#L46-L63)
3. **字段存在性**：`buy_currency_id`@`0x5992bb9`、`goods_id`@`0x5e3462d`、`buy_num`@`0x5a476ad`、`currency_id`@`0x5c203f2`、`bullet_gid`@`0x5be2c9c` 等已在 so 明文字符串池证实；字段号静态不可得。历史字段 `buy_item_id`/`buy_currency_itemid`/`equip_item_id`/`bullet_id` 当前版本 NOT_FOUND。[reports/HAVAL_PURCHASE_API.md:67-92](/root/三角洲/dfm-dynamic-build/reports/HAVAL_PURCHASE_API.md#L67-L92)
4. **XOR 0x10 结论翻转**：历史报告（旧版本）说 UE4 字符串整体 XOR 0x10；当前版本实测 `cmd_id`(明文3/XOR0)、`goods_id`(2/0)、`buy_price`(2/0)、`CSMallBuyReq`(1/0)、`currency_type`(3/0)、`bullet_gid`(1/0)，`Buy~ydyq|yju`→`Reinitialize` 只是 XOR 自反巧合。当前版本明文直接检索即可。[reports/HAVAL_PURCHASE_API.md:10-21](/root/三角洲/dfm-dynamic-build/reports/HAVAL_PURCHASE_API.md#L10-L21)、[reports/DYNAMIC_EMULATION.md:68-79](/root/三角洲/dfm-dynamic-build/reports/DYNAMIC_EMULATION.md#L68-L79)
5. **字段号突破（medium）**：修正 xref 扫描器（补 32 位 ADD `0x11000000` 与 LSL#12）后定位 `pb.CSMallBuyReq` 被 `0xc16fd30` 引用；对字段名 xref 定位序列化函数，按结构偏移递增推断字段号。得到 4 组候选：`LimitBuyReq`@`0xc4d3520`、`MallOrderReq`@`0xc4f6800`、`MarketTradeReq`@`0xc514000`、`BulletOpReq`@`0xc506200`；示例 `MallOrderReq` 的 currency=3/price=5/buy_num=6/order_id=8。作者自评可信度 medium（假设字段号=声明顺序），wire type 也需真机校准。[reports/PROTOBUF_FIELD_BREAKTHROUGH.md:6-16](/root/三角洲/dfm-dynamic-build/reports/PROTOBUF_FIELD_BREAKTHROUGH.md#L6-L16)、[L31-L57](/root/三角洲/dfm-dynamic-build/reports/PROTOBUF_FIELD_BREAKTHROUGH.md#L31-L57)、[L76-80](/root/三角洲/dfm-dynamic-build/reports/PROTOBUF_FIELD_BREAKTHROUGH.md#L76-L80)、[reports/field_map.inferred.json:180-220](/root/三角洲/dfm-dynamic-build/reports/field_map.inferred.json#L180-L220)
6. **网关"钥匙"全路径排查**：配置文件（grs_sdk_server_config.json、MSDKConfig.ini 等）只有华为推送/账号 SDK，无游戏网关；so 20 个域名中唯一游戏相关是 GCloud 下载域名；`server_addr/gate_ip` 等 8 类字段 0 命中；确证 `CSClientInfo.network/user_agent` 上报 → `CSAccountLoginRes.download_url` 动态下发网关；Unicorn 模拟拿签名失败（静态"函数偏移"实为字符串地址、签名依赖设备指纹/会话/时间戳）。结论：网关 IP、cmd_id/seq_id、TSS 签名、会话密钥只能真机运行时抓。[reports/GATEWAY_KEY_ANALYSIS.md:6-69](/root/三角洲/dfm-dynamic-build/reports/GATEWAY_KEY_ANALYSIS.md#L6-L69)
7. **签名体系**：TSS 安全 SDK（`UDFMGameTss::SendTssData`@`0x5c32655`、`TssSDKOnRecvSignature`@`0x4d7c3de`、`InitTss`/`SetUserInfo`）+ OpenSSL EVP/RSA/MD5/SHA256/AES-CBC；签名走 native，故策略是直接 RPC 调 native 现算而非复刻算法。[reports/HAVAL_PURCHASE_API.md:96-117](/root/三角洲/dfm-dynamic-build/reports/HAVAL_PURCHASE_API.md#L96-L117)、[reports/HOOK_TARGETS.md:33-37](/root/三角洲/dfm-dynamic-build/reports/HOOK_TARGETS.md#L33-L37)
8. **新增的运行时凭据（报告实证）**：`MSDK_GAME_ID=27808`、`MSDK_SDK_KEY=a5db475b7a92b0fcf3cf15b3133a6658`、`CAPTCHA_APPID=2043998276`；GRS 路由 `https://grs.dbankcloud.{com,cn,asia,eu}/grs/2.0/router`（HMS，非游戏网关）。[reports/GATEWAY_KEY_ANALYSIS.md:20](/root/三角洲/dfm-dynamic-build/reports/GATEWAY_KEY_ANALYSIS.md#L20)、[L71-77](/root/三角洲/dfm-dynamic-build/reports/GATEWAY_KEY_ANALYSIS.md#L71-L77)

### 6.3 本调研的本地复现/验证

- `python3 -m py_compile` 对 `probe_gateway.py`、全部 `tools/emu/*.py`、`scripts/07_replay.py` 全部 OK。
- `probe_gateway.py --summary` 正确打印 3 个消息及字段证据表；`--mode decode --raw-hex '080110012a03123456'` 输出 `field 1 varint 1 / field 2 varint 1 / field 5 len 3 hex=123456`。
- 用 `field_map.inferred.json` 构造 `MallOrderReq`：`--set currency=1 --set price=100 --set buy_num=2 --mode build` 得 `body_hex=1a0131 2a03313030 320132`，与 `reports/PROTOBUF_FIELD_BREAKTHROUGH.md:68` 报告一致。
- 默认配置 `--mode send` 因字段号 `null` 与网关 `null` 打印 BLOCKED 与"拒绝臆造地址"并退出码 2（闸门生效）。[tools/probe/probe_gateway.py:599-606](/root/三角洲/dfm-dynamic-build/tools/probe/probe_gateway.py#L599-L606)

---

## 七、与 `df-browse-decompiled` 的关系

一手资料：`df-browse-decompiled` 的 [repo API](https://api.github.com/repos/wangbin100608-eng/df-browse-decompiled)（`id 1468998789`，创建 2026-11-23T16:14:06Z，pushed 2026-11-26T15:01:43Z，size 137501 KB，HTML，GitHub Pages 开启）、[raw README](https://raw.githubusercontent.com/wangbin100608-eng/df-browse-decompiled/main/README.md)、[Git Tree API](https://api.github.com/repos/wangbin100608-eng/df-browse-decompiled/git/trees/main?recursive=1)（258 blobs，`truncated:false`）。

- **相同点**：同一 GitHub 账号 `wangbin100608-eng`；都以《三角洲行动》为题材；都做逆向/反编译；创建时间相差一天（df-browse 11-23、dfm-dynamic-build 11-24，[Events API](https://api.github.com/users/wangbin100608-eng/events/public?per_page=100) 显示两个仓库的 PublicEvent）。df-browse README 自述数据来自"原站 WASM `wasm_get_all_items()` 真实提取"、1663 件物资、DFPB v6 价格快照；本仓则针对官服 APK 的 native 核心 `libUE4.so` 和 protobuf 网关协议。
- **不同点/无直接依赖**：df-browse 是 Android 物资识别 + 背包优化应用（Kotlin/Compose + Rust core + OpenCV JNI + Room 9 表 + `playable/*.wasm` 原站反编译查看器），而 dfm-dynamic-build 是 APK 逆向工具链 + Frida/Unicorn/网关探针。对 dfm-dynamic-build 全仓执行 `grep -rinE 'df-browse|DeltaInventory|wasm_get_all_items|item-database|playable'` 无任何命中；反向 df-browse 的 README/树里也未提及本仓或 APK 协议逆向。
- **可推断的关系（标注为推断）**：同一作者对同一游戏的两条并行研究线——dfm-dynamic-build 偏"客户端/服务端协议与 APK 重编译"，df-browse-decompiled 偏"游戏数据/物资可视化与本地 Android 工具"。两者共享领域知识（物资、货币、商城）但**代码与数据没有导入关系**；不能声称一方依赖另一方。df-browse 的 `analysis/item-database.json`、`playable/assets/*.wasm` 与 dfm-dynamic-build 的 `reports/field_sets.json` 是各自独立产物。

---

## 八、安装/运行/使用（具体命令）

### 8.1 环境与依赖

README 要求：Linux（测试 Ubuntu 26.10）、JDK 17+、Android SDK build-tools 34（aapt/apksigner/zipalign/dexdump）、Python 3.10+；`pip install requests frida-tools mitmproxy`；动态部分需 root 真机/模拟器 + frida-server。[README.md:83-99](/root/三角洲/dfm-dynamic-build/README.md#L83-L99) Unicorn 工具另需 `pip3 install unicorn pyelftools capstone`。[tools/emu/README.md:58](/root/三角洲/dfm-dynamic-build/tools/emu/README.md#L58)

### 8.2 静态全流程（无需设备）

```bash
cd /root/三角洲/dfm-dynamic-build
cp env.example .env && source .env
bash scripts/00_fetch_apk.sh     # 下载 1.3GB APK + SHA256
bash scripts/01_meta.sh          # 元信息/证书/Manifest
bash scripts/02_decompile.sh     # apktool + jadx（需 tools/apktool.jar / jadx）
# 或一键：
bash scripts/run_all.sh
```

来源：[README.md:102-119](/root/三角洲/dfm-dynamic-build/README.md#L102-L119)、[scripts/run_all.sh:8-14](/root/三角洲/dfm-dynamic-build/scripts/run_all.sh#L8-L14)

### 8.3 动态 hook（root 设备）

```bash
# 模拟器示例（实际环境可能不可用，见 README:238）
docker run -itd --privileged -p 5555:5555 redroid/redroid:11.0.0-latest
adb connect 127.0.0.1:5555
adb push frida-server /data/local/tmp/ && adb shell "chmod +x /data/local/tmp/frida-server"
adb shell "/data/local/tmp/frida-server &"

# 抓包 + SSL bypass
bash scripts/08_capture.sh                                    # 终端 A
frida -H 127.0.0.1:5555 -f com.tencent.tmgp.dfm -l scripts/03_hook_ssl.js --no-pause  # 终端 B

# native 明文
frida -H 127.0.0.1:5555 -f com.tencent.tmgp.dfm -l scripts/04_hook_libcurl.js --no-pause

# 签名 RPC + 重放
frida -H 127.0.0.1:5555 -f com.tencent.tmgp.dfm -l scripts/06_sign_rpc.js --no-pause
python3 scripts/07_replay.py '<抓到的URL>' '{"goods_id":"..."}'

# 重签名（本地分析）
bash scripts/09_rebuild.sh
```

来源：[README.md:134-199](/root/三角洲/dfm-dynamic-build/README.md#L134-L199)

### 8.4 网关探针工作流（tools/probe）

```bash
cd /root/三角洲/dfm-dynamic-build/tools/probe
# 真机抓包 + descriptor 导出
adb shell 'mkdir -p /data/local/tmp/dfm_dump && chmod 777 /data/local/tmp/dfm_dump'
frida -U -f com.tencent.tmgp.dfm -l dump_traffic.js --no-pause
frida -U -f com.tencent.tmgp.dfm -l find_descriptor.js --no-pause
# Frida console: rpc.exports.dump('cs_mall.proto'); rpc.exports.listFiles()

cp field_map.example.json field_map.json
cp capture.example.json capture.json
# 编辑 field_map.json: gateway.host/port, messages.*.fields[].number, frame.order
# 编辑 capture.json:   cmd_id, seq_id, signature_hex, session_key_hex, device_fingerprint, uin

python3 probe_gateway.py --config field_map.json --capture capture.json \
  --message CSMallBuyReq --set goods_id=12345 --set buy_num=1 --mode build   # 离线预览
python3 probe_gateway.py --config field_map.json --mode decode --raw-hex '080110012a03123456'
python3 probe_gateway.py --config field_map.json --capture capture.json \
  --message CSGetCurrencyReq --set currency_id=1 --mode send                # 参数齐备后
```

来源：[tools/probe/README.md:28-131](/root/三角洲/dfm-dynamic-build/tools/probe/README.md#L28-L131)

### 8.5 Unicorn 无设备模拟

```bash
cd /root/三角洲/dfm-dynamic-build/tools/emu
unzip -j /path/to/dfm.apk lib/arm64-v8a/libUE4.so -d .
cp config.example.json config.json      # 编辑 so_path / function_offset / args
python3 emu_native_trace.py --so libUE4.so --offset 0xab12f98 --count 10   # 已验证 _Znwm
python3 xor_string_harvest.py --so libUE4.so --verify "cmd_id,goods_id,CSMallBuyReq"
python3 emu_string_decrypt.py --input-hex <密文> --xor 0x10
python3 emu_descriptor.py --so libUE4.so --scan
python3 extract_field_sets.py --so libUE4.so
```

来源：[tools/emu/README.md:34-58](/root/三角洲/dfm-dynamic-build/tools/emu/README.md#L34-L58)、[tools/emu/config.example.json:2-19](/root/三角洲/dfm-dynamic-build/tools/emu/config.example.json#L2-L19)

---

## 九、局限与质量评估

1. 仓库是"研究日志 + 原型"形态，不是产品化项目：README 有两个"## 8"章节（[L240](/root/三角洲/dfm-dynamic-build/README.md#L240)、[L258](/root/三角洲/dfm-dynamic-build/README.md#L258)）；`06_sign_rpc.js`/`07_replay.py` 仍有占位符；作者明确"缺参拒绝发送"。
2. 只提交报告和脚本，未提交 APK/so/反编译产物（`.gitignore` 排除），因此很多 so 偏移结论无法在仓库内独立复核，只能依据作者记录；本调研以"作者实证报告 + 代码一致性"采信。
3. 关键未完成项：字段号仅 medium 推断、wire type 未校准、网关地址/cmd_id/TSS 签名/会话密钥仍需真机；Unicorn 只跑通 `_Znwm`，目标签名函数入口未定位；`find_descriptor.js` 策略 A 未真正执行 C++ 符号调用。[reports/DYNAMIC_EMULATION.md:52-66](/root/三角洲/dfm-dynamic-build/reports/DYNAMIC_EMULATION.md#L52-L66)、[tools/probe/find_descriptor.js:135-155](/root/三角洲/dfm-dynamic-build/tools/probe/find_descriptor.js#L135-L155)
4. 环境记录含 VPS IP（`45.63.100.185`、`139.180.197.211`）与 MSDK key 等敏感字面量，均在作者报告中；本调研仅作事实记录，未做任何外部连接尝试。[reports/ENVIRONMENT.md:3-24](/root/三角洲/dfm-dynamic-build/reports/ENVIRONMENT.md#L3-L24)、[reports/GATEWAY_KEY_ANALYSIS.md:20](/root/三角洲/dfm-dynamic-build/reports/GATEWAY_KEY_ANALYSIS.md#L20)

---

## 十、来源索引

- GitHub API：[repo](https://api.github.com/repos/wangbin100608-eng/dfm-dynamic-build)、[tags](https://api.github.com/repos/wangbin100608-eng/dfm-dynamic-build/tags)、[releases](https://api.github.com/repos/wangbin100608-eng/dfm-dynamic-build/releases)、[branches](https://api.github.com/repos/wangbin100608-eng/dfm-dynamic-build/branches)、[events](https://api.github.com/users/wangbin100608-eng/events/public?per_page=100)、[df-browse repo](https://api.github.com/repos/wangbin100608-eng/df-browse-decompiled)、[df-browse tree](https://api.github.com/repos/wangbin100608-eng/df-browse-decompiled/git/trees/main?recursive=1)
- raw 文件：[README.md](https://raw.githubusercontent.com/wangbin100608-eng/dfm-dynamic-build/main/README.md)、[HAVAL_PURCHASE_API.md](https://raw.githubusercontent.com/wangbin100608-eng/dfm-dynamic-build/main/reports/HAVAL_PURCHASE_API.md)、[probe_gateway.py](https://raw.githubusercontent.com/wangbin100608-eng/dfm-dynamic-build/main/tools/probe/probe_gateway.py)、[emu_native_trace.py](https://raw.githubusercontent.com/wangbin100608-eng/dfm-dynamic-build/main/tools/emu/emu_native_trace.py)、[df-browse README](https://raw.githubusercontent.com/wangbin100608-eng/df-browse-decompiled/main/README.md)
- 本地仓库（完整路径见各节链接）：`/root/三角洲/dfm-dynamic-build`，HEAD `91ff0c3`。
- 本次交付文件：`/root/三角洲/research-dfm-dynamic-build-public.md`。
