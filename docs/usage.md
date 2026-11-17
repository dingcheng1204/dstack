# dstack usage guide

**English** · [繁體中文](#繁體中文)

Every skill is described the same way: **when to use it**, **how to call it**, **what it does**, **what it produces**, and an **example**. In Claude Code the command is `/dx:<skill>`; in Codex it is `$<skill>`. Wherever this guide says `/dx:`, use `$` in Codex.

- [ding-mode and playbooks](#ding-mode-and-playbooks)
- [Understand: how, why](#understand-how--why)
- [Design and build: architect, tdd](#design-and-build-architect--tdd)
- [Verify: create-verify, verify-app, blast-radius](#verify-create-verify--verify-app--blast-radius)
- [Review and ship: cross-review, ship](#review-and-ship-cross-review--ship)
- [Make the environment stronger: correct](#make-the-environment-stronger-correct)
- [Long tasks: handoff, log-decisions](#long-tasks-handoff--log-decisions)
- [Milestones: milestone and dinxnai](#milestones-milestone-and-dinxnai)
- [Stack rules: stack-supabase, stack-vercel](#stack-rules-stack-supabase--stack-vercel)
- [Setup and helpers: init-project, sharpen, dstack-help](#setup-and-helpers-init-project--sharpen--dstack-help)
- [Prompting tips](#prompting-tips)

---

## ding-mode and playbooks

**When**: any task that takes more than a line or two.

**How**: `/dx:ding-mode <the result you want>`. State the goal and constraints only. **Don't list which skills to use**; the playbooks already set the order. Name a skill only to override a default.

**What it does**

1. Restates the goal in one sentence, plus the smallest change that achieves it.
2. Reads `AGENTS.md` to find the check command and where verify-app lives.
3. Picks a playbook, copies its steps into the todo list verbatim, and follows them.
4. Ends with a three-part reply: **what changed**, **evidence**, **waiting on you**.

**The six playbooks**

| Playbook | Typical wording | Key steps |
|---|---|---|
| investigation | "how does it work", "why", "is it safe" | Read-only; answers cite `file:line`; lists what the record doesn't say |
| bug-fix | "broken", "doesn't respond", "error" | Reproduce it yourself → rule out hypotheses with evidence → write a failing check → fix at the root → verify on the same surface → commit the test first, then the fix → ship |
| feature | "add", "build" | how → architect → split into verifiable units → check and commit each unit → run the full flow in verify-app (including error paths) → ship |
| refactor | "refactor", "clean up", "move" | Pin behavior with tests or journeys first → delete before adding → one mechanical change at a time → delete the old API once callers move → blast-radius → ship |
| milestone | "m3", "milestone", "integrate service X" | See [Milestones](#milestones-milestone-and-dinxnai) |
| overnight | "I'm going to bed", "don't stop", "run until done" | Agree a finish condition → new branch → start the decision log → each round: small change, verify, commit only on progress → park anything it can't do alone and keep going → open a PR but never merge |

**Always stops to ask you**: production deploys, remote database changes, deleting data, real payments, force-pushing shared branches, merging PRs. In overnight mode these are logged as `parked` instead of stopping the whole task.

**Examples**

```text
/dx:ding-mode The links in the price-alert emails sent through Resend are broken in Gmail. Reproduce first, then fix.
```

```text
/dx:ding-mode Split src/hooks/useFlights.ts into a data-access layer and a UI-state layer. Behavior must not change.
```

---

## Understand: how / why

### how

**When**: before changing an unfamiliar area, or when you want to know "where does X live and how does it run".

**What it does**: bulk reading goes to `dx:scout` (Haiku); the main conversation checks only the 2–4 most important lines itself. When the answer depends on runtime (env, data, RLS), it observes instead of guessing.

**Output**: a short summary, the flow as steps with `file:line`, a mermaid diagram when more than four parts interact, "where to change X", and what wasn't verified.

```text
/dx:how After a subscription payment succeeds, how does the frontend know to unlock features?
```

### why

**When**: before deleting a guard that looks redundant, or to find where a strange setting came from.

**What it does**: finds the relevant commits with `git log -L` and `git log -S`, reads PR discussions with `gh pr view --comments`, and checks `docs/`, `decisions.tsv` and milestone files. With the Notion MCP connected, it searches Notion too. On a shallow clone it fetches more history before concluding "there's no record".

**Output**: the reason, quoting what the authors wrote; inferences, labeled as such; what the record doesn't say; and a verdict (safe to remove / keep, it guards X / unknown, test Y first).

```text
/dx:why Why is there a sleep(1000) in the callback handler in src/lib/ecpay.ts?
```

---

## Design and build: architect / tdd

### architect

**When**: the change crosses modules, crosses frontend and backend, or touches tables. The `feature` playbook calls it automatically.

**What it does**: lists every system involved and sketches **two genuinely different** options (where state lives, sync or async, one table or two). Each option comes with zod schemas, table and RLS SQL, API types, and the caller's usage. It picks the one where state has a single owner, callers need to know the least, and secrets stay on the server.

**Output**: the chosen design (written to `docs/design/<slug>.md` when it spans several PRs) and the implementation units in order. **It writes code only after you say "go".**

```text
/dx:architect Let users set "only notify me when the price drops below X". Where is it stored, who compares, and how are notifications de-duplicated?
```

### tdd

**When**: fixing a bug that has a cheap Vitest or pytest path. If a test would need a full environment, external services or heavy mocking, it **skips on purpose**, says why, and uses the closest real check instead (a script, verify-app, curl against the preview).

**What it does**: writes a failing test, confirms it fails because of this bug, fixes, then runs the test, the test file and the check command. Commits go red (test) first, then green (fix).

```text
/dx:tdd Amounts above 1000 are formatted without thousands separators
```

---

## Verify: create-verify / verify-app / blast-radius

### create-verify (once per project)

**What it does**: works out the start command, port, required env and sign-in method from the repo itself, and asks you only for what it can't see (for example a test account). Then it generates:

```text
.agents/skills/verify-app/
├── SKILL.md            # Launch / Doctor / Sign-in / Drive / Evidence / Cleanup / Gotchas
└── features/
    ├── README.md       # journey index
    ├── sign-in.md
    ├── add-route.md
    └── subscribe.md    # each file: what it is / how to reach it / how to drive it / expected result and gotchas
```

It also makes the skill visible in `.claude/skills` (via a symlink). **It runs one journey end to end before handing it over**; a skill that never ran is only a draft.

### verify-app (the generated skill)

Every time a playbook needs proof, it calls this: open pages with the Chrome DevTools MCP, click through, take screenshots, read the console and network, and when needed query tables read-only through the Supabase MCP. Evidence goes to `.dstack/evidence/<date>-<slug>/`.

```text
/verify-app Run the subscribe journey, and use a second account to confirm it can't see the first account's subscription
```

**Upkeep rule**: when a feature changes, update its `features/*.md` file in the same PR.

### blast-radius

**When**: before touching shared code such as API helpers, database types, auth or payments, or any small-looking diff you're not sure about.

**What it does**: listing callers is only the first step. The point is to find the breakage grep won't show: changed semantics, a null that now means something else, a view still using an old column name, env vars that differ between Preview and Production, RLS hiding rows. It then names the 1–2 facts the change's safety depends on and proves each as far up this ladder as is cheap:

1. you said so
2. you pointed at the line
3. you walked the failure path
4. **you ran it** (a small script or test)
5. you reproduced it in the app

**Output**: a table of area / risk / fact it depends on / proof level / evidence, plus a verdict. ship puts this table in the PR.

```text
/dx:blast-radius I want to change alerts.threshold from integer to numeric(10,2)
```

---

## Review and ship: cross-review / ship

### cross-review

**Core rule**: the model that wrote the code never approves it.

| Who wrote it | Who reviews | How |
|---|---|---|
| Claude (normal case) | Codex | ① codex-plugin-cc's `/codex:review --base main` or `/codex:adversarial-review --base main <risks>`; ② without the plugin, `codex exec -s read-only "<prompt>"`; ③ if Codex is unavailable, `dx:reviewer` (same family) |
| Codex (after a handoff) | Claude | `claude -p "<prompt>" --allowedTools "Read,Grep,Glob,Bash(git diff:*),..."` |

**Mode**: standard by default. For changes to auth, RLS, payments, webhooks, migrations, concurrency, or anything that deletes data, it switches to adversarial and names the risk areas.

**Triage rule**: it tries to reproduce every finding. **Only reproducible findings get fixed**; the rest stay in the table with the reason; problems already on the base branch, or out of scope, become follow-ups. Only these block a PR: a bug a user would hit, a failed check, a security or data-loss risk, or a doc the diff made wrong.

**Output**: a table of finding / reproduced? / evidence / action, plus the reviewer and the commit SHA it reviewed. The prompt template is in `skills/cross-review/references/review-prompt.md`.

```text
/dx:cross-review This touches RLS and a webhook; use adversarial
```

### ship

**What it does**

1. Makes sure it's on a feature branch; removes debug logs and temporary pages; tidies the work into small, ordered Conventional Commits.
2. Checks four gates: the check command, verify-app evidence, blast-radius (when shared code is involved), and cross-review (on the current diff).
3. Opens the PR with `gh pr create`, with a body following `references/pr-body.md`: why, what changed, evidence table, review table, blast radius, risks, and what needs you.
4. Waits for CI; finds the preview through the Vercel MCP and fixes build failures from the log; reruns a key journey on the preview and checks for runtime errors.
5. Reports the PR link, CI result and preview URL, then **stops. It never merges.**

```text
/dx:ship
```

---

## Make the environment stronger: correct

**When**: you've corrected the same mistake a second time, or periodically (say every 10 PRs).

**What it does**

1. Finds mistake classes that **happened at least twice** in commits, reverts, PR comments, cross-review tables, `decisions.tsv` and AGENTS.md.
2. Picks the highest level that works, in this order: **architecture** (make the wrong way impossible) → **types** → **ESLint or CI** (the error message says what to use instead) → **tests** → **docs** (last, because nothing fails when someone ignores them).
3. **Proves the new check fails on the real past mistake**, then passes on the fixed code. One commit per class.
4. Updates the "rule / enforced by" table in AGENTS.md.

**Example**: in the voxel project, "never import a model SDK in `src/`" was just a sentence; it becomes a `no-restricted-imports` rule in `eslint.dstack.js`. "Changed a table but forgot to regenerate types" becomes a CI step that runs `supabase gen types` and diffs the result.

```text
/dx:correct Twice now someone created a new supabase client directly inside a component
```

---

## Long tasks: handoff / log-decisions

### handoff

**When**: Claude's usage is near the limit, you're switching to Codex, you're stepping away, or the session is long enough to restart.

**Writing a handoff (`/dx:handoff`)**

1. Stops at a safe point with no half-edited files.
2. Makes a `wip:` commit and pushes it (never on `main`).
3. Writes `HANDOFF.md`: goal, finish condition, what's done, **the next three steps**, **failed approaches (don't repeat)**, the last passing check, how to verify, open questions for you, gotchas.
4. Commits and pushes, then gives you three ways to resume.

**Resuming (`/dx:handoff resume`, or in Codex)**

```bash
codex "Read HANDOFF.md and AGENTS.md, then continue from 'Next steps'. Run the verify commands before you say done."
```

```text
/codex:rescue Read HANDOFF.md and continue from Next steps
```

On resume it first reruns the last passing check to confirm the starting point; when finished it deletes `HANDOFF.md` and ships as usual. **The original writer now becomes the reviewer.**

### log-decisions

**When**: the overnight playbook uses it automatically; call it yourself whenever you want an auditable decision trail.

**Logging**: one row per decision in `decisions.tsv` (time, phase, decision, reason, evidence, result), written with the skill's script:

```bash
bash <skill-dir>/scripts/log.sh decisions.tsv build "use upsert, not insert" "webhooks are retried" "a1b2c3d" kept
```

**Next morning**: `/dx:log-decisions What did you do last night?` first lists **"look at these first"** (relaxed checks, reverted fixes, parked decisions, anything touching auth, money or data), then summarizes each phase, then lists what's waiting on you.

---

## Milestones: milestone and dinxnai

**When**: a feature needs outside setup (accounts, keys, DNS, payments, an email service). This is the general version of the m0/m1/m2 approach used in flight-price-notifier.

**Files**

```text
docs/milestones/m3-seat-alert/
├── prerequisites.md   # accounts, key names (never values), env per environment, manual steps; anything the AI can check is ticked with evidence
├── plan.md            # the architect design + implementation units
└── checklist.md       # acceptance items, each mapped to a verify-app journey or query, with evidence and ✅ / ❌
```

**Division of work with dinxnai**: payments go through `ecpay-prerequisites` → `ecpay-integration` → `ecpay-checklist` (then `ecpay-go-live` before taking real money); custom domains go through the `domain-*` set. If `dinxnai` isn't installed, the first prerequisite is "install the dinxnai plugin".

**New reusable services**: if this milestone integrates a service other projects will use too (a new email or payment provider, say), milestone suggests turning its prerequisites and checklist into a new skill set in dinxnai-skills.

```text
/dx:ding-mode milestone m3-seat-alert: email users when a seat opens up. List the prerequisites first.
```

---

## Stack rules: stack-supabase / stack-vercel

These two skills **don't need to be called by hand**. When a change touches the relevant files (`supabase/migrations/`, RLS, `vercel.json`, `api/`, env), Claude and Codex load them automatically based on their descriptions.

**stack-supabase highlights**

- Schema changes are always migration files (`supabase migration new`), never dashboard edits
- New tables enable RLS in the same migration, with one policy per operation
- External IDs get unique constraints (payment trade numbers, webhook event IDs)
- Apply locally with `supabase db reset`, regenerate types with `supabase gen types`, and commit the types with the migration
- Before shipping: the RLS query, Supabase advisors, and a two-account check in verify-app that neither can see the other's rows
- The service-role key stays on the server; `db push`, remote resets and edge function deploys always ask you first

**stack-vercel highlights**

- `VITE_*` values are bundled into the browser, so they may only hold public values; secrets are read only in `api/`
- New env vars must exist in Development, Preview and Production, and be listed in `.env.example`
- Every PR uses its preview as the verification surface: read the log when a build fails; once live, run a journey and check runtime errors
- `--prod`, promote, rollback, and production env or domain changes always ask you first

---

## Setup and helpers: init-project / sharpen / dstack-help

### init-project

See "First run in a project" in the README. In addition:

- It adapts CI to the project's package manager: bun for `bun.lock`, pnpm for `pnpm-lock.yaml`, npm otherwise. flight-price-notifier uses bun.
- If `noUncheckedIndexedAccess` produces too many errors, leave it off and list it as a follow-up. **Don't** sprinkle `!` everywhere.
- Old `ecpay-*` copies in `.claude/skills/` can be deleted once dinxnai is installed (it asks first).
- Branch protection is your call; it only gives you the command.

### sharpen

Rewrites a short request into a deeper prompt: what a top professional would also do, which raw material to start from, which tools to use, and what would prove the result is right. **It returns only the rewritten prompt and doesn't do the task.**

```text
/dx:sharpen Make the home page load faster
```

### dstack-help

Ask "which skill fits this", and it gives you the skill name, the reason and a ready-to-paste prompt.

---

## Prompting tips

Adapted from pstack's official list of pitfalls:

- **State the goal and constraints, not the skill order.** The playbooks already set it.
- **Give a finish condition that can pass or fail.** "Make it better" can't be verified; "`npm run check` passes and the verify-app subscribe journey ends with status active" can. "Work for 4 hours" is not a finish condition.
- **Don't open with your guess at the cause.** The AI will only look where you point. Let it restate the problem first, then add your guess.
- **Don't accept the first design.** Compare two options with architect.
- **Don't let several agents share one working directory.** One branch or worktree per task.
- **Don't let it run all night before you trust it.** Get verify-app solid first, then use overnight.
- **A green build doesn't mean the feature works.** Always look at the real screen or data.
- **The second time you correct the same mistake, use correct** instead of repeating yourself in chat.

---
---

# 繁體中文

[English](#dstack-usage-guide) · **繁體中文**

**dstack 詳細用法**

每個 skill 都依同樣的格式說明：**什麼時候用**、**怎麼叫**、**它會做什麼**、**產出什麼**、**範例**。Claude Code 的指令是 `/dx:<skill>`，Codex 是 `$<skill>`。下文寫 `/dx:` 的地方，在 Codex 裡都換成 `$`。

- [ding-mode 與 playbook](#ding-mode-與-playbook)
- [理解：how、why](#理解how--why)
- [設計與實作：architect、tdd](#設計與實作architect--tdd)
- [驗證：create-verify、verify-app、blast-radius](#驗證create-verify--verify-app--blast-radius)
- [審查與交付：cross-review、ship](#審查與交付cross-review--ship)
- [讓環境變強：correct](#讓環境變強correct)
- [長任務：handoff、log-decisions](#長任務handoff--log-decisions)
- [里程碑：milestone 與 dinxnai](#里程碑milestone-與-dinxnai)
- [技術棧規則：stack-supabase、stack-vercel](#技術棧規則stack-supabase--stack-vercel)
- [設定與輔助：init-project、sharpen、dstack-help](#設定與輔助init-project--sharpen--dstack-help)
- [寫 prompt 的訣竅](#寫-prompt-的訣竅)

---

## ding-mode 與 playbook

**什麼時候用**：任何不是一兩行就能解決的任務。

**怎麼叫**：`/dx:ding-mode <你要的結果>`。只要寫目標和限制，**不要列出要用哪些 skill**，playbook 已經排好順序了；要改預設時才點名。

**它會做什麼**

1. 用一句話重述目標，以及能達成目標的最小改動。
2. 讀 `AGENTS.md`，找出 check 指令和 verify-app 在哪裡。
3. 選一本 playbook，把步驟原封不動列成 todo，然後照著做。
4. 結尾分三段回覆：**改了什麼**、**證據**、**等你決定的事**。

**6 本 playbook**

| Playbook | 觸發的說法 | 重點步驟 |
|---|---|---|
| investigation | 「怎麼運作」「為什麼」「安不安全」 | 只讀；答案附 `file:line`；列出紀錄裡找不到的部分 |
| bug-fix | 「壞了」「沒反應」「錯誤」 | 自己重現 → 用證據排除假設 → 寫會失敗的檢查 → 從根源修 → 在同一個介面驗證 → 先 commit 測試、再 commit 修正 → ship |
| feature | 「加」「做一個」 | how → architect → 拆成可驗證的小單元 → 每個單元都檢查並 commit → verify-app 走一遍完整流程（含錯誤路徑）→ ship |
| refactor | 「重構」「整理」「搬」 | 先用測試或流程鎖住行為 → 先刪再加 → 每次只做一種機械式改動 → 呼叫端搬完就刪掉舊 API → blast-radius → ship |
| milestone | 「m3」「里程碑」「要接 X 服務」 | 見[里程碑](#里程碑milestone-與-dinxnai) |
| overnight | 「我要去睡了」「不要停」「跑到完成」 | 先講好完成條件 → 新分支 → 開始寫決策紀錄 → 每輪都是「改一點、驗證、有進展才 commit」→ 不能自己做的事先擱置繼續做別的 → 開 PR 但不合併 |

**一定會停下來問你的事**：production 部署、遠端資料庫變更、刪資料、真實金流、force-push 共用分支、合併 PR。過夜模式下這些事會記成 `parked`，不會讓整個任務停住。

**範例**

```text
/dx:ding-mode Resend 寄的價格提醒信，在 Gmail 裡連結是壞的。先重現再修。
```

```text
/dx:ding-mode 把 src/hooks/useFlights.ts 拆成資料存取與畫面狀態兩層，行為不能變。
```

---

## 理解：how / why

### how

**什麼時候用**：要改一個不熟的區塊之前，或想知道「X 在哪裡、怎麼跑」。

**它會做什麼**：大量讀檔交給 `dx:scout`（Haiku），主對話只親自確認最關鍵的 2–4 行；需要看實際執行結果時（env、資料、RLS）就實際觀察。

**產出**：一段摘要、帶 `file:line` 的流程步驟、超過 4 個元件時附一張 mermaid 圖、「要改 X 從哪裡下手」、沒有驗證到的部分。

```text
/dx:how 使用者訂閱付款成功後，前端怎麼知道要解鎖功能？
```

### why

**什麼時候用**：想刪掉一個看起來多餘的保護、或想知道某個奇怪的設定從哪裡來。

**它會做什麼**：用 `git log -L`、`git log -S` 找出相關 commit，再用 `gh pr view --comments` 讀 PR 討論，也會看 `docs/`、`decisions.tsv` 和里程碑檔。連了 Notion MCP 的話，也會搜 Notion。遇到 shallow clone 會先補抓更多歷史，不會直接下「沒有紀錄」的結論。

**產出**：引用作者原話的理由、標明是推論的部分、紀錄沒寫的部分，以及結論（可以刪 / 要保留，它在防 X / 不確定，先測 Y）。

```text
/dx:why src/lib/ecpay.ts 為什麼 callback 處理裡有一段 sleep(1000)？
```

---

## 設計與實作：architect / tdd

### architect

**什麼時候用**：改動會跨模組、跨前後端、或動到資料表。`feature` playbook 會自動呼叫它。

**它會做什麼**：列出所有會碰到的系統，畫出**兩個真正不同**的方案（狀態放哪裡、同步還是非同步、一張表還是兩張），每個方案都附上 zod schema、資料表與 RLS 的 SQL、API 型別、呼叫端用法。選出狀態只有一個擁有者、呼叫端要知道最少、金鑰留在 server 的那一個。

**產出**：選定的設計（跨多張 PR 時寫進 `docs/design/<slug>.md`），以及依序排好的實作單元。**你說「做」之後才會開始寫程式。**

```text
/dx:architect 讓使用者可以設定「價格低於 X 才通知」。要存在哪、誰來比對、通知怎麼去重？
```

### tdd

**什麼時候用**：修 bug，而且有便宜的 Vitest 或 pytest 測試路徑。需要整套環境、外部服務或 mock 一大堆的情況，它會**主動跳過**並說明原因，改用最接近的真實檢查（腳本、verify-app、對 preview 打 curl）。

**它會做什麼**：寫一個會失敗的測試，確認它是因為這個 bug 才失敗，然後修，接著依序跑這個測試、整個測試檔、check 指令。commit 順序是先紅（測試）後綠（修正）。

```text
/dx:tdd 金額格式化在 1000 以上沒有千分位
```

---

## 驗證：create-verify / verify-app / blast-radius

### create-verify（每個專案做一次）

**它會做什麼**：從 repo 本身找出啟動指令、port、需要的 env、登入方式，看不出來的才問你（例如測試帳號）。接著產生：

```text
.agents/skills/verify-app/
├── SKILL.md            # Launch / Doctor / Sign-in / Drive / Evidence / Cleanup / Gotchas
└── features/
    ├── README.md       # 流程索引
    ├── sign-in.md
    ├── add-route.md
    └── subscribe.md    # 每個檔：是什麼 / 怎麼到 / 怎麼操作 / 預期結果與陷阱
```

並讓 `.claude/skills` 看得到它（用 symlink）。**交件前會實際跑通一個流程**，從沒跑過的 skill 只算草稿。

### verify-app（產生出來的那個 skill）

之後 playbook 每次要「證明」時都會叫它：用 Chrome DevTools MCP 開頁面、操作、截圖、讀 console 和 network，必要時用 Supabase MCP 唯讀查資料表。證據放在 `.dstack/evidence/<日期>-<slug>/`。

```text
/verify-app 跑 subscribe 流程，用第二個帳號確認看不到第一個帳號的訂閱
```

**維護規則**：功能改了，就在同一張 PR 更新對應的 `features/*.md`。

### blast-radius

**什麼時候用**：動到共用的東西之前，例如 API helper、資料庫型別、auth、金流，或一個看起來很小但你不放心的 diff。

**它會做什麼**：列呼叫端只是第一步。重點是找出 grep 看不到的破壞：語意改變、null 的意義不同、view 還在用舊欄位名、Preview 和 Production 的 env 不一樣、RLS 把資料藏起來。然後找出「這個改動之所以安全」所依賴的 1–2 個事實，盡量往證據強度高的方向證明：

1. 只是說說
2. 指到程式行
3. 推演過失敗路徑
4. **實際跑過**（寫小腳本或測試）
5. 在 app 裡重現

**產出**：一張「區域 / 風險 / 依賴的事實 / 證據強度 / 證據」的表，加上結論。ship 會把這張表放進 PR。

```text
/dx:blast-radius 我要把 alerts.threshold 從 integer 改成 numeric(10,2)
```

---

## 審查與交付：cross-review / ship

### cross-review

**核心規則**：寫的模型不能審自己的東西。

| 誰寫的 | 誰審 | 怎麼跑 |
|---|---|---|
| Claude（平常） | Codex | ① codex-plugin-cc 的 `/codex:review --base main`，或 `/codex:adversarial-review --base main <風險>`；② 沒裝外掛就用 `codex exec -s read-only "<prompt>"`；③ Codex 不能用時改用 `dx:reviewer`（同家族） |
| Codex（交接後） | Claude | `claude -p "<prompt>" --allowedTools "Read,Grep,Glob,Bash(git diff:*),..."` |

**模式**：預設用 standard。動到 auth、RLS、金流、webhook、migration、併發，或會刪資料時，自動改用 adversarial 並指定風險面。

**分類規則**：每個意見都要試著重現。**重現得出來才修**；重現不出來的留在表上並說明原因；base 分支本來就有的問題，或不在這次範圍內的，開 follow-up。只有以下這些會擋 PR：使用者會碰到的 bug、檢查失敗、安全或資料遺失風險、被改錯的文件。

**產出**：一張「意見 / 重現了嗎 / 證據 / 處理」的表，以及審查者和它審的 commit SHA。prompt 範本在 `skills/cross-review/references/review-prompt.md`。

```text
/dx:cross-review 這次動了 RLS 和 webhook，用 adversarial
```

### ship

**它會做什麼**

1. 確認在 feature 分支上；清掉 debug log 和暫時頁面；整理成小而有順序的 commit（用 Conventional Commits）。
2. 檢查四道關卡：check 指令、verify-app 證據、blast-radius（改動涉及共用程式碼時）、cross-review（在目前的 diff 上）。
3. 用 `gh pr create` 開 PR，內文照 `references/pr-body.md` 寫：Why、改了什麼、證據表、審查表、影響範圍、風險、需要你處理的事。
4. 等 CI 跑完；用 Vercel MCP 找到 preview，build 失敗就讀 log 修正；在 preview 上再跑一次關鍵流程，並檢查 runtime error。
5. 回報 PR 連結、CI 結果和 preview 網址，然後**停下來，不會自己合併**。

```text
/dx:ship
```

---

## 讓環境變強：correct

**什麼時候用**：同一種錯你糾正了第二次；或每隔一段時間（例如每 10 張 PR）跑一次。

**它會做什麼**

1. 從 commit、revert、PR 留言、cross-review 表、`decisions.tsv`、AGENTS.md 找出**出現兩次以上**的錯誤類型。
2. 依序選擇最高的修法層級：**架構**（讓錯的寫法不存在）→ **型別** → **ESLint 或 CI**（錯誤訊息直接告訴你該用什麼）→ **測試** → **文件**（最後才考慮，因為違反了也沒後果）。
3. **證明新檢查真的會在過去那個錯上失敗**，再確認它在修好的 code 上通過。每一類錯一個 commit。
4. 更新 AGENTS.md 的「規則 / 由什麼強制」表。

**範例**：voxel 專案的「`src/` 不能 import 模型 SDK」原本只是一句話，變成 `eslint.dstack.js` 裡的 `no-restricted-imports` 規則；「改了表忘記重新產生型別」變成 CI 跑 `supabase gen types` 並比對差異。

```text
/dx:correct 最近兩次都有人在元件裡直接 new 一個 supabase client
```

---

## 長任務：handoff / log-decisions

### handoff

**什麼時候用**：Claude 的用量快到上限、要換到 Codex、要離開一陣子、或 session 太長需要重開。

**寫交接（`/dx:handoff`）**

1. 停在一個安全點，不留改到一半的檔案。
2. `wip:` commit 並 push（不在 `main`）。
3. 寫 `HANDOFF.md`，內容有：目標、完成條件、做完的部分、**接下來三步**、**失敗過的做法（不要重複）**、最後一次通過的檢查、怎麼驗證、待你決定的事、陷阱。
4. commit 並 push，然後告訴你三種接手指令。

**接手（`/dx:handoff resume` 或在 Codex 裡）**

```bash
codex "Read HANDOFF.md and AGENTS.md, then continue from 'Next steps'. Run the verify commands before you say done."
```

```text
/codex:rescue Read HANDOFF.md and continue from Next steps
```

接手時會先重跑「最後一次通過的檢查」確認起點沒問題；完成後刪掉 `HANDOFF.md`，再照常 ship。**原本寫的那一方，這時變成審查者。**

### log-decisions

**什麼時候用**：overnight playbook 會自動用；你想留下可以稽核的決策紀錄時也可以手動叫。

**紀錄**：每個決策寫一列到 `decisions.tsv`（時間、階段、決定、理由、證據、結果）。用 skill 附的腳本寫：

```bash
bash <skill-dir>/scripts/log.sh decisions.tsv build "改用 upsert，不用 insert" "webhook 會重送" "a1b2c3d" kept
```

**早上回來**：`/dx:log-decisions 昨晚做了什麼？` 會先列「**先看這幾列**」（放寬的檢查、被 revert 的修正、擱置的決定、碰到 auth、錢或資料的事），再逐階段總結，最後列出等你決定的事。

---

## 里程碑：milestone 與 dinxnai

**什麼時候用**：功能需要外部設定（帳號、金鑰、DNS、金流、email 服務）。這是你在 flight-price-notifier 用過的 m0/m1/m2 寫法的通用版。

**檔案**

```text
docs/milestones/m3-seat-alert/
├── prerequisites.md   # 帳號、金鑰名稱（不寫值）、各環境的 env、要手動做的事；AI 能檢查的就打勾並附證據
├── plan.md            # architect 的設計 + 實作單元
└── checklist.md       # 驗收項目，每項對應一個 verify-app 流程或查詢，附證據與 ✅ / ❌
```

**和 dinxnai 的分工**：碰到金流，就改走 `ecpay-prerequisites` → `ecpay-integration` → `ecpay-checklist`（之後要收真錢再跑 `ecpay-go-live`）；碰到網域，就走 `domain-*` 三件組。沒裝 `dinxnai` 時，第一個 prerequisite 就是「安裝 dinxnai plugin」。

**新的可重用服務**：如果這次接的服務以後其他專案也會用（例如新的 email 或金流服務），milestone 會建議把它的 prerequisites 和 checklist 整理成 dinxnai-skills 裡的一組新 skill。

```text
/dx:ding-mode milestone m3-seat-alert：有空位時寄信提醒。先列 prerequisites。
```

---

## 技術棧規則：stack-supabase / stack-vercel

這兩個 skill **不需要手動叫**。只要動到相關檔案（`supabase/migrations/`、RLS、`vercel.json`、`api/`、env），Claude 和 Codex 就會依照 description 自動載入。

**stack-supabase 重點**

- schema 變更一律寫成 migration 檔（`supabase migration new`），不在 dashboard 上改
- 新表在同一個 migration 裡就要開 RLS，每種操作各寫一條 policy
- 外部 ID 要加 unique 限制（金流交易編號、webhook event id）
- 本機先 `supabase db reset` 套用，`supabase gen types` 重新產生型別，型別要一起 commit
- 上線前跑 RLS 查詢、Supabase advisors，並用兩個帳號在 verify-app 互相確認看不到對方的資料
- service-role key 只放在 server 端；`db push`、遠端 reset、edge function 部署前一定問你

**stack-vercel 重點**

- `VITE_*` 會被打包進瀏覽器，只能放公開的值；金鑰只在 `api/` 裡讀
- 新的 env 要在 Development、Preview、Production 三個環境都設，也要寫進 `.env.example`
- 每張 PR 都用 preview 當驗證環境：build 失敗就讀 log，上線後跑一個流程並看 runtime error
- `--prod`、promote、rollback、改正式環境的 env 或網域，一定問你

---

## 設定與輔助：init-project / sharpen / dstack-help

### init-project

見 README 的「第一次在專案裡使用」。補充：

- 會依專案用的套件管理工具改 CI：`bun.lock` 用 bun、`pnpm-lock.yaml` 用 pnpm，其他用 npm。flight-price-notifier 用的是 bun。
- `noUncheckedIndexedAccess` 錯太多時先不開，列成 follow-up，**不要**到處補 `!`。
- `.claude/skills/` 裡舊的 `ecpay-*` 複本，裝好 dinxnai 之後可以刪掉（它會先問你）。
- branch protection 是你的決定，它只會給你指令。

### sharpen

把簡短的需求改寫成更深入的 prompt：頂尖專家會多做什麼、該從哪些原始材料開始、該用哪些工具、什麼東西能證明結果是對的。**只交回改寫好的 prompt，不會動手做。**

```text
/dx:sharpen 讓首頁載入快一點
```

### dstack-help

問「這件事該用哪個 skill」，它會給你 skill 名稱、原因和可以直接貼上的 prompt。

---

## 寫 prompt 的訣竅

出自 pstack 官方的陷阱清單，並依 dstack 調整：

- **說目標與限制，不要列 skill 順序。** playbook 已經排好了。
- **給可以判斷過或不過的完成條件。** 「讓它更好」沒辦法驗證；「`npm run check` 通過、verify-app 的 subscribe 流程最後狀態是 active」才行。「做 4 小時」不是完成條件。
- **不要一開始就說你猜的原因。** AI 只會往你指的方向找。先讓它重述問題，再補充你的猜測。
- **不要直接接受第一個設計。** 用 architect 比較兩個方案。
- **多個 agent 不要共用同一個工作目錄。** 一個任務一個分支或 worktree。
- **還不信任時，不要讓它整晚自己跑。** verify-app 先跑穩，再用 overnight。
- **build 綠燈不等於功能正常。** 一定要看到真實畫面或資料。
- **同一個錯糾正第二次時，用 correct**，不要每次都在對話裡講。
