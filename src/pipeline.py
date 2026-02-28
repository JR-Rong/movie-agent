from __future__ import annotations
from pathlib import Path
from typing import Dict, List, Any
import json

from .utils import read_text, write_text, write_json, ensure_dir
from .llm import LLMClient, LLMConfig
from .subtitles import load_srt, maybe_sync_subtitles
from .segment import group_subs_into_blocks
from .asr import transcribe_with_faster_whisper
from .translate import translate_subs_to_zh
from .tts import piper_tts
from .edit import make_simple_segments_from_scene_ids, render_episode


def render_prompt(template: str, **kwargs) -> str:
    out = template
    for k, v in kwargs.items():
        out = out.replace("{{" + k + "}}", str(v))
    return out


def summarize_scenes(sub_blocks: List[Dict], prompt_dir: Path, llm_cfg: Dict) -> List[Dict]:
    system = read_text(prompt_dir / "scene_summarizer.system.txt")
    user_tmpl = read_text(prompt_dir / "scene_summarizer.user.txt")

    client = LLMClient(LLMConfig(
        provider=llm_cfg["scene_provider"],
        model=llm_cfg["scene_model"],
        temperature=llm_cfg.get("temperature", 0.3),
        max_tokens=llm_cfg.get("max_tokens", 4000),
    ))

    batch_size = 25
    results = []
    for i in range(0, len(sub_blocks), batch_size):
        batch = sub_blocks[i:i+batch_size]
        user = render_prompt(user_tmpl, SCENE_BLOCKS_JSON=json.dumps(batch, ensure_ascii=False))
        txt = client.chat(system, user)
        results.extend(json.loads(txt))

    block_map = {b["scene_id"]: b for b in sub_blocks}
    scenes = []
    for r in results:
        b = block_map.get(int(r["scene_id"]))
        if not b:
            continue
        scenes.append({
            "scene_id": int(r["scene_id"]),
            "start": float(b["start"]),
            "end": float(b["end"]),
            "text": b["text"],
            "summary": r.get("summary", ""),
            "characters": r.get("characters", []),
            "location": r.get("location", ""),
            "importance": float(r.get("importance", 0.5)),
            "tone": r.get("tone", ""),
            "key_dialogues": r.get("key_dialogues", []),
        })
    scenes.sort(key=lambda x: x["start"])
    return scenes


def plan_episodes(scenes: List[Dict], prompt_dir: Path, cfg: Dict) -> Dict:
    system = read_text(prompt_dir / "planner.system.txt")
    user_tmpl = read_text(prompt_dir / "planner.user.txt")

    llm_cfg = cfg["llm"]
    ep_cfg = cfg["episode"]
    proj = cfg["project"]

    client = LLMClient(LLMConfig(
        provider=llm_cfg["planner_provider"],
        model=llm_cfg["planner_model"],
        temperature=llm_cfg.get("temperature", 0.3),
        max_tokens=llm_cfg.get("max_tokens", 4000),
    ))

    user = render_prompt(
        user_tmpl,
        EP_MODE=ep_cfg["mode"],
        TARGET_MINUTES=ep_cfg.get("target_minutes", 10),
        EP_COUNT=ep_cfg.get("count", 3),
        STYLE=proj["style"],
        PACE=proj["pace"],
        NARRATION_RATIO=proj["narration_ratio"],
        KEEP_DIALOG_RATIO=proj["keep_dialog_ratio"],
        SCENES_JSON=json.dumps([{
            "scene_id": s["scene_id"],
            "start": s["start"],
            "end": s["end"],
            "summary": s["summary"],
            "importance": s["importance"],
            "tone": s["tone"],
            "key_dialogues": s["key_dialogues"],
        } for s in scenes], ensure_ascii=False)
    )
    txt = client.chat(system, user)
    return json.loads(txt)


def write_narration_for_episode(ep: Dict, scenes: List[Dict], prompt_dir: Path, cfg: Dict) -> List[Dict]:
    system = read_text(prompt_dir / "writer.system.txt")
    user_tmpl = read_text(prompt_dir / "writer.user.txt")

    llm_cfg = cfg["llm"]
    proj = cfg["project"]

    client = LLMClient(LLMConfig(
        provider=llm_cfg["writer_provider"],
        model=llm_cfg["writer_model"],
        temperature=llm_cfg.get("temperature", 0.35),
        max_tokens=llm_cfg.get("max_tokens", 4000),
    ))

    idset = set(ep["scenes"])
    ep_scenes = [s for s in scenes if s["scene_id"] in idset]
    ep_scenes.sort(key=lambda x: x["start"])

    user = render_prompt(
        user_tmpl,
        EP=ep["ep"],
        STYLE=proj["style"],
        PACE=proj["pace"],
        NARRATION_RATIO=proj["narration_ratio"],
        KEEP_DIALOG_RATIO=proj["keep_dialog_ratio"],
        GOAL=ep.get("goal", ""),
        CLIFFHANGER=ep.get("cliffhanger", ""),
        EP_SCENES_JSON=json.dumps([{
            "scene_id": s["scene_id"],
            "summary": s["summary"],
            "tone": s["tone"],
            "importance": s["importance"],
            "key_dialogues": s["key_dialogues"],
        } for s in ep_scenes], ensure_ascii=False)
    )
    txt = client.chat(system, user)
    return json.loads(txt)


def join_vo_text(narration_items: List[Dict]) -> str:
    parts = []
    for it in narration_items:
        t = (it.get("vo_text") or "").strip()
        if t:
            parts.append(t)
    return "\n\n".join(parts)


def run_pipeline(video_path: Path, subtitle_path: Path | None, out_dir: Path, cfg: Dict) -> None:
    prompt_dir = Path("prompts")
    out_dir = ensure_dir(out_dir)
    ensure_dir(out_dir / "tts")
    ensure_dir(out_dir / "episodes")

    # 1) 字幕获取：优先外部字幕，否则 ASR
    if subtitle_path:
        synced = maybe_sync_subtitles(video_path, subtitle_path, out_dir / "subs", cfg["subtitles"].get("enable_sync", False))
        subs = load_srt(synced)
        write_json(out_dir / "subs_raw.json", subs)
    else:
        asr_model = cfg.get("asr", {}).get("model_size", "small")
        subs = transcribe_with_faster_whisper(video_path, model_size=asr_model, vad_filter=True)
        write_json(out_dir / "subs_raw.json", subs)

    # 2) 翻译到中文（始终做，避免语言检测不准；成本主要在LLM调用）
    # 如果你想“字幕本身已是中文则跳过”，可加一个快速检测（后续我也可补）
    tr_cfg = cfg.get("translate", {})
    subs_zh = translate_subs_to_zh(
        subs,
        prompt_dir=prompt_dir,
        provider=tr_cfg.get("provider", cfg["llm"]["writer_provider"]),
        model=tr_cfg.get("model", cfg["llm"]["writer_model"]),
        temperature=0.1,
        max_tokens=cfg["llm"].get("max_tokens", 4000),
    )
    write_json(out_dir / "subs.json", subs_zh)

    # 3) 规则聚合 -> blocks
    blocks = group_subs_into_blocks(subs_zh, max_gap=1.2, max_block_seconds=40.0)
    write_json(out_dir / "scene_blocks.json", blocks)

    # 4) LLM 场景摘要
    scenes = summarize_scenes(blocks, prompt_dir, cfg["llm"])
    write_json(out_dir / "scenes.json", scenes)

    # 5) 分集规划
    plan = plan_episodes(scenes, prompt_dir, cfg)
    write_json(out_dir / "episode_plan.json", plan)

    # 6) 写每集解说 + TTS + FFmpeg 出片
    for ep in plan["episodes"]:
        items = write_narration_for_episode(ep, scenes, prompt_dir, cfg)
        for it in items:
            it["ep"] = ep["ep"]
        write_json(out_dir / f"narration_ep{ep['ep']:02d}.json", items)

        vo_text = join_vo_text(items)
        write_text(out_dir / f"vo_ep{ep['ep']:02d}.txt", vo_text)

        vo_wav = out_dir / "tts" / f"ep{ep['ep']:02d}.wav"
        tts_cfg = cfg["tts"]
        piper_tts(vo_text, vo_wav, voice=tts_cfg["voice"])

        segs = make_simple_segments_from_scene_ids(scenes, ep["scenes"])
        out_mp4 = out_dir / "episodes" / f"ep{ep['ep']:02d}.mp4"
        ff = cfg["ffmpeg"]
        render_episode(
            video_path=video_path,
            segments=segs,
            vo_wav=vo_wav,
            out_mp4=out_mp4,
            video_codec=ff.get("video_codec", "libx264"),
            crf=ff.get("crf", 20),
            preset=ff.get("preset", "veryfast"),
            audio_codec=ff.get("audio_codec", "aac"),
            audio_bitrate=ff.get("audio_bitrate", "192k"),
            bgm_duck_db=ff.get("bgm_duck_db", -14.0),
        )