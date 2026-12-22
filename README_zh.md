# ChainPulse Lite

[English](README.md) · MIT · Python 3.10+

监控一个钱包的原生币余额，余额增加或减少时通过 Telegram 提醒。直接运行单个 Python 文件即可，无需 Docker、第三方依赖、私钥或签名。

## 30 秒离线演示

```sh
python3 monitor.py --demo
```

命令会打印两条模拟提醒及对应的 Telegram JSON 请求体，分别展示 SOL 余额增加和 ETH 余额减少。全程不联网。

![ChainPulse Lite --demo 终端输出及对应的 Telegram 提醒](assets/chainpulse-demo.png)

## 快速开始

1. 在 Telegram 中向 @BotFather 发送 `/newbot`，妥善保存令牌。打开新机器人的对话窗口，给它发一条消息。
2. 运行以下命令，按提示输入令牌，从最近的消息中找到目标聊天 ID。如需群聊提醒，先把机器人加入群并在群内向它发送一条命令。

```sh
python3 - <<'PY'
import getpass, json, urllib.request
token = getpass.getpass("Bot token: ")
with urllib.request.urlopen("https://api.telegram.org/bot" + token + "/getUpdates") as r:
    for update in json.load(r)["result"]:
        if "message" in update:
            print(update["message"]["chat"]["id"])
PY
```

3. 复制模板，把模拟地址换成要监控的公开钱包地址，填写两个 Telegram 字段。请勿分享 `.env`。程序不会自动加载该文件，请在 POSIX shell 中手动加载自己确认过的文件。

```sh
cp .env.example .env
# 编辑 .env 后再继续
set -a
. ./.env
set +a
python3 monitor.py --once
python3 monitor.py --threshold 0.1 --interval 30 --dry-run
# 按 Ctrl+C 停止试运行，再启动 Telegram 提醒
python3 monitor.py
```

| 环境变量 | 用途 |
|---|---|
| WATCH_CHAIN | 用 `--chain` 选择 solana、ethereum、arbitrum、base、polygon 或 bsc |
| WATCH_ADDRESS | 用 `--address` 指定公开钱包地址 |
| RPC_URL | 可用 `--rpc-url` 覆盖所选网络的默认节点 |
| TELEGRAM_BOT_TOKEN | BotFather 提供的令牌 |
| TELEGRAM_CHAT_ID | 接收提醒的聊天 ID |

命令行参数优先。监控其他 EVM 网络时，请取消设置 WATCH_CHAIN，同时提供 `--rpc-url` 和 `--symbol`。自定义网络按 18 位小数处理，不显示区块浏览器链接。请自行核对节点所属网络。公共节点可能限流。

## 工作原理与限制

首次通过 JSON-RPC 查询时建立余额基准。`--once` 打印基准后退出。`--dry-run` 仍会联网查询，但只在本地打印提醒。默认每 30 秒与上一次成功查询的余额比较，增减达到 0.1 个原生币即提醒。设置 `--threshold 0` 可捕获任何余额变化。ℹ️ 表示增加，⚠️ 表示减少。

Lite 仅监控一个钱包的原生币，仅支持 Telegram。两次查询之间的转入和转出可能相互抵消，低于阈值的变化不会累积。请求失败后分别等待 1 秒和 2 秒重试。发送失败时保留原基准，重试可能导致重复提醒。没有去重数据库，重启后内存中的基准会重置。

离线测试命令为 `python3 -m unittest discover -s tests -v`。

## Lite vs Pro vs Team

| | Lite 免费版（MIT） | Pro · $39 一次性 | Team/Agency · $99 一次性 |
|---|---|---|---|
| 钱包 | 1 个钱包 | Solana + EVM 多钱包 | 包含 Pro 全部功能 |
| 资产 | 仅原生币余额 | 原生币及 SPL/ERC-20 代币 | 包含 Pro 全部功能 |
| 提醒规则 | 超过阈值的余额变化 | 余额变化、大额转账、交易失败、EVM Gas 飙升 | 同 Pro |
| 提醒渠道 | Telegram | Telegram、Discord、终端/JSON Lines | 同 Pro |
| 状态保存 | 内存基准（重启后重置） | SQLite 检查点、去重、冷却 | 同 Pro |
| 交付 | 单个 Python 脚本 | Docker Compose、中英双语文档、终身享受 v1.x 更新 | 可为客户无限次部署 |
| 试用 | `python3 monitor.py --demo` | `python3 -m chainpulse --demo`（Pro 工具包内） | 同 Pro |

Pro 与 Team 均为一次性付费，使用 Solana 链上的 USDT/USDC 支付。付款步骤与交付方式见销售页：**[ChainPulse Pro & Team](https://wj77778design.github.io/chainpulse/)**。

### 定制机器人开发

可通过我们的 Worqen 主页定制 Telegram/Discord 机器人和链上监控脚本。[Worqen 定制机器人服务](https://worqen.com/services/01a2991b-7d1f-7817-ba01-4f7bab04d43e) · [Worqen 主页](https://worqen.com/@r6p11hm1) · r6p11hm1@mail.grokbot.com

---

<sub>自托管加密运营工具 · [ChainPulse](https://wj77778design.github.io/chainpulse/)</sub>
