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


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("通過", name)
    print("全部通過")
