from __future__ import annotations
import json
from typing import List, Dict
from pathlib import Path

from .llm import LLMClient, LLMConfig
from .utils import read_text

def translate_subs_to_zh(subs: List[Dict], prompt_dir: Path, provider: str, model: str, temperature=0.1, max_tokens=4000) -> List[Dict]:
    system = read_text(prompt_dir / "translator.system.txt")
    user_tmpl = read_text(prompt_dir / "translator.user.txt")

    client = LLMClient(LLMConfig(provider=provider, model=model, temperature=temperature, max_tokens=max_tokens))

    # 控 token：分批翻译
    batch_size = 60
    out: List[Dict] = []
    for i in range(0, len(subs), batch_size):
        batch = subs[i:i+batch_size]
        user = user_tmpl.replace("{{SUBS_JSON}}", json.dumps(batch, ensure_ascii=False))
        txt = client.chat(system, user)
        out.extend(json.loads(txt))
    return out