@AGENTS.md

## Claude Code only

- dstack skills come from the `dx` plugin (`/dx:<skill>`); domain skills from `dinxnai` (`/dinxnai:<skill>`).
- Bulk reading goes to the `dx:scout` subagent to save usage; reviews fall back to `dx:reviewer` when Codex is unavailable.
- Use the Chrome DevTools MCP (see `.mcp.json`) for verify-app.
