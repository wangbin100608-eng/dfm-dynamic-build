# 大体积二进制产物清单（未上传 GitHub，超过 100MB 单文件限制）

本清单记录路径、大小、SHA256 与重建命令。需要时可按重建命令再生。

| 文件 | 大小(字节) | SHA256 | 重建/来源 |
|---|---|---|---|
| `./dfm-apk/gadget-signed.apk` | 1636922723 | `8be81261d47a3c53...` | apktool b + apksigner（分支实验产物，可由原APK重做） |
| `./dfm-apk/gadget-raw.apk` | 1636846853 | `a4ae02b771a0d76c...` | apktool b + apksigner（分支实验产物，可由原APK重做） |
| `./dfm-apk/gadget-aligned.apk` | 1636837093 | `927d9541e92a5205...` | apktool b + apksigner（分支实验产物，可由原APK重做） |
| `./dfm-apk/dfm-official-1.201.37119.49.apk` | 1625586573 | `1ce71a21bcd8d523...` | **已删除(2026-11-28)**；重建: `scripts/00_fetch_apk.sh`（官网直链，EAGLECFG.androidURL） |
| `./dfm-apk/gadget-work/assets/main.obb.png` | 1391074137 | `b54216a9d6ff0d27...` | apktool b + apksigner（分支实验产物，可由原APK重做） |
| `./dfm-apk/apktool-out/assets/main.obb.png` | 1391074137 | `b54216a9d6ff0d27...` | 从官方APK解包: assets/main.obb.png |
| `./dfm-apk/jadx-out/resources/assets/main.obb.png` | 1391074137 | `b54216a9d6ff0d27...` | 从官方APK解包: assets/main.obb.png |
| `./dfm-apk/gadget-work/lib/arm64-v8a/libUE4.so` | 561598448 | `686577e4acf4bdd4...` | apktool b + apksigner（分支实验产物，可由原APK重做） |
| `./dfm-apk/apktool-out/lib/arm64-v8a/libUE4.so` | 561598448 | `686577e4acf4bdd4...` | 从官方APK解包: lib/arm64-v8a/libUE4.so |
| `./dfm-apk/jadx-out/resources/lib/arm64-v8a/libUE4.so` | 561598448 | `686577e4acf4bdd4...` | 从官方APK解包: lib/arm64-v8a/libUE4.so |
| `./dfm-apk/so-analysis/libUE4.so` | 561598448 | `686577e4acf4bdd4...` | 从官方APK解包: lib/arm64-v8a/libUE4.so |

## 重建前提

- 官方 APK 官网直链见 `reports/dex_urls.txt` 与 `workspace/itop.js` 的 EAGLECFG。
- 反编译工具链见 `README.md` §3/§4 与本仓库 `tools/`。
- 所有文本/JSON/脚本产物已上传本仓库 `workspace/` 与 `reports/`。
