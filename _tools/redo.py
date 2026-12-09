"""重生審核標「重生」的照片，並替有 refBase 但沒照片的新關卡生圖：讀清單 → 生圖（Gemini 網頁版，不行才 Codex）→ 驗圖 → 上傳雲端硬碟 → 換上關卡、標「待審核」。

誰執行結果都一樣（使用者 #1689）。
  py -3 _tools/redo.py --list          只列出要做哪些
  py -3 _tools/redo.py                 全部做完
  py -3 _tools/redo.py --only p26-02   只做某一關
  py -3 _tools/redo.py --from <資料夾>  不生圖，改用資料夾裡已畫好的 <關卡>_vNN.png

參考圖只用「遮臉版」：AI重繪/_遮臉參考/<原照檔名>.jpg。沒有遮臉版的照片會列出來並跳過，
絕不把原始照片送出去。

選路（細節在 engines.py）：
  - 生圖先用 Gemini 網頁版；連續 2 次拿不到圖就冷卻 60 分鐘，改用 Codex（桌面版的 codex.exe，吃 Codex 額度）。
  - 成品先讓臨時對話看一眼（agy → Claude／Codex），明顯有問題就重畫一次，第二張一律送使用者審核。

熔斷保護（自動排程每幾分鐘跑一次，使用者要求一直失敗就停）：
  - 同一張失敗 2 次：之後跳過它（改了重生說明才會再試）。
  - 連續 2 次沒拿到圖：寫 AI重繪/_redo.paused 整個暫停；
    出現新的待重生項目時自動解除，或人工執行 py -3 _tools/redo.py --resume。

額度保護（用 Codex 生圖前向本機平台查額度；不寫暫停檔，重置或進入放行時間後下次自動繼續）：
  - 用量到 STOP_AT％ 就停；快重置時（5 小時視窗 30 分鐘內、每週視窗 4 小時內）放行用到完。
  - 查不到額度時照常執行；--ignore-quota 可略過保護。--codex-only 不用 Gemini。
"""
import argparse, glob, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from engines import QUOTA_WINDOWS, Gemini, all_quota, judge, quota_block, record_unknown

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


# 兩段式：第 1 步只把人物局部轉成乾淨 2D 卡通（鎖定姿態、教具不動），第 2 步再把卡通人物轉成全新寫實人物。
# 先切斷原照的像素血緣，人物才會真的換新、動作又不會跑掉（agy 實測，使用者 2026-12-09 同意多生一次換品質）。
CLASS_STYLE = ("統一教室風格：明亮乾淨的北歐簡約風室內兒童體能教室，淺橡木色霧面木質地板（無任何彩色或黑色膠帶與雜物）、"
               "柔和暖米白色素面牆面與白色踢腳板（可點綴淡莫蘭迪色小布三角旗，無白板、黑板、海報、雜物籃或文字）、"
               "均勻明亮的自然日光窗光、35mm 單眼寫實紀錄攝影風、人物穿素面單色運動服與乾淨運動鞋")
STEP1 = """請用內建生圖工具生成「一張」圖，不要寫程式、不要跑指令。這是「局部修圖」，附圖是遮臉的實拍照：
1. 只把照片裡的「人物」（小朋友與大人）局部重畫成乾淨的 2D 卡通角色：每張臉清晰可愛、素面單色衣褲，不可有馬賽克、模糊、口罩、制服圖案、校徽、文字或名字。
2. 人數、動作姿態、手腳位置、面向方向、人與教具的相對位置 100% 鎖定附圖，不可改動作。
3. 教具 100% 保持實拍原樣不動（形狀、層數、顏色、數量、擺放位置都不變），不要新增或刪除教具。
4. 背景換成統一體能教室，清掉雜物、地板膠帶與切半的路人。人物與教具完整入鏡，橫式 4:3。"""
STEP2 = """請用內建生圖工具生成「一張」圖，不要寫程式、不要跑指令。附圖是構圖草稿，裡面的人物是 2D 卡通角色：
1. 把每位卡通人物重畫成全新、自然的寫實台灣小朋友（約 5 歲）或大人（老師），臉部清晰自然、表情自然；衣服素面單色。
2. 人數、動作姿態、手腳位置、面向方向、人與教具的相對位置 100% 沿用附圖，不可改動作。
3. 教具 100% 原封不動（形狀、層數、顏色、數量、位置都不變），不要新增或刪除教具。
4. 清掉地板上殘留的膠帶線與雜物，統一光影。橫式 4:3、寫實攝影風，人物與教具完整入鏡。"""
EQUIP_NOTE = re.compile(r"教具|器材|形狀|層數|端面|變形|透視|條紋|直角|三角|商品照")   # 備註在講教具長相時，第 2 步才附商品照

CODEX_OUT = []      # 這一輪 Codex 已回報額度用完，就不再試（Gemini 照跑）


class Quota(Exception):
    pass


LIMIT = 2

def quota_limits():
    """Codex 的額度；讀不到就回傳 None。"""
    return all_quota().get("codex")


class Breaker:
    """失敗紀錄與暫停檔。"""

    def __init__(self, folder):
        self.state_file, self.paused_file = folder / "_redo.state.json", folder / "_redo.paused"
        try:
            self.state = json.loads(self.state_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.state = {"fails": {}, "streak": 0}

    @staticmethod
    def sig(item):
        return f"{item['aid']}|{item['fid'] or 'new'}|{note_text(item['note'])}"

    def save(self):
        self.state_file.write_text(json.dumps(self.state, ensure_ascii=False), encoding="utf-8")

    def reset(self):
        self.state = {"fails": {}, "streak": 0}
        self.state_file.unlink(missing_ok=True)
        self.paused_file.unlink(missing_ok=True)

    def paused(self, items):
        """還在暫停就回傳原因；出現暫停時沒有的新項目就解除。"""
        if not self.paused_file.exists():
            return ""
        info = json.loads(self.paused_file.read_text(encoding="utf-8"))
        if any(self.sig(it) not in info["items"] for it in items):
            self.paused_file.unlink()
            self.state["streak"] = 0
            self.save()
            print("有新的待重生項目，解除暫停。")
            return ""
        return f"{info['at']} {info['reason']}"

    def pause(self, reason, items):
        info = {"at": time.strftime("%Y-%m-%d %H:%M"), "reason": reason, "items": [self.sig(it) for it in items]}
        self.paused_file.write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"⏸ 已暫停：{reason}（解除：py -3 _tools/redo.py --resume，或有新的待重生項目時自動解除）")

    def blocked(self, item):
        return self.state["fails"].get(self.sig(item), 0) >= LIMIT

    def failed(self, item):
        """記一次失敗；回傳是否該整個暫停。"""
        key = self.sig(item)
        self.state["fails"][key] = self.state["fails"].get(key, 0) + 1
        self.state["streak"] += 1
        self.save()
        return self.state["streak"] >= LIMIT

    def succeeded(self, item):
        self.state["fails"].pop(self.sig(item), None)
        self.state["streak"] = 0
        self.save()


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


def spec_of(item):
    return json.loads(SPECS.read_text(encoding="utf-8"))["equipment"].get(item["aid"].split("-")[0], {}) if SPECS.exists() else {}


def spec_lines(item):
    spec, lines = spec_of(item), []
    if spec:
        lines.append(f"教具：{spec.get('name', '')}。{spec.get('geometry', '')}")
        lines += [f"- {p.get('name')}：{p.get('shape')}" for p in spec.get("parts_detail", [])]
        for key, label in (("connections", "連接方式"), ("assembly_forbid", "不可這樣組"), ("forbid", "禁止")):
            if spec.get(key):
                lines.append(f"{label}：{json.dumps(spec[key], ensure_ascii=False)}")
    return lines


def note_line(item):
    return [f"【最重要：上一張被退回的原因，一定要改好】{note_text(item['note'])}"] if note_text(item["note"]) else []


def prompt_for(item):
    """單段式（舊流程，--single 才用）。"""
    lines = [COMMON, f"玩法名稱：{item['title']}"]
    if item.get("intro"):
        lines.append(f"玩法：{item['intro']}")
    return "\n".join(lines + spec_lines(item) + note_line(item))


def prompt_step1(item):
    return "\n".join([STEP1, CLASS_STYLE, f"玩法名稱：{item['title']}"] + note_line(item))


def prompt_step2(item, with_product):
    lines = [STEP2, CLASS_STYLE, f"玩法名稱：{item['title']}"]
    if with_product:
        lines += ["第二張附圖是這件教具的商品照：教具的形狀、每一塊的條紋層數與粗細、配色、配件以商品照為準，一層一層畫清楚、不可減少或合併；人物動作與位置仍照第一張。"] + spec_lines(item)
    return "\n".join(lines + note_line(item))


def codex_exe():
    found = glob.glob(os.path.expandvars("%LOCALAPPDATA%/OpenAI/Codex/bin/*/codex.exe"))
    if not found:
        raise SystemExit("找不到 Codex 桌面版的 codex.exe")
    return max(found, key=os.path.getmtime)


def inputs_for(item, ref):
    """要附的圖與提示詞（兩個引擎共用）。"""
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
    return images_in, prompt


def generate(images_in, prompt):
    """用 Codex 生圖。"""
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
        return []
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(update, f, ensure_ascii=False)
    firebase("database:update", "/smartfunTest", f.name, "--force")
    os.unlink(f.name)
    after = database()
    written = []
    for item, new in swapped:
        ok = any(new in u for u in after["activities"][item["aid"]].get("photos", []))
        if ok:
            written.append(item)
        print(f"{item['key']}：{'已換上，待審核' if ok else '寫入後又被蓋回舊圖，請再執行一次'}")
    git = ["git", "-C", str(ROOT)]
    if subprocess.run([*git, "diff", "--quiet", "--", "edit/drive-manifest.json"]).returncode:
        subprocess.run([*git, "commit", "-m", "照片清單：重生照片", "--", "edit/drive-manifest.json"], check=True)
        # 別人可能剛發布過：先併進來。清單衝突時以本機剛產生的為準（它讀的是最新的雲端硬碟）
        subprocess.run([*git, "fetch", "-q", "origin", "gh-pages"], check=False)
        subprocess.run([*git, "merge", "-q", "--no-edit", "-X", "ours", "origin/gh-pages"], check=False)
        if subprocess.run([*git, "push", "origin", "HEAD:gh-pages"]).returncode:
            print("照片已換好，但照片清單沒有發布成功（不影響網站顯示）；請再執行一次或通知維護者。")
    return written


def draw_step(item, images_in, prompt, gemini, guard, use_gemini, tag=""):
    """選引擎畫一步。回傳 (圖片或 None, 引擎, 狀況)；狀況：ok｜wait（下次再說）｜failed（算一次失敗）。"""
    sig = Breaker.sig(item)
    why = gemini.unavailable(sig) if use_gemini else "這次不用 Gemini"
    if not why:
        print(f"生圖 {item['key']}{tag}（Gemini）…", flush=True)
        status, image, reason = gemini.generate(item["aid"], images_in, prompt)
        if status == "ok":
            gemini.succeeded(sig)
            return image, "gemini", "ok"
        print(f"{item['key']}：Gemini 沒有拿到圖（{status}）{reason}")
        gemini.failed(sig, status)
        why = gemini.unavailable(sig)
        if not why:
            return None, "gemini", "wait"
    hold = "這一輪已回報額度用完" if CODEX_OUT else (quota_block(quota_limits()) if guard else "")
    if hold:
        print(f"⏳ {item['key']}：{why}；Codex 額度保護：{hold}。先略過。")
        return None, "", "wait"
    print(f"生圖 {item['key']}{tag}（Codex；{why}）…", flush=True)
    try:
        image = generate(images_in, prompt)
    except subprocess.TimeoutExpired:
        image = None
    except Quota as q:
        print(f"Codex 額度用完（{q}）")
        CODEX_OUT.append(str(q))
        return None, "codex", "wait"
    if not image:      # 沒有圖、也沒看到額度用完的訊息＝原因未知
        record_unknown(ART, {"at": time.strftime("%m-%d %H:%M"), "item": item["key"], "status": "codex", "reason": "Codex 沒有產出圖片，原因不明", "llm": "", "recovered": False, "url": ""})
    return image, "codex", "ok" if image else "failed"


def draw(item, ref, gemini, guard, use_gemini, single=False):
    """畫一張成品。預設兩段式；第 1 步的結果暫存，第 2 步被擋下來時下一輪接著做。"""
    if single:
        images_in, prompt = inputs_for(item, ref)
        return draw_step(item, images_in, prompt, gemini, guard, use_gemini)
    cache = ART / "_stage1" / f"{item['key']}.jpg"
    cache.parent.mkdir(exist_ok=True)
    if not (cache.exists() and time.time() - cache.stat().st_mtime < 6 * 3600):
        image, engine, outcome = draw_step(item, [str(ref)], prompt_step1(item), gemini, guard, use_gemini, "（第 1 步：人物轉卡通）")
        if not image:
            return image, engine, outcome
        Image.open(image).convert("RGB").save(cache, quality=92)
    with_product = bool(EQUIP_NOTE.search(note_text(item["note"])))
    images_in = [str(cache)]
    product = next((p for p in spec_of(item).get("reference_full") or [] if Path(p).exists()), None) if with_product else None
    if product:
        images_in.append(product)
    image, engine, outcome = draw_step(item, images_in, prompt_step2(item, bool(product)), gemini, guard, use_gemini, "（第 2 步：轉成寫實）")
    if image:
        cache.unlink(missing_ok=True)
    return image, engine, outcome


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--only", nargs="*", default=[])
    ap.add_argument("--from", dest="source")
    ap.add_argument("--resume", action="store_true", help="清掉失敗紀錄並解除暫停")
    ap.add_argument("--ignore-quota", action="store_true", help="略過額度保護")
    ap.add_argument("--codex-only", action="store_true", help="不用 Gemini 網頁版")
    ap.add_argument("--no-judge", action="store_true", help="不做驗圖")
    ap.add_argument("--single", action="store_true", help="用舊的單段式生圖（預設兩段式）")
    ap.add_argument("--max", type=int, default=3, help="一輪最多做幾張就先寫進網站（預設 3）")
    a = ap.parse_args()
    MASKED.mkdir(exist_ok=True)
    breaker, gemini = Breaker(ART), Gemini(ART)
    if a.resume:
        breaker.reset()
        gemini.reset()
        print("已解除暫停、清掉失敗紀錄")
    lock = ART / "_redo.lock"
    if not a.list and lock.exists() and time.time() - lock.stat().st_mtime < 3600:
        print("另一個重生工作正在跑，這次略過（異常中斷過的話刪掉 AI重繪/_redo.lock）")
        return
    items = todo(database(), drive_files(), set(a.only))
    print(f"要重生 {len(items)} 張")
    for it in items:
        has = "" if a.source or (MASKED / f"{it['base']}.jpg").exists() else "（缺遮臉版，會跳過）"
        if breaker.blocked(it):
            has += "（已失敗多次，跳過；改重生說明或 --resume 才會再試）"
        print(f"  {it['key']} {it['title']} {note_text(it['note'])[:40]}{has}")
    reason = breaker.paused(items)
    if reason:
        print(f"⏸ 暫停中：{reason}（解除：--resume）")
        return
    todo_now = [it for it in items if not breaker.blocked(it) and (a.source or (MASKED / f"{it['base']}.jpg").exists())]
    guard = not (a.source or a.ignore_quota)
    todo_now.sort(key=lambda it: not it["fid"])          # 使用者按「重生」的先做，再做還沒有圖的關卡
    if a.list or not todo_now:
        return
    done, stop = [], ""
    lock.write_text(str(os.getpid()))
    try:
        for it in todo_now:
            lock.touch()
            if a.source:
                image = Path(a.source) / f"{it['key']}.png"
                image = image if image.exists() else None
            else:
                ref = MASKED / f"{it['base']}.jpg"
                image, engine, outcome = draw(it, ref, gemini, guard, not a.codex_only, a.single)
                if outcome == "wait":
                    continue
                if image and not a.no_judge:
                    ok, why, who = judge(ART, ref, image, it["title"], codex_exe())
                    if not ok:                      # 只重畫一次，第二張直接給使用者審核
                        print(f"{it['key']}：驗圖（{who}）不通過：{why}，重畫一次")
                        again = {**it, "note": f"{note_text(it['note'])} 上一張的問題：{why}".strip()}
                        second, _, _ = draw(again, ref, gemini, guard, not a.codex_only, a.single)
                        image = second or image
            if not image:
                print(f"{it['key']}：沒有拿到圖，跳過")
                if breaker.failed(it):
                    stop = f"連續 {LIMIT} 次沒有拿到圖（可能一直被拒絕）"
                    break
                continue
            breaker.state["streak"] = 0
            done.append((it, upload(it, image)))
            if len(done) >= a.max:
                break                                       # 先寫進網站讓使用者看得到，剩下的下一輪接著做
        if done:
            written = publish(done)
            for it, _ in done:
                # 圖畫好了但沒換上也算失敗，否則排程會一直重畫、吃額度
                if it in written:
                    breaker.succeeded(it)
                elif breaker.failed(it):
                    stop = stop or "圖畫好了但一直換不上（雲端硬碟或資料庫有問題）"
        print(f"完成 {len(done)}／{len(todo_now)} 張")
        if stop:
            breaker.pause(stop, items)
    finally:
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
