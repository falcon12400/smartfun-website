"""把網站 assets/plays.js 使用的本機玩法照路徑對應到 Google 雲端硬碟 AI 圖檔案代碼，輸出 edit/site-photo-map.json。

用途：編輯頁「新增照片」可標示「這關已有的照片」（因為內建照片是本機路徑如 p19/real-1-ball.jpg，
網頁需要這份對照表才能認出它對應 edit/drive-manifest.json 裡的哪個雲端檔案代碼）。

隱私：只從 edit/drive-manifest.json（已排除原照與總覽）挑選 AI 重繪圖的代碼，絕不收錄真人原照。

用法：
  py -3 _tools/site_photo_map.py
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from PIL import Image

WEB_ROOT = Path(__file__).resolve().parent.parent
DRIVE_ROOT = Path(r"G:\我的雲端硬碟\聰明動\聰明動器材網頁")
MANIFEST_PATH = WEB_ROOT / "edit" / "drive-manifest.json"
PLAYS_PATH = WEB_ROOT / "assets" / "plays.js"
OUT_PATH = WEB_ROOT / "edit" / "site-photo-map.json"


def dhash(path: Path, size: int = 16) -> int:
    with Image.open(path) as im:
        im = im.convert("L").resize((size + 1, size), Image.Resampling.LANCZOS)
        px = list(im.getdata())
    bits = 0
    for y in range(size):
        row = y * (size + 1)
        for x in range(size):
            bits = (bits << 1) | (1 if px[row + x] > px[row + x + 1] else 0)
    return bits


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    # Only index AI images already vetted & present in edit/drive-manifest.json
    drive_entries: list[tuple[str, str, int]] = []  # (file_id, rel_name, hash)

    def walk(node: dict, prefix: tuple[str, ...] = ()) -> None:
        for f in node.get("files", []):
            rel = Path(*prefix, f["name"])
            local_p = DRIVE_ROOT / rel
            if local_p.exists() and f.get("id"):
                drive_entries.append((f["id"], str(rel).replace("\\", "/"), dhash(local_p)))
        for sub in node.get("folders", []):
            walk(sub, prefix + (sub["name"],))

    walk(manifest["root"])
    if not drive_entries:
        raise SystemExit("找不到任何可比對的雲端 AI 圖（請確認 G: 雲端硬碟已掛載且已跑過 drive_manifest.py）")

    plays_text = PLAYS_PATH.read_text(encoding="utf-8")
    rel_paths = sorted(set(re.findall(r"['\"]([a-z0-9_-]+/[^'\"\s]+\.(?:jpg|jpeg|png))['\"]", plays_text, re.I)))

    mapping: dict[str, str] = {}
    unmatched: list[str] = []
    for rel in rel_paths:
        local_web = WEB_ROOT / "assets" / "photos" / rel
        if not local_web.exists():
            unmatched.append(f"{rel} (missing on disk)")
            continue
        wh = dhash(local_web)
        best_id, best_name, best_dist = min(
            ((fid, name, (wh ^ dh).bit_count()) for fid, name, dh in drive_entries),
            key=lambda x: x[2],
        )
        if best_dist <= 8:
            mapping[rel] = best_id
        else:
            unmatched.append(f"{rel} (best={best_name}, dist={best_dist})")

    tmp = OUT_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(mapping, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, OUT_PATH)
    print(f"已寫入 {OUT_PATH}：成功對應 {len(mapping)} / {len(rel_paths)} 筆玩法照路徑")
    if unmatched:
        print(f"⚠ 未對應 {len(unmatched)} 筆：")
        for u in unmatched:
            print("  -", u)
    return 0


if __name__ == "__main__":
    sys.exit(main())
