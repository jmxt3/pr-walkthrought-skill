# Working on this repository

This repo ships one agent skill, `skills/pr-demo-walkthrough/`, to many assistants. Keep it portable.

- The skill must follow the Agent Skills spec (agentskills.io): `name` equals the folder name, description under 1,024 characters, SKILL.md body under 24,000 bytes and 500 lines (Antigravity truncates larger bodies). Put detail in `references/` and logic in `scripts/`.
- Do not use tool-specific placeholders such as `${CLAUDE_SKILL_DIR}` in SKILL.md; refer to files relative to the skill folder.
- Scripts must run with `--help`, fail with a clear message when a dependency is missing, and stay under 45 KiB / 800 lines each.
- After any change run `python3 tools/validate.py`, then `bash tools/package.sh` to rebuild `dist/`.
- Keep `version` identical in `skills/pr-demo-walkthrough/SKILL.md` (metadata), `.claude-plugin/plugin.json` and `.antigravity-plugin/plugin.json`, and add a CHANGELOG entry.
- To check the video pipeline end to end, rebuild the example: `cd examples/validate-orders && python3 ../../skills/pr-demo-walkthrough/scripts/build.py`.
