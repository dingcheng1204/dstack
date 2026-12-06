# dstack design

**English** · [繁體中文](#繁體中文)

## Goals and constraints

- **Users**: one person (later 2–3) building small-to-medium full-stack web apps: Vite + React + TypeScript, shadcn/Tailwind, Supabase, Vercel, occasionally Python (uv) and AWS Lambda.
- **Tools**: Claude Code (Pro, Sonnet, occasionally hitting usage limits) and Codex CLI (ChatGPT Plus).
- **Out of scope**: auto-merging, multi-model design bake-offs, launching a dozen cloud agents at once. These work well in pstack but need Cursor and a bigger budget.

## Principles

1. **The model that wrote it never approves it.** Claude writes → Codex reviews; Codex writes → Claude reviews.
2. **Evidence first.** Done = the check passes + the result was observed on the real surface. Every claim is labeled measured, inferred or guessed.
3. **Rules live in structure.** In order: architecture → types → lint or CI → tests → docs.
4. **Save usage.** SKILL.md bodies stay under 160 lines with details loaded on demand; bulk reading goes to Haiku; reviews go to Codex.
5. **One source, two tools.** Skills follow the agentskills standard, refer to each other by name only, and never reference files across skill folders. That lets the Claude Code plugin and Codex's symlinks use the same files.
6. **Humans make irreversible decisions.** Deploys, remote databases, payments and merges are human calls, and the hooks block them a second time at the Bash level.

## Two-layer architecture

| Layer | Repo | Plugin | Contents |
|---|---|---|---|
| Workflow | dstack | `dx` | ding-mode, playbooks, verification, review, shipping, handoff, rules |
| Domain | dinxnai-skills | `dinxnai` | Reusable "prerequisites → do → checklist" sets for ECPay, custom domains and similar |
| Project | each project | (copied from templates) | AGENTS.md, verify-app, CI, ESLint rules, milestone files |

dstack's marketplace lists both plugins. `dinxnai` uses `strict: false`, so the marketplace entry acts as its manifest and dinxnai-skills installs without any changes to that repo (tested with `claude plugin install`).

## What was kept, simplified or dropped from pstack

| pstack | dstack | Decision |
|---|---|---|
| poteto-mode (22 playbooks, 24 principles) | ding-mode (7 playbooks, 12 principles) | Simplified: only what small full-stack projects need |
| how, why | how, why | Kept; why adds Notion as a source |
| architect | architect | Rewritten around zod, Supabase and API contracts; always compares two options |
| tdd | tdd | Kept the "only when the test path is cheap" spirit |
| blast-radius | blast-radius | Kept the five-level proof ladder |
| create-verification-skill | create-verify | Focused on Chrome DevTools / Playwright MCP and web journeys |
| interrogate (three-model panel) | cross-review | Codex only; kept "keep only reproducible findings" |
| opening-a-pr + babysit + shipping | ship | Merged into one, with a Vercel preview check; never merges |
| correct | correct | Kept; the rule table lives in AGENTS.md |
| show-me-your-work | log-decisions | Simplified to a TSV plus a morning summary |
| pause-safely + session-pickup | handoff | **Strengthened**: used to hand work between Claude and Codex around usage limits |
| (none) | milestone | New: generalizes the m0/m1/m2 three-file pattern and connects to dinxnai |
| (none) | stack-supabase, stack-vercel | New: stack-specific rules |
| (none) | init-project | New: project templates and guardrails |
| sharpen | sharpen | Kept; runs only when called by hand |
| poteto-help | dstack-help | Kept |
| arena, swarm | — | Dropped: too expensive; architect compares two options when needed |
| autopilot-full / -stack, orchestrate | overnight playbook | Simplified: one branch, one PR, no merge |
| formal verification, statechart, hillclimb, trace forensics | — | Dropped: rarely needed in small web projects |
| benny (Cursor Automations) | — | Dropped: runs only in Cursor |
| Comment Sicko, unslop, ketchup | — | Not yet; add when needed |

## Trust curve

| Level | State | dstack equivalent |
|---|---|---|
| L1 | A human watches everything | Only how, why, architect |
| L2 | The AI hands over evidence, a human merges after reading it | **Current target**: verify-app + cross-review + ship |
| L3 | The AI picks up and reproduces work by itself | `issue` playbook: the `ai-fix` label on a GitHub issue starts a run that ends in a pushed branch and a one-click PR link ([issue-to-pr.md](issue-to-pr.md)) |
| L4 | Auto-merge once an independent review panel passes | Not now; needs stable L2 evidence quality and more allowance |

## Possible additions

- `reflect`: after a long task, write what was learned back into skills.
- `automate-me`: generate each person's own `-mode` from their transcripts (once the team is 2–3 people).
- A Playwright smoke test against the Vercel preview in CI.
- Jira intake: Jira Automation opens a GitHub issue and starts the flow; after merge, GitHub for Jira moves the ticket to Done.
- Let issues filed by a bot (an in-game report backend, the Jira bridge) trigger runs: `allowed_bots` limited to your own App, or a `repository_dispatch` entry point.

---
---

# 繁體中文

[English](#dstack-design) · **繁體中文**

**dstack 設計**

## 目標與限制

- **使用者**：一個人（之後 2–3 人），開發中小型全端網頁：Vite + React + TypeScript、shadcn/Tailwind、Supabase、Vercel，偶爾用 Python（uv）和 AWS Lambda。
- **工具**：Claude Code（Pro，Sonnet，偶爾碰到用量上限）與 Codex CLI（ChatGPT Plus）。
- **不做的事**：自動合併、多模型比稿、一次開十幾個雲端 agent。這些在 pstack 裡很有效，但需要 Cursor 和更高的預算。

## 原則

1. **寫的模型不能審自己的東西。** Claude 寫 → Codex 審；Codex 寫 → Claude 審。
2. **證據優先。** 完成 = check 通過 + 在真實介面上觀察到結果。每個結論都標明是實測、推論還是猜測。
3. **規則寫進結構。** 依序考慮：架構 → 型別 → lint 或 CI → 測試 → 文件。
4. **省用量。** SKILL.md 本體不超過 160 行，細節按需載入；大量讀檔交給 Haiku；審查交給 Codex。
5. **一份來源，兩個工具。** skill 遵守 agentskills 標準，彼此只用名稱提到，不跨資料夾引用檔案。這樣 Claude Code plugin 和 Codex 的 symlink 都能用同一份檔案。
6. **人做不可逆的決定。** 部署、遠端資料庫、金流、合併都要人決定，並由 hook 在 Bash 層擋第二次。

## 兩層架構

| 層 | Repo | Plugin | 內容 |
|---|---|---|---|
| 工作流程 | dstack | `dx` | ding-mode、playbook、驗證、審查、交付、交接、規則 |
| 領域 | dinxnai-skills | `dinxnai` | ECPay、自訂網域等可重用的「prerequisites → do → checklist」組 |
| 專案 | 每個專案 | （範本複製） | AGENTS.md、verify-app、CI、ESLint 規則、里程碑檔 |

dstack 的 marketplace 同時列出兩個 plugin。`dinxnai` 用 `strict: false`，由 marketplace 的條目當 manifest，所以 dinxnai-skills 不需要改任何檔案就能安裝（已用 `claude plugin install` 實測過）。

## 從 pstack 保留、簡化、捨棄了什麼

| pstack | dstack | 處理 |
|---|---|---|
| poteto-mode（22 本 playbook、24 條原則） | ding-mode（7 本 playbook、12 條原則） | 簡化：只留小型全端專案用得到的 |
| how、why | how、why | 保留；why 多了 Notion 當來源 |
| architect | architect | 改寫成針對 zod、Supabase、API 契約，固定比兩個方案 |
| tdd | tdd | 保留「只在測試路徑便宜時用」的精神 |
| blast-radius | blast-radius | 保留 5 級證據強度 |
| create-verification-skill | create-verify | 專注在 Chrome DevTools / Playwright MCP 與網頁流程 |
| interrogate（3 模型審查團） | cross-review | 改成 Codex 一家；保留「只留重現得出來的問題」 |
| opening-a-pr + babysit + shipping | ship | 合併成一個，加上 Vercel preview 檢查；不合併 PR |
| correct | correct | 保留；規則表寫進 AGENTS.md |
| show-me-your-work | log-decisions | 簡化成 TSV 加早上的摘要 |
| pause-safely + session-pickup | handoff | **重點強化**：用來在 Claude 和 Codex 之間交接，應付用量上限 |
| （無） | milestone | 新增：把 m0/m1/m2 三件組通用化，並和 dinxnai 串接 |
| （無） | stack-supabase、stack-vercel | 新增：技術棧專用規則 |
| （無） | init-project | 新增：專案範本與防呆設定 |
| sharpen | sharpen | 保留，只在手動呼叫時執行 |
| poteto-help | dstack-help | 保留 |
| arena、swarm | — | 捨棄：太耗用量；需要時用 architect 比兩個方案 |
| autopilot-full / -stack、orchestrate | overnight playbook | 簡化：一個分支、一張 PR、不合併 |
| formal verification、statechart、hillclimb、trace forensics | — | 捨棄：小型網頁專案很少用到 |
| benny（Cursor Automations） | — | 捨棄：只能在 Cursor 跑 |
| Comment Sicko、unslop、ketchup | — | 先不做；需要時再加 |

## 信任曲線

| 等級 | 狀態 | dstack 對應 |
|---|---|---|
| L1 | 人全程盯 | 只用 how、why、architect |
| L2 | AI 交證據，人看證據合併 | **目前目標**：verify-app + cross-review + ship |
| L3 | AI 自己接單、重現 | `issue` playbook：GitHub issue 加上 `ai-fix` label 就開始跑，結果是推好的分支和一鍵開 PR 的連結（[issue-to-pr.md](issue-to-pr.md#繁體中文)） |
| L4 | 獨立驗收團全過就自動合併 | 暫不做；要等 L2 的證據品質穩定，而且需要更多額度 |

## 未來可能加的

- `reflect`：長任務結束後，把學到的做法寫回 skill。
- `automate-me`：從對話紀錄產生每個人自己的 `-mode`（團隊有 2–3 人時）。
- Playwright 對 Vercel preview 的 smoke test 放進 CI。
- Jira 接入：Jira Automation 收到單子就在 GitHub 開 issue 並觸發流程；merge 後透過 GitHub for Jira 把單子改成 Done。
- 讓 bot（例如遊戲內回報後端、Jira 橋接）開的 issue 也能觸發：`allowed_bots` 只放自己的 App，或改用 `repository_dispatch`。
