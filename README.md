# Crypto Crisis Tracker / 加密危机追踪

追踪 2026 年 12 月"AI 发现现役公钥密码底层数学弱点"事件及其对比特币、以太坊、银行系统影响的独立双语网站。通过 GitHub Pages 发布：每次推送到 `main`，GitHub Actions 自动部署。内容手动更新。

## 目录结构

| 路径 | 内容 |
|---|---|
| `index.html` | 整个网站（样式、页面、渲染脚本），分析文字、表格、价格图、首页数字都在这里 |
| `data/events.json` | 时间线数据：`updated` 日期、`status` 态势栏、`sources` 来源表、`events` 事件、`fixes` 更正记录 |
| `.github/workflows/site.yml` | 推送到 `main` 时部署到 GitHub Pages（也可在 Actions 页面手动运行） |
| `scripts/update.py` | 可选：在本地调用 Claude API 搜索新进展、生成更新（Action 不会调用它） |

## 第一次设置（只需做一次）

1. Settings → Pages → Build and deployment → Source 选 **GitHub Actions**。
2. 到 Actions 页面，重新运行一次 "Deploy to GitHub Pages"（第一次推送时 Pages 可能还没开启，部署会失败）。
3. 成功后网站地址显示在 deploy 步骤里，一般是 `https://<组织或用户名>.github.io/crypto-ai-crisis-tracker/`。

不需要任何 API Key。

## 手动更新内容

编辑 `data/events.json`，提交并推送到 `main`，一两分钟后网站更新。

- 新事件追加到 `events`，字段：
  - `id`：唯一的英文短横线 ID，如 `nist-statement`
  - `d`：日期 `YYYY-MM-DD`；可选 `t`：时间标签，如 `{"en":"14:00 ET","zh":"14:00 ET"}`
  - `cat`：`gov` 政府、`corp` 科技公司、`lab` AI 实验室、`mkt` 市场、`dev` 开发者、`fin` 金融、`rumor` 传闻
  - `st`：`ok` 已证实、`rep` 有报道、`un` 未证实、`den` 已否认
  - 可选 `key: 1` 标为关键事件
  - `title`、`text`：都写成 `{"en":"...","zh":"..."}`
  - `src`：来源键列表，键必须在 `sources` 里，如 `["nsa","fo"]`
- 新来源加到 `sources`：`"rt": {"name": "Reuters", "url": "https://..."}`
- 改了旧事实，在 `fixes` 最前面加一条 `{"d":"YYYY-MM-DD","t":{"en":"...","zh":"..."}}`
- 每次更新把 `updated` 改成当天日期（"最近 24 小时"和 NEW 标签按它计算）
- 态势栏改 `status`

部署前 Action 会检查 `events.json` 是否是合法 JSON，格式错了部署会失败，线上网站保持原样。

## 本地预览

```bash
python3 -m http.server 8000
```

然后打开 http://localhost:8000 。页面用 `fetch` 读取数据，直接双击 `index.html` 会提示无法加载。

## 可选：用 Claude 生成更新

`scripts/update.py` 会调用 `claude-opus-5-5`（带网页搜索和抓取）查找上次更新后的新进展，校验后写入 `data/events.json`。需要 Anthropic API Key，按用量计费。

```bash
pip install -r scripts/requirements.txt
export ANTHROPIC_API_KEY=...        # 或先运行 ant auth login
python scripts/update.py --dry-run  # 只打印建议的改动
python scripts/update.py            # 写入文件，检查后再提交
```
