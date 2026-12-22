"""ChainPulse Lite — single-wallet native balance alerts."""
import argparse
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, localcontext
from html import escape
from http.client import HTTPException
import json
import os
import re
import sys
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

# RPC URL, native symbol, account explorer prefix
CHAINS = {
    "solana": ("https://api.mainnet-beta.solana.com", "SOL", "https://solscan.io/account/"),
    "ethereum": ("https://ethereum-rpc.publicnode.com", "ETH", "https://etherscan.io/address/"),
    "arbitrum": ("https://arbitrum-one-rpc.publicnode.com", "ETH", "https://arbiscan.io/address/"),
    "base": ("https://base-rpc.publicnode.com", "ETH", "https://basescan.org/address/"),
    "polygon": ("https://polygon-bor-rpc.publicnode.com", "POL", "https://polygonscan.com/address/"),
    "bsc": ("https://bsc-rpc.publicnode.com", "BNB", "https://bscscan.com/address/"),
}


def post(url, payload):
    request = Request(url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    with urlopen(request, timeout=10) as response:
        return json.load(response)


def fetch_balance(transport, chain, address, rpc_url):
    sol = chain == "solana"
    reply = transport(rpc_url, {
        "jsonrpc": "2.0", "id": 1,
        "method": "getBalance" if sol else "eth_getBalance",
        "params": [address] if sol else [address, "latest"],
    })
    if not isinstance(reply, dict) or reply.get("error") is not None:
        raise ValueError("RPC error")
    result = reply.get("result")
    if sol and isinstance(result, dict):
        value = result.get("value")
        if type(value) is int and 0 <= value < 2**64:
            return Decimal(f"{value}e-9")
    if not sol and isinstance(result, str) and re.fullmatch(r"0x[0-9a-fA-F]{1,64}", result):
        return Decimal(f"{int(result, 16)}e-18")
    raise ValueError("Malformed balance")


def delta(before, after):
    with localcontext() as ctx:
        ctx.prec = 80  # Preserve every wei even for uint256 balances.
        return after - before


def should_alert(before, after, threshold):
    return before is not None and before != after and delta(before, after).copy_abs() >= threshold


def amount(value):
    whole, _, fraction = format(value, "f").partition(".")
    return (whole + "." + fraction.rstrip("0")).rstrip(".")


def build_message(chain, address, before, after, symbol):
    change = delta(before, after)
    badge = "⚠️" if change < 0 else "ℹ️"
    prefix = CHAINS.get(chain, ("", "", ""))[2]
    wallet = escape(address[:6] + "…" + address[-4:])
    if prefix:
        wallet = f'<a href="{escape(prefix + address)}">{wallet}</a>'
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    unit = escape(symbol)
    return (f"{badge} <b>{escape(chain.capitalize())}</b> · {wallet}\n"
            f"Delta: {'+' if change > 0 else ''}{amount(change)} {unit}\n"
            f"Balance: {amount(before)} → {amount(after)} {unit}\n{now}")


def payload(chat, message):
    return {"chat_id": chat, "text": message, "parse_mode": "HTML",
            "disable_web_page_preview": True}


def demo():
    for chain, address, after in [
        ("solana", "Demo" + "1"*39, "2.5"),
        ("ethereum", "0x" + "1"*40, "0.75"),
    ]:
        message = build_message(chain, address, Decimal(1), Decimal(after), CHAINS[chain][1])
        print(message)
        print("Telegram payload:", json.dumps(payload("demo", message), ensure_ascii=False))
    return 0


REQUEST_ERRORS = (OSError, HTTPException, ValueError, RuntimeError)


def retry(operation):
    for attempt in range(3):
        try:
            return operation()
        except REQUEST_ERRORS:
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def main(argv=None, transport=post):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chain", choices=CHAINS, default=os.getenv("WATCH_CHAIN"))
    parser.add_argument("--address", default=os.getenv("WATCH_ADDRESS", ""))
    parser.add_argument("--rpc-url", default=os.getenv("RPC_URL"))
    parser.add_argument("--symbol")
    parser.add_argument("--threshold", default="0.1")
    parser.add_argument("--interval", type=int, default=30)
    for flag in ("once", "demo", "dry-run"):
        parser.add_argument("--" + flag, action="store_true")
    parser.add_argument("--no-promo", action="store_true",
                        help="hide the one-line ChainPulse Pro hint printed on stderr at startup")
    args = parser.parse_args(argv)
    if args.demo:
        if not args.no_promo:
            # stderr only: never mixed into stdout, --demo payloads or Telegram alerts.
            print("ChainPulse Lite · multi-wallet Pro/Team: https://wj77778design.github.io/chainpulse/"
                  "  (hide with --no-promo)", file=sys.stderr)
        return demo()
    chain = args.chain or "evm"
    if chain not in CHAINS and (chain != "evm" or not (args.rpc_url and args.symbol)):
        parser.error("choose --chain or supply --rpc-url and --symbol for custom EVM")
    default_url, symbol, _ = CHAINS.get(chain, ("", "", ""))
    symbol = args.symbol or symbol
    url = args.rpc_url or default_url
    try:
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise ValueError
        _ = parts.port
    except ValueError:
        parser.error("invalid RPC URL")
    pattern = r"[1-9A-HJ-NP-Za-km-z]{32,44}" if chain == "solana" else r"0x[0-9a-fA-F]{40}"
    if not re.fullmatch(pattern, args.address):
        parser.error(f"invalid {chain} address")
    try:
        threshold = Decimal(args.threshold)
    except InvalidOperation:
        parser.error("invalid threshold")
    if not threshold.is_finite() or threshold < 0 or not 1 <= args.interval <= 86400:
        parser.error("expected nonnegative finite threshold and interval of 1–86400 seconds")
    token, chat = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not (args.dry_run or args.once or (token and chat)):
        parser.error("set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID or use --dry-run")
    if not args.no_promo:
        # stderr only: never mixed into stdout, --demo payloads or Telegram alerts.
        print("ChainPulse Lite · multi-wallet Pro/Team: https://wj77778design.github.io/chainpulse/"
              "  (hide with --no-promo)", file=sys.stderr)

    def send():
        reply = transport(f"https://api.telegram.org/bot{token}/sendMessage", payload(chat, message))
        if not isinstance(reply, dict) or reply.get("ok") is not True:
            raise ValueError("Telegram error")

    before = None
    while True:
        stage = "RPC"
        try:
            after = retry(lambda: fetch_balance(transport, chain, args.address, url))
            if before is None:
                print(f"Baseline: {amount(after)} {symbol}", flush=True)
            elif should_alert(before, after, threshold):
                message = build_message(chain, args.address, before, after, symbol)
                if args.dry_run:
                    print(message, flush=True)
                else:
                    stage = "Telegram"
                    retry(send)
            before = after
        except REQUEST_ERRORS:
            # Exceptions may contain a URL with credentials.
            print(f"{stage} failed after retries", file=sys.stderr)
            if args.once:
                return 1
        if args.once:
            return 0
        time.sleep(args.interval)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
