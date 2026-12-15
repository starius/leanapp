#!/usr/bin/env python3
"""The Lean console on a redroid container, through its page (DevTools) as a player uses it.
Run on the container's host next to multigame_test.py and console_probe.py, with the app
installed and prepared (launched once).

  console_test.py menu            the client's menu opens the console; back returns to the page
                                  as it was
  console_test.py core [STOCK]    fresh session, Lean only: the commands of console_probe.py's
                                  `core` through the input, undo, reset; the answers compared
                                  with STOCK (console_probe.py --stock --json output) if given
  console_test.py input           Unicode abbreviations (typed, a suggestion tapped, during a
                                  keyboard's composition, unfinished at Run), history, Ctrl+Enter
  console_test.py stop            Stop and Undo on a command that does not end: Lean ended (no
                                  process left), the command back in the input or removed; the
                                  commands before wait for Continue; a timeout (test hook)
  console_test.py kill            the app killed: the session reopens with its saved answers and
                                  runs nothing before Continue (a command writing a marker file);
                                  Lean killed: nothing runs again either; a command handed back by
                                  Stop stays in the input after a kill
  console_test.py imports [STOCK] clear data; the common parts of Mathlib (the dialog says that
                                  not all of Mathlib is there): the libraries installed with
                                  progress, console_probe.py's `mathlib` commands (compared with
                                  STOCK, run with the same header); `import Mathlib` and
                                  `import Mathlib.Tactic`, which the app does not have, get Lean's
                                  error; the common parts again
  console_test.py export          the session saved through the document picker
  console_test.py both            a level and the console at the same time, each with its own Lean
  console_test.py looks           screenshots: languages, the imports dialog, dark mode
  console_test.py separate        each command is read on its own: a session of lines that are
                                  not commands (each its own error), an unfinished command, an
                                  unclosed comment (Lean ends; handed back), an unclosed string
                                  (the commands after it are unconfirmed, not checked), in a
                                  saved session too; Edit takes the last command back
  console_test.py edit            Edit with the app's reply delayed: text typed meanwhile stays
                                  (and is the draft) unless the player takes the command
  console_test.py learner         the examples (in a new session and from the menu): each, tapped
                                  and run, gets the answer its text promises; Edit continues a
                                  proof; the hints under commands that are not commands
Each prints its observations and exits 1 on a failed expectation; screenshots go to shots/.
"""
import json, re, sys, time
sys.path.insert(0, ".")
from device_test import DevTools, adb, PKG
from multigame_test import S, expect, failed, sh, shot, launch, set_hooks, api, start, NNG
from console_probe import CORE, MATHLIB, MATHLIB_HEADER, SEVERITY

CONSOLE = f"/data/data/{PKG}/files/console"
MARKER = f"{CONSOLE}/work/marker"
PAGE = "/__app/console/"

HOOK = r"""
window.__c || (window.__c = (() => {
  const c = { last: null }
  LeanBridge.addEventListener('message', e => {
    try { const m = JSON.parse(e.data); if (m.type === 'state') c.last = m.state } catch (x) {}
  })
  LeanBridge.postMessage(JSON.stringify({ type: 'attach' }))
  window.confirm = () => true
  return c
})()); true
"""


class Console:
    """The console's page"""
    def __init__(self, timeout=120):
        t0 = time.time()
        while True:
            try:
                self.dt = DevTools(S, want=lambda url: PAGE in url)
                if self.dt.eval("document.readyState === 'complete' && !!window.LeanBridge"):
                    break
            except Exception:
                pass
            if time.time() - t0 > timeout:
                sys.exit("the console's page did not open")
            time.sleep(1)
        self.dt.eval(HOOK)
        self.wait(lambda s: s is not None, "the first state", 30)

    def eval(self, js):
        return self.dt.eval(js)

    def cdp(self, method, params=None):
        d = self.dt
        d.n += 1
        d.ws.send(json.dumps({"id": d.n, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(d.ws.recv())
            if msg.get("id") == d.n:
                return msg.get("result")

    def state(self):
        return json.loads(self.eval("JSON.stringify(__c.last)"))

    def wait(self, pred, what, timeout=120):
        t0 = time.time()
        while True:
            s = self.state()
            if s is not None and pred(s):
                return s
            if time.time() - t0 > timeout:
                expect(False, f"{what} (within {timeout} s; phase {s and s['phase']}, busy {s and s['busy']}, "
                               f"error {s and s['error']}, note {s and s['note']})")
                return s
            time.sleep(0.3)

    def ready(self, timeout=180):
        return self.wait(lambda s: s["phase"] == "ready" and not s["busy"], "Lean ready", timeout)

    def fresh(self):
        """The engine's state now (saving a draft, for one, sends no state)"""
        rev = (self.state() or {}).get("rev", 0)
        self.eval("LeanBridge.postMessage(JSON.stringify({type: 'attach'})); true")
        return self.wait(lambda s: s["rev"] > rev, "a fresh state", 10)

    def hold_replies(self):
        """The app's replies to the page wait for release_replies() (its states do not)"""
        return self.eval("""(() => { const o = LeanBridge.onmessage; if (typeof o !== 'function') return false
          const held = []
          window.__release = () => { LeanBridge.onmessage = o; held.splice(0).forEach(e => o.call(LeanBridge, e)) }
          LeanBridge.onmessage = e => { if (JSON.parse(e.data).type === 'reply') held.push(e); else o.call(LeanBridge, e) }
          return true })()""")

    def release_replies(self):
        self.eval("__release(); true")

    def returned(self):
        """The number of the last command handed back"""
        return (self.state()["returned"] or {}).get("id", 0)

    def note(self):
        return self.eval("document.querySelector('#status .note') && document.querySelector('#status .note').innerText")

    def value(self):
        return self.eval("document.getElementById('input').value")

    def set_input(self, text):
        """The input's text, as a paste would set it"""
        self.eval(f"""(() => {{ const i = document.getElementById('input'); i.focus()
          Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(i, {json.dumps(text)})
          i.dispatchEvent(new Event('input', {{bubbles: true}})); return true }})()""")

    def type(self, text):
        """Typed character by character, as a keyboard commits them"""
        self.eval("document.getElementById('input').focus()")
        for ch in text:
            self.cdp("Input.insertText", {"text": ch})
            time.sleep(0.05)
        time.sleep(0.3)

    def click(self, id):
        return self.eval(f"(() => {{ const b = document.getElementById('{id}'); if (!b || b.disabled) return false; b.click(); return true }})()")

    def menu(self, key):
        self.click("menu-button")
        time.sleep(0.3)
        return self.click(f"menu-{key}")

    def status_button(self, text):
        return self.eval(f"""(() => {{ const b = [...document.querySelectorAll('#status button')].find(b => b.textContent === {json.dumps(text)})
          if (!b) return false; b.click(); return true }})()""")

    def undo(self):
        n = len(self.state()["commands"])
        self.menu("undo")
        return self.wait(lambda s: len(s["commands"]) == n - 1 and not s["busy"], "undo", 60)

    def run(self, text, wait=True, timeout=300):
        n = len(self.wait(lambda s: not s["busy"], "Lean not busy before a run", timeout)["commands"])
        self.set_input(text)
        t0 = time.time()
        if not self.click("run"):
            expect(False, f"Run enabled for {text!r}")
            return None, None
        if not wait:
            return None, None
        s = self.wait(lambda s: len(s["commands"]) == n + 1 and s["commands"][-1]["checked"] and not s["busy"],
                      f"an answer to {text!r}", timeout)
        return time.time() - t0, s["commands"][-1]["answer"] if len(s["commands"]) == n + 1 else None

    def request(self, action, **extra):
        """A request as the page sends it; the app's reply"""
        return self.eval(f"""new Promise(resolve => {{
          const id = 100000 + Math.floor(Math.random() * 100000)
          const h = e => {{ const m = JSON.parse(e.data); if (m.type === 'reply' && m.id === id) {{ LeanBridge.removeEventListener('message', h); resolve(m) }} }}
          LeanBridge.addEventListener('message', h)
          LeanBridge.postMessage(JSON.stringify(Object.assign({{type: 'console', id, action: {json.dumps(action)}}}, {json.dumps(extra)})))
        }})""")

    def text(self):
        return self.eval("document.body.innerText")


def console_pids():
    """The console's Lean processes (the games' run `--server`, and their workers another URI)"""
    out = []
    for p in adb(S, "shell", "pidof liblean.so", check=False).split():
        if "Console.lean" in sh(f"tr '\\0' ' ' < /proc/{p}/cmdline 2>/dev/null"):
            out.append(p)
    return out


def top_activity():
    out = adb(S, "shell", "dumpsys activity activities | grep -E 'topResumedActivity|mResumedActivity' | head -1", check=False)
    return out.strip()


def start_console(clear=False):
    """As root: the activity is not exported. With `clear`, in a task of its own (no document
    picker or other screen left from before on top)"""
    if clear:
        adb(S, "shell", "am", "force-stop", "com.android.documentsui")
    sh(f"am start {'-f 0x10008000 ' if clear else ''}-n {PKG}/.ConsoleActivity")


def open_console(fresh=False, hooks=None, restart=False, lang="en"):
    """The console as the client's menu opens it (an activity of the app's own), in the client's
    language [lang] (another test may have left another one)"""
    if fresh or restart or hooks is not None:
        adb(S, "shell", "am", "force-stop", PKG)
    if fresh:
        sh(f"rm -rf {CONSOLE}")
    if hooks is not None:
        set_hooks(hooks or None)
    start_console(clear=True)
    c = Console()
    if c.eval("localStorage.getItem('i18nextLng')") != lang:
        c.eval(f"localStorage.setItem('i18nextLng', '{lang}'); location.reload(); true")
        time.sleep(2)
        c = Console()
    return c


def answer_texts(answer):
    return sorted((SEVERITY.get(m["severity"], "?"), m["text"]) for m in (answer or []))


def compare(label, cells, stock, allowed=()):
    """cells: [(command, seconds, answer)]; stock: console_probe's cells for the same commands"""
    same = 0
    for i, (cmd, dt, ans) in enumerate(cells):
        mine = answer_texts(ans)
        print(f"-- {cmd.splitlines()[0][:60]}  [{dt:.2f} s]" if dt is not None else f"-- {cmd}")
        for sev, text in mine:
            print(f"   {sev}: " + text.replace("\n", "\n      ")[:400])
        if stock is None:
            continue
        theirs = sorted((m["severity"], m["message"]) for m in stock[i]["messages"]) if i < len(stock) else None
        if stock[i]["cell"].strip() != cmd.strip():
            print(f"   (stock cell {i} is {stock[i]['cell']!r})")
        if mine == theirs:
            same += 1
        else:
            print(f"   DIFFERS from stock: {theirs}")
            if cmd not in allowed:
                expect(False, f"{label}: {cmd!r} answered as stock Lean")
    if stock is not None:
        print(f"{label}: {same} of {len(cells)} answers identical to stock Lean")


# ---- tests ----

def t_menu():
    dt = launch()
    dt.eval("localStorage.setItem('i18nextLng','en'); location.href='/g/leanprover-community/nng4/tutorial/1'; true")
    time.sleep(8)
    dt = DevTools(S)
    path = dt.eval("location.pathname")
    print(dt.eval("""(() => { const b = document.querySelector('[title="Open menu"]'); if (!b) return 'no menu button'; b.click(); return 'menu' })()"""))
    time.sleep(1)
    shot("console-menu")
    entries = dt.eval("[...document.querySelectorAll('a, button')].map(b => b.innerText.trim()).filter(Boolean)")
    print("menu:", entries)
    expect("Lean console" in entries, "the menu has 'Lean console'")
    dt.eval("[...document.querySelectorAll('a, button')].find(b => b.innerText.trim() === 'Lean console').click(); true")
    c = Console()
    top = top_activity()
    expect("ConsoleActivity" in top, f"the console's screen is shown ({top})")
    c.wait(lambda s: s["phase"] in ("ready", "stopped"), "Lean started", 120)
    time.sleep(1)
    shot("console-opened")
    c.click("back")
    time.sleep(2)
    top = top_activity()
    expect("MainActivity" in top, f"back returns to the game ({top})")
    dt = DevTools(S)
    expect(dt.eval("location.pathname") == path, f"the page as it was ({path})")
    menu_open = dt.eval("!![...document.querySelectorAll('a, button')].find(b => b.innerText.trim() === 'Lean console' && b.offsetParent)")
    expect(not menu_open, "the menu is closed")


def t_core(stock_json=None):
    stock = json.load(open(stock_json))["core"]["cells"] if stock_json else None
    c = open_console(fresh=True)
    s = c.ready()
    expect(s["header"] == "" and s["commands"] == [], "a new session: Lean only, no commands")
    pids = console_pids()
    expect(len(pids) == 1, f"one Lean process for the console ({pids})")
    cells = []
    for cmd in CORE:
        dt, ans = c.run(cmd)
        cells.append((cmd, dt, ans))
    shot("console-core")
    # undo the last two commands; `double` is still there
    for _ in range(2):
        c.undo()
    s = c.state()
    expect(len(s["commands"]) == len(CORE) - 2, f"undo twice: {len(s['commands'])} commands")
    cells.append(("#check double", *c.run("#check double")))
    c.menu("reset")
    c.wait(lambda s: not s["commands"] and not s["busy"], "reset", 60)
    dt, ans = c.run("#check double")
    cells.append(("#check double", dt, ans))
    expect(any("Unknown identifier" in m["text"] or "unknown identifier" in m["text"] for m in ans or []),
           "after reset `double` is gone")
    compare("core", cells, stock, allowed=("#print Nat.add_comm",))
    slow = [(cmd, round(dt, 2)) for cmd, dt, _ in cells if dt is not None and dt > 3]
    expect(not slow, f"every command answered within 3 s ({slow})")
    expect(console_pids() == pids, "the same Lean process throughout")


def t_input():
    c = open_console(fresh=True)
    c.ready()
    h = c.eval("document.getElementById('input').offsetHeight")
    expect(h < 100, f"the empty input is not taller than its text ({h} px)")
    c.set_input("")
    c.type("#check \\forall x : Nat, x = x")
    v = c.value()
    expect(v == "#check ∀ x : Nat, x = x", f"typed abbreviation replaced ({v!r})")
    # the suggestions: the first is what the rewriter puts in
    c.set_input("")
    c.type("example (\\al")
    sug = c.eval("[...document.querySelectorAll('#suggestions .suggestion')].map(b => b.innerText.replace(/\\s+/g, ' '))")
    print("suggestions for \\al:", sug)
    shot("console-suggestions")
    c.type(" ")
    v = c.value()
    expect(sug and v == "example (" + sug[0].split(" ")[0] + " ", f"the first suggestion is the replacement ({v!r})")
    c.set_input("")
    c.type("example (\\al")
    c.eval("[...document.querySelectorAll('#suggestions .suggestion')].find(b => b.querySelector('.symbol').textContent === 'α').click(); true")
    time.sleep(0.5)
    v = c.value()
    expect(v == "example (α", f"a tapped suggestion replaces the abbreviation ({v!r})")
    # a keyboard's composition: nothing is replaced while composing; `\\` committed alone or
    # composed with the word
    for label, steps in (("\\ alone", [("insert", "\\"), ("compose", "t"), ("compose", "to"), ("insert", "to")]),
                         ("\\ composed", [("compose", "\\t"), ("compose", "\\to"), ("insert", "\\to")])):
        c.set_input("")
        during = None
        for kind, text in steps:
            if kind == "compose":
                c.cdp("Input.imeSetComposition", {"text": text, "selectionStart": len(text), "selectionEnd": len(text)})
                during = c.value()
            else:
                c.cdp("Input.insertText", {"text": text})
            time.sleep(0.2)
        c.cdp("Input.insertText", {"text": " "})
        time.sleep(0.3)
        v = c.value()
        expect(during == "\\to" and v == "→ ", f"composition, {label}: {during!r} while composing, then {v!r}")
    # an abbreviation still being typed when Run is pressed
    c.set_input("")
    c.type("#check (1 : Nat) -- \\to")
    c.click("run")
    s = c.wait(lambda s: s["commands"] and s["commands"][-1]["checked"] and not s["busy"], "the answer", 60)
    last = s["commands"][-1]["text"]
    expect(last == "#check (1 : Nat) -- →", f"replaced before Run ({last!r})")
    # Ctrl+Enter
    c.set_input("#eval 6 * 7")
    c.cdp("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter", "modifiers": 2,
                                     "windowsVirtualKeyCode": 13})
    c.cdp("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter", "modifiers": 2,
                                     "windowsVirtualKeyCode": 13})
    s = c.wait(lambda s: s["commands"][-1]["text"] == "#eval 6 * 7" and s["commands"][-1]["checked"], "Ctrl+Enter runs", 60)
    expect([m["text"] for m in s["commands"][-1]["answer"]] == ["42"], "#eval 6 * 7 is 42")
    expect(c.value() == "", "the input is empty after Run")
    # history: ▲ ▲ ▼ ▼
    c.set_input("draft text")
    seen = []
    for b in ("prev", "prev", "next", "next"):
        c.click(b)
        time.sleep(0.2)
        seen.append(c.value())
    expect(seen == ["#eval 6 * 7", "#check (1 : Nat) -- →", "#eval 6 * 7", "draft text"], f"history {seen}")
    # import lines open the imports dialog; cancelled (button or Escape), the input stays as typed
    typed = MATHLIB_HEADER + "\n-- then\n#eval 1"
    c.set_input(typed)
    c.click("run")
    time.sleep(1)
    chosen = c.eval("(() => { const r = document.querySelector('#imports[open] input[name=imports]:checked'); return r && r.value })()")
    expect(chosen == "tactic", f"import lines open the imports ({chosen})")
    shot("console-import-typed")
    c.eval("document.querySelector('#imports .buttons button:not(.primary)').click(); true")
    time.sleep(0.5)
    expect(c.value() == typed and c.state()["header"] == "", f"Cancel: the input as typed, the imports as they were ({c.value()!r})")
    c.click("run")
    time.sleep(1)
    for kind in ("keyDown", "keyUp"):
        c.cdp("Input.dispatchKeyEvent", {"type": kind, "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
    time.sleep(0.5)
    closed = c.eval("!document.getElementById('imports').open")
    expect(closed and c.value() == typed, f"Escape: closed, the input as typed ({closed}, {c.value()!r})")
    c.set_input("prelude")
    c.click("run")
    time.sleep(1)
    note = c.eval("document.querySelector('#status .note') && document.querySelector('#status .note').innerText")
    expect(note and "prelude" in note and "start of the file" in note, f"prelude is refused ({note!r})")
    # the draft is kept with the session
    c.set_input("draft text")
    time.sleep(1)
    c = open_console(restart=True)
    v = c.value()
    expect(v == "draft text", f"the draft after a restart ({v!r})")
    # the commands before the restart wait for Continue
    if c.state()["waiting"]:
        c.request("continue")
    c.wait(lambda s: not s["waiting"] and not s["busy"], "the commands checked again", 120)
    # Run's reply comes late (held back here): what is typed meanwhile stays, and is the draft;
    # a draft save that was due does not bring the command back
    ok = c.eval("""(() => { const o = LeanBridge.onmessage; if (typeof o !== 'function') return false
      LeanBridge.onmessage = e => { const m = JSON.parse(e.data)
        if (m.type === 'reply') setTimeout(() => o.call(LeanBridge, e), 1500); else o.call(LeanBridge, e) }
      return true })()""")
    expect(ok, "replies can be held back")
    c.set_input("#eval 10")
    c.click("run")
    time.sleep(0.2)
    c.set_input("#eval 20")
    time.sleep(2.5)
    s = c.state()
    expect(c.value() == "#eval 20" and s["commands"][-1]["text"] == "#eval 10", f"typed during Run: kept ({c.value()!r})")
    time.sleep(1)
    d = c.fresh()["draft"]
    expect(d == "#eval 20", f"…and saved as the draft ({d!r})")
    c.set_input("#eval 30")
    c.click("run")  # within the draft's 500 ms
    time.sleep(3)
    s = c.fresh()
    expect(c.value() == "" and s["draft"] == "" and s["commands"][-1]["text"] == "#eval 30",
           f"a draft save due at Run does not keep the command ({c.value()!r}, {s['draft']!r})")
    # the page loads again while a command is checked: it shows the answer when it comes
    c.set_input("#eval (List.range 3000000).foldl (· + ·) 0")
    c.click("run")
    time.sleep(0.3)
    c.eval("location.reload(); true")
    time.sleep(1)
    c = Console()
    s = c.wait(lambda s: s["commands"][-1]["checked"] and not s["busy"], "the answer after a reload", 60)
    time.sleep(1)
    view = c.eval("""({running: document.querySelectorAll('.is-running').length, busy: document.querySelectorAll('#status .busy').length,
      last: [...document.querySelectorAll('.entry.command')].pop().innerText})""")
    expect(view["running"] == 0 and view["busy"] == 0 and "4499998500000" in view["last"], f"the page shows the answer ({view})")


SPIN = "partial def spin (n : Nat) : Nat := spin (n + 1)"


def t_stop():
    c = open_console(fresh=True, hooks={})
    c.ready()
    c.run(SPIN)
    c.run("#eval 1 + 1")
    old = console_pids()
    c.run("#eval spin 0", wait=False)
    c.wait(lambda s: s["busy"] == "run", "running", 30)
    time.sleep(3)
    shot("console-running")
    expect(c.status_button("Stop"), "the status has Stop")
    s = c.wait(lambda s: not s["busy"] and s["phase"] == "ready", "Lean again after Stop", 120)
    time.sleep(1)
    expect([x["text"] for x in s["commands"]] == [SPIN, "#eval 1 + 1"], "the stopped command is removed")
    expect(c.value() == "#eval spin 0", f"…and back in the input ({c.value()!r})")
    expect(s["note"] and s["note"]["kind"] == "stopped", f"note: {s['note']}")
    expect(s["waiting"] and not any(x["checked"] for x in s["commands"]), "the commands before wait for Continue")
    shot("console-stopped")
    now = console_pids()
    expect(not set(old) & set(now) and len(now) == 1, f"the old Lean is gone ({old} -> {now})")
    expect(not c.click("run"), "Run is disabled until Continue")
    r = c.request("run", text="#eval 2")
    expect(not r["ok"] and r["status"] == 409, f"a run before Continue is refused ({r})")
    c.click("continue")
    s = c.wait(lambda s: not s["busy"] and not s["waiting"], "Continue", 60)
    expect([m["text"] for m in s["commands"][1]["answer"]] == ["2"], "Continue checks the commands again")
    # Stop before the page has Run's reply: the command stays in the input
    c.set_input("")
    expect(c.hold_replies(), "replies can be held back")
    seen = c.returned()
    c.set_input("#eval spin 3")
    c.click("run")
    c.wait(lambda s: s["busy"] == "run", "running", 30)
    time.sleep(2)
    c.request("stop")
    c.wait(lambda s: c.returned() > seen, "the command handed back", 30)
    time.sleep(0.5)
    c.release_replies()
    time.sleep(1.5)
    s, note = c.fresh(), c.note()
    expect(c.value() == "#eval spin 3" and s["draft"] == "#eval spin 3",
           f"Stop before Run's reply: the command in the input, and the draft ({c.value()!r}, {s['draft']!r})")
    expect(note and "stopped" in note and "back in the input" in note, f"…with the note ({note!r})")
    c.click("continue")
    c.wait(lambda s: not s["busy"] and not s["waiting"], "Continue", 60)
    # Undo while it runs: removed, Lean ended
    old = console_pids()
    c.set_input("")
    c.run("#eval spin 1", wait=False)
    c.wait(lambda s: s["busy"] == "run", "running", 30)
    time.sleep(2)
    c.menu("undo")
    s = c.wait(lambda s: not s["busy"] and s["phase"] == "ready", "Lean again after Undo", 120)
    expect(len(s["commands"]) == 2, "Undo removes the running command")
    expect(c.value() == "", "…without putting it into the input")
    now = console_pids()
    expect(not set(old) & set(now) and len(now) == 1, f"the old Lean is gone ({old} -> {now})")
    # a command past the timeout (test hook)
    c = open_console(hooks={"consoleTimeoutMs": "6000"})
    c.ready()
    c.click("continue")
    c.wait(lambda s: not s["busy"] and not s["waiting"], "Continue", 60)
    old = console_pids()
    c.run("#eval spin 2", wait=False)
    s = c.wait(lambda s: s["note"] and s["note"]["kind"] == "timeout", "timeout", 60)
    s = c.wait(lambda s: s["phase"] == "ready" and not s["busy"], "Lean again", 120)
    expect(c.value() == "#eval spin 2", "the command past the timeout is back in the input")
    now = console_pids()
    expect(not set(old) & set(now) and len(now) == 1, f"the old Lean is gone ({old} -> {now})")
    shot("console-timeout")
    set_hooks(None)
    adb(S, "shell", "am", "force-stop", PKG)


def marker():
    return sh(f"test -e {MARKER} && echo yes").strip() == "yes"


def t_kill():
    c = open_console(fresh=True, hooks={})
    c.ready()
    c.run("def answer := 42")
    c.run(f'#eval IO.FS.writeFile "{MARKER}" "x"')
    c.run("#eval answer")
    expect(marker(), "the command wrote the marker")
    sh(f"rm -f {MARKER}")
    # the app killed
    adb(S, "shell", "am", "force-stop", PKG)
    c = open_console()
    s = c.ready()
    time.sleep(5)
    expect(s["waiting"] and len(s["commands"]) == 3, "reopened: three saved commands wait for Continue")
    expect([m["text"] for m in s["commands"][2]["answer"] or []] == ["42"], "with their saved answers")
    labels = c.eval("document.querySelectorAll('.entry .label').length")
    expect(labels == 3, f"labelled as saved ({labels})")
    expect(not marker(), "nothing ran before Continue")
    shot("console-reopened")
    c.set_input("#eval 1")
    expect(not c.click("run"), "Run is disabled until Continue")
    c.set_input("")
    c.click("continue")
    c.wait(lambda s: not s["busy"] and not s["waiting"], "Continue", 60)
    expect(marker(), "Continue ran the commands again")
    # Lean killed
    sh(f"rm -f {MARKER}")
    pids = console_pids()
    sh(f"kill -9 {' '.join(pids)}")
    s = c.wait(lambda s: s["note"] and s["note"]["kind"] == "crashed" and s["phase"] == "ready", "Lean again after it was killed", 120)
    expect(s["waiting"], "the commands wait for Continue")
    r = c.request("run", text="#eval answer")
    expect(not r["ok"] and r["status"] == 409, f"a run before Continue is refused ({r})")
    time.sleep(3)
    expect(not marker(), "nothing ran again by itself")
    c.click("continue")
    c.wait(lambda s: not s["busy"] and not s["waiting"], "Continue", 60)
    # handed back by Stop, then the app killed
    c.run(SPIN)
    c.run("#eval spin 0", wait=False)
    c.wait(lambda s: s["busy"] == "run", "running", 30)
    time.sleep(1)
    c.status_button("Stop")
    c.wait(lambda s: s["returned"] is not None, "handed back", 30)
    adb(S, "shell", "am", "force-stop", PKG)
    c = open_console()
    v = c.value()
    expect(v == "#eval spin 0", f"the handed-back command is in the input after a kill ({v!r})")
    s = c.state()
    expect(s["history"] and s["history"][-1] == "#eval spin 0", "…and in the history")
    set_hooks(None)


def t_imports(stock_json=None):
    stock = json.load(open(stock_json))["mathlib"]["cells"] if stock_json else None
    adb(S, "shell", "am", "force-stop", PKG)
    adb(S, "shell", "pm", "clear", PKG)
    launch()  # the first launch's installation
    c = open_console()
    s = c.ready()
    print("missing for imports:", s["missing"])
    expect(s["missing"]["unpacked"] > 1e9, "imports need more libraries")
    c.run("def answer := 42")
    c.click("header-chip")
    time.sleep(0.5)
    shot("console-imports")
    note = c.eval("document.querySelector('#imports .install-note').innerText")
    c.eval("document.querySelector('#imports input[value=tactic]').click(); true")
    time.sleep(0.3)
    note = c.eval("document.querySelector('#imports .install-note').innerText")
    print("install note:", note)
    expect("GB" in note, "the dialog says how much is unpacked")
    partial = c.eval("(() => { const p = document.querySelector('#imports .partial-note'); "
                     "return p && !p.hidden ? p.innerText : '' })()")
    expect("not all of Mathlib" in partial, f"the dialog says that not all of Mathlib is there ({partial!r})")
    shot("console-imports-mathlib")
    c.eval("document.querySelector('#imports button.primary').click(); true")
    t0 = time.time()
    s = c.wait(lambda s: s["phase"] == "installing" and s["install"] and s["install"]["done"] > 0, "installing with progress", 120)
    print("install:", s["install"])
    shot("console-installing")
    s = c.wait(lambda s: s["phase"] == "ready" and not s["busy"], "Mathlib loaded", 1800)
    print(f"installed and loaded in {time.time() - t0:.0f} s")
    expect(s["header"] == MATHLIB_HEADER, f"header {s['header']!r}")
    expect(s["waiting"] and len(s["commands"]) == 1, "the command waits for Continue")
    c.click("continue")
    c.wait(lambda s: not s["busy"] and not s["waiting"], "Continue", 120)
    c.menu("reset")
    c.wait(lambda s: not s["commands"] and not s["busy"], "reset", 60)
    cells = []
    for cmd in MATHLIB:
        dt, ans = c.run(cmd, timeout=600)
        cells.append((cmd, dt, ans))
        if ans is None:
            break
    shot("console-mathlib")
    compare("mathlib", cells, stock)
    # imports that do not exist: Mathlib.Tactic, then all of Mathlib, which the app does not have
    for missing in ("import Mathlib.Tactic", "import Mathlib"):
        if missing == "import Mathlib":
            c.request("header", text=MATHLIB_HEADER)
            c.wait(lambda s: s["phase"] == "ready" and not s["busy"], "the common parts again", 300)
        c.click("header-chip")
        time.sleep(0.5)
        c.eval("document.querySelector('#imports input[value=other]').click(); true")
        c.eval("""(() => { const t = document.querySelector('#imports textarea'); t.value = %s
          t.dispatchEvent(new Event('input', {bubbles: true})); document.querySelector('#imports button.primary').click(); return true })()"""
               % json.dumps(missing))
        s = c.wait(lambda s: s["phase"] == "stopped" and s["error"], f"an import error ({missing})", 120)
        expect(s["error"]["kind"] == "header", f"error {s['error']}")
        print("header answer:", s["headerAnswer"])
        expect(any(m["severity"] == 1 for m in s["headerAnswer"] or []), f"Lean's error at the imports ({missing})")
    time.sleep(1)
    view = c.eval("""({status: document.getElementById('status').innerText, top: document.getElementById('log').scrollTop,
      cont: document.getElementById('continue-bar').hidden})""")
    expect("could not load the imports" in view["status"] and view["top"] == 0 and view["cont"],
           f"the error, Lean's message in view, no Continue ({view})")
    expect(console_pids() == [], "no Lean left")
    shot("console-import-error")
    # a command with these imports: Lean tries them again, and the command comes back to the
    # input, also before the page has Run's reply
    c.request("reset")
    c.wait(lambda s: not s["commands"] and not s["busy"], "reset", 30)
    expect(c.hold_replies(), "replies can be held back")
    seen = c.returned()
    c.set_input("#eval 7")
    c.click("run")
    c.wait(lambda s: c.returned() > seen, "the command handed back", 120)
    time.sleep(0.5)
    c.release_replies()
    time.sleep(1.5)
    s = c.fresh()
    expect(c.value() == "#eval 7" and s["draft"] == "#eval 7" and not s["commands"]
           and (s["error"] or {}).get("kind") == "header",
           f"the imports fail before Run's reply: the command in the input ({c.value()!r}, {s['draft']!r}, {s['error']})")
    # not an import
    r = c.request("header", text="def x := 1")
    expect(not r["ok"] and r["status"] == 400, f"a header with other than imports is refused ({r})")
    # the common parts of Mathlib
    r = c.request("header", text=MATHLIB_HEADER)
    expect(r["ok"], f"the common parts ({r})")
    c.wait(lambda s: s["phase"] == "ready" and not s["busy"], "the common parts loaded", 300)
    s = c.state()
    if s["waiting"]:
        c.click("continue")
        c.wait(lambda s: not s["busy"] and not s["waiting"], "Continue", 300)
    dt, ans = c.run("example : (2 : ℝ) + 2 = 4 := by norm_num")
    expect(ans == [], f"norm_num with the common parts ({ans})")
    # import lines typed: once the dialog is applied, the rest stays in the input
    c.set_input("import Mathlib.Data.Nat.Prime.Basic\n#eval 5")
    c.click("run")
    time.sleep(1)
    c.eval("document.querySelector('#imports button.primary').click(); true")
    s = c.wait(lambda s: s["header"] == MATHLIB_HEADER + "\nimport Mathlib.Data.Nat.Prime.Basic" and s["phase"] == "ready"
               and not s["busy"], "the imports applied", 300)
    expect(c.value() == "#eval 5", f"applied: the rest in the input ({c.value()!r})")


def t_export():
    c = open_console(fresh=True)
    c.ready()
    c.run("def answer := 42")
    c.run("#eval answer")
    sh("rm -f /sdcard/Download/Console.lean")
    c.menu("export")
    time.sleep(4)
    shot("console-export")
    adb(S, "shell", "uiautomator", "dump", "/sdcard/ui.xml", check=False)
    xml = adb(S, "shell", "cat", "/sdcard/ui.xml", check=False)
    m = re.search(r'text="(SAVE|Save)"[^>]*?bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml)
    if not m:
        expect(False, "the document picker's Save button")
        adb(S, "shell", "am", "force-stop", "com.android.documentsui")
        return
    x, y = (int(m.group(2)) + int(m.group(4))) // 2, (int(m.group(3)) + int(m.group(5))) // 2
    adb(S, "shell", "input", "tap", str(x), str(y))
    time.sleep(3)
    adb(S, "shell", "am", "force-stop", "com.android.documentsui")
    files = sh("ls /sdcard/Download/ /sdcard/Documents/ 2>/dev/null")
    out = sh("cat /sdcard/Download/Console.lean 2>/dev/null || cat /sdcard/Documents/Console.lean 2>/dev/null")
    print("files:", files.split())
    print("exported:", repr(out))
    expect(out == "def answer := 42\n\n#eval answer\n" or out.strip() == "def answer := 42\n\n#eval answer",
           "the exported file is the session")


def t_both():
    dt = api(launch())
    status, iid = start(dt, NNG)
    expect(status in (200, 201), f"NNG's Lean started ({status})")
    r1 = dt.eval(f"__t.check('{iid}', '{NNG}', 'Tutorial', 1, ['rfl'])")
    expect(r1["completed"], f"NNG Tutorial 1 with rfl ({r1})")
    games = [p for p in adb(S, "shell", "pidof liblean.so", check=False).split() if p not in console_pids()]
    # as the client's menu opens it, above the game
    dt.eval("location.assign('/console'); true")
    c = Console()
    c.ready()
    dt2, ans = c.run("#eval 2 ^ 10")
    expect([m["text"] for m in ans or []] == ["1024"], "the console answers")
    c.click("back")
    time.sleep(2)
    dt = api(DevTools(S))
    r2 = dt.eval(f"__t.check('{iid}', '{NNG}', 'Tutorial', 2, ['rw [h]', 'rfl'])")
    expect(r2["status"] == 200 and r2["completed"], f"the game's Lean, as before ({r2['status']}, {r2['completed']})")
    games2 = [p for p in adb(S, "shell", "pidof liblean.so", check=False).split() if p not in console_pids()]
    expect(set(games) <= set(games2), f"the game's Lean processes are the same ({games} -> {games2})")
    expect(len(console_pids()) == 1, "the console's Lean is still there")
    dt.eval("location.assign('/console'); true")
    c = Console()
    s = c.state()
    expect(s["commands"][-1]["text"] == "#eval 2 ^ 10" and s["commands"][-1]["checked"], "the console as it was")


def t_looks():
    c = open_console(fresh=True)
    c.ready()
    c.run("def double (n : Nat) := n + n")
    c.run("#eval double 21")
    c.run("example (n : Nat) : double n = 2 * n := by\n  skip")
    c.run("#check ∀ x : Nat, double x = x + x")
    for lang in ("en", "de", "es", "fr", "it", "ko", "pt-BR", "ru", "uk", "zh"):
        c.eval(f"localStorage.setItem('i18nextLng', '{lang}'); location.reload(); true")
        time.sleep(2)
        c = Console()
        c.wait(lambda s: s["phase"] == "ready", "ready", 60)
        time.sleep(0.5)
        shot(f"console-{lang}")
        c.click("menu-button")
        time.sleep(0.3)
        shot(f"console-{lang}-menu")
        c.click("menu-button")
        c.click("header-chip")
        time.sleep(0.5)
        c.eval("document.querySelector('#imports input[value=tactic]').click(); true")
        time.sleep(0.3)
        shot(f"console-{lang}-imports")
        c.eval("document.getElementById('imports').close(); true")
    c.eval("localStorage.setItem('i18nextLng', 'en'); true")
    adb(S, "shell", "cmd", "uimode", "night", "yes")
    time.sleep(3)
    c = open_console()
    c.wait(lambda s: s["phase"] == "ready", "ready", 60)
    time.sleep(1)
    h = c.eval("document.getElementById('input').offsetHeight")
    expect(h < 100, f"dark: the empty input is not taller than its text ({h} px)")
    shot("console-dark")
    c.click("header-chip")
    time.sleep(0.5)
    shot("console-dark-imports")
    adb(S, "shell", "cmd", "uimode", "night", "no")


def messages(s, i):
    return [m["text"] for m in s["commands"][i]["answer"] or []]


def write_session(commands):
    """A saved session of [commands] (no answers), as an older version could have left it"""
    import base64
    uid = sh(f"stat -c %u /data/data/{PKG}").strip()
    data = json.dumps({"format": 1, "header": "", "commands": [{"text": c, "answer": None} for c in commands],
                       "history": commands, "draft": ""})
    b64 = base64.b64encode(data.encode()).decode()
    sh(f"mkdir -p {CONSOLE} && echo {b64} | base64 -d > {CONSOLE}/session.json && chown -R {uid}:{uid} {CONSOLE}")


def t_separate():
    c = open_console(fresh=True)
    c.ready()
    # the user's session: before, the lines after `b : B` were skipped by Lean and shown as checked
    user = ["#eval 2+2", "b : B", "h : ¬(B → C)", "x : B", "y : B → C", "let z := y x", "#check z"]
    for line in user:
        c.run(line)
    s = c.state()
    got = [messages(s, i) for i in range(len(user))]
    print("answers:", got)
    expect(got[0] == ["4"], "#eval 2+2 answers 4")
    for i in range(1, 6):
        expect(len(got[i]) == 1 and got[i][0].endswith("expected command"), f"{user[i]!r} gets its own error ({got[i]})")
    expect(len(got[6]) == 1 and "Unknown identifier" in got[6][0], f"#check z: unknown identifier ({got[6]})")
    expect(not any(x["unconfirmed"] for x in s["commands"]), "every command is confirmed")
    oks = c.eval("document.querySelectorAll('.entry .ok').length")
    expect(oks == 0, f"no command shows Checked ({oks})")
    expect(c.eval("document.querySelectorAll('.unconfirmed').length") == 0, "no note")
    shot("console-separate-user")
    texts = c.eval("document.getElementById('log').innerText")
    expect("«console»" not in texts and "#print" not in texts, "the markers are not shown")
    # an unfinished command says what Lean says when it is the last, before and after another
    c.request("reset")
    c.wait(lambda s: not s["commands"] and not s["busy"], "reset", 60)
    c.run("theorem t (P : Prop) (p : P) : P :=")
    first = messages(c.state(), 0)
    c.run("#eval 2")
    s = c.state()
    print("unfinished:", first, messages(s, 0))
    expect(first == ["unexpected end of input"], f"the unfinished command, last ({first})")
    expect(messages(s, 0) == ["unexpected end of input; expected term"], f"…and before another ({messages(s, 0)})")
    expect(messages(s, 1) == ["2"] and not s["commands"][1]["unconfirmed"], "the next command answers 2")
    # an unclosed comment as the last command is a fatal error for Lean: the console ends Lean
    # and hands the command back, as for a crash
    c.request("reset")
    c.wait(lambda s: not s["commands"] and not s["busy"], "reset", 60)
    c.set_input("/- a note")
    c.click("run")
    s = c.wait(lambda s: s["note"] and s["note"]["kind"] == "crashed" and s["phase"] == "ready" and not s["busy"], "the comment ends Lean", 120)
    expect(not s["commands"] and c.value() == "/- a note", f"the comment is handed back ({c.value()!r})")
    c.set_input("")
    # an unclosed string, closed by a later quote: the command after it is unconfirmed
    c.run('#eval "abc')
    c.run("#eval 2")
    s = c.state()
    print("string:", messages(s, 0), messages(s, 1), s["commands"][1]["unconfirmed"])
    expect(s["commands"][1]["unconfirmed"] and not s["commands"][0]["unconfirmed"], "#eval 2 after an unclosed string is unconfirmed")
    note = c.eval("[...document.querySelectorAll('.unconfirmed')].map(e => e.innerText)")
    expect(len(note) == 1 and "may not have read this" in note[0], f"the page says so ({note})")
    expect(c.eval("document.querySelectorAll('.entry .ok').length") == 0, "no Checked")
    shot("console-separate-string")
    # Edit takes `#eval 2` back, then the string (the page asks before it replaces `#eval 2`)
    c.click("edit")
    s = c.wait(lambda s: len(s["commands"]) == 1 and not s["busy"], "Edit", 60)
    expect(c.value() == "#eval 2" and s["draft"] == "#eval 2", f"Edit: the command is in the input and the draft ({c.value()!r})")
    c.click("edit")
    s = c.wait(lambda s: len(s["commands"]) == 0 and not s["busy"], "Edit again", 60)
    expect(c.value() == '#eval "abc', f"Edit again: the string is in the input ({c.value()!r})")
    c.run('#eval "abc"')
    c.run("#eval 2")
    s = c.state()
    expect(messages(s, 1) == ["2"] and not s["commands"][1]["unconfirmed"], "closed, the next command answers 2")
    # a saved session with an unclosed string: after Continue, not "Checked" either
    adb(S, "shell", "am", "force-stop", PKG)
    write_session(["#eval 1", '#eval "abc', "#eval 2"])
    c = open_console()
    c.ready()
    c.click("continue")
    s = c.wait(lambda s: not s["busy"] and not s["waiting"], "Continue", 60)
    expect(s["commands"][2]["unconfirmed"] and not s["commands"][1]["unconfirmed"], "the saved session: #eval 2 is unconfirmed")
    expect(c.eval("document.querySelectorAll('.unconfirmed').length") == 1, "with the note")


def t_edit():
    c = open_console(fresh=True)
    c.ready()
    for keep, typed in ((True, "#eval 7"), (False, None), (False, "#eval 9")):
        cmd = "#eval 5"
        c.run(cmd)
        c.set_input("")
        c.hold_replies()
        c.click("edit")
        c.wait(lambda s: not s["commands"] and not s["busy"], "the app took the command back", 60)
        expect(c.eval("!document.getElementById('edit')"), "no second Edit while the first waits")
        if typed:
            c.set_input(typed)
        # the page asks whether the command replaces what was typed
        c.eval(f"window.confirm = () => {'false' if keep else 'true'}; true")
        c.release_replies()
        time.sleep(1.5)
        s = c.fresh()
        c.eval("window.confirm = () => true; true")
        v = c.value()
        if keep:
            expect(v == typed and s["draft"] == typed, f"typed meanwhile and kept: {v!r}, the draft {s['draft']!r}")
            expect("history" in (c.note() or ""), f"the note says where the command is ({c.note()!r})")
            expect(s["history"][-1] == cmd, "the command is in the history")
        else:
            expect(v == cmd and s["draft"] == cmd, f"{'typed meanwhile, replaced' if typed else 'nothing typed'}: the command is in the input ({v!r}, draft {s['draft']!r})")
        c.set_input("")


def tap_example(c, code, menu):
    """Taps the example [code]: from the menu's dialog, or in the card of a new session"""
    if menu:
        c.menu("examples")
        time.sleep(0.3)
    where = "#examples" if menu else ".examples-card"
    ok = c.eval(f"""(() => {{ const b = [...document.querySelectorAll('{where} .example-code')].find(b => b.textContent === {json.dumps(code)})
      if (!b) return false; b.click(); return true }})()""")
    expect(ok, f"the example {code!r} is there")
    if menu:
        expect(not c.eval("document.getElementById('examples').open"), "the dialog closes")
    v = c.value()
    expect(v == code, f"tapped, the example is in the input ({v!r})")


def last_hint(c):
    return c.eval("(() => { const h = [...document.querySelectorAll('.entry')].pop().querySelector('.hint'); return h && h.innerText })()")


def t_learner():
    c = open_console(fresh=True)
    c.ready()
    n = c.eval("document.querySelectorAll('.examples-card .example-code').length")
    expect(n == 10, f"a new session shows the examples ({n})")
    top = c.eval("document.getElementById('log').scrollTop")
    expect(top == 0, f"…from their start ({top})")
    shot("console-learner-empty")
    # each example, as its text says
    want = [
        ("#eval 2 + 2", lambda a: a == ["4"]),
        ("#eval (List.range 10).map (· ^ 2)", lambda a: a == ["[0, 1, 4, 9, 16, 25, 36, 49, 64, 81]"]),
        ("#check 2 + 2 = 4", lambda a: a == ["2 + 2 = 4 : Prop"]),
        ("#check Nat.add_comm", lambda a: len(a) == 1 and a[0].startswith("Nat.add_comm") and "n + m = m + n" in a[0]),
        ("def double (n : Nat) : Nat := 2 * n", lambda a: a == []),
        ("#eval double 21", lambda a: a == ["42"]),
        ("example (P Q : Prop) (p : P) (q : Q) : P ∧ Q := by\n  constructor\n  · exact p\n  · exact q", lambda a: a == []),
        ("example (P Q : Prop) (p : P) (q : Q) : P ∧ Q := by\n  constructor",
         lambda a: len(a) == 1 and a[0].startswith("unsolved goals") and "⊢ P" in a[0] and "⊢ Q" in a[0] and "✝" not in a[0]),
        ("variable (A B : Prop) (a : A) (b : B)", lambda a: a == []),
        ("#check (⟨a, b⟩ : A ∧ B)", lambda a: a == ["⟨a, b⟩ : A ∧ B"]),
    ]
    for i, (code, ok) in enumerate(want):
        tap_example(c, code, menu=i > 0)
        c.click("run")
        s = c.wait(lambda s: len(s["commands"]) == i + 1 and s["commands"][-1]["checked"] and not s["busy"], f"an answer to {code!r}", 120)
        a = messages(s, i)
        print(f"{code!r}: {a}")
        expect(ok(a) and not s["commands"][-1]["unconfirmed"], f"the example {code.splitlines()[0]!r} answers as its text says")
        if i == 0:
            expect(c.eval("document.querySelectorAll('.examples-card').length") == 0, "with a command, the card is gone")
        if code.endswith("constructor"):
            # the goal as in the games, only the proof's own hypotheses; Edit continues the proof
            shot("console-learner-goal")
            expect("A B : Prop" not in a[0], "no hypotheses of other examples")
            c.click("edit")
            c.wait(lambda s: len(s["commands"]) == i and not s["busy"], "Edit", 60)
            expect(c.value() == code, "Edit: the proof is in the input")
            c.run(c.value() + "\n  · exact p\n  · exact q")
            a = messages(c.state(), i)
            expect(a == [], f"the proof, continued, is complete ({a})")
    # the hints
    c.request("reset")
    c.wait(lambda s: not s["commands"] and not s["busy"], "reset", 60)
    c.run("b : B")
    h = last_hint(c)
    print("hint:", repr(h))
    expect(h and "variable" in h and "variable (b : B)" in h, "b : B: the hint offers variable (b : B)")
    shot("console-learner-hint")
    ok = c.eval("(() => { const b = [...document.querySelectorAll('.entry')].pop().querySelector('.hint .example-code'); if (!b) return false; b.click(); return true })()")
    expect(ok and c.value() == "variable (b : B)", f"tapped, it is in the input ({c.value()!r})")
    _, a = c.run(c.value())
    expect(a == [], f"variable (b : B) is taken ({a})")
    for text, needle in [("exact b", "tactic"), ("let z := b", "def z := b"), ("B → C", "command word"),
                         ("open Nat in", "right after it")]:
        c.run(text)
        h = last_hint(c)
        print(f"{text!r}: {h!r}")
        expect(h is not None and needle in h, f"{text!r}: the hint says {needle!r}")
    for text in ("#check zzz", "#eval 1"):
        c.run(text)
        expect(last_hint(c) is None, f"{text!r}: no hint")
    # Russian: the texts are translated
    c.eval("localStorage.setItem('i18nextLng', 'ru'); location.reload(); true")
    time.sleep(2)
    c = Console()
    c.request("reset")
    c.wait(lambda s: not s["commands"] and not s["busy"], "reset", 60)
    time.sleep(0.5)
    shot("console-learner-ru-empty")
    c.run("x : B")
    h = last_hint(c)
    expect(h and "variable (x : B)" in h and "гипотез" in h, f"ru hint ({h!r})")
    shot("console-learner-ru-hint")
    c.eval("localStorage.setItem('i18nextLng', 'en'); true")


if __name__ == "__main__":
    {"menu": t_menu, "core": t_core, "input": t_input, "stop": t_stop, "kill": t_kill,
     "imports": t_imports, "export": t_export, "both": t_both, "looks": t_looks,
     "separate": t_separate, "learner": t_learner, "edit": t_edit}[sys.argv[1]](*sys.argv[2:])
    print("FAILED:" if failed else "all expectations met", failed if failed else "")
    sys.exit(1 if failed else 0)
