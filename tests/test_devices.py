import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import devices


class DevicesTest(unittest.TestCase):
    def test_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            config = Path(temp) / "config"
            self.assertEqual(devices.inventory(config), [])
            config.write_text(
                """Host * !skip
HOST laptop work-pc # ignored
 HostName test.net
User example
Host=home
Host laptop
""",
                encoding="utf-8",
            )
            self.assertEqual(devices.inventory(config), ["laptop", "work-pc", "home"])

    def test_alias_restrictions(self):
        for bad in ["-oProxyCommand=evil", "a;false", "bad\nname", "a@x", "abc /"]:
            with self.assertRaises(ValueError):
                devices.ssh_command(bad, "python")
        with self.assertRaises(ValueError):
            devices.ssh_command("laptop", "python; echo")
        c = devices.ssh_command("my-windows", "python")
        self.assertIn("BatchMode=yes", c)
        self.assertIn("StrictHostKeyChecking=yes", c)
        self.assertIn("ForwardAgent=no", c)
        self.assertEqual(c[-1], "python -I -B -")

    def test_reject_non_rollout_paths(self):
        for rel in (
            "../auth.json",
            "sessions/../rollout-2026.jsonl.zst",
            "memories/rollout-2026.jsonl.zst",
            "sessions/a.zst",
        ):
            with self.assertRaises(ValueError):
                devices.recovery_code([rel])

    def test_zstd_recovery(self):
        try:
            from compression import zstd
        except ImportError:
            self.skipTest("Needs Python 3.14 zstd")
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "profile"
            rel = "sessions/2026/01/11/rollout-2026-01-11T01-00-00-fade.jsonl.zst"
            f = source / rel
            f.parent.mkdir(parents=True)
            with zstd.open(f, "wb") as out:
                out.write(b'{"type":"session_meta","payload":{"id":"id","source":"cli"}}\n')
                out.write(
                    b'{"type":"event_msg","timestamp":"2026-01-11T12:45:00Z","payload":{"type":"user_message","message":"hello"}}\n'
                )
            with patch.dict(os.environ, {"CODEX_HOME": str(source)}):
                target = Path(temp) / "recovered.jsonl"
                devices.recover(
                    [sys.executable, "-I", "-B", "-"],
                    [rel],
                    ["--year", "2026", "--device", "PC", "--out", "-"],
                    target,
                    30,
                )
                self.assertEqual(json.loads(target.read_bytes())["text"], "hello")
                self.assertEqual(set(os.listdir(temp)), {"profile", "recovered.jsonl"})

    def test_stdin_and_mounted_consistency(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp) / "profile"
            sessions = home / "archived_sessions"
            sessions.mkdir(parents=True)
            rows = [
                {"type": "session_meta", "payload": {"id": "example", "source": "cli"}},
                {
                    "timestamp": "2026-02-05T18:00:00Z",
                    "type": "event_msg",
                    "payload": {"type": "user_message", "message": "你好，世界"},
                },
                {
                    "timestamp": "2026-12-31T18:00:00Z",
                    "type": "event_msg",
                    "payload": {"type": "user_message", "message": "next year"},
                },
            ]
            (sessions / "demo.jsonl").write_text(
                "".join(json.dumps(d) + "\n" for d in rows), encoding="utf-8"
            )
            argv = ["--year", "2026", "--device", '设备 "A"']
            p = subprocess.run(
                [sys.executable, "-I", "-B", "-"],
                input=devices.payload([*argv, "--home", str(home), "--out", "-"]),
                capture_output=True,
                check=True,
            )
            target = Path(temp) / "private.jsonl"
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPTS / "devices.py"),
                    *argv,
                    "--mounted-home",
                    str(home),
                    "--out",
                    str(target),
                ],
                capture_output=True,
                check=True,
            )
            self.assertEqual(target.read_bytes(), p.stdout)
            self.assertEqual(json.loads(p.stdout)["text"], "你好，世界")
            self.assertEqual(devices.verify(target, argv[-1]), {"user": 1})
            with self.assertRaises(ValueError):
                devices.verify(target, "wrong-label")
            if os.name == "posix":
                self.assertEqual(target.stat().st_mode & 0o077, 0)
            p = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPTS / "devices.py"),
                    *argv,
                    "--mounted-home",
                    str(home),
                    "--year",
                    "2024",
                    "--out",
                    str(target),
                ],
                capture_output=True,
            )
            self.assertNotEqual(p.returncode, 0)
            self.assertEqual(json.loads(target.read_bytes())["text"], "你好，世界")


if __name__ == "__main__":
    unittest.main()
