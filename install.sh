#!/usr/bin/env bash
# Install the coze-knowledge skill into Claude Code and OpenClaw.
#
# Usage:
#   ./install.sh                 # install using current directory as source
#   ./install.sh /path/to/repo   # install from a specific repo path
#
# What this does:
#   1. Copies SKILL.md and scripts/ into ~/.claude/skills/coze-knowledge/
#                                 and ~/.openclaw/workspace/skills/coze-knowledge/
#   2. Verifies Python deps (httpx, python-dotenv, cryptography) are installed
#   3. Creates a .env from .env.example if one doesn't exist
#
# It does NOT touch your OAuth credentials — you must fill .env yourself.

set -euo pipefail

REPO_DIR="${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}"
SKILL_NAME="coze-knowledge"

TARGET_CLAUDE="$HOME/.claude/skills/$SKILL_NAME"
TARGET_OPENCLAW="$HOME/.openclaw/workspace/skills/$SKILL_NAME"

if [[ ! -f "$REPO_DIR/scripts/coze_search.py" ]]; then
    echo "error: $REPO_DIR is not a valid coze-knowledge-bridge checkout" >&2
    echo "       (missing scripts/coze_search.py)" >&2
    exit 1
fi

# SKILL.md can live at repo root or in openclaw_skill/
SKILL_SRC=""
for candidate in "$REPO_DIR/SKILL.md" "$REPO_DIR/openclaw_skill/SKILL.md"; do
    if [[ -f "$candidate" ]]; then
        SKILL_SRC="$candidate"
        break
    fi
done
if [[ -z "$SKILL_SRC" ]]; then
    echo "error: cannot find SKILL.md (looked in $REPO_DIR/SKILL.md and $REPO_DIR/openclaw_skill/SKILL.md)" >&2
    exit 1
fi

echo "==> Installing skill into Claude Code: $TARGET_CLAUDE"
mkdir -p "$TARGET_CLAUDE/scripts"
cp "$SKILL_SRC" "$TARGET_CLAUDE/SKILL.md"
cp "$REPO_DIR/scripts/coze_search.py" "$TARGET_CLAUDE/scripts/coze_search.py"
chmod +x "$TARGET_CLAUDE/scripts/coze_search.py"

echo "==> Installing skill into OpenClaw:  $TARGET_OPENCLAW"
mkdir -p "$TARGET_OPENCLAW/scripts"
cp "$SKILL_SRC" "$TARGET_OPENCLAW/SKILL.md"
cp "$REPO_DIR/scripts/coze_search.py" "$TARGET_OPENCLAW/scripts/coze_search.py"
chmod +x "$TARGET_OPENCLAW/scripts/coze_search.py"

echo "==> Checking Python dependencies (httpx, python-dotenv, cryptography)"
python3 -c "import httpx, dotenv, cryptography" 2>/dev/null || {
    echo "    installing missing packages..."
    python3 -m pip install --user httpx python-dotenv cryptography
}

if [[ ! -f "$REPO_DIR/.env" ]]; then
    if [[ -f "$REPO_DIR/.env.example" ]]; then
        cp "$REPO_DIR/.env.example" "$REPO_DIR/.env"
        chmod 600 "$REPO_DIR/.env"
        echo ""
        echo "==> Created $REPO_DIR/.env from .env.example"
        echo "    *** Fill in your COZE_OAUTH_* and COZE_WORKFLOW_ID, then:"
        echo "        python3 $REPO_DIR/scripts/coze_search.py 'test query'"
        echo ""
    else
        echo "warning: no .env or .env.example found in $REPO_DIR" >&2
    fi
fi

echo ""
echo "==> Done. Quick smoke test:"
if [[ -f "$REPO_DIR/.env" ]]; then
    python3 "$REPO_DIR/scripts/coze_search.py" "P.O.P." --top-k 1 2>&1 | head -10 || true
else
    echo "    (skip — fill .env first to run a real query)"
fi