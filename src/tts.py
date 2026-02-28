from __future__ import annotations
from pathlib import Path
from typing import Optional, List
import os
import subprocess

from .utils import ensure_dir, write_text

def default_voice_search_paths() -> List[Path]:
    paths = []
    # Linux 脚本下载路径
    paths.append(Path.home() / ".local" / "piper" / "voices")
    # Windows 脚本下载路径
    paths.append(Path.home() / ".piper" / "voices")
    return paths

def resolve_voice(voice: str) -> Path:
    """
    voice 可以是：
    - 绝对/相对 onnx 路径
    - 仅文件名（在默认 voices 目录内查找）
    """
    vp = Path(voice)
    if vp.exists():
        return vp

    for d in default_voice_search_paths():
        cand = d / voice
        if cand.exists():
            return cand
    raise FileNotFoundError(f"Cannot find voice model: {voice}. Put it under ~/.local/piper/voices or ~/.piper/voices, or set full path in config.yaml")

def piper_tts(text: str, out_wav: str | Path, voice: str) -> None:
    """
    使用 piper-tts 包提供的 CLI：piper --model <onnx> --output_file out.wav
    """
    out_wav = Path(out_wav)
    ensure_dir(out_wav.parent)

    model_path = resolve_voice(voice)

    tmp_txt = out_wav.with_suffix(".txt")
    write_text(tmp_txt, text)

    cmd = [
        "piper",
        "--model", str(model_path),
        "--output_file", str(out_wav),
    ]
    # piper 从 stdin 读文本更稳
    subprocess.run(cmd, input=tmp_txt.read_bytes(), check=True)