import contextlib
from decimal import Decimal as D
import io
import json
import os
import unittest
from unittest.mock import Mock, patch

import monitor

ADDRESS = "0x" + "1"*40
ARGS = ["--chain", "ethereum", "--address", ADDRESS]


class Monitor(unittest.TestCase):
    def test_demo(self):
        output = io.StringIO()
        transport = Mock()
        with contextlib.redirect_stdout(output):
            self.assertEqual(monitor.main(["--demo"], transport), 0)
        transport.assert_not_called()
        messages = [json.loads(line.split(": ", 1)[1]) for line in output.getvalue().splitlines()
                    if line.startswith("Telegram payload:")]
        self.assertEqual([p["parse_mode"] for p in messages], ["HTML", "HTML"])
        self.assertIn("Solana", messages[0]["text"])
        self.assertIn("Ethereum", messages[1]["text"])

    def test_message(self):
        text = monitor.build_message("base", 'Demo"<&1234', D(2), D("1.5"), "A&B")
        for marker in ("⚠️", "-0.5 A&amp;B", "2 → 1.5", "UTC", "basescan.org", "&quot;&lt;&amp;"):
            self.assertIn(marker, text)

    def test_rpc(self):
        for chain, address, method, params, result, expected in [
            ("solana", "Demo"+"1"*39, "getBalance", [], {"value": 1234567890}, "1.23456789"),
            ("base", ADDRESS, "eth_getBalance", ["latest"], hex(10**18+1), "1.000000000000000001"),
        ]:
            transport = Mock(return_value={"result": result})
            self.assertEqual(monitor.fetch_balance(transport, chain, address, "url"), D(expected))
            transport.assert_called_once_with("url", {"jsonrpc": "2.0", "method": method,
                                                      "id": 1, "params": [address]+params})

    def test_threshold(self):
        for before, after, expected in [(None, "1", False), (D(1), "1.099", False),
                                        (D(1), "1.1", True), (D(1), "0.9", True)]:
            self.assertEqual(monitor.should_alert(before, D(after), D(".1")), expected)
        self.assertFalse(monitor.should_alert(D(1), D(1), D(0)))

    def test_bad_arguments(self):
        for flag, value in [("--address", "bad"), ("--threshold", "NaN"), ("--interval", "0")]:
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors), self.assertRaises(SystemExit) as caught:
                monitor.main(ARGS + [flag, value, "--once"], Mock())
            self.assertEqual(caught.exception.code, 2)
            self.assertIn(flag[2:], errors.getvalue().split("error:")[-1])

    @patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": "demo", "TELEGRAM_CHAT_ID": "demo"}, clear=True)
    def test_recovery_and_delivery(self):
        rpc = lambda n: {"result": hex(n*10**16)}
        transport = Mock(side_effect=[rpc(100), OSError(), {}, {"error": {}}, rpc(105),
                                      rpc(111), rpc(101), {"ok": True}, KeyboardInterrupt()])
        with patch("monitor.time.sleep") as sleep, contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()), self.assertRaises(KeyboardInterrupt):
            monitor.main(ARGS, transport)
        sleep.assert_any_call(2)
        sends = [call.args[1] for call in transport.call_args_list if "sendMessage" in call.args[0]]
        self.assertEqual(len(sends), 1)
        self.assertIn("1.11 → 1.01", sends[0]["text"])
