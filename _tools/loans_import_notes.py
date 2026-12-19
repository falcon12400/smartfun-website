"""把 LINE 記事本借還台帳（私有）匯入 /loans/ 頁的資料。

來源（都在 D:\\VSCode\\line-desktop-control\\evidence\\equipment-history\\，含姓名與原文，絕不公開）：
  borrow-return-ledger-new.json       手動讀的週記事留言（entries[].comments[]，含 raw／screenshot）
  borrow-return-ledger-backward.json  往前爬腳本讀的記錄（records[]，含 screenshot／reviewFile）
舊的 borrow-return-ledger.json（2017-2023 往後爬）預設不匯入。

用法：python _tools/loans_import_notes.py [--dry-run]
私有完整版（含 raw、截圖路徑）寫 /smartfunPrivate/equipmentLoans/records；公開版（日期、時間、老師、器材、借還、數量）
寫 /smartfunTest/equipmentLoans/records。兩份用同一個 id，重複匯入只會更新。
"""
import hashlib, json, re, sys, tempfile, time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, r"D:\VSCode\line-desktop-control\src")
from loans_import import clean_who, fb, qty_of  # noqa: E402

EH = Path(r"D:\VSCode\line-desktop-control\evidence\equipment-history")
DATE_RE = re.compile(r"(?:(\d{4})[./年-]\s*)?(\d{1,2})[./月-]\s*(\d{1,2})")
TIME_RE = re.compile(r"(上午|下午)\s*(\d{1,2}):(\d{2})")


def to_date(text, ref):
    m = DATE_RE.search(str(text or ""))
    if not m:
        return None
    y, mo, d = m.group(1), int(m.group(2)), int(m.group(3))
    try:
        if y:
            return date(int(y), mo, d)
        r0 = ref or date.today()
        cands = []
        for k in (-1, 0, 1):
            try:
                cands.append(date(r0.year + k, mo, d))
            except ValueError:
                pass
        return min(cands, key=lambda c: abs((c - r0).days)) if cands else None
    except ValueError:
        return None


def to_time(text):
    m = TIME_RE.search(str(text or ""))
    if not m:
        return ""
    return f"{int(m.group(2)) % 12 + (12 if m.group(1) == '下午' else 0):02d}:{m.group(3)}"


def kind_of(ev):
    e = str(ev or "").lower()
    return "borrow" if e.startswith("borrow") else "return" if e.startswith("return") else None


def qty_unit(q):
    if q in (None, "None", ""):
        return None, ""
    n, u = qty_of(str(q))
    if n is None and re.fullmatch(r"\d+", str(q).strip()):
        return int(str(q).strip()), ""
    return n, u


def collect():
    out = []
    new = EH / "borrow-return-ledger-new.json"
    if new.exists():
        for note in json.loads(new.read_text(encoding="utf-8")).get("entries", []):
            for c in note.get("comments", []):
                d = to_date(c.get("relatedDate") or c.get("commentPostedAt"), None)
                out.append({"d": d, "time": to_time(c.get("commentPostedAt")), "who": c.get("teacher"), "eq": c.get("equipment"),
                            "kind": kind_of(c.get("event")), "q": c.get("quantityText"), "raw": c.get("raw"), "shot": c.get("screenshot"), "src": "manual"})
    back = EH / "borrow-return-ledger-backward.json"
    if back.exists():
        ref = None
        cache = {}

        def raw_of(rec):
            """往前爬腳本沒把記事原句存進台帳，但判讀檔（reviewFile）有 title＝畫面上看到的原文。"""
            rf = rec.get("reviewFile")
            if not rf or not Path(rf).exists():
                return None
            if rf not in cache:
                cache[rf] = json.loads(Path(rf).read_text(encoding="utf-8")).get("review", {}).get("notes", [])
            for n in cache[rf]:
                if n.get("publishedAt") == rec.get("notePublishedAt") and any(i.get("equipment") == rec.get("equipment") for i in n.get("items", [])):
                    return n.get("title")
            return None

        for r in json.loads(back.read_text(encoding="utf-8")).get("records", []):
            d = to_date(r.get("notePublishedAt"), ref)
            if d:
                ref = d
            out.append({"d": d, "time": to_time(r.get("notePublishedAt")), "who": r.get("teacher"), "eq": r.get("equipment"),
                        "kind": kind_of(r.get("event")), "q": r.get("quantityText"), "raw": raw_of(r), "shot": r.get("screenshot"), "src": "backward"})
    return out


def main():
    dry = "--dry-run" in sys.argv
    seen, pub, priv = set(), {}, {}
    for r in collect():
        if not r["d"] or not r["eq"] or not r["kind"]:
            continue
        qty, unit = qty_unit(r["q"])
        key = (r["d"].isoformat(), re.sub(r"\s", "", str(r["eq"])), qty, r["kind"])
        if key in seen:
            continue
        seen.add(key)
        who = clean_who(re.sub(r"^聰明動\s*", "", str(r["who"] or "")))
        rid = "n" + hashlib.sha1("|".join(map(str, key)).encode()).hexdigest()[:15]
        base = {"date": key[0], "time": r["time"], "who": who, "equipment": [str(r["eq"]).strip()], "kind": r["kind"], **({"text": r["raw"]} if r["raw"] else {})}
        if qty:
            base.update(qty=qty, unit=unit)
        pub[rid] = base
        priv[rid] = {**base, "at": f"{key[0]}T{r['time']}", "text": r["raw"] or "", "photo": False, "screenshot": r["shot"], "source": "note-" + r["src"]}
    print(f"匯入 {len(pub)} 筆（含數量 {sum(1 for v in pub.values() if 'qty' in v)}）")
    if dry:
        for v in list(pub.values())[:6]:
            print(v)
        return
    with tempfile.TemporaryDirectory() as t:
        for name, data, path in (("pub", pub, "/smartfunTest/equipmentLoans/records"), ("priv", priv, "/smartfunPrivate/equipmentLoans/records")):
            f = Path(t) / f"{name}.json"
            f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            fb("database:update", path, str(f), "--force")
        u = Path(t) / "u.json"
        u.write_text(str(int(time.time() * 1000)), encoding="utf-8")
        for path in ("/smartfunTest/equipmentLoans/updatedAt", "/smartfunPrivate/equipmentLoans/updatedAt"):
            fb("database:set", path, str(u), "--force")
    print("已寫入公開版與私有版")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
