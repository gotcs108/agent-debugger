"""Smoke tests for Debugger and walk()."""

from agent_debugger import Debugger, walk


def test_breaks_on_matching_event(tmp_path):
    """Debugger should fire on_break when an event type matches break_on."""
    fired = []
    def my_break(et, data, dbg):
        fired.append((et, data))

    with Debugger(
        task="t", model="m",
        traces_dir=str(tmp_path / "traces"),
        break_on=["antibot_detected"],
        on_break=my_break,
    ) as d:
        d.step("nav")
        d.nav("about:blank", "https://x.com")
        d.click("#btn")
        d.antibot_detected("cloudflare_turnstile", 0.9, "iframe")
        d.step_end()
        d.end(status="aborted", reason="manual")

    assert len(fired) == 1
    assert fired[0][0] == "antibot_detected"
    assert fired[0][1]["vendor"] == "cloudflare_turnstile"


def test_predicate_fires_break(tmp_path):
    """Predicate can match on data values, not just event type."""
    fired = []
    def my_break(et, data, dbg):
        fired.append((et, data))

    with Debugger(
        task="t", model="m",
        traces_dir=str(tmp_path / "traces"),
        predicate=lambda et, d: et == "antibot_detected" and d.get("confidence", 0) > 0.95,
        on_break=my_break,
    ) as d:
        d.step("s")
        d.antibot_detected("cf", 0.5)  # confidence too low, no break
        d.antibot_detected("cf", 0.99)  # high confidence, break
        d.step_end()
        d.end(status="aborted")

    assert len(fired) == 1
    assert fired[0][1]["confidence"] == 0.99


def test_broken_predicate_does_not_crash_agent(tmp_path):
    """A predicate that raises must NOT kill the agent run."""
    def bad_predicate(et, d):
        raise RuntimeError("oops")

    with Debugger(
        task="t", model="m",
        traces_dir=str(tmp_path / "traces"),
        predicate=bad_predicate,
        on_break=lambda *_: None,
    ) as d:
        d.step("s")
        d.click("#x")  # would call predicate, which raises; agent must continue
        d.step_end()
        d.end(status="success")

    # If we got here without raising, test passes.


def test_browser_pause_callback_invoked(tmp_path):
    """browser_pause callback should fire alongside on_break."""
    paused = []
    def fake_browser_pause(et, d):
        paused.append(et)

    with Debugger(
        task="t", model="m",
        traces_dir=str(tmp_path / "traces"),
        break_on=["login_failed"],
        on_break=lambda *_: None,
        browser_pause=fake_browser_pause,
    ) as d:
        d.step("login")
        d.login_failed(reason="invalid_credentials", evidence="text match")
        d.step_end()
        d.end(status="failed")

    assert paused == ["login_failed"]


def test_walk_replay_with_callback(tmp_path):
    """walk() should call on_break for each match."""
    # Write a trace first
    with Debugger(
        task="t", model="m",
        traces_dir=str(tmp_path / "traces"),
        break_on=[],  # don't break during write
    ) as d:
        d.step("s1")
        d.antibot_detected("cf", 0.9)
        d.step("s2")
        d.login_failed(reason="captcha", evidence="...")
        d.end(status="failed")
        trace_path = d.path

    seen = []
    def collect(ev, all_events):
        seen.append(ev["event_type"])

    hits = walk(trace_path, break_on=["antibot_detected", "login_failed"], on_break=collect)
    assert hits == 2
    assert seen == ["antibot_detected", "login_failed"]
