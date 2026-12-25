#!/usr/bin/env bash
set -euo pipefail
if [ $# -ne 1 ]; then
  echo "Cách dùng: bash scripts/recognize.sh <file.wav>" >&2
  exit 2
fi
wav="$(realpath "$1")"
cd "$(dirname "$0")/../digit_vn"

../pocketsphinx/build/pocketsphinx \
  -hmm model_parameters/digit_vn.ci_cont \
  -lm etc/digit_vn.lm.DMP \
  -dict etc/digit_vn.dic \
  -remove_noise yes \
  single "$wav"
