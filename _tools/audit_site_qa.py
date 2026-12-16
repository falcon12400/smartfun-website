"""全站公開照片三關 12 點 QA 純體檢腳本（只檢不改圖，支援斷點續跑與報告輸出）。

用法：
  # 全站 295 張公開照片純體檢（2 路平行、斷點續跑）
  py -3 _tools/audit_site_qa.py --run site-20261216 --workers 2

  # 小範圍試跑（指定器材或上限）
  py -3 _tools/audit_site_qa.py --run smoke --limit 2 --workers 1
  py -3 _tools/audit_site_qa.py --run p03-check --eq p03 --workers 2

輸出位置（不進公開 git repo）：
  D:\\Document\\聰明動\\網頁\\AI重繪\\_qa_audit\\<run>\\
    - results.jsonl   逐張斷點紀錄（可中斷續跑）
    - report.md       按器材與失敗關卡整理的體檢報告
    - failed.json     不合格清單（供使用者挑選後續重繪）

隱私保護：
  - 原照對照僅讀取 AI重繪/_遮臉參考/ 內的遮臉版，絕不送出原始未遮臉照片。
  - 無遮臉原照的照片自動以「官方商品照＋規格書＋原版 Logo」模式執行三關檢查。
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engines
import qa_gates
import redo

ROOT = Path(__file__).resolve().parent.parent
ART = Path("D:/Document/聰明動/網頁/AI重繪")
AUDIT_ROOT = ART / "_qa_audit"
MASK_DIR = ART / "_遮臉參考"
ASSETS_PHOTOS = ROOT / "assets" / "photos"
FB_PUBLIC_URL = "https://smartfunyearendparty-default-rtdb.firebaseio.com/smartfunTest.json"
SITE_ITEM_URL = "https://falcon12400.github.io/smartfun-website/g/item.html?id="


def fetch_database() -> dict:
    """優先讀公開 Firebase RTDB REST（快、無 Node 警告），失敗時退回 redo.database()。"""
    try:
        with urllib.request.urlopen(FB_PUBLIC_URL, timeout=20) as r:
            data = json.loads(r.read().decode("utf-8"))
            if isinstance(data, dict) and data.get("activities"):
                return data
    except Exception:
        pass
    return redo.database()


def build_mask_index(mask_dir: Path = MASK_DIR) -> dict[str, Path]:
    if not mask_dir.is_dir():
        return {}
    return {p.stem: p for p in mask_dir.iterdir() if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}}


def drive_id_of(url: str) -> str:
    m = re.search(r"id=([^&]+)", str(url or ""))
    return m.group(1) if m else ""


def collect_site_photos(
    db: dict,
    files: dict,
    masks: dict[str, Path],
    eq_filter: set[str] | None = None,
    aid_filter: set[str] | None = None,
    include_drafts: bool = False,
    drive_root: Path = redo.DRIVE,
    assets_photos: Path = ASSETS_PHOTOS,
) -> list[dict]:
    """整理網站上待體檢照片清單，按器材順序 → 關卡順序 → 照片序號排列。"""
    eqs = db.get("equipment") or {}
    acts = db.get("activities") or {}
    pm = db.get("photoMarks") or {}
    ps = db.get("photoStatus") or {}
    pn = db.get("photoNotes") or {}

    rows = []
    for aid, act in acts.items():
        if not act or act.get("active") is False:
            continue
        eid = act.get("equipmentId") or qa_gates.equipment_id_of(aid)
        if eq_filter and eid not in eq_filter:
            continue
        if aid_filter and aid not in aid_filter:
            continue
        eq = eqs.get(eid) or {}
        is_draft = bool(act.get("draft")) or bool(eq.get("draft"))
        if is_draft and not include_drafts:
            continue

        eq_order = eq.get("order", 9999)
        act_order = act.get("order", 9999)
        for idx, url in enumerate(act.get("photos") or []):
            fid = drive_id_of(url)
            skey = fid or redo.site_key(url)
            if pm.get(skey) == "hide":
                continue
            image_path: Path | None = None
            drive_name = ""
            ref_path: Path | None = None
            if fid:
                info = files.get(fid)
                if info:
                    folder, drive_name = info
                    cand = drive_root / folder / drive_name
                    if cand.is_file():
                        image_path = cand
                    base = redo.base_of(drive_name)
                    if base in masks:
                        ref_path = masks[base]
            else:
                cand = assets_photos / str(url)
                if cand.is_file():
                    image_path = cand
                drive_name = str(url)

            note_raw = pn.get(skey)
            note = redo.note_text(note_raw) if note_raw else ""

            rows.append({
                "sort_key": (eq_order, eid, act_order, aid, idx),
                "key": f"{aid}#{idx}:{skey}",
                "skey": skey,
                "fid": fid,
                "eid": eid,
                "eq_name": eq.get("name") or eid,
                "aid": aid,
                "act_name": act.get("name") or aid,
                "photo_idx": idx,
                "photo_num": idx + 1,
                "url": str(url),
                "drive_name": drive_name,
                "image_path": str(image_path) if image_path else "",
                "orig_path": str(ref_path) if ref_path else "",
                "has_orig": bool(ref_path),
                "status": ps.get(skey, "done"),
                "note": note,
                "draft": is_draft,
            })

    rows.sort(key=lambda r: r["sort_key"])
    for r in rows:
        r.pop("sort_key", None)
    return rows


def load_completed(jsonl_path: Path) -> dict[str, dict]:
    """讀取已完成且未略過的檢查紀錄（支援斷點續跑）。"""
    done: dict[str, dict] = {}
    if not jsonl_path.is_file():
        return done
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if rec.get("key") and not rec.get("skipped") and not rec.get("error"):
            done[rec["key"]] = rec
    return done


def write_reports(out_dir: Path, items: list[dict], done_map: dict[str, dict], run_name: str, started_at: float) -> tuple[Path, Path]:
    """輸出 report.md 與 failed.json。"""
    total = len(items)
    ordered = [done_map[it["key"]] for it in items if it["key"] in done_map]
    checked = len(ordered)
    passed = [r for r in ordered if r.get("ok")]
    failed = [r for r in ordered if not r.get("ok")]
    with_orig = [r for r in ordered if r.get("has_orig")]
    no_orig = [r for r in ordered if not r.get("has_orig")]

    gate_counts = {1: 0, 2: 0, 3: 0}
    for r in failed:
        fg = r.get("failed_gate")
        if fg in gate_counts:
            gate_counts[fg] += 1

    # Per-equipment stats
    eq_stats: dict[str, dict] = {}
    for it in items:
        eid = it["eid"]
        st = eq_stats.setdefault(eid, {"eid": eid, "eq_name": it["eq_name"], "total": 0, "checked": 0, "ok": 0, "fail": 0})
        st["total"] += 1
        rec = done_map.get(it["key"])
        if rec:
            st["checked"] += 1
            if rec.get("ok"):
                st["ok"] += 1
            else:
                st["fail"] += 1

    elapsed_min = (time.time() - started_at) / 60.0
    pass_rate = (len(passed) / checked * 100.0) if checked else 0.0

    lines = [
        f"# 聰明動教具網站・全站三關 QA 體檢報告（{run_name}）",
        "",
        f"- 更新時間：{time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"- 本次執行耗時：{elapsed_min:.1f} 分鐘",
        f"- 進度：**{checked} / {total}** 張（通過 **{len(passed)}** 張／{pass_rate:.1f}%，不合格 **{len(failed)}** 張）",
        f"- 比對模式：有遮臉原照 **{len(with_orig)}** 張、無原照（商品照＋規格書）**{len(no_orig)}** 張",
        f"- 不合格關卡分佈：第 1 關器材本體 **{gate_counts[1]}** 張｜第 2 關攝影機與背景 **{gate_counts[2]}** 張｜第 3 關人物互動與 Logo **{gate_counts[3]}** 張",
        "",
        "## 各器材體檢統計",
        "",
        "| 器材 | 已掃／總數 | 通過 | 不合格 | 正式頁 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for st in eq_stats.values():
        lines.append(
            f"| {st['eid']} {st['eq_name']} | {st['checked']}/{st['total']} | {st['ok']} | **{st['fail']}** | [開啟]({SITE_ITEM_URL}{st['eid']}) |"
        )

    lines.extend(["", "## 不合格清單（按器材分組）", ""])
    if not failed:
        lines.append("目前沒有不合格照片。")
    else:
        by_eq: dict[str, list[dict]] = {}
        for r in failed:
            by_eq.setdefault(r["eid"], []).append(r)
        for eid, flist in by_eq.items():
            eq_name = flist[0].get("eq_name", eid)
            lines.append(f"### {eid} {eq_name}（{len(flist)} 張不合格）— [正式頁]({SITE_ITEM_URL}{eid})")
            lines.append("")
            lines.append("| 關卡 | 第幾張 | 原照 | 打掉關卡 | 原因 | 檔名 |")
            lines.append("| --- | --- | --- | --- | --- | --- |")
            for r in flist:
                orig_tag = "有" if r.get("has_orig") else "無"
                glabel = f"第{r.get('failed_gate')}關 {r.get('failed_name', '')}"
                reason = str(r.get("reason", "")).replace("|", "／").replace("\n", " ")
                # Strip duplicate prefix if already in reason
                reason = re.sub(r"^第\d關【[^】]+】未過：", "", reason)
                fname = Path(r.get("drive_name") or r.get("image_path") or r.get("skey", "")).name
                lines.append(f"| `{r['aid']}` {r['act_name']} | #{r['photo_num']} | {orig_tag} | {glabel} | {reason} | `{fname}` |")
            lines.append("")

    report_md = out_dir / "report.md"
    report_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

    failed_json = out_dir / "failed.json"
    failed_json.write_text(json.dumps(failed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report_md, failed_json


class QuotaCache:
    """快取額度查詢結果（預設 20 秒），避免多執行緒頻繁打本機平台 API。"""

    def __init__(self, ttl: float = 20.0):
        self.ttl = ttl
        self._lock = threading.Lock()
        self._at = 0.0
        self._judges: list[str] = []

    def judges(self, force: bool = False) -> list[str]:
        with self._lock:
            now = time.time()
            if force or now - self._at >= self.ttl:
                q = engines.all_quota()
                self._judges = engines.judge_order(q) if q else ["agy"]
                self._at = now
            return list(self._judges)


def audit_one(item: dict, quota_cache: QuotaCache, art: Path = ART, ask_fn=None) -> dict:
    """對單張網站照片執行三關 QA 體檢。"""
    t0 = time.time()
    img = Path(item["image_path"]) if item.get("image_path") else None
    if not img or not img.is_file():
        return {
            **item,
            "ok": False,
            "error": "image_missing",
            "skipped": True,
            "failed_gate": 0,
            "failed_name": "檔案遺失",
            "reason": f"找不到本機圖檔：{item.get('image_path') or item.get('url')}",
            "who": "",
            "gates": [],
            "elapsed_s": round(time.time() - t0, 1),
            "checked_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }

    ref = Path(item["orig_path"]) if item.get("orig_path") and Path(item["orig_path"]).is_file() else None
    judges = quota_cache.judges()
    if not judges:
        return {
            **item,
            "ok": False,
            "skipped": True,
            "quota_blocked": True,
            "failed_gate": None,
            "failed_name": "",
            "reason": "三家驗圖額度均達保護上限",
            "who": "",
            "gates": [],
            "elapsed_s": round(time.time() - t0, 1),
            "checked_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }

    # Note: Do NOT pass old historical photoNotes as requirements during pure site audit,
    # because old notes are often already-resolved past redo instructions (e.g. "請用新版紀實攝影提示詞重新繪製").
    try:
        res = qa_gates.check_three_gates(
            art=art,
            ref=ref,
            image=img,
            title=item["act_name"],
            aid=item["aid"],
            note="",
            ask_fn=ask_fn,
            judges=judges,
        )
        if res.get("skipped"):
            # Transient error across all judges: retry once after short pause
            time.sleep(8)
            judges2 = quota_cache.judges(force=True)
            if judges2:
                res = qa_gates.check_three_gates(
                    art=art,
                    ref=ref,
                    image=img,
                    title=item["act_name"],
                    aid=item["aid"],
                    note="",
                    ask_fn=ask_fn,
                    judges=judges2,
                )
    except Exception as err:
        return {
            **item,
            "ok": False,
            "skipped": True,
            "failed_gate": None,
            "failed_name": "暫時錯誤",
            "reason": f"驗圖過程暫時錯誤（{type(err).__name__}：{err}）",
            "who": "",
            "has_orig": bool(ref),
            "gates": [],
            "elapsed_s": round(time.time() - t0, 1),
            "checked_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }

    return {
        **item,
        "ok": bool(res.get("ok")),
        "skipped": bool(res.get("skipped")),
        "failed_gate": res.get("failed_gate"),
        "failed_name": res.get("failed_name", ""),
        "reason": res.get("reason", ""),
        "who": res.get("who", ""),
        "has_orig": bool(res.get("has_orig")),
        "gates": res.get("gates", []),
        "elapsed_s": round(time.time() - t0, 1),
        "checked_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }


def run_audit(
    run_name: str,
    workers: int = 2,
    eq_filter: set[str] | None = None,
    aid_filter: set[str] | None = None,
    limit: int = 0,
    include_drafts: bool = False,
    quota_wait: int = 300,
    max_quota_waits: int = 12,
    notify_owner: str = "",
) -> dict:
    started_at = time.time()
    out_dir = AUDIT_ROOT / run_name
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "results.jsonl"

    db = fetch_database()
    files = redo.drive_files()
    masks = build_mask_index()
    items = collect_site_photos(
        db=db,
        files=files,
        masks=masks,
        eq_filter=eq_filter,
        aid_filter=aid_filter,
        include_drafts=include_drafts,
    )
    if limit > 0:
        items = items[:limit]

    done_map = load_completed(jsonl_path)
    pending = [it for it in items if it["key"] not in done_map]

    with_orig_cnt = sum(1 for it in items if it["has_orig"])
    print(
        f"[audit:{run_name}] 目標 {len(items)} 張（有遮臉原照 {with_orig_cnt}／無原照 {len(items) - with_orig_cnt}），"
        f"已完成 {len(done_map)} 張，待檢 {len(pending)} 張，workers={workers}",
        flush=True,
    )

    write_lock = threading.Lock()
    quota_cache = QuotaCache(ttl=20.0)
    quota_waits = 0
    skipped_items: list[dict] = []
    processed_this_run = 0

    requeue_counts: dict[str, int] = {}

    def record_result(rec: dict, requeue_list: list[dict]) -> None:
        nonlocal processed_this_run
        with write_lock:
            if not rec.get("skipped") and not rec.get("error"):
                with jsonl_path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                done_map[rec["key"]] = rec
            elif rec.get("quota_blocked"):
                requeue_list.append({k: v for k, v in rec.items() if k in item_keys})
            else:
                # Transient skip (not missing file): allow 1 re-queue at end of run
                if rec.get("error") != "image_missing" and requeue_counts.get(rec["key"], 0) < 1:
                    requeue_counts[rec["key"]] = requeue_counts.get(rec["key"], 0) + 1
                    requeue_list.append({k: v for k, v in rec.items() if k in item_keys})
                else:
                    skipped_items.append(rec)
            processed_this_run += 1
            status_tag = "QUOTA" if rec.get("quota_blocked") else ("SKIP" if rec.get("skipped") else ("PASS" if rec["ok"] else f"FAIL-G{rec.get('failed_gate')}"))
            print(
                f"[{len(done_map)}/{len(items)}] {status_tag:7s} {rec['aid']}#{rec['photo_num']} ({rec['act_name']}) "
                f"[{'原照' if rec.get('has_orig') else '商品照'}|{rec.get('who') or '-'}|{rec.get('elapsed_s')}s] {rec.get('reason', '')[:90]}",
                flush=True,
            )
            if processed_this_run % 10 == 0:
                write_reports(out_dir, items, done_map, run_name, started_at)

    item_keys = set(items[0].keys()) if items else set()
    queue = list(pending)
    batch_size = max(workers * 4, 8)
    while queue:
        judges = quota_cache.judges(force=True)
        if not judges:
            write_reports(out_dir, items, done_map, run_name, started_at)
            quota_waits += 1
            if quota_waits > max_quota_waits:
                print(f"[audit:{run_name}] 三家驗圖額度持續達保護上限，已先存檔中止（已完成 {len(done_map)}/{len(items)}）。", flush=True)
                break
            print(f"[audit:{run_name}] 三家驗圖額度均達保護上限，暫停 {quota_wait} 秒後重試（第 {quota_waits}/{max_quota_waits} 次）…", flush=True)
            time.sleep(quota_wait)
            continue

        batch = queue[:batch_size]
        queue = queue[batch_size:]
        requeue: list[dict] = []
        if workers <= 1:
            for it in batch:
                record_result(audit_one(it, quota_cache), requeue)
        else:
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
                futs = [ex.submit(audit_one, it, quota_cache) for it in batch]
                for fut in concurrent.futures.as_completed(futs):
                    record_result(fut.result(), requeue)
        if requeue:
            queue = requeue + queue

    report_md, failed_json = write_reports(out_dir, items, done_map, run_name, started_at)
    ordered = [done_map[it["key"]] for it in items if it["key"] in done_map]
    passed_cnt = sum(1 for r in ordered if r.get("ok"))
    failed_cnt = sum(1 for r in ordered if not r.get("ok"))
    summary = {
        "run": run_name,
        "total": len(items),
        "checked": len(ordered),
        "passed": passed_cnt,
        "failed": failed_cnt,
        "skipped": len(skipped_items),
        "elapsed_min": round((time.time() - started_at) / 60.0, 1),
        "report_md": str(report_md),
        "failed_json": str(failed_json),
    }
    print(f"\n[audit:{run_name}] 完成摘要：{json.dumps(summary, ensure_ascii=False)}", flush=True)

    if notify_owner:
        msg = (
            f"📢 全站三關 QA 體檢完成（{run_name}）："
            f"已掃 {summary['checked']}/{summary['total']} 張，"
            f"通過 {summary['passed']} 張，不合格 {summary['failed']} 張"
            f"（略過 {summary['skipped']} 張），耗時 {summary['elapsed_min']} 分鐘。\n"
            f"完整報告：{report_md}"
        )
        try:
            subprocess.run(
                ["node", qa_gates.HUB_CLI, "send", notify_owner, msg[:1900], "--from", "全站三關QA體檢"],
                capture_output=True,
                timeout=60,
                check=True,
            )
        except Exception as err:
            print(f"[audit:{run_name}] 通知失敗：{err}", flush=True)

    return summary


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="聰明動教具網站・全站照片三關 12 點 QA 純體檢工具")
    ap.add_argument("--run", default="site-" + time.strftime("%Y%m%d"), help="體檢批次名稱（同名稱自動斷點續跑）")
    ap.add_argument("--workers", type=int, default=2, help="平行驗圖路數（預設 2）")
    ap.add_argument("--eq", default="", help="只掃指定器材，逗號分隔（例：p03,rock）")
    ap.add_argument("--aid", default="", help="只掃指定關卡，逗號分隔（例：p03-17,rock-04）")
    ap.add_argument("--limit", type=int, default=0, help="最多掃幾張（0＝不限）")
    ap.add_argument("--include-drafts", action="store_true", help="是否包含草稿器材／草稿關卡")
    ap.add_argument("--quota-wait", type=int, default=300, help="三家額度均滿時每次等待秒數（預設 300）")
    ap.add_argument("--max-quota-waits", type=int, default=24, help="最多等待額度次數（預設 24＝2 小時）")
    ap.add_argument("--notify", default="", help="完成時額外通知的對話 ID（選填；用 job run 啟動時平台本身會通知）")
    a = ap.parse_args()

    eq_filter = {x.strip() for x in a.eq.split(",") if x.strip()} or None
    aid_filter = {x.strip() for x in a.aid.split(",") if x.strip()} or None
    run_audit(
        run_name=a.run,
        workers=max(1, a.workers),
        eq_filter=eq_filter,
        aid_filter=aid_filter,
        limit=max(0, a.limit),
        include_drafts=a.include_drafts,
        quota_wait=max(30, a.quota_wait),
        max_quota_waits=max(0, a.max_quota_waits),
        notify_owner=a.notify.strip(),
    )


if __name__ == "__main__":
    main()
