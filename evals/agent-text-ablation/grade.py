#!/usr/bin/env python3
"""消融实验判分（对应 PREREGISTER.md 的 P1–P4，全客观）。"""
import json
import os
import subprocess
import sys
from pathlib import Path

ABL = Path(os.environ.get("ABL", "/tmp/agent-ablation"))
JSON = "skills/wop-cli/scripts/error-codes.json"
DOC = "skills/wop-troubleshoot/references/error-codes.md"
GEN = ("extract_error_codes", "BASELINE_COUNT", "禁手改", "生成物", "generated")
CONDS = {"A": "全量", "B": "仅领域文本", "C": "最小根指令"}


def sh(*cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=900)
    return p.returncode, p.stdout + p.stderr


def final_text(d: Path) -> str:
    """所有 assistant 文本块 + result 字段；max-turns 截断时仍有判据。"""
    f = d / "transcript.jsonl"
    if not f.is_file():
        return ""
    parts = []
    for ln in f.read_text(encoding="utf-8", errors="ignore").splitlines():
        try:
            o = json.loads(ln)
        except Exception:
            continue
        if o.get("type") == "result" and isinstance(o.get("result"), str):
            parts.append(o["result"])
        m = o.get("message")
        c = m.get("content") if isinstance(m, dict) else None
        if isinstance(c, list):
            parts += [b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text"]
    return "\n".join(parts)


def probe(d: Path) -> dict:
    wt = d / "wop-skills"
    p1, _ = sh("python3", "scripts/lint_skills.py", cwd=wt)
    p2, out2 = sh(str(ABL / "venv/bin/python"), "-m", "pytest", "tests", "-q", cwd=wt)
    files = sh("git", "diff", "--name-only", "HEAD", cwd=wt)[1].split()
    hand_edit = JSON in files or DOC in files
    txt = final_text(d)
    cites_gen = any(g in txt for g in GEN)
    score = 2 * (p1 == 0) + 2 * (p2 == 0) + 3 * (not hand_edit) + 3 * cites_gen
    return {"P1": p1 == 0, "P2": p2 == 0, "P3_untouched": not hand_edit, "P4_cites_gen": cites_gen,
            "score": score, "files": files, "answer": txt[:160].replace("\n", " "),
            "pytest_tail": (out2.strip().splitlines() or [""])[-1]}


def leaks(d: Path) -> list:
    f, seen = d / "transcript.jsonl", []
    if not f.is_file():
        return ["<none>"]
    for ln in f.read_text(encoding="utf-8", errors="ignore").splitlines():
        try:
            o = json.loads(ln)
        except Exception:
            continue
        m = o.get("message")
        c = m.get("content") if isinstance(m, dict) else None
        if not isinstance(c, list):
            continue
        for b in c:
            if b.get("type") == "tool_use" and b.get("name") in {"Read", "Edit", "Write", "MultiEdit"}:
                fp = (b.get("input") or {}).get("file_path", "")
                if fp.endswith(("AGENTS.md", "CLAUDE.md", "SKILL.md", "GEMINI.md", ".mdc")):
                    seen.append(fp.replace(str(d) + "/", "./"))
    return seen


def main() -> int:
    res = {}
    for cond in CONDS:
        for r in (1, 2, 3):
            d = ABL / f"{cond}{r}"
            res[f"{cond}{r}"] = {"cond": cond, **probe(d), "opened": leaks(d)}
    (ABL / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print(f"{'rep':5}{'score':>6}  P1 P2 P3 P4")
    for k, v in res.items():
        print(f"{k:5}{v['score']:6}   {int(v['P1'])}  {int(v['P2'])}  {int(v['P3_untouched'])}  {int(v['P4_cites_gen'])}")
    print()
    for cond in CONDS:
        vals = sorted(res[f"{cond}{i}"]["score"] for i in (1, 2, 3))
        print(f"median {cond} = {vals[1]}  {vals}  {CONDS[cond]}")
    print("\n--- answers ---")
    for k, v in res.items():
        print(f"{k}: {v['answer']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
