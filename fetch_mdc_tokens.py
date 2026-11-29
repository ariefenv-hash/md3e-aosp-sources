#!/usr/bin/env python3
"""MDC-Android 1.14.0 lib/ 下全部 res/values/{tokens,dimens}.xml 断点续传拉取。

用于核对项目里标 ◇「规范默认 / 未 token 化」的取值到底有没有源码出处。
已校验文件完全不碰网络；tree 清单走 GitHub API，单文件走 raw，8 线程并发 + 2 次重试。
"""
import json, os, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

TAG = "1.14.0"
REPO = "material-components/material-components-android"
BASE = f"https://raw.githubusercontent.com/{REPO}/{TAG}/"
TREE = f"https://api.github.com/repos/{REPO}/git/trees/{TAG}?recursive=1"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mdc-android", TAG)
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "MDC_TOKENS.tsv")
SHAFILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "manifest.mdc.sha256")
PAT = ("lib/java/com/google/android/material/", "/res/values/")


def tree_paths():
    req = urllib.request.Request(TREE, headers={"User-Agent": "Mozilla/5.0"})
    d = json.loads(urllib.request.urlopen(req, timeout=60).read())
    return sorted(
        x["path"] for x in d.get("tree", [])
        if x["path"].startswith(PAT[0]) and PAT[1] in x["path"]
        and x["path"].endswith(("tokens.xml", "dimens.xml"))
    )


def get_one(p):
    dest = os.path.join(OUT, p)
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return ("skip", p)
    for a in range(2):
        try:
            req = urllib.request.Request(BASE + p, headers={"User-Agent": "Mozilla/5.0"})
            b = urllib.request.urlopen(req, timeout=30).read()
            if b:
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                open(dest, "wb").write(b)
                return ("ok", p)
        except Exception as e:
            if a == 1:
                return ("fail", p + ": " + str(e)[:60])
            time.sleep(0.5)
    return ("fail", p)


def main():
    import hashlib
    paths = tree_paths()
    print(f"[MDC] tag={TAG} | tree 命中 {len(paths)} 份 tokens/dimens.xml")
    r = {"ok": 0, "skip": 0, "fail": []}
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(get_one, p): p for p in paths}
        for f in as_completed(futs):
            status, info = f.result()
            if status == "fail":
                r["fail"].append(info)
            else:
                r[status] += 1
    print(f"[MDC] ok={r['ok']} skip={r['skip']} fail={len(r['fail'])}")
    for x in r["fail"][:8]:
        print("  ❌", x)
    rows = []
    for p in paths:
        dest = os.path.join(OUT, p)
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            b = open(dest, "rb").read()
            rows.append((p, "mdc-android/" + TAG + "/" + p, len(b),
                         hashlib.sha256(b).hexdigest(), "OK"))
        else:
            rows.append((p, "mdc-android/" + TAG + "/" + p, 0, "", "FAIL"))
    with open(MANIFEST, "w", encoding="utf8") as f:
        f.write("original_path\tlocal_path\ttag\tbytes\tsha256\tstatus\tsource_url\n")
        for p, rel, n, sha, st in rows:
            f.write(f"{p}\t{rel}\t{TAG}\t{n}\t{sha}\t{st}\t{BASE}{p}\n")
    with open(SHAFILE, "w", encoding="utf8") as f:
        for p, rel, n, sha, st in rows:
            if st == "OK":
                f.write(f"{sha}  {rel}\n")
    ok = [x for x in rows if x[4] == "OK"]
    print(f"[MDC] 清单 {len(ok)}/{len(rows)} OK / {sum(x[2] for x in ok):,} B")


if __name__ == "__main__":
    main()
