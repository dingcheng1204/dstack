# How dinxnai-skills plugs into dstack

**English** · [繁體中文](#繁體中文)

[dinxnai-skills](https://github.com/dingcheng1204/dinxnai-skills) is the domain skill library: ECPay payments (4 skills) and custom domains (3 skills), each set run as "prerequisites → do → checklist". dstack doesn't include these skills; it only refers to them by name when needed.

## Current setup (no changes to dinxnai-skills)

dstack's `.claude-plugin/marketplace.json` has this entry:

```json
{
  "name": "dinxnai",
  "source": { "source": "github", "repo": "dingcheng1204/dinxnai-skills" },
  "strict": false,
  "description": "..."
}
```

`strict: false` means the marketplace entry acts as the plugin manifest, so dinxnai-skills doesn't need a `plugin.json`. Claude Code finds its `skills/` folder automatically and loads all 7 skills (tested on 2026-11-17 with `claude plugin install dinxnai@dstack`).

```text
/plugin install dinxnai@dstack
/dinxnai:ecpay-prerequisites
```

For Codex, `install-codex.sh` symlinks the skills into `~/.agents/skills/`.

## Optional: make dinxnai-skills a standalone plugin and add CI

To make dinxnai-skills installable on its own, or to run its tests on every push, add these two files to that repo. They don't affect dstack's marketplace.

`.claude-plugin/plugin.json`

```json
{
  "name": "dinxnai",
  "version": "0.1.0",
  "description": "Domain skill sets for my projects: ECPay (綠界) payments and custom domains, each run as prerequisites -> do it -> checklist.",
  "author": { "name": "Ding Cheng", "url": "https://github.com/dingcheng1204" },
  "repository": "https://github.com/dingcheng1204/dinxnai-skills",
  "license": "MIT"
}
```

`.github/workflows/ci.yml`

```yaml
name: CI
on:
  push:
    branches: [main]
  pull_request:
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python3 skills/ecpay-integration/references/test_cmv.py
      - run: python3 skills/domain-checklist/scripts/test_dns_check.py
```

Once `plugin.json` exists, you can remove `"strict": false` from dstack's marketplace and let plugin.json be the manifest.

## Adding a new domain skill set

When dstack's `milestone` integrates a service you'll reuse (a new email service, another payment provider, an OAuth provider), turn it into a new set in dinxnai-skills:

1. `<domain>-prerequisites`: a read-only inventory plus the manual setup required, producing a checklist for the next step.
2. `<domain>-setup` or `<domain>-integration`: clarify product decisions first, then implement.
3. `<domain>-checklist`: accept only evidence (records, logs, HTTP status codes, real emails) and report ✅ / ❌ with fixes.

Keep each skill stack-agnostic, with both Chinese and English trigger phrases in its description, like the existing ECPay and domain sets.

---
---

# 繁體中文

[English](#how-dinxnai-skills-plugs-into-dstack) · **繁體中文**

**dinxnai-skills 怎麼接上 dstack**

[dinxnai-skills](https://github.com/dingcheng1204/dinxnai-skills) 是領域 skill 庫：ECPay 金流（4 個）與自訂網域（3 個），每組都是「prerequisites → do → checklist」。dstack 不包含這些 skill，只在需要時用名稱提到它們。

## 目前的接法（不需要改 dinxnai-skills）

dstack 的 `.claude-plugin/marketplace.json` 裡有這個條目：

```json
{
  "name": "dinxnai",
  "source": { "source": "github", "repo": "dingcheng1204/dinxnai-skills" },
  "strict": false,
  "description": "..."
}
```

`strict: false` 代表由 marketplace 的條目擔任 plugin manifest，所以 dinxnai-skills 不需要 `plugin.json`。Claude Code 會自動找到它的 `skills/` 資料夾，7 個 skill 都能載入（2026-11-17 用 `claude plugin install dinxnai@dstack` 實測過）。

```text
/plugin install dinxnai@dstack
/dinxnai:ecpay-prerequisites
```

Codex 則用 `install-codex.sh` 把 skill symlink 到 `~/.agents/skills/`。

## 選用：讓 dinxnai-skills 自己也能當 plugin，並加上 CI

想讓 dinxnai-skills 可以單獨安裝，或讓它的測試在每次 push 時自動跑，可以在那個 repo 加入下面兩個檔。加了也不影響 dstack 的 marketplace。

`.claude-plugin/plugin.json`

```json
{
  "name": "dinxnai",
  "version": "0.1.0",
  "description": "Domain skill sets for my projects: ECPay (綠界) payments and custom domains, each run as prerequisites -> do it -> checklist.",
  "author": { "name": "Ding Cheng", "url": "https://github.com/dingcheng1204" },
  "repository": "https://github.com/dingcheng1204/dinxnai-skills",
  "license": "MIT"
}
```

`.github/workflows/ci.yml`

```yaml
name: CI
on:
  push:
    branches: [main]
  pull_request:
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python3 skills/ecpay-integration/references/test_cmv.py
      - run: python3 skills/domain-checklist/scripts/test_dns_check.py
```

加了 `plugin.json` 之後，可以把 dstack marketplace 裡的 `"strict": false` 拿掉，改由 plugin.json 當 manifest。

## 新增一組領域 skill

當 dstack 的 `milestone` 接了一個以後還會用到的服務（新的 email 服務、另一家金流、OAuth 供應商），把它整理成 dinxnai-skills 裡的新一組：

1. `<domain>-prerequisites`：唯讀盤點與必要的手動設定，產出給下一步用的清單。
2. `<domain>-setup` 或 `<domain>-integration`：先問清楚產品決定，再實作。
3. `<domain>-checklist`：只認證據（紀錄、log、HTTP 狀態碼、真實 email），回報 ✅ / ❌ 並附修正方式。

每個 skill 不綁定特定技術棧，description 裡同時放中英文觸發詞，跟現有的 ECPay 和網域組一樣。
