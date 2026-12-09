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


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("通過", n)
    print("全部通過")
