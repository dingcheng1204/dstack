# Issue to PR

**English** · [繁體中文](#繁體中文)

Anyone on the team (a user, QA, a PM) files a GitHub issue. When a person with write access adds the `ai-fix` label, Claude Code runs in GitHub Actions, follows dstack's `issue` playbook, pushes a branch and posts a **one-click link to open a pre-filled PR** that closes the issue (claude-code-action never opens PRs by itself). You click it, review the evidence and merge. This is level L3 of the trust curve in [design.md](design.md).

```mermaid
flowchart LR
    I[Issue from a form] --> L{"Someone adds<br/>ai-fix"}
    L --> A["GitHub Actions<br/>claude-code-action"]
    A --> P["issue playbook<br/>gate -> bug-fix / feature"]
    P -- not ready --> Q[Questions on the issue]
    P --> D[Branch + PR link + evidence]
    D --> O[You open the PR]
    O --> H{You review and merge}
    H -- "@claude change X" --> A
```

## What `init-project` adds

| File | Purpose |
|---|---|
| `.github/workflows/ai-issue.yml` | Runs on the `ai-fix` label and on `@claude` comments |
| `.github/ISSUE_TEMPLATE/bug.yml` | Bug form: steps, expected, actual, evidence, where |
| `.github/ISSUE_TEMPLATE/feature.yml` | Feature form: problem, behavior, acceptance criteria, out of scope |

Already set up the project? Run `/dx:init-project` again; it only adds what is missing.

## Setup (once per repo)

1. **Token.** Run `claude setup-token` locally and save the result as the repo secret `CLAUDE_CODE_OAUTH_TOKEN`. Runs then count against your Claude subscription. The token belongs to one person's subscription, so for shared or team repos use an API key from the Claude Console as `ANTHROPIC_API_KEY` instead (swap the commented line in the workflow).
2. **GitHub App.** Install https://github.com/apps/claude on the repo.
3. **Label.** `gh label create ai-fix --color 7057ff --description "Let the AI try this"`.
4. **Package manager.** The workflow uses npm; adapt it like `ci.yml` for bun or pnpm.
5. **Pin dstack (optional).** The workflow checks out `dingcheng1204/dstack@main`. Pin `ref` to a tag or SHA when you want runs to stop changing under you.

## Daily use

- Filers use the issue forms. A good ticket has reproducible steps or checkable acceptance criteria; the playbook refuses to guess without them and asks up to three questions instead.
- Triage: you (or anyone with write access) add `ai-fix` to the issues worth trying.
- The run updates one tracking comment on the issue with progress and the outcome: ready to open a PR (link plus the PR body to paste), questions, could not reproduce, or parked.
- To steer, comment `@claude <what to change>` on the issue or the PR.
- Before merging: open the Vercel preview and walk the "verify on the preview" list from the PR, and run `/dx:cross-review` locally if you want the Codex review (the CI run only has a same-family review).

## Safety

- **Who can trigger:** only users with write access. Outsiders can open issues but cannot add the label, so they cannot spend your allowance.
- **Prompt injection:** the playbook treats issue text as data. Off-limits even if a ticket asks: workflows, env files, secrets, unjustified dependencies, anything on ding-mode's stop-and-ask list.
- **No production access:** the job gets no Supabase or Vercel secrets. Migrations are written as files, never applied.
- **Limited shell:** only the commands in `--allowedTools` run (tests, lint, typecheck, read-only git, `gh issue view`, `gh pr view`). dstack's hooks also load via `--plugin-dir`.
- **Never opens or merges PRs:** the action only pushes its own `ai/` branch and posts a link. Turn on branch protection for `main` as well.

## Cost

- Public repos: GitHub Actions minutes are free. Private repos use your plan's included minutes.
- Model usage: your subscription allowance (OAuth token) or pay-per-token (API key). Each run is capped by `--max-turns 80` and `timeout-minutes: 45`; lower them if runs get expensive.

---

# 繁體中文

團隊裡任何人（使用者、QA、PM）都可以開 GitHub issue。有 write 權限的人加上 `ai-fix` label 後，Claude Code 會在 GitHub Actions 裡照 dstack 的 `issue` playbook 做，推一個 branch，並貼出**一鍵開 PR 的連結**，PR 內容已預填、會關閉這張 issue（claude-code-action 不會自己開 PR）。你點連結開 PR、看證據、決定是否合併。這就是 [design.md](design.md) 信任曲線的 L3。

## `init-project` 會加的檔案

| 檔案 | 用途 |
|---|---|
| `.github/workflows/ai-issue.yml` | 收到 `ai-fix` label 或 `@claude` 留言時執行 |
| `.github/ISSUE_TEMPLATE/bug.yml` | Bug 表單：重現步驟、預期、實際、證據、環境 |
| `.github/ISSUE_TEMPLATE/feature.yml` | 功能表單：問題、期望行為、驗收條件、不在範圍內 |

專案已經初始化過？再跑一次 `/dx:init-project`，它只會補缺的檔案。

## 設定（每個 repo 一次）

1. **Token**：本機跑 `claude setup-token`，把結果存成 repo secret `CLAUDE_CODE_OAUTH_TOKEN`，執行時就吃你的 Claude 訂閱額度。這個 token 綁在一個人的訂閱上，共用或團隊 repo 請改用 Claude Console 的 API key，存成 `ANTHROPIC_API_KEY`（把 workflow 裡註解掉的那行換過來）。
2. **GitHub App**：在 repo 安裝 https://github.com/apps/claude 。
3. **Label**：`gh label create ai-fix --color 7057ff --description "Let the AI try this"`。
4. **套件管理器**：workflow 用 npm；bun 或 pnpm 請照 `ci.yml` 的方式改。
5. **固定 dstack 版本（選用）**：workflow 會 checkout `dingcheng1204/dstack@main`。想讓行為不隨 dstack 更新而變，把 `ref` 改成 tag 或 SHA。

## 日常用法

- 開單的人用 issue 表單。好的單要有可重現的步驟或可檢查的驗收條件；缺了的話 playbook 不會亂猜，而是在 issue 上問最多三個問題。
- 分派：你（或任何有 write 權限的人）把值得讓 AI 試的 issue 加上 `ai-fix`。
- 執行過程會更新 issue 上同一則追蹤留言，最後寫明結果：可以開 PR（附連結和要貼上的 PR 內文）、有問題要問、無法重現，或擱置。
- 想調整方向，就在 issue 或 PR 留言 `@claude <要改什麼>`。
- 合併前：打開 Vercel preview，照 PR 裡的「在 preview 上驗證」清單走一遍；想要 Codex 審查就在本機跑 `/dx:cross-review`（CI 裡只有同家族模型的審查）。

## 安全

- **誰能觸發**：只有有 write 權限的人。外部人士可以開 issue，但不能加 label，所以花不到你的額度。
- **Prompt injection**：playbook 把 issue 內容當資料看。就算單子要求，也不碰 workflow、env 檔、secret、沒有理由的新依賴，以及 ding-mode 停下來問人清單上的任何事。
- **碰不到正式環境**：這個 job 沒有 Supabase 或 Vercel 的 secret。Migration 只寫成檔案，不會套用。
- **Shell 受限**：只能跑 `--allowedTools` 列出的指令（測試、lint、型別檢查、唯讀 git、`gh issue view`、`gh pr view`）。dstack 的 hooks 也透過 `--plugin-dir` 載入。
- **不會開 PR、也不會合併**：action 只能推自己的 `ai/` branch 並貼連結。另外也對 `main` 開 branch protection。

## 費用

- Public repo：GitHub Actions 分鐘數免費。Private repo 用方案內含的分鐘數。
- 模型用量：OAuth token 吃訂閱額度，API key 按 token 計費。每次執行受 `--max-turns 80` 和 `timeout-minutes: 45` 限制；太貴就調低。
