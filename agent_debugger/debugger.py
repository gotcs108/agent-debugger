"""Debugger: wraps agent_trace.Tracer with breakpoint hooks."""

from __future__ import annotations

import pdb
import sys
from typing import Callable, Iterable, Optional

from agent_trace import Tracer


class Debugger(Tracer):
    """Tracer subclass that pauses on selected event types.

    Args:
        break_on: iterable of event_type strings to break on. Example:
            ["antibot_detected", "login_failed", "error"]
        predicate: optional callable (event_type, data) -> bool. If supplied,
            breaks when this returns True, in addition to break_on.
        on_break: callable invoked when a break fires. Receives
            (event_type, data, debugger). Default drops into pdb.
            Pass `agent_debugger.no_op` to silence breaks but still log them.
        browser_pause: optional callable invoked alongside on_break, intended
            for browser-level pausing (e.g., a lambda that calls
            `await page.pause()`). Receives (event_type, data).

    Inherits every Tracer.* method. Just use it as a drop-in replacement.
    """

    def __init__(
        self,
        *args,
        break_on: Optional[Iterable[str]] = None,
        predicate: Optional[Callable[[str, dict], bool]] = None,
        on_break: Optional[Callable[[str, dict, "Debugger"], None]] = None,
        browser_pause: Optional[Callable[[str, dict], None]] = None,
        **kwargs,
    ):
        # Set before super().__init__ — parent's __init__ emits session_start,
        # which routes through our overridden _emit and reads these attrs.
        self._break_on = set(break_on or [])
        self._predicate = predicate
        self._on_break = on_break if on_break is not None else _default_break
        self._browser_pause = browser_pause
        self._break_count = 0
        super().__init__(*args, **kwargs)

    @property
    def break_count(self) -> int:
        return self._break_count

    def _emit(self, event_type: str, step_idx: int, data: dict) -> None:
        # Write the event first so the trace is complete even if we crash in pause.
        super()._emit(event_type, step_idx, data)
        if self._should_break(event_type, data):
            self._break_count += 1
            self._fire_break(event_type, data)

    def _should_break(self, event_type: str, data: dict) -> bool:
        if event_type in self._break_on:
            return True
        if self._predicate is not None:
            try:
                return bool(self._predicate(event_type, data))
            except Exception:
                # A broken predicate shouldn't break the agent run.
                return False
        return False

    def _fire_break(self, event_type: str, data: dict) -> None:
        if self._browser_pause is not None:
            try:
                self._browser_pause(event_type, data)
            except Exception as exc:
                sys.stderr.write(
                    f"[agent-debugger] browser_pause callback raised: {exc}\n"
                )
        self._on_break(event_type, data, self)


def _default_break(event_type: str, data: dict, dbg: "Debugger") -> None:
    """Default on_break: print a banner, drop to pdb."""
    sys.stderr.write("\n" + "=" * 60 + "\n")
    sys.stderr.write(f"[agent-debugger] BREAK on {event_type}\n")
    sys.stderr.write(f"  data: {data}\n")
    sys.stderr.write(f"  step: {dbg.step_idx}  trace: {dbg.path}\n")
    sys.stderr.write("=" * 60 + "\n")
    sys.stderr.flush()
    # `c` to continue, `q` to abort the agent run, `p data` to inspect.
    pdb.set_trace()


def no_op(event_type: str, data: dict, dbg: "Debugger") -> None:
    """Drop-in for on_break that silences pdb but keeps logging. Useful in CI."""
    sys.stderr.write(f"[agent-debugger] break: {event_type} {data}\n")
