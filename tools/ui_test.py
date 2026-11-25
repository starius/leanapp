#!/usr/bin/env python3
"""UI-level checks on a device where the app is installed and prepared (see device_test.py):
types a tactic into the level's input, executes it, and triggers the save export."""
import json, subprocess, sys, time
sys.path.insert(0, ".")
from device_test import DevTools, adb, PKG

S = "127.0.0.1:5555"


def shot(name):
    with open(f"shots/{name}.png", "wb") as f:
        f.write(subprocess.run(["adb", "-s", S, "exec-out", "screencap", "-p"],
                               stdin=subprocess.DEVNULL, capture_output=True).stdout)


adb(S, "shell", "am", "start", "-n", f"{PKG}/.MainActivity")
time.sleep(4)
dt = DevTools(S)
dt.eval("localStorage.setItem('i18nextLng','en'); location.href='/g/leanprover-community/nng4/tutorial/1'; true")
time.sleep(8)
dt = DevTools(S)
TYPE = r"""
(async (text) => {
  const input = document.querySelector('input[type=text], textarea, [contenteditable=true]')
  if (!input) return 'no input: ' + document.body.innerHTML.slice(0, 300)
  input.focus()
  if (input.isContentEditable) {
    document.execCommand('insertText', false, text)
  } else {
    const setter = Object.getOwnPropertyDescriptor(input.__proto__, 'value').set
    setter.call(input, text)
    input.dispatchEvent(new Event('input', {bubbles: true}))
  }
  await new Promise(r => setTimeout(r, 300))
  const btn = [...document.querySelectorAll('button')].find(b => /Execute|Ausführen/.test(b.innerText))
  if (!btn) return 'no button'
  btn.click()
  return 'clicked ' + input.tagName
})
"""
print(dt.eval(TYPE + "('rfl')"))
time.sleep(12)
shot("05-after-rfl")
txt = dt.eval("document.body.innerText")
print("after rfl:", txt[-600:].replace("\n", " | "))
prog = dt.eval("JSON.stringify(Object.keys(localStorage))")
print("localStorage keys:", prog)
# save export: the same download the client's "download progress" link triggers
adb(S, "logcat", "-c")
print(dt.eval("""(() => { const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify({test: 'ü∀'})], {type: 'application/json'}));
  a.download = 'leangame-test.json'; a.click(); return 'ok' })()"""))
time.sleep(4)
shot("06-save-dialog")
print([l for l in adb(S, "logcat", "-d").splitlines() if "CREATE_DOCUMENT" in l or "documentsui" in l.lower()][:3])
adb(S, "shell", "input", "keyevent", "KEYCODE_BACK")
