"""Calls to the small model through the signed-in `claude` command. Answers are cached by model, prompt, schema and input."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MODEL = os.environ.get("RUNEWRIGHT_MODEL", "claude-haiku-5-5")
CACHE = Path(os.environ.get("RUNEWRIGHT_CACHE", ".cache"))
SPENT = {"calls": 0, "cached": 0, "failed": 0, "usd": 0.0}
WHY: list[str] = []  # reasons of failed calls


def obj(**props) -> dict:
    return {
        "type": "object",
        "properties": props,
        "required": list(props),
        "additionalProperties": False,
    }


def many(item: dict) -> dict:
    return {"type": "array", "items": item}


def one_of(*values: str) -> dict:
    return {"type": "string", "enum": list(values)}


TEXT = {"type": "string"}


def ask(prompt: str, schema: dict, text: str, run: int = 0) -> dict | None:
    key = hashlib.sha256(
        json.dumps([MODEL, prompt, schema, text, run]).encode()
    ).hexdigest()
    file = CACHE / f"{key}.json"
    if file.exists():
        SPENT["cached"] += 1
        return json.loads(file.read_text())
    cmd = [
        "claude",
        "-p",
        "--model",
        MODEL,
        "--system-prompt",
        prompt,
        "--json-schema",
        json.dumps(schema),
        "--output-format",
        "json",
        "--tools",
        "",
        "--setting-sources",
        "",
        "--strict-mcp-config",
        "--no-session-persistence",
    ]
    for _ in range(2):  # one retry, then the record counts as failed
        try:
            done = subprocess.run(
                cmd,
                input=text,
                capture_output=True,
                text=True,
                timeout=110,
                check=False,
            )
            out = json.loads(done.stdout)
        except subprocess.TimeoutExpired:
            WHY.append("no answer within 110 s")
            continue
        except json.JSONDecodeError:
            WHY.append((done.stdout or done.stderr)[:160])
            continue
        SPENT["calls"] += 1
        SPENT["usd"] += out.get("total_cost_usd") or 0
        if out.get("structured_output"):
            CACHE.mkdir(exist_ok=True, parents=True)
            file.write_text(json.dumps(out["structured_output"], ensure_ascii=False))
            return out["structured_output"]
        if "hit your" in str(out.get("result")) and "limit" in str(
            out.get("result")
        ):  # every further call would fail too
            print(
                f"STOPPED: {out['result']}. Run the same command again later. The answers so far are stored.",
                flush=True,
            )
            os._exit(3)
        WHY.append(
            f"{out.get('subtype')} {out.get('stop_reason')}: {str(out.get('result'))[:160]}"
        )
    SPENT["failed"] += 1
    return None


def ask_sure(prompt: str, schema: dict, text: str, run: int = 0) -> dict:
    """Like `ask`, for a caller that cannot go on without the answer."""
    if (answer := ask(prompt, schema, text, run)) is None:
        raise SystemExit("The model gave no answer. Run the same command again.")
    return answer


def ask_all(jobs: list[tuple], workers: int = 16) -> list[dict | None]:
    start = time.time()
    with ThreadPoolExecutor(workers) as pool:
        result = list(pool.map(lambda j: ask(*j), jobs))
    if missing := [
        i for i, x in enumerate(result) if x is None
    ]:  # ask again with little load, because most of these calls ran out of time
        with ThreadPoolExecutor(4) as pool:
            for i, x in zip(
                missing, pool.map(lambda i: ask(*jobs[i]), missing), strict=False
            ):
                result[i] = x
        SPENT["failed"] -= sum(result[i] is not None for i in missing)
    print(
        f"  model: {SPENT} in {time.time() - start:.0f} s",
        *(f"\n  failed: {w}" for w in WHY),
    )
    WHY.clear()
    return result


def ask_every(jobs: list[tuple], workers: int = 16) -> list[dict]:
    """Like `ask_all`, for a caller that cannot go on without each answer."""
    answers = ask_all(jobs, workers)
    found = [a for a in answers if a is not None]
    if len(found) < len(answers):
        raise SystemExit(
            f"{len(answers) - len(found)} of {len(answers)} model calls gave no answer. Run the same command again."
        )
    return found
