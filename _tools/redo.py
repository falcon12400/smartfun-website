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
from claims import Claims, file_lock
sys.path.insert(0, str(Path(__file__).resolve().parent / "coord"))
import status
import usage
from state import Journal, alive
from engines import QUOTA_WINDOWS, AgyImage, ChatGPT, Gemini, all_quota, quota_block, record_unknown
import qa_gates

judge = qa_gates.judge_three_gates
MAX_QA_ATTEMPTS = qa_gates.MAX_QA_ATTEMPTS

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


# 流程（使用者在審核頁選，預設存在資料庫 redoSettings/flow）：
#   A＝純白去背兩步：先把原教室抹成純白、人物轉卡通，再放進豐富的體能教室並把人物轉寫實（不會殘留原教室）
#   B＝保透視三步：先轉卡通、再轉寫實（都留原教室，地板透視最準），最後專門換背景
#   AB＝兩種各生一張放在同一關讓使用者挑
# 部分重繪（background／people／equipment）：只改目前這張成品的指定部分，其餘不動。
ROOM = ("背景是明亮、有溫度的幼稚園體能教室：淺橡木色霧面木質地板（無任何彩色或黑色膠帶）、柔和暖米白牆面與白色踢腳板、"
        "左後方大面自然採光窗與均勻日光、背景可見少量擺放整齊的體能器材（體操折疊軟墊、木製攀爬肋木架、呼拉圈、低矮木質球具收納櫃）、"
        "上方淡彩小布三角旗、微淺景深；背景牆面與環境不要文字、白板、黑板、海報（教具本體原有的品牌 Logo 必須保留）；35mm 單眼寫實紀錄攝影風；人物穿素面單色運動服與乾淨運動鞋")
HEAD = "請用內建生圖工具生成「一張」圖，不要寫程式、不要跑指令。"
KEEP_POSE = "人數、動作姿態、手腳位置、面向方向、人與教具的相對位置 100% 鎖定附圖，不可改動作。"
KEEP_GEAR = ("教具 100% 保持原樣不動（形狀、層數、顏色、數量、擺放位置都不變），不要新增或刪除教具。"
             "維持原照片的霧面 EVA 泡棉材質（嚴禁改成亮面硬塑膠、烤漆或木頭）；教具本體原有印製的品牌標誌／Logo（如 SMART FUN）必須完整保留，不可塗掉，也不可補畫螺絲孔。")
CARTOON = "人物（小朋友與大人）局部重畫成乾淨的 2D 卡通角色：臉部五官簡單清楚、頭身比例與大小照原照片（不要放大頭或眼睛）、素面單色衣褲，不可有馬賽克、模糊、口罩、制服圖案、校徽、文字或名字。所有人的衣服顏色必須換成與原照完全不同的素面單色運動服（嚴禁沿用原照制服的紅深藍、黃綠拼色）。"
REAL = "每位卡通人物重畫成全新、自然的寫實台灣小朋友（約 5 歲）或大人（老師），臉部清晰自然、表情自然；衣服素面單色。成品必須像用相機拍到的真人照片：卡通只用來標示位置與姿勢，不要沿用它的五官、大頭或光滑質感。小朋友是真實 5 歲兒童的頭身比例（頭約身高的五分之一）、眼睛是一般大小的亞洲孩子眼型、有自然的皮膚紋理與髮絲；不要 3D 動畫、公仔、娃娃臉、大眼睛、磨皮或插畫感。"
ONLY_PEOPLE = "只有人物轉成卡通；教具必須維持原本實拍照片的真實泡棉質感與 Logo，嚴禁把教具一起卡通化。"
STEP_A1 = f"{HEAD}這是「局部修圖」，附圖是遮臉的實拍照：\n1. 只把照片裡的{CARTOON}{ONLY_PEOPLE}\n2. {KEEP_POSE}\n3. {KEEP_GEAR}\n4. 把原本的牆面、地板、地板膠帶、雜物、被切到的路人全部抹成「純白色背景」，只留人物與教具（教具落地的淡淡陰影可保留）。橫式 4:3。"
STEP_A2 = f"{HEAD}附圖是純白背景的構圖草稿，人物是 2D 卡通角色：\n1. 把{REAL}\n2. {KEEP_POSE}\n3. {KEEP_GEAR}\n4. 把純白背景換成下面描述的教室，鋪出新的地板，並畫出教具與人物落地的接觸陰影，透視要合理。橫式 4:3。\n{ROOM}"
STEP_B1 = f"{HEAD}這是「局部修圖」，附圖是遮臉的實拍照：\n1. 只把照片裡的{CARTOON}{ONLY_PEOPLE}\n2. {KEEP_POSE}\n3. {KEEP_GEAR}\n4. 相機角度與地板透視保持原樣。橫式 4:3。"
STEP_B2 = f"{HEAD}附圖是構圖草稿，人物是 2D 卡通角色：\n1. 把{REAL}\n2. {KEEP_POSE}\n3. {KEEP_GEAR}\n4. 保留原本的地板與透視，人物與教具要自然接地。橫式 4:3、寫實攝影風。"
STEP_B3 = f"{HEAD}附圖前景（人物與教具）、相機角度與地板透視 100% 鎖定不動；只把背景的牆面與地板換掉、清掉雜物與地板膠帶：\n{ROOM}\n人物與教具的位置、大小、姿態、長相完全不變。橫式 4:3。"
# ChatGPT／Codex 的成品廣告感重（使用者 #2229、#2235）：第 2 步改用正面的紀實攝影描述
REAL_DOC = ("每位卡通人物重畫成全新的台灣小朋友（約 5 歲）或大人（老師），衣服素面單色（沿用附圖草稿的衣服顏色）。"
            "整張是未修圖的台灣幼兒園老師手機隨手側拍紀實照：自然平實室內日光與微細感光顆粒、真實低飽和膚色與衣服質感"
            "（非商業廣告棚拍、無美肌濾鏡、無奶油暖黃柔光）；每位小朋友五官、臉型、髮型各異絕不撞臉，"
            "表情自然平實、專注看著教具或腳下（不誇張大笑、不對鏡頭擺拍）；真實 5 歲台灣兒童頭身比例、自然皮膚紋理與髮絲。")
ROOM_DOC = (ROOM.replace("明亮、有溫度的幼稚園體能教室", "平實的幼稚園體能教室").replace("柔和暖米白牆面", "米白牆面")
            .replace("35mm 單眼寫實紀錄攝影風", "老師用手機隨手拍的紀實照、自然平實室內日光"))
DOC_ENGINES = ("chatgpt", "codex")
PART_TEXT = {"background": "背景（牆面、地板與背景擺設）", "people": "人物", "equipment": "教具"}
FLOW_NAME = {"A": "A 純白去背", "B": "B 保透視換背景", "AB": "A、B 各生一張"}
EQUIP_NOTE = re.compile(r"教具|器材|形狀|層數|端面|變形|透視|條紋|直角|三角|商品照")   # 備註在講教具長相時，第 2 步才附商品照

ENGINES = ["gemini", "chatgpt", "agy", "codex"]   # 四個獨立生圖引擎，各有各的冷卻與額度，平行運作
SLEEP = time.sleep   # 測試時換成假的
# 2026-12-10 平台管理員：臨時推論是唯讀單回合推論，不可用來生圖。agy 生圖停用，等平台提供「生圖」類型的工作再開。
AGY_ENABLED = False
AGY_OFF = "停用中：平台不允許用臨時推論生圖，等平台提供生圖功能"
STATUS_PUSH = status.publish   # 寫手機狀態頁；測試時換成假的
CODEX_SAID = []     # Codex 最後一次的回覆（沒畫圖時當失敗原因）
CODEX_OUT = []      # 這一輪 Codex 已回報額度用完，就不再試（Gemini 照跑）


class Quota(Exception):
    pass


LIMIT = 2

def quota_limits():
    """Codex 的額度；讀不到就回傳 None。"""
    return all_quota().get("codex")


def manual_reason(f):
    try:
        return f.read_text(encoding="utf-8-sig", errors="replace").strip()[:100]
    except OSError:
        return ""


class Breaker:
    """失敗紀錄與暫停檔。各 worker 共用 fails（每次寫入前加鎖重讀），連續失敗 streak 與暫停檔依引擎分開。
    _redo.paused＝全部暫停（使用者／維護者手動，也相容舊版）；_redo.<引擎>.paused＝該引擎自己熔斷。"""

    def __init__(self, folder, engine=""):
        self.folder, self.engine = folder, engine
        self.state_file, self.lock = folder / "_redo.state.json", folder / "_redo.state.lock"
        self.global_paused = folder / "_redo.paused"
        self.paused_file = folder / (f"_redo.{engine}.paused" if engine else "_redo.paused")
        self.load()

    def load(self):
        try:
            self.state = json.loads(self.state_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.state = {}
        self.state.setdefault("fails", {})
        if not isinstance(self.state.get("streak"), dict):
            self.state["streak"] = {}

    @staticmethod
    def sig(item):
        return f"{item['aid']}|{item['fid'] or 'new'}|{note_text(item['note'])}"

    def save(self):
        self.state_file.write_text(json.dumps(self.state, ensure_ascii=False), encoding="utf-8")

    def update(self, change):
        with file_lock(self.lock):
            self.load()
            change(self.state)
            self.save()

    def reset(self):
        self.state = {"fails": {}, "streak": {}}
        self.state_file.unlink(missing_ok=True)
        for f in self.folder.glob("_redo*.paused"):
            f.unlink(missing_ok=True)

    def paused(self, items):
        """還在暫停就回傳原因；出現暫停時沒有的新項目就解除。"""
        for f in (self.global_paused, self.paused_file):
            if not f.exists():
                continue
            info = self.auto_pause(f)
            if info is None:                      # 使用者／管理員手動寫的暫停（純文字）：永遠不自動解除
                return "手動暫停：" + (manual_reason(f) or f.name)
            if any(self.sig(it) not in info["items"] for it in items):
                f.unlink(missing_ok=True)
                self.update(lambda s: s["streak"].pop(self.engine, None))
                print("有新的待重生項目，解除暫停。")
                continue
            return f"{info['at']} {info['reason']}"
        return ""

    @staticmethod
    def auto_pause(f):
        """程式自己熔斷寫的暫停檔回傳內容；其他（手動）回傳 None。"""
        try:
            info = json.loads(f.read_text(encoding="utf-8-sig"))
            return info if isinstance(info, dict) and isinstance(info.get("items"), list) else None
        except (OSError, ValueError):
            return None

    def pause(self, reason, items):
        info = {"at": time.strftime("%Y-%m-%d %H:%M"), "reason": reason, "items": [self.sig(it) for it in items]}
        self.paused_file.write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"⏸ 已暫停（{self.engine or '全部'}）：{reason}（解除：py -3 _tools/redo.py --resume，或有新的待重生項目時自動解除）")

    def blocked(self, item):
        self.load()
        return self.state["fails"].get(self.sig(item), 0) >= LIMIT

    def failed(self, item):
        """記一次失敗；回傳這個引擎是否該整個暫停。"""
        key, eng = self.sig(item), self.engine

        def change(s):
            s["fails"][key] = s["fails"].get(key, 0) + 1
            s["streak"][eng] = s["streak"].get(eng, 0) + 1
        self.update(change)
        return self.state["streak"].get(eng, 0) >= LIMIT

    def succeeded(self, item):
        key, eng = self.sig(item), self.engine

        def change(s):
            s["fails"].pop(key, None)
            s["streak"][eng] = 0
        self.update(change)


def firebase(*args):
    p = subprocess.run(
        [*FIREBASE, *args, *PROJECT, "--account", "s941149@gmail.com"],
        cwd=str(ROOT),
        capture_output=True,
        env={**os.environ, "MSYS_NO_PATHCONV": "1"},
    )
    if p.returncode:
        raise SystemExit("資料庫指令失敗：" + (p.stderr or p.stdout).decode("utf-8", "replace")[-500:])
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


def _resolve_photo_item(db, files, site_map, aid, act, url):
    """將關卡裡的一張現有照片（雲端縮圖或相對路徑舊圖）轉成標準 item 結構，支援 photoCandidate。"""
    m = re.search(r"id=([\w-]{20,})", url)
    status_id = m.group(1) if m else site_key(url)
    fid = m.group(1) if m else site_map.get(url)
    if fid in files:
        folder, name = files[fid]
        current = folder / name
    elif not m:
        eq_id = act.get("equipmentId") or aid.split("-")[0]
        folder_name = act.get("driveFolder") or (db.get("folderMap") or {}).get(eq_id) or (db.get("equipment") or {}).get(eq_id, {}).get("name") or eq_id
        folder = DRIVE / folder_name
        name = Path(url).name
        current = ROOT / "assets/photos" / url
    else:
        return None
    suffix = "" if m else "_" + Path(url).stem          # 同一關多張內建舊圖要分開
    return {
        "aid": aid,
        "fid": status_id,                               # 舊鍵（Drive 代碼或 x_... statusKey）
        "url": url,
        "folder": folder,
        "base": base_of(name),
        "current": current,
        "opts": (db.get("photoRedo") or {}).get(status_id) or {},
        "flow": (db.get("redoSettings") or {}).get("flow") or "A",
        "version": version_of(name),
        "key": f"{aid}_v{version_of(name):02d}{suffix}",
        "note": (db.get("photoNotes") or {}).get(status_id, ""),
        "title": act.get("name", ""),
    }


def find_photo_item(db, files, aid, old_key):
    """依關卡編號與舊鍵（Drive 代碼或 x_... statusKey）找出對應照片項目，不限目前 photoStatus。"""
    act = (db.get("activities") or {}).get(aid)
    if not act:
        return None
    site_map_path = ROOT / "edit/site-photo-map.json"
    site_map = json.loads(site_map_path.read_text(encoding="utf-8")) if site_map_path.exists() else {}
    for url in act.get("photos") or []:
        m = re.search(r"id=([\w-]{20,})", url)
        status_id = m.group(1) if m else site_key(url)
        if status_id == old_key:
            return _resolve_photo_item(db, files, site_map, aid, act, url)
    return None


def todo(db, files, only):
    items = []
    site_map_path = ROOT / "edit/site-photo-map.json"
    site_map = json.loads(site_map_path.read_text(encoding="utf-8")) if site_map_path.exists() else {}   # 內建舊圖 → 雲端硬碟代碼
    candidates = db.get("photoCandidate") or {}
    for aid, act in sorted(db.get("activities", {}).items()):
        if only and aid not in only:
            continue
        if not act.get("photos") and act.get("refBase"):      # 還沒有照片的新關卡
            items.append({"aid": aid, "fid": None, "folder": DRIVE / act["driveFolder"], "base": act["refBase"],
                          "version": 0, "key": f"{aid}_v00", "note": "", "title": act.get("name", ""), "opts": {}, "flow": (db.get("redoSettings") or {}).get("flow") or "A",
                          "intro": act.get("intro", "")})
        for url in act.get("photos") or []:
            m = re.search(r"id=([\w-]{20,})", url)
            status_id = m.group(1) if m else site_key(url)
            if db.get("photoStatus", {}).get(status_id) != "redo":
                continue
            if (candidates.get(status_id) or {}).get("new"):  # 已有待審候選新版：跳過，避免重複畫與重複通知
                continue
            item = _resolve_photo_item(db, files, site_map, aid, act, url)
            if not item:
                print(f"{aid}：標了重生但找不到來源檔，跳過（{url}）")
                continue
            items.append(item)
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


def prompt_flow(item, text, extra=()):
    return "\n".join([text, f"玩法名稱：{item['title']}", *extra, *note_line(item)])


def prompt_parts(item, parts, with_product):
    """只重繪指定部分；其餘 100% 不動。"""
    names = "、".join(PART_TEXT[x] for x in parts)
    keep = "、".join(PART_TEXT[x] for x in PART_TEXT if x not in parts) or "（無）"
    lines = [f"{HEAD}附圖是已畫好的成品。這次只重繪：{names}；{keep}要 100% 保持原樣不動，構圖與相機角度不變。"]
    if "background" in parts:
        lines.append(ROOM)
    if "people" in parts:
        lines.append(f"人物：{REAL}{KEEP_POSE}")
    if "equipment" in parts:
        lines.append("教具：以第二張附圖的商品照為準重畫，形狀、每一塊的條紋層數與粗細、配色一律照商品照，一層一層畫清楚，位置與大小不變。")
        lines += spec_lines(item) if with_product else []
    return prompt_flow(item, "\n".join(lines))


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
    CODEX_SAID[:] = [" ".join(p.stdout.decode("utf-8", "replace").split())[-200:]]   # exec 的 stdout＝最後回覆
    limit = re.search(r"usage limit.*?try again at ([^\n.]+(?:\.m\.)?)", out)
    if limit:
        raise Quota(limit.group(1))
    session = re.search(r"session id: (\S+)", out)
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    images = list((home / "generated_images" / session.group(1)).glob("*.png")) if session else []
    return max(images, key=os.path.getmtime) if images else None


def upload(item, image, tag="codex"):
    item["folder"].mkdir(parents=True, exist_ok=True)
    pattern = re.compile(re.escape(item["base"]) + r"_v(\d+)")
    used = [int(m.group(1)) for f in item["folder"].iterdir() if (m := pattern.match(f.name))]
    target = item["folder"] / f"{item['base']}_v{max(used, default=0) + 1:02d}_{tag}.jpg"
    Image.open(image).convert("RGB").save(target, quality=92)
    return target.name


def publish(done):
    """多個 worker 同時畫完時一個一個寫（_publish.lock），避免同時改清單／資料庫／git。"""
    with file_lock(ART / "_publish.lock", timeout=1800, stale=1500):
        return _publish(done)


def _clear_notified_keys(keys):
    """寫入候選後清掉對應 _redo_notified.json 紀錄，確保之後若被按「再重繪」（即使留言沒變）仍會再次通知。"""
    if not keys or not REDO_NOTIFY.exists():
        return
    try:
        seen = json.loads(REDO_NOTIFY.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    changed = False
    for k in keys:
        if k in seen:
            del seen[k]
            changed = True
    if changed:
        REDO_NOTIFY.write_text(json.dumps(seen, ensure_ascii=False, indent=1), encoding="utf-8")


def _publish(done):
    """done: [(item, 新檔名)]。更新清單；有舊圖改寫 photoCandidate（不動 photos，由審核頁採用才換）；新關卡直接 append。"""
    subprocess.run([sys.executable, str(ROOT / "_tools/drive_manifest.py"), "--wait", "600"], check=False)
    files = drive_files()
    by_name = {(folder, name): fid for fid, (folder, name) in files.items()}
    db, update, swapped = database(), {}, []
    now_ms = int(time.time() * 1000)
    for item, name in done:
        new = by_name.get((item["folder"], name))
        if not new:
            print(f"{item['key']}：雲端硬碟還沒同步好，這次沒上架（下次執行會重做）")
            continue
        if item["fid"]:
            # 重繪已有照片：只寫 photoCandidate/<舊鍵>，不動 activities/*/photos（審核頁按「採用新版」才替換）
            cand = {
                "new": new,
                "aid": item["aid"],
                "by": item.get("by") or "redo",
                "at": now_ms,
            }
            if item.get("qa"):
                cand["qa"] = item["qa"]
            update[f"photoCandidate/{item['fid']}"] = cand
        else:
            # 沒有舊圖的新關卡：直接 append 並標 review
            path = f"activities/{item['aid']}/photos"
            photos = update.get(path) or list(db["activities"][item["aid"]].get("photos") or [])
            update[path] = photos + [THUMB.format(new)]
            update[f"photoStatus/{new}"] = "review"
        swapped.append((item, new))
    if not update:
        return []
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(update, f, ensure_ascii=False)
    firebase("database:update", "/smartfunTest", f.name, "--force")
    os.unlink(f.name)
    after = database()
    written = []
    cleared_notify = []
    for item, new in swapped:
        if item["fid"]:
            ok = ((after.get("photoCandidate") or {}).get(item["fid"]) or {}).get("new") == new
            msg_ok, msg_fail = "已寫入候選新版（待三圖對照審核）", "候選新版寫入失敗，請再執行一次"
        else:
            ok = any(new in u for u in after["activities"][item["aid"]].get("photos", []))
            msg_ok, msg_fail = "已上架新關卡，待審核", "寫入後又被蓋回，請再執行一次"
        if ok:
            written.append(item)
            try:
                from hist import log as hist_log
                hist_log(f"重繪完成：{item.get('title') or item['key']}（{msg_ok}）", kind="redo", who="系統（重繪排程）", act=item.get("aid"))
            except Exception as e:
                print("編輯紀錄寫入略過：", e)
            if item["fid"]:
                cleared_notify.append(item["fid"])
                cleared_notify.append(item["key"])
        print(f"{item['key']}：{msg_ok if ok else msg_fail}")
    _clear_notified_keys(cleared_notify)
    git = ["git", "-C", str(ROOT)]
    if subprocess.run([*git, "diff", "--quiet", "--", "edit/drive-manifest.json"]).returncode:
        subprocess.run([*git, "commit", "-m", "照片清單：重生照片", "--", "edit/drive-manifest.json"], check=True)
        # 別人可能剛發布過：先併進來。清單衝突時以本機剛產生的為準（它讀的是最新的雲端硬碟）
        subprocess.run([*git, "fetch", "-q", "origin", "gh-pages"], check=False)
        subprocess.run([*git, "merge", "-q", "--no-edit", "-X", "ours", "origin/gh-pages"], check=False)
        if subprocess.run([*git, "push", "origin", "HEAD:gh-pages"]).returncode:
            print("照片已寫入資料庫，但照片清單沒有發布成功（不影響網站顯示）；請再執行一次或通知維護者。")
    return written


def publish_candidate(aid, old_key, image, tag="agy", by="agy", qa=None):
    """給手動精修腳本用：將新圖上傳至雲端硬碟並只寫入 photoCandidate/<old_key>（不動線上 photos）。"""
    db, files = database(), drive_files()
    item = find_photo_item(db, files, aid, old_key)
    if not item:
        raise ValueError(f"找不到照片項目：aid={aid} old_key={old_key}")
    item["by"] = by
    if qa:
        item["qa"] = qa
    name = upload(item, image, tag=tag)
    written = publish([(item, name)])
    return bool(written), item["folder"] / name


class Engine:
    """引擎共同介面。step 回傳 (圖片或 None, 狀況)；狀況：ok｜wait（引擎本身不能用／結果未知，不算這張的錯）｜failed（算這張一次失敗）。"""
    name, reason = "", ""

    def unavailable(self, sig=""):
        return ""

    def run(self, item, images_in, prompt):
        """step 加上用量紀錄：成功／失敗／不明、花幾秒、原因（使用者 #2169 要看各管道瓶頸）。"""
        self.reason, started = "", time.time()
        if self.name in DOC_ENGINES:
            prompt = prompt.replace(REAL, REAL_DOC).replace(ROOM, ROOM_DOC).replace("橫式 4:3、寫實攝影風", "橫式 4:3")
        image, outcome = self.step(item, images_in, prompt)
        usage.draw_log(ART, self.name, item["key"], item.get("_step", "").split("|")[1] if "|" in item.get("_step", "") else "",
                       prompt, images_in, image)
        usage.record(ART, self.name, "ok" if image else ("fail" if outcome == "failed" else "unknown"),
                     item["key"], time.time() - started, "" if image else self.reason)
        return image, outcome


class WebEngine(Engine):
    """Gemini／ChatGPT 網頁版。"""

    def __init__(self, impl):
        self.impl, self.name = impl, impl.provider

    def unavailable(self, sig=""):
        return self.impl.unavailable(sig)

    def step(self, item, images_in, prompt):
        sig = Breaker.sig(item)
        journal, step_key = Journal(ART / "_coord"), item.get("_step") or item["key"]
        name, resumed = journal.open_attempt(step_key, self.name, self.impl.new_name(item["aid"]))
        if resumed:
            print(f"{item['key']}：接著上次沒做完的請求（{name}）")
        status, image, reason = self.impl.generate(item["aid"], images_in, prompt, name=name)
        if not (status == "paused" and reason.startswith("平台暫時不可用")):     # 平台連不到：保持未結案，下次沿用同一個請求
            journal.close_attempt(step_key, self.name, status, reason)
        if status == "ok":
            self.impl.succeeded(sig)
            return image, "ok"
        self.reason = f"{status} {reason}"
        print(f"{item['key']}：{self.impl.label} 沒有拿到圖（{status}）{reason}")
        self.impl.failed(sig, status, reason)
        if status != "failed" or self.impl.unavailable(""):     # 結果未知、或失敗讓整個引擎進冷卻（額度用完）＝不是這張的錯
            return None, "wait"
        return None, "failed"


class AgyEngine(Engine):
    name = "agy"

    def __init__(self, art):
        self.impl = AgyImage(art)

    def unavailable(self, sig=""):
        if not AGY_ENABLED:
            return AGY_OFF
        self.impl = AgyImage(self.impl.art)             # 重讀冷卻檔
        return self.impl.unavailable()

    def step(self, item, images_in, prompt):
        image, reason = self.impl.generate(item["key"], images_in, prompt)
        if image:
            return image, "ok"
        self.reason = reason
        print(f"{item['key']}：agy 沒有拿到圖：{reason}")
        return None, "wait" if self.impl.state["until"] > time.time() else "failed"


class CodexEngine(Engine):
    name = "codex"

    def __init__(self, guard):
        self.guard = guard

    def unavailable(self, sig=""):
        if CODEX_OUT:
            return "Codex 額度已回報用完"
        hold = quota_block(quota_limits()) if self.guard else ""
        return f"Codex 額度保護：{hold}" if hold else ""

    def step(self, item, images_in, prompt):
        try:
            image = generate(images_in, prompt)
        except subprocess.TimeoutExpired:
            image = None
        except Quota as q:
            self.reason = f"Codex 額度用完（{q}）"
            print(self.reason)
            CODEX_OUT.append(str(q))
            return None, "wait"
        said = CODEX_SAID[0] if CODEX_SAID else ""
        if not image and said:               # Codex 有回話說明為什麼沒畫＝明確失敗
            self.reason = said
            print(f"{item['key']}：Codex 沒有畫：{said}")
        elif not image:    # 沒有圖、沒有回話、也沒看到額度用完的訊息＝原因未知
            record_unknown(ART, {"at": time.strftime("%m-%d %H:%M"), "item": item["key"], "status": "codex", "reason": "Codex 沒有產出圖片，原因不明", "llm": "", "recovered": False, "url": ""})
        return image, "ok" if image else "failed"


def make_engine(name, guard=True):
    if name == "gemini":
        return WebEngine(Gemini(ART))
    if name == "chatgpt":
        return WebEngine(ChatGPT(ART))
    if name == "agy":
        return AgyEngine(ART)
    if name == "codex":
        return CodexEngine(guard)
    raise SystemExit(f"沒有這個引擎：{name}（可用：{'、'.join(ENGINES)}）")


def product_of(item):
    return next((p for p in spec_of(item).get("reference_full") or [] if Path(p).exists()), None)


def draw(item, ref, eng, single=False, flow="A", claims=None):
    """用指定引擎畫一張成品（多步驟）。回傳 (圖片或 None, 狀況)。
    每一步的結果存在 _stage1，依引擎分開（使用者 #2235「自己的模型跑自己的」）：同一引擎再試時從存好的步驟接著做。"""
    opts = item.get("opts") or {}
    parts = [x for x in opts.get("parts") or [] if x in PART_TEXT]
    current = item.get("current")
    if single:
        images_in, prompt = inputs_for(item, ref)
        print(f"生圖 {item['key']}（{eng.name}）…", flush=True)
        return eng.run({**item, "_step": f"{item['key']}|single"}, images_in, prompt)
    equip = bool(EQUIP_NOTE.search(note_text(item["note"])))
    product = product_of(item)
    if parts and current and Path(current).exists():          # 只改指定部分：以目前這張成品為底
        with_product = "equipment" in parts and bool(product)
        images_in = [str(current)] + ([product] if with_product else [])
        print(f"生圖 {item['key']}（{eng.name}；只重繪{'、'.join(PART_TEXT[x] for x in parts)}）…", flush=True)
        return eng.run({**item, "_step": f"{item['key']}|parts|{note_text(item['note'])}"}, images_in, prompt_parts(item, parts, with_product))
    steps = [(STEP_A1, False), (STEP_A2, True)] if flow == "A" else [(STEP_B1, False), (STEP_B2, True), (STEP_B3, False)]
    folder = ART / "_stage1"
    folder.mkdir(exist_ok=True)
    cache = lambda n: folder / f"{item['key']}_{flow}{n}_{eng.name}.jpg"
    fresh = lambda f: f.exists() and time.time() - f.stat().st_mtime < 6 * 3600
    start = max([n for n in range(1, len(steps)) if fresh(cache(n))], default=0)
    image, outcome = None, "ok"
    for n in range(start, len(steps)):
        text, wants_product = steps[n]
        images_in = [str(ref)] if n == 0 else [str(cache(n))]
        if wants_product and equip and product:                # 備註在講教具長相：附商品照與規格
            images_in.append(product)
        print(f"生圖 {item['key']}（{eng.name}；{FLOW_NAME[flow]} 第 {n + 1}/{len(steps)} 步）…", flush=True)
        image, outcome = eng.run({**item, "_step": f"{item['key']}|{flow}{n}|{note_text(item['note'])}"}, images_in,
                                  prompt_flow(item, text, spec_lines(item) if len(images_in) > 1 else ()))
        if not image:
            return None, outcome
        if n + 1 < len(steps):
            Image.open(image).convert("RGB").save(cache(n + 1), quality=92)
        if claims:
            claims.refresh(item["key"], eng.name)
    for n in range(1, len(steps)):
        cache(n).unlink(missing_ok=True)
    return image, outcome


def flows_for(item, a):
    flow = a.flow or (item.get("opts") or {}).get("flow") or item.get("flow") or "A"
    if (item.get("opts") or {}).get("parts"):
        flow = "A"                                  # 只重繪部分時流程不影響
    return ["A", "B"] if flow == "AB" else [flow], flow


def _qa_escalated_path():
    return ART / "_qa_escalated.json"


def _load_qa_escalated():
    try:
        return json.loads(_qa_escalated_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _mark_qa_escalated(it, report):
    data = _load_qa_escalated()
    data[it["key"]] = {"sig": Breaker.sig(it), "at": time.time(), "report": str(report)}
    _qa_escalated_path().write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _clear_stage_cache(key, eng_name):
    folder = ART / "_stage1"
    if not folder.exists():
        return
    for f in folder.glob(f"{key}_*_{eng_name}.jpg"):
        f.unlink(missing_ok=True)


def notify_qa_escalated(it, history, report):
    qa_gates.notify_user_escalation(it["key"], it.get("title", ""), history, owner=REDO_OWNER, report_path=report)


def make_images(it, eng, a, claims):
    """畫出這張的成品（含三關驗圖、打掉自動重生最多 MAX_QA_ATTEMPTS 次，三次皆不過則回報使用者不上架）。
    回傳 ([(圖, 標籤)], 狀況)。"""
    if a.source:
        image = Path(a.source) / f"{it['key']}.png"
        return ([(image, "codex")] if image.exists() else []), "ok"
    ref = MASKED / f"{it['base']}.jpg"
    flows, flow = flows_for(it, a)
    made, outcome = [], "ok"
    for fl in flows:
        if a.no_judge:
            image, outcome = draw(it, ref, eng, a.single, fl, claims)
            if outcome == "wait":
                break
            if image:
                made.append((image, fl if flow == "AB" else "codex"))
            continue
        history, cur_it, passed_img = [], dict(it), None
        for attempt in range(1, MAX_QA_ATTEMPTS + 1):
            image, outcome = draw(cur_it, ref, eng, a.single, fl, claims)
            if outcome == "wait":
                break
            if not image:
                break
            if judge is qa_gates.judge_three_gates:
                ok, why, who = judge(ART, ref, image, it["title"], codex_exe(),
                                     aid=it["aid"], note=note_text(cur_it["note"]), product=product_of(it))
            else:
                ok, why, who = judge(ART, ref, image, it["title"], codex_exe())
            if ok:
                passed_img = image
                it["qa"] = {"pass": True, "summary": f"三關通過（第{attempt}次，{who or 'QA'}）"}
                break
            history.append({"attempt": attempt, "ok": False, "image": str(image), "reason": why, "who": who})
            print(f"{it['key']}：第 {attempt}/{MAX_QA_ATTEMPTS} 次三關驗圖未過（{who or 'QA'}）：{why}", flush=True)
            if attempt < MAX_QA_ATTEMPTS:
                _clear_stage_cache(it["key"], eng.name)
                prev = "；".join(f"第{h['attempt']}次未過：{h['reason']}" for h in history)
                cur_it = {**it, "note": f"{note_text(it['note'])} {prev}".strip()}
        if outcome == "wait":
            break
        if passed_img:
            made.append((passed_img, fl if flow == "AB" else "codex"))
        elif len(history) >= MAX_QA_ATTEMPTS:
            report = qa_gates.save_escalation_report(ART, it["key"], it["title"], history)
            _mark_qa_escalated(it, report)
            notify_qa_escalated(it, history, report)
            outcome = "escalated"
            print(f"{it['key']}：連續 {MAX_QA_ATTEMPTS} 次驗圖皆未過關，不上架並已回報使用者（{report}）", flush=True)
            break
    return made, outcome


def pending(a, breaker, tried):
    """最新的待重生清單（每次都重讀資料庫與雲端硬碟清單）。"""
    items = todo(database(), drive_files(), set(a.only))
    esc = _load_qa_escalated()
    ready = [it for it in items
             if not breaker.blocked(it)
             and esc.get(it["key"], {}).get("sig") != Breaker.sig(it)
             and (a.source or (MASKED / f"{it['base']}.jpg").exists())]
    ready = [it for it in ready if not it["fid"]]   # 標「重生」的照片不自動生圖（使用者 #2554/#2557），改由 notify_redo 通知 agy 讀留言精修
    return items, [it for it in ready if it["key"] not in tried]


def run_worker(name, a):
    """一個引擎一個 worker：重複「讀最新待辦 → 認領一張 → 畫 → 寫進網站 → 釋放」，直到沒有待辦。
    引擎冷卻／額度用完時立刻釋放手上的圖，等冷卻結束再回來；已被別的引擎畫完或認領的圖不會重畫。"""
    lock = ART / f"_redo.{name}.lock"
    if not a.list and lock.exists() and time.time() - lock.stat().st_mtime < 3600 and alive(lock.read_text().strip() or None):
        print(f"[{name}] 另一個 worker 正在跑，略過（異常中斷過的話刪掉 AI重繪/_redo.{name}.lock）")
        return
    breaker, claims, eng = Breaker(ART, name), Claims(ART), make_engine(name, not (a.source or a.ignore_quota))
    started, tried, finished = time.time(), set(), 0
    journal = Journal(ART / "_coord")

    def report(state, it=None, detail="", queue=None, force=False):
        status.write_worker(ART, name, state, it["key"] if it else "", it["title"] if it else "", detail, finished, queue)
        STATUS_PUSH(ART, ENGINES, force=force)

    lock.write_text(str(os.getpid()))
    try:
        while time.time() - started < a.lifetime:
            lock.touch()
            items, cand = pending(a, breaker, tried)
            reason = breaker.paused(items)
            if reason:
                print(f"[{name}] ⏸ 暫停中：{reason}（解除：--resume）")
                report("paused", detail=reason.split("：")[0], queue=len(items), force=True)
                break
            if not cand:
                print(f"[{name}] 沒有待重生項目了")
                report("idle", detail="沒有待重生的圖", queue=len(items), force=True)
                break
            why = eng.unavailable()
            usage.mark_state(ART, name, why)
            if why:
                print(f"[{name}] 先不畫：{why}")
                report("waiting", detail=why, queue=len(items))
                SLEEP(a.poll)
                continue
            picked = None
            for it in cand:
                if eng.unavailable(Breaker.sig(it)):    # 這個引擎對這張不再試（已拒絕／結果不明），留給別的引擎
                    tried.add(it["key"])
                    continue
                if not claims.claim(it["key"], name):    # 別的引擎正在畫
                    continue
                if it["key"] not in {x["key"] for x in todo(database(), drive_files(), set(a.only))}:
                    claims.release(it["key"], name)      # 認領前一刻剛被別家畫完：不重畫
                    continue
                picked = it
                break
            if not picked:
                print(f"[{name}] 剩下的都有別的引擎在畫，稍後再看")
                SLEEP(a.poll)
                continue
            it, done = picked, []
            report("drawing", it, queue=len(items), force=True)
            journal.event(name, it["key"], "claimed")
            try:
                made, outcome = make_images(it, eng, a, claims)
                if not made:
                    if outcome == "wait":                # 引擎擋住了：釋放，讓別的引擎接手（別的引擎從第 1 步重做）
                        tried.add(it["key"]) if eng.unavailable(Breaker.sig(it)) else None
                        print(f"[{name}] {it['key']} 先放回去給別的引擎")
                        journal.event(name, it["key"], "released", eng.unavailable() or "結果未知")
                        report("waiting", detail=eng.unavailable() or "這張結果未知，放回去", force=True)
                        continue
                    if outcome == "escalated":           # 三次驗圖未過：已存報告並回報使用者，不觸發引擎熔斷
                        tried.add(it["key"])
                        journal.event(name, it["key"], "qa-escalated", f"連續 {MAX_QA_ATTEMPTS} 次驗圖未過")
                        report("idle", detail=f"{it['key']} 三次驗圖未過已回報", force=True)
                        continue
                    print(f"[{name}] {it['key']}：沒有拿到圖")
                    journal.event(name, it["key"], "failed")
                    tried.add(it["key"])
                    if breaker.failed(it):
                        breaker.pause(f"{name} 連續 {LIMIT} 次沒有拿到圖（可能一直被拒絕）", items)
                        break
                    continue
                breaker.update(lambda s: s["streak"].__setitem__(name, 0))
                for k, (img, tag) in enumerate(made):
                    done.append((it if k == 0 else {**it, "fid": None, "key": f"{it['key']}{tag}"}, upload(it, img, tag)))
                    usage.draw_log(ART, name, it["key"], "發布", output=img, file=done[-1][1])
                written = publish(done)
                for d, _ in done:
                    if d in written:
                        breaker.succeeded(d)
                    elif breaker.failed(d):
                        breaker.pause(f"{name}：圖畫好了但一直換不上（雲端硬碟或資料庫有問題）", items)
                finished += 1
                journal.event(name, it["key"], "published")
                report("idle", detail=f"剛畫好 {it['key']}", force=True)
            finally:
                claims.release(it["key"], name)
            if a.max and finished >= a.max:
                break
        print(f"[{name}] 結束，完成 {finished} 張")
    finally:
        lock.unlink(missing_ok=True)
        STATUS_PUSH(ART, ENGINES, force=True)


REDO_NOTIFY = ART / "_redo_notified.json"
REDO_OWNER = "hub:74165077"
AUDIT_NOTE_PREFIX = "[自動體檢]"
AUDIT_BATCH_LIMIT = 8
AUDIT_EQ_ORDER = ["p03", "p27", "p06", "p19", "p22", "p10", "p01", "rock"]


def _is_audit_item(it):
    return note_text(it.get("note", "")).startswith(AUDIT_NOTE_PREFIX)


def _audit_eq_rank(it):
    eq = (it.get("aid") or "").split("-")[0]
    try:
        return (AUDIT_EQ_ORDER.index(eq), eq, it.get("aid") or "", it.get("key") or "", it.get("fid") or "")
    except ValueError:
        return (len(AUDIT_EQ_ORDER), eq, it.get("aid") or "", it.get("key") or "", it.get("fid") or "")


def _notify_id(it):
    return it.get("fid") or it["key"]


def _seen_entry(seen, it):
    return seen.get(_notify_id(it)) or seen.get(it["key"]) or {}


def notify_redo(items, send=None, now=None, batch_limit=AUDIT_BATCH_LIMIT):
    """標「重生」的照片不自動生圖；改由排程通知 agy 讀留言精修。
    優先序與分批（使用者 #3446/#5098）：
    1. 略過已在 _qa_escalated.json 紀錄三次未過（且留言未改）的項目，不卡住後續排隊。
    2. 使用者手動標的重繪（備註非 [自動體檢] 開頭）一律立刻通知、優先插隊。
    3. [自動體檢] 排隊項目一次只餵「1 個器材、最多 batch_limit 張」；若上一批自動體檢項目仍在待辦中
       （已通知但尚未進 photoCandidate 或改為 done／escalated），本輪不重複洗版也不提前餵下一批。
    """
    now = time.time() if now is None else now
    try:
        seen = json.loads(REDO_NOTIFY.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        seen = {}
    esc = _load_qa_escalated()
    marked = [
        it for it in items
        if it["fid"] and (esc.get(it["fid"], {}) or esc.get(it["key"], {})).get("sig") != Breaker.sig(it)
    ]
    sig = lambda it: f"{it['version']}|{note_text(it['note'])}|{json.dumps(it.get('opts') or {}, sort_keys=True, ensure_ascii=False)}"
    keep = {_notify_id(it): _seen_entry(seen, it) for it in marked if _seen_entry(seen, it)}

    manual = [it for it in marked if not _is_audit_item(it)]
    auto_all = [it for it in marked if _is_audit_item(it)]

    fresh_manual = [it for it in manual if _seen_entry(seen, it).get("sig") != sig(it)]
    auto_in_flight = [it for it in auto_all if _seen_entry(seen, it).get("sig") == sig(it)]

    fresh_auto = []
    if not auto_in_flight and auto_all:
        ordered = sorted(auto_all, key=_audit_eq_rank)
        first_eq = (ordered[0].get("aid") or "").split("-")[0]
        same_eq = [it for it in ordered if (it.get("aid") or "").split("-")[0] == first_eq]
        fresh_auto = same_eq[:batch_limit]

    sent_keys = []
    if fresh_manual:
        lines = [f"{it['key']} ({it['fid']}) {it['title']}：{note_text(it['note']) or '（沒留言）'}" for it in fresh_manual]
        msg = (
            "📢 審核頁有 %d 張標了「重繪」的照片（redo.py 不自動生圖；請先全盤檢視該器材整份資料夾與所有留言找出共通問題，且每畫完一張重查一次 photoStatus／photoNotes 確認有無新增備註）：\n"
            % len(fresh_manual)
        ) + "\n".join(lines)
        try:
            (send or _send_hub)(msg)
            for it in fresh_manual:
                keep[_notify_id(it)] = {"sig": sig(it), "at": now}
                sent_keys.append(it["key"])
        except Exception as e:
            print(f"通知 agy（手動重繪）失敗（下次再試）：{e}")

    if fresh_auto:
        eq = (fresh_auto[0].get("aid") or "").split("-")[0]
        remaining = len(auto_all) - len(fresh_auto)
        lines = [f"{it['key']} ({it['fid']}) {it['title']}：{note_text(it['note'])[:140]}" for it in fresh_auto]
        msg = (
            f"📢【自動體檢重繪排程｜器材 {eq} 本批 {len(fresh_auto)} 張（尚餘 {remaining} 張排隊中）】\n"
            "請先全盤檢視該器材整份資料夾與過往體檢問題，每畫完一張送入 photoCandidate 並重查 photoStatus／photoNotes；"
            "本批全部進候選（或三次未過紀錄）後，排程將自動餵下一批：\n"
            + "\n".join(lines)
        )
        try:
            (send or _send_hub)(msg)
            for it in fresh_auto:
                keep[_notify_id(it)] = {"sig": sig(it), "at": now}
                sent_keys.append(it["key"])
        except Exception as e:
            print(f"通知 agy（自動體檢批次）失敗（下次再試）：{e}")

    if keep != seen:
        REDO_NOTIFY.write_text(json.dumps(keep, ensure_ascii=False, indent=1), encoding="utf-8")
    return sent_keys


def _send_hub(message):
    subprocess.run(["node", "D:/VSCode/local-hub/src/cli.mjs", "send", REDO_OWNER, message[:1900], "--from", "重生排程"],
                   capture_output=True, timeout=120, check=True)


def launcher(a):
    """排程的單一入口：同時啟動各可用引擎的 worker（獨立程序、獨立冷卻）並等它們結束。"""
    names = [e for e in ENGINES if not (e == "agy" and (a.no_agy or not AGY_ENABLED)) and not (a.codex_only and e != "codex")]
    if not AGY_ENABLED:
        status.write_worker(ART, "agy", "paused", detail=AGY_OFF)
    pass_args = ["--max", str(a.max), "--lifetime", str(a.lifetime), "--poll", str(a.poll)]
    for flag, on in (("--ignore-quota", a.ignore_quota), ("--no-judge", a.no_judge), ("--single", a.single)):
        pass_args += [flag] if on else []
    pass_args += (["--only", *a.only] if a.only else []) + (["--from", a.source] if a.source else []) + (["--flow", a.flow] if a.flow else [])
    stop = ART / "_redo.paused"
    if stop.exists() and Breaker.auto_pause(stop) is None:
        print(f"⏸ 手動暫停中，不啟動：{manual_reason(stop)}（恢復：刪除 AI重繪/_redo.paused）")
        STATUS_PUSH(ART, ENGINES, force=True)
        return
    try:
        notify_redo(todo(database(), drive_files(), set(a.only)))
    except Exception as e:
        print(f"重繪通知略過：{e}")
    watch([[sys.executable, str(Path(__file__).resolve()), "--engine", e, *pass_args] for e in names], names)
    STATUS_PUSH(ART, ENGINES, force=True)


def watch(commands, names, popen=subprocess.Popen, sleep=None, restarts=3):
    """看門狗：同時跑各引擎的 worker；哪個異常結束（當掉）就重新啟動，最多 restarts 次。
    整支都死掉時，由排程下一次呼叫重新啟動（死掉的 worker 留下的鎖與認領會依行程是否存在立刻回收）。"""
    sleep = sleep or SLEEP
    procs, used = {n: popen(c) for n, c in zip(names, commands)}, {n: 0 for n in names}
    cmd = dict(zip(names, commands))
    while procs:
        for n, p in list(procs.items()):
            code = p.poll()
            if code is None:
                continue
            del procs[n]
            if code != 0 and used[n] < restarts:
                used[n] += 1
                print(f"[看門狗] {n} 異常結束（代碼 {code}），第 {used[n]} 次重新啟動")
                Journal(ART / "_coord").event(n, "", "restarted", f"exit {code}")
                procs[n] = popen(cmd[n])
            elif code != 0:
                print(f"[看門狗] {n} 連續當掉 {restarts} 次，這一輪不再重啟")
                status.write_worker(ART, n, "crashed", detail=f"連續當掉（代碼 {code}）")
        if procs:
            sleep(5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--only", nargs="*", default=[])
    ap.add_argument("--from", dest="source")
    ap.add_argument("--resume", action="store_true", help="清掉失敗紀錄、冷卻、認領並解除暫停")
    ap.add_argument("--ignore-quota", action="store_true", help="略過額度保護")
    ap.add_argument("--codex-only", action="store_true", help="只用 Codex（不啟動其他引擎）")
    ap.add_argument("--no-agy", action="store_true", help="不啟動 agy 生圖")
    ap.add_argument("--engine", choices=ENGINES, help="只跑這一個引擎（單獨測試用；沒指定就同時啟動所有可用引擎）")
    ap.add_argument("--no-judge", action="store_true", help="不做驗圖")
    ap.add_argument("--single", action="store_true", help="用舊的單段式生圖")
    ap.add_argument("--flow", choices=["A", "B", "AB"], help="指定流程（沒指定就依審核頁的選擇，預設 A）")
    ap.add_argument("--max", type=int, default=0, help="每個 worker 最多畫幾張就收工（預設 0＝一直做到沒有待辦）")
    ap.add_argument("--lifetime", type=int, default=90 * 60, help="worker 最長活多久（秒），到了結束，由排程重新啟動")
    ap.add_argument("--poll", type=int, default=60, help="引擎冷卻或等別人時，隔幾秒再看一次")
    a = ap.parse_args()
    MASKED.mkdir(exist_ok=True)
    if a.resume:
        Breaker(ART).reset()
        for cls in (Gemini, ChatGPT):
            cls(ART).reset()
        for f in ("_agy_cooldown.json", "_claims.json", "_gemini_cooldown.json", "_chatgpt_cooldown.json", "_qa_escalated.json"):
            (ART / f).unlink(missing_ok=True)
        print("已解除暫停、清掉失敗紀錄、冷卻與認領")
    if a.list:
        items = todo(database(), drive_files(), set(a.only))
        breaker = Breaker(ART)
        esc = _load_qa_escalated()
        print(f"要重生 {len(items)} 張")
        for it in items:
            has = "" if a.source or (MASKED / f"{it['base']}.jpg").exists() else "（缺遮臉版，會跳過）"
            if breaker.blocked(it):
                has += "（已失敗多次，跳過；改重生說明或 --resume 才會再試）"
            if esc.get(it["key"], {}).get("sig") == Breaker.sig(it):
                has += "（三次驗圖未過已回報，跳過；改說明或 --resume 才會再試）"
            print(f"  {it['key']} {it['title']} {note_text(it['note'])[:40]}{has}  {Claims(ART).owner(it['key']) or ''}")
        return
    if a.engine == "agy" and not AGY_ENABLED:
        print(AGY_OFF)
    elif a.engine:
        run_worker(a.engine, a)
    else:
        launcher(a)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
