# AGENTS.md

Guidance for AI agents working in this repository.

## What this repository is

This is a **GitHub profile README** repository (`deepakkumargour/deepakkumargour`). GitHub displays `README.md` on the owner's profile page. There is no application server, frontend, backend, database, or test suite in this repo.

## Development workflow

1. Edit `README.md` (markdown only).
2. Commit and push to `main` (or merge via PR).
3. Verify on GitHub: https://github.com/deepakkumargour

## Commands

| Task | Command |
|------|---------|
| View README | `cat README.md` |
| Check git status | `git status` |
| Fetch remote | `git fetch origin main` |
| View repo on GitHub | `gh repo view deepakkumargour/deepakkumargour` |
| Verify remote README | `curl -s https://raw.githubusercontent.com/deepakkumargour/deepakkumargour/main/README.md` |

There are no `lint`, `test`, `build`, or `dev` scripts. Do not run `npm install`, `pip install`, or Docker unless new project files are added.

## Environment variables

None required.

## Cursor Cloud specific instructions

- **No dependency install step**: The VM update script is a no-op (`true`). Do not add package installs until the repo contains a real application (e.g. `package.json`, `pyproject.toml`).
- **No services to start**: Nothing listens on a local port. End-to-end validation is git sync + GitHub API/raw README fetch, not a running dev server.
- **GitHub CLI**: `gh` is available and authenticated for this environment; use it to inspect the remote repo and PRs.
- **If this repo grows**: When application code is added, update this file and the VM update script with the correct install command (e.g. `npm install`, `uv sync`) and document how to run lint/test/dev here.
