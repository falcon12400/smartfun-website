"""三關 12 點驗圖與最多 3 次自動重試／回報的單元測試。
執行：py -3 _tools/test_qa_gates.py
"""
import json
import sys
import tempfile
import types
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qa_gates as Q
import redo


def mk_img(folder: Path, name: str) -> Path:
    p = folder / name
    Image.new("RGB", (32, 24), "white").save(p)
    return p


def test_parse_gate_verdict():
    assert Q.parse_gate_verdict('{"ok": true, "reason": "全部正常"}') == (True, "全部正常")
    assert Q.parse_gate_verdict('```json\n{"ok": false, "reason": "形狀變方柱"}\n```') == (False, "形狀變方柱")
    assert Q.parse_gate_verdict('思考中...\n{"ok": false, "reason": "拱片變細"}') == (False, "拱片變細")
    assert Q.parse_gate_verdict("完全沒有 JSON") is None


def test_early_exit_on_gate1_and_gate2():
    d = Path(tempfile.mkdtemp())
    orig, cand, prod, logo = mk_img(d, "orig.jpg"), mk_img(d, "new.jpg"), mk_img(d, "prod.png"), mk_img(d, "logo.png")

    calls = []
    def ask_g1_fail(who, prompt, imgs, folder, codex):
        calls.append((who, len(imgs), prompt[:30]))
        return '{"ok": false, "reason": "第1點：三明治變平頂長方體"}'

    res1 = Q.check_three_gates(d, orig, cand, title="散點跨步", aid="p03-17", product=prod, logo=logo,
                               ask_fn=ask_g1_fail, judges=["agy"])
    assert not res1["ok"] and res1["failed_gate"] == 1 and len(calls) == 1
    assert calls[0][1] == 3, "第1關應附原照＋商品照＋新圖共 3 張"
    assert "第1關【器材本體】未過" in res1["reason"]

    calls.clear()
    def ask_g2_fail(who, prompt, imgs, folder, codex):
        calls.append(len(imgs))
        if len(calls) == 1:
            return '{"ok": true, "reason": "器材正確"}'
        return '{"ok": false, "reason": "第2點：地板消失點歪斜"}'

    res2 = Q.check_three_gates(d, orig, cand, title="散點跨步", aid="p03-17", product=prod, logo=logo,
                               ask_fn=ask_g2_fail, judges=["agy"])
    assert not res2["ok"] and res2["failed_gate"] == 2 and calls == [3, 2], "第2關失敗應早退，不跑第3關"

    calls.clear()
    def ask_all_pass(who, prompt, imgs, folder, codex):
        calls.append(len(imgs))
        return '{"ok": true, "reason": "OK"}'

    res3 = Q.check_three_gates(d, orig, cand, title="散點跨步", aid="p03-17", product=prod, logo=logo,
                               ask_fn=ask_all_pass, judges=["agy"])
    assert res3["ok"] and res3["failed_gate"] is None and calls == [3, 2, 3], "三關全跑：3張→2張→3張"


def test_run_with_gates_passes_on_attempt_3():
    d = Path(tempfile.mkdtemp())
    orig = mk_img(d, "orig.jpg")
    seen_feedback = []
    notified = []

    def gen(attempt, feedback):
        seen_feedback.append((attempt, feedback))
        return mk_img(d, f"try_{attempt}.jpg"), "ok"

    def check(img):
        if "try_1" in img.name:
            return {"ok": False, "failed_gate": 1, "failed_name": "器材本體", "reason": "第1關【器材本體】未過：形狀錯", "who": "agy", "gates": []}
        if "try_2" in img.name:
            return {"ok": False, "failed_gate": 2, "failed_name": "攝影機姿態與地板背景", "reason": "第2關【攝影機姿態與地板背景】未過：地板角度歪", "who": "agy", "gates": []}
        return {"ok": True, "failed_gate": None, "failed_name": "", "reason": "三關全數通過", "who": "agy", "gates": []}

    out = Q.run_with_gates(d, "p03-17_v08", "散點三明治跨步", orig, gen, check_fn=check,
                           notify_fn=lambda *a: notified.append(a), max_attempts=3)
    assert out["status"] == "passed" and out["attempts"] == 3 and out["image"].name == "try_3.jpg"
    assert not notified, "第3次通過不應回報失敗"
    assert "形狀錯" in seen_feedback[1][1] and "地板角度歪" in seen_feedback[2][1]


def test_run_with_gates_escalates_after_3_failures():
    d = Path(tempfile.mkdtemp())
    orig = mk_img(d, "orig.jpg")
    notified = []

    def gen(attempt, feedback):
        return mk_img(d, f"bad_{attempt}.jpg"), "ok"

    def check(img):
        return {"ok": False, "failed_gate": 1, "failed_name": "器材本體", "reason": f"第1關未過({img.name})", "who": "agy", "gates": []}

    out = Q.run_with_gates(d, "rock-07_v05", "鑽山洞", orig, gen, check_fn=check,
                           notify_fn=lambda k, t, h, r: notified.append((k, t, len(h), Path(r).exists())), max_attempts=3)
    assert out["status"] == "escalated" and out["image"] is None and out["attempts"] == 3
    assert len(notified) == 1 and notified[0][0] == "rock-07_v05" and notified[0][2] == 3 and notified[0][3] is True


def test_run_with_gates_wait_does_not_escalate():
    d = Path(tempfile.mkdtemp())
    orig = mk_img(d, "orig.jpg")
    notified = []

    def gen(attempt, feedback):
        return (mk_img(d, "a1.jpg"), "ok") if attempt == 1 else (None, "wait")

    out = Q.run_with_gates(d, "p17-11_v04", "高架橋", orig, gen,
                           check_fn=lambda img: {"ok": False, "failed_gate": 3, "reason": "Logo糊", "who": "agy", "gates": []},
                           notify_fn=lambda *a: notified.append(a), max_attempts=3)
    assert out["status"] == "wait" and not notified


def test_redo_make_images_3_attempts_and_escalation():
    d = Path(tempfile.mkdtemp())
    old_art, old_masked, old_judge, old_notify, old_codex = redo.ART, redo.MASKED, redo.judge, redo.notify_qa_escalated, redo.codex_exe
    try:
        redo.ART, redo.MASKED = d, d / "_遮臉參考"
        redo.MASKED.mkdir()
        mk_img(redo.MASKED, "b1.jpg")
        redo.codex_exe = lambda: "codex"
        draw_calls = []

        class StubEng:
            name = "gemini"
            def run(self, item, imgs, prompt):
                draw_calls.append(item["note"])
                return mk_img(d, f"gen_{len(draw_calls)}.jpg"), "ok"

        # Case 1: fails twice, passes on 3rd attempt
        verdicts = [(False, "第1關未過：形狀錯", "agy"), (False, "第2關未過：地板歪", "agy"), (True, "三關全過", "agy")]
        redo.judge = lambda *a, **k: verdicts.pop(0)
        escalated = []
        redo.notify_qa_escalated = lambda it, h, r: escalated.append((it["key"], len(h), Path(r).exists()))
        it = {"aid": "p03-17", "fid": None, "key": "p03-17_v00", "base": "b1", "note": "", "title": "測試", "opts": {}, "flow": "A", "version": 0}
        a = types.SimpleNamespace(source=None, flow="A", single=True, no_judge=False)
        made, outcome = redo.make_images(it, StubEng(), a, None)
        assert outcome == "ok" and len(made) == 1 and len(draw_calls) == 3 and not escalated

        # Case 2: fails all 3 attempts -> does NOT publish, records escalation and notifies user
        draw_calls.clear()
        redo.judge = lambda *a, **k: (False, "第1關未過：一直錯", "agy")
        made2, outcome2 = redo.make_images(it, StubEng(), a, None)
        assert outcome2 == "escalated" and made2 == [] and len(draw_calls) == 3
        assert len(escalated) == 1 and escalated[0][1] == 3 and escalated[0][2] is True
        assert redo._load_qa_escalated().get("p03-17_v00"), "應記錄於 _qa_escalated.json 避免排程無限重試"
    finally:
        redo.ART, redo.MASKED, redo.judge, redo.notify_qa_escalated, redo.codex_exe = old_art, old_masked, old_judge, old_notify, old_codex


def test_check_three_gates_no_orig_mode():
    d = Path(tempfile.mkdtemp())
    cand, prod, logo = mk_img(d, "site.jpg"), mk_img(d, "prod.png"), mk_img(d, "logo.png")
    calls = []

    def ask_all_pass(who, prompt, imgs, folder, codex):
        calls.append((len(imgs), "本圖無原照" in prompt))
        return '{"ok": true, "reason": "正常"}'

    res = Q.check_three_gates(d, None, cand, title="單腳跨步", aid="p01-01", product=prod, logo=logo,
                              ask_fn=ask_all_pass, judges=["agy"])
    assert res["ok"] and res["has_orig"] is False and res["skipped"] is False
    assert calls == [(2, True), (1, True), (2, True)], f"無原照三關應附 2→1→2 張並帶無原照提示，實際：{calls}"


def test_audit_site_qa_collect_and_resume():
    import audit_site_qa as A

    d = Path(tempfile.mkdtemp())
    drive_root = d / "drive"
    (drive_root / "eq1").mkdir(parents=True)
    img1 = mk_img(drive_root / "eq1", "LINE_ALBUM_a_261201_1_v01.jpg")
    assets_photos = d / "photos"
    (assets_photos / "p01").mkdir(parents=True)
    img2 = mk_img(assets_photos / "p01", "real-1.jpg")
    mask_dir = d / "masks"
    mask_dir.mkdir()
    mask1 = mk_img(mask_dir, "LINE_ALBUM_a_261201_1.jpg")

    db = {
        "equipment": {
            "p01": {"name": "U型槓片", "order": 1},
            "p29": {"name": "磁力棒", "order": 99, "draft": True},
        },
        "activities": {
            "p01-01": {
                "equipmentId": "p01", "name": "公開關", "order": 0, "active": True,
                "photos": [
                    "https://drive.google.com/thumbnail?id=FID1&sz=w1600",
                    "p01/real-1.jpg",
                    "https://drive.google.com/thumbnail?id=FID_HIDE&sz=w1600",
                ],
            },
            "p01-02": {
                "equipmentId": "p01", "name": "草稿關", "order": 1, "active": True, "draft": True,
                "photos": ["p01/real-1.jpg"],
            },
            "p29-01": {
                "equipmentId": "p29", "name": "草稿器材關", "order": 0, "active": True,
                "photos": ["p01/real-1.jpg"],
            },
        },
        "photoMarks": {"FID_HIDE": "hide"},
        "photoStatus": {},
        "photoNotes": {},
    }
    files = {"FID1": (Path("eq1"), img1.name)}
    masks = A.build_mask_index(mask_dir)
    items = A.collect_site_photos(db, files, masks, drive_root=drive_root, assets_photos=assets_photos)
    assert len(items) == 2, f"應只收 2 張公開未隱藏照，實際 {len(items)}"
    assert items[0]["has_orig"] is True and Path(items[0]["orig_path"]) == mask1
    assert items[1]["has_orig"] is False and Path(items[1]["image_path"]) == img2

    # Test checkpoint resume ignores skipped entries & writes report
    jsonl = d / "results.jsonl"
    jsonl.write_text(
        json.dumps({**items[0], "ok": True, "skipped": False, "failed_gate": None, "reason": "三關全數通過"}, ensure_ascii=False) + "\n" +
        json.dumps({**items[1], "ok": True, "skipped": True, "failed_gate": None, "reason": "無可用驗圖對話"}, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    done = A.load_completed(jsonl)
    assert items[0]["key"] in done and items[1]["key"] not in done, "skipped 不應算已完成"

    done[items[1]["key"]] = {**items[1], "ok": False, "skipped": False, "failed_gate": 1, "failed_name": "器材本體", "reason": "第1關【器材本體】未過：形狀不對"}
    rmd, fjs = A.write_reports(d, items, done, "unit-test", 0.0)
    assert "不合格 **1** 張" in rmd.read_text(encoding="utf-8")
    assert len(json.loads(fjs.read_text(encoding="utf-8"))) == 1


def test_redo_photo_candidate_todo_publish_and_renotify():
    d = Path(tempfile.mkdtemp())
    old_notify = redo.REDO_NOTIFY
    old_db, old_files, old_fb, old_sub = redo.database, redo.drive_files, redo.firebase, redo.subprocess
    try:
        redo.REDO_NOTIFY = d / "_redo_notified.json"
        folder = d / "聰明三明治"
        folder.mkdir()
        rel_key = redo.site_key("p01/real-3-balance.jpg")
        drive_id = "1ABCDEFGHIJKLMNOPQRSTUVWX"
        drive_id_cand = "1ZZZZZZZZZZZZZZZZZZZZZZZZ"
        new_id = "1NEWCANDIDATEID1234567890"

        db = {
            "equipment": {"p01": {"name": "U型槓片"}, "p03": {"name": "聰明三明治"}},
            "activities": {
                "p03-01": {
                    "equipmentId": "p03", "name": "跨步", "driveFolder": "聰明三明治",
                    "photos": [
                        f"https://drive.google.com/thumbnail?id={drive_id}&sz=w1600",
                        f"https://drive.google.com/thumbnail?id={drive_id_cand}&sz=w1600",
                    ],
                },
                "p01-01": {
                    "equipmentId": "p01", "name": "平衡木", "driveFolder": "U型槓片",
                    "photos": ["p01/real-3-balance.jpg"],
                },
            },
            "photoStatus": {drive_id: "redo", drive_id_cand: "redo", rel_key: "redo"},
            "photoCandidate": {drive_id_cand: {"new": "1EXISTINGCANDIDATE1234567", "aid": "p03-01", "by": "agy", "at": 1}},
            "photoNotes": {drive_id: "修形狀", rel_key: "修舊圖"},
            "photoRedo": {},
        }
        files = {
            drive_id: (folder, "LINE_ALBUM_三明治_261201_1_v01_codex.jpg"),
            drive_id_cand: (folder, "LINE_ALBUM_三明治_261201_2_v01_codex.jpg"),
        }

        items = redo.todo(db, files, set())
        fids = {it["fid"] for it in items}
        assert drive_id in fids, "未有候選的 redo Drive 圖應進入待辦"
        assert rel_key in fids, "標了 redo 的相對路徑舊圖（x_...）應進入待辦"
        assert drive_id_cand not in fids, "已有 photoCandidate 的照片應跳過"

        # First notify_redo -> notifies both; second call -> deduped
        sent = []
        r1 = redo.notify_redo(items, send=sent.append, now=100)
        assert len(r1) == 2 and len(sent) == 1
        r2 = redo.notify_redo(items, send=sent.append, now=101)
        assert r2 == [] and len(sent) == 1

        # Simulate _publish writing ONLY photoCandidate (NOT modifying photos) and clearing _redo_notified.json
        target_item = next(it for it in items if it["fid"] == drive_id)
        target_item["by"] = "agy"
        target_item["qa"] = {"pass": True, "summary": "三關全過"}
        captured_updates = []
        state_after = json.loads(json.dumps(db))

        def fake_firebase(*args):
            # database:update /smartfunTest <json_file> --force
            upd = json.loads(Path(args[2]).read_text(encoding="utf-8"))
            captured_updates.append(upd)
            for k, v in upd.items():
                if k.startswith("photoCandidate/"):
                    state_after.setdefault("photoCandidate", {})[k.split("/", 1)[1]] = v

        class FakeSub:
            @staticmethod
            def run(*a, **k):
                return types.SimpleNamespace(returncode=0)

        db_calls = [0]
        def fake_db():
            db_calls[0] += 1
            return db if db_calls[0] == 1 else state_after

        redo.database = fake_db
        redo.drive_files = lambda: {**files, new_id: (folder, "LINE_ALBUM_三明治_261201_1_v02_agy.jpg")}
        redo.firebase = fake_firebase
        redo.subprocess = FakeSub

        written = redo._publish([(target_item, "LINE_ALBUM_三明治_261201_1_v02_agy.jpg")])
        assert len(written) == 1
        assert len(captured_updates) == 1
        upd = captured_updates[0]
        assert list(upd.keys()) == [f"photoCandidate/{drive_id}"], f"應只寫 photoCandidate，不可改 photos：{upd.keys()}"
        assert upd[f"photoCandidate/{drive_id}"]["new"] == new_id
        assert upd[f"photoCandidate/{drive_id}"]["by"] == "agy"
        assert upd[f"photoCandidate/{drive_id}"]["qa"]["pass"] is True

        # Now simulate user pressing 「再重繪」with the EXACT same note -> must re-notify!
        r3 = redo.notify_redo([target_item], send=sent.append, now=200)
        assert r3 == [target_item["key"]] and len(sent) == 2, "送出候選後若再按再重繪，即使同留言也必須重新通知"
    finally:
        redo.REDO_NOTIFY = old_notify
        redo.database, redo.drive_files, redo.firebase, redo.subprocess = old_db, old_files, old_fb, old_sub


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("通過", name)
    print("全部通過")
