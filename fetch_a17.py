#!/usr/bin/env python3
# ============================================================
# Android 17 (android-17.0.0_r1) 真源拉取器
#
# 背景：github aosp-mirror 自 2025-11-12 停更，无 A17 tag。
#       改用北外 BFSU 官方 AOSP git 镜像（git-upload-pack 支持 filter）：
#       https://mirrors.bfsu.edu.cn/git/AOSP/<project>.git
#       refs/tags/android-17.0.0_r1 ✓  refs/heads/android17-release ✓
#
# 抗重启：clone 放 /tmp（临时），最终文件落本脚本所在持久盘。
#         若 /tmp clone 被清，脚本自动重建（blobless + depth1，单仓 <1MB）。
# 断点续传：manifest.a17.sha256 已校验过的文件跳过。
# 纪律：原样字节、固定 tag、不改写；失败重试 4 次，仍失败列 MISSING。
# ============================================================

import hashlib
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "aosp17")
TAG = "android-17.0.0_r1"
BASE = "https://mirrors.bfsu.edu.cn/git/AOSP/"

# (本地组名, manifest project, /tmp clone 目录, 要取的路径列表)
REPOS = [
    ("frameworks_base", "platform/frameworks/base", "a17clone", [
        "core/java/android/util/DisplayMetrics.java",  # density 运行时字段 L324 / L439 /160 / L514 ro.sf.lcd_density
        "core/java/android/view/ViewConfiguration.java",  # MIN/MAXIMUM_FLING_VELOCITY 50/8000dp
        "core/java/android/widget/OverScroller.java",  # SplineOverScroller 100 点样条
        "core/java/android/widget/ScrollView.java",  # onAbsorb / 边界残速语义
        "core/java/android/widget/EdgeEffect.java",
        "graphics/java/android/graphics/drawable/RippleShader.java",
        "graphics/java/android/graphics/drawable/RippleBackground.java",  # mBackground.setup(maxRadius, mDensity)
        "core/java/android/view/animation/PathInterpolator.java",
        "core/java/android/view/animation/AccelerateDecelerateInterpolator.java",
        "graphics/java/android/graphics/drawable/RippleAnimationSession.java",
        "graphics/java/android/graphics/drawable/RippleDrawable.java",
        "libs/hwui/effects/StretchEffect.cpp",
        "libs/hwui/effects/StretchEffect.h",
        "packages/SystemUI/compose/core/src/com/android/compose/animation/Bounceable.kt",
        "packages/SystemUI/src/com/android/systemui/qs/panels/ui/viewmodel/BounceableTileViewModel.kt",
    ]),
    ("frameworks_libs_systemui", "platform/frameworks/libs/systemui", "a17_sysui", [
        "monet/src/com/android/systemui/monet/ColorScheme.java",
        "monet/src/com/android/systemui/monet/CustomDynamicColors.java",
        "monet/src/com/android/systemui/monet/DynamicColors.java",
        "monet/src/com/android/systemui/monet/SchemeClock.java",
        "monet/src/com/android/systemui/monet/SchemeClockVibrant.java",
        "monet/src/com/android/systemui/monet/Shades.java",
        "monet/src/com/android/systemui/monet/TonalPalette.java",
        "surfaceeffects/compose/src/com/android/systemui/surfaceeffects/compose/RippleEffectImpl.kt",
        "surfaceeffects/core/src/com/android/systemui/surfaceeffects/core/ripple/RippleShader.kt",
        "surfaceeffects/core/src/com/android/systemui/surfaceeffects/core/ripple/RippleAnimationConfig.kt",
        "surfaceeffects/core/src/com/android/systemui/surfaceeffects/core/shaders/SolidColorShader.kt",
        "surfaceeffects/core/src/com/android/systemui/surfaceeffects/core/shaders/SparkleShader.kt",
        "surfaceeffects/core/src/com/android/systemui/surfaceeffects/core/shaderutil/SdfShaderLibrary.kt",
        "surfaceeffects/core/src/com/android/systemui/surfaceeffects/core/shaderutil/ShaderUtilLibrary.kt",
        "surfaceeffects/core/src/com/android/systemui/surfaceeffects/core/dwellrippleeffect/DwellRippleShader.kt",
        "surfaceeffects/core/src/com/android/systemui/surfaceeffects/core/dwellrippleeffect/DwellEffectConfig.kt",
        "surfaceeffects/core/src/com/android/systemui/surfaceeffects/core/turbulencenoise/TurbulenceNoiseShader.kt",
        "surfaceeffects/core/src/com/android/systemui/surfaceeffects/core/turbulencenoise/TurbulenceNoiseAnimationConfig.kt",
        "surfaceeffects/core/src/com/android/systemui/surfaceeffects/core/glowboxeffect/GlowBoxShader.kt",
        "surfaceeffects/view/src/com/android/systemui/surfaceeffects/view/ripple/MultiRippleController.kt",
        "surfaceeffects/view/src/com/android/systemui/surfaceeffects/view/ripple/MultiRippleView.kt",
        "surfaceeffects/view/src/com/android/systemui/surfaceeffects/view/ripple/RippleAnimation.kt",
        "surfaceeffects/view/src/com/android/systemui/surfaceeffects/view/ripple/RippleView.kt",
        "surfaceeffects/view/src/com/android/systemui/surfaceeffects/view/loadingeffect/LoadingEffect.kt",
        "surfaceeffects/view/src/com/android/systemui/surfaceeffects/view/loadingeffect/LoadingEffectView.kt",
    ]),
    ("external_libmonet", "platform/external/libmonet", "a17_monet", [
        "Android.bp", "LICENSE", "METADATA", "README.md", "TEST_MAPPING",
        "blend/Blend.java", "contrast/Contrast.java", "dislike/DislikeAnalyzer.java",
        "dynamiccolor/ColorSpec.java", "dynamiccolor/ColorSpec2021.java",
        "dynamiccolor/ColorSpec2025.java", "dynamiccolor/ColorSpec2026.java",
        "dynamiccolor/ColorSpecs.java", "dynamiccolor/ContrastCurve.java",
        "dynamiccolor/DynamicColor.java", "dynamiccolor/DynamicScheme.java",
        "dynamiccolor/MaterialDynamicColors.java", "dynamiccolor/ToneDeltaPair.java",
        "dynamiccolor/TonePolarity.java", "dynamiccolor/Variant.java", "energy/EnergyColors.java",
        "hct/Cam16.java", "hct/Hct.java", "hct/HctSolver.java", "hct/ViewingConditions.java",
        "palettes/CorePalette.java", "palettes/CorePalettes.java", "palettes/TonalPalette.java",
        "quantize/PointProvider.java", "quantize/PointProviderLab.java", "quantize/Quantizer.java",
        "quantize/QuantizerCelebi.java", "quantize/QuantizerMap.java", "quantize/QuantizerResult.java",
        "quantize/QuantizerWsmeans.java", "quantize/QuantizerWu.java",
        "scheme/Scheme.java", "scheme/SchemeCmf.java", "scheme/SchemeContent.java",
        "scheme/SchemeExpressive.java", "scheme/SchemeFidelity.java", "scheme/SchemeFruitSalad.java",
        "scheme/SchemeMonochrome.java", "scheme/SchemeNeutral.java", "scheme/SchemeRainbow.java",
        "scheme/SchemeTonalSpot.java", "scheme/SchemeVibrant.java", "score/Score.java",
        "temperature/TemperatureCache.java", "utils/ColorUtils.java", "utils/MathUtils.java",
        "utils/StringUtils.java",
    ]),
    # 该仓库的 git 后端对 promisor 按需 blob fetch 偶发 405/403；
    # 仓库仅 520 路径、完整 clone 764K，直接全量 clone 更稳（ensure_clone 见下）。
    ("apps_ThemePicker", "platform/packages/apps/ThemePicker", "a17_tp_full", [
        "src/com/android/customization/model/color/ColorOption.java",
        "src/com/android/customization/model/color/ColorOptionImpl.kt",
        "src/com/android/customization/model/color/ColorProvider.kt",
        "src/com/android/customization/model/color/ColorProviderUtil.kt",
        "src/com/android/customization/picker/color/ui/binder/ColorOptionIconBinder.kt",
        "src/com/android/customization/picker/color/ui/compose/ColorOption.kt",
        "src/com/android/customization/picker/color/ui/view/ColorOptionIconView.kt",
        "src/com/android/customization/picker/color/ui/viewmodel/ColorOptionIconViewModel.kt",
        "src/com/android/customization/picker/color/ui/viewmodel/ColorOptionViewModel.kt",
    ]),
    ("apps_WallpaperPicker2", "platform/packages/apps/WallpaperPicker2", "a17_wpp2", [
        "res/drawable/option_item_border.xml",
        "src/com/android/wallpaper/picker/option/ui/compose/OptionBounceable.kt",
    ]),
]


def sh(cmd, timeout=300):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                          errors="replace")


def ensure_clone(project, clone_name):
    d = "/tmp/" + clone_name
    if os.path.exists(os.path.join(d, ".git")):
        return d, "reused"
    os.makedirs("/tmp", exist_ok=True)
    url = BASE + project + ".git"
    full = clone_name.endswith("_full")
    for i in range(3):
        cmd = ["git", "-c", "http.lowSpeedLimit=0", "-c", "core.compression=0",
               "clone"]
        if not full:
            cmd += ["--filter=blob:none"]
        cmd += ["--no-checkout", "--depth=1", "--single-branch", "--branch", TAG, url, d]
        r = sh(cmd, timeout=420)
        if r.returncode == 0 and os.path.exists(os.path.join(d, ".git")):
            return d, "cloned"
        time.sleep(2)
    return None, "CLONE_FAIL:" + r.stderr.strip()[:100]


def fetch_one(repo_dir, rel, dest):
    """ls-tree 拿 blob sha → cat-file 取内容（promisor 按需 fetch），带重试。"""
    for attempt in range(4):
        try:
            t = sh(["git", "-C", repo_dir, "ls-tree", "HEAD", "--", rel], timeout=60)
            line = t.stdout.strip()
            if not line:
                return 0, "", "MISSING_IN_TREE"
            sha = line.split("\t")[0].split()[2]
            c = subprocess.run(["git", "-C", repo_dir, "cat-file", "-p", sha],
                               capture_output=True, timeout=90)
            if c.returncode != 0 or not c.stdout:
                raise RuntimeError("cat-file: " + c.stderr.decode("utf8", "replace")[:80])
            data = c.stdout
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "wb") as f:
                f.write(data)
            return len(data), hashlib.sha256(data).hexdigest(), "OK"
        except Exception as e:
            if attempt == 3:
                return 0, "", "FAIL:" + type(e).__name__ + ":" + str(e)[:90]
            time.sleep(1.5 * (attempt + 1))


def load_done():
    p = os.path.join(ROOT, "manifest.a17.sha256")
    done = {}
    if os.path.exists(p):
        for line in open(p, encoding="utf8"):
            parts = line.strip().split("  ", 1)
            if len(parts) == 2:
                done[parts[1]] = parts[0]
    return done


def process(repo, done):
    group, project, clone_name, paths = repo
    rows, pending = [], []
    for p in paths:
        rel = "aosp17/" + group + "/" + p
        dest = os.path.join(ROOT, rel)
        if rel in done and os.path.exists(dest):
            data = open(dest, "rb").read()
            if hashlib.sha256(data).hexdigest() == done[rel]:
                rows.append((group, project, p, len(data), done[rel], "OK(cached)"))
                continue
        pending.append((p, dest))
    if not pending:
        return rows  # 全部已在盘，完全不碰网络（沙箱重启/镜像挂掉也安全）
    d, state = ensure_clone(project, clone_name)
    if not d:
        return rows + [(group, project, p, 0, "", state) for p, _ in pending]
    for p, dest in pending:
        n, sha, st = fetch_one(d, p, dest)
        rows.append((group, project, p, n, sha, st))
    return rows


def main():
    os.makedirs(OUT, exist_ok=True)
    done = load_done()
    print(f"[A17] tag={TAG} | 断点续传已校验 {len(done)} 个 | 输出 {OUT}")
    all_rows = []
    with ThreadPoolExecutor(max_workers=5) as ex:
        futs = {ex.submit(process, r, done): r[0] for r in REPOS}
        for f in as_completed(futs):
            rows = f.result()
            all_rows.extend(rows)
            print(f"  {futs[f]:<26} {len([r for r in rows if r[5].startswith('OK')])}/{len(rows)} OK")
    all_rows.sort(key=lambda x: (x[0], x[2]))

    ok = [r for r in all_rows if r[5].startswith("OK")]
    bad = [r for r in all_rows if not r[5].startswith("OK")]
    with open(os.path.join(ROOT, "A17_SOURCES.tsv"), "w", encoding="utf8") as f:
        f.write("group\tmanifest_project\toriginal_path\tlocal_path\ttag\tbytes\tsha256\tstatus\tsource_url\n")
        for g, proj, p, n, sha, st in all_rows:
            url = BASE + proj + ".git  (" + TAG + ":" + p + ")"
            f.write(f"{g}\t{proj}\t{p}\taosp17/{g}/{p}\t{TAG}\t{n}\t{sha}\t{st}\t{url}\n")
    with open(os.path.join(ROOT, "manifest.a17.sha256"), "w", encoding="utf8") as f:
        for g, proj, p, n, sha, st in ok:
            f.write(f"{sha}  aosp17/{g}/{p}\n")
    if bad:
        with open(os.path.join(ROOT, "MISSING.a17.md"), "w", encoding="utf8") as f:
            f.write("# A17 未取到的文件（不伪造）\n\n")
            for g, proj, p, n, sha, st in bad:
                f.write(f"- `{g}/{p}` — {st}\n  - {BASE}{proj}.git @ {TAG}\n")
    else:
        try:
            os.remove(os.path.join(ROOT, "MISSING.a17.md"))
        except OSError:
            pass
    print(f"[A17] OK {len(ok)} / FAIL {len(bad)} / 合计 {sum(r[3] for r in ok):,} B")
    for r in bad:
        print("  MISS", r[0], r[2], r[5])
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
