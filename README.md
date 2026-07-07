# Coze Knowledge Skill

A Claude Code / OpenClaw skill for querying an internal Coze knowledge base
(dataset `7613665239662690356`). No LLM in the retrieval loop — chunks come
straight from Coze's vector store via a retrieval-only workflow.

## How it works (one-paragraph version)

The skill instructs the agent to run `scripts/coze_search.py "<query>"`, which
signs an OAuth JWT, calls `POST https://api.coze.cn/v1/workflow/run` against
a Start → 知识库检索 → End workflow (workflow_id in `.env`), and prints the
returned chunks. The agent summarizes the chunks for the user.

## Repository layout

```
coze-knowledge-bridge/
├── SKILL.md                  ← AgentSkills-spec source of truth
├── coze_auth.py              ← OAuth JWT signing + token cache
├── scripts/
│   └── coze_search.py        ← CLI entry the agent runs
├── install.sh                ← Install into Claude Code + OpenClaw
├── .env.example              ← Template for credentials
├── .gitignore                ← Excludes .env and Python artifacts
└── README.md
```

## Distribution to teammates

### 1. Share the source

Pick one of:

- **Internal git repo** (recommended) — push to your internal GitLab/GitHub,
  teammates clone it. Versioned, auditable, easy to update.
- **Tarball** — `tar czf coze-knowledge-bridge.tgz coze-knowledge-bridge/`
  and share via Slack/email/IM. Single-shot, no version history.
- **Internal wiki page** — paste the source. Last resort; hard to update.

⚠️ **Never include `.env` in any shared artifact.** It is already in
`.gitignore` — keep it that way.

### 2. Each teammate runs install.sh

After cloning or extracting:

```bash
cd /path/to/coze-knowledge-bridge
./install.sh
```

This installs the skill into `~/.claude/skills/coze-knowledge/` and
`~/.openclaw/workspace/skills/coze-knowledge/` and verifies Python deps.

### 3. Each teammate fills their own `.env`

Two options for the OAuth JWT credentials — pick whichever fits your team:

#### Option A — shared workspace OAuth client (simplest for small teams)

If everyone is in the same Coze workspace and the workspace owner is OK
sharing the client, the owner shares their `.env` privately (1Password,
secure IM, etc.). Each teammate drops it into their local
`coze-knowledge-bridge/.env` and `chmod 600`.

⚠️ Risk: anyone with the private key can make API calls billed to that
workspace. Treat the file like a production password.

#### Option B — per-person OAuth client (more secure)

Each teammate:

1. Logs into https://www.coze.cn as themselves
2. Goes to OAuth JWT settings, creates a new client, downloads the PEM
3. Replaces `COZE_OAUTH_*` in their local `.env`

Each teammate's API usage is billed to their own Coze account. More setup,
better isolation.

#### Option C — Personal Access Token (easiest for one-off)

For quick tests without setting up OAuth JWT:

```bash
# in .env, replace COZE_AUTH_TYPE and the OAuth block:
COZE_AUTH_TYPE=pat
COZE_PAT=pat_your_personal_access_token_here
```

You'll also need to edit `coze_auth.py` to add a `get_pat_access_token()`
path (see TODO in that file). Not implemented by default — OAuth JWT is the
recommended path.

### 4. Each teammate also needs the workflow_id

The `COZE_WORKFLOW_ID` is shared (same workflow in the workspace). Put it
in the team's onboarding doc or the project's README/wiki. Ask the
workspace owner to share it.

## Verify

After install + `.env`:

```bash
python3 scripts/coze_search.py "your question"
# should print formatted chunks
```

Then in Claude Code or OpenClaw, ask:
> "查一下知识库里关于 X 的资料"

The agent should automatically run the script and summarize.

## Not supported

- **codex CLI** — no skill mechanism
- **Cursor** — no skill mechanism

For those tools, use the MCP-server variant (see git history or contact
the maintainer for a snapshot).

## Security

- `.env` is `chmod 600`, listed in `.gitignore`
- OAuth JWT rotates via https://www.coze.cn/open/oauth/pats
- Treat `COZE_OAUTH_PRIVATE_KEY` like a production password

## Cost

- Workflow execution: per Coze plan; the no-LLM workflow has zero token cost
- OAuth JWT signing: free (cached 15 min in `coze_auth.py`)
- Knowledge retrieval: not separately billed by Coze

## Maintenance

- `install.sh` re-runnable; safe to re-run after pulling new commits
- Update path: edit files → re-run `install.sh` on each teammate's machine
  (or have them pull and re-run)