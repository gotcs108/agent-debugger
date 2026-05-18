"""Example: drop to pdb the moment antibot_detected fires.

Run:
    python examples/break_on_antibot.py

In pdb, try:
    p data
    p dbg.step_idx
    c   # continue
"""

from agent_debugger import Debugger


def main():
    with Debugger(
        task="Fetch usage from utility-portal.example.com",
        model="claude-opus-4-7",
        browser="playwright",
        break_on=["antibot_detected"],
    ) as d:
        d.step("Navigate to login page")
        d.nav("about:blank", "https://utility-portal.example.com/login", trigger="user")
        # If you uncomment the next line, the script drops to pdb here.
        # d.antibot_detected("cloudflare_turnstile", 0.96, "iframe present")
        d.step_end()
        d.end(status="aborted", reason="manual", summary="Example run, no real browser.")
    print(f"trace written to {d.path}; break count: {d.break_count}")


if __name__ == "__main__":
    main()
