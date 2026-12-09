#!/usr/bin/env python3
"""AG1/AG2 门：面向智能体的文本只许指向真实存在的入口。

AG1  代理文档里以工作区顶层名开头的反引号路径，必须能从工作区根解析（支持 glob）。
     跨仓指针会在别的仓重命名时静默烂掉（TLA 目录 / evals/ / 普查数字已各烂一次），
     故由脚本守，而非靠人复查。模板路径（含 `<` `*` `N`）与同行「新建/新增」视为前向目标。
AG2  代理文档不许写会漂移的普查数字（`N 个仓` / `N 处` / `N 错误码`）——要就运行时打印。

工作区无兄弟仓时（CI 单仓检出）自动跳过 AG1 并说明；AG2 始终生效。
用法：python3 scripts/check_agent_docs.py [工作区根|--selftest]
"""

import re
import sys
import tempfile
from pathlib import Path

DOC_GLOBS = [
    "CLAUDE.md",
    "*/AGENTS.md",
    "*/.cursor/rules/*.mdc",
    "*/skills/*/SKILL.md",
    "*/.claude/skills/*/SKILL.md",
    "*/GEMINI.md",
]

# AG1：只校验以顶层条目开头的指针，避免把文档内的相对路径当工作区路径。
CENSUS = re.compile(r"\d+\s*(?:个仓|处\s|个\s*SKILL|错误码|repos?\b)")
TOKEN = re.compile(r"`([^`\n]+)`")
TEMPLATE = re.compile(r"[<*]|\bN+\b|\.\.\.")
FWD = re.compile(r"新建|新增|创建|记入|记录到|草稿|create", re.IGNORECASE)


def workspace_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "CLAUDE.md").is_file() and len(list(p.glob("*/AGENTS.md"))) > 1:
            return p
    return start


def resolves(tok: str, bases) -> bool:
    return any((base / tok).exists() or any(base.glob(tok)) for base in bases)


def run(root: Path) -> list[str]:
    entries = {p.name for p in root.iterdir()}
    has_siblings = sum(1 for _ in root.glob("*/AGENTS.md")) > 1
    problems = []
    for pat in DOC_GLOBS:
        for doc in sorted(root.glob(pat)):
            rel = doc.relative_to(root)
            repo = root / rel.parts[0]
            bases = (root, repo if (repo / ".git").is_dir() else root, doc.parent)
            for lineno, line in enumerate(doc.read_text(encoding="utf-8").splitlines(), 1):
                for m in CENSUS.finditer(line):
                    problems.append(f"{rel}:{lineno}: AG2 普查数字会漂移: `{m.group(0).strip()}`")
                if not has_siblings or FWD.search(line):
                    continue
                for tok in TOKEN.findall(line):
                    tok = tok.strip()
                    head = tok.split("/", 1)[0]
                    if "/" not in tok or head not in entries or TEMPLATE.search(tok):
                        continue
                    if tok.startswith(("~", "/", "http")):
                        continue
                    if not resolves(tok, bases):
                        problems.append(f"{rel}:{lineno}: AG1 指针不存在: `{tok}`")
    return problems


def selftest() -> int:
    """门自己也要被门验：死指针与普查数字必须各报一条。"""
    with tempfile.TemporaryDirectory() as t:
        r = Path(t)
        (r / "CLAUDE.md").write_text("`a/deep/x.md`\n21 个仓\n", encoding="utf-8")
        for repo in ("a", "b"):
            (r / repo).mkdir()
            (r / repo / "AGENTS.md").write_text("ok\n", encoding="utf-8")
        got = run(r)
    assert len(got) == 2, f"selftest 期望 2 条，实得 {got}"
    print("selftest OK（AG1/AG2 各拦一条）")
    return 0


def main(argv) -> int:
    if "--selftest" in argv:
        return selftest()
    root = workspace_root(Path(argv[1] if len(argv) > 1 else Path.cwd()).resolve())
    problems = run(root)
    if sum(1 for _ in root.glob("*/AGENTS.md")) <= 1:
        print("AG1 跳过：未检出兄弟仓（CI 单仓检出）")
    print("\n".join(problems))
    print(f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
