# Contributing

Thank you for helping. Two rules hold everything up: every rule traces to an official paragraph, and every detector earns its place without adding noise.

## Layout

```
skills/india-fintech-guardrails/     the skill (only this folder ships)
  SKILL.md                           what the agent reads first
  references/*.md                    area guides; rules table and rule details are generated
  AGENTS.md, metadata.json           generated
  scripts/                           scan.py, render_report.py, rules.json (generated)
  assets/                            templates
rules/<ID>.md                        one rule per file: the source of truth
catalog/                             sources, detectors, signals, watch list, version
tools/                               build, lint, package, regulatory watch
tests/  docs/                        tests, guides
```

How to change a rule, add a source or tune a detector, with the exact commands, is in [AGENTS.md](AGENTS.md). It is written for people and coding agents alike.

## Good first contributions

- **Examples for HIGH rules.** Add `## Incorrect` and `## Correct` code to a `rules/<ID>.md` that has none. Keep each under 25 lines and realistic.
- **False positives.** Open an issue with the "False positive" template: the detector id (such as `D-CY10-SECRET`), the line, and why it is not an issue. Remove anything private.
- **Rule corrections.** Use the "Rule correction" template with the official link and the date you read it.

## Pull requests

- Run `python3 tools/build.py`, `python3 tools/check_skill.py` and `python3 -m unittest discover -s tests` before you push. CI runs the same.
- Credential-shaped test strings are assembled at run time with `build_fixture.fake(...)`. Never commit them literally.
- For detector changes, run the scanner on at least one real lending or banking repo before and after, and report the counts in the pull request, not the findings.
- Plain English, short sentences. Name the rule id in every warning. Label guidance as guidance.
