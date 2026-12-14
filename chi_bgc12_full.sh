#!/bin/bash
set -uo pipefail
ENC="$HOME/sbox_work/enc_v03"; RUNS="$HOME/sbox_work/runs_v03"
export CADICAL="$HOME/sbox_work/tools/cadical/build/cadical"
export DRAT="$HOME/sbox_work/tools/drat-trim/drat-trim"
exec > >(tee -a "$RUNS/chi_bgc12_full_log.txt") 2>&1
echo "=== chi_bgc12_full.sh started $(date)"
while read -r want name; do
  got=$(shasum -a 256 "$ENC/$name" | cut -d' ' -f1)
  [ "$got" = "$want" ] || { echo "STOP: $name fingerprint $got, expected $want"; exit 1; }
done <<'EOF'
c246458b1727461ac0805b82d903b0c51cb7f910f9226a0a38826719726d815e sboxes.py
33089abefacb860405ff0c3ad7dbff8d36812df818e823dd53ebef5eca1b3d40 encode.py
ac70eea0e2c290fb97c4e58cab0f18f2c096c9c025c9d60830b760792a6d72c8 encode2.py
18af6741e24945658c2e8eaa4b4d4416698f5f687febd27cf5f3a6df57cce525 encode3.py
9ea6f1d9cef7143c7cd39801d46c41e61f64c93706ed4a74a8170b34d120284d decode2.py
9e3264a769ac40ee9241d117706e66ef4a527db2bfcd54097d64ad3762af1142 check_circuit.py
fc4664f4d54b0daf22e26614f7b76cdffe52bbb4671354c6c445d0ee3c4d11ea check_rules.py
990baa4575c7062c2bd510c816defa909de83cf729918b7dbb0d2c4a84ca43cb check_rule_s.py
c0ba7f3005fc43ac6db7ca6cb52428a5c25d4fa8b1ca491358f5f2cdb5ec3a77 split_run.py
9588ab3320a09c488bd52f9a9da32fc5e3f42d7f6593ddd7ced69f10aa2307cf check_split.py
EOF
echo "files ok"
[ "$(shasum -a 256 "$CADICAL" | cut -d' ' -f1)" = "8e992537496fa8b0822de0a4973d3242aff8e5e96fbfd0eea82e71dd4e8d6689" ] || { echo "STOP: CaDiCaL fingerprint"; exit 1; }
[ "$(shasum -a 256 "$DRAT" | cut -d' ' -f1)" = "f58f63b0f76945d4c4c9ff6e87afaf870f579e67c0f7cca589492df8fc7ebd47" ] || { echo "STOP: drat-trim fingerprint"; exit 1; }
free_gb=$(df -g "$HOME/sbox_work" | awk 'NR==2 {print $4}')
[ "$free_gb" -ge 120 ] || { echo "STOP: only ${free_gb} GB free; need 120"; exit 1; }
echo "tools ok; ${free_gb} GB free"
ENCODER=encode3 SPLIT_DEPTH=2 KEEP_PROOFS=1 python3 "$ENC/split_run.py" bgc keccak 12 atmost 3600 8 "$RUNS/split" </dev/null || true
SPLITDIR=$(ls -td "$RUNS"/split/split_bgc_keccak_k12_atmost_ruleS_*/ | head -1)
python3 "$ENC/check_split.py" "$SPLITDIR" "$ENC" --replay 8 || true
echo "--- fingerprints of the record (checklist item 17)"
( cd "$SPLITDIR" && shasum -a 256 base.cnf base.map.json manifest.json split_log.txt )
du -sh "$SPLITDIR"
echo "=== chi_bgc12_full.sh finished $(date)"
