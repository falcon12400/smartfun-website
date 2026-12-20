"""掃描編輯頁「關卡留言」（Firebase smartfunComments），有待處理的就通知對話（使用者 #3857，2026-12-20）。

  py -3 _tools/scan_comments.py            掃描並通知
  py -3 _tools/scan_comments.py --dry-run  只列出，不送訊息、不記錄

通知順序（處理優先序：網站 Claude → Codex → agy）：
  新留言 → 立刻通知網站 Claude；超過 ESCALATE_H 小時仍待處理 → 通知 Codex；再超過 ESCALATE_H 小時 → 通知 agy。
  每個對象對同一則留言只通知一次，紀錄在 logs/comment-scan.json（不進 git）。
處理完的人：把留言標為「已處理」（編輯頁按鈕，或資料庫 smartfunComments/<關卡>/<留言>/status=done），可寫 reply 回覆。
"""
import argparse, json, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "logs" / "comment-scan.json"
FIREBASE = "E:/DevTools/firebase-cli/node_modules/firebase-tools/lib/bin/firebase.js"
HUB = "D:/VSCode/local-hub/src/cli.mjs"
CHAIN = [("網站 Claude", "claude:聰明動教具網站"), ("Codex", "codex:01a04381-5c3d-7293-a1e5-3be031c00b92"), ("agy", "agy:fc7cb31d-ba87-4607-86ef-53697f81615e")]
ESCALATE_H = 6


def read_comments():
    r = subprocess.run(["node", FIREBASE, "database:get", "/smartfunComments", "--project", "smartfunyearendparty"], capture_output=True, text=True, encoding="utf-8", env={**__import__("os").environ, "MSYS_NO_PATHCONV": "1"})
    if r.returncode:
        raise SystemExit("讀取留言失敗：" + (r.stderr or r.stdout)[:300])
    return json.loads(r.stdout or "null") or {}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    now = time.time()
    due = {}   # 對象 → [留言說明]
    for act, items in read_comments().items():
        if act.startswith("_"):
            continue
        for cid, c in (items or {}).items():
            if c.get("status") == "done":
                continue
            age_h = (now - c.get("t", now * 1000) / 1000) / 3600
            level = min(int(age_h // ESCALATE_H), len(CHAIN) - 1)
            sent = state.setdefault(f"{act}/{cid}", [])
            for lv in range(level + 1):
                if lv in sent:
                    continue
                due.setdefault(lv, []).append((f"{act}/{cid}", lv, f"・{act}「{c.get('name','')}」{c.get('who','')}：{c.get('msg','')}"))
    for lv, rows in sorted(due.items()):
        label, target = CHAIN[lv]
        head = "【關卡留言待處理】" + ("" if lv == 0 else f"（前一位 {ESCALATE_H} 小時沒處理，轉給你）")
        text = head + f"編輯頁有 {len(rows)} 則留言。處理完請把留言標為已處理（smartfunComments/<關卡>/<留言>/status=done，可寫 reply）：\n" + "\n".join(r[2] for r in rows)
        print(f"→ {label}（{len(rows)} 則）")
        if a.dry_run:
            print(text); continue
        r = subprocess.run(["node", HUB, "send", target, text, "--from", "聰明動教具網站"], capture_output=True, text=True, encoding="utf-8")
        if r.returncode == 0:
            for key, l, _ in rows:
                state[key].append(l)
                if l == 0:   # 新留言只記一次（第一關通知時）
                    try:
                        sys.path.insert(0, str(Path(__file__).parent)); from hist import log as hist_log
                        hist_log("收到新留言：" + _.lstrip("・")[:200], kind="comment", who="系統（留言掃描）", act=key.split("/")[0])
                    except Exception as e:
                        print("編輯紀錄寫入略過：", e)
                state.setdefault("_notified_at", {})[f"{key}#{l}"] = time.strftime("%Y-%m-%d %H:%M:%S")
        else:
            print("送訊息失敗：", (r.stderr or r.stdout)[:200])
    if not a.dry_run:
        STATE.parent.mkdir(exist_ok=True)
        STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    if not due:
        print("沒有待通知的留言。")


if __name__ == "__main__":
    main()
