# 去 ACE 反作弊重打包实验报告（2026-11-28）

## 目标
验证"去掉 ACE 后游戏能否在本机 x86_64 redroid 模拟器上运行/登录"。

## 关键发现：ACE 库不能物理删除

`libUE4.so` 的 DT_NEEDED 包含 `libtersafe.so` + `libtprt.so`；`libHttpDnsPlugin.so`/`libc++_shared.so` 也依赖 `libtprt.so`。物理删除 ACE so 会导致 `UnsatisfiedLinkError`。

## 最终 patch 方案（4 次迭代）

| 版本 | 改动 | 结果 |
|---|---|---|
| v1 | GameApplication 父类改 Application | VerifyError（构造函数仍引用 AceApplication） |
| v2 | 恢复父类 + 注释 AceApplication 的 initialize 调用 | VerifyError（`move-result` 无源，寄存器不平衡） |
| v3 | 恢复 initialize 调用 + 注释 clinit 的 loadLibrary("tprt") + 删 ACE so | UnsatisfiedLinkError（libHttpDnsPlugin 依赖 libtprt） |
| **v4** | **恢复全部 90 个 so + clinit 不 loadLibrary + initialize 桩返回 0** | **成功进入 GameActivity，无 SIGILL/FATAL** |

最终 patch 点（`noace-work/smali/com/ace/gshell/AceApplication.smali`）：
- `<clinit>`：`const-string "tprt"` + `System.loadLibrary` 注释 → ACE native 不主动加载
- `initialize(...)`：native 方法改为普通方法 `return 0` → Java 层认为 ACE 初始化成功
- 保留所有 so 文件 → 满足 UE4 等库的 DT_NEEDED 依赖

## 实测结果

| 项 | 原版游戏 | 去ACE版 v4 |
|---|---|---|
| 启动到 PermissionActivity | ✅ | ✅ |
| 进入 GameActivity | ❌ SIGILL 崩溃 | ✅ **进程存活，无 FATAL** |
| 主线程状态 | 崩溃 | 存活但卡在 futex 等待（utime 恒定 11/21，CPU 0.68%） |
| native 栈 | Undefined instruction 0x5ea1b801 | `libndk_translation::RunGuestSyscallImpl`（解释执行 syscall） |

**截图**：`noace-screen.png` / `noace-screen2.png`（显示 Android 全屏提示 overlay，游戏画面未呈现）。

## 结论

1. **去 ACE 确实消除了 SIGILL 崩溃**——ACE 的 Java 层初始化触发了那条问题指令，禁用后此问题消失。这推翻了之前"去 ACE 无用"的判断。
2. 但游戏**仍未进入主界面**：进程存活但主线程卡死在 native 初始化/futex 等待，CPU 空闲，3 分钟无推进。
3. 即使游戏能跑起来，ACE 服务端校验仍在（设备指纹/TSS 签名已无法由禁用本地 ACE 绕过）——本机仍无法产生让服务端信任的交易请求。
4. 产物：`dfm-apk/noace-signed.apk`（1.62GB，self-sign）+ `noace-work/`（重打包工作目录）。

## 边界
- 未发包、未连游戏服务器
- 未碰生产实例（在独立 redroid-x86-test 容器测试）
