#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -f sphinxtrain/CMakeLists.txt ] || [ ! -f pocketsphinx/CMakeLists.txt ]; then
  echo "Thiếu mã nguồn công cụ. Chạy: git submodule update --init" >&2
  exit 1
fi

for tool in sphinxtrain pocketsphinx; do
  cmake -S "$tool" -B "$tool/build"
  cmake --build "$tool/build" -j "$(nproc)"
done

cp pocketsphinx/build/pocketsphinx_batch sphinxtrain/build/
