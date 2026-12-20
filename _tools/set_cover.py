"""換器材封面：圖片上傳雲端硬碟 → 資料庫指向新圖。不用提交、不用發布，重新整理網頁就看得到（使用者 #1887）。

  py -3 _tools/set_cover.py <器材編號> <圖片路徑>      例：py -3 _tools/set_cover.py p12 D:/…/p12_cover.jpg

不要再用「覆蓋 assets/img 檔案＋發布」的方式換封面（要等發布與瀏覽器暫存）。
"""
import argparse, json, re, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from redo import DRIVE, ROOT, database, firebase

THUMB = "https://drive.google.com/thumbnail?id={}&sz=w1000"


def find(node, folder, name):
    for sub in node.get("folders", []):
        if sub["name"] == folder:
            return next((f["id"] for f in sub.get("files", []) if f["name"] == name), None)
    return None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("equipment")
    ap.add_argument("image")
    a = ap.parse_args()
    eq = database().get("equipment", {}).get(a.equipment)
    if not eq:
        raise SystemExit(f"資料庫沒有器材 {a.equipment}")
    folder = DRIVE / eq["name"]
    folder.mkdir(parents=True, exist_ok=True)
    used = [int(m.group(1)) for f in folder.iterdir() if (m := re.match(rf"封面_{a.equipment}_v(\d+)", f.name))]
    name = f"封面_{a.equipment}_v{max(used, default=0) + 1:02d}.jpg"
    image = Image.open(a.image).convert("RGB")
    image.thumbnail((1600, 1600))
    image.save(folder / name, quality=90)
    print(f"已放進雲端硬碟：{eq['name']}/{name}，等待同步…")
    with tempfile.TemporaryDirectory() as tmp:
        listing = Path(tmp) / "manifest.json"   # 只拿檔案代碼，不動倉庫裡的清單
        subprocess.run([sys.executable, str(ROOT / "_tools/drive_manifest.py"), "--wait", "600", "--out", str(listing)], check=False, capture_output=True)
        fid = find(json.loads(listing.read_text(encoding="utf-8"))["root"], eq["name"], name)
        if not fid:
            raise SystemExit("雲端硬碟還沒同步好，封面沒有換；等一下再執行一次。")
        update = Path(tmp) / "update.json"
        update.write_text(json.dumps({"image": THUMB.format(fid)}), encoding="utf-8")
        firebase("database:update", f"/smartfunTest/equipment/{a.equipment}", str(update), "--force")
        listed = Path(tmp) / "covers.json"          # 編輯頁「換封面」靠這份清單，不用等照片清單發布
        listed.write_text(json.dumps({fid: name}, ensure_ascii=False), encoding="utf-8")
        firebase("database:update", f"/smartfunTest/coverList/{a.equipment}", str(listed), "--force")
    if database()["equipment"][a.equipment].get("image") != THUMB.format(fid):
        raise SystemExit("資料庫沒有寫進去，請再試一次。")
    try:
        sys.path.insert(0, str(Path(__file__).parent)); from hist import log as hist_log
        hist_log(f"更換封面：{eq['name']}（{name}）", kind="photo", who="系統（換封面）", eq=a.equipment)
    except Exception as e:
        print("編輯紀錄寫入略過：", e)
    print(f"{eq['name']} 封面已換好。重新整理網頁就看得到（開著的編輯頁要先重新整理，避免蓋回舊封面）。")


if __name__ == "__main__":
    main()
