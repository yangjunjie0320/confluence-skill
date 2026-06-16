# Confluence CLI Skill

一个操作 Confluence 的命令行工具,通过 REST API + 个人访问令牌(PAT)完成
搜索、读取、创建、更新、删除页面,列出空间,以及校验 Confluence 存储格式
HTML。零第三方依赖,需要 Python 3.8+,Linux / macOS / Windows 通用。

---

## 安装 Skill

让 agent 自己 clone 并安装到 skills 目录,例如:

> 把这个 skill 装上:https://github.com/yangjunjie0320/confluence-skill

Claude 会把仓库拉下来、放进你的 skills 目录(`~/.agents/skills/confluence` 或
`~/.claude/skills/confluence`)。装完之后,你让它操作 Confluence 时会自动加载。

---

## 获取访问令牌(Personal Access Token)

本工具用 **个人访问令牌(PAT)** 认证,不是用账号密码。获取步骤:

1. 用浏览器登录你的 Confluence。
2. 点右上角头像 -> **Settings(设置)** -> 左侧 **Personal Access Tokens**。
   (不同版本路径可能是 头像 -> Profile -> Personal Access Tokens。)
3. 点 **Create token**,填一个名字(比如 `cli-tool`),按需设置有效期,创建。
4. **立刻复制生成的令牌** —— 对话框关闭后就再也看不到了。
5. 如果找不到这个入口,说明管理员没开放 PAT 功能,需要联系 Confluence 管理员。

安全提醒:令牌等同于你的账号权限。不要写进代码、不要提交到 Git、定期更换、
按最小权限创建。

---

## 配置环境变量

需要两个环境变量:`CONFLUENCE_BASE_URL`(你的服务器地址)和
`CONFLUENCE_BEARER_TOKEN`(上一步的令牌)。

**Linux / macOS(bash / zsh):**

```bash
export CONFLUENCE_BASE_URL="https://confluence.example.com/"
export CONFLUENCE_BEARER_TOKEN="your-personal-access-token"
# 想永久生效,把上面两行加到 ~/.bashrc 或 ~/.zshrc
```

**Windows PowerShell(永久写入用户环境变量):**

```powershell
setx CONFLUENCE_BASE_URL "https://confluence.example.com/"
setx CONFLUENCE_BEARER_TOKEN "your-personal-access-token"
# setx 对“新开的”终端生效,当前窗口需要重开
```

把 `https://confluence.example.com/` 换成你自己的服务器地址,把
`your-personal-access-token` 换成你的令牌。

---

## 验证是否配置成功

在 skill 目录下运行(或直接让 agent 替你跑):

```bash
python scripts/cli.py check-env    # 检查 Python、两个变量、网络连通
python scripts/cli.py verify       # 打印当前登录用户
```

看到自己的用户名就说明成功了。常见报错:

- `401` 令牌无效或过期
- `403` 没有权限
- 连接超时 —— `CONFLUENCE_BASE_URL` 写错,或网络/代理问题

