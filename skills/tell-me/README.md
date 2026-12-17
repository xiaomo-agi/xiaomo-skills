# tell-me · 飞书群通知脚本

一行命令往飞书群发一张卡片。给其他 skill 当通知出口用（比如 [sentinel](../sentinel/)）。

## 用法

```bash
node send.js "标题" "内容" [颜色] [自定义时间]
```

| 参数 | 说明 |
|---|---|
| 标题 | 卡片标题 |
| 内容 | 卡片正文，支持 lark_md；`\n` `\t` 会被还原成换行和制表符 |
| 颜色（可选） | `blue`（默认）/ `green` / `orange` / `red` |
| 自定义时间（可选） | 卡片底部的时间行，不传用当前时间 |

## 使用前要准备

1. **Node.js 18+**（用了内置 `fetch`）
2. 在目标飞书群的「群设置 → 群机器人」里添加一个**自定义机器人**，拿到它的 **Webhook 地址**
3. 在 `send.js` **同目录**建 `config.json`：

```json
{
  "webhook": "https://open.feishu.cn/open-apis/bot/v2/hook/你的webhook地址"
}
```

> **仓库里不带 `config.json`**，要自己建。`send.js` 只读 `webhook` 这一个字段。
> 不要把 `config.json` 提交进 git。

## 已知局限

- 只有这一种配置方式：读同目录的 `config.json`。不支持环境变量
- Webhook 是群级凭据，拿到的人都能往这个群发消息——别外传
- 发送成功打印 `✅ 发送成功`；失败时退出码非 0，原因见终端输出
- 没有 `config.json` 时报「无法读取配置文件」，`webhook` 未填时报「飞书 webhook 未配置」

## License

MIT
