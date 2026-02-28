from __future__ import annotations
from pathlib import Path
from typing import List, Dict
import subprocess

from .utils import ensure_dir, write_text


def build_filter_complex_for_segments(segments: List[Dict], bgm_duck_db: float = -14.0) -> str:
    """
    segments: [{"start":..,"end":..}]
    输出一个把多个片段trim后concat的 filter_complex。
    同时做简单混音策略：
    - 视频：拼接
    - 音频：原声整体降低（后续再与旁白混合）
    """
    parts_v = []
    parts_a = []
    for i, seg in enumerate(segments):
        s, e = seg["start"], seg["end"]
        parts_v.append(f"[0:v]trim=start={s}:end={e},setpts=PTS-STARTPTS[v{i}]")
        parts_a.append(f"[0:a]atrim=start={s}:end={e},asetpts=PTS-STARTPTS,volume={10**(bgm_duck_db/20):.6f}[a{i}]")

    concat_v_in = "".join([f"[v{i}]" for i in range(len(segments))])
    concat_a_in = "".join([f"[a{i}]" for i in range(len(segments))])

    fc = []
    fc.extend(parts_v)
    fc.extend(parts_a)
    fc.append(f"{concat_v_in}concat=n={len(segments)}:v=1:a=0[vout]")
    fc.append(f"{concat_a_in}concat=n={len(segments)}:v=0:a=1[aout]")
    return ";".join(fc)


def render_episode(video_path: str | Path,
                  segments: List[Dict],
                  vo_wav: str | Path,
                  out_mp4: str | Path,
                  video_codec="libx264",
                  crf=20,
                  preset="veryfast",
                  audio_codec="aac",
                  audio_bitrate="192k",
                  bgm_duck_db=-14.0) -> None:
    out_mp4 = Path(out_mp4)
    ensure_dir(out_mp4.parent)

    fc = build_filter_complex_for_segments(segments, bgm_duck_db=bgm_duck_db)

    # 混音：aout(降过的原声) + 旁白(vo)
    # 旁白如果比画面长，amix 会以最短为准（duration=first可保留画面长度）
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-i", str(vo_wav),
        "-filter_complex", fc + ";[aout][1:a]amix=inputs=2:duration=first:dropout_transition=2[mix]",
        "-map", "[vout]",
        "-map", "[mix]",
        "-c:v", video_codec,
        "-crf", str(crf),
        "-preset", preset,
        "-c:a", audio_codec,
        "-b:a", audio_bitrate,
        str(out_mp4)
    ]
    subprocess.run(cmd, check=True)


def make_simple_segments_from_scene_ids(scenes: List[Dict], scene_ids: List[int]) -> List[Dict]:
    idset = set(scene_ids)
    segs = []
    for sc in scenes:
        if sc["scene_id"] in idset:
            segs.append({"start": sc["start"], "end": sc["end"], "scene_id": sc["scene_id"]})
    segs.sort(key=lambda x: x["start"])
    return segs