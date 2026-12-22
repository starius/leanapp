// Launch Chromium with --remote-debugging-port=9222, then pass the static bundle URL.
import assert from 'node:assert/strict'
import { recordRequests } from './cdp-requests.mjs'
const url = process.argv[2]
if (!url) throw new Error('usage: node web/tests/browser-smoke.mjs http://localhost:8000/ [--ui-only] [--clipboard]')
const devtools = process.env.LEAN_BROWSER_DEBUG_URL || 'http://localhost:9222'
// about:blank first: the bundle is opened once the page's and its workers' requests are recorded
const target = await fetch(`${devtools}/json/new?about:blank`, { method: 'PUT' }).then(r => r.json())
const socket = new WebSocket(target.webSocketDebuggerUrl)
await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject })
let nextId = 0
const pending = new Map(), requests = []
socket.onmessage = ({ data }) => {
  const message = JSON.parse(data)
  if (message.method === 'Network.requestWillBeSent') requests.push(message.params.request.url)
  if (message.id) {
    const p = pending.get(message.id)
    if (!p) return
    pending.delete(message.id); clearTimeout(p.timer)
    if (message.error) p.reject(new Error(message.error.message))
    else p.resolve(message.result)
  }
}
function call(method, params = {}) {
  const id = ++nextId
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => { pending.delete(id); reject(new Error(`Timed out: ${method}`)) }, 600000)
    pending.set(id, { resolve, reject, timer }); socket.send(JSON.stringify({ id, method, params }))
  })
}
async function evaluate(expression) {
  const result = await call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
  if (result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails))
  return result.result.value
}
let workerRequests
try {
  await call('Network.enable')
  workerRequests = await recordRequests(devtools, target, requests)
  await call('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false })
  await call('Page.navigate', { url })
  if (process.argv.includes('--startup-draft')) {
    // This option requires the documented dedicated test profile.
    await call('Page.addScriptToEvaluateOnNewDocument', { source: 'localStorage.removeItem("game_progress")' })
    await call('Page.reload')
  }
  for (let i = 0; i < 60; i++) {
    await new Promise(r => setTimeout(r, 500))
    let ready = false
    try { ready = await evaluate('crossOriginIsolated && document.body.innerText.includes("Natural Number Game") && [...document.images].some(image => image.complete && image.naturalWidth > 0)') }
    catch (error) { if (!/execution context|context was destroyed/i.test(error.message)) throw error }
    if (ready) break
    if (i === 59) throw new Error('Desktop catalog did not load')
  }
  assert.ok(await evaluate('crossOriginIsolated'))
  assert.ok(await evaluate('[...document.images].some(image => image.complete && image.naturalWidth > 0)'))
  const gameHref = await evaluate('[...document.querySelectorAll("a")].find(a => a.textContent === "Natural Number Game").href')
  assert.equal(new URL(gameHref).origin, new URL(url).origin)
  assert.equal(new URL(gameHref).pathname, new URL(url).pathname)
  assert.ok(new URL(gameHref).hash.startsWith('#/g/'), gameHref)
  await evaluate(`[...document.links].find(a => a.href === ${JSON.stringify(gameHref)}).click()`)
  for (let i = 0; i < 60; i++) {
    if (await evaluate('document.body.innerText.includes("Tutorial")')) break
    const error = await evaluate('document.body.innerText.includes("Something unexpected happened")')
    if (error || i === 59) throw new Error('Game page failed to render: ' + await evaluate('document.body.innerText'))
    await new Promise(r => setTimeout(r, 500))
  }
  if (process.argv.includes('--clipboard')) {
    await call('Browser.grantPermissions', { origin: new URL(url).origin, permissions: ['clipboardReadWrite', 'clipboardSanitizedWrite'] })
    await call('Page.bringToFront')
    await evaluate(`(() => {
      const fixture=document.createElement('div');fixture.id='clipboard-test';
      fixture.style.cssText='position:fixed;inset:0 auto auto 0;z-index:99999;background:white;color:black;padding:16px;font:16px Arial';
      fixture.innerHTML='<pre><code id="copy-code">  rw [h]&#10;rfl  </code></pre>'+
        '<div id="copy-goal" style="font-family:monospace"><span id="copy-goal-token">n : ℕ</span></div>'+
        '<button id="copy-button"><code>button action</code></button>'+
        '<a id="copy-link" href="#clipboard-test"><code>link action</code></a>'+
        '<div id="copy-tab" role="tab" style="font-family:monospace">tab action</div>'+
        '<input id="copy-input" value="editor text" style="font-family:monospace">'+
        '<div id="copy-editable" contenteditable="true" style="font-family:monospace">editable text</div>'+
        '<p id="copy-prose">ordinary text</p>'+
        '<code id="copy-cancelled">cancelled action</code>';
      document.body.append(fixture);
      document.getElementById('copy-link').onclick=event=>event.preventDefault();
      document.getElementById('copy-cancelled').onclick=event=>event.preventDefault();
    })()`)
    async function click(id) {
      const { x, y } = await evaluate(`(()=>{const r=document.getElementById(${JSON.stringify(id)}).getClientRects()[0];return{x:r.x+4,y:r.y+r.height/2}})()`)
      await call('Input.dispatchMouseEvent', { type: 'mousePressed', button: 'left', clickCount: 1, x, y })
      await call('Input.dispatchMouseEvent', { type: 'mouseReleased', button: 'left', clickCount: 1, x, y })
    }
    async function copied(expected) {
      for (let i = 0; i < 40; i++) {
        if (await evaluate('navigator.clipboard.readText()') === expected) return
        await new Promise(r => setTimeout(r, 50))
      }
      assert.equal(await evaluate('navigator.clipboard.readText()'), expected)
    }
    const command = ['rw [h]', 'rfl'].join(String.fromCharCode(10))
    await evaluate('navigator.clipboard.writeText("before")')
    await click('copy-code'); await copied(command)
    assert.ok(await evaluate('document.getElementById("copy-code").classList.contains("lean-offline-copied")'))
    assert.equal(await evaluate('document.querySelector(".lean-offline-copy-notice:not([hidden])").textContent'), 'Copied')
    await new Promise(r => setTimeout(r, 1000))
    await click('copy-goal-token'); await copied('n : ℕ')
    await new Promise(r => setTimeout(r, 700))
    assert.ok(await evaluate('!!document.querySelector(".lean-offline-copy-notice:not([hidden])")'), 'another copy must restart the notice timer')
    await new Promise(r => setTimeout(r, 1000))
    assert.ok(await evaluate('document.querySelector(".lean-offline-copy-notice").hidden'), 'copy notice must disappear')
    for (const id of ['copy-button', 'copy-link', 'copy-tab', 'copy-input', 'copy-editable', 'copy-prose', 'copy-cancelled']) {
      await evaluate('getSelection().removeAllRanges();navigator.clipboard.writeText("unchanged")')
      await click(id)
      await new Promise(r => setTimeout(r, 100))
      await copied('unchanged')
    }
    await evaluate(`(() => {
      const range=document.createRange();range.selectNodeContents(document.getElementById('copy-code'));
      getSelection().removeAllRanges();getSelection().addRange(range);
      document.getElementById('copy-code').click();
    })()`)
    await new Promise(r => setTimeout(r, 100))
    await copied('unchanged')
    assert.equal(await evaluate('getSelection().isCollapsed'), false)
    await evaluate(`getSelection().removeAllRanges();Object.defineProperty(navigator.clipboard,'writeText',{configurable:true,value:()=>Promise.reject(new DOMException('Test denied write','NotAllowedError'))})`)
    await click('copy-code'); await copied(command)
    await evaluate(`delete navigator.clipboard.writeText;document.getElementById('clipboard-test').remove()`)
    console.log('Real clipboard: code, goal text, preserved selection/controls and denied-API fallback passed.')
  }
  // Exercise the same-origin API shim directly; the proof still runs in a real worker.
  if (!process.argv.includes('--ui-only') && !process.argv.includes('--ui-proof-only')) {
    const result = await evaluate(`(async () => {
      const start = await fetch('/api/lean/start/leanprover-community/nng4', {method:'POST'}).then(r=>r.json());
      const check = async (tactics, level = 1) => {
        const response = await fetch('/api/lean/instances/'+start.id+'/check', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({world:'Tutorial',level,difficulty:2,inventory:[],tactics,hovers:true})});
        const result=await response.json(); if(!response.ok)throw new Error(result.error); return result;
      };
      return {empty:await check([]),wrong:await check(['exact True.intro']),solved:await check(['rfl']),next:await check(['rw [h]','rfl'],2)};
    })()`)
    assert.ok(result.empty.steps[0].goals.length)
    assert.equal(result.empty.completed, false)
    assert.equal(result.wrong.completed, false)
    assert.ok(result.wrong.steps.some(s => s.diagnostics.some(d => d.severity === 1)))
    assert.equal(result.solved.completed, true)
    assert.equal(result.next.completed, true)
    console.log('Real Lean: initial goals, wrong proof and completed proofs across two levels passed.')
  }
  if (process.argv.includes('--ui-proof') || process.argv.includes('--ui-proof-only')) {
    const draft = process.argv.includes('--startup-draft')
    if (draft) await evaluate(`(() => {
      const fetch=window.fetch;
      window.fetch=async function(input,options) {
        const url=typeof input==='string'?input:input.url;
        const path=new URL(url,location.href).pathname;
        if (path.startsWith('/api/lean/instances/') && path.endsWith('/check') && !window.draftCheckHeld) {
          window.draftCheckHeld=true;
          await new Promise(resolve=>window.releaseDraftCheck=resolve);
        }
        return fetch.call(this,input,options);
      };
    })()`)
    await evaluate('location.hash="/g/leanprover-community/nng4/tutorial/1"')
    if (draft) {
      for (let i = 0; i < 100; i++) {
        if (await evaluate('window.draftCheckHeld && !!document.querySelector("textarea:not([disabled])")')) break
        if (i === 99) throw Error('Draft input is not available during startup')
        await new Promise(r => setTimeout(r, 100))
      }
      assert.ok(await evaluate('document.querySelector("textarea").closest("form").querySelector("button[type=submit]").disabled'))
      await evaluate('document.querySelector("textarea").focus()')
      await call('Input.insertText', { text: 'rfl' })
      await call('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Enter', code: 'Enter' })
      await call('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Enter', code: 'Enter' })
      await evaluate('document.querySelector("textarea").closest("form").requestSubmit()')
      assert.equal(await evaluate('document.querySelector("textarea").value'), 'rfl')
      assert.deepEqual(await evaluate('JSON.parse(localStorage.getItem("game_progress"))?.games?.["g/leanprover-community/nng4"]?.data?.Tutorial?.[1]?.proof ?? []'), [])
      await evaluate('window.releaseDraftCheck()')
    }
    let retried = false
    for (let i = 0; i < 6000; i++) {
      if (await evaluate('!!document.querySelector("textarea:not([disabled])") && !document.querySelector("textarea").closest("form").querySelector("button[type=submit]").disabled')) break
      if (!retried) retried = await evaluate(`(() => {
        if (!document.body.innerText.includes('Level completed!')) return false;
        const button=document.querySelector('button[title="Retry proof from here"]');
        if (!button) return false; button.click(); return true;
      })()`)
      if (i === 5999) throw new Error('Game input never became ready: '+await evaluate('document.body.innerText'))
      await new Promise(r => setTimeout(r, 100))
    }
    if (draft) {
      assert.equal(await evaluate('document.querySelector("textarea").value'), 'rfl', 'initial goals must preserve the draft')
    } else {
      await evaluate('(()=>{const input=document.querySelector("textarea:not([disabled])");input.focus();input.setSelectionRange(0,input.value.length)})()')
      await call('Input.insertText', {text:'rfl'})
    }
    await evaluate('document.querySelector("textarea:not([disabled])").closest("form").requestSubmit()')
    for (let i = 0; i < 600; i++) {
      if (await evaluate('document.body.innerText.includes("Level completed!")')) break
      if (i === 599) throw new Error('Proof completion was not rendered: '+await evaluate('document.body.innerText'))
      await new Promise(r => setTimeout(r, 100))
    }
    const progress = await evaluate('JSON.parse(localStorage.getItem("game_progress")).games["g/leanprover-community/nng4"].data.Tutorial[1]')
    assert.equal(progress.completed, true)
    assert.deepEqual(progress.proof, ['rfl'])
    console.log('Desktop proof input, completion rendering and saved progress passed.')
  }
  // first every worker's setup, whose requests may still arrive
  assert.deepEqual(await workerRequests.failures(), [], 'Some workers could not be observed')
  const external = requests.filter(request => /^https?:/.test(request) && new URL(request).origin !== new URL(url).origin)
  assert.deepEqual(external, [], 'Application requested an external resource')
  console.log('Desktop catalog, images, subpath links and browser isolation passed.')
} finally {
  workerRequests?.close()
  socket.close()
  for (const p of pending.values()) { clearTimeout(p.timer); p.reject(new Error('Test ended')) }
  await fetch(`${devtools}/json/close/${target.id}`)
}
