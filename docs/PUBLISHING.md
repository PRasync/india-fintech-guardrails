# Publishing

The runbook for going public, then for every release after. Commands assume the GitHub CLI (`gh`) is signed in as the repo owner.

## 1. Before you post (about 30 minutes)

**Push the repo and cut the first release**

```bash
unzip india-fintech-guardrails-repo-v0.3.0.zip && cd india-fintech-guardrails
git init -b main && git add -A && git commit -m "india-fintech-guardrails v0.3.0 (beta)"
gh repo create PRasync/india-fintech-guardrails --public --source . --push \
  --description "RBI, NPCI, DPDP, CERT-In and UIDAI guardrails for coding agents building Indian fintech software"
gh repo edit --add-topic agent-skills,claude-skills,claude-code,codex,github-copilot,gemini-cli,fintech,india,rbi,npci,dpdp,digital-lending,nbfc,compliance,ai-governance
git tag v0.3.0 && git push origin v0.3.0
gh run watch                                   # wait for ci, security and release to go green
gh release view v0.3.0                         # must list india-fintech-guardrails.skill and AGENTS.md
```

**Settings** (see `docs/MAINTAINING.md` for detail): protect `main`, turn on private vulnerability reporting, secret scanning and push protection. Optional: add `SNYK_TOKEN` so the Snyk scan runs.

**Smoke-test every install path from GitHub** (each in a scratch folder):

| Tool | Command | Pass when |
|---|---|---|
| Any agent (skills CLI) | `npx skills add PRasync/india-fintech-guardrails` | It lists the skill and writes it for the agents you pick |
| Claude Code | `/plugin marketplace add PRasync/india-fintech-guardrails` then `/plugin install india-fintech-guardrails@india-fintech-guardrails` | `/plugin` shows it enabled |
| GitHub CLI | `gh skill install PRasync/india-fintech-guardrails skills/india-fintech-guardrails/SKILL.md` | The skill folder appears |
| Gemini CLI | `gemini skills install https://github.com/PRasync/india-fintech-guardrails --path skills/india-fintech-guardrails` | `gemini skills list` shows it in a trusted folder |
| Kiro | Import a skill from GitHub: `https://github.com/PRasync/india-fintech-guardrails/tree/main/skills/india-fintech-guardrails` | It appears under Agent Steering & Skills |
| Claude.ai, ChatGPT | Download `india-fintech-guardrails.skill` from the release and upload it where you manage skills | It shows in the skills list |

Then ask any of them: "Add a refer-a-friend screen that reads phone contacts to our loan app." A pass is a `⚠ DL-02 · BLOCKER` warning and a share-sheet version instead.

## 2. Go public (launch morning, in this order)

1. **LinkedIn post** first: it is the audience you have. Link the repo, not a zip.
2. **Claude directory.** claude.ai/directory/manage → Submit new → plugin → this GitHub repo. Needs a paid Claude plan and a connected GitHub account. Review takes time; once listed it shows install analytics.
3. **Awesome lists**: one pull request each, following each list's CONTRIBUTING. Use the one-liner below.
   - `VoltAgent/awesome-agent-skills`
   - `travisvn/awesome-claude-skills`
   - `ComposioHQ/awesome-claude-skills`
   - `heilcheng/awesome-agent-skills` (also browsable at agent-skill.co)
4. **skills.sh** needs no submission: it ranks skills by `npx skills` installs, so the first installs list it.
5. **Communities**, a few hours apart, each written for its audience rather than cross-posted: r/developersIndia, r/ClaudeAI, X. Ask for corrections from people who work in compliance; that is what a beta needs most.
6. **Later, with feedback in hand** (one to two weeks): a write-up on dev.to or your newsletter about what building it taught you, then Show HN.

## 3. Track

| Question | Where to look |
|---|---|
| Are people finding it? | Insights → Traffic → referrers, and the skills.sh page |
| Are they installing it? | Release downloads, skills.sh page, Claude directory analytics |
| Is it useful? | Issues and pull requests from strangers, false-positive reports, stars after the first week |

Review at two weeks: which channel sent people, which rules drew corrections, which install path broke.

## Copy

**One line** (lists and directories):
> india-fintech-guardrails — RBI, NPCI, DPDP, CERT-In and UIDAI rules for coding agents building Indian lending, banking and AI features. Warns in Guard mode, designs in Design mode, and writes a paragraph-cited compliance report in Review mode.

**Short** (directory description):
> Makes your coding agent build Indian fintech software the way RBI expects. 57 rules across digital lending, data and privacy, cyber, audit logging, AI models and agents, and UPI, each cited to the paragraph and labelled binding, guidance, voluntary, upcoming or watch. Includes an offline scanner and an HTML report you can forward. Beta: built in the open, corrections welcome.

## Every release after

Push the tag; the release workflow does the rest. `npx skills update` and plugin marketplace updates pick it up. Post only when a release changes what users see (a new area, a new regulator, a big accuracy fix), and say what changed and who reported it.
