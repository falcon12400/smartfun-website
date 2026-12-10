"""四個生圖管道的用量與瓶頸紀錄（使用者 #2169）：什麼時候生了幾張、生多少後遇到上限、多久恢復。

紀錄檔 AI重繪/_coord/usage.jsonl（只增不刪，一行一筆）：
  {at, engine, event, item, seconds, detail}
  event：ok（生出一張／一步）、fail（明確失敗）、unknown（結果不明或被擋）、blocked（引擎不能用，附原因）、resumed（恢復可用）
看報表：py -3 _tools/coord/usage.py
"""
import json, sys, time
from collections import defaultdict
from pathlib import Path

ART = Path("D:/Document/聰明動/網頁/AI重繪")
ENGINES = ["gemini", "chatgpt", "agy", "codex"]
NAMES = {"gemini": "Gemini 網頁版", "chatgpt": "ChatGPT 網頁版", "agy": "Antigravity", "codex": "Codex"}
LIMIT_WORDS = ("額度", "额度", "上限", "限制", "quota", "capacity", "exhausted", "冷卻", "usage limit")


def path(art):
    return Path(art) / "_coord" / "usage.jsonl"


def record(art, engine, event, item="", seconds=None, detail="", now=time.time):
    try:
        f = path(art)
        f.parent.mkdir(parents=True, exist_ok=True)
        row = {"at": int(now()), "engine": engine, "event": event, "item": item}
        if seconds is not None:
            row["seconds"] = round(seconds)
        if detail:
            row["detail"] = str(detail)[:200]
        with open(f, "a", encoding="utf-8") as out:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass                      # 記錄失敗不影響生圖


def draw_log(art, engine, item, step, prompt="", images=(), output="", file="", now=time.time):
    """每次生圖記一筆（使用者 #2173：哪張圖是誰畫的、提示詞是什麼）。只存本機 AI重繪/_coord/draws.jsonl，不上網。
    file＝上傳雲端硬碟的成品檔名（發布那一筆才有）。"""
    try:
        f = Path(art) / "_coord" / "draws.jsonl"
        f.parent.mkdir(parents=True, exist_ok=True)
        row = {"at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now())), "engine": engine, "item": item, "step": step}
        row.update({k: v for k, v in (("file", file), ("output", str(output or "")), ("refs", [str(i) for i in images]), ("prompt", prompt)) if v})
        with open(f, "a", encoding="utf-8") as out:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass


def draws(art, word):
    """查某張圖：word 可以是檔名或圖的代號（例 p01-23）。"""
    out = []
    try:
        for line in (Path(art) / "_coord" / "draws.jsonl").read_text(encoding="utf-8").splitlines():
            if word in line:
                out.append(json.loads(line))
    except (OSError, ValueError):
        pass
    return out


def last_event(art, engine):
    """這個引擎最後一次是 blocked 還是 resumed（沒有就回傳 resumed）。"""
    for row in reversed(load(art)):
        if row["engine"] == engine and row["event"] in ("blocked", "resumed"):
            return row["event"]
    return "resumed"


def mark_state(art, engine, why, now=time.time):
    """引擎可用狀態改變時記一筆（why 非空＝不能用）。"""
    state = "blocked" if why else "resumed"
    if last_event(art, engine) != state:
        record(art, engine, state, detail=why, now=now)


def load(art):
    out = []
    try:
        for line in path(art).read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    except OSError:
        pass
    return out


def summarize(rows, now=time.time):
    """每個引擎：今天幾張、總共幾張、平均秒數、每次被擋（被擋前生了幾張、原因、多久恢復）。"""
    out = {}
    today = time.strftime("%Y-%m-%d", time.localtime(now()))
    for engine in ENGINES:
        mine = [r for r in rows if r["engine"] == engine]
        oks = [r for r in mine if r["event"] == "ok"]
        since, episodes, open_ep = 0, [], None
        for r in mine:
            if r["event"] == "ok":
                since += 1
                if open_ep:                       # 沒記到 resumed 但又生出圖了＝已恢復
                    open_ep["recovered"] = r["at"]
                    open_ep = None
                    since = 1
            elif r["event"] == "blocked" and not open_ep:
                open_ep = {"at": r["at"], "after": since, "why": r.get("detail", ""), "recovered": None}
                episodes.append(open_ep)
            elif r["event"] == "resumed" and open_ep:
                open_ep["recovered"] = r["at"]
                open_ep, since = None, 0
        secs = [r["seconds"] for r in oks if r.get("seconds")]
        days = defaultdict(int)
        for r in oks:
            days[time.strftime("%Y-%m-%d", time.localtime(r["at"]))] += 1
        out[engine] = {"today": days.get(today, 0), "total": len(oks), "days": dict(days),
                       "avgSeconds": round(sum(secs) / len(secs)) if secs else None,
                       "fail": sum(r["event"] == "fail" for r in mine), "unknown": sum(r["event"] == "unknown" for r in mine),
                       "episodes": episodes}
    return out


def report(art=ART):
    s = summarize(load(art))
    clock = lambda t: time.strftime("%m-%d %H:%M", time.localtime(t))
    lines = []
    for engine, d in s.items():
        lines.append(f"{NAMES[engine]}：今天 {d['today']} 次、累計 {d['total']} 次"
                     + (f"、平均 {d['avgSeconds']} 秒" if d["avgSeconds"] else "") + f"、失敗 {d['fail']}、結果不明 {d['unknown']}")
        for e in d["episodes"][-8:]:
            back = f"{clock(e['recovered'])} 恢復（停了 {round((e['recovered'] - e['at']) / 60)} 分鐘）" if e["recovered"] else "還沒恢復"
            lines.append(f"  - {clock(e['at'])} 生了 {e['after']} 次後被擋：{e['why'][:60]}；{back}")
    return "\n".join(lines)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 1:              # py -3 _tools/coord/usage.py p01-23 → 誰畫的、提示詞
        for row in draws(ART, sys.argv[1]):
            print(json.dumps(row, ensure_ascii=False, indent=1))
    else:
        print(report())
