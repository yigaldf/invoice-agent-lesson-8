# Build status

| Phase | PR | Result | Tests | Estimate | Notes |
|---|---|---|---|---|---|
| 0 Kickoff | — (initial commit) | plan, journal, public repo | — | 10m | |
| 1 Design | #1 | spec.md, architecture.md §1–5 | — | 25m | |
| 2 Place | #2 | architecture.md §6–9, .env.example, schema.sql, limits.py | 6 | 20m | venv cannot live under a path with ':' → scratch venv |
| 3 Manage | #19 | practice.md, CLAUDE.md, templates, 4 milestones, 16 tickets | 6 | 20m | |
| 4a Core | #20 (closes #3–#9) | parsing, validate, dedup, model, pipeline | 57 | 40m | budget rule sabotage-checked |
| 4b Evals + gate | #21 (closes #10–#12) | 10 eval cases, grader, history, CI | 63 | 20m | CI green; evals skipped (no API key secret) |
| 4c Protect main | this PR (closes #13) | main: PR + `tests` required, admins included | 63 | 5m | |
| Board | this PR | [GitHub Project](https://github.com/users/yigaldf/projects/2): 16 tickets, 11 Done / 5 Todo, public, linked to the repo | 63 | 5m | made in the web UI (gh token has no `project` scope) |
