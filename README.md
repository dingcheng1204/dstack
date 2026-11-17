# dstack

dstack 是一套給**個人或 2–3 人團隊**開發中小型全端網頁（Vite + React + TypeScript、Supabase、Vercel）的 AI 開發工作流程，以 Claude Code plugin 發佈，skill 也能直接給 Codex CLI 使用。

核心三件事：

1. **Claude Code 寫、Codex 審。** 寫的模型不能審自己的東西，審查一律交給另一個模型家族。
2. **沒有證據就不算完成。** 「完成」等於 check 指令通過，加上在真實畫面上看到結果（截圖、console、資料庫的列）。
3. **規則寫進結構。** 能用型別、ESLint、CI、hook 擋下的錯，就不寫進 prompt。

設計參考 [pstack](https://github.com/cursor/plugins/tree/main/pstack)（Lauren Tan / poteto），但只取適合個人開發與 Claude Pro / ChatGPT Plus 用量的部分。取捨見 [docs/design.md](docs/design.md)。

```mermaid
flowchart LR
    R[需求] --> M["/dx:ding-mode<br/>選 playbook"]
    M --> U["理解<br/>how / why"]
    U --> D["設計<br/>architect"]
    D --> B["實作<br/>tdd + hooks"]
    B --> V["驗證<br/>verify-app 截圖"]
    V --> X["Codex 審查<br/>cross-review"]
    X -- 重現得出來的問題 --> B
    X --> S["開 PR<br/>ship + Vercel preview"]
    S --> H{你看證據合併}
    H --> C["correct<br/>錯誤變 lint / CI"]
    C -. 環境變強 .-> M
```

---

## 目錄

- [安裝](#安裝)
- [第一次在專案裡使用](#第一次在專案裡使用)
- [Skill 一覽](#skill-一覽)
- [日常用法](#日常用法)
- [Codex 整合](#codex-整合)
- [Hooks：自動防呆](#hooks自動防呆)
- [省用量](#省用量)
- [更新與移除](#更新與移除)
- [Repo 結構](#repo-結構)
- [疑難排解](#疑難排解)
- [更多文件](#更多文件)

---

## 安裝

### Claude Code

在 Claude Code 裡執行：

```text
/plugin marketplace add dingcheng1204/dstack
/plugin install dx@dstack
/plugin install dinxnai@dstack
```

| Plugin | 內容 | 什麼時候裝 |
|---|---|---|
| `dx` | dstack 本體：18 個 skill、2 個 subagent、3 個 hook | 每台開發機都裝 |
| `dinxnai` | [dinxnai-skills](https://github.com/dingcheng1204/dinxnai-skills) 的 ECPay 金流與自訂網域 skill 組 | 要接金流或綁網域時 |

裝好後 skill 的指令都會帶前綴：`/dx:ding-mode`、`/dinxnai:ecpay-checklist`。Claude Code 對第三方 marketplace 預設不自動更新，要自動更新請到 `/plugin` → Marketplaces → `dstack` → Enable auto-update。

需求：Claude Code、`python3`（hook 使用，Ubuntu 內建）、`gh`（開 PR 用）、Node 18+（MCP 用）。

### Codex CLI

Codex 讀 `~/.agents/skills/` 下的 skill。把 repo clone 下來再跑安裝腳本，它會用 symlink 連過去，之後 `git pull` 就會自動更新：

```bash
git clone https://github.com/dingcheng1204/dstack ~/code/dstack
git clone https://github.com/dingcheng1204/dinxnai-skills ~/code/dinxnai-skills   # 選用
~/code/dstack/scripts/install-codex.sh --agents-md
```

- 兩個 repo 放在同一層資料夾時，腳本會自動把 dinxnai-skills 一起連過去；放在別處的話，用 `--dinxnai <path>` 指定。
- `--agents-md` 會在 `~/.codex/AGENTS.md` 加一段 dstack 說明，只會加一次。
- 裝完重開 Codex。在 Codex 裡用 `$ding-mode`、`$handoff` 這種方式呼叫 skill。

### Codex 審查外掛（建議）

在 Claude Code 裡安裝 OpenAI 官方的 [codex-plugin-cc](https://github.com/openai/codex-plugin-cc)，`cross-review` 會優先用它：

```text
/plugin marketplace add openai/codex-plugin-cc
/plugin install codex@openai-codex
/reload-plugins
/codex:setup
```

這個外掛用的是你本機 Codex CLI 的登入狀態，所以會扣 ChatGPT Plus 的 Codex 額度。

---

## 第一次在專案裡使用

以 flight-price-notifier 為例，一次大約 30 分鐘：

1. **初始化專案**

   ```text
   /dx:init-project
   ```

   它會補上缺的檔案，已經存在的檔案一律不覆蓋：`AGENTS.md`、`CLAUDE.md`（內容是 `@AGENTS.md`）、CI（check + gitleaks）、`eslint.dstack.js`、`tsconfig.dstack.json`、`.mcp.json`、`.gitignore` 條目，以及 `.agents/skills/`。接著它會引導你把 `check` script 加進 `package.json`、合併 ESLint 與 tsconfig、填好 AGENTS.md，最後開一張 PR。也可以不透過 Claude，直接跑 `~/code/dstack/scripts/init-project.sh <專案路徑>`。

2. **建立這個 app 專屬的驗證 skill**

   ```text
   /dx:create-verify
   ```

   產生 `.agents/skills/verify-app/`，內容包括怎麼啟動、怎麼登入、怎麼用 Chrome DevTools MCP 操作畫面，以及一份功能地圖（每個使用者流程一個檔）。它會先實際跑通一個流程才交給你。

3. **開始做事**

   ```text
   /dx:ding-mode 訂閱頁按下「取消」後狀態沒有更新。先重現，再修，用 verify-app 截圖證明。
   ```

4. **看 PR 的證據，再決定合不合併。** PR 內文會附上 check 結果、截圖路徑、Vercel preview 連結和 Codex 審查表。

5. **同樣的錯出現第二次時**

   ```text
   /dx:correct
   ```

   把那類錯誤變成 lint、型別或 CI 檢查，並更新 AGENTS.md 裡的規則表。

---

## Skill 一覽

詳細說明與範例在 [docs/usage.md](docs/usage.md)。

| Skill | 用途 | Claude Code | Codex |
|---|---|---|---|
| **ding-mode** | 總管：選 playbook，依序呼叫其他 skill | `/dx:ding-mode <任務>` | `$ding-mode` |
| how | 這段程式怎麼運作（唯讀） | `/dx:how <問題>` | `$how` |
| why | 為什麼這樣寫（翻 git、PR、Notion） | `/dx:why <對象>` | `$why` |
| architect | 先定 zod schema、資料表與 RLS、API 型別 | `/dx:architect <改動>` | `$architect` |
| tdd | 先寫會失敗的測試再修（有便宜的測試路徑時才用） | `/dx:tdd` | `$tdd` |
| blast-radius | 這個改動還可能弄壞什麼，並跑程式證明 | `/dx:blast-radius` | `$blast-radius` |
| create-verify | 產生專案專屬的 verify-app skill 與功能地圖 | `/dx:create-verify` | `$create-verify` |
| cross-review | 換另一個模型家族審查（Codex ↔ Claude），只保留重現得出來的問題 | `/dx:cross-review` | `$cross-review` |
| ship | 整理 commit、跑檢查、開 PR、看 Vercel preview；不合併 | `/dx:ship` | `$ship` |
| correct | 把重複的錯誤變成結構性檢查 | `/dx:correct` | `$correct` |
| handoff | 寫 `HANDOFF.md` 交接，或從它接手 | `/dx:handoff` / `/dx:handoff resume` | `$handoff` |
| log-decisions | 長時間或過夜任務的決策紀錄 `decisions.tsv` | `/dx:log-decisions` | `$log-decisions` |
| milestone | 里程碑三件組：prerequisites → plan → checklist | `/dx:milestone m3-<slug>` | `$milestone` |
| stack-supabase | Supabase 規則：migration、RLS、型別、advisors | 碰到相關檔案時自動載入 | 同左 |
| stack-vercel | Vercel 規則：環境變數、preview、runtime log | 碰到相關檔案時自動載入 | 同左 |
| init-project | 把專案設定成 dstack 用的樣子 | `/dx:init-project` | `$init-project` |
| sharpen | 把簡短需求改寫成更深入的 prompt（不做任務） | `/dx:sharpen <需求>` | `$sharpen` |
| dstack-help | 問「該用哪個 skill」 | `/dx:dstack-help` | `$dstack-help` |

**Subagent（只有 Claude Code）**

- `dx:scout`：Haiku，唯讀，負責找檔案與寫摘要，省主對話的用量。
- `dx:reviewer`：Codex 不能用時的備用審查者，唯讀，結果會標成「同家族審查」。

**ding-mode 的 6 本 playbook**：`investigation`（唯讀問答）、`bug-fix`（先重現）、`feature`（先定形狀）、`refactor`（先鎖住行為）、`milestone`（有外部設定的里程碑）、`overnight`（你不在時跑，有決策紀錄，不合併）。

---

## 日常用法

### 常用 prompt

```text
# 修 bug
/dx:ding-mode 首頁航線列表偶爾重複顯示。先重現再修。

# 新功能，先看設計
/dx:ding-mode 加「移除航線」功能。先 /dx:architect 給我 schema 與 API 形狀，我確認後再做。

# 問問題，不改 code
/dx:how 價格檢查的 Lambda 是怎麼被觸發的？結果寫到哪裡？
/dx:why supabase/migrations 裡為什麼 alerts 表有 deleted_at 欄位？

# 改動前評估風險
/dx:blast-radius 我要把 profiles.plan 從 text 改成 enum

# 有外部設定的里程碑
/dx:ding-mode milestone m3-seat-alert：空位提醒。先列 prerequisites，金鑰我自己設。

# 金流（需要 dinxnai plugin）
/dinxnai:ecpay-prerequisites
/dinxnai:ecpay-integration
/dinxnai:ecpay-checklist

# 開 PR（金流相關，跑對抗式審查）
/dx:ship 這是金流相關改動，cross-review 用 adversarial，重點看重複扣款與 webhook 驗簽。

# 睡前交代
/dx:ding-mode 我要去睡了。把 src/ 裡所有直接呼叫 supabase.from 的地方改用 src/lib/api/。
完成條件：grep 不到 supabase.from( 在 src/components，npm run check 通過。不要合併。

# 早上回來
/dx:log-decisions 昨晚做了什麼？
```

### 什麼時候會停下來問你

AI 可以自己決定可逆的事。以下這些一定會停下來問你，hook 也會在 Bash 層再擋一次：

- 部署到正式環境（`vercel --prod`、promote、rollback）、改 Vercel 環境變數
- `supabase db push`、部署 edge function、刪除資料
- 任何和真實金流有關的事
- force-push、直接 push 到 `main`、合併 PR

### 證據放哪裡

- 截圖、console、network：`.dstack/evidence/<日期>-<slug>/`，已加進 `.gitignore`，不會進 git。
- 審查結果：`.dstack/reviews/<sha>.md`，摘要寫進 PR 內文。
- 過夜決策紀錄：`decisions.tsv`，工作夠大時才 commit。

---

## Codex 整合

完整說明見 [docs/codex.md](docs/codex.md)。

| 情境 | 做法 |
|---|---|
| 開 PR 前審查 | `cross-review` 自動用 `/codex:review`（沒裝外掛就用 `codex exec -s read-only`）；碰到 auth、金流、migration 時改用 `/codex:adversarial-review` |
| PR 上的審查 | 在 GitHub 開啟 Codex 的自動 code review（Plus 方案就有） |
| Claude 額度快用完 | `/dx:handoff` 寫交接檔，再用 `/codex:rescue Read HANDOFF.md and continue`，或直接開 Codex：`codex "Read HANDOFF.md and AGENTS.md, then continue"` |
| Codex 寫完換 Claude 審 | Codex 裡的 `$cross-review` 會呼叫 `claude -p` 做唯讀審查 |
| Codex 額度也用完 | 改用 `dx:reviewer` subagent，PR 上會標明「同家族審查」 |

> 2026 年 12 月起，ChatGPT Plus 的聊天與 Codex 會共用同一份額度。Codex 最好留給短而關鍵的審查與接手，不要拿來做大量實作。

---

## Hooks：自動防呆

`dx` plugin 內建 3 個 hook，只在 Claude Code 生效。Codex 沒有這層，但 CI 對兩邊一樣有效。

| Hook | 時機 | 做什麼 |
|---|---|---|
| `guard_files.py` | 編輯檔案前 | 擋下編輯 `.env`、`.env.local` 這類檔案與 `.git/` 內的檔案（`.env.example` 可以改） |
| `guard_bash.py` | 執行 Bash 前 | **直接擋**：不帶 lease 的 force-push、`rm -rf /`、`~`、`$HOME`、`supabase db reset --linked`。**要求你確認**：`vercel --prod`、promote、rollback、改 Vercel 環境變數、`supabase db push`、部署 edge function、push 到 `main`、`gh pr merge` |
| `post_edit_check.py` | 編輯檔案後 | 用專案自己的 ESLint 檢查剛改的 JS/TS 檔，Python 檔則用 ruff；有錯就回報給 Claude 修。設 `DSTACK_TSC=1` 會另外跑 `tsc --noEmit` |

暫時關掉全部 hook：`DSTACK_GUARD_OFF=1 claude`。

---

## 省用量

- **常駐成本**：`dx` 大約佔 1.6k token，每個 session 都會載入（skill 只有名稱與說明常駐）；`dinxnai` 大約 1k token。不需要金流或網域的時候，可以用 `/plugin` 停用 `dinxnai`。
- **大量讀檔交給 `dx:scout`**（Haiku），主對話只留摘要。
- **不同任務之間用 `/clear`**；AGENTS.md 盡量控制在 120 行以內。
- **審查交給 Codex**，Claude 的額度留給實作。
- **快用完前先跑 `/dx:handoff`**，不要等到被切斷。

---

## 更新與移除

```text
# Claude Code
/plugin marketplace update dstack
/plugin uninstall dx@dstack
```

```bash
# Codex
cd ~/code/dstack && git pull                      # symlink 會自動指向新版
~/code/dstack/scripts/install-codex.sh --uninstall
```

---

## Repo 結構

```text
dstack/
├── .claude-plugin/
│   ├── plugin.json          # plugin "dx"
│   └── marketplace.json     # 列出 dx（本 repo）與 dinxnai（dinxnai-skills repo）
├── skills/                  # 18 個 skill（agentskills 標準，Claude Code 與 Codex 共用）
│   ├── ding-mode/           # SKILL.md + playbooks/ + references/principles.md
│   └── ...
├── agents/                  # scout.md、reviewer.md
├── hooks/                   # hooks.json + scripts/*.py
├── scripts/                 # install-codex.sh、init-project.sh、check_skills.py
├── tests/                   # hook 與腳本的測試
├── docs/                    # usage、codex、design、dinxnai-skills
└── .github/workflows/ci.yml # skill lint + 測試
```

開發 dstack 本身：

```bash
python3 scripts/check_skills.py           # 檢查 frontmatter、長度、引用路徑、manifest
python3 -m unittest discover -s tests     # hook 與腳本測試
claude plugin validate .                  # Claude Code 官方檢查
```

每個 SKILL.md 本體不超過 160 行，細節放在該 skill 自己的 `references/`。skill 之間只用名稱互相提到，不跨資料夾引用檔案，這樣 Codex 的 symlink 才能正常運作。

---

## 疑難排解

| 狀況 | 解法 |
|---|---|
| 找不到 `/dx:` 指令 | `/plugin` 確認 `dx@dstack` 已啟用，然後執行 `/reload-plugins` |
| Codex 看不到 skill | `ls -l ~/.agents/skills` 確認 symlink 存在；重開 Codex |
| `cross-review` 說找不到 Codex | 安裝 Codex CLI 並 `codex login`，或安裝 codex-plugin-cc；在那之前會改用 `dx:reviewer` |
| hook 誤擋 | 看錯誤訊息裡的原因；確定要做的話，設 `DSTACK_GUARD_OFF=1` 或自己在終端機執行 |
| post-edit 檢查太慢 | 它只跑單一檔案的 ESLint；若開了 `DSTACK_TSC=1`，關掉即可 |
| `dinxnai` 安裝失敗 | 見 [docs/dinxnai-skills.md](docs/dinxnai-skills.md)，可以在 dinxnai-skills 加上 `plugin.json` |

---

## 更多文件

- [docs/usage.md](docs/usage.md)：每個 skill 與 playbook 的詳細用法和範例
- [docs/codex.md](docs/codex.md)：Claude Code 與 Codex 的分工、交接、用量
- [docs/design.md](docs/design.md)：設計原則，以及從 pstack 保留、簡化、捨棄了什麼
- [docs/dinxnai-skills.md](docs/dinxnai-skills.md)：領域 skill 庫怎麼接上
- [CHANGELOG.md](CHANGELOG.md)

授權：MIT。
