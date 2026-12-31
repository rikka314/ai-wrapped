#!/usr/bin/env python3
"""Read user-visible Codex text from an authorized profile. Python 3.9+.
Use private staging only: text is personal data, even after basic redaction.
"""
import argparse
import collections
import contextlib
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import tempfile
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

UTC = dt.timezone.utc
# These known external clients write automated game actions into conversation history.
AUTOMATED_CLIENTS = frozenset({"realworld_studio", "ohmygame"})
UUID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
BLOCKS = re.compile(
    r"<(in-app-browser-context|environment_context|recommended_plugins|skill|"
    r"app-context|oai-mem-citation|permissions instructions|collaboration_mode|"
    r"multi_agent_mode|attachment|ide_context|system-reminder)(?:\s[^>]*)?>.*?</\1>",
    re.S,
)
IMPORT_MARKUP = re.compile(
    r"<(local-command-(?:stdout|stderr|caveat)|command-(?:name|message|args)|"
    r"task-notification|heartbeat|teammate-message|bash-(?:stdout|stderr)|"
    r"external|external-unsupported-block)(?:\s[^>]*)?>.*?</\1>|"
    r"\[(?:Request interrupted by user[^\]\n]*|external unsupported block:[^\]\n]+)\]",
    re.S | re.I,
)
ASSISTANT_INTERNAL = re.compile(
    r"<(?:analysis|thinking|reasoning)(?:\s[^>]*)?>.*?(?:</(?:analysis|thinking|reasoning)>|\Z)",
    re.S | re.I,
)
EXCLUDE = (
    "<EXTERNAL ",
    "This session is being continued from a previous conversation",
    "<local-command-",
    "<command-name>",
    "<task-notification>",
    "<heartbeat>",
    "[Request interrupted by user",
    "[external unsupported block:",
    "# AGENTS.md instructions",
    "<send_user_message_question_reply>",
    "<subagent_notification>",
    "<turn_aborted>",
    "<user_shell_command>",
    "<environment_context>",
    "<instructions>",
    "<system>",
    "<developer>",
    "You are a helpful assistant. You will be presented with a user prompt",
    "You are a newly spawned",
    "Automation: ",
    "<agent_notification>",
)
SECRET = re.compile(
    r"(?i)(?:\b(?:sk-|ghp_|github_pat_|xox[baprs]-)[\w-]{12,}|"
    r"\b[A-Za-z_]*(?:password|api[_-]?key|secret|access[_-]?token|auth[_-]?token)"
    r'\s*["\x27]*\s*[:=]\s*["\x27]*[^\s,;"\x27]{3,}|'
    r"\bbearer\s+[\w._+/-]{10,}=*|"
    r"(?:密码|密钥|口令|私钥|令牌|验证码|api[ _-]?key|token|access[ _-]?key|password)"
    r"\s*(?:是|为|[:：=])\s*[^\s，。、；]{3,}|"
    r"(?<![\w./-])[A-Za-z0-9_+-]{35,}(?![\w./-])|"
    r"-----BEGIN [^-]*PRIVATE KEY-----.*?-----END [^-]*PRIVATE KEY-----)",
    re.S,
)


def timezone(name):
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError:
        if name in ("Asia/Shanghai", "UTC"):
            return dt.timezone(dt.timedelta(hours=8 if name == "Asia/Shanghai" else 0))
        raise


def instant(value, tz):
    if isinstance(value, (int, float)):
        return dt.datetime.fromtimestamp(
            value / 1000 if abs(value) > 1e11 else value, UTC
        ).astimezone(tz)
    d = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    return (d if d.tzinfo else d.replace(tzinfo=tz)).astimezone(tz)


def clean(text, role):
    if not isinstance(text, str):
        return ""
    text = BLOCKS.sub("", text).strip()
    if role == "assistant":
        text = ASSISTANT_INTERNAL.sub("", text).strip()
        if text.lower().startswith(("<heartbeat", "<external ")) or text.lower() in (
            "no response requested.",
            "no response requested",
        ):
            return ""
    if role == "user":
        text = IMPORT_MARKUP.sub("", text).strip()
        if text.startswith(
            (
                "# Context from my IDE setup:",
                "# Files mentioned by the user:",
                "# Files pasted by the user:",
                "# Browser comments:",
                "## My request:",
                "## My request for Codex:",
            )
        ):
            parts = re.split(r"(?m)^## My request(?: for Codex)?:", text, maxsplit=1)
            text = parts[1].strip() if len(parts) > 1 else ""
        text = re.sub(r"\[(\$[\w-]+)\]\([^)]+/SKILL\.md\)", r"\1", text)
        if text.startswith(EXCLUDE):
            return ""
    return SECRET.sub("[redacted]", text)


def skip_source(source):
    s = str(source).lower()
    return s == "exec" or any(
        k in s
        for k in (
            "subagent",
            "automation",
            "backgroundtask",
            "memory_consolidation",
            "guardian_review",
            "onboarding_checklist",
        )
    )


def read_db(path):
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=4)
    db.execute("PRAGMA query_only=ON")
    return contextlib.closing(db)


def state(home, counts):
    excluded = set()
    for file in sorted(home.glob("state_[0-9]*.sqlite"), reverse=True):
        try:
            with read_db(file) as db:
                cols = {r[1] for r in db.execute("PRAGMA table_info(threads)")}
                fields = [
                    x
                    for x in ["source", "thread_source", "agent_path", "agent_role", "originator"]
                    if x in cols
                ]
                if fields:
                    for tid, *src in db.execute("SELECT id," + ",".join(fields) + " FROM threads"):
                        if "originator" in fields and src[-1] in AUTOMATED_CLIENTS:
                            counts["automated_client_threads"] += 1
                            excluded.add(tid)
                            continue
                        if any(
                            skip_source(v) for k, v in zip(fields, src) if k != "originator"
                        ) or (
                            "agent_path" in fields
                            and src[fields.index("agent_path")] not in (None, "", "/root")
                        ):
                            excluded.add(tid)
                    break
        except (sqlite3.Error, OSError):
            counts["state_error"] += 1
    return excluded


def body(parts):
    return "\n".join(
        p["text"]
        for p in parts
        if isinstance(p, dict)
        and p.get("type") in ("text", "input_text", "output_text")
        and isinstance(p.get("text"), str)
    )


def projected(home, excluded, seen_threads, counts, emit):
    for file in sorted(home.glob("thread_history_[0-9]*.sqlite"), reverse=True):
        try:
            with read_db(file) as db:
                sql = """SELECT thread_id,created_at_ms,item_type,item_json
                         FROM thread_items WHERE item_type IN ('userMessage','agentMessage')"""
                for tid, ts, kind, val in db.execute(sql):
                    if tid in excluded:
                        continue
                    try:
                        p = json.loads(val)
                        if kind == "userMessage":
                            msg = body(p.get("content", []))
                            if not msg.strip():
                                counts["empty_or_media"] += 1
                            emit(tid, ts, "user", msg)
                        elif p.get("phase") in (None, "final_answer", "final"):
                            emit(tid, ts, "assistant", p.get("text", ""))
                        seen_threads.add(tid)
                    except (TypeError, ValueError, KeyError, AttributeError):
                        counts["item_error"] += 1
            return
        except (sqlite3.Error, OSError):
            counts["projection_error"] += 1


def open_session(path):
    if path.suffix == ".zst":
        from compression import zstd

        return zstd.open(path, "rb")
    return path.open("rb")


def fallback(path, tid, excluded, counts, emit):
    """Prefer canonical user events when both events and response items exist."""
    candidates, events = [], []
    with open_session(path) as f:
        for raw in f:
            if not any(
                t in raw[:320]
                for t in (b'"session_meta"', b'"message"', b'"user_message"', b'"agent_message"')
            ):
                continue
            try:
                x = json.loads(raw)
                p = x.get("payload") or {}
                typ = p.get("type")
                if x.get("type") == "session_meta":
                    if (
                        skip_source(p.get("source"))
                        or skip_source(p.get("thread_source"))
                        or p.get("originator") in AUTOMATED_CLIENTS
                    ):
                        counts["agent_files"] += 1
                        return
                    tid = tid or p.get("id") or p.get("session_id")
                    if tid in excluded:
                        return
                elif x.get("type") == "event_msg" and typ in ("user_message", "agent_message"):
                    if p.get("phase") in (None, "final_answer", "final"):
                        events.append(
                            (
                                x["timestamp"],
                                "user" if typ == "user_message" else "assistant",
                                p.get("message", ""),
                            )
                        )
                elif x.get("type") == "response_item" and typ == "message":
                    role = p.get("role")
                    if role in ("user", "assistant") and p.get("phase") in (
                        None,
                        "final_answer",
                        "final",
                    ):
                        candidates.append((x["timestamp"], role, body(p.get("content", []))))
            except (TypeError, ValueError, KeyError, AttributeError):
                counts["line_error"] += 1
    if not tid:
        counts["missing_thread_id"] += 1
        return
    for role in ("user", "assistant"):
        primary, secondary = (events, candidates) if role == "user" else (candidates, events)
        for ts, r, text in [row for row in primary if row[1] == role] or [
            row for row in secondary if row[1] == role
        ]:
            emit(tid, ts, r, text)
    counts["fallback_files"] += 1


def summaries(home, counts, emit):
    # A summary is a snapshot, never a dated message or a quantified user trait.
    for folder in ("memories_v2", "memories"):
        path = home / folder / "memory_summary.md"
        try:
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            ts = path.stat().st_mtime
        except (UnicodeError, OSError):
            counts["summary_error"] += 1
            continue
        text = re.sub(r"rollout_summaries/\S+\s*[—-]?\s*", "", text)
        text = re.sub(r";?\s*thread_id=[\w-]+", "", text)
        text = re.sub(r"`(?:[a-zA-Z]:[\\/]|/|~/)[^`\n]+`", "[local path]", text)
        emit(folder, ts, "memory", text)
        counts["summary_files"] += 1


def collect(home, year, device, tz, until=None, missing=None):
    counts = collections.Counter()
    excluded = state(home, counts)
    counts["excluded_threads"] = len(excluded)
    seen_threads = set()
    rows = {}

    def emit(tid, ts, role, text):
        try:
            when = instant(ts, tz)
        except (TypeError, ValueError, OverflowError, AttributeError, OSError):
            counts["bad_time"] += 1
            return
        memory = role == "memory"
        if not memory and (when.year != year or (until and when >= until)):
            return
        text = clean(text, role)
        if not text:
            counts["filtered"] += 1
            return
        source = "codex_memory" if memory else "codex"
        raw = [source, tid, role, when.astimezone(UTC).isoformat() if not memory else "", text]
        mid = hashlib.sha256(json.dumps(raw, ensure_ascii=False).encode()).hexdigest()
        if mid in rows:
            counts["duplicates"] += 1
            return
        rows[mid] = dict(
            source=source,
            device=device,
            conversation=tid,
            id=mid,
            role=role,
            time=when.isoformat(),
            text=text,
        )
        if memory:
            rows[mid]["time_kind"] = "summary_mtime"

    projected(home, excluded, seen_threads, counts, emit)
    counts["projected_threads"] = len(seen_threads)
    for folder in ("sessions", "archived_sessions"):
        for path in (home / folder).rglob("*.jsonl*"):
            if not path.name.endswith((".jsonl", ".jsonl.zst")):
                continue
            ids = UUID.findall(path.name)
            tid = ids[-1] if ids else None
            if tid in excluded or tid in seen_threads:
                continue
            try:
                if not path.is_file():
                    continue
                fallback(path, tid, excluded, counts, emit)
            except ImportError:
                counts["zstd_unavailable"] += 1
                if missing is not None:
                    missing.append(path.relative_to(home).as_posix())
            except (OSError, EOFError, ValueError):
                counts["unreadable_file"] += 1
            except Exception as err:
                if type(err).__name__ != "ZstdError":
                    raise
                counts["zstd_error"] += 1
    summaries(home, counts, emit)
    result = sorted(rows.values(), key=lambda row: (row["time"], row["id"]))
    counts.update(r["role"] for r in result)
    counts["conversations"] = len({r["conversation"] for r in result if r["role"] == "user"})
    return result, dict(counts)


def write_jsonl(rows, output):
    def dump(stream):
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")

    if output == "-":
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
        dump(sys.stdout)
        return
    path = Path(output)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False)
    try:
        with tmp as f:
            dump(f)
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--home", type=Path, default=Path(os.environ.get("CODEX_HOME") or "~/.codex"))
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--device", required=True)
    p.add_argument("--tz", default="Asia/Shanghai")
    p.add_argument(
        "--until", help="ISO time, exclusive. Does not filter memory snapshot timestamps."
    )
    p.add_argument(
        "--missing",
        action="store_true",
        help="List unavailable compressed session paths in stderr metadata",
    )
    p.add_argument("--out", required=True, help="Private JSONL file, or - to stream")
    args = p.parse_args()
    root = args.home.expanduser()
    if not root.is_dir():
        p.error("Unknown Codex profile")
    if args.out != "-" and Path(args.out).resolve().is_relative_to(root.resolve()):
        p.error("Keep private staging output outside the source Codex profile")
    tz = timezone(args.tz)
    missing = [] if args.missing else None
    rows, counts = collect(
        root, args.year, args.device, tz, instant(args.until, tz) if args.until else None, missing
    )
    if missing:
        counts["missing"] = missing
    write_jsonl(rows, args.out)
    print(json.dumps(counts, sort_keys=True), file=sys.stderr)


if __name__ == "__main__":
    main()
