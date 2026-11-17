# dstack 詳細用法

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
