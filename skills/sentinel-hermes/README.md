# sentinel-hermes · 妙记哨兵（Hermes Agent 版）

把飞书妙记变成**可检索的本地档案库**，而不是一堆躺在云端的录音。

```
扫描 → 两道去重 → 拉逐字稿 → 提炼 → fact_check → 归档 + TODO 账本 → 更新状态
```

装好后让它在后台定时值守：有新录音就自动归档，没有就不吵你。**静默、只读飞书、逐字稿不出你的机器。**

> 三个版本怎么选
>
> | 版本 | 适合谁 |
> |---|---|
> | **sentinel-hermes**（本 skill） | 有常驻 Agent（Hermes），要全自动静默值守 + 完整归档 + 机器校验 |
> | [sentinel](../sentinel/) | 要飞书通知，用 Claude Code 的 cron 定时 |
> | [sentinel-minimal](../sentinel-minimal/) | 只想手动扫一下存本地，零依赖 |

---

## 适合谁

- 用飞书妙记记会议、访谈、灵感，但录音一直躺在云端没人整理
- 已经在用 Hermes Agent（或类似常驻 agent），想让它在后台定时值守妙记
- 在意数据边界：逐字稿和归档只落在自己机器上，不外发
- 录音量大，被「搜不全、重复归档、AI 把数字写错」这三件事坑过

**不适合**：不用飞书，或没有常驻 agent 运行环境的人——核心脚本可以手动跑，但「自动扫描」这步就没意义了。

## 使用前要准备

| 准备 | 说明 |
|---|---|
| **lark-cli** | 飞书官方命令行。`npm i -g @larksuite/cli@1.0.101`（本 skill 实测版本 1.0.100，更高版本未测） |
| **飞书自建应用** | 只开三个**只读**权限：`minutes:minutes:readonly`、`drive:drive:readonly`、`docs:document:readonly`。不要给写权限 |
| **python3 ≥ 3.9** | 跑 `scripts/`，纯标准库，无第三方依赖 |
| **`SENTINEL_ARCHIVE` 环境变量** | 指向你自己的归档目录（唯一必配项） |
| **Hermes cron**（可选） | 定时触发 + 零 token 闸门；不配也能手动跑 |

目录要自己先建好：`mkdir -p "$SENTINEL_ARCHIVE/.state"`。哨兵只在既有目录里写，不替你创建归档树（防止写错地方）。

完整步骤见 [SETUP.md](./SETUP.md)。

## 怎么用

装好后对 AI 说一句「**扫妙记**」或「**看看有哪些新录音**」。它会：

1. **按天分段搜索**妙记，按 token 聚合去重
2. **两道去重**：状态文件 `processed` ∪ 档案 frontmatter 的 `minute_token`，任一命中即已处理
3. **拉逐字稿**，多路降级，一条路不通换下一条
4. **提炼**成三句摘要 + 待办 / 内容素材 / 金句；≥ 5 分钟的走八节信息资产
5. **归档前跑 fact_check**：提炼里出现的每个数字（阿拉伯和中文数字都算）必须能在逐字稿里找到，找不到就拦下不登记
6. 写入 `YYYYMMDD_类型_主题.md`，待办汇总到 `TODO.md`

配了 cron 的话每小时自动扫一次。**没有新录音时不唤醒 agent**——靠闸门脚本输出字节不变实现，零 token 消耗。

其他常用说法：

| 你想做什么 | 怎么说 |
|---|---|
| 查有没有漏归档 | 「看看我有哪些妙记还没归档」 |
| 问某条录音说了什么 | 说标题或大概时间，AI 查档案 frontmatter 定位 |
| 怀疑漏扫 | 让 AI 跑 `scripts/wide_scan.py` 宽窗分段复查 |
| 批量整理同主题录音 | AI 会按 `references/batch-unified-review.md` 走 |

## 它解决过的真问题

这些坑都写在 [rules.md](./rules.md) 里，脚本已经绕开：

- **搜索接口在 50 条处硬截断，`has_more=false` 是假的** → 按天分段 + 段内翻页
- **`--owner-ids` 传 open_id 必报 `99992361`**（open_id 是应用维度的）→ 用 `me`
- **`+detail` 一次最多 50 个 token** → 按 ≤40 一批
- **同一稿归档两次** → 两道去重并集
- **「成功取到」≠「有内容可提炼」** → 可能只有一行乱码，如实建档标注「转写不可辨识」，不推测补写
- **AI 把数字写错** → fact_check 拦下。实测抓到过：纪要写「6000–8000」，逐字稿原话是「6 到 8000」

## 已知局限

- **零 token 闸门依赖 Hermes 的「脚本输出变化才唤醒」机制**，其他宿主不一定支持；手动跑脚本不受影响
- **fact_check 是数字级校验，不是语义级**：能拦「原文没这个数」，拦不住「数对了但意思错了」。P0 清零 ≠ 内容全对，人还是要读一遍
- **妙记搜索索引有滞后**，刚录完的几分钟内可能搜不到；录音特别密集的日子建议跑一次 `wide_scan.py` 复查
- **转写质量取决于妙记本身**，遇到不可辨识的转写只会如实标注，不会补写
- **只归档，不通知**。要看结果去归档目录；要飞书通知用 [sentinel](../sentinel/)
- **脚本只按命令行方式调用**（`python3 scripts/xxx.py`）。`scan_minutes.py` 和 `check_minutes_monitor.py` 是直接执行的流水脚本，没有包结构，别在别的 Python 程序里 `import` 它们

## 数据去向

- 对飞书**只读**，不写任何飞书对象、不发消息
- 逐字稿与归档**只落在 `SENTINEL_ARCHIVE`**，不外发
- 删除一律走回收站（`trash`），不用 `rm`

## 文件结构

```
sentinel-hermes/
├── SKILL.md                  # 主入口 + 三版本对比
├── SETUP.md                  # 安装配置（含 cron 卸载方式）
├── rules.md                  # 实战坑位
├── prompts.md                # 执行流程模板
├── references/batch-unified-review.md
└── scripts/
    ├── scan_minutes.py             # 扫描未归档新稿
    ├── check_minutes_monitor.py    # 闸门（零 token）
    ├── wide_scan.py                # 宽窗分段复查
    ├── find_unprocessed_minutes.py # 查漏归档
    └── fact_check.py               # 数字核验
```

## License

MIT
