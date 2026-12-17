# sentinel-minimal · 轻量哨兵

sentinel 的零依赖版本。只干一件事：**扫描飞书妙记新录音，提取待办和金句，存档到本地。** 不通知、不同步第三方。

> 三个版本怎么选：只想手动扫一下存本地用本 skill；要飞书通知用 [sentinel](../sentinel/)；有 Hermes Agent 要全自动静默值守用 [sentinel-hermes](../sentinel-hermes/)。

## 适合谁

- 不想装一堆 skill，只想简单扫描存档
- 不需要飞书通知，自己手动来看结果
- 测试环境或临时使用

## 使用前要准备

| 准备 | 说明 |
|---|---|
| **lark-cli** | 读取妙记。就这一个 |
| 飞书应用凭据 | 配置见 [SETUP.md](./SETUP.md) |

**没有飞书妙记也能用**：直接把文本贴给 AI，说「轻量哨兵处理一下」。

## 和完整版 sentinel 的区别

| 功能 | sentinel | sentinel-minimal（本 skill） |
|---|---|---|
| 扫描妙记 | 有 | 有 |
| 提取待办/金句 | 有 | 有 |
| 飞书通知 | 有（tell-me） | **无** |
| 长录音八节分析 | 有（需额外 skill） | 无，降级为摘要 |
| 流水账处理 | 有（flomo-journal） | 无，按短录音处理 |
| 金句归档 | 有 | 有（存到本地 `output/`） |
| 状态跟踪 | 有（`memory/` 下） | 有（`output/` 下） |
| 依赖 skill | tell-me、flomo-journal 等 | **无** |
| 外部工具 | lark-cli | 仅 lark-cli |

## 怎么用

- 「**轻量哨兵**」「**简单扫描**」→ 扫一次新录音
- 「**轻量哨兵处理一下**」+ 粘贴文本 → 同样规则处理

| 内容类型 | 怎么处理 |
|---|---|
| 短内容（等效 < 5 分钟） | 提取待办、素材、金句 |
| 长内容（等效 ≥ 5 分钟） | 核心摘要 + 待办 + 金句 |

处理完静默结束，结果在 skill 目录下的 `output/`。可在 `rules.md` 改 `WORKSPACE_DIR` 换位置、改 `SENTINEL_NAME` 换名字。

## 已知局限

- 不发任何通知；要通知用 [sentinel](../sentinel/)
- 结果默认写在 skill 目录下的 `output/`，升级 skill 时记得别覆盖

## 文件结构

```
sentinel-minimal/
├── SKILL.md
├── rules.md
├── prompts.md
└── SETUP.md
```

## License

MIT
