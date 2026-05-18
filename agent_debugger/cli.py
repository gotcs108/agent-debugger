"""CLI: agent-debugger <trace.jsonl> --break-on <event_type> [...] [--predicate <expr>]"""

import argparse
import sys

from agent_debugger import walk


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass

    p = argparse.ArgumentParser(
        prog="agent-debugger",
        description="Walk an agent-trace JSONL file, pause at matching events.",
    )
    p.add_argument("trace", help="path to the .jsonl trace file")
    p.add_argument(
        "--break-on", "-b",
        action="append", default=[],
        help="event_type to break on; repeat for multiple "
             "(e.g. -b antibot_detected -b login_failed)",
    )
    p.add_argument(
        "--predicate", "-p",
        help='Python expression returning bool. Vars: event_type, data. '
             'E.g. -p "data.get(\'confidence\', 0) > 0.95"',
    )
    args = p.parse_args()

    if not args.break_on and not args.predicate:
        p.error("specify at least one --break-on or --predicate")

    predicate = None
    if args.predicate:
        code = compile(args.predicate, "<predicate>", "eval")
        predicate = lambda et, d: eval(code, {"event_type": et, "data": d})

    hits = walk(args.trace, break_on=args.break_on, predicate=predicate)
    sys.stderr.write(f"\n[agent-debugger] walked trace; {hits} breakpoint(s) hit.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
