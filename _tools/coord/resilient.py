"""協調平台階段 1：呼叫層。呼叫 local-hub（或其他外部服務）時，把「暫時不可用」和「真的失敗」分開。

依 D:\\VSCode\\local-hub\\docs\\CLIENT-RESILIENCE.md：
- 暫時不可用（連線被拒／中斷／逾時／HTTP 502、503、504）：指數退避 5→60 秒，用同一個請求編號重送，不算失敗。
- 真的失敗（HTTP 400／401／403／404 等）：丟出 Failed，不重送。
- 等太久（超過 max_wait）：丟出 Unavailable，讓呼叫端決定（例如把這張放回去、引擎先冷卻）。
每次等待都記錄，事後可查平台停了多久。
"""
import json, os, re, time, urllib.error, urllib.request
from pathlib import Path

TRANSIENT_HTTP = {502, 503, 504}
BACKOFF_START, BACKOFF_MAX = 5, 60
LOG = Path("D:/Document/聰明動/網頁/AI重繪/_coord_wait.jsonl")


class Unavailable(Exception):
    """等了 max_wait 秒，對方還是暫時不可用。"""


class Failed(Exception):
    """對方明確拒絕或出錯（不重送）。"""

    def __init__(self, code, body=""):
        super().__init__(f"HTTP {code} {body[:200]}")
        self.code, self.body = code, body


def body_of(error):
    if not hasattr(error, "_body"):
        try:
            error._body = error.read().decode("utf-8", "replace")
        except Exception:
            error._body = ""
    return error._body


def classify(error):
    """回傳 'transient' 或 'failed'。503 但內容是容量／額度不足＝服務明確回報用完，不是暫時連不上。"""
    if isinstance(error, urllib.error.HTTPError):
        if error.code in TRANSIENT_HTTP and not re.search(r"capacity|額度|额度|quota|exhausted", body_of(error), re.I):
            return "transient"
        return "failed"
    if isinstance(error, (urllib.error.URLError, ConnectionError, TimeoutError, OSError)):
        return "transient"                      # 連不上、被拒、中斷、逾時
    return "failed"


def _note(event):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M:%S"), **event}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def call(fn, *, request_id="", max_wait=900, sleep=time.sleep, now=time.time, log=_note):
    """執行 fn()；暫時不可用就退避重試（fn 每次用同一個 request_id）。成功回傳 fn 的結果。"""
    started, delay, tries = now(), BACKOFF_START, 0
    while True:
        try:
            result = fn()
            if tries:
                log({"event": "recovered", "request": request_id, "waited": round(now() - started), "tries": tries})
            return result
        except Exception as error:
            if classify(error) == "failed":
                if isinstance(error, urllib.error.HTTPError):
                    raise Failed(error.code, body_of(error)) from error
                raise
            tries += 1
            waited = now() - started
            if waited + delay > max_wait:
                log({"event": "gave_up", "request": request_id, "waited": round(waited), "tries": tries, "error": type(error).__name__})
                raise Unavailable(f"{type(error).__name__}，已等 {round(waited)} 秒") from error
            log({"event": "wait", "request": request_id, "retry_in": delay, "tries": tries, "error": type(error).__name__})
            sleep(delay)
            delay = min(delay * 2, BACKOFF_MAX)


def post_json(url, body, headers, *, request_id="", timeout=320, max_wait=900, **kw):
    """POST JSON 並解析回應；暫時不可用就退避重送。"""
    data = json.dumps(body).encode("utf-8")

    def go():
        req = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/json", **headers})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    return call(go, request_id=request_id, max_wait=max_wait, **kw)


def new_request_id(prefix, key, step=0, attempt=1):
    """每個邏輯呼叫固定一個編號：smartfun-<圖鍵>-<步驟>-<第幾次>。送出前先存起來，重送時沿用。"""
    return f"{prefix}-{key}-{step}-{attempt}"[:120]
