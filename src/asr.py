from __future__ import annotations
from pathlib import Path
from typing import List, Dict, Optional
import subprocess
import tempfile

def extract_audio_wav(video_path: str | Path, wav_path: str | Path) -> None:
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-f", "wav",
        str(wav_path)
    ]
    subprocess.run(cmd, check=True)

def transcribe_with_faster_whisper(video_path: str | Path,
                                   model_size: str = "small",
                                   vad_filter: bool = True) -> List[Dict]:
    """
    返回 subs.json 格式：[{start,end,text}]
    CPU 友好：small/medium；8C16G 建议 small 起步。
    """
    try:
        from faster_whisper import WhisperModel
    except Exception as e:
        raise RuntimeError("faster-whisper not installed. Run scripts/install_tools_*.") from e

    with tempfile.TemporaryDirectory() as td:
        wav_path = Path(td) / "audio.wav"
        extract_audio_wav(video_path, wav_path)

        # device="cpu" 避免显卡依赖
        model = WhisperModel(model_size, device="cpu", compute_type="int8")
        segments, info = model.transcribe(str(wav_path), vad_filter=vad_filter)

        subs = []
        for seg in segments:
            text = (seg.text or "").strip()
            if not text:
                continue
            subs.append({"start": float(seg.start), "end": float(seg.end), "text": text})

    return subs