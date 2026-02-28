#!/usr/bin/env bash
set -euo pipefail

ENV_NAME="${1:-movie-agent}"
VIDEO="${2:-}"
OUTDIR="${3:-out_run}"

if [ -z "${VIDEO}" ]; then
  echo "Usage: scripts/run_linux.sh <env_name> /path/movie.mp4 out_dir"
  exit 1
fi

source "${HOME}/miniconda3/etc/profile.d/conda.sh"
conda activate "${ENV_NAME}"

python -m src.main --video "${VIDEO}" --out "${OUTDIR}"