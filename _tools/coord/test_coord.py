"""階段 2（工作筆記本、重開後接著做）與階段 3（看門狗、狀態頁資料）的測試：py -3 _tools/coord/test_coord.py"""
import json, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import claims, engines, redo, state, status


def tmp():
    return Path(tempfile.mkdtemp())


def dead_pid():
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    return p.pid


def test_journal_resume():
    t = [1000.0]
    j = state.Journal(tmp(), now=lambda: t[0])
    assert j.open_attempt("k|A0", "gemini", "n1") == ("n1", False)
    assert j.open_attempt("k|A0", "gemini", "n2") == ("n1", True), "沒結案的沿用同一個請求"
    assert j.open_attempt("k|A0", "chatgpt", "c1") == ("c1", False), "別的引擎另算"
    j.close_attempt("k|A0", "gemini", "ok")
    assert j.open_attempt("k|A0", "gemini", "n3") == ("n3", False), "結案後開新的"
    t[0] += state.RESUME_WINDOW + 1
    assert j.open_attempt("k|A0", "gemini", "n4") == ("n4", False), "太舊的不沿用"
    j.event("gemini", "k", "published")
    assert j.recent()[0]["event"] == "published"


def test_dead_process_claim_reclaimed():
    assert state.alive(__import__("os").getpid()) and not state.alive(dead_pid())
    d = tmp()
    (d / "_claims.json").write_text(json.dumps({"x": {"engine": "gemini", "pid": dead_pid(), "claimedAt": time.time()}}))
    assert claims.Claims(d).claim("x", "agy"), "當掉的程式留下的認領立刻回收"


def test_resumed_web_job_not_redrawn():
    d = tmp()
    g = engines.Gemini(d)
    (d / "_gemini").mkdir()
    (d / "_gemini" / "old.jpg").write_bytes(b"x" * 60000)
    status_, img, why = g.generate("a", [], "p", name="old")
    assert status_ == "ok" and img.name == "old.jpg", (status_, why)

    redo.ART = d
    seen = []

    class Impl:
        provider, label = "gemini", "Gemini"

        def __init__(self): self.names = iter(["n1", "n2"])
        def new_name(self, aid): return next(self.names)

        def generate(self, aid, images, prompt, name=None):
            seen.append(name)
            return ("paused", None, "平台暫時不可用：連不上") if len(seen) == 1 else ("ok", d / "_gemini" / "old.jpg", "")

        def succeeded(self, sig): pass
        def failed(self, *a): pass
        def unavailable(self, sig=""): return ""

    eng = redo.WebEngine(Impl())
    item = {"aid": "a", "fid": None, "note": "", "key": "a_v00", "_step": "a_v00|A0|"}
    assert eng.step(item, [], "p") == (None, "wait")
    assert eng.step(item, [], "p")[1] == "ok"
    assert seen == ["n1", "n1"], f"平台連不上後沿用同一個請求名稱：{seen}"


def test_watchdog_restarts_crashed_worker():
    redo.ART = tmp()
    codes = {"gemini": [1, 0], "agy": [0], "codex": [1, 1, 1, 1, 1]}
    started = []

    class P:
        def __init__(self, cmd):
            self.name = cmd[0]
            started.append(self.name)
            self.code = codes[self.name].pop(0)

        def poll(self): return self.code

    names = list(codes)
    redo.watch([[n] for n in names], names, popen=P, sleep=lambda s: None)
    assert started.count("gemini") == 2 and started.count("agy") == 1 and started.count("codex") == 4, started
    assert json.loads((redo.ART / "_coord" / "worker_codex.json").read_text(encoding="utf-8"))["state"] == "crashed"


def test_manual_pause_never_lifted():
    d = tmp()
    (d / "_redo.paused").write_text("使用者要求先停止生圖\n", encoding="utf-8")
    b = redo.Breaker(d, "gemini")
    new_item = [{"aid": "z", "fid": None, "note": "", "key": "z_v00"}]
    assert b.paused(new_item).startswith("手動暫停") and (d / "_redo.paused").exists(), "手動暫停不可因新項目解除"
    assert status.collect(d, ["gemini"])["paused"] == "手動暫停中"
    redo.ART, spawned = d, []
    redo.STATUS_PUSH = lambda *a, **k: False
    real, redo.watch = redo.watch, lambda *a, **k: spawned.append(a)
    redo.launcher(type("A", (), dict(max=0, lifetime=1, poll=1, ignore_quota=False, no_judge=False, single=False, only=[], source=None, flow=None, no_agy=False, codex_only=False))())
    redo.watch = real
    assert spawned == [], "手動暫停時不啟動任何 worker"


def test_status_collect_and_throttle():
    d = tmp()
    t = [10000.0]
    sent = []
    status.write_worker(d, "gemini", "drawing", "p01-12_v01", "翻越橫桿", done=2, queue=7, now=lambda: t[0])
    (d / "_chatgpt_cooldown.json").write_text(json.dumps({"until": t[0] + 600}))
    engines_ = ["gemini", "chatgpt"]
    data = status.collect(d, engines_, now=lambda: t[0])
    assert data["queue"] == 7 and data["engines"]["gemini"]["item"] == "p01-12_v01" and data["engines"]["chatgpt"]["coolUntil"] == int(t[0] + 600)
    assert str(d) not in json.dumps(data, ensure_ascii=False), "公開資料不放本機路徑"
    pub = lambda force=False: status.publish(d, engines_, force=force, push=lambda x: sent.append(x) or True, now=lambda: t[0])
    assert pub()
    assert not pub(force=True), "內容沒變不重寫"
    status.write_worker(d, "gemini", "idle", now=lambda: t[0])
    assert not pub(), "太快不寫"
    assert pub(force=True)
    (d / "_redo.paused").write_text(json.dumps({"reason": "使用者暫停"}, ensure_ascii=False), encoding="utf-8")
    t[0] += 60
    assert pub() and sent[-1]["paused"] == "使用者暫停"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("通過", n)
    print("全部通過")
