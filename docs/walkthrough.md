# dstack walkthrough: real scenarios, step by step

**English** · [繁體中文](#繁體中文)

This walkthrough shows four real situations, with the exact commands to type and what dstack does behind the scenes: which skills it reads, which subagents it calls, and where it stops to wait for you.

The example project is a typical small full-stack app called **taskboard**: Vite + React + TypeScript, shadcn/Tailwind, Supabase (Postgres + Auth), Vercel (static site + `api/` functions), with an existing `CLAUDE.md`, a couple of skills in `.claude/skills/`, and a basic CI workflow. Swap in your own project; the flow is the same.

> What follows is what the skills instruct the agent to do. The agent adapts details to the situation, so on your first runs watch whether it follows the playbook, and fix the skill (or open an issue) where it drifts.

- [1. Install the plugin](#1-install-the-plugin)
- [2. First time in a project dstack hasn't seen](#2-first-time-in-a-project-dstack-hasnt-seen)
- [3. Adding a feature](#3-adding-a-feature)
- [4. Fixing a bug](#4-fixing-a-bug)
- [Cheat sheet](#cheat-sheet)

---

## 1. Install the plugin

```text
/plugin marketplace add dingcheng1204/dstack
/plugin install dx@dstack
/plugin install dinxnai@dstack          ← only if you need ECPay payments or custom-domain skills
/plugin marketplace add openai/codex-plugin-cc
/plugin install codex@openai-codex
/reload-plugins
/codex:setup                            ← checks that Codex CLI is installed and logged in
```

Check that it worked:

- Typing `/dx:` lists 18 skills, and `/agents` shows `dx:scout` and `dx:reviewer`.
- Try `/dx:dstack-help I want to fix a bug, what should I use?` It only answers (skill name, why, a ready prompt) and changes nothing.
- The hooks are live in every project: ask Claude to edit `.env.local` or run `git push --force` and it gets blocked.

Behind the scenes: about 1.6k tokens are added to every session (skill names and descriptions only). A skill's full instructions load only when it's used.

---

## 2. First time in a project dstack hasn't seen

### Step A: set up the project

```text
cd taskboard
claude
/dx:init-project
```

**What happens**

1. It runs `init-project/scripts/init.sh .`, which adds only what's missing and never overwrites anything:

| File | Result in a typical existing project |
|---|---|
| `AGENTS.md` | **Created** from the template |
| `CLAUDE.md`, `.github/workflows/ci.yml`, `.mcp.json` | Already exist → **left alone**, listed as "merge by hand" |
| `eslint.dstack.js`, `tsconfig.dstack.json`, PR template | Created |
| `.gitignore` | `.dstack/` added |
| `.agents/skills/` | Created. If `.claude/skills/` is already a real folder with your skills, it stays as is |

2. It then merges by hand, following step 2 of the skill:
   - **CLAUDE.md → AGENTS.md**: project facts and rules (stack, commands, "validate every API response with zod", conventions) move into AGENTS.md. CLAUDE.md shrinks to `@AGENTS.md` plus Claude-only notes, such as which project skill to load for which folder. Now Codex reads the same rules.
   - **ESLint**: adds `...dstack` at the end of your `eslint.config.js` export (inside `tseslint.config(...)` if you use that helper). It runs `npx eslint .` first; any existing violation gets fixed or explicitly allow-listed with a dated comment. A rule like "never import a model SDK in `src/`" that used to be a sentence in CLAUDE.md is now enforced.
   - **CI**: if you already have a `check` script that does more than CI runs (say an extra codegen check), it suggests making CI run `npm run check` and adding the gitleaks job. It also adapts CI to your package manager (bun, pnpm or npm).
   - **tsconfig**: adds stricter flags. If `noUncheckedIndexedAccess` produces many errors, it leaves it off and lists it as a follow-up instead of sprinkling `!`.
3. It fills in AGENTS.md, runs `npm run check`, commits on a branch (`chore: set up dstack`) and opens a PR with **ship**, which includes the first Codex review.

**Waiting on you**: review and merge the PR; decide whether to turn on branch protection for `main`.

### Step B: create the app's own verification skill

```text
/dx:create-verify
```

**What happens**

1. It reads how to run the app from the repo: `npm run dev`, the port (5173 for Vite), the required `VITE_*` env vars, how sign-in works. It asks only for what it can't see, such as a test account.
2. It generates `.agents/skills/verify-app/SKILL.md` and a feature map, for example `features/sign-in.md`, `features/create-task.md`, `features/share-project.md`, `features/settings.md`.
3. It symlinks `verify-app` into `.claude/skills/` so Claude Code sees it.
4. It **runs one journey end to end** (screenshots under `.dstack/evidence/`) before handing it over.

> **Apps with a canvas, map or chart at the core** (games, Three.js, Mapbox, dashboards): Chrome DevTools' `take_snapshot` reads the page's accessibility tree and can't see what's drawn inside a `<canvas>`. Expect it to verify with screenshots plus console output, read app state with `evaluate_script`, or propose a dev-only debug handle such as `window.__app` that exposes state. Adding that handle is a design decision worth approving.

---

## 3. Adding a feature

Example: users want to archive projects. Archived projects disappear from the main list but can be restored.

```text
/dx:ding-mode Let users archive and restore projects. Archived projects are hidden from the main list and shown under an "Archived" filter.
Show me two designs with /dx:architect first; build after I pick one.
Finish condition: npm run check passes, verify-app shows archive → hidden → restore → visible again, and a second user still can't see the first user's projects.
```

**Prompt tips**: give a finish condition that can pass or fail. "Architect first, build after I pick" overrides a default, so it's fine to name the skill; don't list the others.

**What happens (feature playbook)**

| Step | What it does | Skill / agent |
|---|---|---|
| 0 | Reads AGENTS.md, picks the `feature` playbook, copies its steps into the todo list | `ding-mode` → `playbooks/feature.md` |
| 1 | **Traces the current code**: the `projects` table and its RLS policies, the API helper, the list component and its query | `how`; bulk reading goes to **`dx:scout`** (Haiku) |
| 2 | **Shapes it**: two genuinely different options, e.g. A = an `archived_at timestamptz` column filtered in the query, B = a `status` enum (`active` / `archived`) with a discriminated union in TypeScript. Each comes with the migration SQL, RLS impact, zod schema, API types and caller code. Prefers the smaller change | `architect` |
| ⏸ | **Waits for you to pick** | |
| 3 | Small verifiable units, each checked and committed: migration + regenerated types → API → UI → tests | `tdd` where a cheap test path exists |
| 3a | Writes the migration as a file, keeps RLS correct, regenerates types locally | `stack-supabase` (loads automatically) |
| — | After every `.ts`/`.tsx` edit, the hook runs ESLint on that file and feeds errors back | `post_edit_check.py` |
| 4 | **Verifies the real flow**: archive → gone from the list → restore → back, the empty "Archived" state, and a second account that still can't see the projects. Adds `features/archive-project.md` to the feature map | `verify-app` |
| 5 | `npm run check` | |
| 6 | Tidies commits, runs the four gates | `ship` |
| 6a | **Codex review**: it may ask you to type `/codex:review --base main` or run `codex exec -s read-only` itself. Because RLS changed, it uses adversarial mode. Every finding is reproduced before anything is fixed | `cross-review`; falls back to **`dx:reviewer`** without Codex |
| 6b | `gh pr create` with the evidence table; finds the Vercel preview, reruns the journey there, checks runtime errors | `ship`, `stack-vercel` |

**You get** a PR with screenshot paths, the check output, the preview URL and the Codex review table (finding / reproduced? / action). **It never merges.**

**It stops to ask you**: when choosing the design, and before `supabase db push` (the hook asks for confirmation) when the migration needs to reach the remote database.

**A bigger feature with outside setup** (e.g. email invitations through Resend): use a milestone instead.

```text
/dx:ding-mode milestone m4-invites: invite a teammate by email. List the prerequisites first; I'll set the API keys myself.
```

It writes `docs/milestones/m4-invites/` (prerequisites, plan, checklist), checks what it can (env var names present in Vercel, table exists) and leaves the manual steps to you.

---

## 4. Fixing a bug

### Scenario: "saving a task sometimes creates two copies"

```text
/dx:ding-mode Saving a task sometimes creates two identical tasks. Reproduce it first, then fix it. Don't guess the cause up front.
```

**Prompt tip**: don't open with your guess. The agent will only look where you point.

**What happens (bug-fix playbook)**

| Step | What it does | Skill / agent |
|---|---|---|
| 1 | **Reproduces it itself** in the browser: double-click Save, submit on a slow network (throttling in Chrome DevTools), press Enter while the button is also clicked | `verify-app`; `scout` finds the form, mutation and API code |
| 2 | **Finds the cause**: candidate hypotheses (double submit with no disabled state, a retry in the data-fetching layer, the API inserting without an idempotency key, a missing unique constraint). Checks who changed this area recently | `why` (`git log -S` on the save handler) |
| 2a | Rules out each hypothesis with evidence: network panel request count, server logs, rows in the table. If two fixes based on one assumption fail, it tests the assumption itself | principle: attack-the-premise |
| 3 | **Writes a failing check**: a Vitest test for the API handler or mutation, if that path is cheap; otherwise exact repro steps to rerun | `tdd` |
| 4 | **Fixes at the root**: e.g. a client-generated request ID plus a unique constraint and upsert on the server, so retries converge, rather than only disabling the button | principles: fix-root-causes, make-operations-idempotent; `stack-supabase` for the constraint |
| 5 | **Verifies on the same surface**: the test goes green, the double-click repro now creates one task, the console is clean | `verify-app` |
| 6 | Removes debug logs; commits the test first, the fix second | |
| 7 | Notes the bug class for `correct` if it could repeat | |
| 8 | Opens the PR with a Codex review. The save path is shared, so it may also run `blast-radius` to check other forms that use the same helper | `ship`, `cross-review`, `blast-radius` |

### Variation 1: the Vercel preview returns 500, local works

```text
/dx:ding-mode On PR #12's Vercel preview, POST /api/summarize returns 500. It works locally.
```

`stack-vercel` loads automatically. It reads the real error with the Vercel MCP (`get_runtime_errors`, `get_runtime_logs`). The usual cause is an env var missing in Preview; it checks the variable exists without printing its value. **It won't set it itself**: `vercel env add` is held by the hook for your approval. It tells you which variable name to set in which environment.

### Variation 2: not sure it's a bug, ask first

```text
/dx:how When a user saves a task, what path does the request take from the form to the database?
/dx:why Why does the tasks API wait for the realtime event before returning?
```

Both are read-only and answer with `file:line` and commit evidence.

### Variation 3: Claude's usage runs low halfway through

```text
/dx:handoff
```

It commits and pushes the branch, writes `HANDOFF.md` (goal, done, next three steps, failed attempts), and gives you the resume commands:

- in Claude Code: `/codex:rescue Read HANDOFF.md and continue from Next steps`
- or in a terminal: `codex "Read HANDOFF.md and AGENTS.md, then continue from 'Next steps'. Run the verify commands before you say done."`

When Codex finishes, Claude becomes the reviewer.

### The same kind of bug shows up again

```text
/dx:correct This is the second time a form submitted twice because the button wasn't disabled while saving.
```

It turns the lesson into a check that fails, not another line of text: for example a shared `useSubmit` hook that every form must use, enforced with an ESLint `no-restricted-syntax` rule against raw `onSubmit` handlers that call the API directly. It proves the check fails on the real past mistake and adds a row to the rule table in AGENTS.md.

---

## Cheat sheet

| You want to | Command | Main skills / agents | It waits for you when |
|---|---|---|---|
| Set up a project the first time | `/dx:init-project` → `/dx:create-verify` | init-project, create-verify | merging the PR, branch protection |
| Add a feature | `/dx:ding-mode <feature> + finish condition` | how, scout, architect, tdd, stack-*, verify-app, cross-review, ship | picking a design, remote DB changes, merging |
| A bigger feature with outside setup | `/dx:ding-mode milestone m<N>-<name>` | milestone (+ dinxnai) | setting keys by hand, merging |
| Fix a bug | `/dx:ding-mode <symptom>. Reproduce first.` | scout, why, tdd, verify-app, blast-radius, cross-review, ship | merging |
| Ask a question | `/dx:how`, `/dx:why`, `/dx:blast-radius` | scout | never |
| Usage running low | `/dx:handoff`, then `/codex:rescue` | handoff | — |
| Same mistake twice | `/dx:correct` | correct | merging |
| Before bed | `/dx:ding-mode I'm going to bed… finish condition… don't merge` | overnight, log-decisions | in the morning: the PR and `/dx:log-decisions` |

Suggested first session: `init-project` → `create-verify` → one small bug. That exercises most of the loop with low risk.

---
---

# 繁體中文

[English](#dstack-walkthrough-real-scenarios-step-by-step) · **繁體中文**

**dstack 實戰演練：真實情境逐步示範**

這份文件用四個真實情境，說明每一步要打什麼指令，以及 dstack 在背後做什麼：讀哪些 skill、叫哪個 subagent、在哪裡停下來等你。

範例專案是一個典型的小型全端 app，叫 **taskboard**：Vite + React + TypeScript、shadcn/Tailwind、Supabase（Postgres + Auth）、Vercel（靜態網站 + `api/` functions）。它原本就有 `CLAUDE.md`、`.claude/skills/` 裡的幾個 skill，以及基本的 CI。換成你自己的專案，流程也一樣。

> 以下是 skill 指示 agent 做的事。實際執行時 agent 會依現場調整細節，所以頭幾次使用請留意它有沒有照 playbook 走；走歪的地方就修改 skill（或開 issue）。

- [1. 安裝 plugin](#1-安裝-plugin)
- [2. 第一次進入 dstack 沒看過的專案](#2-第一次進入-dstack-沒看過的專案)
- [3. 加新功能](#3-加新功能)
- [4. 修 bug](#4-修-bug)
- [速查表](#速查表)

---

## 1. 安裝 plugin

```text
/plugin marketplace add dingcheng1204/dstack
/plugin install dx@dstack
/plugin install dinxnai@dstack          ← 需要 ECPay 金流或自訂網域 skill 時才裝
/plugin marketplace add openai/codex-plugin-cc
/plugin install codex@openai-codex
/reload-plugins
/codex:setup                            ← 確認 Codex CLI 已安裝並登入
```

確認裝好了：

- 打 `/dx:` 會列出 18 個 skill；`/agents` 裡看得到 `dx:scout` 和 `dx:reviewer`。
- 試打 `/dx:dstack-help 我想修 bug 該用什麼？` 它只會回答（skill 名稱、原因、可以直接用的 prompt），不會改任何東西。
- hook 在每個專案都生效：叫 Claude 改 `.env.local` 或執行 `git push --force`，都會被擋下來。

背後的狀況：每個 session 固定多吃約 1.6k token（只有 skill 名稱和說明）。skill 的完整內容要到被叫用時才會載入。

---

## 2. 第一次進入 dstack 沒看過的專案

### 步驟 A：初始化

```text
cd taskboard
claude
/dx:init-project
```

**背後會發生的事**

1. 執行 `init-project/scripts/init.sh .`，只補缺的檔案，已存在的一律不覆蓋：

| 檔案 | 在典型的既有專案裡 |
|---|---|
| `AGENTS.md` | **新建**，是範本 |
| `CLAUDE.md`、`.github/workflows/ci.yml`、`.mcp.json` | 已存在，**不動**，列為「要手動合併」 |
| `eslint.dstack.js`、`tsconfig.dstack.json`、PR 範本 | 新建 |
| `.gitignore` | 補上 `.dstack/` |
| `.agents/skills/` | 新建。如果 `.claude/skills/` 本來就是放你 skill 的真資料夾，保持原樣 |

2. 接著照 skill 的步驟 2 手動合併：
   - **CLAUDE.md → AGENTS.md**：專案事實和規則（技術棧、指令、「API 回應一律用 zod 驗證」、各種慣例）搬進 AGENTS.md。CLAUDE.md 縮成 `@AGENTS.md`，再加上只有 Claude 用得到的說明，例如哪個資料夾要先載入哪個專案 skill。這樣 Codex 讀得到同一套規則。
   - **ESLint**：在 `eslint.config.js` 匯出的陣列最後加上 `...dstack`（用 `tseslint.config(...)` 的話，就加在它的參數最後）。它會先跑 `npx eslint .`，既有的違規要嘛修掉，要嘛加上註明日期的例外。原本只是 CLAUDE.md 裡一句「`src/` 不能 import 模型 SDK」，現在有了真正的強制力。
   - **CI**：如果你的 `check` script 比 CI 多跑了東西（例如額外的程式碼產生檢查），它會建議讓 CI 直接跑 `npm run check`，並加上 gitleaks job。它也會依套件管理工具（bun、pnpm 或 npm）調整 CI。
   - **tsconfig**：加上更嚴格的設定。`noUncheckedIndexedAccess` 報錯太多時先不開，列成 follow-up，不會到處補 `!`。
3. 填好 AGENTS.md，跑 `npm run check`，在分支上 commit（`chore: set up dstack`），用 **ship** 開 PR，這時會做第一次 Codex 審查。

**等你做的事**：看 PR 並合併；決定 `main` 要不要開 branch protection。

### 步驟 B：建立這個 app 專屬的驗證 skill

```text
/dx:create-verify
```

**背後會發生的事**

1. 從 repo 讀出怎麼跑起來：`npm run dev`、port（Vite 預設 5173）、需要的 `VITE_*` env、登入方式。看不出來的才問你，例如測試帳號。
2. 產生 `.agents/skills/verify-app/SKILL.md` 和功能地圖，例如 `features/sign-in.md`、`features/create-task.md`、`features/share-project.md`、`features/settings.md`。
3. 在 `.claude/skills/` 裡加一個 `verify-app` 的 symlink，讓 Claude Code 看得到。
4. **實際跑通一個流程**（截圖存在 `.dstack/evidence/`），才交給你。

> **核心畫面是 canvas、地圖或圖表的 app**（遊戲、Three.js、Mapbox、儀表板）：Chrome DevTools 的 `take_snapshot` 讀的是網頁的無障礙樹，看不到 `<canvas>` 裡畫了什麼。它比較可能用截圖加 console 判斷、用 `evaluate_script` 讀 app 狀態，或提議加一個只在開發模式存在的 `window.__app` 來暴露狀態。加不加這個掛鉤，是一個值得你點頭的設計決定。

---

## 3. 加新功能

範例：使用者想封存專案。封存的專案從主列表消失，但可以還原。

```text
/dx:ding-mode 讓使用者可以封存和還原專案。封存的專案不出現在主列表，放在「已封存」篩選裡。
先用 /dx:architect 給我兩個設計，我選了再做。
完成條件：npm run check 通過；verify-app 看到 封存 → 消失 → 還原 → 出現；第二個使用者仍然看不到第一個使用者的專案。
```

**寫 prompt 的重點**：給可以判斷過或不過的完成條件。「先 architect，我選了再做」是在覆寫預設，可以點名；其他 skill 不用列。

**背後的流程（feature playbook）**

| 步驟 | 它在做什麼 | skill / agent |
|---|---|---|
| 0 | 讀 AGENTS.md，選定 `feature` playbook，把步驟列成 todo | `ding-mode` → `playbooks/feature.md` |
| 1 | **追蹤現況**：`projects` 表和它的 RLS policy、API helper、列表元件和它的查詢 | `how`；大量讀檔交給 **`dx:scout`**（Haiku） |
| 2 | **定形狀**：兩個真正不同的方案，例如 A 是加 `archived_at timestamptz` 欄位、在查詢裡過濾，B 是 `status` enum（`active` / `archived`）配上 TypeScript 的 discriminated union。每個方案都附 migration SQL、對 RLS 的影響、zod schema、API 型別、呼叫端程式碼。會偏向改動較小的方案 | `architect` |
| ⏸ | **停下來等你選** | |
| 3 | 拆成可驗證的小單元，各自檢查並 commit：migration + 重新產生型別 → API → UI → 測試 | 有便宜的測試路徑時用 `tdd` |
| 3a | migration 寫成檔案、維持 RLS 正確、在本機重新產生型別 | `stack-supabase`（自動載入） |
| — | 每次改 `.ts`/`.tsx`，hook 都會對那個檔跑 ESLint，有錯就回報 | `post_edit_check.py` |
| 4 | **驗證真實流程**：封存 → 從列表消失 → 還原 → 回來；「已封存」沒資料時的畫面；第二個帳號仍然看不到這些專案。在功能地圖加上 `features/archive-project.md` | `verify-app` |
| 5 | `npm run check` | |
| 6 | 整理 commit，跑四道關卡 | `ship` |
| 6a | **Codex 審查**：它可能請你打 `/codex:review --base main`，或自己跑 `codex exec -s read-only`。因為動到了 RLS，會用 adversarial 模式。每條意見都要先重現才修 | `cross-review`；沒有 Codex 時改用 **`dx:reviewer`** |
| 6b | 用 `gh pr create` 開 PR 並附證據表；找到 Vercel preview，在 preview 上再跑一次流程，檢查 runtime error | `ship`、`stack-vercel` |

**你會拿到**：一張 PR，內含截圖路徑、check 結果、preview 網址和 Codex 審查表（意見 / 重現了嗎 / 處理方式）。**它不會自己合併。**

**會停下來問你的時候**：選設計時；migration 要推到遠端資料庫時，`supabase db push` 會被 hook 擋下來要你確認。

**需要外部設定的大功能**（例如透過 Resend 寄邀請信）：改用 milestone。

```text
/dx:ding-mode milestone m4-invites：用 email 邀請隊友。先列 prerequisites，API 金鑰我自己設。
```

它會寫出 `docs/milestones/m4-invites/`（prerequisites、plan、checklist），自己能檢查的部分先檢查（Vercel 裡有沒有那個 env 名稱、資料表在不在），手動的步驟留給你。

---

## 4. 修 bug

### 情境：「存任務時偶爾會出現兩筆一樣的」

```text
/dx:ding-mode 存任務時偶爾會出現兩筆一模一樣的任務。先重現再修，不要一開始就猜原因。
```

**寫 prompt 的重點**：不要一開始就說你的猜測，agent 只會往你指的方向找。

**背後的流程（bug-fix playbook）**

| 步驟 | 它在做什麼 | skill / agent |
|---|---|---|
| 1 | **自己在瀏覽器重現**：連點兩下「儲存」、在慢速網路下送出（Chrome DevTools 的 throttling）、按 Enter 的同時又點按鈕 | `verify-app`；`scout` 找出表單、mutation、API 的程式 |
| 2 | **找原因**：列出假設（重複送出且按鈕沒有停用、資料存取層自動重試、API 新增時沒有冪等鍵、缺少 unique 限制），並查最近誰改過這塊 | `why`（對儲存的處理函式跑 `git log -S`） |
| 2a | 用證據逐一排除：network 面板的請求數、server log、資料表裡的列。同一個假設上的兩種修法都失敗，就回頭驗證那個假設本身 | 原則：attack-the-premise |
| 3 | **寫一個會失敗的檢查**：路徑便宜的話，對 API handler 或 mutation 寫 Vitest 測試；不便宜就寫下可以重跑的重現步驟 | `tdd` |
| 4 | **從根源修**：例如 client 產生一個請求 ID，server 端加 unique 限制並用 upsert，讓重試收斂成一筆，而不是只把按鈕停用 | 原則：fix-root-causes、make-operations-idempotent；限制的部分照 `stack-supabase` |
| 5 | **在同一個介面驗證**：測試轉綠，連點兩下只產生一筆，console 沒有錯誤 | `verify-app` |
| 6 | 移除除錯用的 log；先 commit 測試，再 commit 修正 | |
| 7 | 這類 bug 可能再發生的話，記下來留給 `correct` | |
| 8 | 開 PR 並做 Codex 審查。儲存流程是共用的，可能加跑 `blast-radius`，確認其他用同一個 helper 的表單沒受影響 | `ship`、`cross-review`、`blast-radius` |

### 變化 1：Vercel preview 回 500，本機正常

```text
/dx:ding-mode PR #12 的 Vercel preview 上 POST /api/summarize 回 500，本機正常。
```

`stack-vercel` 會自動載入。它用 Vercel MCP（`get_runtime_errors`、`get_runtime_logs`）看實際錯誤。最常見的原因是 Preview 環境少了某個 env，它會用不印出值的方式確認變數在不在。**它不會自己去設**：`vercel env add` 會被 hook 擋下來等你核准。它會告訴你要在哪個環境設哪個變數名稱。

### 變化 2：不確定是不是 bug，先問

```text
/dx:how 使用者存任務時，請求從表單到資料庫經過哪些地方？
/dx:why 為什麼 tasks API 要等 realtime 事件回來才回應？
```

兩個都是唯讀，回答附 `file:line` 和 commit 證據。

### 變化 3：修到一半 Claude 額度快用完

```text
/dx:handoff
```

它會 commit 並 push 分支，寫好 `HANDOFF.md`（目標、做完的部分、接下來三步、失敗過的做法），然後給你接手指令：

- 在 Claude Code 裡：`/codex:rescue Read HANDOFF.md and continue from Next steps`
- 或在終端機：`codex "Read HANDOFF.md and AGENTS.md, then continue from 'Next steps'. Run the verify commands before you say done."`

Codex 做完以後，換 Claude 當審查者。

### 同一種 bug 第二次出現

```text
/dx:correct 這是第二次因為存檔時按鈕沒停用，導致表單送出兩次
```

它會把教訓變成會失敗的檢查，而不是再多寫一句說明。例如做一個所有表單都必須使用的共用 `useSubmit` hook，再用 ESLint 的 `no-restricted-syntax` 禁止直接在 `onSubmit` 裡呼叫 API。它會證明這個檢查在過去那次真實的錯誤上會失敗，並在 AGENTS.md 的規則表加一列。

---

## 速查表

| 你要做的事 | 指令 | 主要 skill / agent | 停下來等你的時候 |
|---|---|---|---|
| 第一次設定專案 | `/dx:init-project` → `/dx:create-verify` | init-project、create-verify | 合併 PR、branch protection |
| 加新功能 | `/dx:ding-mode <功能> + 完成條件` | how、scout、architect、tdd、stack-*、verify-app、cross-review、ship | 選設計、遠端資料庫、合併 |
| 需要外部設定的大功能 | `/dx:ding-mode milestone m<N>-<名稱>` | milestone（+ dinxnai） | 手動設金鑰、合併 |
| 修 bug | `/dx:ding-mode <症狀>，先重現再修` | scout、why、tdd、verify-app、blast-radius、cross-review、ship | 合併 |
| 問問題 | `/dx:how`、`/dx:why`、`/dx:blast-radius` | scout | 不會停 |
| 額度快用完 | `/dx:handoff`，然後 `/codex:rescue` | handoff | — |
| 同一個錯第二次 | `/dx:correct` | correct | 合併 |
| 睡前交代 | `/dx:ding-mode 我要去睡了…完成條件…不要合併` | overnight、log-decisions | 早上看 PR 和 `/dx:log-decisions` |

建議第一次照順序跑：`init-project` → `create-verify` → 一個小 bug。這樣風險低，又能走過大部分的流程。
