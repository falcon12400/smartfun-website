"""多引擎平行生圖的單元測試（認領／釋放、逾時回收、跨引擎接手、冷卻後不重複畫）。
執行：py -3 _tools/test_redo_workers.py
"""
import sys, tempfile, threading, time, types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import claims as C
import redo
from PIL import Image


def tmpdir():
    return Path(tempfile.mkdtemp())


def test_claims():
    t = [1000.0]
    c = C.Claims(tmpdir(), timeout=1200, now=lambda: t[0])
    assert c.claim("a", "gemini") and c.owner("a") == "gemini"
    assert not c.claim("a", "chatgpt"), "別人持有時不能認領"
    assert c.claim("a", "gemini"), "自己持有可重複認領"
    c.release("a", "chatgpt")
    assert c.owner("a") == "gemini", "不能釋放別人的"
    c.release("a", "gemini")
    assert c.owner("a") is None and c.claim("a", "chatgpt")
    t[0] += 1199
    assert not c.claim("a", "agy"), "20 分鐘內仍有效"
    assert c.refresh("a", "chatgpt")
    t[0] += 1199
    assert not c.claim("a", "agy"), "refresh 後重新計時"
    t[0] += 2
    assert c.claim("a", "agy") and c.owner("a") == "agy", "逾時回收後別人可接手"
    assert not c.refresh("a", "chatgpt")


def test_lock_exclusive_and_stale():
    d = tmpdir()
    lock, hits, order = d / "x.lock", [], []

    def work(n):
        with C.file_lock(lock, timeout=30):
            order.append(("in", n))
            time.sleep(0.05)
            order.append(("out", n))

    ts = [threading.Thread(target=work, args=(i,)) for i in range(5)]
    [x.start() for x in ts]
    [x.join() for x in ts]
    for i in range(0, len(order), 2):
        assert order[i][0] == "in" and order[i + 1] == ("out", order[i][1]), order   # 進出成對＝沒有交錯
    lock.write_text("dead")                                   # 死程序留下的鎖
    import os
    old = time.time() - 9999
    os.utime(lock, (old, old))
    with C.file_lock(lock, timeout=1, stale=600):
        pass


class FakeEngine(redo.Engine):
    """step 依劇本回傳。script：每次呼叫的結果 ok｜wait｜failed。"""

    def __init__(self, name, script, down=()):
        self.name, self.script, self.calls, self.down = name, list(script), [], list(down)

    def unavailable(self, sig=""):
        return self.down.pop(0) if self.down else ""

    def step(self, item, images_in, prompt):
        out = self.script.pop(0) if self.script else "ok"
        self.calls.append((item["key"], [Path(i).name for i in images_in]))
        if out != "ok":
            return None, out
        p = redo.ART / f"{self.name}-{len(self.calls)}.jpg"
        Image.new("RGB", (8, 8), "white").save(p)
        return p, "ok"


def setup(keys):
    art = tmpdir()
    redo.ART, redo.MASKED = art, art / "_遮臉參考"
    redo.MASKED.mkdir()
    items = []
    for k in keys:
        (redo.MASKED / f"{k}.jpg").write_bytes(b"x")
        items.append({"aid": k, "fid": None, "key": k + "_v01", "base": k, "note": "", "title": k, "opts": {}, "flow": "A", "current": None})
    state = {"items": items, "published": [], "slept": 0}
    redo.todo = lambda db, files, only: [dict(i) for i in state["items"]]
    redo.database = lambda: {}
    redo.drive_files = lambda: {}
    redo.judge = lambda *a: (True, "", "")
    redo.codex_exe = lambda: "codex"

    def upload(item, image, tag="codex"):
        return f"{item['key']}-{tag}.jpg"

    def publish(done):
        for item, name in done:                                # 畫好換上後，這張就不在待辦了
            state["items"] = [i for i in state["items"] if i["key"] != item["key"]]
            state["published"].append((item["key"], name))
        return [d for d, _ in done]
    redo.upload, redo.publish = upload, publish
    redo.STATUS_PUSH = lambda *a, **k: False
    redo.SLEEP = lambda s: (state.__setitem__("slept", state["slept"] + 1), time.sleep(0.2))
    return art, state


def args(**kw):
    base = dict(only=[], source=None, flow=None, single=False, no_judge=False, ignore_quota=False, list=False, max=0, lifetime=3600, poll=1)
    return types.SimpleNamespace(**{**base, **kw})


def run(name, engine, a=None):
    redo.make_engine = lambda n, guard=True: engine
    redo.run_worker(name, a or args())


def test_cooldown_then_other_engine_takes_over():
    art, state = setup(["p1", "p2"])
    a_eng = FakeEngine("gemini", [], down=["Gemini 冷卻中"] * 99)    # gemini 一直在冷卻
    b_eng = FakeEngine("chatgpt", [])
    run("chatgpt", b_eng)
    assert [k for k, _ in state["published"]] == ["p1_v01", "p2_v01"]
    assert not C.Claims(art).all(), "畫完都釋放了"
    run("gemini", a_eng, args(lifetime=0))                       # 冷卻中的引擎什麼都不畫
    assert a_eng.calls == []


def test_release_on_wait_and_resume_from_stage_cache():
    art, state = setup(["p1"])
    a_eng = FakeEngine("gemini", ["ok", "wait"])               # 第 1 步畫好、第 2 步被擋（額度用完）
    b_eng = FakeEngine("chatgpt", [])
    # gemini 擋住後引擎進冷卻；worker 釋放這張並因為沒有別的可畫而休息，用 lifetime 讓它結束
    t = [0]
    real = time.time
    a_eng.down = ["", ""] + ["Gemini 冷卻中"] * 99                # 認領時可用，被擋之後冷卻
    run("gemini", a_eng, args(lifetime=1))
    assert a_eng.calls[0][0] == "p1_v01" and len(a_eng.calls) == 2
    assert C.Claims(art).owner("p1_v01") is None, "被擋後立刻釋放"
    assert state["published"] == []
    run("chatgpt", b_eng)                                      # 別的引擎接手：自己從第 1 步做起（各模型跑自己的兩步）
    assert len(b_eng.calls) == 2 and "_A1_chatgpt" in b_eng.calls[1][1][0], b_eng.calls
    assert [k for k, _ in state["published"]] == ["p1_v01"]


def test_claimed_by_other_is_skipped_and_no_duplicate_after_recover():
    art, state = setup(["p1", "p2"])
    C.Claims(art).claim("p1_v01", "chatgpt")                   # chatgpt 正在畫 p1
    a_eng = FakeEngine("gemini", [])
    run("gemini", a_eng, args(lifetime=1))
    assert {k for k, _ in a_eng.calls} == {"p2_v01"}, "只畫沒被認領的"
    # chatgpt 畫完 p1（別家完成）；冷卻剛結束的 gemini 重讀待辦，不會再畫 p1
    state["items"] = [i for i in state["items"] if i["key"] != "p1_v01"]
    C.Claims(art).release("p1_v01", "chatgpt")
    b_eng = FakeEngine("agy", [])
    run("agy", b_eng)
    assert b_eng.calls == [], "已完成的不重複畫"


def test_done_between_read_and_claim_is_not_redrawn():
    art, state = setup(["p1"])
    eng = FakeEngine("gemini", [])
    reads = [0]
    base = redo.todo

    def flaky(db, files, only):
        reads[0] += 1
        return base(db, files, only) if reads[0] == 1 else []     # 第一次看到 p1；認領後再讀已被別家畫完
    redo.todo = flaky
    run("gemini", eng, args(lifetime=3600))
    assert eng.calls == [] and C.Claims(art).owner("p1_v01") is None


def test_failed_counts_item_and_not_engine_cooldown():
    art, state = setup(["p1"])
    eng = FakeEngine("gemini", ["failed"])
    redo.Breaker.failed_calls = 0
    run("gemini", eng)
    assert state["published"] == []
    assert Path(art / "_redo.state.json").exists()
    assert C.Claims(art).owner("p1_v01") is None


def test_redo_marked_not_drawn_but_notified_once():
    import tempfile
    sent = []
    redo.REDO_NOTIFY = Path(tempfile.mkdtemp()) / "n.json"
    it = {"aid": "p1-01", "fid": "abc", "key": "p1-01_v01", "version": 1, "note": "鎚桿被夾住", "title": "t"}
    new = {"aid": "p1-02", "fid": None, "key": "p1-02_v00", "version": 0, "note": "", "title": "n"}
    assert redo.notify_redo([it, new], send=sent.append) == ["p1-01_v01"]
    assert redo.notify_redo([it, new], send=sent.append) == []          # 去重
    it2 = {**it, "note": "改了留言"}
    assert redo.notify_redo([it2], send=sent.append) == ["p1-01_v01"]   # 留言變了再通知
    assert len(sent) == 2 and "鎚桿" in sent[0]


def test_notify_redo_batches_audit_queue_and_prioritizes_manual():
    sent = []
    old_notify, old_art = redo.REDO_NOTIFY, redo.ART
    tmp = Path(tempfile.mkdtemp())
    redo.REDO_NOTIFY = tmp / "n.json"
    redo.ART = tmp
    try:
        p03_a = {"aid": "p03-02", "fid": "x_a", "key": "p03-02_v00_a", "version": 0, "note": "[自動體檢] 第1關未過", "title": "步道"}
        p03_b = {"aid": "p03-13", "fid": "fid_b", "key": "p03-13_v02", "version": 2, "note": "[自動體檢] 第1關未過", "title": "踏步"}
        p27_a = {"aid": "p27-01", "fid": "fid_c", "key": "p27-01_v01", "version": 1, "note": "[自動體檢] 彈力繩太細", "title": "彈力繩"}
        manual = {"aid": "rock-04", "fid": "fid_m", "key": "rock-04_v03", "version": 3, "note": "條紋不見了", "title": "彩虹梯"}

        # First tick: only p03 (highest priority eq) is fed, NOT p27
        keys1 = redo.notify_redo([p27_a, p03_b, p03_a], send=sent.append, batch_limit=2)
        assert keys1 == ["p03-02_v00_a", "p03-13_v02"]
        assert len(sent) == 1 and "器材 p03" in sent[0] and "尚餘 1 張" in sent[0]

        # Second tick while p03 is still in-flight: manual redo cuts in immediately, p27 still waits
        keys2 = redo.notify_redo([p27_a, p03_b, p03_a, manual], send=sent.append, batch_limit=2)
        assert keys2 == ["rock-04_v03"]
        assert len(sent) == 2 and "條紋不見了" in sent[1]

        # Third tick after p03 moved to candidate (removed from todo): p27 automatically advances!
        p27_dup1 = {"aid": "p27-02", "fid": "fid_d1", "key": "p27-02_v02", "version": 2, "note": "[自動體檢] 問題A", "title": "拖胎"}
        p27_dup2 = {"aid": "p27-02", "fid": "fid_d2", "key": "p27-02_v02", "version": 2, "note": "[自動體檢] 問題B", "title": "拖胎"}
        keys3 = redo.notify_redo([p27_a, p27_dup1, p27_dup2, manual], send=sent.append, batch_limit=3)
        assert keys3 == ["p27-01_v01", "p27-02_v02", "p27-02_v02"]
        assert len(sent) == 3 and "器材 p27" in sent[2] and "fid_d1" in sent[2] and "fid_d2" in sent[2]
        # Fourth tick: same duplicate-key p27 items must NOT re-notify!
        assert redo.notify_redo([p27_a, p27_dup1, p27_dup2, manual], send=sent.append, batch_limit=3) == []
    finally:
        redo.REDO_NOTIFY, redo.ART = old_notify, old_art


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("通過", name)
    print("全部通過")
