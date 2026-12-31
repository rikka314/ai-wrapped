#!/usr/bin/env python3
"""Collect one already-authorized personal Codex profile via SSH or a mounted directory.

Only explicit device names, no discovery scans. Examples:
  python3 devices.py --inventory
  python3 devices.py --host personal-pc --python python --device PC --year 2026 --out /private/pc.jsonl
  python3 devices.py --mounted-home /Volumes/Work/.codex --device Laptop --year 2026 --out /private/laptop.jsonl
The remote interpreter reads the same collector from stdin, without installing files.
SSH host authentication must already be set up. Audit the printed counts for missing sources.
For a remote Python without zstd support, use --missing and redirect stderr to a private file.
If the diagnostic JSON lists missing rollouts, retry on the same host using --recover-from FILE
with a separate --out path. Keep both JSONL files as inputs. Recovery requires local Python 3.14+
and stages the listed compressed logs temporarily on the caller's machine.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile

COLLECTOR = Path(__file__).with_name("codex_collect.py")
INTERPRETERS = ("python3", "python", "py -3", "python3.14")


def inventory(config):
    """List explicit host aliases only. No probes, address resolution or Include traversal."""
    aliases = []
    try:
        with config.open("r", encoding="utf-8", errors="replace") as settings:
            for line in settings:
                host = re.match(r"^\s*Host(?:\s*=\s*|\s+)(.+)", line, flags=re.I)
                if not host:
                    continue
                try:
                    names = shlex.split(host.group(1), comments=True)
                except ValueError:
                    continue
                for alias in names:
                    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", alias):
                        continue
                    if alias not in aliases:
                        aliases.append(alias)
    except FileNotFoundError:
        pass
    return aliases


def ssh_command(host, interpreter):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", host) or interpreter not in INTERPRETERS:
        raise ValueError("Specify a trusted SSH host alias and an allowed Python interpreter")
    return [
        "ssh",
        "-T",
        "-C",
        "-o",
        "BatchMode=yes",
        "-o",
        "ConnectTimeout=12",
        "-o",
        "StrictHostKeyChecking=yes",
        "-o",
        "UpdateHostKeys=no",
        "-o",
        "ClearAllForwardings=yes",
        "-o",
        "ForwardAgent=no",
        "-o",
        "ForwardX11=no",
        "-o",
        "ServerAliveInterval=30",
        "-o",
        "ServerAliveCountMax=3",
        host,
        interpreter + " -I -B -",
    ]


def payload(argv):
    # Arguments passed as a JSON literal through stdin, never interpolated into a shell.
    return (
        "import sys\nsys.argv=" + json.dumps(["codex_collect.py", *argv]) + "\n"
        "exec(compile("
        + ascii(COLLECTOR.read_text(encoding="utf-8"))
        + ', "codex_collect.py", "exec"))\n'
    ).encode("ascii")


def verify(path, device, *, supplemental=False):
    counts = {}
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if (
                row.get("source") not in ("codex", "codex_memory")
                or row.get("device") != device
                or row.get("role") not in ("user", "assistant", "memory")
                or not all(row.get(k) for k in ("id", "conversation", "time", "text"))
            ):
                raise ValueError("Unexpected collector output. Existing file left intact.")
            role = row["role"]
            counts[role] = counts.get(role, 0) + 1
    if not counts.get("user") and not (supplemental and counts.get("assistant")):
        raise ValueError("No user messages returned. Check the selected profile, year and access.")
    return counts


def recovery_code(paths):
    """Restrict the fallback transfer to missing Codex session archives only."""
    if (
        not isinstance(paths, list)
        or not paths
        or not all(
            isinstance(p, str)
            and re.fullmatch(
                r"(?:sessions|archived_sessions)/(?:\d+/)*rollout-[0-9a-fA-F.TZ_+-]+\.jsonl\.zst",
                p,
            )
            for p in paths
        )
    ):
        raise ValueError("Expected missing rollout paths from the same device")
    return (
        "paths="
        + json.dumps(paths)
        + "\n"
        + r"""
from pathlib import Path
import os,sys,shutil
home=Path(os.getenv('CODEX_HOME') or '~/.codex').expanduser().resolve()
for rel in paths:
    f=(home/rel).resolve(strict=True)
    if home not in f.parents or f.relative_to(home).as_posix()!=rel or not f.is_file():
        raise ValueError('Unexpected session path')
    with f.open('rb') as source:
        sys.stdout.buffer.write(os.fstat(source.fileno()).st_size.to_bytes(8,'big'))
        shutil.copyfileobj(source,sys.stdout.buffer)
"""
    ).encode("ascii")


def recover(cmd, paths, args, target, timeout):
    """Copy only unsupported archives to private temporary storage for local parsing."""
    try:
        from compression import zstd
    except ImportError as e:
        raise RuntimeError("Local recovery needs Python 3.14+ with zstd support.") from e
    code = recovery_code(paths)
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        root = Path(scratch)
        with tempfile.TemporaryFile(dir=root) as frames:
            subprocess.run(cmd, input=code, stdout=frames, timeout=timeout, check=True)
            frames.seek(0)
            for rel in paths:
                size = frames.read(8)
                if len(size) != 8:
                    raise ValueError("Truncated archive frame")
                dest = root / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                remain = int.from_bytes(size, "big")
                with dest.open("wb") as out:
                    while remain:
                        chunk = frames.read(min(remain, 1048576))
                        if not chunk:
                            raise ValueError("Truncated archive")
                        out.write(chunk)
                        remain -= len(chunk)
                with dest.open("rb") as f:
                    if f.read(4) != bytes.fromhex("28 b5 2f fd"):
                        raise ValueError("Invalid zstd header")
            if frames.read(1):
                raise ValueError("Extra data returned by SSH")
        with target.open("wb") as stream:
            subprocess.run(
                [sys.executable, "-B", str(COLLECTOR), *args, "--home", str(root)],
                stdout=stream,
                timeout=timeout,
                check=True,
            )


def main():
    if sys.argv[1:] == ["--inventory"]:
        aliases = inventory(Path.home() / ".ssh" / "config")
        print(json.dumps({"ssh_aliases": aliases, "connection_status": "not_checked"}))
        return
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--host", help="User-approved SSH alias for a personal device")
    group.add_argument(
        "--mounted-home", type=Path, help="Explicit mounted .codex profile directory"
    )
    p.add_argument("--python", choices=INTERPRETERS, default="python3", help="Remote interpreter")
    p.add_argument("--year", required=True, type=int)
    p.add_argument("--device", required=True, help="Non-sensitive device label in the output")
    p.add_argument("--tz", default="Asia/Shanghai")
    p.add_argument("--until", help="ISO timestamp, exclusive")
    p.add_argument("--out", type=Path, required=True, help="Private JSONL path on this machine")
    p.add_argument(
        "--missing",
        action="store_true",
        help="List unavailable compressed session paths in stderr metadata",
    )
    p.add_argument(
        "--recover-from",
        type=Path,
        help="Retry unsupported zstd logs listed in previous --missing stderr. Use a separate --out.",
    )
    p.add_argument("--timeout", type=int, default=1200)
    a = p.parse_args()
    args = ["--year", str(a.year), "--device", a.device, "--tz", a.tz, "--out", "-"]
    if a.until:
        args.extend(["--until", a.until])
    if a.missing:
        args.append("--missing")
    if a.host:
        cmd = ssh_command(a.host, a.python)
        code = payload(args)
    else:
        cmd = [sys.executable, "-B", str(COLLECTOR), *args, "--home", str(a.mounted_home)]
        code = None
    a.out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=a.out.parent, delete=False) as tmp:
        path = Path(tmp.name)
    try:
        if a.recover_from:
            if not a.host or a.out.exists():
                p.error("Expected --host and a new --out path for archive recovery")
            metadata = json.loads(
                a.recover_from.read_text(encoding="utf-8").strip().splitlines()[-1]
            )
            recover(cmd, metadata.get("missing"), args, path, a.timeout)
            if not path.stat().st_size:
                print("No additional in-scope records from recovered archives.")
                return
        else:
            with path.open("wb") as stream:
                result = subprocess.run(cmd, input=code, stdout=stream, timeout=a.timeout)
            if result.returncode:
                p.error("Device collection failed. Check device availability and Python version.")
        counts = verify(path, a.device, supplemental=bool(a.recover_from))
        os.replace(path, a.out)
        print(json.dumps(counts, sort_keys=True))
    finally:
        path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
