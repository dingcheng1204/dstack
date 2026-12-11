# Issue to PR

**English** · [繁體中文](#繁體中文)

Anyone on the team (a user, QA, a PM) files a GitHub issue. When a person with write access adds the `ai-fix` label, Claude Code runs in GitHub Actions, follows dstack's `issue` playbook (gate, conflict check, failing test first, a browser check for anything visible, mandatory review), pushes an `ai/` branch and opens a **PR** that closes the issue. You review the evidence, check the preview and merge. This is level L3 of the trust curve in [design.md](design.md). Tickets in Jira instead: see [jira.md](jira.md).

```mermaid
flowchart LR
    I["GitHub issue<br/>(form)"] --> L{"ai-fix label<br/>or @claude"}
    JT["Jira ticket"] -- "Automation<br/>web request" --> L
    L --> A["GitHub Actions<br/>author agent<br/>issue playbook"]
    A -- not ready --> Q["Questions<br/>on the ticket"]
    A --> D["PR + evidence"]
    D --> V["verify job<br/>browser tests + read-only reviewer<br/>+ browser walk with screenshots"]
    V --> G{"gate"}
    G -- all clear --> H{"You check the preview<br/>and merge"}
    G -- "needs-human-check<br/>(says why)" --> H
    H -- "@claude change X<br/>or a Jira comment" --> A
```

**Every step of a real run, with timings and what each GitHub Actions step does: [how-it-works.md](how-it-works.md).**

## The verify job

The agent that wrote a change is not trusted to check it. After the author's run, the workflow's `verify` job:

1. runs the repo's end-to-end tests itself (`e2e_command`), **unless** `e2e_workflow` names a project workflow that already runs them (dstack 0.8.0+: for example on the Vercel preview); that workflow then reports a failure on the AI PR through dstack's `ai-test-report.yml` (label `tests-failed`, a comment, the Jira ticket), so the tests run once;
2. starts a separate, read-only Claude on the `verify-pr` playbook: independent review, "does it do what the issue asked", a hands-on check of the PR's "verify on the preview" list on `localhost` the way `app_kind` says (a browser walk with screenshots for `web`; `curl` for `service`; running `run_command` for `cli` and `desktop`), then one PR comment starting `## AI verify` with `VERDICT: approve | changes-requested`;
3. runs a plain-shell gate that labels the PR **`needs-human-check`** and comments why when the tests it ran failed, no verdict was posted, the verdict asks for changes, or files under `ui_paths` changed without evidence (a screenshot, or command output in the verdict for other app kinds).

Every run ends with one PR comment, `### 📸 dstack run`: author and verifier turns and estimated cost (API-equivalent; on a subscription token you are not billed per run), the browser-test result, and the screenshots inline (stored on the `ai-screenshots` branch, which Vercel is told not to deploy; folders of closed PRs are removed on later runs). The run's artifacts keep a copy. A PR without the label still needs your eyes on the preview; the label means "look harder, here is why".

## What `init-project` adds

| File | Purpose |
|---|---|
| `.github/workflows/ai-issue.yml` | Runs on the `ai-fix` label and on `@claude` comments; checks setup first |
| `.github/ISSUE_TEMPLATE/bug.yml` | Bug form: steps, expected, actual, evidence, where |
| `.github/ISSUE_TEMPLATE/feature.yml` | Feature form: problem, behavior, acceptance criteria, out of scope |

Already set up the project? Run `/dx:init-project` again; it only adds what is missing.

## Setup (once per repo)

New repo? The whole checklist in order, including Vercel and Jira: [onboarding.md](onboarding.md). This section explains the GitHub parts in detail.

The project's `.github/workflows/ai-issue.yml` is ~15 lines: it calls dstack's reusable workflow (`uses: dingcheng1204/dstack/.github/workflows/ai-issue.yml@v0.8.0`, `secrets: inherit`) and needs no inputs. Project settings live in **`.dstack.yml`** at the repo root (see below). All the logic lives in dstack.

1. **Token.** Run `claude setup-token` locally and save the result as the repo secret `CLAUDE_CODE_OAUTH_TOKEN`. Runs then count against your Claude subscription. The token belongs to one person's subscription, so for shared or team repos use an API key from the Claude Console as `ANTHROPIC_API_KEY` instead (the reusable workflow uses whichever secret exists).
2. **GitHub App.** Install https://github.com/apps/claude on the repo.
3. **Label.** `gh label create ai-fix --color 7057ff --description "Let the AI try this"`.
4. **`.dstack.yml`.** `/dx:init-project` copies a commented template. Flat `key: value` lines:
   - `node_version_file` (e.g. `.nvmrc`) or `node_version` (default `22`)
   - `ui_paths`: folders whose changes need a screenshot (space-separated)
   - `install_command` (default `npm ci`; e.g. `pnpm install --frozen-lockfile`, `pip install -r requirements.txt`)
   - `app_kind`: `web` (default), `service`, `cli`, `desktop` or `library`: how the verifier checks a change (browser, curl, running the program, tests)
   - `e2e_command` (default `npm run test:e2e`, skipped if the script doesn't exist)
   - `e2e_workflow`: a project workflow that already runs the end-to-end tests (for example `deployed-e2e.yml` on the Vercel preview, `app-e2e.yml` on a Windows runner); the verify job then skips them. `verify_e2e`: `auto` (default), `always`, `never`
   - `serve`, `url`, `slow_motion`: how the AI starts and opens the app (web, service); `run_command`: how it runs it (cli, desktop)
   - `author_model`, `verify_model`: optional model overrides
   - `hints: |` then indented lines: anything else the agents should know
   - `tracker`, `jira_base_url`, `jira_project`: tickets from Jira instead of GitHub issues ([jira.md](jira.md))

   The verify job reads `.dstack.yml` from the **base** branch, so a PR cannot change how it is verified. Inputs in the caller's `with:` still work and override the file.
5. **Runner.** GitHub-hosted `ubuntu-latest` by default. A private repo short on Actions minutes can use a self-hosted runner instead (below).
6. **dstack version.** The tag after `@` (`@v0.8.0`) pins everything: workflow, playbooks, hooks. Bump it when you want a newer dstack; `/dx:doctor` tells you when one exists.
7. **Project hints.** Longer notes on test hooks can stay in `AGENTS.md` (section "For the AI's browser walk"); `.dstack.yml` holds what the workflow itself needs.

Then run `/dx:doctor` in the project: it checks each item above (secrets by name only) and prints the fix for anything missing. Never paste a token into a chat; set secrets with `gh secret set <NAME>`, which reads it without echoing.

### Self-hosted runner

Public repos: don't; GitHub-hosted runners are free there, and a self-hosted runner would run code from anyone's PR on your machine (`/dx:doctor` fails on it). Private repos: Actions minutes are limited (2,000 a month on GitHub Free), and a runner on your own Linux machine costs none.

1. In the repo: Settings → Actions → Runners → New self-hosted runner, and follow its commands on the machine. Run it as a separate user, not your own account, since the AI's code runs there.
2. The machine needs `git`, `gh`, `jq`, `python3`, `curl` and Google Chrome; Node comes from `setup-node`. Install Playwright's system libraries once: `sudo npx playwright install-deps chromium`. The workflow checks the tools first and names what's missing.
3. In the caller: `with:` → `runs-on: self-hosted` (or a JSON list of labels).
4. Runs wait while the machine is off or asleep.

See [testing-layout.md](testing-layout.md) for spending fewer minutes in the first place.

## Daily use

- Filers use the issue forms. A good ticket has reproducible steps or checkable acceptance criteria; the playbook refuses to guess without them and asks up to three questions instead.
- Triage: you (or anyone with write access) add `ai-fix` to the issues worth trying.
- The run updates one tracking comment on the issue with progress and the outcome: PR opened, questions, could not reproduce, or parked. It also lists what existing behavior the change touches (conflict check) and the reviewer's verdict.
- To steer, comment `@claude <what to change>` on the issue or the PR.
- Before merging: open the Vercel preview and walk the "verify on the preview" list from the PR, and run `/dx:cross-review` locally if you want the Codex review (the CI run only has a same-family review).

## Safety

- **Who can trigger:** only users with write access. Outsiders can open issues but cannot add the label, so they cannot spend your allowance.
- **Prompt injection:** the playbook treats issue text as data. Off-limits even if a ticket asks: workflows, env files, secrets, unjustified dependencies, anything on ding-mode's stop-and-ask list.
- **No production access:** the job gets no Supabase or Vercel secrets. Migrations are written as files, never applied.
- **Full log (private repos):** `show_full_output` puts the AI's whole transcript, tool output included, in the Actions log so you can see what it did and skipped. Public repos keep it off.
- **Browser:** the AI runs the repo's Playwright tests and drives the runner's Chrome through the Playwright MCP server (software WebGL works). Its screenshots are in the run's `ai-browser` artifact (Actions → the run → Artifacts).
- **Limited shell:** only the commands in `--allowedTools` run (tests, lint, typecheck, read-only git, `gh issue view`, `gh pr view`/`list`, and `gh pr create`). dstack's hooks also load via `--plugin-dir`.
- **Opens PRs, never merges:** the action pushes only its own `ai/` branch; the only PR command allowed is `gh pr create` (no merge, approve or auto-merge). Turn on branch protection for `main` where your plan allows it.

## Cost

- Public repos: GitHub Actions minutes are free. Private repos use your plan's included minutes.
- Model usage: your subscription allowance (OAuth token) or pay-per-token (API key). Each run is capped by `--max-turns 80` and `timeout-minutes: 45`; lower them if runs get expensive.

---

# 繁體中文

團隊裡任何人（使用者、QA、PM）都可以開 GitHub issue。有 write 權限的人加上 `ai-fix` label 後，Claude Code 會在 GitHub Actions 裡照 dstack 的 `issue` playbook 做（先把關、檢查和現有行為的衝突、先寫失敗的測試、看得到的改動要用瀏覽器檢查、必做審查），推一個 `ai/` branch，並開一張會關閉這張 issue 的 **PR**。你看證據、到 preview 確認，再決定是否合併。這就是 [design.md](design.md) 信任曲線的 L3。ticket 放在 Jira 的話，見 [jira.md](jira.md#繁體中文)。

**一次真實執行的每個步驟、耗時，以及 GitHub Actions 每一步在做什麼：[how-it-works.md](how-it-works.md#繁體中文)。**

## 驗證 job

寫程式的 AI 不負責驗收自己的改動。它做完之後，workflow 的 `verify` job 會：

1. 自己跑專案的端對端測試（`e2e_command`），**除非** `e2e_workflow` 指向一個已經會跑這些測試的專案 workflow（dstack 0.8.0 起，例如在 Vercel preview 上測）；那個 workflow 會透過 dstack 的 `ai-test-report.yml` 把失敗回報到 AI 的 PR（`tests-failed` label、留言、Jira ticket），測試因此只跑一次；
2. 另外啟動一個唯讀的 Claude，照 `verify-pr` playbook 做：獨立審查、確認有沒有做到 issue 要的事、依 `app_kind` 在 `localhost` 上親手檢查 PR 的「在 preview 上驗證」清單（`web` 用瀏覽器操作並截圖；`service` 用 `curl`；`cli`、`desktop` 執行 `run_command`），最後在 PR 留一則 `## AI verify` 開頭、含 `VERDICT: approve | changes-requested` 的留言；
3. 用純 shell 的關卡檢查：它自己跑的測試失敗、沒有 VERDICT、VERDICT 要求修改，或 `ui_paths` 底下的檔案有改卻沒有證據（截圖；其他類型的 App 則是結論裡附上的指令輸出），就在 PR 貼上 **`needs-human-check`** 並留言說明原因。

每次執行最後會在 PR 留一則 `### 📸 dstack run`：作者和驗證者各用幾輪、估計花費（以 API 價格估算；用訂閱 token 不會按次計費）、瀏覽器測試結果，以及直接顯示的截圖（存在 `ai-screenshots` 分支，已設定 Vercel 不部署；已關閉 PR 的資料夾會在之後的執行中清掉）。執行的 artifact 也留一份。沒被貼標籤的 PR 還是要你到 preview 看過；有標籤代表「要看仔細一點，原因在這」。

## `init-project` 會加的檔案

| 檔案 | 用途 |
|---|---|
| `.github/workflows/ai-issue.yml` | 收到 `ai-fix` label 或 `@claude` 留言時執行；會先檢查設定 |
| `.github/ISSUE_TEMPLATE/bug.yml` | Bug 表單：重現步驟、預期、實際、證據、環境 |
| `.github/ISSUE_TEMPLATE/feature.yml` | 功能表單：問題、期望行為、驗收條件、不在範圍內 |

專案已經初始化過？再跑一次 `/dx:init-project`，它只會補缺的檔案。

## 設定（每個 repo 一次）

新的 repo？包含 Vercel 和 Jira 的完整清單和順序：[onboarding.md](onboarding.md#繁體中文)。這一節詳細說明 GitHub 的部分。

專案的 `.github/workflows/ai-issue.yml` 只有約 15 行：呼叫 dstack 的可重用 workflow（`uses: dingcheng1204/dstack/.github/workflows/ai-issue.yml@v0.8.0`、`secrets: inherit`），不用傳參數。專案設定放在 repo 根目錄的 **`.dstack.yml`**（見下）。邏輯全部在 dstack 裡。

1. **Token**：本機跑 `claude setup-token`，把結果存成 repo secret `CLAUDE_CODE_OAUTH_TOKEN`，執行時就吃你的 Claude 訂閱額度。這個 token 綁在一個人的訂閱上，共用或團隊 repo 請改用 Claude Console 的 API key，存成 `ANTHROPIC_API_KEY`（可重用 workflow 會用存在的那一個）。
2. **GitHub App**：在 repo 安裝 https://github.com/apps/claude 。
3. **Label**：`gh label create ai-fix --color 7057ff --description "Let the AI try this"`。
4. **`.dstack.yml`**：`/dx:init-project` 會複製一份有註解的範本，每行 `key: value`：
   - `node_version_file`（例如 `.nvmrc`）或 `node_version`（預設 `22`）
   - `ui_paths`：改到就要截圖的資料夾（空白分隔）
   - `install_command`（預設 `npm ci`；例如 `pnpm install --frozen-lockfile`、`pip install -r requirements.txt`）
   - `app_kind`：`web`（預設）、`service`、`cli`、`desktop` 或 `library`：驗證者怎麼檢查改動（瀏覽器、curl、執行程式、測試）
   - `e2e_command`（預設 `npm run test:e2e`，沒有這個 script 就跳過）
   - `e2e_workflow`：專案裡已經會跑端對端測試的 workflow（例如在 Vercel preview 上測的 `deployed-e2e.yml`、在 Windows runner 上測的 `app-e2e.yml`），設了之後驗證 job 就不重跑。`verify_e2e`：`auto`（預設）、`always`、`never`
   - `run_command`：AI 怎麼執行這個程式（cli、desktop）
   - `serve`、`url`、`slow_motion`：AI 怎麼啟動、打開這個 App（web、service）
   - `author_model`、`verify_model`：選填，換模型用
   - `hints: |` 下面縮排幾行：其他要讓 AI 知道的事
   - `tracker`、`jira_base_url`、`jira_project`：改從 Jira 接 ticket（[jira.md](jira.md#繁體中文)）

   verify job 從 **base** 分支讀 `.dstack.yml`，所以 PR 改不了自己的驗證方式。呼叫端 `with:` 的參數仍然有效，而且優先於檔案。
5. **Runner**：預設用 GitHub 的 `ubuntu-latest`。私有 repo 分鐘數不夠時，可以改用 self-hosted runner（見下）。
6. **dstack 版本**：`@` 後面的 tag（`@v0.8.0`）決定一切：workflow、playbook、hooks。想升級就改它；`/dx:doctor` 會告訴你有沒有新版。
7. **專案提示**：測試掛鉤的長說明可以留在 `AGENTS.md`（「For the AI's browser walk」那段）；workflow 本身需要的放 `.dstack.yml`。

最後在專案裡跑 `/dx:doctor`：它會逐項檢查上面的設定（secret 只看名字），缺什麼就印出補法。金鑰不要貼進聊天；用 `gh secret set <名稱>` 設定，輸入時不會顯示。

### Self-hosted runner

公開 repo：不要用。公開 repo 用 GitHub 的 runner 不計費，而 self-hosted runner 會讓任何人 PR 裡的程式碼在你的電腦上跑（`/dx:doctor` 會判定失敗）。私有 repo：Actions 分鐘數有限（GitHub Free 每月 2,000 分鐘），跑在自己的 Linux 電腦上不計費。

1. 在 repo：Settings → Actions → Runners → New self-hosted runner，照它給的指令在電腦上設定。用獨立的使用者跑，不要用你自己的帳號，因為 AI 寫的程式會在上面執行。
2. 電腦要有 `git`、`gh`、`jq`、`python3`、`curl` 和 Google Chrome；Node 由 `setup-node` 安裝。Playwright 的系統函式庫裝一次：`sudo npx playwright install-deps chromium`。workflow 會先檢查，缺什麼會直接說。
3. 在呼叫端：`with:` → `runs-on: self-hosted`（或 JSON 格式的標籤清單）。
4. 電腦關機或休眠時，工作會排隊等它上線。

想從源頭少用分鐘數，見 [testing-layout.md](testing-layout.md#繁體中文)。

## 日常用法

- 開單的人用 issue 表單。好的單要有可重現的步驟或可檢查的驗收條件；缺了的話 playbook 不會亂猜，而是在 issue 上問最多三個問題。
- 分派：你（或任何有 write 權限的人）把值得讓 AI 試的 issue 加上 `ai-fix`。
- 執行過程會更新 issue 上同一則追蹤留言，最後寫明結果：已開 PR、有問題要問、無法重現，或擱置。留言也會列出這次改動碰到哪些現有行為（衝突檢查），以及審查的結論。
- 想調整方向，就在 issue 或 PR 留言 `@claude <要改什麼>`。
- 合併前：打開 Vercel preview，照 PR 裡的「在 preview 上驗證」清單走一遍；想要 Codex 審查就在本機跑 `/dx:cross-review`（CI 裡只有同家族模型的審查）。

## 安全

- **誰能觸發**：只有有 write 權限的人。外部人士可以開 issue，但不能加 label，所以花不到你的額度。
- **Prompt injection**：playbook 把 issue 內容當資料看。就算單子要求，也不碰 workflow、env 檔、secret、沒有理由的新依賴，以及 ding-mode 停下來問人清單上的任何事。
- **碰不到正式環境**：這個 job 沒有 Supabase 或 Vercel 的 secret。Migration 只寫成檔案，不會套用。
- **完整紀錄（私有 repo）**：`show_full_output` 會把 AI 的完整過程（含工具輸出）寫進 Actions log，看得到它做了什麼、跳過什麼。公開 repo 不會開。
- **瀏覽器**：AI 會跑專案的 Playwright 測試，並透過 Playwright MCP 操作 runner 上的 Chrome（支援軟體 WebGL）。截圖在該次執行的 `ai-browser` artifact（Actions → 那次執行 → Artifacts）。
- **Shell 受限**：只能跑 `--allowedTools` 列出的指令（測試、lint、型別檢查、唯讀 git、`gh issue view`、`gh pr view`/`list`，以及 `gh pr create`）。dstack 的 hooks 也透過 `--plugin-dir` 載入。
- **會開 PR、不會合併**：action 只能推自己的 `ai/` branch，唯一允許的 PR 指令是 `gh pr create`（不能合併、核准或開 auto-merge）。方案允許的話，也對 `main` 開 branch protection。

## 費用

- Public repo：GitHub Actions 分鐘數免費。Private repo 用方案內含的分鐘數。
- 模型用量：OAuth token 吃訂閱額度，API key 按 token 計費。每次執行受 `--max-turns 80` 和 `timeout-minutes: 45` 限制；太貴就調低。
