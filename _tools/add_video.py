"""把一支影片轉成網站播放器用的 MP4（含封面），輸出到 assets/videos/<雲端檔案代碼>.mp4 與 .jpg。

用法：python _tools/add_video.py <來源影片> <雲端檔案代碼>
來源已是 H.264 就只換封裝（畫質不變），否則重新編碼成 H.264＋AAC。
ffmpeg 來自 E:\\DevTools\\media\\imageio-ffmpeg。這個倉庫是公開的，只放已決定公開的影片。
"""
import re, subprocess, sys
from pathlib import Path
ff = str(next(Path(r"E:\DevTools\media\imageio-ffmpeg\imageio_ffmpeg\binaries").glob("ffmpeg-*.exe")))
src, fid = sys.argv[1], sys.argv[2]
if not re.fullmatch(r"[\w-]{20,}", fid):
    sys.exit("雲端檔案代碼格式不對")
out = Path(__file__).resolve().parents[1] / "assets" / "videos"
out.mkdir(parents=True, exist_ok=True)
mp4, jpg = out / f"{fid}.mp4", out / f"{fid}.jpg"
info = subprocess.run([ff, "-hide_banner", "-i", src], capture_output=True).stderr.decode("utf-8", "replace")
codec = ["-c", "copy"] if "Video: h264" in info and ("Audio:" not in info or "Audio: aac" in info) else \
    ["-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac"]
subprocess.run([ff, "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-map", "0:a:0?", *codec,
                "-map_metadata", "-1", "-movflags", "+faststart", str(mp4)], check=True)
subprocess.run([ff, "-v", "error", "-y", "-i", str(mp4), "-frames:v", "1", "-q:v", "4", str(jpg)], check=True)
size = mp4.stat().st_size / 1e6
print(f"{mp4}  {size:.1f} MB" + ("  ⚠ 超過 25 MB，先壓小或改放 YouTube" if size > 25 else ""))
