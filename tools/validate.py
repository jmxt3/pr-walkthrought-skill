#!/usr/bin/env python3
"""Validate this repository against the Agent Skills spec and the limits of the tools it targets.

  python3 tools/validate.py            # exit 0 = no errors (warnings are printed but allowed)

Checks: SKILL.md frontmatter (agentskills.io rules), Antigravity size limits (24,000-byte body,
45 KiB / 800 lines per file read), links to bundled files, script shebangs, JSON validity,
and that the Claude Code and Antigravity plugin manifests agree with the skill.
"""
import json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
errors, warnings = [], []
def err(m): errors.append(m)
def warn(m): warnings.append(m)
def rel(p): return os.path.relpath(p, ROOT)

def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m: return None, text
    raw, body = m.groups()
    try:
        import yaml
        return yaml.safe_load(raw) or {}, body
    except ImportError:
        data, key = {}, None
        for line in raw.splitlines():
            if re.match(r"^\S[^:]*:", line):
                key, _, val = line.partition(":"); key = key.strip(); val = val.strip()
                data[key] = {} if val == "" else val.strip('"')
            elif key and line.startswith("  ") and isinstance(data.get(key), dict):
                k, _, v = line.strip().partition(":"); data[key][k.strip()] = v.strip().strip('"')
        return data, body

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
skills_dir = os.path.join(ROOT, "skills")
skills = sorted(d for d in os.listdir(skills_dir) if os.path.isfile(os.path.join(skills_dir, d, "SKILL.md")))
if not skills: err("no skills/<name>/SKILL.md found")
versions = {}

for name in skills:
    sdir = os.path.join(skills_dir, name); path = os.path.join(sdir, "SKILL.md")
    text = open(path, encoding="utf-8").read()
    fm, body = frontmatter(text)
    if fm is None: err(f"{rel(path)}: missing YAML frontmatter"); continue
    n = fm.get("name", "")
    if not NAME_RE.match(str(n)) or len(str(n)) > 64: err(f"{rel(path)}: invalid name '{n}' (lowercase letters, digits, single hyphens, max 64)")
    if n != name: err(f"{rel(path)}: name '{n}' must match folder '{name}'")
    d = str(fm.get("description", ""))
    if not 1 <= len(d) <= 1024: err(f"{rel(path)}: description must be 1-1024 characters (is {len(d)})")
    if "<" in d or ">" in d: warn(f"{rel(path)}: angle brackets in description are escaped by some clients")
    if "compatibility" in fm and not 1 <= len(str(fm["compatibility"])) <= 500: err(f"{rel(path)}: compatibility must be 1-500 characters")
    meta = fm.get("metadata", {}) or {}
    if not isinstance(meta, dict) or not all(isinstance(v, str) for v in meta.values()): err(f"{rel(path)}: metadata must map strings to strings (quote numbers)")
    versions[f"{rel(path)} metadata.version"] = meta.get("version") if isinstance(meta, dict) else None
    known = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
    for k in fm:
        if k not in known: warn(f"{rel(path)}: frontmatter field '{k}' is not in the open spec (tool-specific)")
    b = len(body.encode("utf-8"))
    if b > 24000: err(f"{rel(path)}: body is {b} bytes; Antigravity truncates preloaded bodies over 24,000")
    if body.count("\n") > 500: err(f"{rel(path)}: body has {body.count(chr(10))} lines; the spec recommends under 500")
    # links and bundled paths
    for target in re.findall(r"\]\(([^)#\s]+)\)", body):
        if not re.match(r"^[a-z]+://", target) and not os.path.exists(os.path.join(sdir, target)): err(f"{rel(path)}: broken link {target}")
    for target in set(re.findall(r"`?((?:scripts|references|assets|agents)/[\w.\-/]+\.\w+)", body)):
        if "*" not in target and not os.path.exists(os.path.join(sdir, target)): err(f"{rel(path)}: mentions missing file {target}")
    # every bundled file
    for dp, _, files in os.walk(sdir):
        for f in files:
            p = os.path.join(dp, f)
            if f in (".DS_Store",) or "__pycache__" in p: err(f"{rel(p)}: junk file, remove it"); continue
            try: t = open(p, encoding="utf-8").read()
            except UnicodeDecodeError: continue
            size, lines = len(t.encode("utf-8")), t.count("\n")
            if size > 46080 or lines > 800: warn(f"{rel(p)}: {size} bytes / {lines} lines exceeds one Antigravity read (45 KiB / 800 lines)")
            if f.endswith(".json"):
                try: json.loads(t)
                except ValueError as e: err(f"{rel(p)}: invalid JSON ({e})")
            if p.startswith(os.path.join(sdir, "scripts")) and f.endswith((".sh", ".py")) and not t.startswith("#!"): err(f"{rel(p)}: script needs a shebang")
    oy = os.path.join(sdir, "agents", "openai.yaml")
    if os.path.exists(oy):
        for icon in re.findall(r'icon_\w+:\s*"([^"]+)"', open(oy).read()):
            if not os.path.exists(os.path.join(sdir, icon)): err(f"{rel(oy)}: icon not found {icon}")

# plugin manifests
def load(p):
    try: return json.load(open(os.path.join(ROOT, p)))
    except FileNotFoundError: return None
    except ValueError as e: err(f"{p}: invalid JSON ({e})"); return None
cp, cm, ap = load(".claude-plugin/plugin.json"), load(".claude-plugin/marketplace.json"), load(".antigravity-plugin/plugin.json")
if cp:
    versions[".claude-plugin/plugin.json version"] = cp.get("version")
    if not NAME_RE.match(cp.get("name", "")): err(".claude-plugin/plugin.json: invalid name")
if cm:
    for k in ("name", "owner", "plugins"):
        if k not in cm: err(f".claude-plugin/marketplace.json: missing '{k}'")
    for e in cm.get("plugins", []):
        if cp and e.get("name") != cp.get("name"): err(".claude-plugin/marketplace.json: entry name must equal plugin.json name")
        src = e.get("source")
        if isinstance(src, str) and (".." in src or not os.path.isdir(os.path.join(ROOT, src))): err(f".claude-plugin/marketplace.json: bad source {src}")
if ap:
    allowed = {"$schema", "name", "displayName", "description", "version", "disabled", "logo", "suggestedPrompts", "skills", "author", "homepage", "repository", "license", "keywords", "extensions"}
    for k in ap:
        if k not in allowed: err(f".antigravity-plugin/plugin.json: field '{k}' is not allowed by the schema")
    if not NAME_RE.match(ap.get("name", "")): err(".antigravity-plugin/plugin.json: invalid name")
    if len(ap.get("suggestedPrompts", [])) > 3: err(".antigravity-plugin/plugin.json: at most 3 suggestedPrompts")
    if ap.get("logo") and not os.path.exists(os.path.join(ROOT, ap["logo"])): err(f".antigravity-plugin/plugin.json: logo not found {ap['logo']}")
    versions[".antigravity-plugin/plugin.json version"] = ap.get("version")
vals = {v for v in versions.values() if v}
if len(vals) > 1: err("versions disagree: " + ", ".join(f"{k}={v}" for k, v in versions.items()))

for w in warnings: print("warning:", w)
for e in errors: print("ERROR:  ", e)
print(f"{len(skills)} skill(s), {len(errors)} error(s), {len(warnings)} warning(s)" + (f", version {vals.pop()}" if len(vals) == 1 else ""))
sys.exit(1 if errors else 0)
