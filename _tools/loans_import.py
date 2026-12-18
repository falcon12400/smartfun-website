"""把 LINE「聰明動借還器材」掃描輸出（equipment_scan_output.txt 格式）匯入 Firebase 內部頁 /loans/ 的資料。

用法：python _tools/loans_import.py <掃描輸出.txt> [--dry-run]
寫入 /smartfunPrivate/equipmentLoans/records（以日期＋時間＋發話者＋內容的雜湊當 id，重複匯入只會更新、不會重複；
舊紀錄不會被刪）與 updatedAt。smartfunPrivate 只有管理員登入後讀得到，含人名與留言原文，
公開版另寫 smartfunTest/equipmentLoans（任何人可讀：日期、時間、登記的老師名、器材、借還、數量；使用者 #3676 要求列老師，使用者 #3789 要求頁面附原始訊息，才看得出器材有沒有被歸錯類，所以公開版也含留言原文 text）。器材名稱與借／還是用關鍵字猜的，只供搜尋參考。
"""
import hashlib, json, re, subprocess, sys, tempfile, time
from pathlib import Path

FB = ["node", r"E:\DevTools\firebase-cli\node_modules\firebase-tools\lib\bin\firebase.js"]
PROJ = ["--project", "smartfunyearendparty"]
EXTRA = ["動力墊", "扇形輪盤", "聰明小8", "八字浮板", "安全軌道", "圓盤", "梯形錐", "擊破板", "聰明跳袋", "安全攀岩架", "健身滾輪",
         "發泡球", "海綿墊", "角標", "繩梯", "短繩", "瑪卡龍", "馬卡龍", "瑜珈滾筒", "瑜伽滾筒", "搖滾圈", "體能環", "專注石", "磁力棒", "平衡木", "三角錐", "大三角錐", "呼拉圈", "籃球", "足球"]
RET = re.compile(r"還|歸還|用完|送回|放回|已收")
BOR = re.compile(r"借|拿走|載走|帶走|領")
CN = {"一": 1, "二": 2, "兩": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
QTY = re.compile(r"([0-9]+|[一二兩三四五六七八九十]{1,3})\s*(支|個|組|條|片|顆|塊|張|根|只|件|副|套|台|袋|箱|捆)")


def qty_of(body):
    m = QTY.search(body)
    if not m:
        return None, ""
    n = m.group(1)
    if not n.isdigit():
        n = 10 + CN.get(n[-1], 0) if n[0] == "十" and len(n) == 2 else CN[n[0]] * 10 + (CN.get(n[1], 0) if len(n) > 1 else 0) if len(n) > 1 and n[-1] != "十" and n[0] != "十" and len(n) == 2 and n[1] in CN else sum(CN[c] for c in n) if len(n) == 1 else CN[n[0]]
    return int(n), m.group(2)


def clean_who(w):
    return re.sub(r"[^\w\u4e00-\u9fff ]", "", w).strip()


LINE = re.compile(r"^\[(\d{4})年(\d{1,2})月(\d{1,2})日\] (.*)$")
TIME = re.compile(r"^(上午|下午)\s*(\d{1,2}):(\d{2})$")


def fb(*a):
    r = subprocess.run([*FB, *a, *PROJ], capture_output=True, text=True, encoding="utf-8", env={**__import__("os").environ, "MSYS_NO_PATHCONV": "1"})
    if r.returncode:
        sys.exit(r.stderr[-400:])
    return r.stdout


def equipment_names():
    out = fb("database:get", "/smartfunTest/equipment")
    d = json.loads(out[out.index("{"):])
    names = {v.get("name", "") for v in d.values() if isinstance(v, dict)}
    return sorted({n for n in names | set(EXTRA) if len(n) >= 2}, key=len, reverse=True)


def parse(path, names):
    recs, prev = [], None
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        m = LINE.match(raw)
        if not m:
            continue
        y, mo, d, rest = m.groups()
        parts = [p.strip() for p in rest.split(", ")]
        if len(parts) < 3 or not TIME.match(parts[-1]):
            continue  # 系統訊息、已收回訊息、記事本卡片等
        ap, hh, mm = TIME.match(parts[-1]).groups()
        h = int(hh) % 12 + (12 if ap == "下午" else 0)
        who = re.sub(r"^聰明動\s*", "", parts[0])
        body = ", ".join(parts[1:-1])
        date, tm = f"{y}-{int(mo):02d}-{int(d):02d}", f"{h:02d}:{mm}"
        if body in ("照片", "影片") or "查看記事本" in body:
            prev = (date, tm, who)  # 照片：標記同一人同一分鐘的下一則文字有附照片
            continue
        photo = prev == (date, tm, who)
        prev = None
        eq = [n for n in names if n in body]
        eq = [n for n in eq if not any(n != o and n in o for o in eq)]
        a, b = RET.search(body), BOR.search(body)
        kind = "other" if not (a or b) else "return" if (a and not b) or (a and b and a.start() < b.start()) else "borrow"  # 先出現的字決定
        rid = hashlib.sha1(f"{date}|{tm}|{who}|{body}".encode()).hexdigest()[:16]
        recs.append((rid, {"date": date, "time": tm, "at": f"{date}T{tm}", "who": who, "text": body, "equipment": eq, "kind": kind, "photo": photo, "qty": qty_of(body)[0], "unit": qty_of(body)[1]}))
    return recs


def main():
    src, dry = sys.argv[1], "--dry-run" in sys.argv
    recs = parse(src, equipment_names())
    print(f"解析出 {len(recs)} 則留言，其中有器材名稱 {sum(1 for _, r in recs if r['equipment'])} 則")
    if dry:
        for _, r in recs[:8]:
            print(r["date"], r["who"], r["kind"], r["equipment"], r["text"][:30])
        return
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "r.json"
        f.write_text(json.dumps(dict(recs), ensure_ascii=False), encoding="utf-8")
        fb("database:update", "/smartfunPrivate/equipmentLoans/records", str(f), "--force")
        g = Path(t) / "u.json"
        g.write_text(str(int(time.time() * 1000)), encoding="utf-8")
        fb("database:set", "/smartfunPrivate/equipmentLoans/updatedAt", str(g), "--force")
        # 公開版（/loans/ 頁用）：只留日期、器材、借／還，不含人名與留言原文；沒認出器材或借還不明的不放
        pub = {rid: {"date": r["date"], "time": r["time"], "who": clean_who(r["who"]), "text": r["text"], "equipment": r["equipment"], "kind": r["kind"], **({"qty": r["qty"], "unit": r["unit"]} if r["qty"] else {})} for rid, r in recs if r["equipment"] and r["kind"] in ("borrow", "return")}
        h = Path(t) / "p.json"
        h.write_text(json.dumps(pub, ensure_ascii=False), encoding="utf-8")
        fb("database:update", "/smartfunTest/equipmentLoans/records", str(h), "--force")
        fb("database:set", "/smartfunTest/equipmentLoans/updatedAt", str(g), "--force")
    print("已寫入 /smartfunPrivate/equipmentLoans")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
