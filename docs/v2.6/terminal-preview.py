"""Offline design prototype. Run with Python 3.10+. All inputs and results are fixtures."""
import os
import sys

COLORS = dict(ink=97, muted=37, teal=96, amber=93, green=92, red=91)
PROFILES = [("Lean", 3, 1100), ("Balanced", 5, 4700), ("Deep", 6, 8128)]
SOURCES = [
    ("PLAN.md", ["Migrate orders to the new database on Friday.",
                 "Verify error rates after switching writes.",
                 "Roll back the application if errors rise."],
     "No keyword warnings. No model has reviewed this plan.",
     "App rollback could leave new writes in the new database.",
     "Write a test order after cutover. Roll back and read it.", "L3"),
    ("Staged patch", ["--- a/orders.py", "+++ b/orders.py", "@@ -1 +1 @@",
                      "-save(order)", "+queue.send(order)"],
     "Source changed without a matching test file.",
     "A retry could enqueue the same order twice.",
     "Replay a timeout and verify the order is processed once.", "L5"),
]


def screen(step, source, profile):
    name, lines, check, risk, test, ref = SOURCES[source]
    label, calls, tokens = PROFILES[profile]
    rows = []
    def add(text="", color="ink"):
        rows.append((color, text))
    add("  AGENT COUNCIL    /    2.6 CONCEPT                        OFFLINE DEMO", "teal")
    add("  " + "─" * 70, "muted")
    add("  " + "     ".join(("▸ " if i == step else "  ") + s for i, s in
                            enumerate(["01 Preview", "02 Confirm", "03 Findings"])), "green")
    add()
    if step == 0:
        add(f"  {name}    /    {len(lines)} lines    /    0 exclusions", "teal")
        for n, line in enumerate(lines, 1):
            add(f"    L{n}   {line}")
        add()
        add("  " + check, "amber")
        add()
        add(f"  {label}  ·  Standard  ·  Anthropic  ·  up to {calls} calls")
        add(f"  {tokens:,} output tokens max  ·  input billed separately", "muted")
        add()
        add("  [s] Switch sample   [p] Profile   [c] Check before sending", "teal")
    elif step == 1:
        add("  Review what would be sent", "amber")
        add()
        add(f"  Input       {name}  ·  {len(lines)} lines + review instructions")
        add("  Recipient   Anthropic  ·  sample configuration")
        add(f"  Limit       {label}  ·  {calls} calls  ·  {tokens:,} output tokens")
        add("  Cost        Unknown  ·  pricing unavailable")
        add()
        add("  This prototype simulates approval. No request will be sent.")
        add()
        add("  [b] Back to preview     [r] Simulate review", "teal")
    else:
        add("  REVISE BEFORE ROLLOUT    /    simulated finding", "amber")
        add()
        add("  " + risk)
        add("  [" + ref + "]  " + lines[-1], "muted")
        add()
        add("  Next test", "green")
        add("  " + test)
        add()
        add("  A matching line confirms the reference, not the conclusion.", "muted")
        add()
        add("  [b] Back to preview     [s] Switch sample", "teal")
    add("  " + "─" * 70, "muted")
    add("  [q] Quit     Type a letter + Enter             0 real model calls", "muted")
    return rows


def main():
    step = source = profile = 0
    tty = sys.stdout.isatty() and sys.stdin.isatty()
    color = tty and "NO_COLOR" not in os.environ and os.getenv("TERM") != "dumb"
    while True:
        if color:
            print("\033[2J\033[H", end="")
        for ink, line in screen(step, source, profile):
            print(f"\033[{COLORS[ink]}m{line}\033[0m" if color else line)
        try:
            key = input("  › " if tty else "").strip().lower()
        except (EOFError, KeyboardInterrupt):
            break
        if key == "q":
            break
        if key == "b":
            step = 0
        elif key == "s" and step != 1:
            source, step = 1 - source, 0
        elif key == "p" and step == 0:
            profile = (profile + 1) % len(PROFILES)
        elif key == "c" and step == 0:
            step = 1
        elif key == "r" and step == 1:
            step = 2


if __name__ == "__main__":
    main()
