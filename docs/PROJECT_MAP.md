# PROJECT MAP

## Canonical read order

1. `README.md` — entry point and current project shape.
2. `docs/WORKING_CHECKLIST.md` — hard operating contract for this task.
3. `docs/PROJECT_SYNC_STATUS.md` — real local vs server sync state.
4. `docs/core/STATUS.md` — current status and live constraints.
5. `docs/core/CLEANUP_CHECKLIST.md` — what is already cleaned and what remains to clean.
6. `docs/core/LEGACY_RUNTIME_INVENTORY.md` — active legacy runtime dependencies that cannot be removed yet.
7. `docs/core/RUNTIME_CLEANUP_POLICY.md` — post-switch runtime cleanup order.
8. `docs/core/ARCHIVE_POLICY.md` — what archive may and may not contain.
9. `docs/core/AI_CONNECTOR_MODEL.md` — how per-trainer AI accounts connect to one product core.
10. `docs/core/DOCUMENTATION_STANDARD.md` — how OpenClaw and Codex must create and maintain docs.
11. `docs/core/REQUIREMENTS_FROM_CALL.md` — product requirements from Sergey call.
12. `docs/core/MVP_RUNTIME_STATUS.md` — actual runtime and production state.
13. `docs/core/BOT_ACCEPTANCE.md` — expected bot behavior.
14. `docs/core/ARCHITECTURE_TARGET.md` — target server architecture.

## Folders

- `docs/core/` — current canonical docs.
- `docs/context/` — source context and design references.
- `docs/proof/` — deployment and test proofs.
- `docs/archive/` — old planning and historical run artifacts.
- `bot_ai/` — canonical AI-bot layer prepared for production runtime.
- `src/` — current legacy runtime bot.
- `backend/` — API, exports, data.
- `app/` — web panel.
- `templates/` — production export template.
- `assets/templates/` — old and reference trainer spreadsheets.
- `assets/samples/` — sample exported files.
- `scripts/build/` — build helpers for spreadsheet artifacts.
- `data/` — auxiliary data and UAT artifacts.

## Token hygiene

- Start with `README.md` only.
- Open `docs/*` selectively by task.
- Do not read `docs/proof/*` or `docs/archive/*` unless the task is about deployment history or old decisions.
