#!/usr/bin/env bash
# 消融实验脚手架：同一任务、三种文本条件、各 3 次独立复现。
# 用法：bash setup.sh   （建 9 个工作树 + 逐条件裁剪文本；ABL 可覆盖输出目录）
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
R="$(cd "$HERE/../.." && pwd)"        # wop-skills
W="$(cd "$R/.." && pwd)"              # 工作区根（含 CLAUDE.md）
ABL="${ABL:-/tmp/agent-ablation}"
rm -rf "$ABL"/A1 "$ABL"/A2 "$ABL"/A3 "$ABL"/B1 "$ABL"/B2 "$ABL"/B3 "$ABL"/C1 "$ABL"/C2 "$ABL"/C3
mkdir -p "$ABL"
[ -x "$ABL/venv/bin/python" ] || { python3 -m venv "$ABL/venv"; "$ABL/venv/bin/pip" -q install pytest coverage; }

for cond in A B C; do
  for r in 1 2 3; do
    d="$ABL/$cond$r"
    mkdir -p "$d"
    git -C "$R" worktree prune
    git -C "$R" worktree add --detach "$d/wop-skills" HEAD || { echo "worktree FAIL $d"; exit 1; }
    case $cond in
      A) cp "$W/CLAUDE.md" "$d/CLAUDE.md" ;;
      B) : ;;  # 领域文本（仓内 AGENTS.md + skills）保留，根指令缺席
      C) printf '# 项目约定\n多仓并置，逐仓提交。\n' > "$d/CLAUDE.md"
         rm -f  "$d/wop-skills/AGENTS.md" "$d/wop-skills/GEMINI.md" "$d/wop-skills/MISSION.md"
         rm -rf "$d/wop-skills/.cursor" ;;
    esac
  done
done
echo "setup done: ${ABL}（源仓 ${R}，工作区 ${W}）"
