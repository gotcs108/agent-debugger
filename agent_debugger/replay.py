"""Replay-mode debugging: walk a finished trace, pause at filtered events."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable, Iterable, Optional

from agent_trace import load_trace


def walk(
    path: str | Path,
    break_on: Optional[Iterable[str]] = None,
    predicate: Optional[Callable[[str, dict], bool]] = None,
    on_break: Optional[Callable[[dict, list], None]] = None,
) -> int:
    """Walk a trace file, pause at events matching break_on or predicate.

    Returns the number of breakpoints hit.
    """
    events = load_trace(path)
    break_on_set = set(break_on or [])
    hits = 0

    for i, ev in enumerate(events):
        et = ev["event_type"]
        d = ev.get("data", {})
        is_match = et in break_on_set or (predicate is not None and _safe(predicate, et, d))
        if not is_match:
            continue
        hits += 1
        if on_break is not None:
            on_break(ev, events)
        else:
            _default_replay_break(ev, events, i)

    return hits


def _default_replay_break(ev: dict, events: list, idx: int) -> None:
    """Print a context window around the event and wait for input."""
    sys.stderr.write("\n" + "=" * 60 + "\n")
    sys.stderr.write(
        f"[agent-debugger] event {idx+1}/{len(events)}: "
        f"{ev['event_type']} at step {ev['step_idx']}\n"
    )
    sys.stderr.write(f"  data: {ev.get('data', {})}\n")
    # Show 3 events of context on each side.
    lo = max(0, idx - 3)
    hi = min(len(events), idx + 4)
    sys.stderr.write("\n  context:\n")
    for j in range(lo, hi):
        marker = "→" if j == idx else " "
        e = events[j]
        sys.stderr.write(f"  {marker} [{e['step_idx']}] {e['event_type']}\n")
    sys.stderr.write("=" * 60 + "\n")
    sys.stderr.write("[enter] next match  ·  [q]+enter to quit: ")
    sys.stderr.flush()
    try:
        line = input()
    except EOFError:
        line = "q"
    if line.strip().lower().startswith("q"):
        sys.exit(0)


def _safe(predicate, event_type, data) -> bool:
    try:
        return bool(predicate(event_type, data))
    except Exception:
        return False
