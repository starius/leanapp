// Inspect source-based expectations, then verify actual catalog and inventory navigation.
// node web/tests/browser-course-content.mjs BUNDLE_URL EXPECTATIONS.json REPORT.json
import assert from 'node:assert/strict'
import {readFile,writeFile,mkdir} from 'node:fs/promises'
import {dirname,join} from 'node:path'
const [base,expectationsPath,reportPath='browser-course-content-results.json']=process.argv.slice(2)
const catalogCount=(await fetch(new URL('runtime.json',base)).then(r=>r.json())).games.length
const expected=JSON.parse(await readFile(expectationsPath,'utf8'))
await mkdir(dirname(reportPath),{recursive:true})
const debug=process.env.LEAN_BROWSER_DEBUG_URL||'http://localhost:9227'
const tab=await fetch(debug+'/json/new?'+encodeURIComponent(base),{method:'PUT'}).then(r=>r.json())
const ws=new WebSocket(tab.webSocketDebuggerUrl);await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject})
let id=0;const pending=new Map()
ws.onmessage=({data})=>{const m=JSON.parse(data);if(m.id){const p=pending.get(m.id);pending.delete(m.id);if(m.error)p?.reject(Error(m.error.message));else p?.resolve(m.result)}}
const call=(method,params={})=>new Promise((resolve,reject)=>{const n=++id;pending.set(n,{resolve,reject});ws.send(JSON.stringify({id:n,method,params}))})
const evaluate=async expression=>{const r=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value}
async function ready(text){for(let i=0;i<120;i++){await new Promise(r=>setTimeout(r,500));try{if(await evaluate(`crossOriginIsolated && document.querySelectorAll('[data-group] article').length===${catalogCount} && document.body.innerText.includes(${JSON.stringify(text)})`))return}catch{} }throw Error('Catalog not ready: '+text)}
try{
 await call('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false})
 await ready('Natural Number Game')
 const dictionaries=await evaluate(`(async()=>{
 const expectations=${JSON.stringify(expected)};const report=[];
 const games=await fetch('/api/games').then(r=>r.json());
 for(const entry of expectations){
  const game=games.find(g=>(g.owner+'/'+g.repo).toLowerCase()===entry.game.toLowerCase());
  if(!game)throw Error('Missing catalog game: '+entry.game);
  const info=await fetch('/api/data/'+entry.game+'/game').then(r=>r.json());
  if(JSON.stringify(Object.entries(info.worldSize).sort())!==JSON.stringify(Object.entries(entry.world_sizes).sort()))throw Error('World sizes: '+entry.game);
  for(const world of Object.keys(entry.world_sizes))if(!info.worlds.nodes[world].title||!info.worlds.nodes[world].introduction)throw Error('Missing world metadata: '+entry.game+'/'+world);
  if(JSON.stringify([...game.tile.languages].sort())!==JSON.stringify(['de','en','es','fr','it','ko','pt-BR','ru','uk','zh'].sort()))throw Error('Languages: '+entry.game);
  for(const lang of Object.keys(entry.titles)){
   const texts=await fetch('/api/i18n/'+entry.game+'/'+lang).then(r=>r.json());
   if(Object.keys(texts).length!==entry.entries)throw Error('Dictionary coverage: '+entry.game+'/'+lang);
   if(texts[entry.title]!==entry.titles[lang])throw Error('Title translation: '+entry.game+'/'+lang);
   if(Object.values(texts).some(t=>t.includes('�')||t.includes('⁇')))throw Error('Corrupt glyph: '+entry.game+'/'+lang);
   report.push({game:entry.game,language:lang,entries:Object.keys(texts).length});
  }
 }
 return report;
 })()`)
 for(const lang of ['ru','uk']){
  await call('Page.navigate',{url:new URL('?lang='+lang,base).href})
  await ready(expected[0].titles[lang])
  for(const e of expected){
   const rendered=await evaluate(`(()=>{const tile=[...document.links].find(a=>new URL(a.href).hash.toLowerCase()==='#/g/'+${JSON.stringify(e.game.toLowerCase())})?.closest('article');return tile?.innerText||''})()`)
   assert.ok(rendered.includes(e.titles[lang]),'Rendered title: '+e.game+'/'+lang)
  }
 }
 for(const e of expected){
  await evaluate(`(()=>{[...document.links].find(a=>new URL(a.href).hash.toLowerCase()==='#/g/'+${JSON.stringify(e.game.toLowerCase())}).closest('article').scrollIntoView({block:'center'});})()`)
  await new Promise(r=>setTimeout(r,200));const image=await call('Page.captureScreenshot',{format:'png'})
  await writeFile(join(dirname(reportPath),e.game.split('/')[1]+'-cover.png'),Buffer.from(image.data,'base64'))
 }
 const categories=[];
 for(const lang of ['ru','uk'])for(const e of expected.filter(e=>Object.keys(e.categories).length)){
  await call('Page.navigate',{url:new URL('?lang='+lang+'#/g/'+e.game,base).href});
  for(let i=0;i<120;i++){await new Promise(r=>setTimeout(r,100));try{if(await evaluate('document.body.innerText.includes('+JSON.stringify(e.titles[lang])+')'))break}catch{}if(i===119)throw Error('Game title did not load');}
  const label=lang==='ru'?'Теоремы':'Теореми';
  for(let i=0;i<120;i++){
   await new Promise(r=>setTimeout(r,250));
   try{if(await evaluate(`(()=>{const tab=[...document.querySelectorAll('button')].find(b=>b.textContent.trim()===${JSON.stringify(label)});if(tab){tab.click();return true}return false})()`))break}catch{}
   if(i===119)throw Error('Theorem tab not rendered: '+e.game+'/'+lang);
  }
  if(e.single_category_entry){
   let visible=false;for(let i=0;i<100;i++){await new Promise(r=>setTimeout(r,100));visible=await evaluate(`(()=>{const b=[...document.querySelectorAll('button')].find(b=>b.textContent.trim()===${JSON.stringify(e.single_category_entry)});return !!b})()`);if(visible)break;}assert.ok(visible,'Single Rules inventory is visible');
   categories.push({game:e.game,language:lang,category:Object.keys(e.categories[lang])[0],label:Object.values(e.categories[lang])[0],single_category_automatically_shown:true,selector_visible:false});
   continue;
  }
  for(const [raw,text] of Object.entries(e.categories[lang])){
   let found=false;
   for(let i=0;i<40;i++){
    await new Promise(r=>setTimeout(r,100));
    found=await evaluate(`(()=>{const tab=[...document.querySelectorAll('button')].find(b=>b.textContent.trim()===${JSON.stringify(text)}&&b.classList.contains('border-b-4'));if(!tab)return false;tab.click();return true})()`);
    if(found)break;
   }
   assert.ok(found,'Translated inventory category: '+e.game+'/'+lang+'/'+raw);
   await new Promise(r=>setTimeout(r,100));
   assert.ok(await evaluate(`(()=>{const tab=[...document.querySelectorAll('button')].find(b=>b.textContent.trim()===${JSON.stringify(text)}&&b.classList.contains('border-b-4'));return tab?.classList.contains('border-primary')})()`),'Category selection: '+raw);
   categories.push({game:e.game,language:lang,category:raw,label:text,selected:true});
  }
 }
 await writeFile(reportPath,JSON.stringify({dictionaries,categories,rendered_title_languages:['ru','uk'],catalog_tiles:catalogCount},null,2)+'\n')
 console.log('Exact dictionary/world coverage and RU/UK titles passed; category selections remain usable after switching games.')
}finally{ws.close();await fetch(debug+'/json/close/'+tab.id)}
