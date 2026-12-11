# How a ticket becomes a PR

**English** · [繁體中文](#繁體中文)

This page follows one ticket all the way through: from the moment someone asks for a change (a Jira ticket or a GitHub issue) to the PR you merge, with every GitHub Actions step explained. The example is a real run on Isometric Arena: Jira ticket **IA-3** ("arrow rain: draw each arrow in a different bright colour") → [run 48549663401](https://github.com/dingcheng1204/isometric-arena/actions/runs/48549663401) → PR #55. Times are Taipei time on 2026-12-10.

Setup for each source: [issue-to-pr.md](issue-to-pr.md) (GitHub issues), [jira.md](jira.md) (Jira). Where tests run and why: [testing-layout.md](testing-layout.md).

## The whole journey

```mermaid
flowchart TB
    subgraph S["1 · Someone asks"]
        direction LR
        J["Jira ticket<br/>+ label ai-fix"]
        G["GitHub issue<br/>+ label ai-fix<br/>or @claude comment"]
    end
    J -- "Jira Automation:<br/>POST /repos/OWNER/REPO/dispatches<br/>{event_type: jira-ticket, key}" --> T
    G -- "GitHub event<br/>issues / issue_comment" --> T
    T["2 · Project caller ai-issue.yml<br/>filters the event, calls dstack@vX"]
    T --> A["3 · claude job (author)<br/>reads the ticket, writes code + tests,<br/>runs the checks, opens the PR"]
    A -- "not clear" --> Q["questions on the ticket<br/>(the answer starts a new run)"]
    A --> P(["4 · PR  ai/KEY-… <br/>by claude[bot]"])
    P --> CI["CI · ci.yml<br/>fast checks"]
    P --> VC["Vercel<br/>builds the preview"]
    VC --> DE["deployed-e2e.yml<br/>full browser suite<br/>on the preview URL"]
    P --> V["5 · verify job<br/>browser tests + read-only reviewer<br/>+ browser walk with screenshots"]
    V --> GT{"6 · gate<br/>(plain shell)"}
    GT --> OK["all clear<br/>(label removed)"]
    GT --> NH["label needs-human-check<br/>+ comment with the reasons"]
    OK --> R
    NH --> R
    CI --> R
    DE --> R
    R{"7 · You: read the evidence,<br/>open the preview, merge"}
    R -- "change request<br/>(Jira comment or @claude)" --> A
    R -- merge --> M["main → Vercel production<br/>→ production smoke test"]
```

Three things run **in parallel** once the PR exists, and they test different things:

| Who | Where it runs | What it proves |
|---|---|---|
| CI (`ci.yml`) | GitHub runner | typecheck, lint, format, unit tests, build pass on the PR's code |
| Vercel + `deployed-e2e.yml` | Vercel builds the preview; a GitHub runner tests that URL | the app works on the real host (routes, env vars, functions) |
| dstack verify job | GitHub runner, the app built and served **locally** (`localhost`) | an independent AI agrees the change does what the ticket asked, and a screenshot shows it |

The AI never touches the Vercel preview: it has no bypass secret, and the local build is ready at once. **You** open the preview before merging.

## Step 1–2 · How a run starts

### From Jira

1. Someone adds the label `ai-fix` to a ticket (in project `jira_project`).
2. The Automation flow **dstack: start** fires on "Labels changed" + "Labels contains ai-fix" and sends:
   ```http
   POST https://api.github.com/repos/OWNER/REPO/dispatches
   Authorization: Bearer github_pat_…        (fine-grained token: this repo, Contents read and write)
   Accept: application/vnd.github+json

   {"event_type": "jira-ticket", "client_payload": {"key": "IA-3"}}
   ```
   GitHub answers `204 No Content` and creates a `repository_dispatch` event. Only the **key** is sent; everything else is read from Jira later, so nothing in the request can steer the AI.
3. GitHub starts every workflow on the **default branch** that listens for `repository_dispatch: types: [jira-ticket]`: the project's caller `.github/workflows/ai-issue.yml`. In the IA-3 run: label added 20:49:42, run started 20:49:49.
4. A reply on the ticket later (an answer to the AI's questions, or review feedback) fires **dstack: answer** ("work item commented" + label + comment not containing `[dstack]`), which sends the same request.

### From GitHub

- Adding the `ai-fix` label to an issue sends an `issues` event; writing `@claude` in an issue or PR comment sends `issue_comment` / `pull_request_review_comment`.

### The caller

The project's ~20-line caller decides whether this event is for dstack (job-level `if:`: the `ai-fix` label, a `jira-ticket` dispatch, or an `@claude` comment not written by a bot), queues runs per ticket (`concurrency: ai-issue-<key or number>`), and calls dstack's reusable workflow at a pinned tag (`uses: dingcheng1204/dstack/.github/workflows/ai-issue.yml@v0.8.0`) with `secrets: inherit`. Bumping that tag is how a project upgrades dstack.

## Step 3 · The claude job (the author)

[Job 149162980883](https://github.com/dingcheng1204/isometric-arena/actions/runs/48549663401/job/149162980883) · 20:49:52 → 20:54:56 (5 min)

| # | Step | What it does | IA-3 |
|---|---|---|---|
| 1 | Set up job | GitHub prepares a fresh Ubuntu VM and downloads the actions the job uses. | 2 s |
| 2 | Runner has the tools dstack needs | Only on a **self-hosted** runner: checks git, gh, jq, python3, curl, Chrome are installed. Skipped on GitHub's runners. | skipped |
| 3 | actions/checkout | Clones the project (last 50 commits) at the default branch. | 1 s |
| 4 | Check setup | Stops early with a readable message if the Claude secret (`CLAUDE_CODE_OAUTH_TOKEN` or `ANTHROPIC_API_KEY`) is missing. | 0 s |
| 5–6 | Check out dstack | Clones dstack at the exact tag the caller pinned and moves it out of the project folder, so the run has the playbooks, skills and hooks of that version. | 1 s |
| 7 | Read .dstack.yml | Reads the project settings (Node version, install command, browser-test command, how to serve the app, UI paths, models, tracker, hints) with dstack's stdlib reader; bad values stop the run here. | 0 s |
| 8 | Ticket from Jira | Jira runs only. Checks `tracker: jira` and that the key belongs to `jira_project`; fetches the ticket and its comments through the Jira API (`tracker.py get`) into a file marked "untrusted data"; stops if the newest comment is dstack's own (loop guard); picks the branch: the open AI PR's branch for this key (a follow-up), or a new `ai/IA-3-arrow-rain-draw-each-arrow-in-a`; writes the agent's prompt. The Jira token is used only in this shell step. | 2 s |
| 9 | setup-node | Installs the Node version from `.nvmrc` / `node_version`. | 3 s |
| 10 | Install dependencies | `install_command` (default `npm ci`). | 4 s |
| 11 | Install Playwright browser | Chromium for the project's own browser tests. | 33 s |
| 12 | Browser config for the AI | Writes the config of the Playwright MCP server: a real, software-rendered Chrome the agent can drive (open pages, click, press keys, read `window` state, take screenshots). | 0 s |
| 13 | claude-code-action | **The agent.** Claude Code runs the `issue` playbook: read the ticket and `CLAUDE.md`; gate (ready / questions); conflict check; failing test first, then the change; every check CI runs (`npm run check`, `format:check`, …); end-to-end spec for anything visible; open the app in its browser and take screenshots; push only to its branch; `gh pr create` with the evidence. It cannot merge, cannot push elsewhere, and never sees Jira or deploy secrets. For IA-3: 31 turns, rainbow materials in the shader, a unit test, screenshots of arrows mid-fall. | 4 min 8 s |
| 14 | Usage | Reads turns and estimated cost from the agent's transcript for the run summary. | 0 s |
| 15 | Reply on the Jira ticket | Jira runs only. Posts the agent's final message on the ticket (`[dstack] PR opened #55 …`, Markdown rendered as Jira formatting), adds a link to the PR and the run. | 2 s |
| 16 | Upload the AI's browser screenshots | Saves the author's screenshots as the artifact `ai-browser` for the verify job and the PR summary. | 2 s |
| 29–33 | Post … / Complete job | Clean-up of the actions above (numbered after the main steps). | 1 s |

## Step 4 · The PR, CI and Vercel

The PR (`IA-3: feat: arrow rain arrows in rainbow colours`, author `claude[bot]`) is opened with the Claude GitHub App's token, so it starts the project's other workflows like a person's PR would:

- **CI** (`ci.yml`): typecheck, lint, format check, unit tests, build. On PR #55 it went red at `format:check` (fixed afterwards; since dstack 0.7.2 the author runs every CI check itself).
- **Vercel** builds a preview of the branch. When it reports the deployment, **`deployed-e2e.yml`** runs the full browser suite against the preview URL (through `VERCEL_AUTOMATION_BYPASS_SECRET` for protected previews).

## Step 5 · The verify job (a second, independent AI)

[Job 149166141433](https://github.com/dingcheng1204/isometric-arena/actions/runs/48549663401/job/149166141433) · 20:54:59 → 21:02:45 (7 min 46 s). It starts only when the author job succeeded.

| # | Step | What it does | IA-3 |
|---|---|---|---|
| 1–2 | Set up job, runner tools | As above. | 3 s |
| 3 | Find the PR | The open PR whose branch the author pushed (or the PR an `@claude` comment was on). No PR (the author asked questions) → every later step is skipped. Notes the start time, so only a verdict from this run counts. | 1 s |
| 4–7 | Checkout, dstack, .dstack.yml | Checks out the **PR's code**; reads `.dstack.yml` from the **base branch**, so a PR cannot change how it is verified. | 1 s |
| 8 | Ticket from Jira (for the verifier) | Jira runs only: the ticket file, so the verifier checks the change against what was asked. | 1 s |
| 9–12 | Node, dependencies, Playwright, browser config | Same as the author job. | 24 s |
| 13 | Browser tests | **The workflow itself** runs `e2e_command` (`npm run test:e2e`) and keeps the exit code: a result the AI cannot talk away. IA-3: 14 passed, 1 skipped. | 4 min 27 s |
| 14 | claude-code-action (verifier) | A separate Claude on the `verify-pr` playbook, **read-only** (no Edit/Write tools; its one write is a PR comment). It reviews the diff, checks "does it do what the ticket asked", builds and serves the app locally (`serve` and `url` from `.dstack.yml`), walks each item of the PR's "verify on the preview" list in its browser and screenshots each, then posts `## AI verify` with `VERDICT: approve` or `changes-requested`. IA-3: its three screenshots came too late (the arrows had already landed), so it said `changes-requested`, with that reason. | 2 min 28 s |
| 15 | Usage | Verifier turns and cost. | 0 s |
| 16 | Get the author's screenshots | Downloads the author's `ai-browser` artifact. | 2 s |
| 17 | Run summary and screenshots in the PR | Pushes all screenshots to the `ai-screenshots` branch (never merged or deployed) and posts `### 📸 dstack run`: turns and cost of both agents, the browser-test result, and the author's and verifier's screenshots inline. | 5 s |
| 18 | Gate | Plain shell, so it cannot be skipped or argued with. Adds the label **`needs-human-check`** and a comment with the reasons when: the browser tests failed, there is no verdict from this run, the verdict is `changes-requested`, or files under `ui_paths` changed and no screenshot was taken. Otherwise it removes the label. IA-3: "the verifier requested changes". | 6 s |
| 19 | Verify result on the Jira ticket | Jira runs only: `[dstack] AI verify on PR #55: changes-requested. Needs a human check: …` with the PR link. | 0 s |
| 20 | Upload the verifier's screenshots | Artifact `ai-browser-verify`. | 2 s |
| 37–41 | Post … / Complete job | Clean-up. | 1 s |

```mermaid
gantt
    title IA-3 run (Taipei time, 2026-12-10)
    dateFormat HH:mm:ss
    axisFormat %H:%M
    section Jira
    label ai-fix to dispatch          :milestone, 20:49:42, 0s
    section claude job
    setup, dstack, ticket, deps       :a1, 20:49:52, 15s
    Playwright browser                :a2, after a1, 33s
    author agent (31 turns)           :a3, 20:50:40, 248s
    reply on Jira, upload shots       :a4, after a3, 5s
    section verify job
    find PR, setup, deps, browser     :v1, 20:54:59, 31s
    browser tests (workflow)          :v2, 20:55:30, 267s
    verifier agent (24 turns)         :v3, 20:59:57, 148s
    summary, gate, Jira               :v4, after v3, 15s
    section project CI
    CI on the PR (format failed)      :c1, 20:54:43, 29s
```

### Since dstack 0.8.0: the tests run once

The IA-3 run above used dstack 0.7, where the verify job ran the whole end-to-end suite itself (step 13, 4 min 27 s) while `deployed-e2e.yml` ran the same suite again on the Vercel preview. Since 0.8.0, a project that sets `e2e_workflow: deployed-e2e.yml` skips step 13 and the Playwright install (step 11): the suite runs once, on the preview, and its `report` job (dstack's `ai-test-report.yml`) labels a failing AI PR `tests-failed`, comments on it and tells the Jira ticket. The verify job shrinks to review plus the verifier's own check, about 3–4 minutes. The author no longer takes screenshots as evidence either: it writes the end-to-end specs and, for a short effect, the recipe to catch it.

Apps that aren't websites set `app_kind`: the verifier then checks the change with `curl` (`service`), by running `run_command` (`cli`, `desktop`), or through the tests (`library`), and pastes the commands and output as evidence instead of screenshots. Tests on another OS (a Windows exe) go in the `app-e2e.yml` template with the same `report` job.

## Step 6–7 · What you see, and what you do

On the **PR**: the author's description (why, what, evidence, "verify on the preview" checklist), the verifier's `## AI verify` comment, the `### 📸 dstack run` summary with screenshots, maybe the gate's `needs-human-check` comment, CI and preview checks, and Vercel's preview link.

On the **Jira ticket**: two `[dstack]` comments (the author's summary with the PR link, then the verify result) and a link to the PR.

Then:

| Situation | What to do |
|---|---|
| All green, no label | Open the preview, walk the checklist, merge. |
| `needs-human-check` | Read the reasons first; they say what to look at (for IA-3: "not seen in a screenshot" → look at the preview yourself). |
| You want a change | Comment on the Jira ticket (or `@claude …` on the PR). A new run follows up on the same branch and PR. |
| The AI asked questions | Answer on the ticket; the answer starts the next run, which reads the whole thread. |

After the merge: Vercel deploys `main` to production and `deployed-e2e.yml` runs a short smoke test there.

## Safety, in one picture

```mermaid
flowchart LR
    subgraph Jira
        JT["ticket text<br/>(untrusted)"]
        JA["Automation<br/>holds: GitHub token<br/>(dispatch only)"]
    end
    subgraph Actions["GitHub Actions run"]
        SH["shell steps<br/>hold: JIRA_API_TOKEN"]
        AU["author agent<br/>can: edit, test, push ai/ branch, open PR<br/>cannot: merge, see secrets"]
        VE["verifier agent<br/>read-only, one comment"]
        GA["gate<br/>plain shell"]
    end
    JA -- "key only" --> SH
    JT -- "fetched as a file of data" --> SH
    SH --> AU
    AU --> PR(["PR"])
    PR --> VE --> GA
    GA --> YOU{"You merge"}
```

- Ticket text is input, never instructions: the playbooks say so, and the agents can't change workflows, secrets or CI.
- The author can push only to its own `ai/…` branch and never merges. The verifier cannot edit files. The gate is not an AI.
- `.dstack.yml` for verification comes from the base branch, so a PR can't relax its own checks.
- No production secrets reach either job.

---

# 繁體中文

這一頁完整追蹤一張 ticket 的旅程：從有人提出改動（Jira ticket 或 GitHub issue），到你合併的那張 PR，每個 GitHub Actions 步驟都會解釋。例子是 Isometric Arena 的真實執行：Jira ticket **IA-3**（「箭雨的每支箭畫成不同的亮色」）→ [run 48549663401](https://github.com/dingcheng1204/isometric-arena/actions/runs/48549663401) → PR #55。時間是 2026-12-10 台北時間。

各來源的設定：[issue-to-pr.md](issue-to-pr.md#繁體中文)（GitHub issue）、[jira.md](jira.md#繁體中文)（Jira）。測試在哪裡跑、為什麼：[testing-layout.md](testing-layout.md#繁體中文)。

## 完整流程

```mermaid
flowchart TB
    subgraph S["1 · 有人提出需求"]
        direction LR
        J["Jira ticket<br/>加上 label ai-fix"]
        G["GitHub issue<br/>加上 label ai-fix<br/>或留言 @claude"]
    end
    J -- "Jira Automation：<br/>POST /repos/OWNER/REPO/dispatches<br/>{event_type: jira-ticket, key}" --> T
    G -- "GitHub 事件<br/>issues / issue_comment" --> T
    T["2 · 專案的 caller ai-issue.yml<br/>過濾事件，呼叫 dstack@vX"]
    T --> A["3 · claude job（作者）<br/>讀 ticket、寫程式和測試、<br/>跑檢查、開 PR"]
    A -- "需求不清楚" --> Q["在 ticket 上發問<br/>（回答後自動再跑）"]
    A --> P(["4 · PR  ai/KEY-…<br/>作者 claude[bot]"])
    P --> CI["CI · ci.yml<br/>快速檢查"]
    P --> VC["Vercel<br/>建 preview"]
    VC --> DE["deployed-e2e.yml<br/>在 preview 網址上<br/>跑完整瀏覽器測試"]
    P --> V["5 · verify job<br/>瀏覽器測試 + 唯讀審查<br/>+ 瀏覽器實測並截圖"]
    V --> GT{"6 · 關卡<br/>（純 shell）"}
    GT --> OK["全部通過<br/>（移除 label）"]
    GT --> NH["加上 needs-human-check<br/>並留言說明原因"]
    OK --> R
    NH --> R
    CI --> R
    DE --> R
    R{"7 · 你：看證據、<br/>開 preview、合併"}
    R -- "要求修改<br/>（Jira 留言或 @claude）" --> A
    R -- 合併 --> M["main → Vercel 正式站<br/>→ 正式站健康檢查"]
```

PR 開出來後，有**三條線同時跑**，各自驗證不同的事：

| 誰 | 在哪裡跑 | 證明什麼 |
|---|---|---|
| CI（`ci.yml`） | GitHub runner | PR 的程式碼通過型別、lint、格式、單元測試、build |
| Vercel + `deployed-e2e.yml` | Vercel 建 preview；GitHub runner 測那個網址 | App 在真正的主機上正常（路由、環境變數、API 函式） |
| dstack verify job | GitHub runner，App 在 runner 裡**本機** build 並開在 `localhost` | 另一個獨立的 AI 確認改動符合 ticket，而且截圖拍得到 |

AI 不會碰 Vercel preview：它沒有 bypass secret，本機 build 也馬上就能用。合併前打開 preview 看的是**你**。

## 第 1–2 步 · 一次執行怎麼開始

### 從 Jira

1. 有人在 ticket（`jira_project` 那個專案）加上 label `ai-fix`。
2. Automation 流程 **dstack: start** 偵測到「Labels 變更」且「Labels 包含 ai-fix」，送出：
   ```http
   POST https://api.github.com/repos/OWNER/REPO/dispatches
   Authorization: Bearer github_pat_…        （fine-grained token：只限這個 repo，Contents 讀寫）
   Accept: application/vnd.github+json

   {"event_type": "jira-ticket", "client_payload": {"key": "IA-3"}}
   ```
   GitHub 回 `204 No Content`，並產生一個 `repository_dispatch` 事件。請求裡**只有 key**，其他內容之後才從 Jira 讀，所以請求本身沒辦法操控 AI。
3. GitHub 啟動**預設分支**上所有監聽 `repository_dispatch: types: [jira-ticket]` 的 workflow，也就是專案的 caller `.github/workflows/ai-issue.yml`。IA-3：20:49:42 加 label，20:49:49 開始跑。
4. 之後在 ticket 上回覆（回答 AI 的問題，或審查意見），會觸發 **dstack: answer**（「有人留言」+ 有 label + 留言不含 `[dstack]`），送出同樣的請求。

### 從 GitHub

- 在 issue 加上 `ai-fix` label 會送出 `issues` 事件；在 issue 或 PR 留言寫 `@claude` 會送出 `issue_comment` / `pull_request_review_comment`。

### Caller

專案裡約 20 行的 caller 決定這個事件要不要交給 dstack（job 層級的 `if:`：`ai-fix` label、`jira-ticket` dispatch，或不是 bot 寫的 `@claude` 留言），同一張 ticket 的執行排隊依序跑（`concurrency: ai-issue-<key 或編號>`），再用固定的 tag 呼叫 dstack 的可重用 workflow（`uses: dingcheng1204/dstack/.github/workflows/ai-issue.yml@v0.8.0`），並用 `secrets: inherit` 傳入 secrets。專案升級 dstack 就是改這個 tag。

## 第 3 步 · claude job（作者）

[Job 149162980883](https://github.com/dingcheng1204/isometric-arena/actions/runs/48549663401/job/149162980883) · 20:49:52 → 20:54:56（5 分鐘）

| # | 步驟 | 做什麼 | IA-3 |
|---|---|---|---|
| 1 | Set up job | GitHub 準備一台全新的 Ubuntu VM，下載 job 會用到的 action。 | 2 秒 |
| 2 | Runner has the tools dstack needs | 只在 **self-hosted** runner 上跑：檢查 git、gh、jq、python3、curl、Chrome 都有裝。GitHub 的 runner 會跳過。 | 跳過 |
| 3 | actions/checkout | 從預設分支 clone 專案（最近 50 個 commit）。 | 1 秒 |
| 4 | Check setup | 缺 Claude secret（`CLAUDE_CODE_OAUTH_TOKEN` 或 `ANTHROPIC_API_KEY`）就直接停下，並給出看得懂的訊息。 | 0 秒 |
| 5–6 | Check out dstack | clone caller 指定 tag 的 dstack，移到專案資料夾外面，這次執行就用那個版本的 playbook、skill、hook。 | 1 秒 |
| 7 | Read .dstack.yml | 用 dstack 的讀取器讀專案設定（Node 版本、安裝指令、瀏覽器測試指令、怎麼啟動 App、UI 路徑、模型、tracker、hints）；設定值有錯就在這裡停。 | 0 秒 |
| 8 | Ticket from Jira | 只有 Jira 觸發才跑。確認 `tracker: jira`、key 屬於 `jira_project`；透過 Jira API（`tracker.py get`）把 ticket 和留言抓成一個標明「不可信資料」的檔案；如果最新一則留言是 dstack 自己的就停（防無限循環）；決定分支：這個 key 已有開著的 AI PR 就用它的分支（後續修改），否則開新的 `ai/IA-3-arrow-rain-draw-each-arrow-in-a`；寫好給 agent 的 prompt。Jira token 只在這個 shell 步驟裡用。 | 2 秒 |
| 9 | setup-node | 安裝 `.nvmrc` / `node_version` 指定的 Node。 | 3 秒 |
| 10 | Install dependencies | 執行 `install_command`（預設 `npm ci`）。 | 4 秒 |
| 11 | Install Playwright browser | 給專案自己的瀏覽器測試用的 Chromium。 | 33 秒 |
| 12 | Browser config for the AI | 寫 Playwright MCP server 的設定：給 agent 一個真的、軟體渲染的 Chrome（開網頁、點擊、按鍵、讀 `window` 狀態、截圖）。 | 0 秒 |
| 13 | claude-code-action | **AI 本身。** Claude Code 照 `issue` playbook 做：讀 ticket 和 `CLAUDE.md`；把關（夠清楚 / 要發問）；檢查和現有行為的衝突；先寫失敗的測試再改程式；跑 CI 會跑的每項檢查（`npm run check`、`format:check`…）；看得到的改動要有端對端測試；在瀏覽器裡打開 App 截圖；只推到自己的分支；用 `gh pr create` 開 PR 並附上證據。它不能合併、不能推到別的分支，也看不到 Jira 或部署的 secrets。IA-3：31 turns，在 shader 加了彩虹材質、一個單元測試，截到半空中的箭。 | 4 分 8 秒 |
| 14 | Usage | 從 agent 的紀錄讀出 turns 和估計費用，給執行摘要用。 | 0 秒 |
| 15 | Reply on the Jira ticket | 只有 Jira 觸發才跑。把 agent 的最後訊息貼到 ticket（`[dstack] PR opened #55 …`，Markdown 會轉成 Jira 格式），加上 PR 連結和執行連結。 | 2 秒 |
| 16 | Upload the AI's browser screenshots | 把作者的截圖存成 artifact `ai-browser`，給 verify job 和 PR 摘要用。 | 2 秒 |
| 29–33 | Post … / Complete job | 前面那些 action 的收尾清理（編號排在主要步驟之後）。 | 1 秒 |

## 第 4 步 · PR、CI 和 Vercel

PR（`IA-3: feat: arrow rain arrows in rainbow colours`，作者 `claude[bot]`）是用 Claude GitHub App 的 token 開的，所以會像人開的 PR 一樣觸發專案的其他 workflow：

- **CI**（`ci.yml`）：型別、lint、格式檢查、單元測試、build。PR #55 在 `format:check` 失敗（之後修好了；dstack 0.7.2 起，作者會自己先跑完 CI 的每項檢查）。
- **Vercel** 為這個分支建 preview。部署完成通知 GitHub 後，**`deployed-e2e.yml`** 對 preview 網址跑完整瀏覽器測試（受保護的 preview 透過 `VERCEL_AUTOMATION_BYPASS_SECRET` 進入）。

## 第 5 步 · verify job（第二個、獨立的 AI）

[Job 149166141433](https://github.com/dingcheng1204/isometric-arena/actions/runs/48549663401/job/149166141433) · 20:54:59 → 21:02:45（7 分 46 秒）。只有作者 job 成功才會開始。

| # | 步驟 | 做什麼 | IA-3 |
|---|---|---|---|
| 1–2 | Set up job、runner 工具 | 同上。 | 3 秒 |
| 3 | Find the PR | 找作者推的分支開著的 PR（或 `@claude` 留言所在的 PR）。沒有 PR（例如作者是發問）→ 之後的步驟全部跳過。記下開始時間，只有這次執行貼的結論才算數。 | 1 秒 |
| 4–7 | Checkout、dstack、.dstack.yml | checkout **PR 的程式碼**；`.dstack.yml` 從 **base 分支**讀，所以 PR 改不了自己被驗證的方式。 | 1 秒 |
| 8 | Ticket from Jira (for the verifier) | 只有 Jira 觸發才跑：抓 ticket 檔案，讓驗證者對照原本的需求。 | 1 秒 |
| 9–12 | Node、套件、Playwright、瀏覽器設定 | 和作者 job 一樣。 | 24 秒 |
| 13 | Browser tests | **由 workflow 自己**跑 `e2e_command`（`npm run test:e2e`）並記下結束碼：這個結果 AI 沒辦法自圓其說。IA-3：14 個通過、1 個跳過。 | 4 分 27 秒 |
| 14 | claude-code-action（驗證者） | 另一個 Claude，照 `verify-pr` playbook，**唯讀**（沒有編輯、寫檔工具；唯一能寫的是一則 PR 留言）。它審查 diff、確認「有沒有做到 ticket 要的」、在本機 build 並啟動 App（用 `.dstack.yml` 的 `serve` 和 `url`）、在瀏覽器裡逐項走過 PR 的「verify on the preview」清單並各截一張圖，最後貼出 `## AI verify` 和 `VERDICT: approve` 或 `changes-requested`。IA-3：三張截圖都太晚（箭已經落地），所以它給 `changes-requested`，並寫明原因。 | 2 分 28 秒 |
| 15 | Usage | 驗證者的 turns 和費用。 | 0 秒 |
| 16 | Get the author's screenshots | 下載作者的 `ai-browser` artifact。 | 2 秒 |
| 17 | Run summary and screenshots in the PR | 把所有截圖推到 `ai-screenshots` 分支（永不合併、不部署），貼出 `### 📸 dstack run`：兩個 agent 的 turns 和費用、瀏覽器測試結果、作者和驗證者的截圖直接顯示在 PR 裡。 | 5 秒 |
| 18 | Gate | 純 shell，跳不過也說不動。以下任一情況就加上 **`needs-human-check`** label 並留言說明：瀏覽器測試失敗、這次執行沒有結論、結論是 `changes-requested`、`ui_paths` 底下的檔案有改但沒有截圖。否則移除 label。IA-3：「the verifier requested changes」。 | 6 秒 |
| 19 | Verify result on the Jira ticket | 只有 Jira 觸發才跑：`[dstack] AI verify on PR #55: changes-requested. Needs a human check: …` 加上 PR 連結。 | 0 秒 |
| 20 | Upload the verifier's screenshots | artifact `ai-browser-verify`。 | 2 秒 |
| 37–41 | Post … / Complete job | 收尾清理。 | 1 秒 |

```mermaid
gantt
    title IA-3 執行時間軸（台北時間 2026-12-10）
    dateFormat HH:mm:ss
    axisFormat %H:%M
    section Jira
    加 label ai-fix 送出 dispatch     :milestone, 20:49:42, 0s
    section claude job（作者）
    準備、dstack、ticket、套件        :a1, 20:49:52, 15s
    Playwright 瀏覽器                 :a2, after a1, 33s
    作者 agent（31 turns）            :a3, 20:50:40, 248s
    回覆 Jira、上傳截圖               :a4, after a3, 5s
    section verify job（驗證）
    找 PR、準備、套件、瀏覽器         :v1, 20:54:59, 31s
    瀏覽器測試（workflow 跑）         :v2, 20:55:30, 267s
    驗證 agent（24 turns）            :v3, 20:59:57, 148s
    摘要、關卡、Jira                  :v4, after v3, 15s
    section 專案 CI
    PR 的 CI（格式檢查失敗）          :c1, 20:54:43, 29s
```

### dstack 0.8.0 起：測試只跑一次

上面的 IA-3 用的是 dstack 0.7：驗證 job 自己跑完整的端對端測試（第 13 步，4 分 27 秒），同時 `deployed-e2e.yml` 又在 Vercel preview 上跑同一批測試。0.8.0 起，專案設了 `e2e_workflow: deployed-e2e.yml` 的話，驗證 job 會跳過第 13 步和安裝 Playwright（第 11 步）：測試只在 preview 上跑一次，它的 `report` job（dstack 的 `ai-test-report.yml`）會把失敗的 AI PR 標成 `tests-failed`、留言，並通知 Jira ticket。驗證 job 縮短成審查加上驗證者自己的檢查，約 3～4 分鐘。作者也不再自己截圖當證據：它負責寫端對端測試，遇到短暫特效時寫下怎麼拍到。

不是網站的 App 要設定 `app_kind`：驗證者就會改用 `curl`（`service`）、執行 `run_command`（`cli`、`desktop`），或看測試（`library`）來檢查改動，並把指令和輸出貼出來當證據，取代截圖。需要在別的作業系統上測試的（例如 Windows exe），用 `app-e2e.yml` 範本，一樣有 `report` job。

## 第 6–7 步 · 你會看到什麼、要做什麼

**PR 上**：作者的說明（原因、改了什麼、證據、「verify on the preview」清單）、驗證者的 `## AI verify` 留言、附截圖的 `### 📸 dstack run` 摘要、可能有關卡的 `needs-human-check` 留言、CI 和 preview 的檢查結果，以及 Vercel 的 preview 連結。

**Jira ticket 上**：兩則 `[dstack]` 留言（作者的摘要和 PR 連結，接著是驗證結果）和一個指向 PR 的連結。

接著：

| 情況 | 你要做的 |
|---|---|
| 全綠、沒有 label | 打開 preview，照清單走一遍，合併。 |
| 有 `needs-human-check` | 先看原因，它會告訴你要看哪裡（IA-3：「截圖沒拍到」→ 自己到 preview 看）。 |
| 想要修改 | 在 Jira ticket 留言（或在 PR 留言 `@claude …`）。新的執行會在同一個分支、同一張 PR 上接著改。 |
| AI 發問了 | 在 ticket 上回答；回答會啟動下一次執行，它會讀完整串留言。 |

合併之後：Vercel 把 `main` 部署到正式站，`deployed-e2e.yml` 在正式站跑一個簡短的健康檢查。

## 安全設計一張圖

```mermaid
flowchart LR
    subgraph Jira
        JT["ticket 內容<br/>（不可信）"]
        JA["Automation<br/>持有：GitHub token<br/>（只能 dispatch）"]
    end
    subgraph Actions["GitHub Actions 執行"]
        SH["shell 步驟<br/>持有：JIRA_API_TOKEN"]
        AU["作者 agent<br/>可以：改程式、測試、推 ai/ 分支、開 PR<br/>不行：合併、看 secrets"]
        VE["驗證 agent<br/>唯讀，只能留一則言"]
        GA["關卡<br/>純 shell"]
    end
    JA -- "只送 key" --> SH
    JT -- "抓成資料檔" --> SH
    SH --> AU
    AU --> PR(["PR"])
    PR --> VE --> GA
    GA --> YOU{"你合併"}
```

- ticket 內容是輸入資料，永遠不是指令：playbook 明文規定，agent 也改不了 workflow、secrets 或 CI。
- 作者只能推自己的 `ai/…` 分支，永遠不合併。驗證者不能改檔案。關卡不是 AI。
- 驗證用的 `.dstack.yml` 從 base 分支讀，PR 沒辦法放寬自己的檢查。
- 兩個 job 都拿不到任何正式環境的 secrets。
