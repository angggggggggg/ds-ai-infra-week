# GitHub 上手指南（写给这台电脑）

> 目标：一周的 4 个项目都提交到 GitHub 上的公开仓库 `ds-ai-infra-week`，简历抬头放链接。
> 本机已装好：`git` 2.55、`gh`（GitHub CLI）2.108，项目目录 `C:\Users\LH\ds-infra`。

---

## 0. 先搞懂三个词

| 词 | 是什么 | 类比 |
|---|---|---|
| **repository（仓库）** | 一个项目的文件夹 + 每次改动的历史记录 | 带「时光机」的项目文件夹 |
| **commit（提交）** | 给当前所有改动拍一张快照，附一句说明 | 游戏存档 |
| **push（推送）** | 把本地的新存档上传到 GitHub 云端 | 把本地存档同步上云 |

GitHub 网页能做什么：注册、建仓库、看代码/README、看 commit 记录、改小文件。
本地 `git` 命令做什么：每天写代码后 `add → commit → push`，这是主要用法。

---

## 1. 注册 GitHub（网页，约 5 分钟）

1. 打开 <https://github.com/signup>（已在 Chrome 里帮你打开）。
2. 填 **邮箱**（建议用常用的，如 163 / QQ 邮箱）→ 设 **密码**（≥15 位或 8 位含数字和小写）→ 设 **用户名 username**。
   - 用户名会出现在简历链接里，用英文 + 拼音：比如 `lboshun-ops`、`liu-boshun`，别用中文和奇怪符号。
3. 完成人机验证 → 收邮箱里的 **8 位验证码**填进去。
4. 问 "personalize your experience" 一律选 **Skip / Just me** 即可（不影响使用）。

> 全程需要你本人操作：邮箱验证码和密码我不能替你填。

## 2. 新建仓库（网页，1 分钟）

1. 登录后点右上角 **+** → **New repository**。
2. Repository name 填：`ds-ai-infra-week`
3. **Public**（公开，简历链接才打得开）。
4. **不要勾** "Add a README file"（本地已经有 README 了，勾了首次推送会冲突）。
5. 点 **Create repository**，页面会显示一个仓库地址，形如
   `https://github.com/<你的用户名>/ds-ai-infra-week.git`

## 3. 让本机 git 认识你（PowerShell 里跑一次）

```powershell
git config --global user.name "刘伯顺"
git config --global user.email "lbs112358@163.com"
```

> 你的 GitHub 账号是 `angggggggggg`（2023-12-25 注册），注册邮箱是 `lbs112358@163.com`（从 Edge 历史/自动填充核实）。
> 邮箱必须和 GitHub 注册邮箱一致，提交才会算到账号名下；不想公开邮箱可在 GitHub → Settings → Emails 勾选 "Keep my email addresses private"，改用 `ID+angggggggggg@users.noreply.github.com`。

## 4. 登录 GitHub（推荐用 gh，一次搞定）

```powershell
gh auth login
```

依次选：`GitHub.com` → `HTTPS` → `Yes`（authenticate Git）→ `Login with a web browser`。
终端里会出现一个 **一次性码**（如 `ABCD-1234`），浏览器里粘贴后点 Authorize。
登录成功后 `gh auth status` 会显示 `Logged in to github.com as <用户名>`。

> 为什么不用密码：GitHub 早就禁止命令行用账号密码推送了，必须用 gh 登录或 token。

## 5. 第一次把本地推上去（在 `C:\Users\LH\ds-infra` 里跑）

```powershell
cd C:\Users\LH\ds-infra
git init
git add .
git status                # 看一眼：要提交的文件里不能有 .venv、.env、大模型权重
git commit -m "chore: init week project skeleton"
git branch -M main
gh repo create ds-ai-infra-week --public --source . --remote origin --push
```

> 最后一条 `gh repo create ... --push` 等价于：在网页步骤 2 新建仓库 + `git remote add origin <地址>` + `git push -u origin main`。
> 如果你已经在网页上建好了仓库，则改用：
> `git remote add origin https://github.com/<用户名>/ds-ai-infra-week.git`
> `git push -u origin main`

看到 `branch 'main' set up to track 'origin/main'` 就是成功了；去网页刷新能看到 4 个文件夹。

## 6. 以后每天只需要这四行

```powershell
cd C:\Users\LH\ds-infra
git status                  # 改了哪些文件
git add .                   # 全部暂存
git commit -m "p1: add vllm deployment yaml"   # 拍快照（message 写清做了什么）
git push                    # 上云
```

建议节奏：每天收工前至少 commit + push 一次，README 里写「目标 / 做法 / 数据 / 坑 / 如果重来」。
一周下来 20+ 个 commit，比「最后一天一次性上传」有说服力得多。

## 7. 五个常见坑

1. **push 时让你输入账号密码**：一定失败。改用第 4 步的 `gh auth login`，或去 Settings → Developer settings → Personal access tokens 建 token 当作密码。
2. **把 `.venv` / `.env` / 模型权重提交进去了**：仓库会卡爆、密钥还泄漏。`.gitignore` 已写好（在 `C:\Users\LH\ds-infra\.gitignore`），第一盏红灯就去改它。
3. **单个文件 > 100MB 被拒**：GitHub 限制。模型权重（.bin/.safetensors/.gguf）绝对不进仓库，只写下载命令。
4. **仓库设成了 Private**：简历里的链接别人打不开。保持 Public。
5. **公司/学校代理或网络慢**：本机直连 GitHub 只有约 20KB/s，推送慢是网络问题，可以等，或挂一个代理再 push。

## 8. 和简历的关系

- 仓库地址放进简历抬头（或项目标题后）：`github.com/<用户名>/ds-ai-infra-week`。
- 每个项目目录的 `README.md` 结构：目标 → 架构图/截图 → 复现命令 → 实测数据 → 踩坑与排查 → 如果重来。
- 面试官点进来 30 秒内要看得到：**有数据的 README、干净的提交记录、真实能跑的命令**。

---

## 附：我（助手）在这台电脑上能做什么、不能做什么

- 能：在后台执行命令、读写文件、装软件、跑 Python、打开浏览器/窗口。
- 桌面自动化（鼠标键盘、截图、点击）：跑在一个**独立的 Windows 桌面**里，效果真实但**你的主屏幕不一定看得到**；偶尔会被系统安全策略拦（提权/UAC、部分系统 COM 操作），需要你手动点一下。
- 我没法替你收邮箱验证码、设密码、输真实账号密码；这类步骤要你亲自来，我负责指挥和做前后所有准备。
