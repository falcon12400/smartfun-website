"""重生審核標「重生」的照片，並替有 refBase 但沒照片的新關卡生圖：讀清單 → Codex 生圖 → 上傳雲端硬碟 → 換上關卡、標「待審核」。

誰執行結果都一樣（使用者 #1689）。
  py -3 _tools/redo.py --list          只列出要做哪些
  py -3 _tools/redo.py                 全部做完
  py -3 _tools/redo.py --only p26-02   只做某一關
  py -3 _tools/redo.py --from <資料夾>  不生圖，改用資料夾裡已畫好的 <關卡>_vNN.png

參考圖只用「遮臉版」：AI重繪/_遮臉參考/<原照檔名>.jpg。沒有遮臉版的照片會列出來並跳過，
絕不把原始照片送出去。生圖用 Codex 桌面版附的 codex.exe（吃 Codex 額度）。
"""
import argparse, glob, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ART = Path("D:/Document/聰明動/網頁/AI重繪")
MASKED = ART / "_遮臉參考"
SCALE = ART / "_比例參考"          # <器材編號>.jpg
DRIVE = Path("G:/我的雲端硬碟/聰明動/聰明動器材網頁")
SPECS = Path("D:/VSCode/gemini-web-automation/specs/equipment.json")
FIREBASE = ["node", "E:/DevTools/firebase-cli/node_modules/firebase-tools/lib/bin/firebase.js"]
PROJECT = ["--project", "smartfunyearendparty"]
THUMB = "https://drive.google.com/thumbnail?id={}&sz=w1600"

COMMON = """請用內建生圖工具生成「一張」圖，不要寫程式、不要跑指令。以附圖為參考重畫：
橫式 4:3、寫實攝影風；明亮乾淨的體能教室（淺木地板、米白牆、淡彩三角旗，沒有雜物）。
附圖模糊處畫成虛構的約 5 歲小朋友（或虛構大人），成品裡每張臉都要清晰自然，不可保留任何模糊或馬賽克；衣服素面單色，不沿用制服配色、拼色、條紋、校徽、文字。
動作、人數、人與教具的相對位置忠實附圖；教具形狀、層數忠實附圖，不多畫其他器材；人物與教具完整入鏡。"""


class Quota(Exception):
    pass


def firebase(*args):
    p = subprocess.run([*FIREBASE, *args, *PROJECT], capture_output=True, env={**os.environ, "MSYS_NO_PATHCONV": "1"})
    if p.returncode:
        raise SystemExit("資料庫指令失敗：" + p.stderr.decode("utf-8", "replace")[-500:])
    return p.stdout.decode("utf-8")


def database():
    return json.loads(firebase("database:get", "/smartfunTest"))


def drive_files():
    out = {}

    def walk(node, folder):
        for f in node.get("files", []):
            out[f["id"]] = (folder, f["name"])
        for c in node.get("folders", []):
            walk(c, folder / c["name"])

    walk(json.loads((ROOT / "edit/drive-manifest.json").read_text(encoding="utf-8"))["root"], DRIVE)
    return out


def base_of(name):
    m = re.match(r"^(.*?)_v\d+", name)
    return m.group(1) if m else Path(name).stem


def version_of(name):
    m = re.search(r"_v(\d+)", name)
    return int(m.group(1)) if m else 0


def site_key(path):
    """網站內建舊圖（p03/xxx.jpg）在資料庫的狀態鍵，和 edit.js 的 statusKey 相同。"""
    return "x_" + re.sub(r"[.$#\[\]/]", "_", path)[-300:]


def todo(db, files, only):
    items = []
    site_map = json.loads((ROOT / "edit/site-photo-map.json").read_text(encoding="utf-8"))   # 內建舊圖 → 雲端硬碟代碼
    for aid, act in sorted(db.get("activities", {}).items()):
        if only and aid not in only:
            continue
        if not act.get("photos") and act.get("refBase"):      # 還沒有照片的新關卡
            items.append({"aid": aid, "fid": None, "folder": DRIVE / act["driveFolder"], "base": act["refBase"],
                          "version": 0, "key": f"{aid}_v00", "note": "", "title": act.get("name", ""),
                          "intro": act.get("intro", "")})
        for url in act.get("photos") or []:
            m = re.search(r"id=([\w-]{20,})", url)
            status_id = m.group(1) if m else site_key(url)
            if db.get("photoStatus", {}).get(status_id) != "redo":
                continue
            fid = m.group(1) if m else site_map.get(url)
            if fid not in files:
                print(f"{aid}：標了重生但找不到來源檔，跳過（{url}）")
                continue
            folder, name = files[fid]
            suffix = "" if m else "_" + Path(url).stem          # 同一關多張內建舊圖要分開
            items.append({"aid": aid, "fid": status_id, "url": url, "folder": folder, "base": base_of(name),
                          "version": version_of(name), "key": f"{aid}_v{version_of(name):02d}{suffix}",
                          "note": db.get("photoNotes", {}).get(status_id, ""), "title": act.get("name", "")})
    return items


def note_text(note):
    return note.get("text", "") if isinstance(note, dict) else str(note or "")


def prompt_for(item):
    lines = [COMMON, f"玩法名稱：{item['title']}"]
    if item.get("intro"):
        lines.append(f"玩法：{item['intro']}")
    spec = json.loads(SPECS.read_text(encoding="utf-8"))["equipment"].get(item["aid"].split("-")[0], {}) if SPECS.exists() else {}
    if spec:
        lines.append(f"教具：{spec.get('name', '')}。{spec.get('geometry', '')}")
        lines += [f"- {p.get('name')}：{p.get('shape')}" for p in spec.get("parts_detail", [])]
        for key, label in (("connections", "連接方式"), ("assembly_forbid", "不可這樣組"), ("forbid", "禁止")):
            if spec.get(key):
                lines.append(f"{label}：{json.dumps(spec[key], ensure_ascii=False)}")
    if note_text(item["note"]):
        lines.append(f"【最重要：上一張被退回的原因，一定要改好】{note_text(item['note'])}")
    return "\n".join(lines)


def codex_exe():
    found = glob.glob(os.path.expandvars("%LOCALAPPDATA%/OpenAI/Codex/bin/*/codex.exe"))
    if not found:
        raise SystemExit("找不到 Codex 桌面版的 codex.exe")
    return max(found, key=os.path.getmtime)


def generate(item, ref):
    images_in, prompt = [str(ref)], prompt_for(item)
    spec = json.loads(SPECS.read_text(encoding="utf-8"))["equipment"].get(item["aid"].split("-")[0], {}) if SPECS.exists() else {}
    product = next((p for p in spec.get("reference_full") or [] if Path(p).exists()), None)
    if product:                                              # 教具本身以商品照為準（只有教具、沒有人）
        images_in.append(product)
        prompt += ("\n第二張附圖是這件教具的商品照：教具的形狀、每一塊的條紋層數與粗細、配色、配件一律照商品照，"
                   "一層一層畫清楚、不可減少或合併；第一張只用來參考人的動作與教具擺放位置，不要沿用第一張的教具花紋。")
    scale = SCALE / f"{item['aid'].split('-')[0]}.jpg"        # 使用者認可比例的成品圖（AI 圖，沒有真人）
    if scale.exists():
        images_in.append(str(scale))
        prompt += "\n最後一張附圖只用來參考「教具和小朋友的大小比例」（使用者認可），構圖與動作仍照第一張；第一張因拍攝角度看起來較大時，以它的比例為準。"
    with tempfile.TemporaryDirectory() as tmp:
        p = subprocess.run([codex_exe(), "exec", "--skip-git-repo-check", "-s", "read-only", "-i", ",".join(images_in), "-"],
                           cwd=tmp, input=prompt.encode("utf-8"), capture_output=True, timeout=900)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    limit = re.search(r"usage limit.*?try again at ([^\n.]+(?:\.m\.)?)", out)
    if limit:
        raise Quota(limit.group(1))
    session = re.search(r"session id: (\S+)", out)
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    images = list((home / "generated_images" / session.group(1)).glob("*.png")) if session else []
    return max(images, key=os.path.getmtime) if images else None


def upload(item, image):
    item["folder"].mkdir(parents=True, exist_ok=True)
    pattern = re.compile(re.escape(item["base"]) + r"_v(\d+)")
    used = [int(m.group(1)) for f in item["folder"].iterdir() if (m := pattern.match(f.name))]
    target = item["folder"] / f"{item['base']}_v{max(used, default=0) + 1:02d}_codex.jpg"
    Image.open(image).convert("RGB").save(target, quality=92)
    return target.name


def publish(done):
    """done: [(item, 新檔名)]。更新清單、換照片、確認寫進去了。"""
    subprocess.run([sys.executable, str(ROOT / "_tools/drive_manifest.py"), "--wait", "600"], check=False)
    files = drive_files()
    by_name = {(folder, name): fid for fid, (folder, name) in files.items()}
    db, update, swapped = database(), {}, []
    for item, name in done:
        new = by_name.get((item["folder"], name))
        if not new:
            print(f"{item['key']}：雲端硬碟還沒同步好，這次沒換上（下次執行會重做）")
            continue
        path = f"activities/{item['aid']}/photos"
        photos = update.get(path) or list(db["activities"][item["aid"]].get("photos") or [])
        update[f"photoStatus/{new}"] = "review"
        if item["fid"]:
            update[path] = [THUMB.format(new) if u == item["url"] else u for u in photos]
            update[f"photoStatus/{item['fid']}"] = None
            update[f"photoNotes/{item['fid']}"] = None
        else:
            update[path] = photos + [THUMB.format(new)]
        swapped.append((item, new))
    if not update:
        return
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(update, f, ensure_ascii=False)
    firebase("database:update", "/smartfunTest", f.name, "--force")
    os.unlink(f.name)
    after = database()
    for item, new in swapped:
        ok = any(new in u for u in after["activities"][item["aid"]].get("photos", []))
        print(f"{item['key']}：{'已換上，待審核' if ok else '寫入後又被蓋回舊圖，請再執行一次'}")
    git = ["git", "-C", str(ROOT)]
    if subprocess.run([*git, "diff", "--quiet", "--", "edit/drive-manifest.json"]).returncode:
        subprocess.run([*git, "commit", "-m", "照片清單：重生照片", "--", "edit/drive-manifest.json"], check=True)
        # 別人可能剛發布過：先併進來。清單衝突時以本機剛產生的為準（它讀的是最新的雲端硬碟）
        subprocess.run([*git, "fetch", "-q", "origin", "gh-pages"], check=False)
        subprocess.run([*git, "merge", "-q", "--no-edit", "-X", "ours", "origin/gh-pages"], check=False)
        if subprocess.run([*git, "push", "origin", "HEAD:gh-pages"]).returncode:
            print("照片已換好，但照片清單沒有發布成功（不影響網站顯示）；請再執行一次或通知維護者。")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--only", nargs="*", default=[])
    ap.add_argument("--from", dest="source")
    a = ap.parse_args()
    MASKED.mkdir(exist_ok=True)
    lock = ART / "_redo.lock"
    if lock.exists() and time.time() - lock.stat().st_mtime < 3600:
        raise SystemExit("另一個重生工作正在跑（或一小時內異常中斷過：刪掉 AI重繪/_redo.lock 再試）")
    items = todo(database(), drive_files(), set(a.only))
    print(f"要重生 {len(items)} 張")
    for it in items:
        has = "" if a.source or (MASKED / f"{it['base']}.jpg").exists() else "（缺遮臉版，會跳過）"
        print(f"  {it['key']} {it['title']} {note_text(it['note'])[:40]}{has}")
    if a.list or not items:
        return
    done = []
    lock.write_text(str(os.getpid()))
    try:
        for it in items:
            lock.touch()
            if a.source:
                image = Path(a.source) / f"{it['key']}.png"
                image = image if image.exists() else None
            else:
                ref = MASKED / f"{it['base']}.jpg"
                if not ref.exists():
                    continue
                print(f"生圖 {it['key']} …", flush=True)
                try:
                    image = generate(it, ref)
                except Quota as q:
                    print(f"Codex 額度用完，{q} 之後再執行一次即可接著做")
                    break
                except subprocess.TimeoutExpired:
                    image = None
            if not image:
                print(f"{it['key']}：沒有拿到圖，跳過")
                continue
            done.append((it, upload(it, image)))
        if done:
            publish(done)
        print(f"完成 {len(done)}／{len(items)} 張")
    finally:
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
