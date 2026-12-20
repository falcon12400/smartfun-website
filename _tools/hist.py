"""寫一筆「編輯紀錄」到 Firebase smartfunHistory（編輯頁「📜 紀錄」會顯示，可依類型／器材／關卡篩選）。
用法（腳本內）：from hist import log;  log("重繪完成，待審核", kind="redo", act="p06-03")
指令列：py -3 _tools/hist.py "訊息" --kind upload --who "系統（上傳）" [--eq p06] [--act p06-03]
kind：edit 編輯內容｜photo 照片｜redo 重繪｜upload 上傳／抓取｜album 老師相簿｜comment 留言｜system 系統
借還頁相關事件不記錄（使用者 #3897）。失敗只印警告，不影響呼叫端。
"""
import argparse, json, os, random, re, subprocess, sys, tempfile, time

FIREBASE = ["node", "E:/DevTools/firebase-cli/node_modules/firebase-tools/lib/bin/firebase.js"]


def log(msg, kind="system", who="系統", eq=None, act=None):
    if "借還" in msg or "loans" in msg.lower():
        return False
    if act and not eq:
        eq = re.sub(r"-\d+$", "", act)
    t = int(time.time() * 1000)
    row = {"t": t, "who": who, "uid": "system", "kind": kind, "msg": msg[:300]}
    if eq: row["eq"] = eq
    if act: row["act"] = act
    try:
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump({f"h{t}-{random.randrange(10**5):05d}": row}, f, ensure_ascii=False)
        p = subprocess.run([*FIREBASE, "database:update", "/smartfunHistory", f.name, "--force", "--project", "smartfunyearendparty"],
                           capture_output=True, env={**os.environ, "MSYS_NO_PATHCONV": "1"})
        os.unlink(f.name)
        if p.returncode:
            print("寫入編輯紀錄失敗：", p.stderr.decode("utf-8", "replace")[-200:], file=sys.stderr)
        return p.returncode == 0
    except Exception as e:
        print("寫入編輯紀錄失敗：", e, file=sys.stderr)
        return False


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("msg"); ap.add_argument("--kind", default="system"); ap.add_argument("--who", default="系統")
    ap.add_argument("--eq"); ap.add_argument("--act")
    a = ap.parse_args()
    print("ok" if log(a.msg, a.kind, a.who, a.eq, a.act) else "failed")
