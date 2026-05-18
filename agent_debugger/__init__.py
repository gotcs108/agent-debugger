"""agent-debugger — breakpoints for AI agent runs.

Wraps an `agent_trace.Tracer` and pauses on semantic events: antibot
detection, login failure, MFA prompt, custom predicate. Pauses are
either pdb (default, language-level) or a user-supplied callback that
can pause the actual browser (e.g., Playwright's page.pause()).

Quickstart:

    from agent_debugger import Debugger

    with Debugger(task="Log in", model="claude-opus-4-7",
                  break_on=["antibot_detected", "login_failed"]) as d:
        d.step("Navigate")
        d.nav("about:blank", "https://example.com")
        d.antibot_detected("cloudflare_turnstile", 0.9)  # pauses here

Replay an existing trace step-by-step:

    agent-debugger traces/<session>.jsonl --break-on antibot_detected
"""

from agent_debugger.debugger import Debugger
from agent_debugger.replay import walk

__version__ = "0.1.0"
__all__ = ["Debugger", "walk", "__version__"]
