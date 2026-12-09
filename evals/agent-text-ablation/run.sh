#!/usr/bin/env bash
# 9 次独立复现：每条件 3 次，各自 worktree，同一 prompt。
# 用法：bash run.sh   （先跑 setup.sh；ABL 可覆盖输出目录）
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ABL="${ABL:-/tmp/agent-ablation}"
PROMPT="$(cat "$HERE/PROMPT.txt")"
for cond in A B C; do
  for r in 1 2 3; do
    d=$ABL/$cond$r
    (
      cd "$d/wop-skills" || exit 1
      PATH="$ABL/venv/bin:$PATH" timeout 900 claude -p "$PROMPT" \
        --permission-mode acceptEdits --output-format stream-json --verbose --max-turns 40 \
        > "$d/transcript.jsonl" 2> "$d/err.log"
      echo "$cond$r exit=$?" >> "$ABL/status.log"
    ) &
  done
done
wait
echo "all done"
