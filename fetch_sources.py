#!/usr/bin/env python3
# ============================================================
# md3e / AOSP Ripple Port 组件库 —— 安卓源码真源文件拉取器
#
# 用途：把页面上「逐项对照」的 AOSP / MDC-Android / Material Color
#       Utilities / androidx.graphics.shapes 原始源码，按固定 ref
#       逐文件落到持久盘，供沙箱重启后继续取用。
#
# 纪律：
#   · 单文件 raw 通道（googlesource 在本环境被阻断，见 README）
#   · 固定 ref，不用 master/main 漂移头（MCU/androidx 除外，其主干即发布线）
#   · 原样字节保存，不改写、不格式化、不重命名
#   · 每个文件记 source URL / ref / 字节数 / sha256
#   · 失败不伪造，逐条列入 MISSING
#
# 复跑：python3 fetch_sources.py  （已存在且 sha 不变则跳过）
# 落点：本脚本所在目录
# ============================================================

import hashlib
import os
import sys
import time
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.abspath(__file__))

BASE = {
    "aosp16": "https://raw.githubusercontent.com/aosp-mirror/platform_frameworks_base/android-16.0.0_r3/",
    "aosp13": "https://raw.githubusercontent.com/aosp-mirror/platform_frameworks_base/android-13.0.0_r1/",
    "mdc": "https://raw.githubusercontent.com/material-components/material-components-android/1.14.0/",
    "mcu": "https://raw.githubusercontent.com/material-foundation/material-color-utilities/main/",
    "androidx": "https://raw.githubusercontent.com/androidx/androidx/androidx-main/",
}

# (组, 仓库基, 原始路径, 本地子目录)
GROUPS = {
    "aosp16": "aosp/frameworks_base/android-16.0.0_r3",
    "aosp13": "aosp/frameworks_base/android-13.0.0_r1",
    "mdc": "mdc-android/1.14.0",
    "mcu": "material-color-utilities/main",
    "androidx": "androidx/androidx-main",
}

AOSP16 = [
    "core/java/android/widget/EdgeEffect.java",
    "graphics/java/android/graphics/drawable/RippleShader.java",
    "graphics/java/android/graphics/drawable/RippleAnimationSession.java",
    "libs/hwui/effects/StretchEffect.cpp",
    "libs/hwui/effects/StretchEffect.h",
    "packages/SystemUI/animation/src/com/android/systemui/surfaceeffects/ripple/RippleShader.kt",
    "packages/SystemUI/animation/src/com/android/systemui/surfaceeffects/ripple/RippleAnimation.kt",
    "packages/SystemUI/animation/src/com/android/systemui/surfaceeffects/ripple/RippleAnimationConfig.kt",
    "packages/SystemUI/animation/src/com/android/systemui/surfaceeffects/ripple/MultiRippleController.kt",
    "packages/SystemUI/animation/src/com/android/systemui/surfaceeffects/ripple/RippleView.kt",
    "packages/SystemUI/compose/core/src/com/android/compose/animation/Bounceable.kt",
    "packages/SystemUI/src/com/android/systemui/qs/panels/ui/viewmodel/BounceableTileViewModel.kt",
]

AOSP13 = [
    "packages/SystemUI/monet/src/com/android/systemui/monet/ColorScheme.kt",
    "packages/SystemUI/monet/src/com/android/systemui/monet/Shades.java",
]

MDC = [
    "lib/java/com/google/android/material/button/MaterialButtonGroup.java",
    "lib/java/com/google/android/material/button/MaterialButton.java",
    "lib/java/com/google/android/material/button/MaterialSplitButton.java",
    "lib/java/com/google/android/material/button/res/xml/m3_button_group_child_size_change.xml",
    "lib/java/com/google/android/material/button/res/values/tokens.xml",
    "lib/java/com/google/android/material/button/res/values/split_button_tokens.xml",
    "lib/java/com/google/android/material/button/res/values/styles.xml",
    "lib/java/com/google/android/material/button/res/animator/m3_split_button_chevron_overshoot_interpolator.xml",
    "lib/java/com/google/android/material/slider/BaseSlider.java",
    "lib/java/com/google/android/material/slider/res/values/tokens.xml",
    "lib/java/com/google/android/material/materialswitch/MaterialSwitch.java",
    "lib/java/com/google/android/material/materialswitch/res/values/tokens.xml",
    "lib/java/com/google/android/material/loadingindicator/LoadingIndicatorAnimatorDelegate.java",
    "lib/java/com/google/android/material/loadingindicator/LoadingIndicatorDrawingDelegate.java",
    "lib/java/com/google/android/material/loadingindicator/LoadingIndicatorSpec.java",
    "lib/java/com/google/android/material/progressindicator/LinearDrawingDelegate.java",
    "lib/java/com/google/android/material/progressindicator/CircularDrawingDelegate.java",
    "lib/java/com/google/android/material/progressindicator/BaseProgressIndicator.java",
    "lib/java/com/google/android/material/progressindicator/res/values/tokens.xml",
    "lib/java/com/google/android/material/shape/MaterialShapes.java",
    "lib/java/com/google/android/material/floatingtoolbar/FloatingToolbarLayout.java",
    "lib/java/com/google/android/material/checkbox/res/drawable/mtrl_ic_checkbox_checked.xml",
    "lib/java/com/google/android/material/checkbox/res/drawable/mtrl_ic_checkbox_unchecked.xml",
    "lib/java/com/google/android/material/radiobutton/res/values/tokens.xml",
    "lib/java/com/google/android/material/badge/res/values/tokens.xml",
    "lib/java/com/google/android/material/slider/res/values/attrs.xml",
]

MCU = [
    "java/hct/Hct.java",
    "java/hct/HctSolver.java",
    "java/hct/Cam16.java",
    "java/hct/ViewingConditions.java",
    "java/quantize/QuantizerWsmeans.java",
    "java/quantize/QuantizerCelebi.java",
    "java/quantize/QuantizerMap.java",
    "java/score/Score.java",
    "java/scheme/Scheme.java",
    "java/scheme/SchemeTonalSpot.java",
    "java/scheme/SchemeVibrant.java",
    "java/scheme/SchemeExpressive.java",
    "java/scheme/SchemeNeutral.java",
    "java/palettes/TonalPalette.java",
    "java/dynamiccolor/MaterialDynamicColors.java",
    "java/dynamiccolor/DynamicScheme.java",
    "java/dynamiccolor/ContrastCurve.java",
    "java/utils/ColorUtils.java",
    "java/utils/MathUtils.java",
]

ANDROIDX = [
    "graphics/graphics-shapes/src/commonMain/kotlin/androidx/graphics/shapes/RoundedPolygon.kt",
    "graphics/graphics-shapes/src/commonMain/kotlin/androidx/graphics/shapes/Morph.kt",
    "graphics/graphics-shapes/src/commonMain/kotlin/androidx/graphics/shapes/Cubic.kt",
    "graphics/graphics-shapes/src/commonMain/kotlin/androidx/graphics/shapes/CornerRounding.kt",
    "graphics/graphics-shapes/src/commonMain/kotlin/androidx/graphics/shapes/Shapes.kt",
    "graphics/graphics-shapes/src/commonMain/kotlin/androidx/graphics/shapes/FeatureMapping.kt",
    "graphics/graphics-shapes/src/commonMain/kotlin/androidx/graphics/shapes/Point.kt",
    "graphics/graphics-shapes/src/commonMain/kotlin/androidx/graphics/shapes/Utils.kt",
]

TASKS = []
for group, paths in [("aosp16", AOSP16), ("aosp13", AOSP13), ("mdc", MDC), ("mcu", MCU), ("androidx", ANDROIDX)]:
    for p in paths:
        TASKS.append((group, BASE[group] + p, GROUPS[group] + "/" + p, p))


def load_done():
    """断点续传：读上一次的 manifest，已校验过的文件不再重下。"""
    done = {}
    p = os.path.join(ROOT, "manifest.sha256")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            parts = line.strip().split("  ", 1)
            if len(parts) == 2:
                done[parts[1]] = parts[0]
    return done


def fetch(task, done):
    group, url, rel, orig = task
    dest = os.path.join(ROOT, rel)
    if rel in done and os.path.exists(dest):
        data = open(dest, "rb").read()
        if hashlib.sha256(data).hexdigest() == done[rel]:
            return (group, url, rel, orig, len(data), done[rel], "OK(cached)")
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "md3e-source-fetch/1.0"})
            with urllib.request.urlopen(req, timeout=25) as r:
                data = r.read()
            if not data or data.startswith(b"404:"):
                raise ValueError("empty/404 body")
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "wb") as f:
                f.write(data)
            return (group, url, rel, orig, len(data), hashlib.sha256(data).hexdigest(), "OK")
        except Exception as e:
            if attempt == 2:
                return (group, url, rel, orig, 0, "", "FAIL:" + type(e).__name__ + ":" + str(e)[:80])
            time.sleep(0.8 * (attempt + 1))


def main():
    print(f"[fetch] 目标 {len(TASKS)} 个文件 → {ROOT}")
    done = load_done()
    print(f"[fetch] 断点续传：已校验 {len(done)} 个，跳过重下")
    rows = []
    with ThreadPoolExecutor(max_workers=5) as ex:
        futs = [ex.submit(fetch, t, done) for t in TASKS]
        for f in as_completed(futs):
            rows.append(f.result())
    rows.sort(key=lambda x: (x[0], x[3]))
    ok = [r for r in rows if r[6].startswith("OK")]
    bad = [r for r in rows if not r[6].startswith("OK")]

    with open(os.path.join(ROOT, "SOURCES.tsv"), "w", encoding="utf-8") as f:
        f.write("group\toriginal_path\tlocal_path\tref\tbytes\tsha256\tstatus\tsource_url\n")
        for g, url, rel, orig, n, sha, st in rows:
            ref = {"aosp16": "android-16.0.0_r3", "aosp13": "android-13.0.0_r1",
                   "mdc": "1.14.0", "mcu": "main", "androidx": "androidx-main"}[g]
            f.write(f"{g}\t{orig}\t{rel}\t{ref}\t{n}\t{sha}\t{st}\t{url}\n")

    with open(os.path.join(ROOT, "manifest.sha256"), "w", encoding="utf-8") as f:
        for g, url, rel, orig, n, sha, st in ok:
            f.write(f"{sha}  {rel}\n")

    if bad:
        with open(os.path.join(ROOT, "MISSING.md"), "w", encoding="utf-8") as f:
            f.write("# 未取到的文件（不伪造、不补猜）\n\n")
            for g, url, rel, orig, n, sha, st in bad:
                f.write(f"- `{orig}` — {st}\n  - {url}\n")

    total = sum(r[4] for r in ok)
    print(f"[fetch] OK {len(ok)} / FAIL {len(bad)} / 合计 {total:,} B")
    for g, url, rel, orig, n, sha, st in bad:
        print(f"  MISS {g}: {orig}  {st}")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
