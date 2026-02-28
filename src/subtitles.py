from __future__ import annotations
from pathlib import Path
from typing import List, Dict, Optional
import subprocess
import pysrt

from .utils import ensure_dir


def load_srt(srt_path: str | Path) -> List[Dict]:
    subs = pysrt.open(str(srt_path), encoding="utf-8", error_handling="ignore")
    out = []
    for s in subs:
        start = s.start.ordinal / 1000.0
        end = s.end.ordinal / 1000.0
        text = (s.text or "").replace("\n", " ").strip()
        if text:
            out.append({"start": start, "end": end, "text": text})
    return out


def maybe_sync_subtitles(video_path: str | Path, subtitle_path: str | Path, out_dir: str | Path, enable: bool) -> Path:
    """
    使用 ffsubsync 对齐字幕（可选）。
    需要本地装：pip install ffsubsync 并确保 ffsubsync 命令可用。
    """
    subtitle_path = Path(subtitle_path)
    if not enable:
        return subtitle_path

    out_dir = ensure_dir(out_dir)
    synced = out_dir / f"{subtitle_path.stem}.synced.srt"
    cmd = ["ffsubsync", str(video_path), "-i", str(subtitle_path), "-o", str(synced)]
    subprocess.run(cmd, check=True)
    return synced