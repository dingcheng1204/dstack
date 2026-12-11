# dstack

**English** · [繁體中文](#繁體中文)

dstack is an AI development workflow for **solo developers and small teams (2–3 people)** building small-to-medium full-stack web apps (Vite + React + TypeScript, Supabase, Vercel). It ships as a Claude Code plugin, and the same skills work in Codex CLI.

It rests on three ideas:

1. **Claude Code writes, Codex reviews.** The model that wrote the code never approves it; review always goes to a different model family.
2. **No evidence, not done.** "Done" means the check command passed *and* the behavior was observed on the real surface (screenshots, console output, database rows).
3. **Rules live in structure.** If a type, an ESLint rule, CI or a hook can stop a mistake, it does not go in a prompt.

The design is inspired by [pstack](https://github.com/cursor/plugins/tree/main/pstack) (Lauren Tan / poteto), keeping only what fits solo development and Claude Pro / ChatGPT Plus usage limits. See [docs/design.md](docs/design.md) for what was kept, simplified or dropped.

```mermaid
flowchart LR
    R[Request] --> M["/dx:ding-mode<br/>pick a playbook"]
    M --> U["Understand<br/>how / why"]
    U --> D["Design<br/>architect"]
    D --> B["Build<br/>tdd + hooks"]
    B --> V["Verify<br/>verify-app screenshots"]
    V --> X["Codex review<br/>cross-review"]
    X -- reproducible findings --> B
    X --> S["Open PR<br/>ship + Vercel preview"]
    S --> H{You review evidence and merge}
    H --> C["correct<br/>mistakes become lint / CI"]
    C -. stronger environment .-> M
```

---

## Tickets to PRs, unattended

dstack also works **while you are away from the keyboard**. A teammate (a user, QA, a PM) files a Jira ticket or a GitHub issue. When it gets the `ai-fix` label, GitHub Actions runs two agents one after the other: an **author** that writes the change and its tests and opens a PR, and an independent, read-only **verifier** that reviews the diff and checks the change by hand: in a real browser for a web app, with `curl` for an API, by running the program for a CLI or desktop app. A plain-shell gate labels the PR `needs-human-check` when anything is missing. The project's end-to-end tests run **once**, where they mean the most (for a Vercel app: on the preview). You read the evidence, open the preview and decide whether to merge.

```mermaid
flowchart TB
    subgraph ASK["① Someone asks"]
        direction LR
        JT["Jira ticket<br/>+ label ai-fix"]
        GI["GitHub issue<br/>+ label ai-fix / @claude"]
    end
    JT -- "Jira Automation:<br/>POST …/dispatches {key}" --> CALL
    GI -- "GitHub event" --> CALL
    CALL["② Project caller ai-issue.yml<br/>one run per ticket, calls dstack@vX"]
    subgraph AUTHOR["③ Author job · about 5 min · GitHub VM"]
        direction TB
        A1["check secrets, read .dstack.yml,<br/>fetch the ticket as untrusted data"]
        A3{"ticket clear?"}
        A4["failing test first → change<br/>→ every CI check passes<br/>→ end-to-end specs for the change"]
        A5["push ai/KEY-…, open the PR,<br/>reply on the ticket"]
        A1 --> A3
        A3 -- yes --> A4 --> A5
        A3 -- no --> Q["questions on the ticket;<br/>the answer starts a new run"]
    end
    CALL --> AUTHOR
    AUTHOR --> PR(["④ PR  KEY: … by claude[bot]"])
    PR --> CI["CI · GitHub VM<br/>fast checks: types, lint,<br/>format, unit tests, build"]
    PR --> E2E["End-to-end tests · once<br/>Vercel app: on the preview URL<br/>(deployed-e2e.yml)<br/>other apps: app-e2e.yml or the verify job"]
    subgraph VERIFY["⑤ Verify job · about 3–4 min · GitHub VM"]
        direction TB
        V2["read-only Claude: review the diff,<br/>does it match the ticket?"]
        V3["check it by hand on localhost:<br/>web → browser + screenshots<br/>service → curl · cli/desktop → run it"]
        V4["VERDICT approve / changes-requested<br/>+ summary with evidence and cost"]
        V2 --> V3 --> V4
    end
    PR --> VERIFY
    VERIFY --> GATE{"⑥ Gate (plain shell)<br/>no verdict? changes requested?<br/>change without evidence?"}
    GATE -- "any yes" --> NH["label needs-human-check<br/>+ the reasons"]
    GATE -- "all no" --> OK["no label"]
    E2E -- "fails on an AI PR" --> TF["label tests-failed<br/>+ comment + Jira"]
    NH --> YOU
    OK --> YOU
    CI --> YOU
    E2E --> YOU
    TF --> YOU
    YOU{"⑦ You: read the evidence,<br/>open the preview, merge"}
    YOU -- "merge" --> PROD["main → production"]
    YOU -- "change request on the ticket<br/>or @claude on the PR" --> RE["a new run on the same PR<br/>(back to ②)"]
```

**Step by step**

1. **Ask.** In Jira, add the label `ai-fix` to a ticket: an Automation rule sends GitHub a web request carrying only the ticket key. In GitHub, add `ai-fix` to an issue or write `@claude` in a comment.
2. **Start.** The project's ~20-line caller workflow decides whether the event is for dstack, keeps one run per ticket at a time, and calls dstack's reusable workflow at a pinned version.
3. **Author job** (a fresh GitHub-hosted VM, about 5 minutes). It stops early if a secret is missing, reads the project settings in `.dstack.yml`, and fetches the ticket and its comments into a file treated as data, not instructions. Then Claude follows the `issue` playbook: unclear ticket → up to three questions on the ticket, and stop; otherwise a failing test first, the change, every check CI will run, end-to-end specs for anything visible, a push to its own `ai/<KEY>-…` branch, and a PR with the evidence and a checklist for the verifier. It does not do the verifier's job (no screenshots as evidence); for a short effect it only writes down how to catch it. Its summary goes back on the ticket.
4. **PR, CI and the end-to-end tests.** Because the PR comes from the Claude GitHub App, the project's CI runs on it. The end-to-end tests run once: in the project workflow named by `e2e_workflow` (for a Vercel app, `deployed-e2e.yml` tests the preview's real URL once Vercel has built it; for an exe, `app-e2e.yml` tests it on a Windows runner), or, without one, in the verify job. A failure on an AI PR adds the label `tests-failed` and tells the Jira ticket. All of this runs at the same time as step 5, which does not wait for it.
5. **Verify job** (about 3–4 minutes when the tests run elsewhere). A second Claude that did not write the change, and cannot edit files, reviews the diff, checks it against the ticket, and checks the change by hand on `localhost` inside the runner, the way the app kind says (below). It posts `VERDICT: approve` or `changes-requested`. One summary comment shows the screenshots and evidence of both agents and the estimated cost.
6. **Gate.** A plain shell step labels the PR `needs-human-check`, with the reasons, if there is no verdict, the verdict asks for changes, the end-to-end tests failed in this job, or files under `ui_paths` changed without evidence. The verdict also goes back on the Jira ticket.
7. **You.** Read the evidence (verdict, CI, the end-to-end tests), open the preview yourself, merge. Want something changed? Comment on the Jira ticket, or `@claude` on the PR: the next run pushes to the same PR. The AI never merges.

**Not a website?** `app_kind` in `.dstack.yml` tells the verifier how to check a change:

| `app_kind` | The verifier checks it by | Evidence | End-to-end tests usually run in |
|---|---|---|---|
| `web` (default) | opening it in a real browser | screenshots | `deployed-e2e.yml` on the Vercel preview, or the verify job |
| `service` (an API) | starting it (`serve`) and calling it with `curl` (`url`) | request and response | the verify job, or a project workflow |
| `cli` | running `run_command` with arguments | command and output | the verify job |
| `desktop` (an exe, a Mac app) | building and running `run_command` where the runner can | command output, screenshots saved by the project's UI tests | `app-e2e.yml` on `windows-latest` / `macos-latest` |
| `library` | reading the tests that cover the change | tests | the verify job |

Any test can save screenshots or logs into `$DSTACK_EVIDENCE_DIR`; dstack shows them on the PR.

**Set up once per repo:** the full checklist from zero (GitHub, Vercel, Jira, other kinds of app), in order, is **[docs/onboarding.md](docs/onboarding.md)**. The same setup as one detailed guide (Jira ticket to PR, with commands, config examples, a flowchart and troubleshooting): **[docs/jira-setup.md](docs/jira-setup.md)** ([繁體中文](docs/jira-setup-zh.md)). In short, `/dx:init-project` adds the caller workflow and `.dstack.yml`, then `/dx:doctor` checks what it can see (Claude token, label, the last AI run, which also shows whether the Claude GitHub App works; whether the end-to-end tests run once; for Jira, the settings, the two secrets by name and that the site answers). Jira's Automation rules can't be checked from there: press Validate in Jira. Details: [docs/issue-to-pr.md](docs/issue-to-pr.md) (GitHub issues), [docs/jira.md](docs/jira.md) (Jira), [docs/testing-layout.md](docs/testing-layout.md) (where tests run). Every step of a real run, with timings: **[docs/how-it-works.md](docs/how-it-works.md)**.

---

## Contents

- [Tickets to PRs, unattended](#tickets-to-prs-unattended)
- [Installation](#installation)
- [First run in a project](#first-run-in-a-project)
- [Skills](#skills)
- [Everyday use](#everyday-use)
- [Codex integration](#codex-integration)
- [Hooks: automatic guardrails](#hooks-automatic-guardrails)
- [Saving usage](#saving-usage)
- [Updating and uninstalling](#updating-and-uninstalling)
- [Repository layout](#repository-layout)
- [Troubleshooting](#troubleshooting)
- [More docs](#more-docs)

---

## Installation

### Claude Code

Run in Claude Code:

```text
/plugin marketplace add dingcheng1204/dstack
/plugin install dx@dstack
```

| Plugin | Contents | Install when |
|---|---|---|
| `dx` | dstack itself: 19 skills, 2 subagents, 3 hooks | On every dev machine |

After installing, skill commands carry the `dx` prefix: `/dx:ding-mode`, `/dx:ship`. Claude Code does not auto-update third-party marketplaces by default; to turn it on, open `/plugin` → Marketplaces → `dstack` → Enable auto-update.

Requirements: Claude Code, `python3` (used by the hooks; preinstalled on Ubuntu), `gh` (for PRs), Node 18+ (for MCP servers).

### Codex CLI

Codex reads skills from `~/.agents/skills/`. Clone the repo and run the installer; it symlinks each skill, so a later `git pull` updates them:

```bash
git clone https://github.com/dingcheng1204/dstack ~/code/dstack
~/code/dstack/scripts/install-codex.sh --agents-md
```

- `--agents-md` adds a short dstack section to `~/.codex/AGENTS.md` (only once).
- Restart Codex afterwards. In Codex, call skills as `$ding-mode`, `$handoff` and so on.

### Codex review plugin (recommended)

Install OpenAI's official [codex-plugin-cc](https://github.com/openai/codex-plugin-cc) in Claude Code; `cross-review` uses it first:

```text
/plugin marketplace add openai/codex-plugin-cc
/plugin install codex@openai-codex
/reload-plugins
/codex:setup
```

The plugin uses your local Codex CLI login, so it counts against your ChatGPT Plus Codex allowance.

---

## First run in a project

> For a fuller step-by-step version, including what happens behind each command, see [docs/walkthrough.md](docs/walkthrough.md).

The example is a typical small full-stack app, **taskboard** (Vite + React + TypeScript, Supabase, Vercel), the same one as in [docs/walkthrough.md](docs/walkthrough.md). Swap in your own project; it takes about 30 minutes:

1. **Set up the project**

   ```text
   /dx:init-project
   ```

   It adds only what is missing and never overwrites existing files: `AGENTS.md`, `CLAUDE.md` (which contains `@AGENTS.md`), CI (check + gitleaks), an issue -> AI PR workflow with bug and feature issue forms and its `.dstack.yml` settings, `eslint.dstack.js`, `tsconfig.dstack.json`, `.mcp.json`, `.gitignore` entries and `.agents/skills/`. It then walks you through adding a `check` script to `package.json`, merging the ESLint and tsconfig settings, and filling in AGENTS.md, and opens a PR. Without Claude, run `~/code/dstack/scripts/init-project.sh <project-path>` directly.

2. **Create the app's own verification skill**

   ```text
   /dx:create-verify
   ```

   This generates `.agents/skills/verify-app/`: how to start the app, how to sign in, how to drive the UI with the Chrome DevTools MCP, and a feature map with one file per user journey. It runs one journey end to end before handing the skill over.

3. **Start working**

   ```text
   /dx:ding-mode After dragging a card to "Done", the column's task count doesn't change until I reload. Reproduce it first, then fix it, and prove it with verify-app screenshots.
   ```

4. **Read the evidence in the PR, then decide whether to merge.** The PR body includes the check output, screenshot paths, the Vercel preview link and the Codex review table.

5. **When the same mistake happens a second time**

   ```text
   /dx:correct
   ```

   It turns that class of mistake into a lint, type or CI check and updates the rule table in AGENTS.md.

---

## Skills

Full descriptions and examples are in [docs/usage.md](docs/usage.md).

| Skill | Purpose | Claude Code | Codex |
|---|---|---|---|
| **ding-mode** | Router: picks a playbook and runs the other skills in order | `/dx:ding-mode <task>` | `$ding-mode` |
| how | How a piece of code works (read-only) | `/dx:how <question>` | `$how` |
| why | Why code is the way it is (git history, PRs, Notion) | `/dx:why <target>` | `$why` |
| architect | Settle zod schemas, tables + RLS and API types before coding | `/dx:architect <change>` | `$architect` |
| tdd | Write a failing test first, then fix (only when a cheap test path exists) | `/dx:tdd` | `$tdd` |
| blast-radius | What else a change could break, proven by running code | `/dx:blast-radius` | `$blast-radius` |
| create-verify | Generate the project's verify-app skill and feature map | `/dx:create-verify` | `$create-verify` |
| cross-review | Review by the other model family (Codex ↔ Claude); keep only reproducible findings | `/dx:cross-review` | `$cross-review` |
| ship | Tidy commits, run the gates, open the PR, check the Vercel preview; never merges | `/dx:ship` | `$ship` |
| correct | Turn repeated mistakes into structural checks | `/dx:correct` | `$correct` |
| handoff | Write `HANDOFF.md` to hand work over, or resume from it | `/dx:handoff` / `/dx:handoff resume` | `$handoff` |
| log-decisions | Decision log `decisions.tsv` for long or overnight runs | `/dx:log-decisions` | `$log-decisions` |
| milestone | Milestone in three files: prerequisites → plan → checklist | `/dx:milestone m3-<slug>` | `$milestone` |
| stack-supabase | Supabase rules: migrations, RLS, generated types, advisors | Loads automatically when relevant | Same |
| stack-vercel | Vercel rules: env vars, previews, runtime logs | Loads automatically when relevant | Same |
| init-project | Set a project up for dstack | `/dx:init-project` | `$init-project` |
| doctor | Check a project's dstack setup (secrets by name only) and print each fix | `/dx:doctor` | `$doctor` |
| sharpen | Rewrite a short request into a deeper prompt (does not do the task) | `/dx:sharpen <request>` | `$sharpen` |
| dstack-help | Ask which skill fits | `/dx:dstack-help` | `$dstack-help` |

**Subagents (Claude Code only)**

- `dx:scout`: Haiku, read-only. Finds files and writes summaries so the main conversation stays small.
- `dx:reviewer`: read-only fallback reviewer for when Codex is unavailable. Its results are labeled "same-family review".

**ding-mode's eight playbooks**: `investigation` (read-only questions), `bug-fix` (reproduce first), `feature` (shape first), `refactor` (pin behavior first), `milestone` (milestones with outside setup), `overnight` (runs while you're away, keeps a decision log, never merges), `issue` (runs in GitHub Actions when a teammate's GitHub issue or Jira ticket gets the `ai-fix` label, ends in a PR), `verify-pr` (a separate read-only run that reviews and browser-checks that PR and comments a VERDICT; see [docs/issue-to-pr.md](docs/issue-to-pr.md)).

---

## Everyday use

### Common prompts

```text
# Fix a bug
/dx:ding-mode The route list on the home page sometimes shows duplicates. Reproduce first, then fix.

# New feature, design first
/dx:ding-mode Add a "remove route" feature. Run /dx:architect first and show me the schema and API shape; build it after I confirm.

# Ask questions without changing code
/dx:how How is the price-check Lambda triggered, and where are results written?
/dx:why Why does the alerts table in supabase/migrations have a deleted_at column?

# Assess risk before a change
/dx:blast-radius I want to change profiles.plan from text to an enum

# Milestone with outside setup
/dx:ding-mode milestone m4-invites: invite a teammate by email. List the prerequisites first; I'll set the API keys myself.

# Open the PR (payment-related, so run an adversarial review)
/dx:ship This touches payments. Use adversarial cross-review, focusing on double charges and webhook signature checks.

# Before bed
/dx:ding-mode I'm going to bed. Replace every direct supabase.from call in src/ with src/lib/api/.
Finish condition: no supabase.from( left in src/components and npm run check passes. Don't merge.

# Next morning
/dx:log-decisions What did you do last night?
```

### When it stops to ask you

The AI decides reversible things on its own. It always stops for the following, and the hooks block them a second time at the Bash level:

- production deploys (`vercel --prod`, promote, rollback) and changes to Vercel env vars
- `supabase db push`, edge function deploys, deleting data
- anything involving real payments
- force-pushing, pushing straight to `main`, merging PRs

### Where evidence goes

- Screenshots, console and network logs: `.dstack/evidence/<date>-<slug>/` (git-ignored).
- Review results: `.dstack/reviews/<sha>.md`, summarized in the PR body.
- Overnight decision log: `decisions.tsv`, committed only for large pieces of work.

---

## Codex integration

Full details in [docs/codex.md](docs/codex.md).

| Situation | What to do |
|---|---|
| Review before opening a PR | `cross-review` uses `/codex:review` (or `codex exec -s read-only` without the plugin); for auth, payments or migrations it switches to `/codex:adversarial-review` |
| Review on the PR | Turn on Codex's automatic code review in GitHub (included in the Plus plan) |
| Claude usage running low | `/dx:handoff` writes a handoff note; then `/codex:rescue Read HANDOFF.md and continue`, or open Codex: `codex "Read HANDOFF.md and AGENTS.md, then continue"` |
| Codex wrote it, Claude reviews | `$cross-review` in Codex runs a read-only review with `claude -p` |
| Codex out of quota too | Falls back to the `dx:reviewer` subagent; the PR is labeled "same-family review" |

> From December 2026, ChatGPT Plus chat and Codex share one usage allowance. Keep Codex for short, high-value reviews and handoffs rather than long implementation sessions.

---

## Hooks: automatic guardrails

The `dx` plugin ships three hooks that run only in Claude Code. Codex does not get this layer, but CI applies to both tools.

| Hook | When | What it does |
|---|---|---|
| `guard_files.py` | Before a file edit | Blocks edits to env files such as `.env` and `.env.local`, and to anything inside `.git/` (`.env.example` stays editable) |
| `guard_bash.py` | Before a Bash command | **Blocks**: force-push without a lease, `rm -rf` on `/`, `~` or `$HOME`, `supabase db reset --linked`. **Asks you**: `vercel --prod`, promote, rollback, Vercel env changes, `supabase db push`, edge function deploys, pushes to `main`, `gh pr merge` |
| `post_edit_check.py` | After a file edit | Runs the project's own ESLint on the edited JS/TS file (ruff for Python) and reports problems back to Claude to fix. Set `DSTACK_TSC=1` to also run `tsc --noEmit` |

To turn all hooks off temporarily: `DSTACK_GUARD_OFF=1 claude`.

---

## Saving usage

- **Always-on cost**: `dx` adds about 1.6k tokens to every session (only skill names and descriptions stay loaded).
- **Send bulk reading to `dx:scout`** (Haiku) and keep only summaries in the main conversation.
- **Use `/clear` between tasks** and keep AGENTS.md under about 120 lines.
- **Let Codex do reviews** so Claude's allowance goes to implementation.
- **Run `/dx:handoff` before you hit the limit**, not after you're cut off.

---

## Updating and uninstalling

```text
# Claude Code
/plugin marketplace update dstack
/plugin uninstall dx@dstack
```

```bash
# Codex
cd ~/code/dstack && git pull                      # symlinks point at the new version automatically
~/code/dstack/scripts/install-codex.sh --uninstall
```

---

## Repository layout

```text
dstack/
├── .claude-plugin/
│   ├── plugin.json          # plugin "dx"
│   └── marketplace.json     # the `dstack` marketplace for /plugin install
├── skills/                  # 19 skills (agentskills standard, shared by Claude Code and Codex)
│   ├── ding-mode/           # SKILL.md + playbooks/ + references/principles.md
│   └── ...
├── agents/                  # scout.md, reviewer.md
├── hooks/                   # hooks.json + scripts/*.py
├── scripts/                 # install-codex.sh, init-project.sh, check_skills.py
├── tests/                   # tests for hooks and scripts
├── docs/                    # usage, walkthrough, codex, design, onboarding, jira-setup, issue-to-pr, testing-layout, jira, how-it-works
└── .github/workflows/
    ├── ci.yml               # skill lint + tests + actionlint
    ├── ai-issue.yml         # reusable ticket -> AI PR workflow that projects call
    └── ai-test-report.yml   # reusable: a project's own e2e workflow reports results on AI PRs (0.8.0)
```

Working on dstack itself:

```bash
python3 scripts/check_skills.py           # frontmatter, length, reference paths, manifests
python3 -m unittest discover -s tests     # hook and script tests
claude plugin validate .                  # Claude Code's official validation
```

Each SKILL.md body stays under 160 lines; details go in that skill's own `references/`. Skills refer to each other by name only and never reference files across skill folders, so Codex's symlinks keep working.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `/dx:` commands not found | Check that `dx@dstack` is enabled in `/plugin`, then run `/reload-plugins` |
| Codex can't see the skills | Check the symlinks with `ls -l ~/.agents/skills`; restart Codex |
| `cross-review` can't find Codex | Install Codex CLI and run `codex login`, or install codex-plugin-cc; until then it falls back to `dx:reviewer` |
| A hook blocked something by mistake | Read the reason in the message; if you really mean it, set `DSTACK_GUARD_OFF=1` or run the command yourself in a terminal |
| The post-edit check is slow | It only lints the one edited file; if you turned on `DSTACK_TSC=1`, turn it off |

---

## More docs

Each doc has an English version first and the Traditional Chinese version after it.

- [docs/walkthrough.md](docs/walkthrough.md): real scenarios step by step (install, first run in a project, adding a feature, fixing a bug)
- [docs/usage.md](docs/usage.md): detailed usage and examples for every skill and playbook
- [docs/onboarding.md](docs/onboarding.md): set up a new repo (GitHub, Vercel, Jira) for the unattended flow, step by step
- [docs/jira-setup.md](docs/jira-setup.md): the same setup as one detailed guide (commands, config examples, troubleshooting); [繁體中文](docs/jira-setup-zh.md)
- [docs/how-it-works.md](docs/how-it-works.md): one ticket from start to merge, every GitHub Actions step explained (a real Jira run)
- [docs/issue-to-pr.md](docs/issue-to-pr.md): teammates file issues, the `ai-fix` label turns them into ready-to-open PRs
- [docs/testing-layout.md](docs/testing-layout.md): where CI, preview and production tests run, and why only once
- [docs/jira.md](docs/jira.md): the same flow from Jira tickets (Automation rule → PR → verdict back on the ticket)
- [docs/codex.md](docs/codex.md): splitting work between Claude Code and Codex, handoffs, usage
- [docs/design.md](docs/design.md): design principles, and what was kept, simplified or dropped from pstack
- [CHANGELOG.md](CHANGELOG.md)

License: MIT.

---
---

# 繁體中文

[English](#dstack) · **繁體中文**

dstack 是一套給**個人或 2–3 人團隊**開發中小型全端網頁（Vite + React + TypeScript、Supabase、Vercel）的 AI 開發工作流程，以 Claude Code plugin 發佈，skill 也能直接給 Codex CLI 使用。

核心三件事：

1. **Claude Code 寫、Codex 審。** 寫的模型不能審自己的東西，審查一律交給另一個模型家族。
2. **沒有證據就不算完成。** 「完成」等於 check 指令通過，加上在真實畫面上看到結果（截圖、console、資料庫的列）。
3. **規則寫進結構。** 能用型別、ESLint、CI、hook 擋下的錯，就不寫進 prompt。

設計參考 [pstack](https://github.com/cursor/plugins/tree/main/pstack)（Lauren Tan / poteto），但只取適合個人開發與 Claude Pro / ChatGPT Plus 用量的部分。取捨見 [docs/design.md](docs/design.md)。

```mermaid
flowchart LR
    R[需求] --> M["/dx:ding-mode<br/>選 playbook"]
    M --> U["理解<br/>how / why"]
    U --> D["設計<br/>architect"]
    D --> B["實作<br/>tdd + hooks"]
    B --> V["驗證<br/>verify-app 截圖"]
    V --> X["Codex 審查<br/>cross-review"]
    X -- 重現得出來的問題 --> B
    X --> S["開 PR<br/>ship + Vercel preview"]
    S --> H{你看證據合併}
    H --> C["correct<br/>錯誤變 lint / CI"]
    C -. 環境變強 .-> M
```

---

## 從 ticket 到 PR，全自動

dstack 也能在**你不在電腦前**時工作。隊友（使用者、QA、PM）開一張 Jira ticket 或 GitHub issue，加上 `ai-fix` label 後，GitHub Actions 會依序跑兩個 agent：**作者**寫程式和測試並開 PR；另一個獨立、唯讀的**驗證者**審查 diff，並親手檢查改動：網頁 App 在真的瀏覽器裡操作，API 用 `curl` 呼叫，CLI 或桌面程式就實際執行。有任何缺漏，純 shell 的關卡會把 PR 標成 `needs-human-check`。專案的端對端測試**只跑一次**，跑在最有意義的地方（Vercel 的 App 就是跑在 preview 上）。你看證據、開 preview、決定要不要合併。

```mermaid
flowchart TB
    subgraph ASK["① 有人提出需求"]
        direction LR
        JT["Jira ticket<br/>加上 label ai-fix"]
        GI["GitHub issue<br/>加上 label ai-fix／@claude"]
    end
    JT -- "Jira Automation：<br/>POST …/dispatches {key}" --> CALL
    GI -- "GitHub 事件" --> CALL
    CALL["② 專案的 caller ai-issue.yml<br/>同一張 ticket 一次一個執行、呼叫 dstack@vX"]
    subgraph AUTHOR["③ 作者 job · 約 5 分鐘 · GitHub VM"]
        direction TB
        A1["檢查 secrets、讀 .dstack.yml、<br/>把 ticket 抓成不可信的資料"]
        A3{"ticket 夠清楚？"}
        A4["先寫失敗的測試 → 改程式<br/>→ CI 會跑的檢查全部通過<br/>→ 這次改動的端對端測試"]
        A5["推 ai/KEY-… 分支、開 PR、<br/>回覆到 ticket"]
        A1 --> A3
        A3 -- 是 --> A4 --> A5
        A3 -- 否 --> Q["在 ticket 上發問；<br/>回答後自動再跑"]
    end
    CALL --> AUTHOR
    AUTHOR --> PR(["④ PR  KEY: …  作者 claude[bot]"])
    PR --> CI["CI · GitHub VM<br/>快速檢查：型別、lint、<br/>格式、單元測試、build"]
    PR --> E2E["端對端測試 · 只跑一次<br/>Vercel App：在 preview 網址上<br/>（deployed-e2e.yml）<br/>其他 App：app-e2e.yml 或驗證 job"]
    subgraph VERIFY["⑤ 驗證 job · 約 3–4 分鐘 · GitHub VM"]
        direction TB
        V2["唯讀的 Claude：審查 diff，<br/>符不符合 ticket？"]
        V3["在 localhost 上親手檢查：<br/>web → 瀏覽器 + 截圖<br/>service → curl · cli/desktop → 執行"]
        V4["VERDICT approve／changes-requested<br/>+ 附證據和費用的摘要"]
        V2 --> V3 --> V4
    end
    PR --> VERIFY
    VERIFY --> GATE{"⑥ 關卡（純 shell）<br/>沒有結論？要求修改？<br/>改了東西卻沒證據？"}
    GATE -- "任一個是" --> NH["加上 needs-human-check<br/>並說明原因"]
    GATE -- "全部否" --> OK["不加 label"]
    E2E -- "AI 的 PR 測試失敗" --> TF["加上 tests-failed<br/>+ 留言 + Jira"]
    NH --> YOU
    OK --> YOU
    CI --> YOU
    E2E --> YOU
    TF --> YOU
    YOU{"⑦ 你：看證據、<br/>開 preview、合併"}
    YOU -- "合併" --> PROD["main → 正式站"]
    YOU -- "在 ticket 留言要求修改<br/>或在 PR 留言 @claude" --> RE["同一張 PR 再跑一次<br/>（回到 ②）"]
```

**一步一步**

1. **提出需求。** 在 Jira 的 ticket 加上 `ai-fix` label：Automation 規則送一個 web request 給 GitHub，裡面只有 ticket 的 key。在 GitHub 則是對 issue 加上 `ai-fix`，或在留言寫 `@claude`。
2. **啟動。** 專案裡約 20 行的 caller workflow 判斷這個事件要不要交給 dstack，同一張 ticket 一次只跑一個，再呼叫指定版本的 dstack 可重用 workflow。
3. **作者 job**（GitHub 提供的全新 VM，約 5 分鐘）。缺 secret 就提早停下；讀 `.dstack.yml` 的專案設定；把 ticket 和留言抓成一個檔案，當作資料而不是指令。接著 Claude 照 `issue` playbook 做：ticket 不清楚 → 在 ticket 上問最多三個問題，然後停；清楚的話，先寫會失敗的測試、再改程式、跑過 CI 會跑的每項檢查、看得到的改動要有端對端測試，推到自己的 `ai/<KEY>-…` 分支，開一張附證據和驗收清單的 PR。它不做驗證者的工作（不自己截圖當證據）；遇到短暫特效，只負責寫下怎麼拍到。摘要會貼回 ticket。
4. **PR、CI 和端對端測試。** PR 是由 Claude GitHub App 開的，所以專案自己的 CI 會跑。端對端測試只跑一次：跑在 `e2e_workflow` 指定的專案 workflow 裡（Vercel 的 App 由 `deployed-e2e.yml` 在 Vercel 建好 preview 後測它的真實網址；exe 由 `app-e2e.yml` 在 Windows runner 上測），沒有設定的話就由驗證 job 跑。AI 的 PR 測試失敗時，會加上 `tests-failed` label 並通知 Jira ticket。這些和第 5 步同時進行，第 5 步不會等它們。
5. **驗證 job**（測試在別處跑的話約 3～4 分鐘）。另一個沒寫這份程式、也不能改檔案的 Claude 審查 diff、對照 ticket，並在 runner 裡的 `localhost` 上依 App 類型（見下表）親手檢查改動，最後貼出 `VERDICT: approve` 或 `changes-requested`。一則摘要留言會列出兩個 agent 的截圖和證據，以及估計費用。
6. **關卡。** 純 shell 的步驟：沒有結論、結論要求修改、端對端測試在這個 job 裡失敗、或 `ui_paths` 底下的檔案有改卻沒證據，就把 PR 標成 `needs-human-check` 並寫出原因。結論也會貼回 Jira ticket。
7. **你。** 看證據（結論、CI、端對端測試）、自己打開 preview、合併。想改什麼就在 Jira ticket 留言，或在 PR 留言 `@claude`，下一次執行會推到同一張 PR。AI 永遠不會自己合併。

**不是網站？** `.dstack.yml` 的 `app_kind` 告訴驗證者怎麼檢查改動：

| `app_kind` | 驗證者怎麼檢查 | 證據 | 端對端測試通常跑在 |
|---|---|---|---|
| `web`（預設） | 在真的瀏覽器裡操作 | 截圖 | Vercel preview 上的 `deployed-e2e.yml`，或驗證 job |
| `service`（API） | 啟動它（`serve`），用 `curl` 呼叫（`url`） | 請求和回應 | 驗證 job，或專案的 workflow |
| `cli` | 帶參數執行 `run_command` | 指令和輸出 | 驗證 job |
| `desktop`（exe、Mac App） | 在 runner 能執行的範圍內 build 並執行 `run_command` | 指令輸出、專案 UI 測試存下的截圖 | `windows-latest`／`macos-latest` 上的 `app-e2e.yml` |
| `library` | 看涵蓋這次改動的測試 | 測試 | 驗證 job |

任何測試都可以把截圖或 log 存進 `$DSTACK_EVIDENCE_DIR`，dstack 會把它們放到 PR 上。

**每個 repo 設定一次：** 從零開始的完整清單（GitHub、Vercel、Jira、其他類型的 App），照順序做：**[docs/onboarding.md](docs/onboarding.md#繁體中文)**。想看一份從頭到尾、附指令和設定範例的詳細設定說明：**[docs/jira-setup-zh.md](docs/jira-setup-zh.md)**（Jira ticket 到 PR 全自動，含流程圖和疑難排解；[English](docs/jira-setup.md)）。簡單來說，`/dx:init-project` 會加上 caller workflow 和 `.dstack.yml`，再用 `/dx:doctor` 檢查它看得到的部分（Claude token、label、上一次 AI 執行，從這裡也看得出 Claude GitHub App 有沒有裝好；端對端測試是不是只跑一次；Jira 的設定、兩個 secret 的名稱、site 能不能連上）。Jira 的 Automation 規則它檢查不到，要在 Jira 按 Validate。細節：[docs/issue-to-pr.md](docs/issue-to-pr.md#繁體中文)（GitHub issue）、[docs/jira.md](docs/jira.md#繁體中文)（Jira）、[docs/testing-layout.md](docs/testing-layout.md#繁體中文)（測試在哪裡跑）。一次真實執行的每個步驟和耗時：**[docs/how-it-works.md](docs/how-it-works.md#繁體中文)**。

---

## 目錄

- [從 ticket 到 PR，全自動](#從-ticket-到-pr全自動)
- [安裝](#安裝)
- [第一次在專案裡使用](#第一次在專案裡使用)
- [Skill 一覽](#skill-一覽)
- [日常用法](#日常用法)
- [Codex 整合](#codex-整合)
- [Hooks：自動防呆](#hooks自動防呆)
- [省用量](#省用量)
- [更新與移除](#更新與移除)
- [Repo 結構](#repo-結構)
- [疑難排解](#疑難排解)
- [更多文件](#更多文件)

---

## 安裝

### Claude Code

在 Claude Code 裡執行：

```text
/plugin marketplace add dingcheng1204/dstack
/plugin install dx@dstack
```

| Plugin | 內容 | 什麼時候裝 |
|---|---|---|
| `dx` | dstack 本體：19 個 skill、2 個 subagent、3 個 hook | 每台開發機都裝 |

裝好後 skill 的指令都會帶 `dx` 前綴：`/dx:ding-mode`、`/dx:ship`。Claude Code 對第三方 marketplace 預設不自動更新，要自動更新請到 `/plugin` → Marketplaces → `dstack` → Enable auto-update。

需求：Claude Code、`python3`（hook 使用，Ubuntu 內建）、`gh`（開 PR 用）、Node 18+（MCP 用）。

### Codex CLI

Codex 讀 `~/.agents/skills/` 下的 skill。把 repo clone 下來再跑安裝腳本，它會用 symlink 連過去，之後 `git pull` 就會自動更新：

```bash
git clone https://github.com/dingcheng1204/dstack ~/code/dstack
~/code/dstack/scripts/install-codex.sh --agents-md
```

- `--agents-md` 會在 `~/.codex/AGENTS.md` 加一段 dstack 說明，只會加一次。
- 裝完重開 Codex。在 Codex 裡用 `$ding-mode`、`$handoff` 這種方式呼叫 skill。

### Codex 審查外掛（建議）

在 Claude Code 裡安裝 OpenAI 官方的 [codex-plugin-cc](https://github.com/openai/codex-plugin-cc)，`cross-review` 會優先用它：

```text
/plugin marketplace add openai/codex-plugin-cc
/plugin install codex@openai-codex
/reload-plugins
/codex:setup
```

這個外掛用的是你本機 Codex CLI 的登入狀態，所以會扣 ChatGPT Plus 的 Codex 額度。

---

## 第一次在專案裡使用

> 更完整的逐步示範（包含每個指令背後做了什麼），見 [docs/walkthrough.md](docs/walkthrough.md)。

範例是一個典型的小型全端 app **taskboard**（Vite + React + TypeScript、Supabase、Vercel），和 [docs/walkthrough.md](docs/walkthrough.md#繁體中文) 用的是同一個。換成你自己的專案也一樣，大約 30 分鐘：

1. **初始化專案**

   ```text
   /dx:init-project
   ```

   它會補上缺的檔案，已經存在的檔案一律不覆蓋：`AGENTS.md`、`CLAUDE.md`（內容是 `@AGENTS.md`）、CI（check + gitleaks）、issue 轉 AI PR 的 workflow（含設定檔 `.dstack.yml`）與 bug / 功能 issue 表單、`eslint.dstack.js`、`tsconfig.dstack.json`、`.mcp.json`、`.gitignore` 條目，以及 `.agents/skills/`。接著它會引導你把 `check` script 加進 `package.json`、合併 ESLint 與 tsconfig、填好 AGENTS.md，最後開一張 PR。也可以不透過 Claude，直接跑 `~/code/dstack/scripts/init-project.sh <專案路徑>`。

2. **建立這個 app 專屬的驗證 skill**

   ```text
   /dx:create-verify
   ```

   產生 `.agents/skills/verify-app/`，內容包括怎麼啟動、怎麼登入、怎麼用 Chrome DevTools MCP 操作畫面，以及一份功能地圖（每個使用者流程一個檔）。它會先實際跑通一個流程才交給你。

3. **開始做事**

   ```text
   /dx:ding-mode 把卡片拖到「完成」後，欄位上的任務數量要重新整理才會變。先重現，再修，用 verify-app 截圖證明。
   ```

4. **看 PR 的證據，再決定合不合併。** PR 內文會附上 check 結果、截圖路徑、Vercel preview 連結和 Codex 審查表。

5. **同樣的錯出現第二次時**

   ```text
   /dx:correct
   ```

   把那類錯誤變成 lint、型別或 CI 檢查，並更新 AGENTS.md 裡的規則表。

---

## Skill 一覽

詳細說明與範例在 [docs/usage.md](docs/usage.md)。

| Skill | 用途 | Claude Code | Codex |
|---|---|---|---|
| **ding-mode** | 總管：選 playbook，依序呼叫其他 skill | `/dx:ding-mode <任務>` | `$ding-mode` |
| how | 這段程式怎麼運作（唯讀） | `/dx:how <問題>` | `$how` |
| why | 為什麼這樣寫（翻 git、PR、Notion） | `/dx:why <對象>` | `$why` |
| architect | 先定 zod schema、資料表與 RLS、API 型別 | `/dx:architect <改動>` | `$architect` |
| tdd | 先寫會失敗的測試再修（有便宜的測試路徑時才用） | `/dx:tdd` | `$tdd` |
| blast-radius | 這個改動還可能弄壞什麼，並跑程式證明 | `/dx:blast-radius` | `$blast-radius` |
| create-verify | 產生專案專屬的 verify-app skill 與功能地圖 | `/dx:create-verify` | `$create-verify` |
| cross-review | 換另一個模型家族審查（Codex ↔ Claude），只保留重現得出來的問題 | `/dx:cross-review` | `$cross-review` |
| ship | 整理 commit、跑檢查、開 PR、看 Vercel preview；不合併 | `/dx:ship` | `$ship` |
| correct | 把重複的錯誤變成結構性檢查 | `/dx:correct` | `$correct` |
| handoff | 寫 `HANDOFF.md` 交接，或從它接手 | `/dx:handoff` / `/dx:handoff resume` | `$handoff` |
| log-decisions | 長時間或過夜任務的決策紀錄 `decisions.tsv` | `/dx:log-decisions` | `$log-decisions` |
| milestone | 里程碑三件組：prerequisites → plan → checklist | `/dx:milestone m3-<slug>` | `$milestone` |
| stack-supabase | Supabase 規則：migration、RLS、型別、advisors | 碰到相關檔案時自動載入 | 同左 |
| stack-vercel | Vercel 規則：環境變數、preview、runtime log | 碰到相關檔案時自動載入 | 同左 |
| init-project | 把專案設定成 dstack 用的樣子 | `/dx:init-project` | `$init-project` |
| doctor | 檢查專案的 dstack 設定（secret 只看名字），缺什麼就印出補法 | `/dx:doctor` | `$doctor` |
| sharpen | 把簡短需求改寫成更深入的 prompt（不做任務） | `/dx:sharpen <需求>` | `$sharpen` |
| dstack-help | 問「該用哪個 skill」 | `/dx:dstack-help` | `$dstack-help` |

**Subagent（只有 Claude Code）**

- `dx:scout`：Haiku，唯讀，負責找檔案與寫摘要，省主對話的用量。
- `dx:reviewer`：Codex 不能用時的備用審查者，唯讀，結果會標成「同家族審查」。

**ding-mode 的 8 本 playbook**：`investigation`（唯讀問答）、`bug-fix`（先重現）、`feature`（先定形狀）、`refactor`（先鎖住行為）、`milestone`（有外部設定的里程碑）、`overnight`（你不在時跑，有決策紀錄，不合併）、`issue`（隊友的 GitHub issue 或 Jira ticket 被加上 `ai-fix` label 時在 GitHub Actions 裡跑，結果是一張 PR）、`verify-pr`（另一個唯讀的執行，審查並用瀏覽器檢查那張 PR，留言給出 VERDICT；見 [docs/issue-to-pr.md](docs/issue-to-pr.md#繁體中文)）。

---

## 日常用法

### 常用 prompt

```text
# 修 bug
/dx:ding-mode 首頁航線列表偶爾重複顯示。先重現再修。

# 新功能，先看設計
/dx:ding-mode 加「移除航線」功能。先 /dx:architect 給我 schema 與 API 形狀，我確認後再做。

# 問問題，不改 code
/dx:how 價格檢查的 Lambda 是怎麼被觸發的？結果寫到哪裡？
/dx:why supabase/migrations 裡為什麼 alerts 表有 deleted_at 欄位？

# 改動前評估風險
/dx:blast-radius 我要把 profiles.plan 從 text 改成 enum

# 有外部設定的里程碑
/dx:ding-mode milestone m4-invites：用 email 邀請隊友。先列 prerequisites，API 金鑰我自己設。

# 開 PR（金流相關，跑對抗式審查）
/dx:ship 這是金流相關改動，cross-review 用 adversarial，重點看重複扣款與 webhook 驗簽。

# 睡前交代
/dx:ding-mode 我要去睡了。把 src/ 裡所有直接呼叫 supabase.from 的地方改用 src/lib/api/。
完成條件：grep 不到 supabase.from( 在 src/components，npm run check 通過。不要合併。

# 早上回來
/dx:log-decisions 昨晚做了什麼？
```

### 什麼時候會停下來問你

AI 可以自己決定可逆的事。以下這些一定會停下來問你，hook 也會在 Bash 層再擋一次：

- 部署到正式環境（`vercel --prod`、promote、rollback）、改 Vercel 環境變數
- `supabase db push`、部署 edge function、刪除資料
- 任何和真實金流有關的事
- force-push、直接 push 到 `main`、合併 PR

### 證據放哪裡

- 截圖、console、network：`.dstack/evidence/<日期>-<slug>/`，已加進 `.gitignore`，不會進 git。
- 審查結果：`.dstack/reviews/<sha>.md`，摘要寫進 PR 內文。
- 過夜決策紀錄：`decisions.tsv`，工作夠大時才 commit。

---

## Codex 整合

完整說明見 [docs/codex.md](docs/codex.md)。

| 情境 | 做法 |
|---|---|
| 開 PR 前審查 | `cross-review` 自動用 `/codex:review`（沒裝外掛就用 `codex exec -s read-only`）；碰到 auth、金流、migration 時改用 `/codex:adversarial-review` |
| PR 上的審查 | 在 GitHub 開啟 Codex 的自動 code review（Plus 方案就有） |
| Claude 額度快用完 | `/dx:handoff` 寫交接檔，再用 `/codex:rescue Read HANDOFF.md and continue`，或直接開 Codex：`codex "Read HANDOFF.md and AGENTS.md, then continue"` |
| Codex 寫完換 Claude 審 | Codex 裡的 `$cross-review` 會呼叫 `claude -p` 做唯讀審查 |
| Codex 額度也用完 | 改用 `dx:reviewer` subagent，PR 上會標明「同家族審查」 |

> 2026 年 12 月起，ChatGPT Plus 的聊天與 Codex 會共用同一份額度。Codex 最好留給短而關鍵的審查與接手，不要拿來做大量實作。

---

## Hooks：自動防呆

`dx` plugin 內建 3 個 hook，只在 Claude Code 生效。Codex 沒有這層，但 CI 對兩邊一樣有效。

| Hook | 時機 | 做什麼 |
|---|---|---|
| `guard_files.py` | 編輯檔案前 | 擋下編輯 `.env`、`.env.local` 這類檔案與 `.git/` 內的檔案（`.env.example` 可以改） |
| `guard_bash.py` | 執行 Bash 前 | **直接擋**：不帶 lease 的 force-push、`rm -rf /`、`~`、`$HOME`、`supabase db reset --linked`。**要求你確認**：`vercel --prod`、promote、rollback、改 Vercel 環境變數、`supabase db push`、部署 edge function、push 到 `main`、`gh pr merge` |
| `post_edit_check.py` | 編輯檔案後 | 用專案自己的 ESLint 檢查剛改的 JS/TS 檔，Python 檔則用 ruff；有錯就回報給 Claude 修。設 `DSTACK_TSC=1` 會另外跑 `tsc --noEmit` |

暫時關掉全部 hook：`DSTACK_GUARD_OFF=1 claude`。

---

## 省用量

- **常駐成本**：`dx` 大約佔 1.6k token，每個 session 都會載入（skill 只有名稱與說明常駐）。
- **大量讀檔交給 `dx:scout`**（Haiku），主對話只留摘要。
- **不同任務之間用 `/clear`**；AGENTS.md 盡量控制在 120 行以內。
- **審查交給 Codex**，Claude 的額度留給實作。
- **快用完前先跑 `/dx:handoff`**，不要等到被切斷。

---

## 更新與移除

```text
# Claude Code
/plugin marketplace update dstack
/plugin uninstall dx@dstack
```

```bash
# Codex
cd ~/code/dstack && git pull                      # symlink 會自動指向新版
~/code/dstack/scripts/install-codex.sh --uninstall
```

---

## Repo 結構

```text
dstack/
├── .claude-plugin/
│   ├── plugin.json          # plugin "dx"
│   └── marketplace.json     # /plugin install 用的 `dstack` marketplace
├── skills/                  # 19 個 skill（agentskills 標準，Claude Code 與 Codex 共用）
│   ├── ding-mode/           # SKILL.md + playbooks/ + references/principles.md
│   └── ...
├── agents/                  # scout.md、reviewer.md
├── hooks/                   # hooks.json + scripts/*.py
├── scripts/                 # install-codex.sh、init-project.sh、check_skills.py
├── tests/                   # hook 與腳本的測試
├── docs/                    # usage、walkthrough、codex、design、onboarding、jira-setup、issue-to-pr、testing-layout、jira、how-it-works
└── .github/workflows/
    ├── ci.yml               # skill lint + 測試 + actionlint
    ├── ai-issue.yml         # 專案呼叫的可重用 ticket -> AI PR workflow
    └── ai-test-report.yml   # 可重用：專案自己的 e2e workflow 把結果回報到 AI 的 PR（0.8.0）
```

開發 dstack 本身：

```bash
python3 scripts/check_skills.py           # 檢查 frontmatter、長度、引用路徑、manifest
python3 -m unittest discover -s tests     # hook 與腳本測試
claude plugin validate .                  # Claude Code 官方檢查
```

每個 SKILL.md 本體不超過 160 行，細節放在該 skill 自己的 `references/`。skill 之間只用名稱互相提到，不跨資料夾引用檔案，這樣 Codex 的 symlink 才能正常運作。

---

## 疑難排解

| 狀況 | 解法 |
|---|---|
| 找不到 `/dx:` 指令 | `/plugin` 確認 `dx@dstack` 已啟用，然後執行 `/reload-plugins` |
| Codex 看不到 skill | `ls -l ~/.agents/skills` 確認 symlink 存在；重開 Codex |
| `cross-review` 說找不到 Codex | 安裝 Codex CLI 並 `codex login`，或安裝 codex-plugin-cc；在那之前會改用 `dx:reviewer` |
| hook 誤擋 | 看錯誤訊息裡的原因；確定要做的話，設 `DSTACK_GUARD_OFF=1` 或自己在終端機執行 |
| post-edit 檢查太慢 | 它只跑單一檔案的 ESLint；若開了 `DSTACK_TSC=1`，關掉即可 |

---

## 更多文件

- [docs/walkthrough.md](docs/walkthrough.md)：真實情境逐步示範（安裝、第一次進專案、加新功能、修 bug）
- [docs/usage.md](docs/usage.md)：每個 skill 與 playbook 的詳細用法和範例
- [docs/onboarding.md](docs/onboarding.md#繁體中文)：新 repo 接上全自動流程（GitHub、Vercel、Jira）的逐步清單
- [docs/jira-setup-zh.md](docs/jira-setup-zh.md)：新專案用 dstack 跑通 Jira ticket 全自動流程的詳細設定步驟
- [docs/how-it-works.md](docs/how-it-works.md#繁體中文)：一張 ticket 從開始到合併，GitHub Actions 每個步驟的說明（真實的 Jira 執行）
- [docs/issue-to-pr.md](docs/issue-to-pr.md#繁體中文)：隊友開 issue，加上 `ai-fix` label 就變成審查過的 PR
- [docs/testing-layout.md](docs/testing-layout.md#繁體中文)：CI、preview、正式站各跑什麼測試，為什麼只跑一次
- [docs/jira.md](docs/jira.md#繁體中文)：從 Jira ticket 走同一套流程（Automation 規則 → PR → 結果回到 ticket）
- [docs/codex.md](docs/codex.md)：Claude Code 與 Codex 的分工、交接、用量
- [docs/design.md](docs/design.md)：設計原則，以及從 pstack 保留、簡化、捨棄了什麼
- [CHANGELOG.md](CHANGELOG.md)

授權：MIT。
