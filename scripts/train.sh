#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

set_option() {
  sed -i "s/^\\\$$1 = '[^']*';/\$$1 = '$2';/" etc/sphinx_train.cfg
  grep -q "^\\\$$1 = '$2';" etc/sphinx_train.cfg
}

python3 scripts/check_data.py

cd digit_vn
python3 ../sphinxtrain/scripts/sphinxtrain -t digit_vn setup
set_option CFG_CD_TRAIN no
set_option CFG_CI_MGAU yes
python3 ../sphinxtrain/scripts/sphinxtrain run
