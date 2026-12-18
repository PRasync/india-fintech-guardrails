# Maintaining

## Versioning

`0.x` while in beta. After 1.0, semantic versioning:

| Change | Bump |
|---|---|
| New rule, new detector, new area, new citation | minor |
| Fixed citation, wording, false positive, bug | patch |
| Removed rule id, renamed id, changed scanner output format or CLI flags | major |

## Release

1. Set `version` (and `release_label`, or `null` after beta) in `catalog/meta.json`.
2. In `CHANGELOG.md`, rename `## Unreleased` to `## <version> — <date>`.
3. `python3 tools/build.py && python3 tools/check_skill.py && python3 -m unittest discover -s tests`
4. Merge to `main`, then either push a tag (`git tag v<version> && git push origin v<version>`) or open Actions → release → Run workflow on `main`.
5. The release workflow checks the tag matches, runs everything again, and publishes `india-fintech-guardrails.skill` and `AGENTS.md`. `npx skills` users get it with `npx skills update`; plugin users get it on their next marketplace update.

## Keep rules fresh

- Daily: `regulatory-watch` opens issues for new official items (see `docs/AUTOMATION.md`).
- Quarterly: re-read every source in `catalog/sources.json` whose `verified` date is older than 90 days. RBI updates consolidated directions in place, so check the "updated as on" date. Bump `verified`, fix what moved, release a patch.
- When an `upcoming` rule's `effective` date passes, change its status to `binding` and release.

## Protect main

Settings → Rules → Rulesets → New branch ruleset, target the default branch:
- Require a pull request before merging, with 1 approval and review from Code Owners.
- Require status checks to pass: the `ci` test jobs and the `security` jobs (they appear in the picker after their first run).
- Block force pushes.

Settings → Code security: turn on private vulnerability reporting, secret scanning and push protection.

## Watch adoption

| Signal | Where |
|---|---|
| Stars, forks, release downloads, traffic, referrers | Insights → Traffic, and the skills.sh page |
| Installs through `npx skills` | skills.sh page for the repo |
| Claude directory installs | claude.ai/directory/manage, once the listing is approved |
| Real use | Issues and pull requests from people you do not know; false-positive reports |

## Labels

`regulatory-change`, `needs-triage`, `agent-ready`, `regwatch-baseline` (created by the workflows), plus `false-positive`, `rules`, `enhancement` (issue templates). Mark easy items `good first issue`: examples for HIGH rules are a good start.
