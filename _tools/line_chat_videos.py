"""下載 LINE 目前開著的聊天室裡的影片（「照片‧影片」總覽 → 勾選有播放鍵的縮圖 → 一次下載）。

用法（先在電腦版 LINE 點開那個聊天室）：
  py _tools/line_chat_videos.py --dest <資料夾> --remember   # 第一次：記住這個聊天室的標題
  py _tools/line_chat_videos.py --dest <資料夾>              # 之後：只下載新影片
  加 --scan 只數有幾支、不下載；--pages N 只看最新 N 頁。

透過 desktop-gateway 操作滑鼠；只讀 LINE，不傳訊、不刪除。影片多半拍到幼兒，
--dest 不要放在這個公開倉庫裡。
"""
import argparse, json, re, shutil, subprocess, sys, time
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

DG = r"D:\VSCode\desktop-gateway\dg-hidden.ps1"


def dg(*args):
    p = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                        "-WindowStyle", "Hidden", "-File", DG, *args], capture_output=True, timeout=90)
    try:
        out = p.stdout.decode("utf-8")
    except UnicodeDecodeError:
        out = p.stdout.decode("cp950", "replace")
    if p.returncode:
        raise RuntimeError(f"desktop-gateway {args[0]} 失敗：{out} {p.stderr.decode('cp950', 'replace')}")
    return out


def windows():
    return json.loads(dg("list_windows"))["windows"]


def line_windows():
    return [w for w in windows() if w["process"] == "line.exe" and w["x"] > -30000]


def capture(wid):
    path = re.search(r"截圖：(.+?\.png)", dg("capture_window", f"windowId={wid}")).group(1)
    return Image.open(path).convert("RGB")


def click(wid, x, y):
    dg("click", f"windowId={wid}", f"x={x}", f"y={y}")


def tiles(wid):
    found = re.findall(r"(?:ListItem|Custom) @(-?\d+),(-?\d+) (\d+)×(\d+)", dg("read_ui_tree", f"windowId={wid}"))
    return [(int(x), int(y), int(w)) for x, y, w, h in found if w == h and int(w) >= 150]


def bright(p):
    return min(p) > 225


def is_video(img, x, y):
    inside = [(15, 159), (15, 169), (19, 164), (23, 164)]
    outside = [(25, 156), (25, 172), (8, 164), (33, 164)]
    return (all(bright(img.getpixel((x + a, y + b))) for a, b in inside)
            and sum(not bright(img.getpixel((x + a, y + b))) for a, b in outside) >= 3)


def is_checked(img, x, y):
    green = 0
    for a in range(154, 173, 3):
        for b in range(11, 30, 3):
            r, g, bl = img.getpixel((x + a, y + b))
            green += g > 140 and r < 110 and bl < 140
    return green >= 12


def fingerprint(img, x, y):
    g = img.crop((x + 30, y + 45, x + 160, y + 140)).convert("L").resize((9, 8))
    px = g.tobytes()
    return sum(1 << (r * 8 + c) for r in range(8) for c in range(8) if px[r * 9 + c] > px[r * 9 + c + 1])


def known(fp, seen):
    return any(bin(fp ^ s).count("1") <= 4 for s in seen)


def open_media_window():
    main = next((w for w in line_windows() if w["width"] >= 700), None)
    if not main:
        raise SystemExit("找不到 LINE 主視窗（要開著並點進聊天室，視窗不可最小化）")
    dg("restore_window", f"windowId={main['windowId']}", "foreground=true")
    before = {w["windowId"] for w in line_windows()}
    click(main["windowId"], main["width"] - 22, 81)          # 聊天室右上角 ⋮
    menu = None
    for _ in range(6):
        time.sleep(0.5)
        popups = [w for w in line_windows() if w["windowId"] not in before and 140 <= w["width"] <= 280 and w["height"] >= 250]
        if popups:
            menu = popups[0]
            break
    if menu:
        tree = dg("read_ui_tree", f"windowId={menu['windowId']}")
        m = re.search(r'\[(\d+)\]\s+Button\s+"照片[・‧]影片"', tree)
        if m:
            dg("click", f"windowId={menu['windowId']}", f"elementIndex={m.group(1)}")
        else:
            click(menu["windowId"], menu["width"] // 2, 121)
    else:
        dg("click", f"x={main['x'] + main['width'] - 110}", f"y={main['y'] + 204}")  # 舊版備援
    for _ in range(15):
        time.sleep(1)
        new = [w for w in line_windows() if w["windowId"] not in before and w["height"] > 600]
        if new:
            time.sleep(6)                                    # 等縮圖載入
            return new[0]["windowId"]
    raise SystemExit("沒有開出「照片‧影片」視窗")


def title_of(wid):
    return capture(wid).crop((80, 5, 520, 30))


def download(wid, incoming, count):
    click(wid, 520, 741)                                     # 下載
    dlg = None
    for _ in range(12):
        time.sleep(1)
        dlg = next((w for w in line_windows() if w["title"] == "選擇資料夾"), None)
        if dlg:
            break
    if not dlg:
        raise SystemExit("沒有出現「選擇資料夾」視窗，已停止（可能有影片過期，請看 LINE 畫面）")
    d = dlg["windowId"]
    click(d, 300, 417)
    dg("press_keys", "keys=ctrl+a")
    dg("type_text", f"text={incoming}")
    dg("press_keys", "keys=enter")
    time.sleep(2)
    if any(w["windowId"] == d for w in line_windows()):
        click(d, 507, 446)                                   # 選擇資料夾
    last, still = None, 0
    for _ in range(360):                                     # 最多約 30 分鐘
        time.sleep(5)
        state = sorted((f.name, f.stat().st_size) for f in incoming.iterdir())
        still = still + 1 if state == last else 0
        last = state
        if (len(state) >= count and still >= 2) or still >= 36:
            return len(state)
    return len(last or [])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", required=True)
    ap.add_argument("--remember", action="store_true")
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--pages", type=int, default=300)
    a = ap.parse_args()
    dest = Path(a.dest).resolve()
    state_dir = dest / ".state"
    incoming = dest / "_incoming"
    state_dir.mkdir(parents=True, exist_ok=True)
    incoming.mkdir(exist_ok=True)
    seen_file, title_file = state_dir / "seen.json", state_dir / "chat-title.png"
    seen = json.loads(seen_file.read_text()) if seen_file.exists() else []
    picked = []
    try:
        wid = open_media_window()
        if a.remember:
            title_of(wid).save(title_file)
        elif not title_file.exists():
            raise SystemExit("第一次請加 --remember 記住聊天室")
        else:
            diff = ImageStat.Stat(ImageChops.difference(title_of(wid), Image.open(title_file).convert("RGB"))).mean
            if sum(diff) / 3 > 4:
                raise SystemExit("目前的聊天室和記住的不同，已停止。請在 LINE 點開正確的聊天室。")
        last, same, idle = None, 0, 0
        for page in range(a.pages):
            found = len(picked)
            rows = [(x, y, w) for x, y, w in tiles(wid) if y >= 70 and y + w <= 718]
            img = capture(wid)
            for x, y, w in rows:
                if not is_video(img, x, y):
                    continue
                fp = fingerprint(img, x, y)
                if known(fp, seen) or known(fp, picked):
                    continue
                if not a.scan:
                    click(wid, x + 163, y + 20)              # 勾選
                    time.sleep(0.8)
                    if not is_checked(capture(wid), x, y):
                        print("有一支勾選沒成功，略過")
                        continue
                picked.append(fp)
            area = img.crop((0, 80, 590, 715))
            same = same + 1 if last and not ImageChops.difference(area, last).getbbox() else 0
            last = area
            print(f"第 {page + 1} 頁，累計 {len(picked)} 支", flush=True)
            idle = 0 if len(picked) > found else idle + 1
            if same >= 3 or idle >= 25:
                break                                        # 捲到底，或後面只剩舊的／已過期的
            dg("scroll", f"windowId={wid}", "x=300", "y=400", "clicks=-2")
            time.sleep(2 if not same else 5)
        if a.scan or not picked:
            print(f"找到 {len(picked)} 支新影片" + ("（只掃描，未下載）" if a.scan else ""))
        else:
            got = download(wid, incoming, len(picked))
            moved = 0
            for f in incoming.iterdir():
                if not (dest / f.name).exists():
                    shutil.move(str(f), dest / f.name)
                    moved += 1
            if got >= len(picked):
                seen_file.write_text(json.dumps(seen + picked))
            print(f"選了 {len(picked)} 支，收到 {got} 個檔案，新增 {moved} 個到 {dest}")
        dg("press_keys", f"windowId={wid}", "keys=esc")       # 關閉總覽視窗
    finally:
        dg("release_desktop")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
