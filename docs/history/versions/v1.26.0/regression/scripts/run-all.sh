#!/bin/bash
# v1.26.0 全量回归串行 runner（/tmp 副本适配，不改历史归档）
cd /tmp/v126-regression || exit 2
LOG=run-all.log
: > "$LOG"
for f in regression-smoke-v121.py e2e-v116-edge.py e2e-v116.py e2e-v119-random-owner.py e2e-v120-permissions-refactor.py e2e-v124.py e2e-v125-nas-failure-camera-i18n.py; do
  echo "===== START $f $(date +%H:%M:%S) =====" | tee -a "$LOG"
  python3 "$f" >> "$LOG" 2>&1
  ec=$?
  echo "===== EXIT=$ec $f $(date +%H:%M:%S) =====" | tee -a "$LOG"
done
echo "ALL_DONE" >> "$LOG"
