#!/usr/bin/env python3
"""Coze knowledge base query CLI.

Used by:
- Claude Code skill at ~/.claude/skills/coze-knowledge/SKILL.md
- OpenClaw skill at ~/.openclaw/workspace/skills/coze-knowledge/SKILL.md
- Human directly: python3 scripts/coze_search.py "your question"

Configuration is read from the project .env (no values hardcoded).
"""
import argparse
import json
import os
import sys
from pathlib import Path

# Find coze_auth.py in known locations:
#   1. sibling of scripts/  (project layout: ~/Code/coze-knowledge-bridge/{coze_auth.py, scripts/})
#   2. one level up from scripts/  (skill layout: ~/.claude/skills/coze-knowledge/{scripts/})
#   3. COZE_BRIDGE_HOME env var (explicit override)
for candidate in [
    os.environ.get("COZE_BRIDGE_HOME"),
    str(Path(__file__).resolve().parent.parent),             # project: ~/Code/coze-knowledge-bridge/scripts/..
    str(Path(__file__).resolve().parent.parent.parent),     # skill:   ~/.claude/skills/coze-knowledge/scripts/../..
    str(Path.home() / "Code" / "coze-knowledge-bridge"),    # absolute fallback
]:
    if candidate and (Path(candidate) / "coze_auth.py").is_file():
        sys.path.insert(0, candidate)
        break

from coze_auth import get_access_token  # noqa: E402
import httpx  # noqa: E402


def _normalize(text):
    if not isinstance(text, str):
        return ""
    return text.replace("<br>", "\n").replace("<br/>", "\n").replace("<br />", "\n")


def main():
    parser = argparse.ArgumentParser(description="Query Coze knowledge base")
    parser.add_argument("query", help="Natural-language question")
    parser.add_argument("--top-k", type=int, default=5, help="Number of chunks (default 5)")
    parser.add_argument("--json", action="store_true", help="Output raw JSON")
    args = parser.parse_args()

    api_base = os.environ.get("COZE_API_BASE", "https://api.coze.cn")
    workflow_id = os.environ["COZE_WORKFLOW_ID"]

    token = get_access_token()
    r = httpx.post(
        f"{api_base}/v1/workflow/run",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={
            "workflow_id": workflow_id,
            "parameters": {"USER_INPUT": args.query},
        },
        timeout=60,
    )
    r.raise_for_status()
    body = r.json()

    if isinstance(body, dict) and body.get("code") not in (0, None):
        print(f"workflow error: code={body.get('code')} msg={body.get('msg')}", file=sys.stderr)
        sys.exit(1)

    data = body.get("data")
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except Exception:
            data = {}
    if not isinstance(data, dict):
        data = {}

    output = data.get("output")
    chunks = []
    if isinstance(output, list):
        for item in output:
            if not isinstance(item, dict):
                continue
            chunks.append({
                "text": _normalize(item.get("output") or item.get("content") or item.get("text")),
                "source": item.get("documentId") or item.get("source") or "",
            })
    elif isinstance(output, dict):
        chunks.append({"text": str(output), "source": ""})

    if args.json:
        print(json.dumps({"query": args.query, "chunks": chunks}, ensure_ascii=False, indent=2))
        return

    print(f"\nQuery: {args.query}\nFound {len(chunks)} chunks:\n")
    for i, c in enumerate(chunks, 1):
        text = c["text"]
        print(f"[{i}] (doc {c['source']})")
        print(text[:800] + ("..." if len(text) > 800 else ""))
        print()


if __name__ == "__main__":
    main()