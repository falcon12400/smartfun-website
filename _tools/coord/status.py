"""協調平台階段 3：生圖狀態（給手機的狀態頁看）。

每個 worker 把自己在做什麼寫在 AI重繪/_coord/worker_<引擎>.json；彙整後寫進資料庫 smartfunTest/genStatus
（公開可讀，所以只放引擎名稱、圖的代號、關卡名稱、時間，不放路徑、提示詞或任何個資）。
"""
import json, os, subprocess, tempfile, time
from pathlib import Path

import usage

FIREBASE = ["node", "E:/DevTools/firebase-cli/node_modules/firebase-tools/lib/bin/firebase.js"]
PROJECT = ["--project", "smartfunyearendparty"]
MIN_GAP = 45          # 兩次寫資料庫至少隔幾秒（狀態改變很大時 force）
COOL = {"gemini": "_gemini_cooldown.json", "chatgpt": "_chatgpt_cooldown.json", "agy": "_agy_cooldown.json"}


def _read(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write_worker(art, engine, state, item="", title="", detail="", done=None, queue=None, now=time.time):
    folder = Path(art) / "_coord"
    folder.mkdir(parents=True, exist_ok=True)
    old = _read(folder / f"worker_{engine}.json", {}) or {}
    data = {"state": state, "item": item, "title": title, "detail": str(detail)[:120], "at": int(now()),
            "done": old.get("done", 0) if done is None else done, "queue": old.get("queue") if queue is None else queue}
    (folder / f"worker_{engine}.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def collect(art, engines, now=time.time):
    art, t = Path(art), now()
    out = {"updatedAt": int(t), "engines": {}, "queue": None, "paused": ""}
    if (art / "_redo.paused").exists():
        info = _read(art / "_redo.paused")
        out["paused"] = str(info.get("reason", "已暫停"))[:100] if isinstance(info, dict) else "手動暫停中"
    queues = []
    for e in engines:
        w = _read(art / "_coord" / f"worker_{e}.json", {}) or {}
        cool = (_read(art / COOL[e], {}) or {}).get("until", 0) if e in COOL else 0
        info = {k: w.get(k) for k in ("state", "item", "title", "detail", "at", "done") if w.get(k) not in (None, "")}
        if cool and cool > t:
            info["coolUntil"] = int(cool)
        if (art / f"_redo.{e}.paused").exists():
            info["state"] = "paused"
        out["engines"][e] = info
        if w.get("queue") is not None and t - w.get("at", 0) < 3600:
            queues.append((w.get("at", 0), w["queue"]))
    if queues:
        out["queue"] = max(queues)[1]
    for e, s in usage.summarize(usage.load(art), now).items():
        if e not in out["engines"] or not (s["total"] or s["episodes"]):
            continue
        # 公開資料只放數字與時間，不放原因全文
        out["engines"][e]["today"] = s["today"]
        out["engines"][e]["limits"] = [{k: v for k, v in (("at", x["at"]), ("after", x["after"]), ("back", x["recovered"])) if v is not None}
                                       for x in s["episodes"][-5:]]
    return out


def _push(data):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    try:
        p = subprocess.run([*FIREBASE, "database:set", "/smartfunTest/genStatus", f.name, "--force", *PROJECT], capture_output=True,
                           timeout=60, env={**os.environ, "MSYS_NO_PATHCONV": "1"})
        return p.returncode == 0
    finally:
        os.unlink(f.name)


def publish(art, engines, force=False, push=_push, now=time.time):
    """彙整並寫進資料庫；內容沒變、或離上次不到 MIN_GAP 秒就略過（force 例外）。任何失敗都不影響生圖。"""
    try:
        data = collect(art, engines, now)
        last_file = Path(art) / "_coord" / "status_sent.json"
        last = _read(last_file, {}) or {}
        same = {k: v for k, v in data.items() if k != "updatedAt"} == {k: v for k, v in last.items() if k != "updatedAt"}
        age = data["updatedAt"] - last.get("updatedAt", 0)
        if (same and age < 600) or (not force and age < MIN_GAP):
            return False
        if push(data):
            last_file.parent.mkdir(parents=True, exist_ok=True)
            last_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            return True
    except Exception as error:
        print(f"狀態沒寫成功（不影響生圖）：{type(error).__name__}")
    return False
