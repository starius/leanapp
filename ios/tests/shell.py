#!/usr/bin/env python3
"""The iPhone app on Linux: its pages in WebKit with the app's address scheme, and its engine.

  shell.py --pages DIR --bundles DIR --data DIR --lib liblean-offline.so [--script FILE.js] [--size WxH]
           [--screenshots DIR]

It does what ios/app/main.mm does, also with --script (see pages.js).
"""
import argparse
import json
import mimetypes
import os
import sys
import time
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("WebKit", "6.0")
from gi.repository import Gio, GLib, Gtk, WebKit  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from engine import Engine  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
for name in ("pages", "bundles", "data", "lib"):
    ap.add_argument("--" + name, type=Path, required=True)
ap.add_argument("--script", type=Path)
ap.add_argument("--screenshots", type=Path)
ap.add_argument("--start", default="leanoffline://app/index.html")
ap.add_argument("--size", default="390x700")
ap.add_argument("--timeout", type=int, default=600)
args = ap.parse_args()
for name in ("pages", "bundles", "data", "lib", "script", "screenshots"):  # the engine changes the working folder
    if getattr(args, name):
        setattr(args, name, getattr(args, name).resolve())
width, height = map(int, args.size.split("x"))
TYPES = {".mjs": "text/javascript", ".js": "text/javascript", ".lean": "text/plain", ".md": "text/plain"}
args.data.mkdir(parents=True, exist_ok=True)
loop = GLib.MainLoop()
saved, copied, state = [], [], {}
runs = 0
status = 1


def say(*text):
    print(*text, flush=True)


# === the engine ===

def on_event(event):
    if event["type"] == "log":
        say("  [engine]", event["text"].rstrip()[:300])
    GLib.idle_add(send, event)


def send(event):
    view.evaluate_javascript(f"globalThis.leanOfflineEvent?.({json.dumps(event)})", -1, None, None, None, None)
    return False


engine = Engine(args.lib, args.bundles, args.data, on_event)


def on_message(_, value):
    body = json.loads(value.to_json(0))
    kind = body["type"]
    if kind == "start":
        engine.keep_only(body["allBundles"])
        engine.start(body["worker"], body["bundles"], body["leanPath"], body["options"], body["directory"])
    elif kind == "send":
        engine.send(body["worker"], body["text"])
    elif kind == "stop":
        engine.stop(body["worker"])
    elif kind == "copy":
        copied.append(body["text"])
    elif kind == "save":
        saved.append({"name": body["name"], "text": body["text"]})
    elif kind == "keep-storage":
        (args.data / "storage-copy.json").write_text(body["text"])
    elif kind == "screenshot":
        screenshot(body["name"])
    else:
        say("unknown message", body)


# === the pages ===

def on_request(request):
    path = request.get_path() or "/"
    file = args.pages / path.lstrip("/")
    if file.is_dir():
        file /= "index.html"
    data = file.read_bytes() if file.is_file() and ".." not in path else None
    if data is None:
        say("  [404]", path)
    kind = TYPES.get(file.suffix) or mimetypes.guess_type(file.name)[0] or "application/octet-stream"
    stream = Gio.MemoryInputStream.new_from_bytes(GLib.Bytes.new(data or b""))
    response = WebKit.URISchemeResponse.new(stream, len(data or b""))
    response.set_content_type(kind + ("; charset=utf-8" if kind.startswith("text/") else ""))
    response.set_status(200 if data is not None else 404, None)
    request.finish_with_response(response)


def screenshot(name):
    if not args.screenshots:
        return
    args.screenshots.mkdir(parents=True, exist_ok=True)

    def done(v, result):
        v.get_snapshot_finish(result).save_to_png(str(args.screenshots / f"{name}.png"))
    view.get_snapshot(WebKit.SnapshotRegion.VISIBLE, WebKit.SnapshotOptions.NONE, None, done)


def on_load(v, event):
    if event != WebKit.LoadEvent.FINISHED:
        return
    global runs
    manager.remove_all_scripts()
    say("page", v.get_uri())
    runs += 1
    run = runs
    if not args.script:
        return
    body = f"""
      const state = {json.dumps(state)}, saved = {json.dumps(saved)}, copied = {json.dumps(copied)}
      return JSON.stringify(await (async () => {{ {args.script.read_text()} }})())"""

    def done(w, res):
        global status
        try:
            answer = w.call_async_javascript_function_finish(res)
        except GLib.Error as e:
            GLib.timeout_add_seconds(10, failed, run, e.message)  # unless the page went away
            return
        answer = json.loads(answer.to_string())
        state.update(answer["state"])
        if answer.get("result"):
            say("result:", answer["result"])
            status = 0
            loop.quit()
    v.call_async_javascript_function(body, -1, None, None, None, None, done)


def failed(run, message):
    if run == runs:
        say("FAIL", message)
        loop.quit()


context = WebKit.WebContext.get_default()
context.register_uri_scheme("leanoffline", on_request)
manager = WebKit.UserContentManager()
manager.register_script_message_handler("leanOffline", None)
manager.connect("script-message-received::leanOffline", on_message)
copy = args.data / "storage-copy.json"
if copy.exists():  # restoreScript in main.mm
    manager.add_script(WebKit.UserScript.new(
        f"if (!localStorage.length) for (const [key, value] of Object.entries({copy.read_text()})) localStorage.setItem(key, value)",
        WebKit.UserContentInjectedFrames.TOP_FRAME, WebKit.UserScriptInjectionTime.START, None, None))
settings = WebKit.Settings(enable_write_console_messages_to_stdout=True, enable_developer_extras=True)
session = WebKit.NetworkSession.new(str(args.data / "webkit"), str(args.data / "webkit-cache"))
view = WebKit.WebView(user_content_manager=manager, settings=settings, network_session=session)
view.connect("load-changed", on_load)
view.connect("load-failed", lambda v, e, uri, error: say("load failed", uri, error.message))
view.connect("web-process-terminated", lambda v, reason: say("the pages' process ended", reason))
Gtk.init()
window = Gtk.Window(default_width=width, default_height=height, decorated=False)
window.set_child(view)
window.present()
view.load_uri(args.start)


def too_long():
    say("FAIL: no result in time")
    screenshot("too-long")
    GLib.timeout_add_seconds(3, loop.quit)


if args.script:
    GLib.timeout_add_seconds(args.timeout, too_long)
window.connect("close-request", lambda w: loop.quit())
start = time.monotonic()
loop.run()
say(f"{time.monotonic() - start:.0f} s")
sys.stdout.flush()
os._exit(status)
