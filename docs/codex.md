# Splitting work between Claude Code and Codex

**English** · [繁體中文](#繁體中文)

**Principle: Claude Code (Sonnet, Claude Pro) writes; Codex (ChatGPT Plus) reviews and takes over when needed.** Both read the same SKILL.md files and the same AGENTS.md.

## Why this split

- The MCP servers (Chrome DevTools, Supabase, Vercel, Notion), the hooks and your existing habits all live on the Claude Code side.
- pstack's central rule, "the model that wrote it never approves it", only needs one model from each vendor, not a three-model review panel.
- Codex has two usage limits (a 5-hour window and a weekly cap), and from December 2026 it shares its allowance with ChatGPT chat. That makes it better suited to short, high-value reviews than to long implementation sessions.

## Installation

```bash
# 1. Log in to Codex CLI (with your ChatGPT account)
codex login

# 2. Make dstack and dinxnai skills visible to Codex
~/code/dstack/scripts/install-codex.sh --agents-md
#   If the two repos are not side by side: --dinxnai ~/path/to/dinxnai-skills
```

In Claude Code:

```text
/plugin marketplace add openai/codex-plugin-cc
/plugin install codex@openai-codex
/reload-plugins
/codex:setup
```

## Four situations

### 1. Review before opening a PR (the most common)

`/dx:ship` runs `cross-review` automatically, and you can also call `/dx:cross-review` yourself. It tries, in order:

1. `/codex:review --base main` (standard) or `/codex:adversarial-review --base main <risk areas>`. If Claude can't run a slash command itself, it asks you to type it, or goes straight to option 2.
2. `codex exec -s read-only "$(cat .dstack/review-prompt.md)"`, with the result saved to `.dstack/reviews/<sha>.md`.
3. If neither works, the `dx:reviewer` subagent, and the PR is labeled "same-family review".

Use adversarial whenever the change touches auth, RLS, payments, webhooks, migrations or concurrency, or deletes data.

**After the review**: Claude tries to reproduce every finding, **fixes only the reproducible ones**, and puts the results in a table in the PR.

### 2. Automatic review on the PR

Turn on automatic code review in Codex's GitHub integration (included in the Plus plan). It complements option 1: option 1 finds problems before the PR exists, this one comments on the PR itself. The same cross-review triage rule applies: fix only reproducible findings.

### 3. Claude usage running low: hand off to Codex

```text
/dx:handoff
```

Claude commits and pushes, writes `HANDOFF.md`, and gives you the resume command:

```bash
codex "Read HANDOFF.md and AGENTS.md, then continue from 'Next steps'. Run the verify commands before you say done."
```

Or stay in Claude Code and let the plugin hand it to Codex in the background:

```text
/codex:rescue Read HANDOFF.md and continue from Next steps
/codex:status
/codex:result
```

When Codex is done, **Claude reviews**: run `$cross-review` in Codex, which does a read-only review with `claude -p`. Or, once Claude's allowance resets, review Codex's commits in Claude Code.

### 4. Codex out of quota too

`cross-review` falls back to `dx:reviewer` (Sonnet, read-only, checks `git status` before finishing). This is a same-family review; the PR says so, and you should read it more carefully.

## Using dstack inside Codex

- Call skills as `$ding-mode fix ...`, `$handoff resume`, `$ship`.
- Codex doesn't get dstack's hooks, but the project's ESLint rules, CI (check + gitleaks) and branch protection still block it. That's why structural guardrails beat prompt rules: they don't care who wrote the code.
- The dstack section in `~/.codex/AGENTS.md` (added by `--agents-md`) tells Codex to resume from a handoff note when there is one, to keep only reproducible findings when reviewing, and never to deploy or merge.

## Usage strategy

| Resource | Use it for | Avoid |
|---|---|---|
| Claude Pro (Sonnet) | Understanding, design, implementation, verify-app | Dumping bulk file reads into the main conversation (send them to `dx:scout`) |
| Claude Haiku (scout) | Finding files, reading logs, writing summaries | Anything that needs judgment |
| Codex (Plus) | Pre-PR reviews, taking over when Claude is cut off | Long implementation sessions, leaving the review gate on so every stop triggers a review |

- **Leave codex-plugin-cc's review gate off for now** (it makes Codex review every time Claude stops); it burns too much allowance.
- **Hand off before you hit the limit**, not after you're cut off without a handoff note.

## Troubleshooting

| Problem | Fix |
|---|---|
| `/codex:review` says you're not logged in | Run `codex login` in a terminal, then `/codex:setup` |
| `codex exec` not found | Install Codex CLI and make sure it's on your PATH (`command -v codex`) |
| Codex can't see `$ding-mode` | `ls -l ~/.agents/skills/ding-mode`; restart Codex |
| Codex reviews keep raising style nits | The review prompt already forbids style findings; mark them "no action" in the cross-review triage table |

---
---

# 繁體中文

[English](#splitting-work-between-claude-code-and-codex) · **繁體中文**

**Claude Code 與 Codex 的分工**

**原則：Claude Code（Sonnet，Claude Pro）負責寫，Codex（ChatGPT Plus）負責審查與接手。** 兩邊讀的是同一份 SKILL.md 和同一份 AGENTS.md。

## 為什麼這樣分

- MCP（Chrome DevTools、Supabase、Vercel、Notion）、hook 和你的使用習慣都在 Claude Code 這邊。
- pstack 最核心的「寫的模型不能審自己的東西」，只要兩家各一個模型就做得到，不需要三模型審查團。
- Codex 額度有 5 小時與每週兩層上限，2026 年 12 月起還要和 ChatGPT 聊天共用，比較適合用在短而關鍵的審查，不適合長時間實作。

## 安裝

```bash
# 1. Codex CLI 登入（用 ChatGPT 帳號）
codex login

# 2. 讓 Codex 看得到 dstack 與 dinxnai 的 skill
~/code/dstack/scripts/install-codex.sh --agents-md
#   兩個 repo 不在同一層時：--dinxnai ~/path/to/dinxnai-skills
```

在 Claude Code 裡：

```text
/plugin marketplace add openai/codex-plugin-cc
/plugin install codex@openai-codex
/reload-plugins
/codex:setup
```

## 四種情境

### 1. 開 PR 前審查（最常用）

`/dx:ship` 會自動跑 `cross-review`，你也可以手動叫 `/dx:cross-review`。它依序嘗試：

1. `/codex:review --base main`（standard）或 `/codex:adversarial-review --base main <風險面>`。Claude 沒辦法自己執行 slash command 時，會請你幫忙打，或直接用第 2 種。
2. `codex exec -s read-only "$(cat .dstack/review-prompt.md)"`，結果存到 `.dstack/reviews/<sha>.md`。
3. 都不能用時，改用 `dx:reviewer` subagent，PR 上會標明「同家族審查」。

只要動到 auth、RLS、金流、webhook、migration、併發，或會刪資料，就用 adversarial。

**審完之後**：Claude 會試著重現每一條意見，**重現得出來才修**，結果整理成表放進 PR。

### 2. PR 上的自動審查

在 Codex 的 GitHub 整合裡開啟自動 code review（Plus 方案包含）。它和第 1 種互補：第 1 種在 PR 開出來之前先找問題，這個在 PR 上留言。cross-review 的分類規則一樣適用：只修重現得出來的問題。

### 3. Claude 額度快用完：交接給 Codex

```text
/dx:handoff
```

Claude 會 commit 並 push，寫好 `HANDOFF.md`，然後給你接手指令：

```bash
codex "Read HANDOFF.md and AGENTS.md, then continue from 'Next steps'. Run the verify commands before you say done."
```

或是留在 Claude Code 裡，用外掛交給 Codex 在背景處理：

```text
/codex:rescue Read HANDOFF.md and continue from Next steps
/codex:status
/codex:result
```

Codex 做完以後，**改由 Claude 審查**：在 Codex 裡用 `$cross-review`，它會用 `claude -p` 做唯讀審查。或等 Claude 額度恢復後，在 Claude Code 裡讀 Codex 的 commit 再審。

### 4. Codex 額度也用完

`cross-review` 會改用 `dx:reviewer`（Sonnet、唯讀、結束時檢查 `git status`）。這時是同家族審查，PR 上會標出來，你看的時候要更仔細。

## 在 Codex 裡怎麼用 dstack

- 呼叫 skill：`$ding-mode 修 ...`、`$handoff resume`、`$ship`。
- Codex 沒有 dstack 的 hook，但專案的 ESLint 規則、CI（check + gitleaks）和 branch protection 一樣會擋。這就是「物理防呆」比 prompt 規則可靠的地方：它不管程式是誰寫的。
- `~/.codex/AGENTS.md` 裡的 dstack 段落（`--agents-md` 加的）會提醒 Codex：遇到交接檔就接手、審查只保留重現得出來的問題、不要部署或合併。

## 用量策略

| 資源 | 留給 | 避免 |
|---|---|---|
| Claude Pro（Sonnet） | 理解、設計、實作、verify-app | 大量讀檔塞進主對話（交給 `dx:scout`） |
| Claude Haiku（scout） | 找檔案、讀 log、寫摘要 | 需要判斷的事 |
| Codex（Plus） | 開 PR 前審查、Claude 被切斷時接手 | 長時間實作、開著 review gate 讓每次停下來都審 |

- codex-plugin-cc 的 review gate（每次 Claude 停下來都讓 Codex 審）**先不要開**，太耗額度。
- 快到上限時**先 handoff**，不要等到被切斷才發現沒留交接檔。

## 疑難排解

| 狀況 | 解法 |
|---|---|
| `/codex:review` 回報沒登入 | 在終端機執行 `codex login`，再跑 `/codex:setup` |
| `codex exec` 找不到 | 安裝 Codex CLI，並確認在 PATH 裡（`command -v codex`） |
| Codex 看不到 `$ding-mode` | `ls -l ~/.agents/skills/ding-mode`；重開 Codex |
| Codex 審查一直挑風格問題 | review prompt 已經禁止風格類意見；在 cross-review 的分類表裡標成「不處理」即可 |
