"""協調平台階段 2：工作筆記本（SQLite）。記下每一次送出去的生圖工作，程式或電腦中途重開後能接著做。

- attempts：每張圖每一步每個引擎的嘗試。送出前先寫 status='sent' 與請求名稱；拿到結果才結案。
  重開後同一步看到還是 'sent' 的紀錄，就沿用同一個請求名稱（平台依 clientRequestId 認得，直接回原結果、不多生一張）。
- events：狀態變化的流水帳，出事時查得到。
"""
import ctypes, os, sqlite3, time
from pathlib import Path

RESUME_WINDOW = 2 * 3600       # 超過這麼久的未結案嘗試不再沿用


def alive(pid):
    """這個行程編號還在不在（Windows 用 API 查；查不出來就當作還在，交給逾時處理）。"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return True
    if pid == os.getpid():
        return True
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except ProcessLookupError:
            return False
        except OSError:
            return True
    k = ctypes.windll.kernel32
    handle = k.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return k.GetLastError() == 5                  # 權限不足＝存在；其他（參數錯誤）＝不存在
    code = ctypes.c_ulong()
    ok = k.GetExitCodeProcess(handle, ctypes.byref(code))
    k.CloseHandle(handle)
    return not ok or code.value == 259                # 259＝還在執行


class Journal:
    def __init__(self, folder, now=time.time):
        Path(folder).mkdir(parents=True, exist_ok=True)
        self.file, self.now = Path(folder) / "coord.sqlite", now
        with self._db() as db:
            db.execute("create table if not exists attempts(id integer primary key, step_key text, engine text, name text, "
                       "status text, detail text, started real, finished real)")
            db.execute("create index if not exists attempts_key on attempts(step_key, engine, status)")
            db.execute("create table if not exists events(id integer primary key, at real, engine text, item text, event text, detail text)")

    def _db(self):
        db = sqlite3.connect(self.file, timeout=30)
        db.execute("pragma journal_mode=wal")
        return _Closing(db)

    def open_attempt(self, step_key, engine, new_name):
        """回傳 (名稱, 是否沿用上次沒結案的)。"""
        with self._db() as db:
            row = db.execute("select name from attempts where step_key=? and engine=? and status='sent' and started>? order by id desc limit 1",
                             (step_key, engine, self.now() - RESUME_WINDOW)).fetchone()
            if row:
                return row[0], True
            db.execute("insert into attempts(step_key, engine, name, status, detail, started) values(?,?,?,'sent','',?)",
                       (step_key, engine, new_name, self.now()))
            return new_name, False

    def close_attempt(self, step_key, engine, status, detail=""):
        with self._db() as db:
            db.execute("update attempts set status=?, detail=?, finished=? where step_key=? and engine=? and status='sent'",
                       (status, str(detail)[:500], self.now(), step_key, engine))

    def event(self, engine, item, event, detail=""):
        with self._db() as db:
            db.execute("insert into events(at, engine, item, event, detail) values(?,?,?,?,?)", (self.now(), engine, item, event, str(detail)[:500]))
            db.execute("delete from events where at<?", (self.now() - 30 * 86400,))

    def recent(self, limit=20):
        with self._db() as db:
            return [dict(zip(("at", "engine", "item", "event", "detail"), r)) for r in
                    db.execute("select at, engine, item, event, detail from events order by id desc limit ?", (limit,))]


class _Closing:
    """with 結束時提交並關閉（sqlite3 的 with 只提交不關閉）。"""

    def __init__(self, db):
        self.db = db

    def __enter__(self):
        return self.db

    def __exit__(self, kind, *a):
        if kind is None:
            self.db.commit()
        self.db.close()
