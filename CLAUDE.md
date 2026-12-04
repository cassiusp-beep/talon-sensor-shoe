Read `AGENTS.md` first. It is the shared guide for every agent on this project (Claude Code and Antigravity both use it).

Claude Code specifics:
- Subagents live in `.claude/agents/`. Use `gap-questioner` at the start of each part, `fab-prompt-tailor` before delegating, `design-critic`, `antislop` and `good-quality` after every render (run the `review-round` skill in `.claude/skills/`), `ergonomics-fit` and `electronics-integration` before any placement, pod, strap, insert or sole-thickness decision, `truth-keeper` before any report or push and whenever a mistake happens.
- Subagents can't ask Cassius directly; they return questions. The main session asks them with AskUserQuestion.
- Append to `docs/LOG.md` when a step finishes, so another tool can take over if usage runs out.
