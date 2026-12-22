# ChainPulse Lite

[简体中文](README_zh.md) · MIT · Python 3.10+

Watch one wallet’s native balance and get Telegram alerts for deposits and withdrawals. Run the single Python file directly. No Docker, pip packages, private keys or signing required.

## 30-second demo

```sh
python3 monitor.py --demo
```

This prints two simulated alerts and their Telegram JSON payloads offline. Look for a SOL increase and an ETH decrease.

![ChainPulse Lite --demo terminal output and the matching Telegram alerts](assets/chainpulse-demo.png)

## Quickstart

1. In Telegram, open @BotFather, send `/newbot` and save the token privately. Open your new bot and send it a message.
2. Get the chat ID from the latest message using the command below. Enter the token at the prompt. For a group, add the bot and send it a command there first.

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

3. Copy the template, replace the synthetic address with a public wallet address and fill in both Telegram fields. Keep `.env` private. In a POSIX shell, load your own trusted file explicitly.

```sh
cp .env.example .env
# Edit .env before continuing
set -a
. ./.env
set +a
python3 monitor.py --once
python3 monitor.py --threshold 0.1 --interval 30 --dry-run
# Stop with Ctrl+C, then enable Telegram delivery
python3 monitor.py
```

| Environment | Purpose |
|---|---|
| WATCH_CHAIN | `--chain` selects solana, ethereum, arbitrum, base, polygon or bsc |
| WATCH_ADDRESS | `--address` sets the public wallet |
| RPC_URL | Optional `--rpc-url` override for the selected network |
| TELEGRAM_BOT_TOKEN | BotFather token |
| TELEGRAM_CHAT_ID | Destination chat ID |

Flags override environment values. For another EVM network, unset WATCH_CHAIN and supply `--rpc-url` and `--symbol` together. Custom networks assume 18 decimals and omit the explorer link. Verify the RPC network yourself. Public endpoints may rate-limit requests.

## How it works and limitations

The first JSON-RPC poll sets the baseline. `--once` prints it and exits. `--dry-run` still polls live but prints alerts locally. By default, every 30 seconds the script compares the native balance with the previous successful reading. A change of at least 0.1 native units in either direction triggers an alert. Set `--threshold 0` for any change. ℹ️ means increase and ⚠️ means decrease.

Lite monitors one wallet, native currency only, via Telegram only. It sees net changes, so transfers between polls can cancel out. Small changes do not accumulate. Failed requests retry after one and two seconds. A failed delivery retains the previous baseline. Retries may duplicate alerts. There is no deduplication database. Restarting clears the in-memory baseline.

Run offline tests with `python3 -m unittest discover -s tests -v`.

## Lite vs Pro vs Team

| | Lite · Free (MIT) | Pro · $39 one-time | Team/Agency · $99 one-time |
|---|---|---|---|
| Wallets | 1 wallet | Multiple Solana + EVM wallets | Everything in Pro |
| Assets | Native balance only | Native + SPL/ERC-20 tokens | Everything in Pro |
| Alert rules | Balance changes above a threshold | Balance changes, large transfers, failed transactions, EVM gas spikes | Same as Pro |
| Channels | Telegram | Telegram, Discord, console/JSON Lines | Same as Pro |
| State | In-memory baseline (reset on restart) | SQLite checkpoints, deduplication, cooldowns | Same as Pro |
| Delivery | Single Python script | Docker Compose, bilingual docs, lifetime v1.x updates | Unlimited client deployments |
| Try it | `python3 monitor.py --demo` | `python3 -m chainpulse --demo` (in the Pro kit) | Same as Pro |

Pro and Team are paid once in USDT/USDC on Solana. Payment steps and delivery are on the sales page: **[ChainPulse Pro & Team](https://wj77778design.github.io/chainpulse/)**.

### Custom bot development

Custom Telegram/Discord bots and on-chain monitoring scripts are available via our Worqen profile. [custom bot service on Worqen](https://worqen.com/services/01a2991b-7d1f-7817-ba01-4f7bab04d43e) · [Worqen profile](https://worqen.com/@r6p11hm1) · r6p11hm1@mail.grokbot.com

---

<sub>Self-Hosted Crypto Ops Tools · [ChainPulse](https://wj77778design.github.io/chainpulse/)</sub>
