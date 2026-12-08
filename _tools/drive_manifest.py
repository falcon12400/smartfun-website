"""把 Google 雲端硬碟「聰明動器材網頁」資料夾的照片清單（檔名＋檔案代碼）寫成 edit/drive-manifest.json。

編輯測試頁的「新增照片」面板從這份清單挑照片、顯示縮圖，不需要 API 金鑰、不需要登入。
每次把新照片上傳到雲端硬碟（放進 G:\\我的雲端硬碟\\聰明動\\聰明動器材網頁\\ 底下）之後，執行一次本工具更新清單，再發布網站：

  py -3 _tools/drive_manifest.py [--wait 180] [--out edit/drive-manifest.json]

隱私：不列入「修改前」資料夾（若仍存在）、總覽／比對圖（含 00_總覽_*），以及沒有 AI 版本後綴（_v01 等）的原始真人照（LINE_ALBUM_*、原圖-*），因為清單會放進公開倉庫。

做法：讀本機 Google Drive for Desktop 的中繼資料快取（只讀、複製一份來查，不改雲端、不改快取），
找出資料夾「聰明動器材網頁」底下所有子資料夾與圖片。上傳後 Drive 需要一點時間同步才會有檔案代碼，
所以工具會比對本機資料夾的圖片檔，還沒同步的最多等 --wait 秒；等不到就列出缺哪些、並以結束碼 2 提醒。
縮圖網址由網頁用 https://drive.google.com/thumbnail?id=<代碼> 組出（資料夾要設成「知道連結的人可檢視」）。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

ROOT_NAME = "聰明動器材網頁"
LOCAL_ROOT = Path(r"G:\我的雲端硬碟\聰明動") / ROOT_NAME
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic"}
# 隱私：清單會放進公開倉庫，所以不列入含真人原照的資料夾與檔案：
# - 「修改前」子資料夾（防呆保留）
# - 檔名含「總覽／比對」（含 00_總覽_*，內含原照抽出的真人）
# - 未帶 AI 版本後綴（_v01、_v02…）的 LINE_ALBUM 或 原圖 檔案（原始真人照）
EXCLUDE_FOLDERS = {"修改前"}
EXCLUDE_ALWAYS = re.compile(r"總覽|比對")
RAW_PREFIX = re.compile(r"LINE_ALBUM|原圖")
AI_VERSION = re.compile(r"_v\d+(?:_|\.)")


def is_excluded_name(name: str) -> bool:
    if EXCLUDE_ALWAYS.search(name):
        return True
    if RAW_PREFIX.search(name) and not AI_VERSION.search(name):
        return True
    return False


def drivefs_dir() -> Path:
    base = Path(os.environ["LOCALAPPDATA"]) / "Google" / "DriveFS"
    for d in base.iterdir():
        if (d / "metadata_sqlite_db").exists():
            return d
    raise SystemExit("找不到 Google Drive for Desktop 的中繼資料快取（metadata_sqlite_db）")


def open_copy():
    src = drivefs_dir()
    tmp_base = Path(r"E:\Temp") if Path(r"E:\Temp").exists() else None   # 不把暫存放 C 槽
    tmp = Path(tempfile.mkdtemp(dir=tmp_base))
    for n in ("metadata_sqlite_db", "metadata_sqlite_db-wal", "metadata_sqlite_db-shm"):
        if (src / n).exists():
            shutil.copy2(src / n, tmp / n)
    con = sqlite3.connect("file:" + str(tmp / "metadata_sqlite_db").replace("\\", "/") + "?mode=ro", uri=True)
    return con, tmp


def natural(s: str):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def build(con, originals=None, folders=None) -> dict:
    row = con.execute("select stable_id,id from items where local_title=? and is_folder=1 and trashed=0 and is_tombstone=0", (ROOT_NAME,)).fetchone()
    if not row:
        raise SystemExit(f"快取裡找不到資料夾「{ROOT_NAME}」")

    def children(sid):
        return con.execute(
            "select i.stable_id,i.id,i.local_title,i.is_folder,i.mime_type from stable_parents p join items i on i.stable_id=p.item_stable_id "
            "where p.parent_stable_id=? and i.trashed=0 and i.is_tombstone=0", (sid,)).fetchall()

    def walk(sid, cid, name):
        node = {"id": cid, "name": name, "folders": [], "files": []}
        for csid, ccid, title, is_folder, mime in children(sid):
            if not ccid or str(ccid).startswith("local-"):
                continue   # Drive 尚未同步完成前的本機暫時代碼，略過讓 --wait 繼續等真代碼
            if is_folder:
                if (title or "") in EXCLUDE_FOLDERS:
                    continue
                node["folders"].append(walk(csid, ccid, title or ""))
            elif originals is not None and RAW_PREFIX.search(title or "") and not AI_VERSION.search(title or "") and not EXCLUDE_ALWAYS.search(title or "") and Path(title or "").suffix.lower() in IMAGE_EXT:
                originals[re.sub(r"[.$#\[\]/]", "_", Path(title).stem)] = ccid   # 原始照只進私有清單（不進公開倉庫）
                if folders is not None:
                    folders[re.sub(r"[.$#\[\]/]", "_", Path(title).stem)] = name
            elif ((mime or "").lower().startswith("image/") or Path(title or "").suffix.lower() in IMAGE_EXT) and not is_excluded_name(title or ""):
                node["files"].append({"id": ccid, "name": title or ""})
        node["folders"].sort(key=lambda x: natural(x["name"]))
        node["files"].sort(key=lambda x: natural(x["name"]))
        return node

    return walk(row[0], row[1], ROOT_NAME)


def count_images(node) -> int:
    return len(node["files"]) + sum(count_images(f) for f in node["folders"])


def names_in(node, prefix=()):
    out = {(prefix, f["name"]) for f in node["files"]}
    for sub in node["folders"]:
        out |= names_in(sub, prefix + (sub["name"],))
    return out


def local_images():
    out = set()
    if LOCAL_ROOT.exists():
        for p in LOCAL_ROOT.rglob("*"):
            if p.is_file() and p.suffix.lower() in IMAGE_EXT and not is_excluded_name(p.name) and not (set(p.relative_to(LOCAL_ROOT).parts[:-1]) & EXCLUDE_FOLDERS):
                out.add((tuple(p.relative_to(LOCAL_ROOT).parts[:-1]), p.name))
    return out


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "edit" / "drive-manifest.json"))
    ap.add_argument("--wait", type=int, default=0, help="本機有、雲端快取還沒有的圖片，最多等幾秒（上傳後同步需要時間）")
    ap.add_argument("--originals-out", default="", help="另存「原始照片代碼」私有清單（不要提交；用 firebase database:set 存到 smartfunPrivate）")
    a = ap.parse_args(argv)
    deadline = time.time() + a.wait
    while True:
        con, tmp = open_copy()
        try:
            originals = {} if a.originals_out else None
            folders = {}
            tree = build(con, originals, folders)
        finally:
            con.close(); shutil.rmtree(tmp, ignore_errors=True)
        missing = sorted(local_images() - names_in(tree))
        if not missing or time.time() >= deadline:
            break
        time.sleep(10)
    manifest = {"folderId": tree["id"], "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "root": tree}
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmpfile = out.with_suffix(".tmp")
    tmpfile.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmpfile, out)
    if a.originals_out:
        Path(a.originals_out).write_text(json.dumps({"driveOriginals": originals, "driveOriginalFolders": folders}, ensure_ascii=False), encoding="utf-8")
        print(f"已寫入私有原照清單 {a.originals_out}：{len(originals)} 張（用 firebase database:set 存到 /smartfunPrivate，不要提交）")
    print(f"已寫入 {out}：{count_images(tree)} 張圖片，{len(tree['folders'])} 個子資料夾")
    if missing:
        print(f"⚠ 本機有 {len(missing)} 張圖還沒同步到雲端（清單裡沒有它們的代碼）：")
        for pth, name in missing[:20]:
            print("  ", "/".join(pth + (name,)))
        print("等 Google Drive 同步完成後再執行一次（可加 --wait 300）。")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
