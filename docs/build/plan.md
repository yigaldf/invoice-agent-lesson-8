# Build plan — Invoice Agent, lesson 8 bonus (kickoff 2026-12-27)

AIDO lesson 8 ("Agentic Engineering") bonus: one repo that shows parts 1–4 of the lesson
(design, place, manage, test/eval) on the invoice agent built in lesson 6
(https://github.com/yigaldf/agents-lesson-6). Deployment is lesson 9 and is out of scope.

## Decisions closed at kickoff
- Product → the lesson 6 invoice agent, re-planned as a hosted product (Yigal, 2026-12-27)
- Repo visibility → public (Yigal, 2026-12-27)
- Language → Python 3.12; docs in Hebrew (course audience), code and comments in English (default)
- Model calls → Anthropic Python SDK; Haiku 5.5 classifies, Sonnet 5.5 extracts (carried over from lesson 6)
- Tests → pytest, model always mocked (default)
- Evals → cases.yaml + exact grader; run only when ANTHROPIC_API_KEY is available (default; no key is read here)
- Work flow → one branch and one PR per phase, merged when CI is green, branches kept (lean-product-build contract)

## Phases
| # | Phase | Visible result | Depends on | Est. wall | Agents |
|---|---|---|---|---|---|
| 0 | Kickoff | plan/status/journal, repo on GitHub | — | 10m | 0 |
| 1 | Design | docs/spec.md, docs/architecture.md (components, flows, storage, decisions) | 0 | 25m | 0 |
| 2 | Place | architecture.md §hosting/sizing/limits/secrets, .env.example, limits code | 1 | 20m | 0 |
| 3 | Manage | practice.md, CLAUDE.md, issue/PR templates, labels, milestones, issues, project board | 1 | 20m | 0 |
| 4 | Test/Eval | invoice_agent/ core, tests/, evals/, CI gate, branch protection | 2,3 | 40m | 0 |

## Parallelism map
- All phases are small and share architecture.md → serial, main thread only.

## Deferred (not in this version)
- Deployment (Railway service, cron, health check, runbook.md) — lesson 9
- Gmail client and Postgres store implementations — only interfaces + schema.sql here
- Dashboard UI — described in the spec, not built
