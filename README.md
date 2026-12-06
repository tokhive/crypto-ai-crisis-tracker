# Crypto Crisis Tracker / 加密危机追踪

追踪 2026 年 12 月"AI 发现现役公钥密码底层数学弱点"事件及其对比特币、以太坊、银行系统影响的独立双语网站。通过 GitHub Pages 发布，GitHub Actions 每天新加坡时间 08:39 自动调用 Claude 搜索、核实新进展并更新时间线。

## 目录结构

| 路径 | 内容 |
|---|---|
| `index.html` | 整个网站（样式、页面、渲染脚本），页面上的分析文字、表格、图表都在这里 |
| `data/events.json` | 会自动更新的数据：`updated` 日期、`status` 态势栏、`sources` 来源表、`events` 时间线、`fixes` 更正记录 |
| `scripts/update.py` | 每日更新脚本：调用 Claude（带网页搜索和抓取），校验返回的补丁后写入 `data/events.json` |
| `.github/workflows/site.yml` | 定时更新 + 部署到 GitHub Pages |

## 第一次设置（只需做一次）

1. **添加 API Key**：仓库 → Settings → Secrets and variables → Actions → New repository secret，名称填 `ANTHROPIC_API_KEY`，值填你在 [Claude Console](https://platform.claude.com/settings/keys) 创建的 API Key。
2. **开启 Pages**：Settings → Pages → Build and deployment → Source 选 **GitHub Actions**。
3. **允许 Actions 写入**：Settings → Actions → General → Workflow permissions 选 **Read and write permissions**，保存。（工作流文件里也声明了 `contents: write`，组织仓库如果限制了权限，需要在组织设置里放开。）
4. **手动跑一次验证**：Actions → Update and deploy → Run workflow。成功后网站地址会显示在 deploy 步骤里，一般是 `https://<组织或用户名>.github.io/crypto-ai-crisis-tracker/`。

## 自动更新怎么工作

- 触发：每天 UTC 00:39（新加坡 08:39）；也可在 Actions 页面手动运行（勾选 `skip_update` 则只重新部署）。推送到 `main` 时只部署，不调用 Claude。
- 模型：默认 `claude-opus-5-5`，开启自适应思考、网页搜索（最多 25 次）和网页抓取（最多 15 次）。可在仓库 Variables 或工作流里设置环境变量 `TRACKER_MODEL` 换模型。
- 核实规则：只有官方或当事方原文才标"已证实"；其余为"有报道""未证实""已否认"。修改旧条目必须同时写一条更正记录。
- 安全校验：脚本会拒绝重复的 ID、未知的来源、非 https 链接、未来日期、缺少中文或英文的条目；校验失败整个运行失败，不会写入任何数据，网站保持原样。
- 无新进展时不提交、不改日期。有更新时提交一条 `Daily update YYYY-MM-DD` 并重新部署。
- 费用：每次运行一次带搜索的长请求，通常在几十美分到一两美元之间，取决于搜索量。

## 本地预览与手动更新

```bash
python3 -m http.server 8000   # 然后打开 http://localhost:8000
```

页面通过 `fetch` 读取 `data/events.json`，所以必须用 HTTP 打开，直接双击 `index.html` 会提示无法加载数据。

```bash
pip install -r scripts/requirements.txt
export ANTHROPIC_API_KEY=...        # 或先运行 ant auth login
python scripts/update.py --dry-run  # 只打印 Claude 建议的补丁，不写文件
python scripts/update.py            # 写入 data/events.json
```

## 不会自动更新的部分

价格图、首页四个数字、分析/行动指南/银行等标签页的正文写在 `index.html` 里，需要人工修改。若事件发展让这些内容过时（例如官方点名了受影响算法），请手动更新。
