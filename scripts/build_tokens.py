#!/usr/bin/env python3
"""Saves how many output tokens Claude Code, Codex and Gemini gave each day to
data/tokens.json, for the picture on /work. Output is all a model writes: its
thinking, code and replies. Run it, then build_site.py, to bring the picture up
to date. It needs zstd (brew install zstd), which Codex packs its logs with.

It reads the three tools' logs on this computer, and only their dates and token
counts. Logs get cleaned up in time, so days already saved are kept.
"""

import glob
import json
import os
import sqlite3
import subprocess
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "tokens.json"


def files(*patterns):
    return sorted(f for p in patterns for f in glob.glob(os.path.expanduser(p), recursive=True))


def day(stamp):
    """The day here, from an ISO time or seconds since 1970."""
    if isinstance(stamp, str):
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone().date().isoformat()
    return datetime.fromtimestamp(stamp).date().isoformat()


# Each of these reads one log, and gives {something unique to the reply: (day, tokens)}.

def claude(path):
    found = {}
    with open(path, errors="ignore") as lines:
        for line in lines:
            if '"output_tokens"' not in line:
                continue
            try:
                entry = json.loads(line)
                if entry.get("type") != "assistant":
                    continue
                message = entry["message"]
                tokens = message["usage"]["output_tokens"] or 0
                # A message is logged several times as it grows, and again in any
                # conversation copied from this one, so it counts once, at its longest.
                key = (message.get("id") or entry.get("uuid"), entry.get("requestId"))
                if tokens >= found.get(key, ("", -1))[1]:
                    found[key] = (day(entry["timestamp"]), tokens)
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    return found


def codex(path):
    if path.endswith(".zst"):
        lines = subprocess.run(["zstd", "-dcq", path], capture_output=True, check=True).stdout.splitlines()
    else:
        lines = Path(path).read_bytes().splitlines()
    found = {}
    for line in lines:
        if b'"token_count"' not in line:
            continue
        try:
            entry = json.loads(line)
            info = entry["payload"]["info"]
            total, latest = info["total_token_usage"], info["last_token_usage"]
            # The same reading can be logged twice, and again in a copied conversation.
            found.setdefault((*total.values(), *latest.values()), (day(entry["timestamp"]), latest["output_tokens"]))
        except (ValueError, KeyError, TypeError):
            continue
    return found


def fields(blob):
    """The parts of a protobuf message: {number: [values]}."""
    def number(i):
        n = shift = 0
        while True:
            n |= (blob[i] & 127) << shift
            shift += 7
            i += 1
            if blob[i - 1] < 128:
                return n, i

    out, i = {}, 0
    while i < len(blob):
        key, i = number(i)
        kind = key & 7
        if kind == 0:
            value, i = number(i)
        else:
            size, i = number(i) if kind == 2 else ({1: 8, 5: 4}[kind], i)
            value, i = blob[i:i + size], i + size
        out.setdefault(key >> 3, []).append(value)
    return out


def gemini(path):
    """Antigravity's conversations. The older ones, in .pb files, are encrypted."""
    found = {}
    db = sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)
    for n, blob in db.execute("select idx, data from gen_metadata").fetchall():
        try:
            call = fields(blob)
            tokens = fields(fields(call[1][0])[4][0]).get(3, [0])[0]
            step = db.execute("select metadata from steps where idx = ?", (call[2][0][0],)).fetchone()
            found[(path, n)] = (day(fields(fields(step[0])[1][0])[1][0]), tokens)
        except (KeyError, IndexError, TypeError):
            continue
    db.close()
    return found


TOOLS = {
    "claude": (claude, files("~/.claude/projects/**/*.jsonl")),
    "codex": (codex, files("~/.codex/sessions/**/*.jsonl*", "~/.codex/archived_sessions/**/*.jsonl*")),
    "gemini": (gemini, files("~/.gemini/antigravity*/conversations/*.db")),
}


def main():
    saved = json.loads(OUT.read_text()) if OUT.exists() else {}
    with ProcessPoolExecutor(4) as pool:
        for tool, (read, logs) in TOOLS.items():
            replies = {}
            for found in pool.map(read, logs, chunksize=8):
                for key, value in found.items():
                    if value[1] > replies.get(key, ("", -1))[1]:
                        replies[key] = value
            days = {}
            for when, tokens in replies.values():
                days[when] = days.get(when, 0) + tokens
            for when, tokens in days.items():
                if tokens:
                    kept = saved.setdefault(when, {})
                    kept[tool] = max(kept.get(tool, 0), tokens)
            print(f"{tool:7} {len(logs):5} logs {len(replies):7} replies {sum(days.values()) / 1e6:7.1f}M  {min(days)} to {max(days)}")
    lines = ",\n".join(f'"{when}": {json.dumps(saved[when])}' for when in sorted(saved))
    OUT.write_text("{\n" + lines + "\n}\n")
    print(f"{sum(sum(d.values()) for d in saved.values()) / 1e6:.1f}M over {len(saved)} days")


if __name__ == "__main__":
    main()
