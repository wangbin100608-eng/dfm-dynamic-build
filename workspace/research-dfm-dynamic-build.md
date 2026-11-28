# 调研报告：`wangbin100608-eng/dfm-dynamic-build`

- 调研时间：2026-11-27（UTC，本地授权沙箱）
- 调研方法：仅使用一手资料（GitHub REST API、GitHub 网页、仓库原始文件 raw.githubusercontent.com、GitHub 搜索 API、git 远端探测）；未采用二手博客。
- 调研目标：确认仓库是否存在/公开，若存在则深入技术架构；若不存在则给出确切证据与相近候选。

---

## 一、结论摘要（先看这里）

**目标仓库 `https://github.com/wangbin100608-eng/dfm-dynamic-build` 当前不存在（HTTP 404 / Not Found），不是公开仓库，无法读取 README、目录结构、commit 或任何源码。** 因此任务第 3 项（深入分析"是什么/解决什么问题/架构/关键文件/构建运行方式"）在目标仓库上无法执行——**没有任何一手资料可供分析**。

但账号 `wangbin100608-eng` 是真实存在的公开用户，其名下仅有 **2 个公开仓库**：`df-browse-decompiled` 和 `quant-research-system`。其中 `df-browse-decompiled` 与目标在命名（`df-`）、领域（Delta Force / 三角洲行动）和技术主题（逆向/动态数据）上高度接近，是**最可能的候选/前身项目**，本报告第五节对其做了基于原始文件的深入解读，供参考。

---

## 二、目标仓库存在性验证（确切证据）

| 验证手段 | 请求 URL | 结果 |
|---|---|---|
| REST API 查询仓库 | `https://api.github.com/repos/wangbin100608-eng/dfm-dynamic-build` | **HTTP 404**，响应体 `{"message":"Not Found","documentation_url":"https://docs.github.com/rest/repos/repos#get-a-repository","status":"404"}` [来源](https://api.github.com/repos/wangbin100608-eng/dfm-dynamic-build) |
| 网页直接访问 | `https://github.com/wangbin100608-eng/dfm-dynamic-build` | **HTTP 404**（返回 GitHub 404 页面） [来源](https://github.com/wangbin100608-eng/dfm-dynamic-build) |
| README 接口 | `https://api.github.com/repos/wangbin100608-eng/dfm-dynamic-build/readme` | **HTTP 404** `{"message":"Not Found",...}` [来源](https://api.github.com/repos/wangbin100608-eng/dfm-dynamic-build/readme) |
| commits 接口 | `https://api.github.com/repos/wangbin100608-eng/dfm-dynamic-build/commits` | **HTTP 404** `{"message":"Not Found",...,"status":"404"}` [来源](https://api.github.com/repos/wangbin100608-eng/dfm-dynamic-build/commits) |
| tags 接口 | `https://api.github.com/repos/wangbin100608-eng/dfm-dynamic-build/tags` | **HTTP 404** Not Found [来源](https://api.github.com/repos/wangbin100608-eng/dfm-dynamic-build/tags) |
| git 远端探测 | `git ls-remote https://github.com/wangbin100608-eng/dfm-dynamic-build.git` | `fatal: could not read Username for 'https://github.com'`（无此公开仓库，远端要求凭据） |

**判定**：目标仓库为 **404 / 不存在 / 未公开**。GitHub 对私有仓库在无认证时同样返回 404，因此严格来说"不存在"与"私有"从匿名 API 无法区分；但结合下文"该用户公开仓库列表仅有 2 个且均非此名"、"公开事件流中无任何与此仓库相关的创建/推送记录"，可判定它**至少不是可公开访问的仓库**。

---

## 三、账号与仓库清单验证

### 3.1 用户存在且为公开账号

`https://api.github.com/users/wangbin100608-eng` 返回 **HTTP 200**：

- `login`: `wangbin100608-eng`，`id`: 241454958，`type`: `User`，`user_view_type`: `public`
- `public_repos`: **2**，`public_gists`: 0，`followers`: 0，`following`: 0
- 账号创建时间 `2025-11-01T13:30:50Z`，最近更新 `2026-11-07T09:07:07Z`
- 个人主页：`https://github.com/wangbin100608-eng`
- [来源：GitHub Users API](https://api.github.com/users/wangbin100608-eng)

### 3.2 该用户公开仓库只有 2 个（均不是目标）

`https://api.github.com/users/wangbin100608-eng/repos?per_page=100` 返回 **HTTP 200**，数组长度 = 2：

| 仓库 | 描述 | 语言 | 创建时间 | 最近推送 | 默认分支 | 公开 |
|---|---|---|---|---|---|---|
| [wangbin100608-eng/df-browse-decompiled](https://github.com/wangbin100608-eng/df-browse-decompiled) | Delta Force /browse module decompiled source viewer (43 modules) | HTML | 2026-11-23T16:14:06Z | 2026-11-26T15:01:43Z | main | 是（`private:false`, `visibility:"public"`） |
| [wangbin100608-eng/quant-research-system](https://github.com/wangbin100608-eng/quant-research-system) | A股与美股量化研究系统 v0.3.0（README 自述 v0.7.0） | Python | 2026-11-22T04:54:54Z | 2026-11-22T11:22:15Z | main | 是 |

[来源：GitHub Repos API（用户仓库列表）](https://api.github.com/users/wangbin100608-eng/repos?per_page=100)

**结论**：`dfm-dynamic-build` 不在该用户的公开仓库清单中；清单中也没有任何 fork（`fork:false`）、没有归档仓库（`archived:false`）、没有改名残留。

### 3.3 公开事件流佐证

`https://api.github.com/users/wangbin100608-eng/events/public?per_page=100` 返回 **HTTP 200**，共 23 条事件，全部围绕 `df-browse-decompiled`（多次 PushEvent + 1 次 ReleaseEvent + CreateEvent）与 `quant-research-system`（多次 PushEvent + PublicEvent + CreateEvent），**没有任何一条指向 `dfm-dynamic-build`**。最近一条推送为 `2026-11-25T15:23:00Z`（`df-browse-decompiled`, `refs/heads/main`）。
[来源：GitHub Events API](https://api.github.com/users/wangbin100608-eng/events/public?per_page=100)

---

## 四、名称相近仓库 / Fork / 镜像 / 同名项目搜索

### 4.1 GitHub 搜索 API 结果

| 查询 | URL | 结果 |
|---|---|---|
| `dfm-dynamic-build` | [搜索 API](https://api.github.com/search/repositories?q=dfm-dynamic-build) | `total_count: 1`，唯一命中 `jayraj7877/crikstats`（Kotlin，描述含 "Dynamic Feature Modules (DFM)" 与 Dagger Hilt），与本项目无关 |
| `"dfm-dynamic-build"`（精确短语） | [搜索 API](https://api.github.com/search/repositories?q=%22dfm-dynamic-build%22) | `total_count: 0`，**全站无同名公开仓库** |
| `dynamic build in:name,description` | [搜索 API](https://api.github.com/search/repositories?q=dynamic+build+in%3Aname%2Cdescription) | `total_count: 12945`，前排为 `Tencent/Hippy`、`dengyin2000/dynamic_widget` 等通用动态化框架，无 `dfm-dynamic-build` |
| `DFM in:name,description` | [搜索 API](https://api.github.com/search/repositories?q=DFM+in%3Aname%2Cdescription) | `total_count: 3334`，命中多为学术/其他语义（Diffusion with Forward Models、Deep Feature Matching、Discrete Factorization Machines、dotfiles manager 等），无该目标仓库 |
| 代码搜索 `dfm-dynamic-build` | [Code Search API](https://api.github.com/search/code?q=dfm-dynamic-build) | **HTTP 401 Requires authentication**（匿名无权限），此路径无法用于验证 |
| `wangbin100608-eng dfm` | [搜索 API](https://api.github.com/search/repositories?q=wangbin100608-eng+dfm) | `total_count: 0` |

**判定**：GitHub 全站公开索引中不存在名为 `dfm-dynamic-build` 的仓库，也未发现其他用户 fork 或镜像该名字的公开仓库。

### 4.2 候选列表（按相关度排序）

1. **[wangbin100608-eng/df-browse-decompiled](https://github.com/wangbin100608-eng/df-browse-decompiled)** — 同一账号、同类领域（Delta Force / 三角洲行动）、`df-` 前缀、含"反编译/动态数据"主题。最可能是目标项目的真实载体或前身。详见第五节。
2. **[wangbin100608-eng/quant-research-system](https://github.com/wangbin100608-eng/quant-research-system)** — 同一账号但领域完全不同（量化研究），仅作完整性列出。
3. **[jayraj7877/crikstats](https://github.com/jayraj7877/crikstats)** — 唯一在关键词 `dfm-dynamic-build` 下命中的公开仓库，Kotlin，描述为 "Build a lightweight Android app demonstrating the use of Dynamic Feature Modules (DFM) with Dagger Hilt ... feature is downloaded on demand"（Android 动态功能模块按需下载）。语义上解释了 "DFM + dynamic build" 这一组合，但与目标账号无关。[来源](https://api.github.com/search/repositories?q=dfm-dynamic-build)
4. **[libtersafe/dfm_android_unicorn](https://github.com/libtersafe/dfm_android_unicorn)** — 描述 "dfm simulation execution coordinate decryption scheme suitable for Android"，README 显示用 Unicorn Engine 模拟执行 ACE 反作弊 shellcode 解密游戏坐标（Android ARM64，NDK 构建）。此处的 `dfm` 与"三角洲行动"语境一致，但属不同作者、不同项目。[来源](https://github.com/libtersafe/dfm_android_unicorn)、[原始 README](https://raw.githubusercontent.com/libtersafe/dfm_android_unicorn/main/README.md)

> 说明：搜索 `DFM in:name,description` 还返回大量学术含义的 DFM（Deep Feature Matching、Diffusion with Forward Models 等），与该账号/游戏语境无关，故不作为候选。

---

## 五、最接近候选的深度解读：`df-browse-decompiled`

由于目标仓库无内容可分析，本节对**同一账号下唯一与"DFM/三角洲 + 动态数据 + 逆向"主题相关**的公开仓库做一手资料解读，回答"它是什么、解决什么问题、架构、关键文件、构建运行"。所有结论均来自该仓库的原始文件。

### 5.1 它是什么 / 解决什么问题

仓库根 README（`https://raw.githubusercontent.com/wangbin100608-eng/df-browse-decompiled/main/README.md`，HTTP 200，6101 字节，blob SHA `3ce4698…`）标题为《DeltaInventory — Android 智能物品盘点与背包优化系统》，自述为"基于 `df-browse-decompiled` 仓库逆向提取的真实游戏数据构建的 Android 原生应用：本地视觉盘点全部物资、价值统计、二维背包布局优化。所有识别与统计在本地完成，不使用云端 AI。" [来源：README 原始文件](https://raw.githubusercontent.com/wangbin100608-eng/df-browse-decompiled/main/README.md)、[API 元数据](https://api.github.com/repos/wangbin100608-eng/df-browse-decompiled/readme)

仓库描述为 "Delta Force /browse module decompiled source viewer (43 modules)" [来源：仓库 API](https://api.github.com/repos/wangbin100608-eng/df-browse-decompiled)。即它本身既是**游戏 /browse 模块反编译源码查看器（43 个模块）**，又内含一个基于逆向数据的 Android 应用。

它解决的问题：把游戏内物资识别、计价、背包摆放从"人工看图"变成"本地自动化"——涵盖 1663 件物资（普通 795 / 枪械配件 582 / 弹药 119 / 防具 98 / 枪械 69），数据来自原站 WASM 的 `wasm_get_all_items()` 真实提取，价格来自 DFPB v6（2026-11-17）快照。[来源：README](https://raw.githubusercontent.com/wangbin100608-eng/df-browse-decompiled/main/README.md)

根目录静态文件包括 `index.html`、`browse反编译.html`、`CNAME`，以及一个 `playable/` 目录（含大量 `.js`/`.wasm` 前端资源、`server.js`、`manifest.json`）——即反编译查看器/可玩 Demo 以静态站点方式 GitHub Pages 托管（仓库 `has_pages: true`）。[来源：Git Tree API](https://api.github.com/repos/wangbin100608-eng/df-browse-decompiled/git/trees/main?recursive=1)、[仓库 API](https://api.github.com/repos/wangbin100608-eng/df-browse-decompiled)

### 5.2 技术架构（来自 README 原始文本）

README 给出的处理链路：

```
屏幕帧(自适应工作分辨率)
  → CaptureService(MediaProjection + Foreground Service + 悬浮球, 后台HandlerThread)
  → Binder 帧流(有界缓冲/背压)
  → ScanProcessor
      ├─ RegionDetector  动态边缘密度定位网格区域
      ├─ GridOcr         ML Kit 本地 OCR: 格数 & 数量角标
      ├─ IconScanEngine  网格切分 + IconMatcher.matchRegion (HashMap索引/分桶加速)
      └─ ClusterMerger   跨格合并 / 数量判定 / 置信度分流(纯逻辑)
  → ScanViewModel(StateFlow) → Compose UI(8页)
  → Room(9表: items/prices/instances/sessions/frames/events/optimizations/containers/images)
  → Rust 核心(libdi_core.so: 追踪/价值/MaxRects) / OpenCV JNI(变化检测/phash)
```

[来源：README 原始文件，第三节技术架构](https://raw.githubusercontent.com/wangbin100608-eng/df-browse-decompiled/main/README.md)

技术栈表（README 原表）：Kotlin + Jetpack Compose（UI）；WindowManager 悬浮球 + MediaProjection + Foreground Service（系统集成）；ML Kit OCR + 图标特征匹配 + OpenCV JNI（视觉）；Rust（跨帧追踪/去重/价值/装箱）+ Kotlin 镜像实现（核心）；SQLite + Room 9 表（存储，离线优先，导入/备份/恢复）；Python（离线工具，不参与 Android 运行时）。[来源：README](https://raw.githubusercontent.com/wangbin100608-eng/df-browse-decompiled/main/README.md)

性能优化要点：VirtualDisplay/ImageReader 用长边 640 工作图（像素量降约 10×）；后台 HandlerThread 处理帧；JNI 直接降采样 64×64 灰度差分做变化检测、静止帧跳过；特征库 HashMap id 索引 + pHash 高 16 位分桶加速匹配；Bitmap 对象池与像素/浮点缓冲复用；Room 索引（`sessionId/itemTypeId/containerId/frameIndex`）与事务。[来源：README 第四节性能优化](https://raw.githubusercontent.com/wangbin100608-eng/df-browse-decompiled/main/README.md)

三步运行流程（README 第二节）：①"开始识别全部物资"→授权 MediaProjection→自适应采集→OCR 读格数、边缘检测定位→图标匹配→低置信度（0.35~0.55）进待确认队列；②"结束并比对数据库"→跨格合并→Room 查最新价格→OCR 读数量角标→确认；③输出背包+保险箱 MaxRects 摆放策略（坐标/总价值/未放入物品/空余格数/网格可视化）并写入 Room 持久化。[来源：README](https://raw.githubusercontent.com/wangbin100608-eng/df-browse-decompiled/main/README.md)

### 5.3 关键文件（来自 Git Tree API，`main` 分支，258 个 blob，`truncated:false`）

| 文件 | 作用 |
|---|---|
| `DeltaInventory/README.md`、`README-GITHUB.md` | Android 应用说明 |
| `DeltaInventory/app/build.gradle.kts`、`build.gradle.kts`、`settings.gradle.kts`、`gradle.properties` | Gradle/KTS 构建配置 |
| `DeltaInventory/app/src/main/java/com/deltainventory/app/MainActivity.kt` | 入口 Activity |
| `.../app/capture/CaptureService.kt`、`CaptureBinder.kt` | 截屏采集服务与 Binder 帧流 |
| `.../app/domain/ScanProcessor.kt`、`ScanViewModel.kt`、`ClusterMerger.kt`、`Valuation.kt`、`CoreBridge.kt` | 扫描处理、状态、合并、计价、核心桥接 |
| `.../app/vision/RegionDetector.kt`、`GridOcr.kt`、`IconScanEngine.kt`、`IconMatcher.kt`、`VisionEngine.kt` | 区域检测、OCR、图标匹配引擎 |
| `.../app/data/DatabaseProvider.kt`、`Entities.kt` | Room 数据库 |
| `.../app/ui/AppNav.kt`、`Screens.kt` | Compose UI |
| `DeltaInventory/app/src/main/cpp/CMakeLists.txt`、`vision_jni.cpp` | OpenCV JNI 构建与实现 |
| `DeltaInventory/app/src/main/jniLibs/arm64-v8a/libdi_core.so`、`libopencv_java4.so` | 预编译 Rust 核心与 OpenCV 原生库 |
| `DeltaInventory/app/src/main/assets/models/item_detector.onnx`、`item-features.json`、`item-database.json` | 图标特征库/物品库/ONNX 模型 |
| `DeltaInventory/rust-core/src/{lib,jni,model,packing,tracker,valuation}.rs`、`Cargo.toml`、`tests/core_tests.rs` | Rust 核心（JNI、装箱、追踪、计价）与测试 |
| `DeltaInventory/tools/build-rust-android.sh`、`fetch-opencv.sh`、`import_assets.py` | 构建/资源导入脚本 |
| `DeltaInventory/docs/{architecture,database,test-report,performance-report,accuracy-report}.md` | 架构/数据库/测试/性能/精度文档 |
| `DeltaInventory/analysis/*`（item-database.json、assets-manifest.json、price-source-report.md 等） | 逆向提取的数据与价格来源报告 |
| `browse反编译.html`、`index.html`、`CNAME`、`playable/*` | 反编译查看器与可玩 Demo 静态站点 |

[来源：Git Tree API](https://api.github.com/repos/wangbin100608-eng/df-browse-decompiled/git/trees/main?recursive=1)

### 5.4 构建与运行方式（README 第九节，原文命令）

```bash
cd DeltaInventory
bash tools/fetch-opencv.sh        # 下载 OpenCV ARM64 预编译库（gitignore，未上传）
bash tools/build-rust-android.sh  # 编译 Rust core -> jniLibs
# JDK17 + Android SDK34 + NDK26.3 + CMake3.22
gradle assembleRelease            # app/build/outputs/apk/release/app-release.apk
```

产物：`DeltaInventory-v1.0.0-release.apk`（已签名）、`DeltaInventory-v1.0.0-debug.apk`（调试）；仓库内确有这两个 APK 文件（见 Git Tree API）。[来源：README 第九、十节](https://raw.githubusercontent.com/wangbin100608-eng/df-browse-decompiled/main/README.md)、[Git Tree API](https://api.github.com/repos/wangbin100608-eng/df-browse-decompiled/git/trees/main?recursive=1)

测试（README 第七节）：Rust `cargo test` 17/17 PASS；Android `CoreLogicTest` 9/9；`FlowLogicTest` 9/9；`RegionAndQtyTest` 3/3；`DeviceSmokeTest`（androidTest）为真机冒烟代码，当前无设备所以未执行。Release API（README 提及）：密钥库别名 `key0`，SHA256 `0dc85c017b3162e109c67c16a90b5408fabd1d1b4c18490a3cd39516504f60b`。[来源：README](https://raw.githubusercontent.com/wangbin100608-eng/df-browse-decompiled/main/README.md)

已知限制（README 第八节）：无真机端到端验证；OCR 格数/Room 标记依赖启发式；RegionDetector 使用边缘密度，低对比度画面可能漏检；模型校验中 `item_detector.onnx` 是未训练骨架（MAP=0），实际识别依赖特征库。[来源：README](https://raw.githubusercontent.com/wangbin100608-eng/df-browse-decompiled/main/README.md)

---

## 六、方法学说明与局限

1. 所有"存在性"结论以匿名 GitHub REST API 的 HTTP 状态码为准；GitHub 对私有仓库与不存在仓库在匿名访问下均返回 404，故"私有"与"已删除"无法进一步区分（本报告表述为"非公开可访问"）。
2. Code Search API 需要认证（HTTP 401），因此"仓库内容中提到 dfm-dynamic-build"这一路径未能验证；但仓库名精确短语搜索为 0 命中，已足以否定同名公开仓库。
3. 第五节是对**相近候选**的解读，不是对目标仓库的解读；目标仓库本身无任何一手内容。若 `dfm-dynamic-build` 是私有仓库或已删除，只有账号所有者提供访问凭据或删除前的快照/提交哈希，才能做针对性分析。
4. 未引用任何二手博客；对候选仓库的解读基于 raw README 与 Git Tree/Repo API 原始返回。

---

## 七、给后续工作的建议

- 若要确认"是否曾存在但被改名/删除"，可检查该用户仓库 ID 序列或 Releases（本账号仅有 `df-browse-decompiled` 的 Release 事件）；匿名 API 无法恢复已删除仓库内容。
- 若目标是"动态构建/动态加载机制"研究，重点应放在候选 `df-browse-decompiled` 的 `playable/`（前端 JS/WASM 动态加载）、`tools/build-rust-android.sh`（原生库动态编译）与 `CoreBridge.kt`/JNI 桥接，这些是当前账号下唯一可获取的一手实现。
