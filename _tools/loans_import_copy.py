"""把「複製取字」版往前爬的記事本資料（borrow-return-copy.json）匯入借還頁資料庫。

內文是從 LINE 拖曳複製的精準文字；日期列是 OCR（可能誤讀），所以借還日期優先採內文的「7/5」，
沒有才用貼文日期；貼文日期讀不出來就沿用前一筆。用法：python _tools/loans_import_copy.py [--source <檔案> --start <爬取日 YYYY-MM-DD>] [--dry-run]
不帶 --source 時讀 2026-12-19 那批全量資料。
寫入 smartfunTest/equipmentLoans/records（公開）與 smartfunPrivate/equipmentLoans/records（私有），
以 (日期, 器材, 數量, 借還) 去重，和既有記錄（聊天、手動記事本）不重複。
"""
import hashlib, json, re, sys, tempfile, time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from loans_import import qty_of, RET, BOR, fb, equipment_names  # noqa: E402

EH = Path(r"D:\VSCode\line-desktop-control\evidence\equipment-history")
# (檔案, 起點參考日)：新版檔從今天往前讀，舊檔從 2024-09 往前讀
SOURCES = [(EH / "borrow-return-copy-v2.json", date(2026, 12, 19))]
TXT_DATE = re.compile(r"(?<![\d])(0?[1-9]|1[0-2])\s*[/.／月]\s*(0?[1-9]|[12]\d|3[01])(?![\d])")
OCR_DATE = re.compile(r"^(?:20\d\d)?[.,·。:]?(\d{1,2})[.,·。:月]?(\d{1,2})")
OCR_TIME = re.compile(r"([上下])\D{0,3}?(\d{1,2})\s*[:：]\s*(\d{2})")


def ocr_post(published):
    """回傳 (月, 日, 時間)。年份的 OCR 不可靠（2024 常讀成 2023/2022），年份改由閱讀順序推算。"""
    t = re.sub(r"\s+", "", (published or "").replace("巳", "8"))
    m = OCR_DATE.match(t)
    md = None
    if m and 1 <= int(m.group(1)) <= 12 and 1 <= int(m.group(2)) <= 31:
        md = (int(m.group(1)), int(m.group(2)))
    tm = ""
    mt = OCR_TIME.search((published or "").replace(" ", ""))
    if mt and int(mt.group(2)) <= 12:
        h = int(mt.group(2)) % 12 + (12 if mt.group(1) == "下" else 0)
        tm = f"{h:02d}:{mt.group(3)}"
    return md, tm


def nearest(mo, d, ref):
    cands = []
    for k in (-1, 0, 1):
        try:
            cands.append(date(ref.year + k, mo, d))
        except ValueError:
            pass
    return min(cands, key=lambda c: abs((c - ref).days)) if cands else None


def loan_date(mo, dd, pref):
    """內文的月/日：借還一定發生在貼文日當天或之前，所以取「不晚於貼文日＋3 天」的最近一年。"""
    best = None
    for k in (-1, 0):
        try:
            c = date(pref.year + k, mo, dd)
        except ValueError:
            continue
        if (c - pref).days <= 3 and (best is None or c > best):
            best = c
    return best


def who_guess(text):
    t = TXT_DATE.sub(" ", text.split("\n")[0])
    m = re.search(r"([^\d\s借還歸:：,，/／.]{1,6}?)\s*(?:已)?(?:借|還|歸還)", t)
    return m.group(1) if m else ""


def guess_equipment(text, who):
    """名單裡沒有的器材：取「借／還」後面的詞當器材名（頁面會再用相近名稱比對），去掉數量與雜字。"""
    t = TXT_DATE.sub(" ", text)
    t = re.sub(r"\d+\s*(?:支|個|組|條|片|顆|塊|張|根|只|件|副|套|台|袋|箱|捆|隻|球)?", " ", t)
    t = t.replace(who, " ") if who else t
    t = re.sub(r"已|歸還|借|還|一袋|一組|一個|一支|全部|[*xX×]", " ", t)
    parts = [p for p in re.split(r"[\s、,，+＋及和;；()（）]+", t) if 2 <= len(p) <= 8]
    return parts[:3]


SHOTS = Path(__file__).resolve().parent.parent / "loans" / "shots"


def crop_shot(rec, rid):
    """把這則留言的「名字列＋內文＋日期列」切成一張小圖（不含頭像與照片，避免孩子的臉上公開頁）。成功回傳檔名。"""
    import numpy as np
    from PIL import Image
    sys.path.insert(0, r"D:\VSCode\line-desktop-control\src")
    from line_notes_copy_bands import find_lines
    cap = rec.get("capture")
    if not cap or not Path(cap).exists():
        return None
    out = SHOTS / f"{rid}.webp"
    if out.exists():
        return out.name
    im = Image.open(cap).convert("RGB")
    g = np.asarray(im.convert("L")).astype(int)
    lines = [l for l in find_lines(cap) if l.top > 101 and l.bottom < 574 and l.x0 <= 58]
    cur = None
    for ln in lines:
        if ln.kind == "gray" and ln.x1 > 200:
            continue
        if ln.kind == "text" and ln.x1 >= 276 and ln.x0 <= 56:
            cur = {"name": ln, "lines": []}
            continue
        if cur is None:
            continue
        if ln.kind == "gray":
            cur["date"] = ln
            sub = g[ln.top - 1:ln.bottom + 2, 8:200] < 200
            cols, rows = np.where(sub.any(axis=0))[0], np.where(sub.any(axis=1))[0]
            import hashlib
            dh = hashlib.sha1(np.packbits(sub[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]).tobytes() + bytes(sub[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1].shape)).hexdigest()[:10] if len(cols) and len(rows) else ""
            if "c" + hashlib.sha1(f"{dh}|{rec['text']}|{rec.get('titleRaw') or ''}".encode("utf-8")).hexdigest()[:15] == rec["id"]:
                pieces = [im.crop((50, cur["name"].top - 3, 272, cur["name"].bottom + 3))]
                body = [l for l in cur["lines"] if not (l.kind == "text" and l.x1 <= 115 and l.x0 <= 52 and l.bottom - l.top >= 12)]
                if body:
                    pieces.append(im.crop((12, body[0].top - 3, 306, body[-1].bottom + 3)))
                pieces.append(im.crop((12, ln.top - 3, 175, ln.bottom + 3)))
                w = max(p.width for p in pieces)
                h = sum(p.height for p in pieces) + 4 * (len(pieces) - 1)
                sheet = Image.new("RGB", (w, h), "white")
                y = 0
                for pc in pieces:
                    sheet.paste(pc, (0, y)); y += pc.height + 4
                sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.LANCZOS)
                SHOTS.mkdir(parents=True, exist_ok=True)
                sheet.save(out, "WEBP", quality=60, method=6)
                return out.name
            cur = None
            continue
        cur["lines"].append(ln)
    return None


def main():
    dry = "--dry-run" in sys.argv
    sources = SOURCES
    if "--source" in sys.argv or "--start" in sys.argv:
        try:
            src = Path(sys.argv[sys.argv.index("--source") + 1])
            start = date.fromisoformat(sys.argv[sys.argv.index("--start") + 1])
        except (ValueError, IndexError):
            sys.exit("--source 與 --start YYYY-MM-DD 要一起給")
        if not src.is_file():
            sys.exit(f"找不到來源檔：{src}")
        sources = [(src, start)]
    names = equipment_names()
    seen, pub, priv = set(), {}, {}
    work = []
    for path, start in sources:
        if path.exists():
            work += [(r, start) for r in json.loads(path.read_text(encoding="utf-8"))["records"]]
    ref = None
    last_start = None
    for r, start in work:
        if start != last_start:
            ref, last_start = start, start      # 換檔：重設年份推算的起點
        if r["kind"] != "comment" or not r["text"].strip():
            continue
        md, tm = ocr_post(r["published"])
        post = nearest(md[0], md[1], ref) if md else None
        if post and abs((post - ref).days) <= 120:
            ref = post
        else:
            post = None
        pref = post or ref
        text = r["text"].strip()
        m = TXT_DATE.search(text)
        d = loan_date(int(m.group(1)), int(m.group(2)), pref) if m else pref
        if not d:
            continue
        # 文字日期和貼文日期差超過半年，多半是誤讀，改用貼文日期
        if abs((d - pref).days) > 120:
            d = pref
        eq = [n for n in names if n in text]
        eq = [n for n in eq if not any(n != o and n in o for o in eq)]
        a, b = RET.search(text), BOR.search(text)
        kind = None if not (a or b) else "return" if (a and not b) or (a and b and a.start() < b.start()) else "borrow"
        if not kind:
            kind, eq = "other", []        # 不是借還的留言：照樣收進去，頁面放在「其他留言」專區
        elif not eq:
            eq = guess_equipment(text, who_guess(text))
            if not eq:
                kind, eq = "other", []
        qty, unit = qty_of(text)
        key = (d.isoformat(), re.sub(r"\s", "", str(eq)), qty, kind) + ((text,) if kind == "other" else ())
        if key in seen:
            continue
        seen.add(key)
        who = who_guess(text)
        rid = "k" + hashlib.sha1("|".join(map(str, key)).encode()).hexdigest()[:15]
        base = {"date": key[0], "time": tm, "who": who, "equipment": eq, "kind": kind, "text": text}
        if not dry:
            shot = crop_shot(r, rid)
            if shot:
                base["img"] = shot
        if qty:
            base.update(qty=qty, unit=unit)
        pub[rid] = base
        priv[rid] = {**base, "at": f"{key[0]}T{tm}", "photo": False, "screenshot": r.get("capture"), "source": "note-copy", "postedText": r["published"]}
    print(f"可匯入 {len(pub)} 筆（含數量 {sum(1 for v in pub.values() if 'qty' in v)}）")
    ds = sorted(v["date"] for v in pub.values())
    print("日期範圍", ds[0], ds[-1])
    if dry:
        for v in list(pub.values())[:8]:
            print(v)
        return
    with tempfile.TemporaryDirectory() as t:
        for name, dd, path in (("pub", pub, "/smartfunTest/equipmentLoans/records"), ("priv", priv, "/smartfunPrivate/equipmentLoans/records")):
            f = Path(t) / f"{name}.json"
            f.write_text(json.dumps(dd, ensure_ascii=False), encoding="utf-8")
            fb("database:update", path, str(f), "--force")
        u = Path(t) / "u.json"
        u.write_text(str(int(time.time() * 1000)), encoding="utf-8")
        for path in ("/smartfunTest/equipmentLoans/updatedAt", "/smartfunPrivate/equipmentLoans/updatedAt"):
            fb("database:set", path, str(u), "--force")
    print("已寫入公開版與私有版")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
