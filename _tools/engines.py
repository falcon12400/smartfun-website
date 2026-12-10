"""redo.py 的選路：生圖用哪個引擎、成品由誰先看一眼（使用者 2026-12-09）。

生圖：先 Gemini 網頁版（走本機平台的瀏覽器服務，不吃 Codex 額度）→ 不行才 Codex。
驗圖：agy 臨時推論 → 不行時在 Claude 與 Codex 中挑額度較寬裕的。
只會送出遮臉參考、商品照和 AI 成品，不送原始照片。
"""
import urllib.error
import urllib.request
import json, re, shutil, subprocess, sys, tempfile, time, urllib.request
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "coord"))
import resilient

HUB = "http://127.0.0.1:8702"
HUB_KEY = Path("D:/VSCode/local-hub/data/relay.key")
GEMINI_SRC = Path("D:/VSCode/gemini-web-automation/src")   # platform_runner.py：送平台瀏覽器工作

# 額度保護：太保守或太寬鬆就改這裡。(視窗, 名稱, 用量到幾％就停, 距重置幾分鐘內放行)
QUOTA_WINDOWS = (("primary", "5 小時額度", 85, 30), ("secondary", "每週額度", 85, 240))
GEMINI_LIMIT = 2            # 連續幾次拿不到圖就冷卻
GEMINI_COOLDOWN = 60 * 60   # 冷卻秒數，之後再試一次
WEB_WAIT = 10 * 60          # 網頁版生圖遇到平台暫時不可用時，最多原地退避等多久
WEB_SLEEP = time.sleep      # 測試時換成假的
GEMINI_SHORT = 10 * 60      # 還沒送出就卡住（畫面沒準備好）只休息這麼久
PAUSED_REPORT = 6           # 連續幾次「沒送出」才當成需要維護者看的問題
# 回覆是「我現在根本不能畫圖」：引擎的問題（暫時聊天、被降級成文字模型），不能算在這張照片頭上
CANT_DRAW = re.compile(r"無法使用內建生圖工具|无法使用内建生图|(?:文本|语言|語言) ?(?:AI|模型)|只[会會]生成文本|超出了?(?:这|這)?我的(?:能力|程序|程式)|程序代码的局限")
QUEUED_TIMEOUT = re.compile(r"等待平台工作 (\S+) 逾時（最後狀態 queued）")


def cancel_job(job_id):
    """取消還在排隊的瀏覽器工作；成功＝確定沒送出，之後也不會偷偷跑。"""
    try:
        request = urllib.request.Request(f"{HUB}/api/v1/browser/jobs/{job_id}/cancel", data=b"{}", method="POST", headers={
            "Content-Type": "application/json", "X-Requested-With": "local-hub", "X-Relay-Key": HUB_KEY.read_text(encoding="utf-8").strip()})
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status == 200
    except Exception as error:
        print(f"取消排隊工作失敗：{type(error).__name__}")
        return False


UNKNOWN_NOTIFY = 3          # 累積幾次「未知」就傳訊息請 Claude 修腳本
UNKNOWN_GAP = 6 * 3600      # 兩次通知至少隔多久
MAINTAINER = "claude:聰明動教具網站"
HUB_CLI = "D:/VSCode/local-hub/src/cli.mjs"
ART_DIR = Path("D:/Document/聰明動/網頁/AI重繪")


# ---------- 額度 ----------

def _epoch(value):
    if isinstance(value, str):
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    return value


def all_quota():
    """三家額度統一成 {名稱: {"primary": {usedPercent, resetsAt}, "secondary": …}}；讀不到回傳 {}。"""
    try:
        with urllib.request.urlopen(HUB + "/api/v1/quota", timeout=10) as r:
            data = json.load(r)
    except Exception:
        return {}
    out = {}

    def window(used, resets):
        return {"usedPercent": used, "resetsAt": _epoch(resets)}

    try:
        limits = data["codex"]["rateLimits"]
        out["codex"] = {k: window(limits[k]["usedPercent"], limits[k]["resetsAt"]) for k in ("primary", "secondary") if limits.get(k)}
    except Exception:
        pass
    try:
        claude = data["claude"]
        out["claude"] = {k: window(claude[n]["usedPercent"], claude[n]["resetsAt"])
                         for k, n in (("primary", "fiveHour"), ("secondary", "weekly")) if claude.get(n)}
    except Exception:
        pass
    try:
        group = next(g for g in data["antigravity"]["groups"] if g["id"] == "GEMINI MODELS")
        out["agy"] = {k: window(100 - group[n]["remainingPercent"], group[n]["resetsAt"])
                      for k, n in (("primary", "fiveHour"), ("secondary", "weekly")) if group.get(n)}
    except Exception:
        pass
    return out


def quota_block(limits, now=None):
    """該停就回傳原因，否則空字串。"""
    now = time.time() if now is None else now
    for key, label, stop_at, free_minutes in QUOTA_WINDOWS:
        window = (limits or {}).get(key) or {}
        used, resets = window.get("usedPercent"), window.get("resetsAt")
        if used is None or (resets and resets <= now):
            continue
        minutes = (resets - now) / 60 if resets else None
        if used < stop_at or (used < 100 and minutes is not None and minutes <= free_minutes):
            continue
        left = "重置時間不明" if minutes is None else f"{int(minutes // 60)} 小時 {int(minutes % 60)} 分後重置"
        return f"{label}剩 {max(0, 100 - used):.0f}%，{left}"
    return ""


def judge_order(quota, now=None):
    """驗圖的嘗試順序。"""
    now = time.time() if now is None else now
    if not quota:
        return ["agy"]

    def room(name):   # 每小時還能用多少％：剩越多、越快重置越高
        scores = []
        for w in quota[name].values():
            used, resets = w.get("usedPercent"), w.get("resetsAt")
            if used is not None:
                hours = max((resets - now) / 3600, 1) if resets else 168
                scores.append((100 - used) / hours)
        return min(scores, default=0)

    order = ["agy"] if "agy" in quota and not quota_block(quota["agy"], now) else []
    stopped = (ART_DIR / "_redo.codex.paused").exists()      # 使用者停掉 Codex 時，驗圖與判讀也不用它
    others = [n for n in ("claude", "codex") if n in quota and not quota_block(quota[n], now) and not (n == "codex" and stopped)]
    return order + sorted(others, key=room, reverse=True)


# ---------- Gemini 網頁版 ----------

class Gemini:
    """網頁版生圖引擎（經平台瀏覽器工作）。冷卻紀錄：AI重繪/_<provider>_cooldown.json，各引擎獨立。"""
    provider, label = "gemini", "Gemini"

    def __init__(self, art):
        self.art, self.file = art, art / f"_{self.provider}_cooldown.json"
        try:
            self.state = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.state = {"until": 0, "streak": 0, "skip": {}}

    def save(self):
        self.file.write_text(json.dumps(self.state, ensure_ascii=False), encoding="utf-8")

    def reset(self):
        self.state = {"until": 0, "streak": 0, "skip": {}}
        self.file.unlink(missing_ok=True)

    def connected(self):
        try:
            with urllib.request.urlopen(HUB + "/api/v1/browser/status", timeout=10) as r:
                return bool(json.load(r)["connection"]["ready"])
        except Exception:
            return False

    def unavailable(self, sig="", now=None):
        now = time.time() if now is None else now
        if self.state["until"] > now:
            return f"{self.label} 冷卻中（{int((self.state['until'] - now) // 60) + 1} 分鐘後再試）"
        if self.state["skip"].get(sig, 0) >= GEMINI_LIMIT:
            return f"這張 {self.label} 已拒絕或結果不明，不再重送"
        if not self.connected():
            return "平台瀏覽器沒有連上 Chrome"
        return ""

    def succeeded(self, sig):
        self.state.update(until=0, streak=0, cant_run=0)
        self.state["skip"].pop(sig, None)
        self.save()

    @staticmethod
    def quota_reset(reason):
        """頁面說額度用完並寫了重設時間（例：已達限制. 將於下午7:29 重設）→ 回傳該時間的 epoch；看不懂回 None。"""
        if not re.search(r"額度|额度|已達限制|已达限制", reason or ""):
            return None
        m = re.search(r"(上午|下午|凌晨|晚上)?\s*(\d{1,2})[:：](\d{2})\s*重[設置]", reason)
        if not m:
            return time.time() + GEMINI_COOLDOWN
        h = int(m.group(2)) % 12 + (12 if m.group(1) in ("下午", "晚上") else 0) if m.group(1) else int(m.group(2))
        now = time.localtime()
        target = time.mktime((now.tm_year, now.tm_mon, now.tm_mday, h, int(m.group(3)), 0, 0, 0, -1))
        return target if target > time.time() else target + 86400

    def failed(self, sig, status, reason=""):
        if CANT_DRAW.search(reason):               # 引擎現在不能畫：休息，不記在這張上
            self.state["until"] = time.time() + GEMINI_COOLDOWN
            self.state["cant_run"] = self.state.get("cant_run", 0) + 1
            self.save()
            if self.state["cant_run"] == PAUSED_REPORT:
                record_unknown(self.art, {"at": time.strftime("%m-%d %H:%M"), "item": "", "status": "cant",
                                          "reason": f"{self.label} 連續 {PAUSED_REPORT} 次回覆不能畫圖：{reason[:120]}", "llm": "", "recovered": False, "url": ""})
            return
        reset = self.quota_reset(reason)
        if reset:                                  # 額度用完：不是這張的問題，冷卻到重設時間再說
            self.state["until"] = reset + 120
            self.save()
            return
        # 結果不明可能已經送出，這張就不再送 Gemini
        if status != "paused":                    # paused＝沒送出（瀏覽器端問題），不算在這張頭上
            self.state["skip"][sig] = GEMINI_LIMIT if status == "uncertain" else self.state["skip"].get(sig, 0) + 1
        self.state["streak"] += 1
        if self.state["streak"] >= GEMINI_LIMIT:
            self.state["until"] = time.time() + (GEMINI_SHORT if status == "paused" else GEMINI_COOLDOWN)
            self.state["streak"] = GEMINI_LIMIT - 1   # 冷卻完試一次，再失敗就繼續冷卻
        self.save()

    def new_name(self, aid):
        return f"redo-{aid}-{time.strftime('%Y%m%d-%H%M%S')}"

    def generate(self, aid, images, prompt, name=None):
        """回傳 (狀態 ok|failed|uncertain|paused, 圖片路徑或 None, 原因)。name＝上次沒結案的請求名稱（重開後接著做）。

        只認明確依據：ok＝拿到檔案，failed＝頁面明確拒絕。其他都是「未知」：
        請 LLM 看頁面上的字幫忙判斷，並記下來；累積多了通知維護者修腳本。
        """
        if str(GEMINI_SRC) not in sys.path:
            sys.path.insert(0, str(GEMINI_SRC))
        import platform_runner
        folder = self.art / f"_{self.provider}"
        folder.mkdir(parents=True, exist_ok=True)
        resumed, name = bool(name), name or self.new_name(aid)
        output = folder / f"{name}.jpg"
        if resumed and output.exists() and output.stat().st_size >= 50_000:
            return "ok", output, "上次已下載好"
        job = {"id": name, "prompt": prompt, "outputPath": str(output), "referenceImages": [str(Path(i)) for i in images],
               "keepOpenOnFailure": False}

        def run(payload, download_only):
            """送一次平台工作。連不到平台／平台暫時不可用（結果標 transient）就退避等待，用同一個 clientRequestId 重送
            （平台依編號辨識重複，不會多生一張）；等太久就把 transient 結果交回去，由下面當成「平台暫時不可用」處理。"""
            rid = f"smartfun-{self.provider}-{name}{'-dl' if download_only else ''}"[:120]
            delay, waited = resilient.BACKOFF_START, 0
            while True:
                with tempfile.TemporaryDirectory() as tmp:
                    job_file = Path(tmp) / "job.json"
                    job_file.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
                    try:
                        result = platform_runner.run(job_file, Path(tmp) / "result.json", True, False, download_only, 1200,
                                                     provider=self.provider, client_request_id=rid)
                    except (OSError, SystemExit) as error:
                        result = {"status": "paused", "transient": True, "reason": f"平台連不上：{type(error).__name__}"}
                if not result.get("transient") or waited + delay > WEB_WAIT:
                    return result
                resilient._note({"event": "wait", "request": rid, "retry_in": delay, "reason": str(result.get("reason", ""))[:80]})
                WEB_SLEEP(delay)
                waited += delay
                delay = min(delay * 2, resilient.BACKOFF_MAX)

        try:
            result = run(job, False)
        except Exception as error:
            result = {"status": "paused", "transient": True, "reason": f"{type(error).__name__}：{error}"}
        if result.get("transient"):                 # 等了一輪平台還是不可用：不是這張的錯，引擎先休息 3 分鐘
            self.state["until"] = time.time() + 180
            self.save()
            return "paused", None, f"平台暫時不可用：{str(result.get('reason', ''))[:150]}"
        status, reason = result["status"], str(result.get("reason", ""))[:200]
        if status != "ok" and "無法唯一確認新" in reason:
            status = "paused"                     # 平台管理員 #2184：開分頁階段就失敗，確定沒送出；下次用新請求編號重做
        queued = QUEUED_TIMEOUT.search(reason)
        if status != "ok" and queued and cancel_job(queued.group(1)):
            status, reason = "paused", f"平台排隊太久，已取消（沒送出）：{queued.group(1)}"
        if status == "ok" and output.exists():
            return "ok", output, reason
        if status != "ok" and CANT_DRAW.search(reason):
            return "failed", None, reason
        if status == "failed":
            return "failed", None, reason
        # paused＝確定沒送出（頁面沒準備好、上傳沒完成、拿不到快照），是已知結果，引擎短暫冷卻後重試即可；
        # 只有連續 PAUSED_REPORT 次都送不出去（頁面改版之類）才記下來請維護者看。
        runs = self.state.get("paused_run", 0) + 1 if status == "paused" else 0
        self.state["paused_run"] = runs
        self.save()
        if status == "paused":
            if runs == PAUSED_REPORT:
                record_unknown(self.art, {"at": time.strftime("%m-%d %H:%M"), "item": aid, "status": status,
                                          "reason": f"{self.label} 連續 {runs} 次沒能送出：{reason}", "llm": "", "recovered": False, "url": ""})
            return "paused", None, reason
        seen = (result.get("evidence") or {}).get("unknown")
        verdict = ask_page_verdict(self.art, seen) if seen else ""
        url = result.get("conversationUrl") or ""
        recovered = False
        if (result.get("generatedNotDownloaded") or verdict == "generated") and ("/app/" in url or "/c/" in url):
            again = run({**job, "conversationUrl": url}, True)   # 只下載，不重送提示詞
            recovered = again["status"] == "ok" and output.exists()
        record_unknown(self.art, {"at": time.strftime("%m-%d %H:%M"), "item": aid, "status": status, "reason": reason,
                                  "llm": verdict, "recovered": recovered, "url": url})
        if recovered:
            return "ok", output, "補下載成功"
        if verdict == "refused":
            return "failed", None, f"LLM 判斷是拒絕：{reason}"
        return ("uncertain" if status == "ok" else status), None, f"未知：{reason}"


class ChatGPT(Gemini):
    """ChatGPT 網頁版：和 Gemini 共用瀏覽器佇列，但冷卻紀錄完全獨立（_chatgpt_cooldown.json）。"""
    provider, label = "chatgpt", "ChatGPT"


# ---------- 未知結果 ----------

def ask_page_verdict(art, seen):
    """請 LLM 看頁面上的字：generated／refused／unclear；沒人能看回傳空字串。"""
    prompt = ("這是自動化腳本在 Gemini 生圖後看到的回覆內容。腳本找不到下載鈕，也沒看到明確的拒絕字眼。\n"
              f"回覆文字：{seen.get('text', '')}\n回覆裡的按鈕：{'、'.join(seen.get('controls', []))}\n"
              "圖片到底有沒有生成？只回一行 JSON：{\"result\": \"generated\" 或 \"refused\" 或 \"unclear\"}")
    folder = art / "_judge"
    folder.mkdir(parents=True, exist_ok=True)
    for name in judge_order(all_quota()):
        try:
            found = re.findall(r'"result"\s*:\s*"(generated|refused|unclear)"', ask(name, prompt, [], folder))
        except Exception as error:
            print(f"判斷頁面（{name}）失敗：{type(error).__name__}")
            continue
        if found:
            return found[-1]
    return ""


def notify_maintainer(message):
    subprocess.run(["node", HUB_CLI, "send", MAINTAINER, message[:1900], "--from", "重生排程"], capture_output=True, timeout=120, check=True)


def record_unknown(art, case, now=None):
    now = time.time() if now is None else now
    file = art / "_unknown.json"
    try:
        state = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {"count": 0, "notified": 0, "cases": []}
    state["count"] += 1
    state["cases"] = (state["cases"] + [case])[-20:]
    if state["count"] >= UNKNOWN_NOTIFY and now - state["notified"] >= UNKNOWN_GAP:
        lines = [f"{c['at']} {c['item']} {c['status']} LLM={c['llm'] or '無'}{' 已補下載' if c['recovered'] else ''}：{c['reason'][:90]}" for c in state["cases"][-4:]]
        try:
            notify_maintainer(f"📢生圖排程累積 {state['count']} 次「結果未知」（沒有成功也沒有失敗依據），請看紀錄並修腳本的判斷規則。"
                              f"完整紀錄：{file}\n" + "\n".join(lines))
            state.update(count=0, notified=now)
        except Exception as error:
            print(f"通知維護者失敗：{type(error).__name__}")
    file.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------- 驗圖 ----------

JUDGE_PROMPT = """第一張是參考照（模糊處是故意遮掉的），第二張是 AI 重畫的成品。玩法：{title}
只在成品有「明顯」缺陷時判不通過：肢體多或少、人物沒有頭或臉糊掉、教具缺少或形狀明顯不對、動作和參考照不同。
換了人物、背景、衣服是正常的。只回一行 JSON：{{"pass": true 或 false, "reason": "二十字內"}}"""


def _verdict(text):
    for found in reversed(re.findall(r"\{[^{}]*\"pass\"[^{}]*\}", text or "")):
        try:
            data = json.loads(found)
            return bool(data["pass"]), str(data.get("reason", ""))[:100]
        except (ValueError, KeyError):
            continue
    return None


def _ask_agy(prompt, images):
    body = {"task": "general", "model": "fast", "prompt": prompt, "images": allowed_images(images, ART_DIR),
            "caller": "smartfun-redo", "timeoutSeconds": 90}
    req = urllib.request.Request(HUB + "/api/v1/tasks/ephemeral", data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "X-Requested-With": "local-hub",
                                          "X-Relay-Key": HUB_KEY.read_text(encoding="utf-8").strip()})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r).get("text", "")


# ---------- agy 生圖（第二層）----------
AGY_SHORT = 30 * 60         # 503／額度不足：短冷卻後再試
AGY_LIMIT = 2               # 連續幾次沒圖就冷卻 1 小時


def allowed_images(images, art):
    """平台臨時推論只讀 AI重繪 底下的圖：不在裡面的（例如雲端硬碟的成品）先複製一份到 _agy/_in。"""
    root, out = Path(art).resolve(), []
    for i in images:
        p = Path(i).resolve()
        if root in p.parents:
            out.append(str(p))
            continue
        dst = root / "_agy" / "_in" / f"{abs(hash(str(p))) % 10**8}_{p.name}"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dst)
        out.append(str(dst))
    return out


def agy_image_block(quota=None, now=None):
    """agy 生圖不能用就回傳原因，否則空字串。看 GEMINI MODELS 5h/7d 與 images 估算。"""
    now = time.time() if now is None else now
    if quota is None:
        try:
            with urllib.request.urlopen(HUB + "/api/v1/quota", timeout=10) as r:
                quota = json.load(r).get("antigravity") or {}
        except (OSError, ValueError):
            return ""                                        # 讀不到就放行，真的不行會自己失敗
    for g in quota.get("groups") or []:
        if g.get("id") != "GEMINI MODELS":
            continue
        for key, label, floor in (("fiveHour", "5 小時", 15), ("weekly", "每週", 10)):
            w = g.get(key) or {}
            left = w.get("remainingPercent")
            if left is not None and left < floor:
                return f"agy Gemini {label}額度剩 {left:.0f}%（重置 {w.get('resetsAt')}）"
    img = quota.get("images") or {}
    if img.get("exhausted"):
        return f"agy 生圖額度已用完（{img.get('exhausted')}）"
    est = img.get("estimate") or {}
    if est.get("remaining") is not None and est["remaining"] <= 0:
        return f"agy 生圖額度預估用完，等 {est.get('windowEndsAt')} 重置"
    return ""


class AgyImage:
    """第二層引擎：經平台臨時推論呼叫 agy 的 image-generator。冷卻狀態存 _agy_cooldown.json。"""

    def __init__(self, art):
        self.art, self.file = art, art / "_agy_cooldown.json"
        try:
            self.state = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.state = {"until": 0, "streak": 0}

    def save(self):
        self.file.write_text(json.dumps(self.state, ensure_ascii=False), encoding="utf-8")

    def unavailable(self, now=None):
        now = time.time() if now is None else now
        if self.state["until"] > now:
            return f"agy 生圖冷卻中（{int((self.state['until'] - now) // 60) + 1} 分鐘後再試）"
        return agy_image_block(None, now)

    def platform_down(self, retry_after, why=""):
        """平台重啟中：只短暫等待（不算 agy 失敗、不累計連續失敗）。"""
        try:
            wait = min(max(int(retry_after), 30), 600)
        except (TypeError, ValueError):
            wait = 180
        self.state["until"] = time.time() + wait
        self.save()
        return None, f"平台重啟中，{wait} 秒後再試{('：' + why) if why else ''}"

    def generate(self, key, images, prompt):
        """回傳 (圖片路徑或 None, 原因)。不寫 _redo.paused；失敗只冷卻。"""
        out = self.art / "_agy" / f"{key}-{time.strftime('%H%M%S')}.png"
        out.parent.mkdir(exist_ok=True)
        ask = ("請呼叫你的 image-generator 工具生成「一張」圖：先讀附圖當參考，依下列需求生圖，存成這個絕對路徑：" + str(out) + "\n"
               "完成後只回覆該檔案路徑；拿到子代理產生的圖後請複製到上面的路徑；失敗就回覆失敗原因。這是一次性呼叫、回覆完就結束，沒有下一輪：生圖子代理還在跑時不要回覆「等待中」，一定要等它完成並複製好檔案後才回覆。\n需求：\n" + prompt)
        body = {"task": "general", "model": "smart", "prompt": ask, "images": allowed_images(images, self.art),
                "caller": "smartfun-redo", "timeoutSeconds": 280}
        text = ""
        headers = {"X-Requested-With": "local-hub", "X-Relay-Key": HUB_KEY.read_text(encoding="utf-8").strip()}
        try:   # 唯讀推論，重送沒有副作用：連不到平台就退避等待（最多 5 分鐘），不算 agy 失敗
            text = resilient.post_json(HUB + "/api/v1/tasks/ephemeral", body, headers, request_id=f"smartfun-agy-{key}", timeout=320, max_wait=300).get("text", "")
        except resilient.Unavailable as ex:
            return self.platform_down(None, str(ex))
        except resilient.Failed as ex:
            text = f"HTTP {ex.code} {ex.body[:300]}"
        except (OSError, ValueError) as ex:
            text = f"呼叫失敗：{ex}"
        if not out.exists():                         # image-generator 子代理一律存在 brain 資料夾：從回覆裡找實際存在的圖檔，複製過來
            for m in re.findall(r"[A-Za-z]:[^\s\"'`<>|*?]+?\.(?:png|jpe?g|webp)", text, re.I):
                src = Path(m)
                if src.is_file() and src.stat().st_size > 10000 and src.stat().st_mtime > time.time() - 900:
                    shutil.copyfile(src, out)
                    break
        if out.exists() and out.stat().st_size > 10000:
            self.state.update(until=0, streak=0)
            self.save()
            return out, ""
        capacity = re.search(r"503|No capacity|capacity|額度|额度|quota|exhausted|RESOURCE", text, re.I)
        self.state["streak"] += 1
        if capacity:
            self.state["until"] = time.time() + AGY_SHORT
        elif self.state["streak"] >= AGY_LIMIT:
            self.state.update(until=time.time() + 3600, streak=AGY_LIMIT - 1)
        self.save()
        return None, ("額度／容量不足：" if capacity else "沒有產出圖片：") + text[:200]


def _ask_claude(prompt, images, folder):
    text = ("先用 Read 讀這兩張圖：" + "、".join(str(i) for i in images) + "\n" if images else "") + prompt
    p = subprocess.run([shutil.which("claude"), "-p", "--model", "haiku", "--allowed-tools", "Read", "--no-session-persistence",
                        "--add-dir", str(folder)], input=text.encode("utf-8"), cwd=folder, capture_output=True, timeout=180)
    return p.stdout.decode("utf-8", "replace")


def _ask_codex(prompt, images, codex):
    attach = ["-i", ",".join(map(str, images))] if images else []
    with tempfile.TemporaryDirectory() as tmp:
        p = subprocess.run([codex, "exec", "--skip-git-repo-check", "-s", "read-only", *attach, "-"],
                           cwd=tmp, input=prompt.encode("utf-8"), capture_output=True, timeout=240)
    return p.stdout.decode("utf-8", "replace")


def ask(name, prompt, images, folder, codex=""):
    if name == "agy":
        return _ask_agy(prompt, images)
    if name == "claude":
        return _ask_claude(prompt, images, folder)
    if not codex:
        found = sorted(Path.home().glob("AppData/Local/OpenAI/Codex/bin/*/codex.exe"))
        codex = str(found[-1]) if found else "codex"
    return _ask_codex(prompt, images, codex)


def judge(art, ref, image, title, codex):
    """回傳 (通過與否, 原因, 誰看的)。沒有人能看就放行，反正還要給使用者審核。"""
    folder = art / "_judge"                    # 臨時推論只能讀 AI重繪 底下的檔案
    folder.mkdir(parents=True, exist_ok=True)
    copies = [folder / ("ref" + Path(ref).suffix), folder / ("new" + Path(image).suffix)]
    shutil.copy(ref, copies[0])
    shutil.copy(image, copies[1])
    prompt = JUDGE_PROMPT.format(title=title)
    for name in judge_order(all_quota()):
        try:
            verdict = _verdict(ask(name, prompt, copies, folder, codex))
        except Exception as error:             # 這家不行就換下一家
            print(f"驗圖（{name}）失敗：{type(error).__name__}")
            continue
        if verdict:
            return (*verdict, name)
    return True, "沒有可用的驗圖對話", ""
