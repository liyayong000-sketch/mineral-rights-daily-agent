# Codex Workflow

This repository is structured so the implementation can be reviewed as Codex-authored code:

- Project scaffolding, source files, tests, Docker assets, and docs are generated in the repo.
- Fixture data is explicit JSON under `src/mineral_rights_agent/data`.
- Tests exercise core behavior without relying on external network state.
- The CLI path runs through the MCP client, not direct in-process function calls.

Suggested GitHub submission flow:

```powershell
git init
git add .
git commit -m "Implement MCP mineral rights daily agent"
git branch -M main
git remote add origin https://github.com/<your-user>/mineral-rights-daily-agent.git
git push -u origin main
```
