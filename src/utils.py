from __future__ import annotations
import json
import os
from pathlib import Path
from typing import Any, Dict


def ensure_dir(p: str | Path) -> Path:
    p = Path(p)
    p.mkdir(parents=True, exist_ok=True)
    return p


def read_text(p: str | Path, encoding="utf-8") -> str:
    return Path(p).read_text(encoding=encoding)


def write_text(p: str | Path, s: str, encoding="utf-8") -> None:
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(s, encoding=encoding)


def read_json(p: str | Path) -> Any:
    return json.loads(Path(p).read_text(encoding="utf-8"))


def write_json(p: str | Path, obj: Any) -> None:
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def env(name: str, default: str | None = None) -> str | None:
    v = os.environ.get(name)
    return v if v is not None else default


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))