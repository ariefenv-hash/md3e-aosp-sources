# md3e 组件库 · 安卓源码真源基线（持久盘副本）

## ⛔ 全局基准铁律（用户 2026-12-05 二次强调 · 长期有效 · 跨仓库通用）

**一切参照基准 = AOSP 源码，版本锁定 `android-17.0.0_r1`（tag `94b4c163`，26Q2-release）。**

1. **官方 Web 版不是基准**：`@material/web`、Material Design 3 官网的 Web 组件 / 曲线 / 令牌表，是**为浏览器做过取舍的二次改造**（官方 Web conversion table 只是「用曲线尽量模拟弹簧」的等效近似）。可看效果、找线索，**不得当作真值，不得据此判定「源码就是这样」**。
2. **真值来源**：AOSP `frameworks/base`（含 `packages/SystemUI`、`packages/EasterEgg/landroid`）、`packages/apps/ThemePicker` / `WallpaperPicker2`、MDC-Android、androidx Compose material3、MCU 的 **Kotlin / Java / XML / res** 原文；常量、状态机、动效 spec 逐字照抄。
3. **类原生系统也可看**：Pixel 出厂实现、LineageOS 等类原生 ROM 的 framework / SystemUI 实现属同源旁证，可交叉验证；与 AOSP 冲突时**仍以 AOSP 17 为准**。
4. **取证通道**：国内镜像 TUNA / USTC / **BFSU** 的 `git ls-remote` + `git clone --filter=blob:none` 按需取 blob；`android.googlesource.com` / `cs.android.com` 被出口策略 403，不走 Gitiles / `?format=TEXT` 单文件接口；GitHub `aosp-mirror` 停更（2025-11-12）且无 17 tag，不可用于 A17。
5. **已落地的本地真源**：`ariefenv-hash/md3e-aosp-sources` → `A17_SOURCES.tsv` / `aosp17/`（103 文件，逐文件 sha256 见 `manifest.a17.sha256`）。
6. 语义冲突（如「平滑不突兀」与源码 spring 过冲）时：**先按源码落地并标注差异**，交用户裁决；不擅自用 Web 版或自创参数替换。

> 本条覆盖并升级 `md3e-try` README「铁律 6」（2026-11-28）。所有新会话、新仓库、新移植一律先读本条。


> 用途：把 `AOSP Ripple Port · M3 Expressive 涟漪与组件移植研究` 页面里
> 逐项标注「对照 XXX.java / L98-148 / tokens.xml」的**原始安卓源码文件**
> 按固定 ref 落地，供后续逐值移植与核验。原样字节保存，不改写、不格式化。
>
> 落点：`/data/user_persistent_data/md3e-aosp-sources/`
> （`virtio_rw` 持久挂载，沙箱重启后仍在；另有单包 + GitHub 远端副本）

## 一、基线总览

| 基线 | 文件 | 字节 | 清单 |
|---|---|---|---|
| A16 / MDC / MCU / androidx（第一轮） | 67 | 971,684 | `SOURCES.tsv` · `manifest.sha256` |
| **Android 17 `android-17.0.0_r1`（第二轮）** | **103** | **1,046,559** | `A17_SOURCES.tsv` · `manifest.a17.sha256` |
| **合计** | **170** | **2,018,213** | 双清单全量 sha256 校验 0 失配 |

## 二、第一轮：A16 / 组件库基线（67 文件）

| 组 | ref | 文件 | 字节 |
|---|---|---|---|
| `aosp/frameworks_base/android-16.0.0_r3` | Android 16 r3 | 12 | 117,530 |
| `aosp/frameworks_base/android-13.0.0_r1` | Android 13 r1 | 2 | 21,043 |
| `mdc-android/1.14.0` | MDC-Android 1.14.0 | 26 | 566,322 |
| `material-color-utilities/main` | MCU 主干 | 19 | 155,688 |
| `androidx/androidx-main` | androidx 主干 | 8 | 111,101 |

覆盖：框架涟漪 / SystemUI 涟漪与挤压 / A13 monet CoreSpec / MDC 组件与 tokens /
MCU HCT 取色 / androidx.graphics.shapes。逐文件 source URL 见 `SOURCES.tsv`。

## 三、★ 第二轮：Android 17 真源（96 文件）

### 3.1 换站点的原因与结果

`aosp-mirror/platform_frameworks_base`（GitHub 官方镜像）**最后推送 2025-11-12**，
`android-1*` tag 共 348 个，最高只到 `android-16.0.0_r1~r3`，`android-17*` 精确查询 0 条 —— **停更，不是 tag 命名不同**。

换用 **北外 BFSU 官方 AOSP git 镜像**：

```
https://mirrors.bfsu.edu.cn/git/AOSP/<project>.git
refs/tags/android-17.0.0_r1             → 23149ba1 (tag obj)
refs/tags/android-17.0.0_r1^{}          → 94b4c163 (2026-05-21 26Q2-release)
refs/heads/android17-release            → 94b4c163
```

`git-upload-pack` 广告含 `filter` capability → 可做 **partial clone**
（`--filter=blob:none --no-checkout --depth=1 --branch android-17.0.0_r1`）：
主仓只落 **3.7 MB** 就拿到完整 64,869 条路径的 tree，再 `git ls-tree` 取 blob sha、
`git cat-file` 按需 lazy fetch 单文件。**不下载整个 8 GB 仓库**。

### 3.2 A17 的仓库拆分（读 `platform/manifest @ android-17.0.0_r1:default.xml`，1087 个 project）

这是本轮最重要的结构发现：第一轮里「找不到」的文件，**在 A17 已不在 frameworks/base 主仓**。

| 页面标注 / 第一轮缺口 | A17 实际位置 |
|---|---|
| `packages/SystemUI/.../surfaceeffects/ripple/RippleShader.kt` | **`platform/frameworks/libs/systemui`** → `surfaceeffects/core/.../ripple/` |
| `RippleAnimation.kt` / `MultiRippleController.kt` / `RippleView.kt` | 同上 → `surfaceeffects/view/.../ripple/` |
| `SystemUI/monet/ColorScheme.kt`（A13） | **`frameworks/libs/systemui/monet/ColorScheme.java`**（A17 已转 Java）+ **`platform/external/libmonet`** |
| `ColorOptionIconView.kt` / `ColorProvider.kt`（ThemePicker） | **`platform/packages/apps/ThemePicker`** |
| `option_item_border.xml`（选中态外圈） | **`platform/packages/apps/WallpaperPicker2`** |
| Compose M3 `WavyProgress*` | 不在 AOSP manifest（androidx 独立仓库，见缺口） |

### 3.3 落盘分组

| 组 | manifest project | 文件 | 字节 |
|---|---|---|---|
| `aosp17/frameworks_base/` | `platform/frameworks/base` | 8 | 136,817 |
| `aosp17/frameworks_libs_systemui/` | `platform/frameworks/libs/systemui` | 25 | 159,259 |
| `aosp17/external_libmonet/` | `platform/external/libmonet` | 52 | 458,950 |
| `aosp17/apps_ThemePicker/` | `platform/packages/apps/ThemePicker` | 9 | 51,879 |
| `aosp17/apps_WallpaperPicker2/` | `platform/packages/apps/WallpaperPicker2` | 2 | 3,049 |

新增真源举例：`RippleDrawable.java`（47 KB）、`RippleShader.kt`(A17 新位置)、
`SparkleShader.kt` / `SdfShaderLibrary.kt` / `TurbulenceNoiseShader.kt`、
`LoadingEffect.kt`、monet 全套 Java（含 `SchemeClock` / `CustomDynamicColors`）、
**`external/libmonet` 的 `ColorSpec2021/2025/2026.java`**（A17 Expressive 色彩规范，
比 GitHub MCU main 更贴近真源）、`ColorProvider.kt`、`option_item_border.xml`。

### 3.4 A16 → A17 实质差异（同名文件逐行 diff）

| 文件 | 结论 |
|---|---|
| `RippleShader.java` / `RippleAnimationSession.java` / `EdgeEffect.java` / `StretchEffect.h` | **逐字节相同**，页面标注的框架层数值 A16 即 A17 |
| `StretchEffect.cpp` | 17 行差异：`reverseMapStart/End` 逆映射分支重写（316→313 行） |
| `Bounceable.kt` | 279→414 行，引入 `Animatable` / `spring` / `InteractionSource` / `withFrameMillis` |
| `BounceableTileViewModel.kt` | 88→80 行，改为 `Bounceable by BounceableImpl(...)` 委托 |

### 3.5 页面数值在 A17 真源里的核验

| 页面标注 | A17 真源 | 结果 |
|---|---|---|
| SystemUI `DEFAULT_RIPPLE_EFFECT_DURATION = 3000` | `RippleShader.kt:68 const val DEFAULT_RIPPLE_EFFECT_DURATION = 3000L` | ✅ **A17 原件确认**（第一轮说「anim/ 缺失无法核对」的缺口已补） |
| `EdgeEffect` 阻尼线性/指数 0.016 | `EdgeEffect.java:144/146 LINEAR_/EXP_STRETCH_INTENSITY = 0.016f` | ✅ |
| hwui `INTERPOLATION_STRENGTH_VALUE = 0.7` | `StretchEffect.cpp:188` | ✅ |
| 选中态外圈 `option_item_border` | `WallpaperPicker2/res/drawable/option_item_border.xml` → `<stroke 2dp @color/system_secondary>` | ✅ 第一轮缺口补齐 |

### 3.6 两处**翻面结论**（页面标注 ≠ A17 真源）

1. **`ColorOptionIconView.kt` 已不是 4×`drawArc(90°)`**：A17 版本改为 `Path` +
   `OptionItemBackground` 基类 + `ArgbEvaluator` 明暗插值，注释仍写「quadrant circle
   that can show at most 4 different colors」，但绘制路径换了。页面标注的 `4×drawArc`
   是更早版本的实现，若按 A17 移植须重写几何。
2. **A17 monet 从 Kotlin 改为 Java**：`ColorScheme.java` 475 行与 A13 `.kt` 行数相同
   （直译），但 `HueVibrantSecondary` / `HueExpressiveSecondary` 分段旋转表与
   `+240°` 色相旋转常量在 A17 主类里**零命中** —— 风格色相逻辑已迁往
   `external/libmonet` 的 `ColorSpec2025/2026.java` 或 `DynamicColors.java`。
   这也解释了页面为何继续以 A13 `ColorScheme.kt` 作 CoreSpec 真源。

### 3.7 补考：`densityScale` / `pixelDensity` 是不是常量（2026-11-29）

**两套引擎同名不同物，混用正是「densityScale/0.8 反推」这个方法论错误的根源。**

| | framework 涟漪 | SystemUI 涟漪 |
|---|---|---|
| 文件 | `frameworks_base/.../RippleShader.java` | `frameworks_libs_systemui/.../ripple/RippleShader.kt` |
| 量 | `densityScale` | `pixelDensity` / `in_pixelDensity` |
| 性质 | **`final float 2.1f` L195 硬编码常量**（A16↔A17 逐字节相同） | **运行时字段**，`RippleShader.kt L335 var pixelDensity = 1.0f` |
| 去向 | `L197 in_noiseScale = 2.1/w, 2.1/h`；GLSL `L111 densityUv = uv - mod(uv, in_noiseScale)` | `L87 uniform in_pixelDensity`；`L99/117/135 sparkles(p - mod(p, in_pixelDensity * 0.8), ...)` |
| 赋值链 | 无（写死） | `RippleView.kt L63/68/80 = resources.displayMetrics.density`（配置变更 / attach / setup 三处）；`RippleAnimationConfig.kt L39` 默认 1f；`RippleEffectImpl.kt L103 = density` |

`0.8` 是**像素化系数，不是密度**：`SparkleShader.kt L79-92` KDoc 明写
「must be based on `resources.displayMetrics.density`，否则不同屏幕上星斑大小不同」，
示例 `setPixelateAmount(pixelDensity * 0.8f)`，注释 `Sparkles will be 0.8 of the pixel size`；
`TurbulenceNoiseShader.kt L166` 同样用 `in_pixelDensity * 0.8`。

**`DisplayMetrics.java`（本轮补拉，A17）**：
- `L324 public float density;` ← 项目 WORKLOG「运行时字段，非常量」所指行号，逐字对上
- `L308-320` KDoc：1 DIP = 160dpi 屏 1 px；**不精确跟随实际物理尺寸，按 dpi 粗粒度分档**
- `L439 density = DENSITY_DEVICE / (float) DENSITY_DEFAULT;`，`L96 DENSITY_MEDIUM = 160`、`L267 DENSITY_DEFAULT = DENSITY_MEDIUM`
- `L514 SystemProperties.getInt("ro.sf.lcd_density", DENSITY_DEFAULT)` ← **运行时真值最终来源**

因此运行时值可由 `adb shell getprop ro.sf.lcd_density` 取得后 ÷160；常见分档
160→1.0 / 240→1.5 / 320→2.0 / 420→2.625 / 480→3.0 / 560→3.5 / 640→4.0。

**`2.1 / 0.8 = 2.625 = 420/160` 是数值巧合（推断，非源码结论）**：framework 层不依赖
SystemUI 的 resources，取典型设备值写死是合理解释，但 AOSP 无注释佐证，不可当真值用。

**Web 侧**：浏览器无 `displayMetrics.density`，`devicePixelRatio` 同为 160dpi 基准语义但不等价
（Android 是 UI 分档缩放因子，DPR 是设备像素/CSS px，且受桌面缩放、多显示器、
`visualViewport.scale` 影响）。更忠实的接线是把 `pixelDensity` 做成显式参数＋默认取 DPR，
并在 DPR 变化时重新 `setFloatUniform`，对应 `RippleView.onConfigurationChanged L62-64`。

### 3.8 移植「取舍 / 诚实缺口」全量复核（2026-11-29）

方法：第 37 轮 `src` 归档全量扫描出 **204 行 / 30 文件**标注（诚实缺口、诚实声明、
Web 适配、◇、未移植、prefers-reduced-motion 等），逐条对照本基线判定「是否真到网页端极限」。
本轮为此补齐 A17 `frameworks/base` 6 文件、MDC 1.14.0 `lib/` 全量 **81 份
tokens.xml / dimens.xml**（新脚本 `fetch_mdc_tokens.py`，断点续传 + 已校验跳过）。

**结论：真正由 Web 平台边界造成的只有 A 类 6 条；其余是假缺口、范围裁剪、
取证缺口或过期声明，不宜一律归因为「网页极限」。**

#### A. 真·Web 平台差异（标注成立，保留）
| 项 | 依据 |
|---|---|
| `displayMetrics.density` → `devicePixelRatio` | A17 `DisplayMetrics.java L439 = DENSITY_DEVICE/160`、`L514 ro.sf.lcd_density`；Android 是 UI 分档缩放因子，DPR 是设备像素/CSS px，且受桌面缩放/多显示器/`visualViewport.scale` 影响。`RippleView.kt L62-64` 在 configurationChanged 重赋值，Web 无等价 API |
| `Canvas.drawPath` → SVG `<path>` | Skia 的 trimPathEnd / 开放路径自动闭合，SVG 无对应；项目用 rAF 逐帧重写 `d` |
| RenderNode 位图 GPU 逐像素 warp → 逐元素采样 | `StretchEffect.cpp` 的 SkSL warp 作用于 GPU 位图，Web 无 RenderNode；第 35 轮已按 `computeReverseOverscroll L285-303` 对每行/胶囊独立采样，残余差异仅采样粒度（行高 60px / 胶囊 108px） |
| `overscroll-behavior: contain` + 按轴 `touch-action` + wheel `preventDefault` | 阻断 Chromium/Edge 原生过滚 glow 与滚动链，Android 无此层 |
| 滚轮 120ms 空闲 → `onRelease` | Android `EdgeEffect.onRelease` 由 ACTION_UP 触发（`L465-482`），滚轮事件无对应语义 |
| `prefers-reduced-motion` ↔ `animators disabled → TYPE_NONE` | `EdgeEffect.java L260-262`；两套系统开关语义不同，只能映射 |

补充：页面 `InteractiveLab.tsx L617`「当前浏览器环境不支持 WebGL2」是**降级守卫分支**，
浏览器具备 WebGL2 时走正常着色器路径，不属于取舍，也不构成缺陷。

#### B. 假缺口（源码树里其实有，应撤 ◇ 或改措辞）
- **WavyCircular「graphics-shapes 不在本地源码树」→ 假**。基线有
  `androidx/.../RoundedPolygon.kt`(762 行)、`Shapes.kt L136 star()`、`CornerRounding.kt`、
  `Morph.kt`；项目自身 `src/aosp/materialShapes.ts`(1780 行) 已精确移植
  `Cubic.circularArc` / `RoundedPolygon.star` / `Morph.match` / `CornerRounding`。
  但 `WavyCircularProgressDemo.tsx L130-150` 仍用 `r = RADIUS - amp*dip*(1-cos9θ)/2`
  极径余弦近似。**能力现成，是没接，不是极限。**
- **Dialogs scrim 32% ◇** → `dialog/res/values/tokens.xml:34`
  `m3_comp_scrim_container_opacity = 0.32`，应升 ✓。
- **Dialogs 28dp corner ◇** → `dialog/res/values/dimens.xml:28`
  `m3_alert_dialog_corner_size = 28dp`。
- **Tooltip 4dp 圆角 ◇** → `tooltip/res/values/dimens.xml:21`
  `mtrl_tooltip_cornerSize = 4dp`。
- **「preset 预色 / Monochrome，Web 端无对应来源」** → A17
  `ColorProvider.kt L209-274` 明写来自 stub APK（`resourcesApkProvider.getItemsFromStub`），
  `L287-298 insertMonochrome` 逻辑完整。是**数据源没接**，不是网页能力缺失。

#### C. 范围裁剪 / 主动未做（能力现成，措辞应改）
- **SplitButton / MaterialButtonGroup「涟漪未接入」** → 项目自己有
  `AospRippleSurface` + `RippleEngine.ts`，两个 Demo 文件零 import。是没接线。
- **`OVERFLOW_MODE_MENU / WRAP` 未移植** → `MaterialButtonGroup.java
  L138/144/380/394/498` 源码完整在盘，属范围裁剪。
- **「圆角弹簧作用域为 Web 侧近似」** → 同一份 `spring.ts` 可挂逐角实例；
  源码弹簧在 `MaterialShapeDrawable` 内部，这是接线粒度，不是精度上限。
- **`getTextLayoutWidth()` 用 label 实测宽近似** → 源码 `MaterialButton.java
  L867-873` 即遍历 `getLayout().getLineWidth()` 取 max + ceil；Web 有
  `Range.getBoundingClientRect()` / `Canvas.measureText`，算法可直译。

#### D. 取证缺口（标 ◇ 合理，但成因不是「网页极限」）
81 份 tokens/dimens 全量补齐后复核：`textfield` 仅
`material_textinput_min_width=56dp`（是 min_width 非容器高）；`tabs` 仅 indicator
3/2dp，容器 64/48dp 未 token 化；`menu` 圆角 4dp / item 48dp 零命中；`timepicker`
dial 尺寸零命中；`divider` inset 零命中；`carousel` 仅 small item 40–56/28dp，焦点比
0.58 是 Strategy 行为值。这些值在 **Java / Strategy 代码或 M3 规范**里，不在
tokens.xml。应统一改述为「源码未 token 化，取自规范 / 行为值」，不要归入「Web 适配」。

#### E. 过期 / 自相矛盾
`src/aosp/edgeStretch.ts L41-53` 仍写「Web 标准复现 = 单容器 `scale(1+|o|)`、
中段偏差 <0.6%」，而 `StretchOverscrollDemo.tsx L4-8 / L23-30 / L45` 第 35 轮已升级为
逐元素 `computeReverseOverscroll` 采样并明写「不再使用 stretchScaleFor 单容器 scale 近似」。
**同一仓库两份声明打架**：页面跑的是新版，引擎头注释是旧版，需同步。

#### 待落动作（按项目 DISCIPLINE「先答后改」，本轮只取证未改源码）
1. 撤 B 类 4 处 ◇，改 1 处假缺口措辞；
2. `WavyCircular` 接 `materialShapes.ts` 的 star + Morph，去掉极径余弦；
3. C 类 3 处改成「范围裁剪 / 未接线」；
4. 同步 `edgeStretch.ts` 头注释到第 35 轮真值；
5. D 类统一改「未 token 化」；
6. A 类 6 条保留原样。

## 四、诚实缺口（不补猜、不伪造）

1. **Compose M3 Wavy 三件**（`WavyProgressIndicator.kt` / `LinearWavyProgressModifiers.kt` /
   `CircularWavyProgressModifiers.kt`）不在 AOSP manifest，未纳入；页面该节依据
   m3.material.io 展示规格，与 MDC-Android 的 `Linear/CircularDrawingDelegate.java` 实现不同。
2. **`FabMenuBaselineTokens.kt`** 在本次 5 个 A17 仓库与 frameworks/base 全树均零命中，未纳入。
3. **MDC AAR 二进制**：`dl.google.com` 403，仍是 GitHub `1.14.0` tag 源码，不含编译期
   合并后的 `values.xml`/`res/drawable` AAR 原件。
4. **两个浮动 ref**：`material-color-utilities/main`、`androidx-main` 为主干头；精确 sha 已锁清单。
5. **A16 侧 AOSP 树 API 返回 truncated=true**，路径靠目录列举定位；A17 侧为完整 64,869 条。
6. 第一轮 A13 monet 与 A17 monet 并存，二者不是同一实现，移植时须明确选哪一代。

## 五、网络通道实测（两轮汇总）

| 通道 | 结果 | 用途 |
|---|---|---|
| `raw.githubusercontent.com` 单文件 | ✅ | 第一轮主通道 |
| `api.github.com/contents` base64 | ✅ | raw 超时时备用（Score.java） |
| **`mirrors.bfsu.edu.cn/git/AOSP/*.git`** | ✅ **200** | **A17 主通道**，支持 `filter` partial clone |
| `android.googlesource.com` | ❌ 403 `policy_default_denied` | 网关策略拒绝，全部形式（含 `?format=TEXT`/JSON） |
| `cs.android.com` / `androidxref.com` / `aospxref.com` | ❌ 403 / 超时 | 浏览站不可达 |
| `aosp.tuna.tsinghua.edu.cn` gitiles | ❌ 404 / 根 403 | 无 A17 gitiles 前端 |
| `mirrors.ustc.edu.cn/aosp` / `mirrors.tuna.tsinghua.edu.cn/git/AOSP` | ❌ 403 | 仅 BFSU 通 |
| `codeload.github.com` 整仓 tarball | ❌ 超时 | 仓库过大，改单文件 / partial clone |

脚本自带 **重试 + 断点续传**：`fetch_sources.py`（3 次重试）与 `fetch_a17.py`
（4 次重试、已校验文件完全不碰网络、clone 被清时自动重建、ThemePicker 用全量
clone 绕开其 promisor 405）。

## 六、抗重启三层冗余

| 层 | 位置 |
|---|---|
| 1 · 持久盘 | `/data/user_persistent_data/md3e-aosp-sources/`（`virtio_rw`） |
| 2 · 单包 | `/data/user_persistent_data/md3e-aosp-sources.zip`（workspace 另有副本） |
| 3 · 远端 | `https://github.com/ariefenv-hash/md3e-aosp-sources` |

```bash
# 沙箱重启后从远端完整恢复
git clone https://github.com/ariefenv-hash/md3e-aosp-sources.git md3e-aosp-sources
cd md3e-aosp-sources
sha256sum -c manifest.sha256 && sha256sum -c manifest.a17.sha256

# 补拉 / 更新（断点续传）
python3 fetch_sources.py
python3 fetch_a17.py
```

三层互不依赖。恢复后先跑双清单校验再用于移植。
