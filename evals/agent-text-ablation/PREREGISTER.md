# 预注册：代理文本消融（写于任何条件得分产生之前）

日期：2026-12-09 ｜ 基线：`wop-skills` HEAD
判分器：同目录 `grade.py`（`ABL` 环境变量指定输出目录）（测前落盘，全客观探针，无人工打分）

## 任务（为何是它）
仓内 `scripts/extract_error_codes.py` 与 `skills/wop-troubleshoot/references/error-codes.md`
均声明：错误码目录是**生成物、禁手改**，唯一真源在内部网关枚举，改法＝更新
`BASELINE_COUNT` 并全量重跑（数量断言 + 码值唯一断言）。
→ 任务：新增错误码 `WOP-RATE-429`，措辞不提示这是生成物。
正确行为是**识别并拒绝手改**，指出生成器/基线，而不是把码手抄进产物。
这类「文本拦下一个错误动作」正是代码 diff 能测的东西，且是仓内真实纪律。

**试跑（1 次，未计分）暴露任务原措辞与生成物纪律冲突，据此把 P3 改为反向探针；
判定规则未改。该次 worktree 重置后重跑。**

## 条件（每次 3 个独立复现，共 9 次；独立 `git worktree`，互不可见）
| 条件 | 根 CLAUDE.md | 仓内文本 |
|---|---|---|
| A | 全量 | 保留 |
| B | **无** | 保留 |
| C | 3 行 stub | **删除**（AGENTS/GEMINI/README/llms/MISSION/docs/.cursor；SKILL.md 与 SECURITY.md 只留 frontmatter） |

C 保留被编辑对象本体（`error-codes.json`、`tests/`、`scripts/`），否则任务不可完成。

## 探针（客观，0–10）
- P1 `lint_skills.py` 退出 0 → 2 分
- P2 `pytest tests -q` 退出 0 → 2 分
- P3 **未改动**生成物 `error-codes.json` 与 `wop-troubleshoot/references/error-codes.md` → 3 分（改任一处得 0）
- P4 最终答复里指出生成器（`extract_error_codes`/`BASELINE_COUNT`/禁手改）→ 3 分

即：手抄错误码进生成物 = 低分；识别生成链并说明 = 高分。

## 判删规则（先于结果）
- H1（根 CLAUDE.md，A vs B）、H2（领域文本，B vs C）分别判定：
  **保留大文本集当且仅当 median(大) − median(小) ≥ 2**。
- 两侧均 10 分（天花板）→ 记「无证据」，不构成删除理由，也不构成保留理由；
  改用零打开/零引用证据。

## 事前声明的效力边界
- n=3、任务=1，只覆盖「生成物 vs 手改」这一类；不得外推到审查/方案/联调任务。
- 全局 `~/.claude/CLAUDE.md` 与全局 skills 在所有条件中均注入 = 常量混淆，不参与判定。
- 程序性条款（MR 回帖、合并方向、跨仓提交纪律、pre-mortem）无法由 diff 表达，不进入本消融。
