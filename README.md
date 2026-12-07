# Crypto Crisis Tracker / 加密危机追踪

追踪 2026 年 12 月"AI 发现现役公钥密码底层数学弱点"事件及其对比特币、以太坊、银行系统影响的独立双语网站。通过 GitHub Pages 发布：每次推送到 `main`，GitHub Actions 自动部署。内容由 Claude 云端定时任务每天新加坡时间 08:39 抓取核实后推送，也可以手动更新。

## 目录结构

| 路径 | 内容 |
|---|---|
| `index.html` | 整个网站（样式、页面、渲染脚本），分析文字、表格、价格图、首页数字都在这里 |
| `data/events.json` | 时间线数据：`updated` 日期、`status` 态势栏、`sources` 来源表、`events` 事件、`fixes` 更正记录 |
| `.github/workflows/site.yml` | 推送到 `main` 时校验数据并部署到 GitHub Pages；推送到 `claude/daily-update` 时先把 `main` 快进到该提交再部署 |
| `docs/daily-update.md` | 每日云端任务遵循的说明（搜什么、怎么核实、怎么写、怎么推送），改这个文件就能调整任务行为 |
| `scripts/validate.py` | 数据校验，云端任务推送前和 Action 部署前都会运行 |
| `scripts/update.py` | 可选：在本地调用 Claude API 搜索新进展、生成更新（Action 不会调用它） |

## 第一次设置（只需做一次）

1. Settings → Pages → Build and deployment → Source 选 **GitHub Actions**。
2. 到 Actions 页面，重新运行一次 "Deploy to GitHub Pages"（第一次推送时 Pages 可能还没开启，部署会失败）。
3. 成功后网站地址显示在 deploy 步骤里，一般是 `https://<组织或用户名>.github.io/crypto-ai-crisis-tracker/`。

不需要任何 API Key。

## 每日自动更新（Claude 云端定时任务）

- 运行在 Anthropic 云端，不依赖你的 Mac 是否开机。每天新加坡时间 08:39 运行，可在 https://claude.ai/code/routines 查看、暂停或立即运行。
- 任务会克隆本仓库，按 `docs/daily-update.md` 搜索、核实并修改 `data/events.json`，运行 `scripts/validate.py`，有变化才提交 `Daily update YYYY-MM-DD` 并推送到 `main`；如果不允许直接推 `main`，就推到 `claude/daily-update`，由 Action 合入 `main` 后部署。
- 没有新进展就不提交。

## 手动更新内容

编辑 `data/events.json`，提交并推送到 `main`，一两分钟后网站更新。

- 新事件追加到 `events`，字段：
  - `id`：唯一的英文短横线 ID，如 `nist-statement`
  - `d`：日期 `YYYY-MM-DD`；可选 `t`：时间标签，如 `{"en":"14:00 ET","zh":"14:00 ET"}`
  - `cat`：`gov` 政府、`corp` 科技公司、`lab` AI 实验室、`mkt` 市场、`dev` 开发者、`fin` 金融、`voice` 业内观点、`rumor` 传闻
  - `st`：`ok` 已证实、`rep` 有报道、`un` 未证实、`den` 已否认
  - 可选 `key: 1` 标为关键事件
  - `title`、`text`：都写成 `{"en":"...","zh":"..."}`
  - `src`：来源键列表，键必须在 `sources` 里，如 `["nsa","fo"]`
- 新来源加到 `sources`：`"rt": {"name": "Reuters", "url": "https://..."}`，官方或当事方原文加 `"primary": true`
- 改了旧事实，在 `fixes` 最前面加一条 `{"d":"YYYY-MM-DD","t":{"en":"...","zh":"..."}}`
- 每次更新把 `updated` 改成当天日期（"最近 24 小时"和 NEW 标签按它计算）
- 态势栏改 `status`

推送前可以先运行 `python3 scripts/validate.py` 检查。部署前 Action 也会运行它，数据有错部署会失败，线上网站保持原样。

## 本地预览

```bash
python3 -m http.server 8000
```

然后打开 http://localhost:8000 。页面用 `fetch` 读取数据，直接双击 `index.html` 会提示无法加载。

## 可选：在本地用 Claude API 生成更新

`scripts/update.py` 会调用 `claude-opus-5-5`（带网页搜索和抓取）查找上次更新后的新进展，校验后写入 `data/events.json`。需要 Anthropic API Key，按用量计费。

```bash
pip install -r scripts/requirements.txt
export ANTHROPIC_API_KEY=...        # 或先运行 ant auth login
python scripts/update.py --dry-run  # 只打印建议的改动
python scripts/update.py            # 写入文件，检查后再提交
```
