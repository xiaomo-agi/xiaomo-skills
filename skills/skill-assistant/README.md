# skill-assistant · xiaomo-skills 答疑助手

装了这个 skill 的 AI，能回答关于 [xiaomo-skills](https://github.com/xiaomo-agi/xiaomo-skills) 仓库里各个 skill 的问题：是干嘛的、怎么装、怎么用、常见坑。

**它不说话，你问了才答。** 答案只来自文档，文档没写的它会直说「文档没提到」。

## 适合谁

- 装了几个 xiaomo-skills 的 skill，不想翻 README，直接问
- 拿不准哪个 skill 对应自己的问题

## 使用前要准备

- 把本目录放进 `.claude/skills/skill-assistant/`（或你的 AI 工具对应的 skills 目录）
- **被问到的 skill 也要装在 `~/.claude/skills/` 下**——它是去读那些 skill 的 `SKILL.md` 来回答的，没装就读不到

## 怎么用

对 AI 说：

- `/skill-assistant`
- 「这个 skill 怎么用」
- 「sentinel 是干嘛的」
- 「怎么安装」

## 它怎么工作

1. **定位**：你提到具体 skill 名 → 直接读那个 skill 的 `SKILL.md`；问题比较泛 → 在 `~/.claude/skills/` 下搜关键词；不知道是哪个 → 列出 skill 让你选
2. **读文档**：该 skill 的 `SKILL.md`、`README.md`、`scripts/` 入口文件、仓库根 `README.md`
3. **回答**：一句话功能 → 怎么用 → 怎么装 → 常见问题；给不出就说「文档没提到这点，建议去 GitHub 提 issue」
4. 每次答完补一句：还有问题直接问，或去仓库看源码

## 已知局限

- **路径写死了 `~/.claude/skills/`**。用 Hermes 等其他工具、skill 装在别处的，定位那一步会找不到——需要改 `SKILL.md` 里的路径
- 不夸 skill 多厉害，不猜文档没写的使用场景，不推销
- 涉及购买 / 付费的问题，只读 README 里明确写的部分

## 文件结构

```
skill-assistant/
├── SKILL.md
└── README.md
```

## 源码

https://github.com/xiaomo-agi/xiaomo-skills
