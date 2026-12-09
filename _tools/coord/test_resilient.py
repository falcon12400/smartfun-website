"""階段 1 呼叫層測試：py -3 _tools/coord/test_resilient.py"""
import io, sys, urllib.error
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import resilient as R


def http(code, body=""):
    return urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(body.encode()))


def run(errors, **kw):
    seq, slept, events = list(errors), [], []

    def fn():
        e = seq.pop(0) if seq else None
        if e:
            raise e
        return "ok"
    t = [0.0]
    out = R.call(fn, request_id="r1", sleep=lambda s: (slept.append(s), t.__setitem__(0, t[0] + s)), now=lambda: t[0], log=events.append, **kw)
    return out, slept, events


def test_backoff_then_ok():
    out, slept, ev = run([ConnectionRefusedError(), urllib.error.URLError("x"), http(503), None])
    assert out == "ok" and slept == [5, 10, 20], slept
    assert ev[-1]["event"] == "recovered" and ev[-1]["request"] == "r1"


def test_backoff_caps_at_60():
    out, slept, _ = run([ConnectionResetError()] * 7 + [None], max_wait=9999)
    assert slept == [5, 10, 20, 40, 60, 60, 60], slept


def test_real_failure_not_retried():
    for code in (400, 401, 403, 404):
        try:
            run([http(code, "bad")])
        except R.Failed as e:
            assert e.code == code
        else:
            raise AssertionError(code)


def test_capacity_503_is_failure_not_wait():
    try:
        run([http(503, "No capacity available")])
    except R.Failed as e:
        assert e.code == 503
    else:
        raise AssertionError("容量不足不該等")


def test_gives_up_after_max_wait():
    try:
        run([ConnectionRefusedError()] * 99, max_wait=30)
    except R.Unavailable:
        pass
    else:
        raise AssertionError("該放棄")


def test_request_id():
    a = R.new_request_id("smartfun", "p01-12_v01", 2, 1)
    assert a == "smartfun-p01-12_v01-2-1" and len(R.new_request_id("s", "x" * 300)) == 120


def test_agy_waits_through_platform_restart():
    """agy 生圖：平台重啟（連不到）時退避等待、重送後成功，不算失敗。"""
    import tempfile, json as j
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    import engines
    tmp = Path(tempfile.mkdtemp())
    engines.HUB_KEY = tmp / "k"
    (tmp / "k").write_text("k")
    state = {"n": 0}

    class Resp(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): pass

    def fake(req, timeout=0):
        state["n"] += 1
        if state["n"] <= 2:
            raise urllib.error.URLError(ConnectionRefusedError("refused"))
        out = Path(j.loads(req.data)["prompt"].split("絕對路徑：")[1].split("\n")[0])
        out.write_bytes(b"x" * 20000)
        return Resp(j.dumps({"text": "ok"}).encode())
    R.urllib.request.urlopen = fake
    real, R.time.sleep = R.time.sleep, lambda s: None
    try:
        a = engines.AgyImage(tmp)
        img, why = a.generate("t", [], "p")
    finally:
        R.time.sleep = real
    assert img and img.exists() and state["n"] == 3 and a.state["streak"] == 0, (img, why, state)


def test_web_engine_waits_with_same_request_id():
    """網頁版生圖：平台暫時不可用（transient）時退避等待、同一個 clientRequestId 重送，成功後不算失敗。"""
    import tempfile, json as j
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    import engines
    tmp = Path(tempfile.mkdtemp())
    ids, sleeps = [], []

    def fake_run(job_file, result_file, execute, prepare, download_only, wait, provider="gemini", client_request_id=None, owner=None):
        ids.append((provider, client_request_id))
        job = j.loads(Path(job_file).read_text(encoding="utf-8"))
        if len(ids) <= 2:
            return {"status": "uncertain", "transient": True, "reason": "平台暫時不可用（HTTP 503）"}
        Path(job["outputPath"]).write_bytes(b"x" * 100)
        return {"status": "ok", "reason": ""}
    sys.modules["platform_runner"] = type(sys)("platform_runner")
    sys.modules["platform_runner"].run = fake_run
    engines.WEB_SLEEP = sleeps.append
    for cls, prov in ((engines.Gemini, "gemini"), (engines.ChatGPT, "chatgpt")):
        ids.clear(); sleeps.clear()
        g = cls(tmp)
        status, img, why = g.generate("a", [], "p")
        assert status == "ok" and img.exists(), (status, why)
        assert len(ids) == 3 and len({i[1] for i in ids}) == 1 and ids[0][0] == prov, ids      # 同一個編號
        assert sleeps == [5, 10], sleeps
        assert g.state["until"] == 0 and g.state["streak"] == 0, g.state
    # 等太久：不算失敗，引擎休息 3 分鐘
    engines.WEB_WAIT = 12
    fake_run2 = lambda *a, **k: {"status": "uncertain", "transient": True, "reason": "連不上"}
    sys.modules["platform_runner"].run = fake_run2
    g = engines.Gemini(tmp)
    status, img, why = g.generate("b", [], "p")
    assert status == "paused" and img is None and g.state["streak"] == 0 and g.state["until"] > 0, (status, g.state)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("通過", n)
    print("全部通過")
