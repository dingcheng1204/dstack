# Onboarding a repo: from zero to fully automatic

**English** · [繁體中文](#繁體中文)

The checklist for taking a GitHub repo that has never used dstack (deployed on Vercel, with a Jira space for its tickets) to the point where **a Jira ticket with the `ai-fix` label becomes a verified PR without you touching anything**. Do the sections in order; each item says who can do it. **Not on Vercel, or not a website** (an API, a CLI, a Windows exe)? Same steps: skip section 3, and in section 1 set `app_kind` and use the `app-e2e.yml` template instead of `deployed-e2e.yml`.

- 🤖 = Claude (or `/dx:init-project`) can do it for you
- 🙋 = you do it yourself: it involves an account, a token, or a web page only you can use

The same setup as one detailed guide with commands, config examples and troubleshooting: [jira-setup.md](jira-setup.md). How it works once set up: [how-it-works.md](how-it-works.md). Details per source: [issue-to-pr.md](issue-to-pr.md) (GitHub issues), [jira.md](jira.md) (Jira).

```mermaid
flowchart LR
    A["0 · Your computer<br/>dstack plugin, gh"] --> B["1 · Repo files<br/>init-project → PR → merge"]
    B --> C["2 · GitHub<br/>App, secrets, label"]
    C --> D["3 · Vercel<br/>preview, bypass secret"]
    D --> E["4 · Jira<br/>token, 2 Automation rules"]
    E --> F["5 · Check<br/>/dx:doctor, first ticket"]
```

Time: about 30 minutes for the repo files (mostly tuning `.dstack.yml` and tests) and about 20 minutes of clicking for you.

## 0 · Your computer (once, shared by every project)

- [ ] 🙋 Claude Code with dstack: `/plugin marketplace add dingcheng1204/dstack`, then `/plugin install dx@dstack`
- [ ] 🙋 `gh` signed in: `gh auth status` shows your account

## 1 · Files in the repo

Run `/dx:init-project` in the project. It adds only what is missing, never overwrites, and opens a PR.

| | File | What it is for | Watch out |
|---|---|---|---|
| 🤖 | `.github/workflows/ai-issue.yml` | The caller (~20 lines): listens for the `ai-fix` label, `@claude` comments and Jira's `jira-ticket` dispatch; calls `dingcheng1204/dstack/...@v0.8.0` | Use the template as is |
| 🤖 | `.dstack.yml` | Project settings for both agents | `app_kind` (`web`, `service`, `cli`, `desktop`, `library`); how to run it: `serve` + `url` (web, service) or `run_command` (cli, desktop); `ui_paths` (folders whose changes need evidence), `e2e_command`; **`e2e_workflow`** = the workflow below, so the tests run once; for Jira: `tracker: jira`, `jira_base_url: https://<site>.atlassian.net`, `jira_project: <space key>` |
| 🤖 | `check` script in `package.json` | One command that runs everything CI runs | **Include the format check** (a missing `format:check` turned a PR's CI red once) |
| 🤖 | `.github/workflows/ci.yml` | Fast checks on every PR: typecheck, lint, format, unit tests, build, gitleaks | No browser tests here ([testing-layout.md](testing-layout.md)) |
| 🤖 | `AGENTS.md` (+ `CLAUDE.md` = `@AGENTS.md`) | Project rules, and a section "For the AI's browser walk": how to sign in, test hooks, how to catch short effects | The verifier can only check what it knows how to reach |
| 🤖 | End-to-end tests (Playwright for web; pytest, `dotnet test`, FlaUI / pywinauto UI tests for other apps) | Run once per push: in the workflow below, or in the verify job when there is none | Optional, but without them verification is much weaker. Tests may save screenshots into `$DSTACK_EVIDENCE_DIR` |
| 🤖 | **Vercel app:** `.github/workflows/deployed-e2e.yml` (template, not added by itself) | Full suite on the Vercel preview URL; smoke test on production; its `report` job flags failing AI PRs (`tests-failed`) and tells the Jira ticket | The tests read the URL from `E2E_BASE_URL` and send the bypass header `x-vercel-protection-bypass`; set `e2e_workflow: deployed-e2e.yml` |
| 🤖 | **Other apps:** `.github/workflows/app-e2e.yml` (template) | Builds and tests the app on the runner you choose (`windows-latest` for an exe, `macos-latest`, `ubuntu-latest`); same `report` job | Fill in `BUILD_COMMAND`, `TEST_COMMAND` and the toolchain setup; set `e2e_workflow: app-e2e.yml`. Or skip it and let the verify job run `e2e_command` on Linux |

- [ ] 🙋 **Merge that PR into the default branch.** GitHub runs `repository_dispatch` (Jira) only for workflows on the default branch.

## 2 · GitHub

- [ ] 🙋 Install the **Claude GitHub App** on the repo: https://github.com/apps/claude (the AI's PRs come from it, so they trigger CI and Vercel)
- [ ] 🙋 Repo secrets, set with `gh secret set <NAME> -R <owner>/<repo>` (it reads the value without echoing it; never paste tokens into a chat):

  | Secret | Where it comes from | Needed for |
  |---|---|---|
  | `CLAUDE_CODE_OAUTH_TOKEN` | `claude setup-token` on your machine (personal subscription). Company project: `ANTHROPIC_API_KEY` approved by the company instead | always |
  | `JIRA_EMAIL` | the Atlassian account that posts the comments | Jira |
  | `JIRA_API_TOKEN` | https://id.atlassian.com/manage-profile/security/api-tokens → Create API token (the one **without** scopes) | Jira |
  | `VERCEL_AUTOMATION_BYPASS_SECRET` | section 3 | protected Vercel previews |

- [ ] 🤖/🙋 Label for GitHub issues: `gh label create ai-fix --color 7057ff --description "Let the AI try this"` (Jira labels are separate; skip this if you only use Jira)
- [ ] 🙋 **Private repo?** Each ticket costs about 15 Actions minutes; GitHub Free gives 2,000 a month. Short on minutes → a self-hosted runner on your own machine ([issue-to-pr.md](issue-to-pr.md#self-hosted-runner)). Public repos: free, nothing to do.

## 3 · Vercel

Not on Vercel? Skip this section.

- [ ] 🙋 The Vercel project is connected to this GitHub repo and builds a **preview for every branch** (the default when you import a repo)
- [ ] 🙋 GitHub deployment notifications stay on (default), so `deployed-e2e.yml` hears when a preview is ready
- [ ] 🙋 Previews protected? Project Settings → Deployment Protection → **Protection Bypass for Automation** → generate a secret → save it as `VERCEL_AUTOMATION_BYPASS_SECRET`
- Nothing to do for screenshots: dstack stores them on an `ai-screenshots` branch with its own `vercel.json` that stops Vercel from building it.

## 4 · Jira

- [ ] 🙋 **GitHub fine-grained token** for Jira to call GitHub: https://github.com/settings/personal-access-tokens/new
  - Repository access: *Only select repositories* → this repo
  - Permissions → **Contents: Read and write** (the default is Read-only, which gets `403 Resource not accessible`)
  - It must belong to you (a person with write access), not a bot. Note the expiry date and set a reminder.
- [ ] 🙋 **Automation rule "dstack: start"** (Space settings → Automation → Create flow → from scratch; older sites: Project settings → Automation → Create rule)
  - Trigger: **Field value changed** → *Labels*
  - Condition: **Work item fields condition** → *Labels* contains any of `ai-fix`
  - Action: **Send web request**
    - URL `https://api.github.com/repos/<owner>/<repo>/dispatches`, method `POST`
    - Headers: `Authorization` = `Bearer <token>` (note the space), `Accept` = `application/vnd.github+json`, `X-GitHub-Api-Version` = `2022-11-28`
    - Body: Custom data `{"event_type": "jira-ticket", "client_payload": {"key": "{{issue.key}}"}}`
  - **Validate** with any ticket key: expect **204**. Validate first without *Hidden* on the Authorization header, then tick it (a Hidden value can't be edited, only deleted and re-added). 401 → wrong header value; 403 → token lacks Contents write; 404 → token doesn't include the repo or URL typo.
  - Name it, **Enable**.
- [ ] 🙋 **Automation rule "dstack: answer"** (so replies on the ticket start the next run): duplicate "dstack: start", change the trigger to **Work item commented**, add an **Advanced compare condition** `{{comment.body}}` *does not contain* `[dstack]`. Validate again (a duplicated Hidden header may come out empty), Enable.
- [ ] 🙋 Optional: the free **GitHub for Jira** app shows branches, PRs and deployments on each ticket.
- Free Jira plan: 100 Automation rule runs a month (one per start, one per answer).

## 5 · Check it works

- [ ] 🤖 `/dx:doctor` in the project: checks the caller and its dstack tag, `.dstack.yml`, whether the end-to-end tests run once (`e2e_workflow` and its `report` job), whether the app kind has a way to run, label, secrets (by name only), Jira settings and site, the last AI run. Fix everything it flags.
- [ ] 🙋 A **small** first ticket in Jira: create it, **then** add `ai-fix` (a ticket created with the label already on it doesn't count as "Labels changed").
- [ ] Watch: a run in the repo's Actions tab within seconds → a PR `KEY: …` in about 5 minutes → the verify comment with evidence a few minutes later → `[dstack]` comments on the ticket (and, with `e2e_workflow`, the end-to-end result once the preview or the test runner is done). Then open the preview and merge.

Something stuck? The failing step's message in the Actions log names the missing piece; [jira.md](jira.md#setup-once-per-repo) has the web request errors.

---

# 繁體中文

這份清單是把一個沒用過 dstack 的 GitHub repo（部署在 Vercel，ticket 放在一個 Jira space）設定到**在 Jira ticket 加上 `ai-fix` label，就自動變成驗證過的 PR，中間完全不用你動手**。照順序做，每一項都標明誰可以做。**不在 Vercel 上、或不是網站**（API、CLI、Windows exe）？步驟一樣：跳過第 3 節，第 1 節設定 `app_kind`，並改用 `app-e2e.yml` 範本取代 `deployed-e2e.yml`。

- 🤖 = Claude（或 `/dx:init-project`）可以代勞
- 🙋 = 要你親手做：牽涉帳號、token，或只有你能操作的網頁

同一套設定寫成一份附指令、設定範例和疑難排解的詳細說明：[jira-setup-zh.md](jira-setup-zh.md)。設定好之後怎麼運作：[how-it-works.md](how-it-works.md#繁體中文)。各來源的細節：[issue-to-pr.md](issue-to-pr.md#繁體中文)（GitHub issue）、[jira.md](jira.md#繁體中文)（Jira）。

```mermaid
flowchart LR
    A["0 · 你的電腦<br/>dstack plugin、gh"] --> B["1 · Repo 檔案<br/>init-project → PR → 合併"]
    B --> C["2 · GitHub<br/>App、secrets、label"]
    C --> D["3 · Vercel<br/>preview、bypass secret"]
    D --> E["4 · Jira<br/>token、兩條 Automation 規則"]
    E --> F["5 · 驗收<br/>/dx:doctor、第一張 ticket"]
```

時間：repo 檔案約 30 分鐘（多半花在調整 `.dstack.yml` 和測試），你手動點選的部分約 20 分鐘。

## 0 · 你的電腦（只做一次，所有專案共用）

- [ ] 🙋 Claude Code 裝好 dstack：`/plugin marketplace add dingcheng1204/dstack`，再 `/plugin install dx@dstack`
- [ ] 🙋 `gh` 已經登入：`gh auth status` 會顯示你的帳號

## 1 · Repo 裡的檔案

在專案裡跑 `/dx:init-project`。它只補缺少的檔案、不覆蓋，最後開一張 PR。

| | 檔案 | 用途 | 要注意的 |
|---|---|---|---|
| 🤖 | `.github/workflows/ai-issue.yml` | caller（約 20 行）：監聽 `ai-fix` label、`@claude` 留言和 Jira 的 `jira-ticket` dispatch；呼叫 `dingcheng1204/dstack/...@v0.8.0` | 直接用範本 |
| 🤖 | `.dstack.yml` | 兩個 agent 用的專案設定 | `app_kind`（`web`、`service`、`cli`、`desktop`、`library`）；怎麼執行它：`serve` + `url`（web、service）或 `run_command`（cli、desktop）；`ui_paths`（改了哪些資料夾需要證據）、`e2e_command`；**`e2e_workflow`** 填下面那個 workflow，測試才只跑一次；Jira 要填 `tracker: jira`、`jira_base_url: https://<site>.atlassian.net`、`jira_project: <space key>` |
| 🤖 | `package.json` 的 `check` script | 一個指令跑完 CI 會跑的所有檢查 | **要包含格式檢查**（曾經因為少了 `format:check`，PR 的 CI 變紅） |
| 🤖 | `.github/workflows/ci.yml` | 每張 PR 的快速檢查：型別、lint、格式、單元測試、build、gitleaks | 不要放瀏覽器測試（[testing-layout.md](testing-layout.md#繁體中文)） |
| 🤖 | `AGENTS.md`（+ `CLAUDE.md` = `@AGENTS.md`） | 專案規則，以及「For the AI's browser walk」一節：怎麼登入、測試用的 hook、怎麼拍到短暫特效 | 驗證者只能檢查它知道怎麼走到的地方 |
| 🤖 | 端對端測試（網頁用 Playwright；其他 App 用 pytest、`dotnet test`、FlaUI／pywinauto 等 UI 測試） | 每次 push 跑一次：跑在下面的 workflow，沒有的話由驗證 job 跑 | 可以沒有，但驗證會弱很多。測試可以把截圖存進 `$DSTACK_EVIDENCE_DIR` |
| 🤖 | **Vercel 的 App：** `.github/workflows/deployed-e2e.yml`（範本，不會自動加） | 在 Vercel preview 網址跑完整測試；正式站跑健康檢查；它的 `report` job 會把失敗的 AI PR 標成 `tests-failed` 並通知 Jira ticket | 測試要從 `E2E_BASE_URL` 讀網址，並送出 bypass header `x-vercel-protection-bypass`；設定 `e2e_workflow: deployed-e2e.yml` |
| 🤖 | **其他 App：** `.github/workflows/app-e2e.yml`（範本） | 在你選的 runner 上 build 並測試 App（exe 用 `windows-latest`，也可以 `macos-latest`、`ubuntu-latest`）；同樣有 `report` job | 填好 `BUILD_COMMAND`、`TEST_COMMAND` 和工具鏈的安裝步驟；設定 `e2e_workflow: app-e2e.yml`。也可以不用它，讓驗證 job 在 Linux 上跑 `e2e_command` |

- [ ] 🙋 **把那張 PR 合併到預設分支。** GitHub 只會對預設分支上的 workflow 觸發 `repository_dispatch`（Jira）。

## 2 · GitHub

- [ ] 🙋 在 repo 安裝 **Claude GitHub App**：https://github.com/apps/claude （AI 的 PR 從它開出，才會觸發 CI 和 Vercel）
- [ ] 🙋 Repo secrets，用 `gh secret set <名稱> -R <帳號>/<repo>` 設定（輸入時不會顯示；不要把 token 貼到聊天裡）：

  | Secret | 從哪裡來 | 什麼時候需要 |
  |---|---|---|
  | `CLAUDE_CODE_OAUTH_TOKEN` | 在你的電腦跑 `claude setup-token`（個人訂閱）。公司專案改用公司核准的 `ANTHROPIC_API_KEY` | 一定要 |
  | `JIRA_EMAIL` | 用來留言的 Atlassian 帳號 email | Jira |
  | `JIRA_API_TOKEN` | https://id.atlassian.com/manage-profile/security/api-tokens → Create API token（**不要**選有 scopes 的） | Jira |
  | `VERCEL_AUTOMATION_BYPASS_SECRET` | 第 3 節 | Vercel preview 有保護時 |

- [ ] 🤖/🙋 GitHub issue 用的 label：`gh label create ai-fix --color 7057ff --description "Let the AI try this"`（Jira 的 label 是分開的；只用 Jira 可以跳過）
- [ ] 🙋 **Private repo？** 每張 ticket 大約花 15 分鐘 Actions，GitHub 免費方案每月 2,000 分鐘。不夠就用自己的電腦當 self-hosted runner（[issue-to-pr.md](issue-to-pr.md#self-hosted-runner-1)）。Public repo 免費，不用處理。

## 3 · Vercel

不在 Vercel 上？跳過這一節。

- [ ] 🙋 Vercel 專案已經連到這個 GitHub repo，**每個分支都會建 preview**（匯入 repo 時的預設）
- [ ] 🙋 保持 GitHub 部署通知開著（預設），`deployed-e2e.yml` 才知道 preview 什麼時候建好
- [ ] 🙋 preview 有保護？Project Settings → Deployment Protection → **Protection Bypass for Automation** → 產生 secret → 存成 `VERCEL_AUTOMATION_BYPASS_SECRET`
- 截圖不用設定：dstack 把截圖存在 `ai-screenshots` 分支，那個分支有自己的 `vercel.json`，Vercel 不會去 build 它。

## 4 · Jira

- [ ] 🙋 **給 Jira 呼叫 GitHub 用的 fine-grained token**：https://github.com/settings/personal-access-tokens/new
  - Repository access：*Only select repositories* → 只勾這個 repo
  - Permissions → **Contents: Read and write**（預設是 Read-only，會得到 `403 Resource not accessible`）
  - 要屬於你本人（有 write 權限的人），不能是 bot。記下到期日並設提醒。
- [ ] 🙋 **Automation 規則「dstack: start」**（Space settings → Automation → Create flow → 從頭建立；舊版介面：Project settings → Automation → Create rule）
  - Trigger：**Field value changed** → *Labels*
  - Condition：**Work item fields condition** → *Labels* contains any of `ai-fix`
  - Action：**Send web request**
    - URL `https://api.github.com/repos/<帳號>/<repo>/dispatches`，方法 `POST`
    - Headers：`Authorization` = `Bearer <token>`（注意中間有空格）、`Accept` = `application/vnd.github+json`、`X-GitHub-Api-Version` = `2022-11-28`
    - Body：Custom data `{"event_type": "jira-ticket", "client_payload": {"key": "{{issue.key}}"}}`
  - 用任一張 ticket 的 key 按 **Validate**：要回 **204**。Authorization 先不勾 *Hidden* 驗證成功，再勾起來（勾了 Hidden 的值不能編輯，只能刪掉重建）。401 → header 值錯了；403 → token 沒有 Contents 寫入權限；404 → token 沒包含這個 repo，或 URL 打錯。
  - 命名、**Enable**。
- [ ] 🙋 **Automation 規則「dstack: answer」**（讓 ticket 上的回覆啟動下一次執行）：複製「dstack: start」，trigger 改成 **Work item commented**，加一個 **Advanced compare condition**：`{{comment.body}}` *does not contain* `[dstack]`。再 Validate 一次（複製出來的 Hidden header 可能是空的），Enable。
- [ ] 🙋 選用：免費的 **GitHub for Jira** app 會在每張 ticket 上顯示分支、PR 和部署。
- Jira 免費方案：每月 100 次 Automation 執行（每次啟動、每次回答各算一次）。

## 5 · 驗收

- [ ] 🤖 在專案裡跑 `/dx:doctor`：檢查 caller 和它的 dstack 版本、`.dstack.yml`、端對端測試是不是只跑一次（`e2e_workflow` 和它的 `report` job）、這種 App 有沒有設定執行方式、label、secrets（只看名稱）、Jira 設定和 site、上一次 AI 執行。把它列出的問題都修好。
- [ ] 🙋 在 Jira 開第一張**很小**的 ticket：先建立，**再**加上 `ai-fix`（建立時就帶著 label 不算「Labels 變更」）。
- [ ] 看著它跑：幾秒內 repo 的 Actions 頁出現執行 → 約 5 分鐘開出 `KEY: …` 的 PR → 幾分鐘後出現附證據的驗證留言 → ticket 上出現 `[dstack]` 留言（有設 `e2e_workflow` 的話，preview 或測試 runner 跑完後也會回報端對端測試的結果）。接著打開 preview、合併。

卡住了？Actions log 裡失敗那一步的訊息會指出缺了什麼；web request 的錯誤碼見 [jira.md](jira.md#設定每個-repo-一次)。
