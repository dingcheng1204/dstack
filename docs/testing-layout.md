# Where the tests run

[English](#english) | [繁體中文](#繁體中文)

## English

A web project on Vercel can run the same browser tests in five places for one AI PR: CI, dstack's verify job, the preview deployment, CI again on `main`, and production. Isometric Arena did that and spent 1,889 of its 2,000 free Actions minutes in ten days, almost all on identical Playwright runs. dstack recommends one full browser run per change:

| When | What runs | Why |
|---|---|---|
| Every push to a PR (CI, `ci.yml`) | Fast checks: typecheck, lint, unit tests, build (`npm run check`) | Cheap, catches most mistakes in a minute or two |
| Vercel preview (`deployed-e2e.yml`) | The full browser suite | The closest thing to production: real host, env vars, routes, functions |
| AI PRs (dstack verify job) | The browser suite again, plus review and screenshots | The gate needs the result; only on AI PRs |
| Push to `main` (CI) | Fast checks only | Catches two PRs that break only together |
| Production (`deployed-e2e.yml`) | A smoke test: the deployed commit is served, the app starts | The same code already passed on its preview |

How it fits together: CI and Vercel start at the same time on each push and do not wait for each other. When Vercel reports a successful deployment, `deployed-e2e.yml` tests that URL. Merging to `main` makes Vercel build production; the workflow then smoke-tests it.

**What dstack does (advice, no edits):**

- `init-project`'s `ci.yml` runs fast checks only.
- `skills/init-project/assets/deployed-e2e.yml` is a template for the preview / production tests. `init-project` does not add it; copy it when the project has Playwright tests and deploys to Vercel. Set `E2E_COMMAND` and `SMOKE_COMMAND` at its top.
- `/dx:doctor` warns when browser tests run both in CI and on the deployment, or when a Vercel project has no deployment tests.

**Not on Vercel?** Keep the full browser suite in CI instead and skip the template.

**Private repo and short on minutes?** Run dstack's AI jobs on your own machine: see "Self-hosted runner" in [issue-to-pr.md](issue-to-pr.md). Public repos get GitHub-hosted runners free.

On GitHub Free, a private repo has no branch protection, so "required checks" can't block a merge: look at the PR's checks before merging.

## 繁體中文

部署在 Vercel 的網頁專案，一張 AI 開的 PR 可能把同一套瀏覽器測試跑五次：CI、dstack 的 verify job、preview 部署、合併後 main 的 CI、正式站。Isometric Arena 就是這樣，十天用掉免費 2,000 分鐘裡的 1,889 分鐘，幾乎全花在重複的 Playwright 測試上。dstack 建議每次改動只跑一次完整瀏覽器測試：

| 時機 | 跑什麼 | 原因 |
|---|---|---|
| PR 每次 push（CI，`ci.yml`） | 快速檢查：型別、lint、單元測試、build（`npm run check`） | 便宜，一兩分鐘就能抓到大部分錯誤 |
| Vercel preview（`deployed-e2e.yml`） | 完整瀏覽器測試 | 最接近正式站：真的主機、環境變數、路由、API 函式 |
| AI 開的 PR（dstack verify job） | 再跑一次瀏覽器測試，加上審查和截圖 | 關卡要用這個結果；只有 AI 的 PR 會跑 |
| push 到 `main`（CI） | 只跑快速檢查 | 抓「兩張 PR 各自沒問題、合在一起才壞」 |
| 正式站（`deployed-e2e.yml`） | 健康檢查：是部署的那個版本、App 能啟動 | 同一份程式碼已經在 preview 測過 |

運作方式：每次 push，CI 和 Vercel 同時開始，互不等待。Vercel 回報部署成功後，`deployed-e2e.yml` 對那個網址測試。合併到 `main` 時 Vercel 建正式站，部署完 workflow 只做健康檢查。

**dstack 做什麼（只提醒，不改檔案）：**

- `init-project` 的 `ci.yml` 只跑快速檢查。
- `skills/init-project/assets/deployed-e2e.yml` 是 preview／正式站測試的範本。`init-project` 不會自動加；專案有 Playwright 測試、部署在 Vercel 時再複製過去，改最上面的 `E2E_COMMAND` 和 `SMOKE_COMMAND`。
- `/dx:doctor` 發現 CI 和部署後都跑完整瀏覽器測試，或 Vercel 專案沒有部署後測試時，會提醒你。

**不是 Vercel？** 完整瀏覽器測試留在 CI，不用這個範本。

**私有 repo、分鐘數不夠？** 讓 dstack 的 AI 工作跑在自己的電腦上：見 [issue-to-pr.md](issue-to-pr.md) 的「Self-hosted runner」。公開 repo 用 GitHub 的 runner 不計費。

GitHub 免費方案的私有 repo 沒有分支保護，「必須通過的檢查」擋不住合併：合併前自己看一下 PR 的檢查結果。
