"""Full-screen keyboard interface. No prompt_toolkit imports outside this module."""
from __future__ import annotations

import asyncio
from dataclasses import replace
import os
from queue import Empty, Queue
from threading import Event, Thread
import textwrap

from prompt_toolkit import Application
from prompt_toolkit.output import ColorDepth
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout import HSplit, Layout, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.styles import Style
from rich.cells import cell_len, chop_cells

from agent_council import decision, developer
from agent_council.ui import guided
from agent_council.profiles import PROFILES

PROFILES_MENU = (*PROFILES, "adaptive")
SOURCES = ("sample", "staged", "tracked", "plan", "sample")
MENU = ("Try a migration plan    · fictional, no keys",
        "Staged Git changes      · index only",
        "Tracked Git changes     · against HEAD",
        "Open a plan file        · UTF-8 text",
        "Try payment retries     · fictional, no keys")
STYLE = Style.from_dict({
    "title": "bold bg:#153347 #87e5f2", "accent": "bold #57dcca",
    "notice": "bold #ffca78", "keys": "bg:#203347 #ffffff",
    "selected": "bold reverse", "dim": "#9eafc4",
})


def plain(text):
    # Render untrusted output literally, including control and direction codes.
    return "".join(c if c.isprintable() or c == "\n" else repr(c)[1:-1] for c in str(text))


def friendly(exc):
    if isinstance(exc, guided.StalePreview):
        return "Input or configuration changed. Refresh and confirm again."
    if isinstance(exc, FileExistsError):
        return "File exists. Choose a new name."
    if type(exc) is ValueError and str(exc).startswith((
        "Possible credential", "Input exceeds", "No reviewable", "No input", "Choose a regular",
        "Run review", "Set ", "--max-tokens", "Auto-discovery", "Enter a regular",
        "Choose a locally", "Binary input", "Supply UTF", "Install Git", "Use an HTTPS",
    )):
        return str(exc)
    return f"{type(exc).__name__} · Check the path, model and provider settings. No retry."


class Progress:
    def __init__(self, queue):
        self.queue = queue

    def update(self, name, status, response=None):
        self.queue.put(("stage", (name, status)))


def worker(snapshot, stopped, queue):
    try:
        data = guided.run_approved(snapshot, stopped, Progress(queue))
    except guided.Cancelled:
        return
    except Exception as exc:
        queue.put(("error", friendly(exc)))
    else:
        queue.put(("result", data))


class Session:
    def __init__(self, config=None):
        self.config = config
        self.page = "home"
        self.pick = self.scroll = 0
        self.view = "decision"
        self.req = guided.Request(config=config)
        self.snapshot = self.data = None
        self.notice = self.field = self.value = ""
        self.stopped = Event()
        self.queue = Queue()
        self.status = {}
        self.help = False
        self.help_scroll = 0
        self.height = 15
        self.maximum = 0
        self.jump = None

    def goto(self, page):
        self.page, self.scroll, self.notice = page, 0, ""
        self.field = self.value = ""
        self.jump = None

    def preview(self, **changes):
        self.req = replace(self.req, **changes)
        self.snapshot = self.data = None
        self.goto("preview")
        try:
            self.snapshot = guided.prepare(self.req)
        except Exception as exc:
            self.notice = friendly(exc)

    def start(self):
        if self.page != "confirm" or self.snapshot is None:
            return
        self.goto("running")
        self.status = {}
        self.queue, self.stopped = Queue(), Event()
        Thread(target=worker, args=(self.snapshot, self.stopped, self.queue), daemon=True).start()

    def drain(self):
        while self.page == "running":
            try:
                kind, value = self.queue.get_nowait()
            except Empty:
                return
            if kind == "stage":
                self.status[value[0]] = value[1]
            elif kind == "error":
                self.goto("preview")
                self.snapshot, self.notice = None, value
            else:
                self.data = value
                self.view = "decision" if value.get("decision_card") else "full"
                self.goto("findings")

    def edit(self, field):
        self.field, self.value, self.notice = field, "", ""

    def submit(self):
        field, value = self.field, self.value.strip()
        self.field = self.value = ""
        if field == "budget":
            if value and (not value.isascii() or not value.isdigit() or len(value) > 9):
                self.notice = "Enter a positive integer or leave blank for the default."
                return
            self.preview(budget=int(value) if value else None)
        elif field == "path":
            self.preview(path=value)
        elif field == "model":
            self.preview(local_model=value)
        elif field == "line":
            if value.isascii() and value.isdigit() and len(value) <= 4 and 1 <= int(value) <= len(self.snapshot.evidence.lines):
                self.goto("evidence")
                self.jump = int(value)
                self.scroll = -1
            else:
                self.notice = "Enter a line number from this review."
        elif field == "export" and value:
            try:
                guided.export(value, self.data, self.view)
                self.notice = "Markdown saved."
            except Exception as exc:
                self.notice = friendly(exc)

    def back(self):
        if self.field:
            self.field = self.value = ""
        elif self.help:
            self.help = False
            self.scroll = self.help_scroll
        elif self.page == "running":
            self.stopped.set()
            self.goto("preview")
            self.snapshot = None
            self.notice = "Cancelled. Sent requests may still finish and incur charges. Refresh to retry."
        elif self.page == "evidence":
            self.goto("findings")
        elif self.page == "confirm":
            self.goto("preview")
        elif self.page == "findings":
            self.preview()
        else:
            self.goto("home")
            self.snapshot = self.data = None

    def key(self, key):
        if key == "escape":
            self.back()
        elif self.field:
            if key == "enter":
                self.submit()
            elif key == "backspace":
                self.value = self.value[:-1]
            elif len(key) == 1 and key.isprintable() and len(self.value) < 1024:
                self.value += key
        elif key == "ctrl-c" and self.page == "running":
            self.help = False
            self.back()
        elif key == "?":
            if self.help:
                self.back()
            else:
                self.help_scroll, self.scroll = self.scroll, 0
                self.help = True
        elif self.help:
            if key in ("up", "down"):
                self.scroll = min(self.maximum, max(0, self.scroll + (1 if key == "down" else -1)))
            else:
                self.back()
        elif key in ("q", "ctrl-c"):
            if self.page == "running":
                self.back()
            else:
                return True
        elif self.page == "home":
            if key in ("up", "backtab", "down", "tab"):
                self.pick = (self.pick + (-1 if key in ("up", "backtab") else 1)) % len(MENU)
            elif key == "enter" or key in ("1", "2", "3", "4", "5"):
                if key != "enter":
                    self.pick = int(key) - 1
                self.req = guided.Request(source=SOURCES[self.pick], config=self.config,
                                          payment=self.pick == 4)
                if self.req.source == "plan":
                    self.edit("path")
                else:
                    self.preview()
        elif key in ("up", "down", "pageup", "pagedown", "tab", "backtab", "home", "end"):
            amount = {"up": -1, "down": 1, "home": -self.maximum, "end": self.maximum,
                      "pageup": -self.height, "backtab": -self.height}.get(key, self.height)
            self.scroll = min(self.maximum, max(0, self.scroll + amount))
        elif self.page == "preview":
            if key == "p":
                self.preview(profile=PROFILES_MENU[(PROFILES_MENU.index(self.req.profile)+1) % len(PROFILES_MENU)])
            elif key == "d":
                self.preview(mode="debate" if self.req.mode == "standard" else "standard")
            elif key == "t":
                self.edit("budget")
            elif key == "f" and self.req.source != "sample":
                self.edit("path")
            elif key == "l" and self.req.source != "sample":
                self.edit("model")
            elif key == "r":
                self.preview()
            elif key == "c" and self.snapshot:
                self.goto("confirm")
        elif self.page == "confirm":
            if key == "enter":
                self.back()
            elif key == "S":
                self.start()
        elif self.page == "findings":
            if key == "v" and self.data.get("decision_card"):
                self.view = decision.VIEWS[(decision.VIEWS.index(self.view) + 1) % len(decision.VIEWS)]
                self.scroll, self.notice = 0, ""
            elif key == "j":
                self.edit("line")
            elif key == "e":
                self.edit("export")

    def rows(self):
        if self.help:
            yield "accent", "Keyboard guide"
            yield "", ("Arrows scroll or select. Tab and Shift+Tab move by page or option. "
                       "Home and End jump. Escape goes back. Q quits outside text input.")
            yield "", ("Preview stays offline. P cycles profiles, D toggles debate, T sets the output cap. "
                       "F narrows to one path. L sets a local Ollama model. R reloads.")
            yield "", ("C checks recipients. Enter backs out. Only uppercase S approves. "
                       "Ctrl+C cancels future requests. Sent requests may still cost money.")
            yield "", "V cycles decision, tree, handoff and full views. J opens a line. E exports this view."
            return
        if self.page == "home":
            yield "accent", "What would you like to review?"
            yield "", ""
            for i, label in enumerate(MENU):
                yield ("selected" if i == self.pick else ""), f" {'>' if i == self.pick else ' '} {i+1}   {label} "
            yield "", ""
            yield "dim", "Start offline. Inspect the input and the budget before approving any calls."
            return
        if self.page == "running":
            yield "accent", "Review in progress"
            for name, state in self.status.items():
                yield "", f"  {name}   {state}"
            yield "notice", "Cancellation stops new requests. Sent calls may still be billed."
            return
        snap = self.snapshot
        if not snap:
            yield "notice", "Review unavailable · adjust settings or return to sources."
            return
        if self.page == "findings":
            yield "accent", "Review findings  /  " + self.view.upper()
            yield "", guided.report(self.data, self.view, markdown=False).removeprefix("Council review\n\n")
            yield "dim", "Matched citations confirm locations only. Verify the advice yourself."
            return
        if self.page != "evidence":
            p, ev = snap.plan.preview(), snap.evidence
            yield "accent", f"{self.req.source}  {self.req.path}  ·  {len(ev.lines)} lines  ·  {ev.excluded} exclusions"
            yield "", f"{snap.plan.profile} / {self.req.mode}  ·  up to {p['max_calls']} calls  ·  {p['max_output_tokens']:,} output tokens"
            if snap.plan.selected:
                yield "dim", "Reviewers · " + ", ".join(snap.plan.selected)
            else:
                yield "dim", f"Model routing · up to {snap.plan.reviewers} reviewers"
            if snap.plan.reason:
                yield "dim", "Adaptive selection · " + snap.plan.reason
            if self.req.source == "sample":
                yield "notice", "Simulated limits only. No provider will be contacted."
            else:
                yield "notice", "Cost unknown. Input is separate. Live requests may be billed."
                yield "accent", "Potential recipients"
                for row in snap.recipients():
                    yield "", row
            if self.page == "confirm":
                yield "notice", "Enter returns to preview. Shift+S explicitly approves this snapshot."
                yield "", "Includes role and review instructions and prior stage answers. No history or knowledge base."
                for name in snap.plan.selected or snap.cfg["agents"]:
                    extra = snap.cfg["agents"][name].get("extra_instructions")
                    if extra:
                        yield "", f"{name} instructions · {extra}"
                yield "dim", developer.INSTRUCTION
            else:
                for check in ev.checks:
                    yield "notice", check
                yield "dim", self.req.preview_command()
                if self.req.local_model:
                    yield "dim", "The CLI preview shows local mode. This screen pins the model above."
        yield "accent", "Reviewed input" if self.page == "evidence" else "Filtered input"
        for i, line in enumerate(snap.evidence.lines, 1):
            yield "selected" if self.jump == i else "", f"[L{i}] {line}"

    def footer(self):
        if self.field:
            prompt = {"path": "File or path", "model": "Ollama model (blank = configured)",
                      "budget": "Output cap (blank = default)", "line": "Line number",
                      "export": "New Markdown file"}[self.field]
            return f"{prompt} > {self.value[-34:]}_"
        if self.help:
            return "? Close help"
        if self.page == "preview":
            other = "" if self.req.source == "sample" else " f Path  l Local "
            return "p Profile  d Debate  t Cap " + other + " r Refresh  c Confirm  Esc Back"
        if self.page == "confirm":
            action = "Simulate" if self.req.source == "sample" else "SEND"
            return f"Enter Back (default)    Shift+S {action}    ↑↓ Inspect"
        if self.page == "findings":
            switch = "v Next view  " if self.data.get("decision_card") else ""
            return switch + "j Line   e Export view   Esc Preview   q Quit"
        return {"home": "↑↓ Select   Enter Open   1–5 Quick select   ? Help   q Quit",
                "running": "Ctrl+C Cancel",
                "evidence": "↑↓ Scroll   Esc Findings"}[self.page]


def launch(config=None, *, input=None, output=None):
    state = Session(config)
    keys = KeyBindings()

    def handle(event):
        k = event.key_sequence[-1]
        name = getattr(k.key, "value", k.key)
        key = {"c-m": "enter", "c-i": "tab", "s-tab": "backtab", "c-h": "backspace",
               "c-c": "ctrl-c"}.get(name, name)
        previous = state.page
        if key == "ctrl-c" and state.field:
            state.back()
        elif state.key(key):
            event.app.exit(result=0)
        if previous != "running" and state.page == "running":
            event.app.create_background_task(watch_review())

    for name in ("<any>", "enter", "escape", "c-c", "backspace", "up", "down", "tab",
                 "s-tab", "pageup", "pagedown", "home", "end"):
        keys.add(name)(handle)

    @keys.add("<bracketed-paste>")
    def paste(event):
        if state.field:
            state.value = (state.value + "".join(c for c in event.data if c.isprintable()))[:1024]

    def body():
        size = app.output.get_size()
        width = max(8, size.columns - 4)
        state.height = max(1, size.rows - 6)
        split = width >= 116 and state.page == "findings" and not state.help
        column = width // 2 - 2 if split else width
        lines = []
        for color, value in state.rows():
            if color == "selected" and state.jump and state.page == "evidence":
                if state.scroll == -1:
                    state.scroll = len(lines)
            for line in plain(value).split("\n"):
                # Keep literal evidence intact. Wrap prose at word boundaries.
                if line.isascii() and not line.startswith("[L"):
                    parts = textwrap.wrap(line, column, break_on_hyphens=False)
                else:
                    parts = chop_cells(line, column)
                for part in parts or [""]:
                    lines.append(("class:" + color if color else "", "  " + part))
        if split:
            right = ["  REVIEWED INPUT"]
            for line in state.snapshot.evidence.numbered().split("\n"):
                right.extend(chop_cells(plain(line), column))
            left = lines + [("", "")] * max(0, len(right) - len(lines))
            lines = [(style, text + " " * (column + 2 - cell_len(text)) + " │ " +
                      (right[i] if i < len(right) else "")) for i, (style, text) in enumerate(left)]
        state.maximum = max(0, len(lines) - state.height)
        state.scroll = min(state.maximum, max(0, state.scroll))
        visible = lines[state.scroll:state.scroll+state.height]
        return [(style, s + ("\n" if i+1 < len(visible) else "")) for i, (style, s) in enumerate(visible)]

    def header():
        tag = {"running": "RUNNING", "findings": "RESULT", "evidence": "SNAPSHOT"}.get(state.page, "OFFLINE")
        if state.req.source == "sample" and state.page != "home":
            tag = "SAMPLE"
        page = state.page.upper()
        if state.page == "confirm" and state.req.source != "sample":
            tag = "LIVE APPROVAL"
        return f"  AGENT COUNCIL    /    {page}    ·    {tag}    ·    ? Help"

    def bar(fn, style, height):
        return Window(FormattedTextControl(fn), height=height, style="class:" + style,
                      wrap_lines=True, always_hide_cursor=True)

    async def watch_review():
        while state.page == "running":
            state.drain()
            app.invalidate()
            await asyncio.sleep(0.12)

    def notice():
        if state.notice:
            return "  " + plain(state.notice)
        if state.maximum:
            return f"  ↑↓ Scroll   PgUp/PgDn   {max(0, state.scroll)+1} / {state.maximum+1}"
        return ""

    layout = Layout(HSplit([bar(header, "title", 1), Window(height=1),
                            Window(FormattedTextControl(body), always_hide_cursor=True),
                            bar(notice, "notice", 2),
                            bar(lambda: "  " + state.footer(), "keys", 2)]))
    app = Application(layout=layout, key_bindings=keys, full_screen=True, style=STYLE,
                      input=input, output=output,
                      color_depth=None if "NO_COLOR" not in os.environ else ColorDepth.DEPTH_1_BIT)
    try:
        return app.run()
    finally:
        state.stopped.set()
