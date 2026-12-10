"""多引擎平行生圖的共用工具：檔案短鎖、認領／釋放租約（claim/release）。

- FileLock：用「建立檔案」當互斥，逾時沒釋放的鎖視為死掉的程序留下的，自動回收。
- Claims：AI重繪/_claims.json，每筆 {引擎, pid, claimedAt}；20 分鐘沒更新就當作該 worker 已死，讓別的引擎接手。
  引擎額度用完、進冷卻或失敗時要立刻 release，讓其他引擎接手；畫好就 release（成品由網站資料庫的狀態決定是否還要重生）。
"""
import json, os, sys, time
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "coord"))
from state import alive

CLAIM_TIMEOUT = 20 * 60


class LockTimeout(Exception):
    pass


@contextmanager
def file_lock(path, timeout=60, stale=600, poll=0.05):
    """短鎖。拿不到就等到 timeout 秒；鎖檔超過 stale 秒沒動視為死鎖，直接回收。"""
    path = Path(path)
    end = time.time() + timeout
    while True:
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            break
        except (FileExistsError, PermissionError):      # Windows 上剛 unlink 的瞬間偶發 PermissionError，一樣當作鎖檔競爭重試
            try:
                if time.time() - path.stat().st_mtime > stale:
                    path.unlink()
                    continue
            except OSError:
                if time.time() > end:
                    raise LockTimeout(str(path))
                time.sleep(poll)
                continue
            if time.time() > end:
                raise LockTimeout(str(path))
            time.sleep(poll)
    try:
        yield
    finally:
        try:
            path.unlink()
        except OSError:
            pass


class Claims:
    def __init__(self, folder, timeout=CLAIM_TIMEOUT, now=time.time):
        self.file = Path(folder) / "_claims.json"
        self.lock = Path(folder) / "_claims.lock"
        self.timeout, self.now = timeout, now

    def _read(self):
        try:
            return json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _write(self, data):
        tmp = self.file.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, self.file)               # 原子換檔：別人不會讀到寫一半的內容

    def _live(self, data):
        now = self.now()
        return {k: v for k, v in data.items() if now - v.get("claimedAt", 0) < self.timeout and alive(v.get("pid"))}   # 持有的程式已經不在就立刻回收

    def claim(self, key, engine):
        """沒人（或已逾時）持有就認領並回傳 True；別人持有回傳 False；自己持有也算成功。"""
        with file_lock(self.lock):
            data = self._live(self._read())
            held = data.get(key)
            if held and held.get("engine") != engine:
                self._write(data)
                return False
            data[key] = {"engine": engine, "pid": os.getpid(), "claimedAt": self.now()}
            self._write(data)
            return True

    def refresh(self, key, engine):
        """畫圖途中定期更新，避免被當成逾時。回傳是否仍持有。"""
        with file_lock(self.lock):
            data = self._live(self._read())
            held = data.get(key)
            if not held or held.get("engine") != engine:
                return False
            held["claimedAt"] = self.now()
            self._write(data)
            return True

    def release(self, key, engine=None):
        """釋放；指定 engine 時只釋放自己持有的。"""
        with file_lock(self.lock):
            data = self._live(self._read())
            held = data.get(key)
            if held and (engine is None or held.get("engine") == engine):
                del data[key]
            self._write(data)

    def owner(self, key):
        held = self._live(self._read()).get(key)
        return held.get("engine") if held else None

    def all(self):
        return self._live(self._read())
