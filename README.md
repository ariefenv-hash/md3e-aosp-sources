# md3e 组件库 · 安卓源码真源基线（持久盘副本）

> 用途：把 `AOSP Ripple Port · M3 Expressive 涟漪与组件移植研究` 页面里
> 逐项标注「对照 XXX.java / L98-148 / tokens.xml」的**原始安卓源码文件**
> 按固定 ref 落地，供后续逐值移植与核验。原样字节保存，不改写、不格式化。
>
> 落点：`/data/user_persistent_data/md3e-aosp-sources/`
> （`virtio_rw` 持久挂载，沙箱重启后仍在；另有 GitHub 远端副本，见文末）

## 一、本次落盘

| 组 | ref | 文件 | 字节 |
|---|---|---|---|
| `aosp/frameworks_base/android-16.0.0_r3` | Android 16 r3 | 12 | 117,530 |
| `aosp/frameworks_base/android-13.0.0_r1` | Android 13 r1 | 2 | 21,043 |
| `mdc-android/1.14.0` | MDC-Android 1.14.0 | 26 | 566,322 |
| `material-color-utilities/main` | MCU 主干 | 19 | 155,688 |
| `androidx/androidx-main` | androidx 主干 | 8 | 111,101 |
| **合计** | | **67** | **971,684** |

`SOURCES.tsv` 逐文件记录：组 / 原始路径 / 本地路径 / ref / 字节 / sha256 / 源 URL。
`manifest.sha256` 可直接 `sha256sum -c manifest.sha256` 校验（本次 67/67 全绿）。

## 二、覆盖到的真源（按页面标注）

- **框架涟漪**：`RippleShader.java`、`RippleAnimationSession.java`、`EdgeEffect.java`（TYPE_STRETCH 常量区）、`libs/hwui/effects/StretchEffect.cpp/.h`
- **SystemUI 涟漪与挤压**：`surfaceeffects/ripple/RippleShader.kt` + RippleAnimation / Config / MultiRippleController / RippleView、`compose/animation/Bounceable.kt`、`qs/panels/ui/viewmodel/BounceableTileViewModel.kt`
- **Monet CoreSpec**：`SystemUI/monet/ColorScheme.kt`、`Shades.java`（A13 r1，页面标注的 CoreSpec 来源）
- **MDC 组件**：MaterialButtonGroup / MaterialButton / MaterialSplitButton、BaseSlider、MaterialSwitch、LoadingIndicator 三件、Linear/CircularDrawingDelegate、BaseProgressIndicator、MaterialShapes、FloatingToolbarLayout
- **MDC tokens**：button / split_button / slider / materialswitch / progressindicator / radiobutton / badge 的 `tokens.xml`，`m3_button_group_child_size_change.xml`，chevron overshoot interpolator，checkbox 双态矢量
- **MCU HCT**：Hct / HctSolver / Cam16 / ViewingConditions、QuantizerWsmeans / Celebi / Map、`Score.java`（取色排序）、5 套 Scheme、TonalPalette、MaterialDynamicColors / DynamicScheme / ContrastCurve、ColorUtils / MathUtils
- **androidx.graphics.shapes**：RoundedPolygon / Morph / Cubic / CornerRounding / Shapes / FeatureMapping / Point / Utils

## 三、网络通道实测（本环境）

| 通道 | 结果 | 用途 |
|---|---|---|
| `raw.githubusercontent.com`（单文件） | ✅ | **主通道**，67 个文件全部经此 |
| `api.github.com/repos/.../contents`（base64） | ✅ | 备用，`Score.java` raw 三次超时后改此通道取回 |
| `api.github.com` tree / matching-refs | ✅ | 定位精确路径与 ref |
| `cdn.jsdelivr.net/gh/...` | ✅ | 备用 CDN |
| `android.googlesource.com` | ❌ 403 | 与项目 MANIFEST 第 18 轮结论一致，阻断 |
| `dl.google.com` MDC AAR | ❌ 403 | 本轮策略变更；改以 MDC 1.14.0 tag 源码替代 |
| `codeload.github.com` 整仓 tarball | ❌ 超时 | 仓库过大，改单文件按需 |

脚本自带 **3 次重试 + 断点续传**（`manifest.sha256` 已校验过的文件跳过重下）。

## 四、诚实缺口（不补猜、不伪造）

1. **无 `android-17.0.0_r1` tag**：`aosp-mirror/platform_frameworks_base` 的 `android-1*` tag 共 348 个，最高为 `android-16.0.0_r3`。页面写「锁 android-17.0.0_r1 manifest」，本环境能取到的最新镜像基线是 **16.0.0_r3**；13.0.0_r1 单独保留给 monet CoreSpec。两者与 A17 的差异未核验。
2. **ThemePicker 系未纳入**：`ColorOptionIconView.kt`、`ColorProvider.kt`（配色圆形预览）、`FabMenuBaselineTokens.kt`（FAB Menu）在 frameworks_base 递归树中零命中，独立镜像仓库名未定位（`aosp-mirror` 下常见命名均 404）。页面这几处的取值仍需另找真源。
3. **Compose M3 Wavy**：`WavyProgressIndicator.kt` / `LinearWavyProgressModifiers.kt` / `CircularWavyProgressModifiers.kt` 未纳入；页面该节依据的是 m3.material.io 展示规格 + Compose 源码，本副本只覆盖了 MDC-Android 侧的 `Linear/CircularDrawingDelegate.java`（两者实现不同，页面已注明「让位于官方展示规格」）。
4. **AAR 二进制未取**：`values.xml` / `res/color` / `res/drawable` 的 AAR 原件因 `dl.google.com` 403 未落盘；本副本是 GitHub tag 源码，不含编译期合并后的 AAR 资源。
5. **两个浮动 ref**：`material-color-utilities/main` 与 `androidx/androidx-main` 是主干头，会随上游漂移；本次每个文件的精确 sha256 已锁在 `manifest.sha256`，复跑若上游变动会因 sha 不一致重新下载，`SOURCES.tsv` 中的 ref 只能说明「取自哪条线」，不能当版本锁。
6. **AOSP 16 树 API 返回 truncated=true**（59,027 条），路径靠目录列举 + 已知命名定位；`libs/hwui/StretchEffect.cpp` 确认为 `libs/hwui/effects/` 子目录（非页面简写的 `libs/hwui/`）。

## 五、使用与恢复

```bash
# 校验
cd /data/user_persistent_data/md3e-aosp-sources && sha256sum -c manifest.sha256

# 补拉 / 更新（断点续传，脚本即在本目录）
python3 fetch_sources.py

# 单包带走
# md3e-aosp-sources.zip 与远端仓库副本见下
```

## 六、抗重启的三层冗余

| 层 | 位置 | 说明 |
|---|---|---|
| 1 · 持久盘 | `/data/user_persistent_data/md3e-aosp-sources/` | `virtio_rw` 挂载，沙箱重启后仍在 |
| 2 · 单包 | `/data/user_persistent_data/md3e-aosp-sources.zip`（workspace 另有副本） | 259 KB / 71 条目，`zipfile.testzip()` PASS |
| 3 · 远端 | `https://github.com/ariefenv-hash/md3e-aosp-sources` | 独立公开仓库 `main` 分支，含全部 67 源码 + 清单 + 脚本 + zip |

```bash
# 沙箱重启后，从远端完整恢复
git clone https://github.com/ariefenv-hash/md3e-aosp-sources.git md3e-aosp-sources
cd md3e-aosp-sources && sha256sum -c manifest.sha256
```

三层互不依赖：持久盘掉了用远端，远端不通就解单包。恢复后先跑一次校验再用于移植。
