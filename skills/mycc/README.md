# mycc · 在飞书里远程操控你电脑上的 Claude Code

手机飞书发消息 → 本地 Claude Code 干活 → 结果以卡片流式回推到你的飞书会话。

轻量 Node/TypeScript 实现，macOS / Linux / Windows 三平台可跑。**无需公网地址**（WebSocket 长连接）。

> 起源于「cc 小程序」项目（P08），2026-07 正式开源。

## 适合谁

- 人不在电脑前，想用手机让 Claude Code 跑个任务、看结果
- 长任务不想盯着终端，希望有审批卡时才被叫过去
- 有多个飞书机器人 / 多个项目，想各走各的通道互不干扰

**不适合**：

- 没有飞书、或没有官方原版 Claude Code 的人
- 想要一个网页版 Claude Code 的人——网页端已移除，只有飞书通道

## 使用前要准备

| 准备 | 说明 |
|---|---|
| **Claude Code** | **必须是官方原版**，第三方 fork 版本可能不兼容 |
| **Node.js 18+** | 跑后端 |
| **飞书自建应用** | 开通机器人能力与 `im:message` 相关权限，拿到 App ID / App Secret |
| **`trash` 命令**（可选） | 「删除走回收站免审」依赖它。macOS `brew install trash`、Linux `trash-cli`；没有则删除操作改走审批卡 |

## 怎么装

```bash
git clone https://github.com/xiaomo-agi/xiaomo-skills.git
cd xiaomo-skills/skills/mycc/scripts
npm install
cd .. && cp .env.example .env   # 填入你的飞书应用凭证
```

**`.env` 不要提交进 git**（已在 `.gitignore`）。文件用 Unix 换行符——CRLF 会让 secret 带 `\r` 报 invalid param。

## 怎么用

```bash
cd scripts
npx tsx src/index.ts start -d        # 守护启动，脱离终端也不会挂
npx tsx src/index.ts status          # 探测运行/配对状态
npx tsx src/index.ts ps              # 列出后端进程
npx tsx src/index.ts stop            # 优雅停止
npx tsx src/index.ts restart         # stop + start
npx tsx src/index.ts service start   # 注册为系统服务：开机自启 + 崩溃自动重启
npx tsx src/index.ts doctor          # 一键体检：Node / Claude Code / trash / 凭证 / 端口
```

启动后读 `current.json` 拿配对码，在飞书里完成配对，之后直接对话。

**作为 Claude Code Skill 用**：把 `mycc/` 放进 `.claude/skills/mycc/`，对 Claude Code 说「启动 mycc」「检查 mycc 状态」即可。

**改了代码必须重启**：tsx 不热更新，改 `scripts/src/` 后要 `restart`，否则跑的还是旧代码。

## 特性

| | |
|---|---|
| **飞书长连接** | WebSocket 为主（也支持 poll），无需公网回调地址；断网凭证重试自动恢复 |
| **多通道** | `FEISHU{后缀}_*` 环境变量即插即用多条通道，每条 = 一个独立飞书应用 = 一个独立 bot，会话 / 模型 / 配对互相独立 |
| **卡片流式** | 回复流式渲染进飞书卡片；工具调用可折叠，长任务不刷屏 |
| **权限三代** | 红线直接拒（rm -rf / sudo / 强推…）→ 硬闸意图弹飞书审批卡 → 其余放行 + 轮末「执行摘要」卡事后验收 |
| **回收站删除** | 删除类操作走 trash 免审，天然可逆 |
| **多会话隔离** | 不同群 / 话题各自独立会话 |
| **稳定性** | 出站退避重试、消息合并窗口、进程看门狗（launchd / systemd / schtasks 三平台） |
| **富媒体** | post 富文本图文混排、多图聚合、文件收发 |

### 权限三代怎么工作

```
红线（rm -rf / sudo / git push --force / 改密钥…） → 直接拒绝，不弹卡
硬闸意图（push / 删除 / 装卸软件 / 后台服务 / 数据库结构） → 飞书审批卡（说意图不说命令）
其余（node/python/解压/mv/重定向…日常操作） → 放行 + 轮末执行摘要卡
```

任何拿不准的命令保守弹卡。私有备份仓的 push 可以豁免：`scripts/src/permissions/approval.ts` 里 `PRIVATE_PUSH_REMOTES` 填 `owner/repo`。

## 截图

| 流式回复 + 工具调用折叠 | 意图级审批卡 | 原生表格卡 |
|---|---|---|
| ![流式回复+工具调用折叠](docs/images/streaming-folding.jpg) | ![审批卡](docs/images/approval-card.jpg) | ![表格卡](docs/images/context-table.jpg) |

*飞书手机端实拍；敏感信息已打码。*

## 飞书应用配置

1. [飞书开放平台](https://open.feishu.cn) 创建企业自建应用，拿到 App ID / App Secret
2. 开通机器人能力与 `im:message` 相关权限
3. 凭证填入 `.env`
4. 默认通道用 `FEISHU_APP_ID` / `FEISHU_APP_SECRET`

全部环境变量见 [.env.example](.env.example)（含多通道 `FEISHU{A,B,C…}_*`、流式开关、指定工作目录、本地 HTTP API 端口等）。

## 已知局限

- **Claude Code 必须官方原版**。`scripts/scripts/patch-sdk.mjs` 针对特定 SDK 版本的 CLI bug 打补丁（Agent Teams 死锁），SDK / CLI 升级后补丁可能需要更新——遇到异常先看补丁是否命中
- **守护进程的 Linux（systemd）/ Windows（schtasks）路径和非 Apple Silicon 环境待真机验证**；macOS launchd 路径已长期运行
- **`service start` 会注册开机自启的系统服务**。这是可选的——只用 `start -d` 不会注册。卸载：`npx tsx src/index.ts service uninstall`
- 没装 `trash` 的环境，删除操作走审批卡而非回收站
- 测试里少数用例依赖真实网络 / 时序（SSE 心跳、飞书通道、配对限流），无网环境个别失败属预期

## 测试环境记录

| 项目 | 环境 |
|---|---|
| 主开发 / 长驻验证 | macOS 26 (Apple Silicon) · Claude Code 官方版 · @anthropic-ai/claude-agent-sdk 0.2.63 · 2026-11 |
| 模型档位 | Claude（主）+ 经 CC 接入的国产模型（GLM / MiniMax）· 2026-11 |
| 测试规模 | vitest 1086 用例（含 doctor 16 项；1049+ 过，少量网络 / 时序用例无网环境预期失败）· 2026-11 |
| CI | GitHub Actions：Linux / Windows × Node 18/20 矩阵——已配置，待多平台首跑回归 |

> 按社区共识记录测试所用模型与日期，方便对照「效果来自 skill 还是模型」。欢迎提 issue 补充你在其他环境的实测结果。

## 开发

```bash
cd scripts
npm run dev        # tsx 直跑开发模式
npm test           # vitest 全量测试
npm run build      # tsc 编译
```

```
SKILL.md            # Claude Code Skill 定义
scripts/src/
  channels/         # 飞书通道 + 卡片体系
  adapters/         # Claude Agent SDK 会话适配
  permissions/      # 意图级审批
  daemon/           # 三平台守护
  http-server.ts    # 本地 HTTP API + 多通道装配
  tests/            # vitest 测试套件
```

## 致谢

- [lark-coding-agent-bridge](https://github.com/nicofisi/lark-coding-agent-bridge) 的思路启发
- [@anthropic-ai/claude-agent-sdk](https://www.npmjs.com/package/@anthropic-ai/claude-agent-sdk)、[@larksuiteoapi/node-sdk](https://www.npmjs.com/package/@larksuiteoapi/node-sdk)

## License

[MIT](LICENSE)
