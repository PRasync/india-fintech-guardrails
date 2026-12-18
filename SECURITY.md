# Security

## What the skill runs

The skill ships two Python scripts. Both use the standard library only.

| Script | Reads | Writes | Network | Shell |
|---|---|---|---|---|
| `scripts/scan.py` | Text files in the folder you pass (skips its own folder, `.git`, `node_modules` and other build folders; skips files over 1.5 MB) | One JSON file you name with `--out` | None | None |
| `scripts/render_report.py` | The scanner JSON and an optional review JSON | `<out>.html` and `<out>.md` | None | None |

`tools/check_skill.py` enforces this in CI, and `tools/build.py --check` fails if any generated file differs from its sources: an import outside an allow-list, or a call to `eval`, `exec`, `os.system`, `subprocess`, sockets or file deletion, fails the build.

The scanner masks secrets, PAN-like values and long digit runs before it writes a snippet.

## Scans

| Scanner | Result (v0.3.0) |
|---|---|
| Cisco Skill Scanner 2.3.3, strict policy, static + behavioral | SAFE, 0 findings |
| detect-secrets (whole repo) | 0 findings |
| gitleaks | Runs in CI on every push and weekly |
| Snyk Agent Scan | Runs in CI when the `SNYK_TOKEN` secret is set |

## Report a vulnerability

Use GitHub's private vulnerability reporting (Security → Report a vulnerability). Please do not open a public issue for a security problem.

## Wrong or outdated rules

A wrong citation or an outdated rule is not a security issue, but it matters. Open an issue with the "Rule correction" template and link the official source.
