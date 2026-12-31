import contextlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import codex_collect as cc


class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.zone = cc.timezone("Asia/Shanghai")
        self.thread = "12345678-1111-1111-1111-123456789012"
        self.t0 = "2025-12-31T18:00:00+00:00"
        self.t1 = "2026-01-01T02:30:00+08:00"
        self.t2 = "2026-01-01T03:00:00+08:00"

    def run_collect(self, device="PC"):
        return cc.collect(self.base, 2026, device, self.zone, cc.instant(self.t2, self.zone))

    def fixture(self, events, where="sessions", thread=None, source="vscode"):
        tid = thread or self.thread
        folder = self.base / where
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / ("rollout-" + tid + ".jsonl")
        all_events = [("session_meta", self.t0, dict(id=tid, source=source)), *events]
        path.write_text(
            "".join(
                json.dumps(dict(type=e, timestamp=t, payload=p)) + "\n" for e, t, p in all_events
            ),
            encoding="utf-8",
        )

    def test_standard_rollout_timestamp_and_agent_exclusion(self):
        events = [
            ("event_msg", self.t0, dict(type="user_message", message="你好")),
            (
                "response_item",
                self.t0,
                dict(type="message", role="user", content=[dict(type="input_text", text="你好")]),
            ),
            (
                "response_item",
                self.t1,
                dict(
                    type="message",
                    role="assistant",
                    phase="commentary",
                    content=[dict(type="output_text", text="waiting")],
                ),
            ),
            (
                "response_item",
                self.t1,
                dict(
                    type="message",
                    role="assistant",
                    phase="final_answer",
                    content=[dict(type="output_text", text="hello")],
                ),
            ),
            ("event_msg", self.t2, dict(type="user_message", message="too late")),
        ]
        self.fixture(events)
        self.fixture(events, "archived_sessions")
        self.fixture(
            events, thread="12345678-2222-2222-2222-123456789012", source=dict(subagent={})
        )
        rows, count = self.run_collect()
        self.assertEqual([r["text"] for r in rows], ["你好", "hello"])
        self.assertEqual(rows[0]["time"], "2026-01-01T02:00:00+08:00")
        self.assertEqual(count["duplicates"], 2)
        self.assertEqual(count["agent_files"], 1)
        self.assertEqual([r["id"] for r in rows], [r["id"] for r in self.run_collect("Mac")[0]])

    def test_sqlite_projection_and_raw_fallback(self):
        self.fixture(
            [("event_msg", self.t0, dict(type="user_message", message="ignore synthetic copy"))]
        )
        db = self.base / "thread_history_1.sqlite"
        with contextlib.closing(sqlite3.connect(db)) as c:
            c.execute(
                "CREATE TABLE thread_items (thread_id TEXT, created_at_ms INTEGER, item_type TEXT, item_json TEXT)"
            )
            msg = dict(
                content=[
                    dict(
                        type="text",
                        text="# Context from my IDE setup:\n## My request for Codex:\n测试",
                    )
                ]
            )
            ts = int(cc.instant(self.t0, self.zone).timestamp() * 1000)
            c.executemany(
                "INSERT INTO thread_items VALUES(?,?,?,?)",
                [
                    (self.thread, ts, "userMessage", json.dumps(msg)),
                    ("excluded", ts, "userMessage", json.dumps(msg)),
                    ("robot", ts, "userMessage", json.dumps(msg)),
                    (self.thread, ts, "commandExecution", "{invalid}"),
                    (
                        self.thread,
                        ts,
                        "agentMessage",
                        json.dumps(dict(text="foo", phase="commentary")),
                    ),
                    (
                        self.thread,
                        ts,
                        "agentMessage",
                        json.dumps(dict(text="bar", phase="final_answer")),
                    ),
                ],
            )
            c.commit()
        with contextlib.closing(sqlite3.connect(self.base / "state_5.sqlite")) as c:
            c.execute("CREATE TABLE threads(id TEXT, source TEXT, originator TEXT)")
            c.execute("INSERT INTO threads VALUES ('excluded','subagent',NULL)")
            c.execute("INSERT INTO threads VALUES ('robot','vscode','realworld_studio')")
            c.execute("INSERT INTO threads VALUES (?, 'vscode', 'ohmygame_new')", (self.thread,))
            c.commit()
        before = db.read_bytes()
        self.fixture(
            [("event_msg", self.t1, dict(type="user_message", message="extra"))],
            thread="12345678-3333-3333-3333-123456789012",
        )
        rows, count = self.run_collect()
        self.assertEqual(count["conversations"], 2)
        self.assertEqual(count["automated_client_threads"], 1)
        self.assertEqual(sorted(r["text"] for r in rows), ["bar", "extra", "测试"])
        self.assertEqual(db.read_bytes(), before)

    def test_memory_is_separate(self):
        d = self.base / "memories_v2"
        d.mkdir()
        (d / "memory_summary.md").write_text("user preference", encoding="utf-8")
        rows, stats = self.run_collect()
        self.assertEqual(stats["conversations"], 0)
        self.assertEqual(rows[0]["source"], "codex_memory")
        self.assertEqual(rows[0]["time_kind"], "summary_mtime")
        self.assertEqual(rows[0]["role"], "memory")

    def test_archive_and_invalid_line(self):
        try:
            from compression import zstd
        except ImportError:
            self.skipTest("stdlib Zstandard requires Python 3.14+")
        folder = self.base / "archived_sessions"
        folder.mkdir()
        path = folder / ("rollout-" + self.thread + ".jsonl.zst")
        msg = dict(
            type="event_msg",
            timestamp=self.t0,
            payload=dict(type="user_message", message="归档"),
        )
        with zstd.open(path, "wt", encoding="utf-8") as f:
            f.write(json.dumps(msg) + '\n{"message"')
        rows, counts = self.run_collect()
        self.assertEqual(rows[0]["text"], "归档")
        self.assertEqual(counts["line_error"], 1)

    def test_external_transcript_wrappers(self):
        for marker in (
            "<local-command-stdout>hello</local-command-stdout>",
            "<command-name>/set</command-name><command-args>en</command-args>",
            "<task-notification>job done</task-notification>",
            "<heartbeat>active</heartbeat>",
            "[Request interrupted by user for tool use]",
            "[external unsupported block: image]",
            "<EXTERNAL data>attachment</EXTERNAL>",
        ):
            self.assertEqual(cc.clean(marker, "user"), "")
            self.assertEqual(cc.clean(marker + "\nHuman request", "user"), "Human request")
        self.assertEqual(
            cc.clean("This session is being continued from a previous conversation..", "user"), ""
        )
        for kind in ("guardian_review", "onboarding_checklist", "automation"):
            self.assertTrue(cc.skip_source(kind))
        self.assertFalse(cc.skip_source("vscode"))
        self.assertEqual(
            cc.clean("<analysis>placeholder</analysis>visible", "assistant"), "visible"
        )
        self.assertEqual(cc.clean("<analysis>unfinished", "assistant"), "")
        self.assertEqual(cc.clean("No response requested.", "assistant"), "")
        self.assertEqual(cc.clean("<heartbeat interval='5'>active", "assistant"), "")
        self.assertEqual(cc.clean("<EXTERNAL note>attachment", "assistant"), "")
        self.assertEqual(
            cc.clean("# Files pasted by the user:\nfile\n## My request:\nhello", "user"), "hello"
        )

    def test_exclude_injections_redact(self):
        self.assertEqual(
            cc.clean("<environment_context>cwd</environment_context>\ntext", "user"), "text"
        )
        self.assertEqual(
            cc.clean("# Files mentioned by the user:\nfile\n## My request:\ntest", "user"), "test"
        )
        self.assertEqual(cc.clean("<send_user_message_question_reply>[]", "user"), "")
        self.assertEqual(cc.clean("<skill>skill</skill>", "user"), "")
        self.assertEqual(cc.clean("密钥：wrong", "user"), "[redacted]")
        self.assertEqual(cc.clean("MY_API_KEY=fakevalue", "user"), "[redacted]")


if __name__ == "__main__":
    unittest.main()
