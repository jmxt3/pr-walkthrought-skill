# Install in Google Antigravity

Antigravity (App, CLI and IDE) reads skills in the open Agent Skills format, so `pr-demo-walkthrough` works as is. There are two ways to add it. Pick **one**: if you use both, Antigravity lists the skill twice.

| Method | Best for | Lands in |
|---|---|---|
| **A. Plugin, with the `agy` CLI** (recommended) | Install, list, disable and remove it with Antigravity's own commands | `~/.gemini/config/plugins/pr-demo-walkthrough/` |
| **B. Plain skill folder** | No `agy` CLI, or committing the skill into a repository for your team | `~/.gemini/config/skills/` or `<repo>/.agents/skills/` |

The `agy` CLI has no `skill install` subcommand. Skills arrive inside a plugin (`agy plugin install`) or by being placed in a skills folder. This repository is both: `.antigravity-plugin/plugin.json` makes the repo root an Antigravity plugin, and `skills/pr-demo-walkthrough/` is the skill inside it.

## A. Install as a plugin with `agy`

You need the Antigravity CLI (`agy`). If you have the Antigravity App, the CLI comes from the same download page: https://antigravity.google/download.

### From GitHub

```bash
agy plugin install https://github.com/OWNER/PR-walkthrough-skill
agy plugin list
```

`agy plugin list` should show something like:

```text
- pr-demo-walkthrough (enabled, 1.0.0)
    Source:     https://github.com/OWNER/PR-walkthrough-skill
    Components: 1 skill
```

### From a local clone

```bash
git clone https://github.com/OWNER/PR-walkthrough-skill.git
agy plugin validate ./PR-walkthrough-skill      # optional check, see the note below
agy plugin install ./PR-walkthrough-skill
```

Or let the repository's installer run those commands for you (it validates, installs, lists, and removes a plain folder copy from method B if one exists, so the skill isn't listed twice):

```bash
cd PR-walkthrough-skill
./install.sh --agy                 # or, without cloning:
curl -fsSL https://raw.githubusercontent.com/OWNER/PR-walkthrough-skill/main/install.sh | bash -s -- --agy
```

About `agy plugin validate`: this repository also ships files for other assistants (`.claude-plugin/`, the root `AGENTS.md`). Antigravity ignores them and reports them as warnings, which is expected for multi-tool repositories. Run `validate` without `--strict`; it only fails on real errors.

### Inside an `agy` session

From the interactive CLI you can do the same without leaving the session:

```text
/plugin install ./PR-walkthrough-skill      # local folder
/plugin list
/skills                                     # pr-demo-walkthrough should be listed
/skills reload                              # if you installed while the session was running
```

`/plugin` on its own opens the Plugins Manager (Discover and Installed tabs).

### Antigravity App and IDE

Plugins installed with the CLI show up in the App automatically (they are synced across surfaces). Check **Customizations > Installed**. Open the plugin card for its three starter prompts, or disable or uninstall it from the ⋮ menu. In the Antigravity IDE, open the **Customizations** menu in the agent side panel.

To install without the CLI, copy the whole repository folder into `~/.gemini/config/plugins/` (all workspaces) or into `<workspace>/.agents/plugins/` (one project).

### Manage it

```bash
agy plugin list                                  # state, version, components
agy plugin disable pr-demo-walkthrough           # keep it installed but off
agy plugin enable pr-demo-walkthrough
agy plugin uninstall pr-demo-walkthrough         # or: ./install.sh --agy --uninstall
```

To update to a newer version, uninstall, then install again from GitHub or from an updated clone.

### Already installed it in Claude Code?

If you added this repository as a Claude Code plugin, Antigravity can import it:

```bash
agy plugin import claude
```

## B. Install the plain skill folder

### For you (all workspaces)

```bash
./install.sh --tool antigravity
```

This copies `skills/pr-demo-walkthrough/` to `~/.gemini/config/skills/pr-demo-walkthrough/`. That folder is read by the App, the IDE and the CLI (older installs also read `~/.gemini/antigravity/skills/`). Manual equivalent:

```bash
mkdir -p ~/.gemini/config/skills
cp -R skills/pr-demo-walkthrough ~/.gemini/config/skills/
```

### For a project (commit it so your team gets it)

```bash
./install.sh --project ~/code/my-app --tool antigravity
```

This writes `~/code/my-app/.agents/skills/pr-demo-walkthrough/`. Antigravity reads `.agents/skills/` in the workspace and in each parent folder up to the repository root. The same folder also works for Codex, Gemini CLI and Cursor.

Remove it with `./install.sh --uninstall --tool antigravity` (add `--project <repo>` for a project install).

## Use it

1. Check the local tools once: `bash ~/.gemini/config/skills/pr-demo-walkthrough/scripts/doctor.sh`. For a plugin install the path is `~/.gemini/config/plugins/pr-demo-walkthrough/skills/pr-demo-walkthrough/scripts/doctor.sh`.
2. Start a new conversation and type `/pr-demo-walkthrough`, or just ask: "Make a demo walkthrough of my current branch."
3. The skill runs shell commands (Playwright, ffmpeg, Python). Approve them when Antigravity asks, or allow them in your permission settings.

## Troubleshooting

| Problem | Fix |
|---|---|
| The skill does not appear | Start a new conversation, or run `/skills reload` in the CLI. Confirm with `/skills` or `agy plugin list`. |
| It appears twice | You installed both a plugin and a folder copy. Remove one: `./install.sh --uninstall --tool antigravity` or `agy plugin uninstall pr-demo-walkthrough`. |
| `agy plugin install` from GitHub fails | Check that the repository is public, or that `git clone` works for you. Otherwise install from a local clone path. |
| `agy plugin validate` shows warnings | Expected for this multi-tool repository; only errors matter. |
| Commands are blocked by the sandbox | The video build needs a browser and ffmpeg. Allow those commands, or run `python3 build.py` yourself in the walkthrough folder. |
