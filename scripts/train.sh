#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

python3 scripts/check_data.py

cd digit_vn
python3 ../sphinxtrain/scripts/sphinxtrain -t digit_vn setup
sed -i "s/^\$CFG_CD_TRAIN = 'yes';/\$CFG_CD_TRAIN = 'no';/" etc/sphinx_train.cfg
grep -q "^\$CFG_CD_TRAIN = 'no';" etc/sphinx_train.cfg
python3 ../sphinxtrain/scripts/sphinxtrain run
