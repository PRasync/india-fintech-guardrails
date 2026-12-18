# Automation

Three jobs. Each is off until you switch it on, and none can change `main` without you.

```
official pages ──▶ regulatory-watch ──▶ issue (regulatory-change, needs-triage)
                    weekdays, no model         │
                                               ▼  you read it, then add the agent-ready label   ← human 1
                                  claude-rule-update ──▶ pull request (rules/, catalog/, CHANGELOG)
                                   Claude drafts                 │
                                                                 ▼  you review and merge (CODEOWNERS)   ← human 2
                                                       tag v0.x.y ──▶ release ──▶ .skill + AGENTS.md   ← human 3
```

## Switch on

| Job | Settings → Secrets and variables → Actions | First run |
|---|---|---|
| `regulatory-watch` | Variable `REGWATCH_ENABLED` = `true` | Actions → regulatory-watch → Run workflow, tick **seed**. It records today's items in one baseline issue so they are not opened again. |
| `claude-rule-update` | Variable `CLAUDE_AUTOMATION_ENABLED` = `true`; secret `ANTHROPIC_API_KEY` (an API key from console.anthropic.com) | Add `agent-ready` to a triaged issue. |

The Claude job uses `anthropics/claude-code-action@v1`. To bill a Claude subscription instead of the API, create a token with `claude setup-token`, store it as `CLAUDE_CODE_OAUTH_TOKEN`, and swap the `anthropic_api_key` line for `claude_code_oauth_token: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}`. Check the action's README for input changes before you switch it on.

## Safety

- The watcher only reads fixed official URLs from `catalog/watch.json` and opens issues. It cannot edit code.
- Claude runs only after a maintainer adds `agent-ready`. Only people with triage access can add labels, so a stranger's issue cannot start it.
- The prompt passes the issue number, not its text, and tells Claude to treat the issue as data. Its tools are limited to editing files, running the build, lint and tests, git on its own branch, and opening a pull request. It cannot merge.
- Protect `main` (see `docs/MAINTAINING.md`): pull request required, CODEOWNERS review, checks must pass. That is the real gate.
- State lives in issues, not commits, so the watcher never needs to push.

## Tune

- Add a page: append to `feeds` in `catalog/watch.json` (`rss` or `html`). Set `checked` once you have seen it work in the job log.
- Too noisy: tighten `topics` terms or add to `out_of_scope`. Missing items: add terms. Tests in `tests/test_tools.py` cover the matching.
- Turn a job off: set its variable to `false`, or disable it under Actions.

## Cost

The watcher is free on public repositories (GitHub Actions minutes). Claude runs cost API usage per pull request drafted. `--max-turns 40` caps a run.
