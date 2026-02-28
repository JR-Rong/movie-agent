from __future__ import annotations
import argparse
from pathlib import Path
import yaml
from dotenv import load_dotenv

from .pipeline import run_pipeline


def main():
    load_dotenv()

    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True, help="movie file path")
    ap.add_argument("--subtitle", required=False, help="subtitle srt path (recommended)")
    ap.add_argument("--out", required=True, help="output dir")
    ap.add_argument("--config", default="config.yaml", help="config yaml path")
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))

    video_path = Path(args.video)
    sub_path = Path(args.subtitle) if args.subtitle else None
    out_dir = Path(args.out)

    run_pipeline(video_path, sub_path, out_dir, cfg)


if __name__ == "__main__":
    main()