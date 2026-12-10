# Jira tickets to PRs

**English** · [繁體中文](#繁體中文)

dstack 0.7.0 takes tickets from **Jira Cloud** instead of GitHub issues. A Jira Automation rule sends the ticket key to GitHub; the same reusable workflow as [issue-to-pr.md](issue-to-pr.md) reads the ticket, asks on the ticket when something is unclear, writes the change on `ai/<KEY>-<slug>`, opens a PR titled `<KEY>: …`, runs the verify job, and reports back on the ticket. You review and merge.

```mermaid
flowchart LR
    T[Jira ticket] --> L{"label ai-fix"}
    L -- "Automation: Send web request" --> D["GitHub repository_dispatch<br/>jira-ticket {key}"]
    D --> A["claude job<br/>reads the ticket via the Jira API"]
    A -- not ready --> Q["[dstack] questions<br/>as a Jira comment"]
    Q -- "reporter answers" --> D
    A --> P["PR  KEY: …<br/>branch ai/KEY-…"]
    P --> V["verify job"]
    V --> J["[dstack] verdict<br/>on the ticket"]
    J --> H{"You check the preview<br/>and merge"}
```

Step by step through a real run (IA-3 → PR #55), including every Actions step and timing: [how-it-works.md](how-it-works.md).

## What runs where

| Piece | Where | Holds |
|---|---|---|
| Start and answer rules | Jira Automation | a GitHub token (hidden header) |
| Reading the ticket, posting comments | shell steps in the workflow, `skills/doctor/scripts/tracker.py` | `JIRA_EMAIL`, `JIRA_API_TOKEN` (repo secrets) |
| The author and verifier agents | claude-code-action | no Jira credentials at all: they read the ticket from a file, and their final message is posted for them |

The dispatch payload is trusted only for the ticket **key**, which must match `jira_project`; everything else is fetched from Jira. Ticket text stays untrusted data, as with GitHub issues. Every comment dstack posts starts with `[dstack]`, and is plain text (it can't mention anyone).

## Setup (once per repo)

The whole checklist for a new repo, in order: [onboarding.md](onboarding.md). This section explains the Jira parts in detail.

Do the GitHub side of [issue-to-pr.md](issue-to-pr.md#setup-once-per-repo) first (Claude token, GitHub App, `.dstack.yml`). Then:

1. **Jira site and project.** A Jira Cloud site (the Free plan is enough for a trial: up to 10 users, 100 Automation rule runs a month) and a project; note its key, such as `PROJ`.
2. **`.dstack.yml`:**
   ```yaml
   tracker: jira
   jira_base_url: https://your-site.atlassian.net
   jira_project: PROJ
   ```
3. **Caller.** The v0.7.0 caller template listens for `repository_dispatch: types: [jira-ticket]`. Recopy init-project's `ai-issue.yml`, or add those two lines and the `repository_dispatch` line of its `if:`.
4. **Jira API token → repo secrets.** Create a token at https://id.atlassian.com/manage-profile/security/api-tokens for the account that should post the comments (on a company site, a dedicated "dstack" account makes it obvious who wrote them). Then:
   ```bash
   gh secret set JIRA_EMAIL        # the account's email
   gh secret set JIRA_API_TOKEN    # paste the token; gh does not echo it
   ```
   The account needs Browse projects, Add comments and Link issues on the project.
5. **GitHub token for Jira.** A fine-grained personal access token: this repository only, permission **Contents: Read and write** (needed for `repository_dispatch`). It must belong to a person with write access, not a bot: the Claude action refuses runs started by bots. Set an expiry and a reminder to renew it.
6. **Automation rule "dstack: start"** (Project settings → Automation → Create rule; newer sites: Space settings → Automation → Create flow → from scratch):
   - Trigger: **Field value changed**, field *Labels*.
   - Condition: **Issue fields condition**, *Labels* contains `ai-fix`.
   - Action: **Send web request**
     - URL `https://api.github.com/repos/OWNER/REPO/dispatches`, method `POST`
     - Headers: `Authorization` = `Bearer <github token>` (tick **Hidden**), `Accept` = `application/vnd.github+json`, `X-GitHub-Api-Version` = `2022-11-28`
     - Web request body: Custom data
       ```json
       {"event_type": "jira-ticket", "client_payload": {"key": "{{issue.key}}"}}
       ```
     GitHub answers `204 No Content` when it works ("Validate your web request configuration" shows it).
     - `401 Unauthorized`: the header value is wrong. It must be `Bearer ` (with the space) plus the token. A
       Hidden header can't be edited: delete the row and add it again, validate without Hidden, then tick it.
     - `403 Resource not accessible by personal access token`: the token has Contents *Read-only*. Edit the
       token on GitHub (Contents: Read and write) and save; its value stays the same.
     - `404`: the token does not include this repository, or the URL is wrong.
7. **Automation rule "dstack: answer"**, so a reply to the AI's questions (or feedback on its PR) starts another run:
   - Trigger: **Work item commented** (Issue commented).
   - Conditions: *Labels* contains `ai-fix`; **Advanced compare condition** `{{comment.body}}` *does not contain* `[dstack]`.
   - Action: the same Send web request as above.

   The workflow also stops on its own when the newest comment is dstack's, so a misconfigured rule can't loop.
8. **Optional: GitHub for Jira.** The free "GitHub for Jira" app shows branches, PRs and deployments on the ticket (dstack puts the key in both), and adds Automation triggers such as *Pull request merged*, which you can use to move the ticket to Done.
9. **Check:** run `/dx:doctor` in the project. With `tracker: jira` it also checks the Jira settings, the caller's dispatch trigger, the Jira secrets (by name), and that the site answers (and the token, if `JIRA_EMAIL`/`JIRA_API_TOKEN` are set in your shell).

## Daily use

- **Start:** add the `ai-fix` label to a ticket. A run shows up in the repo's Actions tab within seconds.
- **Questions:** the AI comments `[dstack] questions …` and stops. Answer in a normal comment; the answer rule starts the next run, which reads the whole thread.
- **PR:** `ai/PROJ-123-…`, title `PROJ-123: fix: …`, body `Jira: PROJ-123 <url>`. The ticket gets the AI's summary, the PR link (also as a remote link) and, after the verify job, `[dstack] AI verify on PR #N: approve | changes-requested`.
- **Changes after review:** comment on the Jira ticket. While the ticket has an open `ai/<KEY>-…` PR, the next run pushes to that PR instead of opening another. `@claude` on the PR still works too.
- **Merge** stays yours.

## Limits and cost

- One Automation rule run per start and per answer; the Free plan has 100 a month.
- GitHub Actions minutes as in [issue-to-pr.md](issue-to-pr.md#cost); a public test repo spends none.
- Comments are posted as the account behind `JIRA_API_TOKEN`.
- Jira Data Center: tracker.py sends the token as a Bearer personal access token when `JIRA_EMAIL` is unset, but only Jira Cloud has been tried.
- A Claude subscription token (`CLAUDE_CODE_OAUTH_TOKEN`) is personal. For a company project, use an `ANTHROPIC_API_KEY` approved by the company.

---

# 繁體中文

dstack 0.7.0 可以從 **Jira Cloud** 接 ticket，取代 GitHub issue。Jira Automation 規則把 ticket key 送到 GitHub；同一個可重用 workflow（見 [issue-to-pr.md](issue-to-pr.md#繁體中文)）讀取 ticket，不清楚就在 ticket 上發問，在 `ai/<KEY>-<slug>` 分支改程式，開標題為 `<KEY>: …` 的 PR，跑驗證 job，再把結果回報到 ticket。審查和合併由你決定。

一次真實執行（IA-3 → PR #55）的逐步說明，包含每個 Actions 步驟和耗時：[how-it-works.md](how-it-works.md#繁體中文)。

## 誰在哪裡、拿著什麼

| 部分 | 位置 | 持有 |
|---|---|---|
| 啟動與回覆規則 | Jira Automation | GitHub token（Hidden header） |
| 讀 ticket、留言 | workflow 的 shell 步驟、`skills/doctor/scripts/tracker.py` | `JIRA_EMAIL`、`JIRA_API_TOKEN`（repo secrets） |
| 作者與驗證 agent | claude-code-action | 完全沒有 Jira 憑證：從檔案讀 ticket，最後的訊息由 workflow 代貼 |

dispatch 的 payload 只信任 ticket **key**，而且必須符合 `jira_project`；其他內容都向 Jira 重新抓。ticket 內容一樣視為不可信的資料。dstack 貼的留言一律以 `[dstack]` 開頭，是純文字（不會 @ 到任何人）。

## 設定（每個 repo 一次）

新 repo 的完整清單和順序：[onboarding.md](onboarding.md#繁體中文)。這一節詳細說明 Jira 的部分。

先完成 [issue-to-pr.md](issue-to-pr.md#設定每個-repo-一次) 的 GitHub 部分（Claude token、GitHub App、`.dstack.yml`），然後：

1. **Jira site 與專案。** Jira Cloud site（試用免費方案即可：最多 10 人、每月 100 次 Automation 執行）和一個專案，記下 key，例如 `PROJ`。
2. **`.dstack.yml`：**
   ```yaml
   tracker: jira
   jira_base_url: https://your-site.atlassian.net
   jira_project: PROJ
   ```
3. **Caller。** v0.7.0 的 caller 範本會監聽 `repository_dispatch: types: [jira-ticket]`。重新複製 init-project 的 `ai-issue.yml`，或手動加上這兩行和 `if:` 裡 `repository_dispatch` 那一行。
4. **Jira API token → repo secrets。** 在 https://id.atlassian.com/manage-profile/security/api-tokens 為「要用來留言的帳號」建立 token（公司 site 建議用專門的「dstack」帳號，一看就知道是誰寫的）。然後：
   ```bash
   gh secret set JIRA_EMAIL        # 該帳號的 email
   gh secret set JIRA_API_TOKEN    # 貼上 token；gh 不會顯示
   ```
   該帳號在專案上需要 Browse projects、Add comments、Link issues 權限。
5. **給 Jira 用的 GitHub token。** Fine-grained personal access token：只限這個 repo，權限 **Contents: Read and write**（`repository_dispatch` 需要）。必須屬於有 write 權限的「人」，不能是 bot：Claude action 會拒絕 bot 觸發的執行。設定到期日並提醒自己更新。
6. **Automation 規則「dstack: start」**（Project settings → Automation → Create rule；新版介面：Space settings → Automation → Create flow → 從頭建立）：
   - Trigger：**Field value changed**，欄位 *Labels*。
   - Condition：**Issue fields condition**，*Labels* contains `ai-fix`。
   - Action：**Send web request**
     - URL `https://api.github.com/repos/OWNER/REPO/dispatches`，方法 `POST`
     - Headers：`Authorization` = `Bearer <github token>`（勾 **Hidden**）、`Accept` = `application/vnd.github+json`、`X-GitHub-Api-Version` = `2022-11-28`
     - Web request body：Custom data
       ```json
       {"event_type": "jira-ticket", "client_payload": {"key": "{{issue.key}}"}}
       ```
     成功時 GitHub 回 `204 No Content`（用「Validate your web request configuration」可以看到）。
     - `401 Unauthorized`：header 值錯了，必須是 `Bearer `（含空格）加 token。勾了 Hidden 的 header 不能編輯：
       刪掉那列重新新增，先不勾 Hidden 驗證成功，再勾起來。
     - `403 Resource not accessible by personal access token`：token 的 Contents 只有 *Read-only*。到 GitHub 編輯
       token 改成 Read and write 後儲存，token 值不變。
     - `404`：token 沒有包含這個 repo，或 URL 打錯。
7. **Automation 規則「dstack: answer」**，讓回答 AI 的問題（或對 PR 的回饋）會啟動下一次執行：
   - Trigger：**Work item commented**（Issue commented）。
   - Conditions：*Labels* contains `ai-fix`；**Advanced compare condition** `{{comment.body}}` *does not contain* `[dstack]`。
   - Action：和上面相同的 Send web request。

   workflow 本身也會在最新留言是 dstack 自己的時候停下，所以規則設錯也不會無限循環。
8. **選用：GitHub for Jira。** 免費的「GitHub for Jira」app 會在 ticket 上顯示分支、PR、部署（dstack 兩者都帶 key），並提供 *Pull request merged* 等 Automation trigger，可以用來把 ticket 移到 Done。
9. **檢查：** 在專案裡跑 `/dx:doctor`。`tracker: jira` 時它也會檢查 Jira 設定、caller 的 dispatch trigger、Jira secrets（只看名稱）、site 是否回應（shell 裡有 `JIRA_EMAIL`/`JIRA_API_TOKEN` 時也會測 token）。

## 日常用法

- **開始：** 在 ticket 加上 `ai-fix` label，幾秒內 repo 的 Actions 頁就會出現執行。
- **問題：** AI 留言 `[dstack] questions …` 後停下。用一般留言回答；answer 規則會啟動下一次執行，讀完整串留言。
- **PR：** `ai/PROJ-123-…`，標題 `PROJ-123: fix: …`，內文 `Jira: PROJ-123 <url>`。ticket 會收到 AI 的摘要、PR 連結（也加成 remote link），驗證 job 跑完後再收到 `[dstack] AI verify on PR #N: approve | changes-requested`。
- **審查後要改：** 在 Jira ticket 留言。只要 ticket 還有開著的 `ai/<KEY>-…` PR，下一次執行會推到那張 PR，不會另開。PR 上的 `@claude` 也照樣能用。
- **合併**仍然由你決定。

## 限制與費用

- 每次啟動、每次回答各算一次 Automation 執行；免費方案每月 100 次。
- GitHub Actions 分鐘數同 [issue-to-pr.md](issue-to-pr.md#費用)；public 的測試 repo 不花分鐘數。
- 留言會以 `JIRA_API_TOKEN` 背後的帳號身分出現。
- Jira Data Center：沒設 `JIRA_EMAIL` 時 tracker.py 會把 token 當 Bearer personal access token 送出，但目前只在 Jira Cloud 試過。
- Claude 訂閱 token（`CLAUDE_CODE_OAUTH_TOKEN`）是個人的。公司專案請改用公司核准的 `ANTHROPIC_API_KEY`。
