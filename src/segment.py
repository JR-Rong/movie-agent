from __future__ import annotations
from typing import List, Dict

def group_subs_into_blocks(subs: List[Dict], max_gap: float = 1.2, max_block_seconds: float = 40.0) -> List[Dict]:
    """
    纯规则：把连续字幕聚合成“块”，便于后续LLM做scene摘要。
    - max_gap：两条字幕间隔超过此值则断开
    - max_block_seconds：块太长也强制断开
    """
    blocks = []
    if not subs:
        return blocks

    cur = {"scene_id": 1, "start": subs[0]["start"], "end": subs[0]["end"], "text": subs[0]["text"]}
    sid = 1

    for i in range(1, len(subs)):
        prev = subs[i-1]
        s = subs[i]
        gap = s["start"] - prev["end"]
        new_end = s["end"]
        too_long = (new_end - cur["start"]) > max_block_seconds
        if gap > max_gap or too_long:
            blocks.append(cur)
            sid += 1
            cur = {"scene_id": sid, "start": s["start"], "end": s["end"], "text": s["text"]}
        else:
            cur["end"] = s["end"]
            cur["text"] = (cur["text"] + " " + s["text"]).strip()

    blocks.append(cur)
    return blocks