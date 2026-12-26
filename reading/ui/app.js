'use strict';
const KEY='lean-reader-v1', DAY=86400000;
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)];
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// The notebook's rules, from notebook.js.
let COURSE_REVISION, lessons, validate, merge, freshRecord, validPlacement, isAnswered, isCorrect, blankNotebook, completedLessons;
// The stored notebook as this page last read or wrote it. The import dialog or another tab may
// change it: then this page is stale. `unsaved`: storage refused the last changes (it is full).
let stored=null, stale=false, unsaved=false;
let data, lang, progress, route='learn', active=null, stage='read', selected=null, feedback=null, opened=new Set(), openWorlds=new Set(), inventoryFilter='all', overlayReturn=null, lastFocus=null, modalScroll=null, exerciseIndex=0, typedAnswer='';
function requestedLanguage(){
 const desired=new URL(location.href).searchParams.get('lang');
 return data.locales.includes(desired)?desired:null;
}
function catalogLanguage(){
 try{const saved=localStorage.getItem('i18nextLng');return data.locales.includes(saved)?saved:null;}catch{return null;}
}
function useCourse(course){
 data=course;const rules=leanReaderNotebook(course);
 ({COURSE_REVISION,lessons,validate,merge,freshRecord,validPlacement,isAnswered,isCorrect}=rules);blankNotebook=rules.blank;completedLessons=rules.summary;
}
function blank(){return blankNotebook(requestedLanguage()||catalogLanguage()||data.locales.find(l=>navigator.language.toLowerCase()===l.toLowerCase()||navigator.language.toLowerCase().startsWith(l.toLowerCase()+'-'))||'en');}
function placement(e){return typedAnswer||'-'.repeat(e.items.length);}
function currentExercise(){return active.exercises[exerciseIndex];}
function exerciseRecord(){return record(active.id).exercises[currentExercise().id];}
function remember(){const r=exerciseRecord();r.selected=selected;r.answer=typedAnswer;r.checked=feedback?.correct??null;progress.last={id:active.id,stage,exerciseId:currentExercise().id};save();}
// Where the reader was: the course's main page keeps its place and its open worlds and chapters, also
// when the app shows something else in between. A browser loads this page again after the console:
// then the page itself comes back as it was. In the app this page stays behind the console, unless
// Android ends the app meanwhile: only local storage is left then, forgotten once the page is seen.
const VIEW='lean-reader-view', RETURN='lean-reader-return';
const returnStorage=()=>window.LeanBridge?localStorage:sessionStorage;
let homeScroll=null,viewRead=false;
function onHome(){return route==='learn'&&!active&&!!$('.course-grid');}
function pageScroll(){return modalScroll?.y??scrollY;}
function keepView(){
 if(!viewRead)return; // still loading: the place from before is not known here yet
 if(onHome())homeScroll=pageScroll();
 try{localStorage.setItem(VIEW,JSON.stringify({scroll:homeScroll,opened:[...opened],openWorlds:[...openWorlds]}));}catch{}
}
function readView(){
 viewRead=true;
 try{
  const view=JSON.parse(localStorage.getItem(VIEW))||{},names=list=>new Set(Array.isArray(list)?list.filter(x=>typeof x==='string'):[]);
  homeScroll=Number.isFinite(view.scroll)?view.scroll:null;opened=names(view.opened);openWorlds=names(view.openWorlds);
 }catch{}
}
// The main page where it was left; the lesson just read is in sight, also after the arrows.
function homePlace(lesson){
 instantScroll(0,homeScroll??0);
 const link=lesson&&$(`.lesson-link[data-lesson="${lesson.id}"]`);if(!link?.getClientRects().length)return;
 const box=link.getBoundingClientRect(),bar=$('.bottom-nav').getBoundingClientRect().height;
 if(box.top<0||box.bottom>innerHeight-bar)instantScroll(0,scrollY+box.top-(innerHeight-box.height)/2);
}
window.addEventListener('pagehide',keepView);
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='hidden')keepView();else if(window.LeanBridge&&viewRead)takeReturn();});
function instantScroll(x,y){const root=document.documentElement,previous=root.style.scrollBehavior;root.style.scrollBehavior='auto';window.scrollTo(x,y);root.style.scrollBehavior=previous;}
// Never writes this page's older copy over what another page has stored: it reads that instead.
// Changes that could not be saved exist only here, so they are merged with it.
function save(){
 try{
  if(stale||(localStorage.getItem(KEY)??null)!==stored){stale=true;if(!unsaved)return readAgain();takeStored();}
  const text=JSON.stringify(progress);localStorage.setItem(KEY,text);stored=text;unsaved=false;
 }catch(e){unsaved=true;toast(tr('storageFail'));}
 window.onbeforeunload=unsaved?event=>event.preventDefault():null;
}
function readAgain(){if(stale&&document.visibilityState==='visible'){if(unsaved)save();else location.reload();}}
function takeStored(){
 const text=localStorage.getItem(KEY)??null;let theirs=null;
 try{theirs=text&&validate(JSON.parse(text));}catch(e){}
 if(theirs)progress=merge(progress,theirs);
 stored=text;stale=false;
 // The open note continues from the merged text: typing on must not drop the other half.
 const open=$('.reflection'),note=progress.notes[active?.id]??'';if(open&&open.value!==note)open.value=note;
}
// A backup while storage is full: the app's export dialog would not know the unsaved changes.
// The file is like the dialog's (client/zzzz-progress-whole-app.patch), with all games.
async function exportUnsaved(){
 let games={};try{games=JSON.parse(localStorage.getItem('game_progress'))?.games??{};}catch(e){}
 const sessions=await consoleSessions().catch(e=>{console.error(e);return [];});
 const now=new Date().toISOString(),file={format:'lean-offline-progress',version:1,exported:now,games:{...games,'lean-reader':progress,...(sessions.length&&{'lean-console':{format:'lean-console',version:1,sessions}})}};
 const a=document.createElement('a'),url=URL.createObjectURL(new Blob([JSON.stringify(file)],{type:'application/json'}));
 a.href=url;a.download=`lean-progress-${now.slice(0,10)}.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),10000);
}
// The current session is with the console's engine: the app's, or web/runtime/console.mjs.
async function consoleSessions(){
 const {allSessions}=await import('../console-sessions.js');
 return allSessions(window.LeanBridge?await fetch('/api/console').then(r=>r.json()):JSON.parse(localStorage.getItem('lean-offline-desktop-console-v1')));
}
function tr(k){return data.ui[lang][k]??data.ui.en[k]??k;}
function text(v){return typeof v==='string'?v:(v?.[lang]??v?.en??'');}
function record(id){return progress.lessons[id]||=freshRecord(lessons.find(l=>l.id===id));}
function toast(message){const node=$('#toast');node.textContent=message;node.classList.add('visible');clearTimeout(toast.timer);toast.timer=setTimeout(()=>node.classList.remove('visible'),3800);}
function icon(name){const paths={learn:'M3 4h6q3 0 3 3v14q-2-3-5-3H3zM21 4h-6q-3 0-3 3v14q2-3 5-3h4z',inventory:'M4 7h16v14H4zM3 3h18v4H3zM9 11h6',review:'M3 10a9 9 0 1 1 2 8M3 3v7h7M12 7v5l3 2',settings:'M4 6h16M4 12h16M4 18h16M8 3v6M16 9v6M10 15v6'};return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[name]||paths.learn}"/></svg>`;}
function art(){return `<svg class="hero-art" viewBox="0 0 400 260" aria-hidden="true"><ellipse cx="213" cy="231" rx="157" ry="13" fill="#dfe6d5"/><path d="M70 50L251 25l30 194-181 22z" fill="#d9e9d0" stroke="#94b497" stroke-width="2"/><path d="M106 33l180 14-15 187-180-14z" fill="#fffcf0" stroke="#789c83" stroke-width="2"/><path d="M122 68l125 10M120 97l96 8M117 126l81 7M113 180l90 7" stroke="#d6ddc9" stroke-width="4" stroke-linecap="round"/><text x="129" y="157" font-family="Georgia,serif" font-size="35" fill="#296c58">P → Q</text><circle cx="278" cy="137" r="42" fill="#e6ae7e" stroke="#b67c52" stroke-width="2"/><path d="M260 137l13 12 23-27" fill="none" stroke="#fff9e8" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/><path d="M315 53l16-8 11 23-16 8z" fill="#daae72"/><path d="M326 76l16-8-63 126-15 7z" fill="#cf865b"/><path d="M264 201l4-19 11 12z" fill="#264f46"/><path d="M54 139l6 10 11 2-8 8 1 12-10-6-10 5 2-11-8-9 12-1z" fill="#e6b87a"/><path d="M335 185l4 7 9 2-7 6 1 8-7-4-8 4 2-8-6-7 8-1z" fill="#94b996"/></svg>`;}
function languageSelect(){return `<select class="language" aria-label="${esc(tr('language'))}" data-language>${data.locales.map(l=>`<option value="${l}" ${l===lang?'selected':''}>${esc(data.ui[l].languageName)}</option>`).join('')}</select>`;}
// The app's start page. Its dialogs export and import the notebook together with the games.
function appLink(dialog){return `../?lang=${encodeURIComponent(lang)}${dialog?'&amp;progress='+dialog:''}`;}
function frame(content, tab=route){
 document.documentElement.lang=lang;document.title=tr('courseName');document.body.classList.toggle('font-large',progress.size==='large');
 $('#app').innerHTML=`<a class="skip" href="#main">${tr('skip')}</a><div class="shell"><header class="topbar"><button class="brand" data-route="learn"><span class="mark" aria-hidden="true">L</span>${tr('courseName')}</button><div class="top-actions">${active?`<button class="quiet" data-open-inventory>${tr('inventory')}</button>`:''}${languageSelect()}</div></header><main id="main">${content}</main></div><nav class="bottom-nav" aria-label="${esc(tr('courseName'))}">${['learn','inventory','review','settings'].map(t=>`<button class="nav-item ${tab===t?'active':''}" data-route="${t}" ${tab===t?'aria-current="page"':''}>${icon(t)}<span>${tr(t)}</span></button>`).join('')}</nav>`;
 bind();
}
function nextLesson(){return lessons.find(l=>l.id===progress.last?.id)||lessons.find(l=>!l.optional&&!progress.lessons[l.id]?.complete)||lessons.find(l=>!l.optional);}
function completed(){return completedLessons(progress).lessons;}
function showHome(){active=null;route='learn';save();let next=nextLesson();
 frame(`<p class="reader-games"><a class="quiet" data-games href="${appLink()}">← ${esc(tr('games'))}</a></p><section class="hero"><div><div class="eyebrow">${tr('tagline')}</div><h1>${esc(tr('hero')).replace(/\n/g,'<br>')}</h1><p>${tr('intro')}</p><div class="button-row"><button class="primary" data-lesson="${next.id}" ${progress.last?.id===next.id?'data-resume':''}>${progress.last||completed()?tr('continue'):tr('start')} <span aria-hidden="true">→</span></button><button class="secondary" data-route="inventory">${tr('inventory')}</button></div></div>${art()}</section><div class="stats"><div><strong>${completed()} <small>/ ${lessons.filter(l=>!l.optional).length}</small></strong><span>${tr('completed')}</span></div><div><strong>${progress.seen.length}</strong><span>${tr('termsSeen')}</span></div><div><strong>100%</strong><span>${tr('offline')}</span></div></div><div class="section-title"><h2>${tr('course')}</h2><p class="muted">${tr('courseSub')}</p></div>${completed()===lessons.filter(l=>!l.optional).length?`<p class="feedback">${tr('courseEnd')}</p>`:''}${data.worlds.map((w,i)=>worldSection(w,i,next)).join('')}<p class="small-note">${tr('outcome')}</p>`);
}
function worldSection(w,i,next){
 const chapters=data.chapters.filter(c=>c.world===w.id),all=chapters.flatMap(c=>c.lessons),done=all.filter(l=>progress.lessons[l.id]?.complete).length;
 const open=openWorlds.has(w.id)||(!openWorlds.has('-'+w.id)&&all.some(l=>l.id===next.id));
 return `<section class="world"><h3 class="world-heading"><button class="world-head" data-world="${w.id}" aria-expanded="${open}" aria-controls="world-${w.id}"><span class="world-copy"><span class="eyebrow">${tr(w.optional?'optionalWorld':'world')}${w.optional?'':' '+(i+1)}</span><span class="world-title">${esc(text(w.title))}</span><span class="world-summary">${esc(text(w.summary))}</span><span class="chapter-progress"><span class="track"><div style="width:${done/all.length*100}%"></div></span><small>${done}/${all.length}</small></span></span><span class="world-sign" aria-hidden="true">${open?'−':'+'}</span></button></h3><div class="course-grid" id="world-${w.id}" ${open?'':'hidden'}>${chapters.map(c=>chapterCard(c,c.optional?-1:data.chapters.indexOf(c),next)).join('')}</div></section>`;
}
function chapterCard(c,i,next){const done=c.lessons.filter(l=>progress.lessons[l.id]?.complete).length;const open=opened.has(c.id)||c.lessons.some(l=>l.id===next.id);return `<article class="chapter"><button class="chapter-head" data-chapter="${c.id}" aria-expanded="${open}" aria-controls="list-${c.id}"><span class="chapter-number">${i<0?'✦':String(i+1).padStart(2,'0')}</span><span class="chapter-copy"><h4>${esc(text(c.title))}</h4><p>${esc(text(c.summary))}</p><span class="chapter-progress"><span class="track"><div style="width:${done/c.lessons.length*100}%"></div></span><small>${done}/${c.lessons.length}</small></span></span><span aria-hidden="true">${open?'−':'+'}</span></button><ol class="lesson-list" id="list-${c.id}" ${open?'':'hidden'}>${c.lessons.map((l,j)=>`<li><button class="lesson-link ${progress.lessons[l.id]?.complete?'done':l.id===next.id?'current':''}" data-lesson="${l.id}"><span class="lesson-bullet">${progress.lessons[l.id]?.complete?'✓':j+1}</span><span>${esc(text(l.title))}</span>${progress.lessons[l.id]?`<small class="question-count">${l.exercises.filter(e=>progress.lessons[l.id].exercises[e.id].complete).length}/${l.exercises.length}</small>`:''}</button></li>`).join('')}</ol></article>`;}
function rich(s){return esc(s).replace(/`([^`]+)`/g,'<code class="inline-code">$1</code>');}
function prose(s){return esc(s).split(/\n\n/).map(p=>`<p>${p.replace(/`([^`]+)`/g,'<code class="inline-code">$1</code>').replace(/\n/g,'<br>')}</p>`).join('');}
function codebox(code,label='code',run=''){return `<div class="codebox"><div class="codebar"><span>${tr(label)}</span><span class="code-actions">${run}<button class="copy" data-copy>${tr('copy')}</button></span></div><pre tabindex="0"><code>${esc(code)}</code></pre></div>`;}
// Runs an excerpt in the app's console, after the code of earlier lessons that it needs. `run` is
// from console_code.py; `what` finds it again: a lesson's 'run' or 'runProof', an exercise or a term.
function runButton(run,what,className='copy'){return run?`<button class="${className}" data-run="${esc(what)}" title="${esc(tr('runInConsole'))}"><span aria-hidden="true">▶ </span>${tr('console')}</button>`:'';}
async function openConsole(what){
 const [kind,id]=what.split(':'),term=kind==='term'?data.inventory.find(t=>t.id===id):null,source=term||active;
 const exercise=kind==='exercise'?active.exercises.find(e=>e.id===id):null;
 const run=exercise?exercise.run:term?term.run:active[kind],title=text(source.title);
 const commands=run.needs.map(key=>({text:data.setups[key],setup:true}));commands.push({text:run.code??(term?term.example:active.code)});
 const place={route:active?'lesson':route,lesson:active?.id,term:term?.id,scroll:pageScroll()},here=active;
 try{
  const {askToOpen}=await import('../console-sessions.js');
  // the reader went on to another page meanwhile
  if(active!==here||(!here&&route!==place.route)||(term&&!$(`[data-run="${CSS.escape(what)}"]`)))return;
  const from={kind:term?'term':'course',title};askToOpen({...from,url:location.href},{header:run.header||'',commands,origin:from});
  returnStorage().setItem(RETURN,JSON.stringify(place));
 }catch(e){console.error(e);return toast(tr('storageFail'));}
 keepView();
 // The app opens its console over this page; a browser goes to the console's page.
 location.href=window.LeanBridge?'/console':new URL('../console/index.html',location.href).href;
}
// The page as it was before the console, if this is the way back from there.
function takeReturn(){
 try{const value=returnStorage().getItem(RETURN);returnStorage().removeItem(RETURN);return JSON.parse(value);}catch{return null;}
}
function lessonTable(t){return t?`<div class="table-scroll" tabindex="0"><table class="info-table lesson-table"><thead><tr>${t.head.map(c=>`<th scope="col">${rich(text(c))}</th>`).join('')}</tr></thead><tbody>${t.rows.map(row=>`<tr>${row.map(c=>`<td>${rich(text(c))}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`:'';}
// The model reading and a hidden proof open with the last answered question. In a completed lesson they can be opened again.
function closingReading(l){return `${l.after?`<section class="after"><h3>${tr('afterTitle')}</h3><div class="prose">${prose(text(l.after))}</div></section>`:''}${l.proof?codebox(l.proof,'proofTitle',runButton(l.runProof,'runProof')):''}`;}
function visual(name){if(!name)return '';let boxes,caption;
 if(name==='promise'){boxes=[tr('visualInput'),tr('visualCall'),tr('visualResult')];caption=tr('visualGuarantee');}
 if(name==='gate'){boxes=[tr('visualAssumption'),tr('visualCall'),tr('visualGuarantee')];caption=tr('visualIf');}
 if(name==='calls'){boxes=['x','g x','f (g x)'];caption=tr('visualSmall')+' → '+tr('visualWhole');}
 if(name==='package'){boxes=[tr('visualWitness')+' n',tr('visualFact')+' P n'];caption='∃ n : Nat, P n';}
 if(name==='context'){boxes=[tr('visualContext'),tr('visualGoal')];caption=tr('visualContext')+' ⊢ '+tr('visualGoal');}
 if(name==='interval')return `<figure class="visual"><table class="info-table"><thead><tr><th>${tr('tableValue')}</th><th>3 ≤ n ∧ n ≤ 8</th></tr></thead><tbody>${[2,3,5,8,9].map(n=>`<tr><td>${n}</td><td>${tr(n>=3&&n<=8?'yes':'no')}</td></tr>`).join('')}</tbody></table></figure>`;
 if(name==='lists')return `<figure class="visual"><svg viewBox="0 0 290 85" role="img" aria-label="[ 4, 7, 9 ]"><g fill="#fffdf3" stroke="#91b79d">${[10,105,200].map(x=>`<rect x="${x}" y="10" width="80" height="50" rx="10"/>`).join('')}</g>${[4,7,9].map((n,i)=>`<text x="${50+i*95}" y="43" text-anchor="middle" fill="#286f58" font-size="23">${n}</text><text x="${50+i*95}" y="80" text-anchor="middle" fill="#677e6a" font-size="12">${i}</text>`).join('')}</svg></figure>`;
 if(!boxes)return '';return `<figure class="visual"><div class="flow">${boxes.map((b,i)=>(i?'<span class="flow-arrow" aria-hidden="true">→</span>':'')+`<span class="flow-box">${esc(b)}</span>`).join('')}</div><figcaption class="flow-caption">${esc(caption)}</figcaption></figure>`;
}
function restoreExercise(){const er=exerciseRecord();selected=er.selected;typedAnswer=er.answer;feedback=er.checked===null?null:{correct:er.checked};}
function resetAttempt(){const er=exerciseRecord();er.sessionHints=0;er.sessionWrong=false;er.selected=null;er.answer='';er.checked=null;restoreExercise();}
function openLesson(id,resume=false){
 dismissModal(false);active=lessons.find(l=>l.id===id);if(!active)return showHome();route='lesson';
 const r=record(id),visiting=progress.last?.id!==id;resume=resume||(!r.complete&&!visiting);exerciseIndex=resume?Math.max(0,active.exercises.findIndex(e=>e.id===progress.last?.exerciseId)):Math.max(0,active.exercises.findIndex(e=>!r.exercises[e.id].complete));
 if(resume&&!visiting){stage=progress.last.stage||'read';restoreExercise();}
 // A lesson left with an unfinished answer, e.g. by the arrows, still has it.
 else if(!r.complete){restoreExercise();stage=selected!==null||typedAnswer||exerciseRecord().sessionHints?'solve':'read';}
 else{r.sessionHints=0;r.sessionWrong=false;stage='read';resetAttempt();}
 progress.seen=[...new Set([...progress.seen,...active.terms])];remember();renderLesson();instantScroll(0,0);
}
function order(e){const n=[...active.id+e.id].reduce((a,c)=>a+c.charCodeAt(0),0)%3;return [0,1,2].map(i=>(i+n)%3);}
function shuffled(e){
 // Always the same order for a question, but not the order of the groups.
 let seed=[...active.id+e.id].reduce((a,c)=>(a*31+c.charCodeAt(0))%65521,7);const order=e.items.map((_,i)=>i);
 for(let i=order.length-1;i>0;i--){seed=(seed*171+11)%65521;const j=seed%(i+1);[order[i],order[j]]=[order[j],order[i]];}
 return order;
}
function sortContent(e){const answer=placement(e);return `<p class="help-note">${tr('sortHelp')}</p><div class="sort-list">${shuffled(e).map(i=>{const item=e.items[i],right=answer[i]===String(item.group);return `<div class="sort-item ${feedback?(right?'correct':'wrong'):''}" role="group" aria-labelledby="item-${i}"><p id="item-${i}">${rich(text(item.text))}</p><div class="sort-groups">${e.groups.map((g,j)=>`<button data-item="${i}" data-group="${j}" aria-pressed="${answer[i]===String(j)}" ${feedback?.correct?'disabled':''}>${rich(text(g))}</button>`).join('')}</div>${feedback&&(feedback.correct||!right)?`<p class="sort-feedback">${rich(text(item.feedback))}</p>`:''}</div>`;}).join('')}</div>`;}
function questionContent(e){
 if(e.kind==='sort')return sortContent(e);
 if(e.kind==='fill')return `<pre class="fill-template"><code>${esc(e.template)}</code></pre><label class="note-label" for="fragment">${tr('fillLabel')}</label><input id="fragment" class="fragment" data-fragment type="text" maxlength="200" autocomplete="off" autocorrect="off" autocapitalize="none" spellcheck="false" value="${esc(typedAnswer)}" placeholder="${esc(tr('fillPrompt'))}" ${feedback?.correct?'disabled':''}>${e.palette.length?`<div class="symbol-palette" role="group" aria-label="${esc(tr('insertSymbol'))}">${e.palette.map(symbol=>`<button class="quiet" data-symbol="${esc(symbol)}" aria-label="${esc(tr('insertSymbol')+' '+symbol)}" ${feedback?.correct?'disabled':''}>${esc(symbol)}</button>`).join('')}</div>`:''}<p class="help-note">${tr('fillScope')}</p>`;
 return `<div class="options" role="group" aria-label="${esc(tr('questionLabel'))}">${order(e).map((i,j)=>`<button class="option ${selected===i?'selected':''} ${feedback&&selected===i?(i===e.correct?'correct':'wrong'):''}" data-option="${i}" aria-pressed="${selected===i}" ${feedback?.correct?'disabled':''}><span class="option-dot">${selected===i?'•':String.fromCharCode(65+j)}</span>${e.kind==='code-choice'?`<pre><code>${esc(text(e.options[i].text))}</code></pre>`:`<span>${rich(text(e.options[i].text))}</span>`}</button>`).join('')}</div>`;
}
function renderLesson(){const l=active,r=record(l.id),e=currentExercise(),er=exerciseRecord(),c=data.chapters.find(c=>c.lessons.some(x=>x.id===l.id)),index=c.lessons.findIndex(x=>x.id===l.id),closing=stage==='solve'&&!!feedback?.correct&&exerciseIndex===l.exercises.length-1;
 const place=lessons.indexOf(l),before=lessons[place-1],after=lessons[place+1];
 const terms=l.terms.map(id=>{const term=data.inventory.find(t=>t.id===id);return term?`<button class="term-chip" data-term="${id}">${esc(term.symbol)} · ${esc(text(term.title))}</button>`:'';}).join('');
 const reading=`<section class="reading"><div class="step-label"><span>1</span>${tr('read')}</div><div class="prose">${prose(text(l.body))}</div>${codebox(l.code,'code',runButton(l.run,'run'))}${l.run?'':`<p class="help-note">${tr('noLibraries')}</p>`}${l.proof&&!r.complete?`<p class="help-note">${tr('proofHidden')}</p>`:''}${r.complete&&!closing&&(l.after||l.proof)?`<details class="reopen"><summary>${tr(l.after?'afterTitle':'proofTitle')}</summary>${closingReading(l)}</details>`:''}${lessonTable(l.table)}${visual(l.visual)}<p class="help-note">${tr('words')}</p><div class="term-row">${terms}</div><p class="help-note">${tr('wordHelp')}</p>${stage==='read'?`<div class="button-row"><button class="primary" data-ready>${tr('ready')} →</button></div>`:''}</section>`;
 const message=feedback?(e.kind==='sort'?(feedback.correct?'':tr('sortWrong')):e.kind==='fill'?text(feedback.correct?e.feedback:e.incorrect):text(e.options[selected].feedback)):'';
 const nextLabel=exerciseIndex<l.exercises.length-1?'nextQuestion':nextAfter(l)?'next':'finish';
 const exercise=stage==='solve'?`<section class="exercise" id="exercise"><div class="step-label"><span>2</span>${tr('solve')}</div><p class="exercise-progress">${esc(tr('questionNumber').replace('{current}',exerciseIndex+1).replace('{total}',l.exercises.length))} · ${tr({interpret:'directionInterpret',compose:'directionCompose',complete:'directionComplete',classify:'directionClassify'}[e.direction])}</p><h2>${rich(text(e.question))}</h2>${questionContent(e)}${feedback?`<div class="feedback ${feedback.correct?'':'wrong'}" role="status"><strong>${tr(feedback.correct?'correct':'incorrect')}</strong>${rich(message)}${feedback.correct&&e.kind==='fill'?`<pre class="completed-template"><code>${esc(e.template.replace('___',typedAnswer.trim()))}</code></pre>`:''}${feedback.correct&&e.run?`<div class="button-row">${runButton(e.run,'exercise:'+e.id,'quiet')}</div>`:''}</div>`:''}${closing?closingReading(l):''}${feedback?.correct?`<button class="primary" data-next>${tr(nextLabel)} →</button>`:`<button class="primary" data-check>${tr('check')}</button>`}<div class="hints"><button class="hint-button" data-hint ${er.sessionHints>=3?'disabled':''}><span aria-hidden="true">☀</span>${tr(er.sessionHints>=3?'allHints':er.sessionHints?'hintMore':'hint')} ${er.sessionHints<3?`${er.sessionHints}/3`:''}</button>${e.hints.slice(0,er.sessionHints).map((h,i)=>`<div class="hint"><small>${tr('hintNumber')} ${i+1}</small>${rich(text(h))}</div>`).join('')}</div><p class="help-note">${tr('reflection')}</p><label class="note-label" for="reflection">${tr('notes')}</label><textarea class="reflection" id="reflection" maxlength="5000" placeholder="${esc(tr('notePlaceholder'))}">${esc(progress.notes[l.id]||'')}</textarea><p class="help-note">${tr('notesPrompt')}</p></section>`:`<aside class="exercise"><div class="step-label"><span>2</span>${tr('solve')}</div><h2>${tr('questionLabel')}</h2><p class="muted">${tr('support')}</p>${visual('promise')}<p class="help-note">${tr('outcome')}</p></aside>`;
 frame(`<div class="lesson-top">${lessonArrow(before,'previousLesson','←')}<button class="quiet" data-route="learn"><span aria-hidden="true">↑</span> ${tr('up')}</button><span class="track"><div style="width:${(index+(exerciseIndex+(feedback?.correct?1:0))/l.exercises.length)/c.lessons.length*100}%"></div></span><small>${index+1} / ${c.lessons.length}</small>${lessonArrow(after,'next','→')}</div><div class="breadcrumb">${esc(text(c.title))} · ${tr('lesson')} ${index+1}${r.complete?' · ✓ '+tr('completedLabel'):''}</div><h1 class="lesson-title">${esc(text(l.title))}</h1>${l.independent?`<p class="writing-prompt">${tr('independentText')}</p>`:''}<div class="lesson-layout">${reading}${exercise}</div><div class="lesson-footer">${stage==='solve'?`<button class="quiet" data-back-read>← ${tr('backRead')}</button>`:'<span></span>'}<button class="quiet" data-open-inventory>${tr('inventory')}</button></div><nav class="lesson-neighbours" aria-label="${esc(tr('course'))}">${before?`<button class="quiet" data-lesson="${before.id}"><small>← ${tr('previousLesson')}</small>${esc(text(before.title))}</button>`:'<span></span>'}${after?`<button class="quiet" data-lesson="${after.id}"><small>${tr('next')} →</small>${esc(text(after.title))}</button>`:'<span></span>'}</nav>`,'learn');
}
function lessonArrow(l,label,sign){const name=esc(tr(label)+(l?': '+text(l.title):''));return `<button class="quiet lesson-arrow" ${l?`data-lesson="${l.id}"`:'disabled'} aria-label="${name}" title="${name}">${sign}</button>`;}
function nextAfter(l){const ix=lessons.findIndex(x=>x.id===l.id);if(l.optional)return lessons[ix+1]?.optional?lessons[ix+1]:null;return lessons[ix+1]&&!lessons[ix+1].optional?lessons[ix+1]:null;}
function check(){
 const e=currentExercise();if(!isAnswered(e,selected,typedAnswer))return toast(tr({fill:'fillEmpty',sort:'sortEmpty'}[e.kind]||'select'));
 const r=record(active.id),er=exerciseRecord();r.attempts++;er.attempts++;
 const correct=isCorrect(e,selected,typedAnswer);feedback={correct};
 if(correct){er.complete=true;r.complete=r.complete||active.exercises.every(x=>r.exercises[x.id].complete);if(exerciseIndex===active.exercises.length-1&&r.complete){r.reviews++;r.due=Date.now()+((r.sessionHints||r.sessionWrong)?0:DAY*Math.min(14,2**(r.reviews-1)));}}
 else{er.sessionWrong=true;r.sessionWrong=true;r.due=Date.now();}
 remember();renderLesson();if(innerWidth<701)$('#exercise').scrollIntoView({block:'start',behavior:'smooth'});
}
function termCards(terms){return terms.map(t=>`<button class="term-card" data-term="${t.id}"><span class="term-symbol">${esc(t.symbol)}</span><h3>${esc(text(t.title))}</h3><p>${rich(text(t.short))}</p><span class="badge">${tr(progress.seen.includes(t.id)?'encounteredBadge':'newBadge')}</span></button>`).join('')||`<p class="empty">${tr('noTerms')}</p>`;}
function filteredTerms(query='',mode=inventoryFilter){return data.inventory.filter(t=>(mode!=='encountered'||progress.seen.includes(t.id))&&[t.symbol,text(t.title),text(t.body),text(t.short)].join(' ').toLocaleLowerCase(lang).includes(query.toLocaleLowerCase(lang)));}
function inventoryContent(modal=false){return `<div class="page-heading"><div class="eyebrow">${tr('courseName')}</div><h1>${tr('inventoryTitle')}</h1><p>${tr('inventoryIntro')}</p></div><input class="search" data-search aria-label="${esc(tr('search'))}" placeholder="${esc(tr('search'))}"><div class="filter-row">${['all','encountered'].map(f=>`<button class="filter ${inventoryFilter===f?'active':''}" data-filter="${f}" aria-pressed="${inventoryFilter===f}">${tr(f)}</button>`).join('')}</div><div class="inventory-grid" data-terms>${termCards(filteredTerms())}</div>`;}
function showInventory(){active=null;route='inventory';frame(inventoryContent());}
function modal(content){
 if(!modalScroll){lastFocus=document.activeElement;modalScroll={x:scrollX,y:scrollY,top:document.body.style.top,left:document.body.style.left};document.body.style.top=-modalScroll.y+'px';document.body.style.left=-modalScroll.x+'px';document.body.classList.add('modal-open');$('#app').inert=true;}
 $('#overlay').innerHTML=`<div class="modal-backdrop"><section class="modal" role="dialog" aria-modal="true" tabindex="-1"><button class="modal-close" data-close aria-label="${esc(tr('close'))}">×</button>${content}</section></div>`;
 const dialog=$('.modal'),heading=$('h1,h2',dialog);if(heading){heading.id='modal-title';dialog.setAttribute('aria-labelledby','modal-title');}else dialog.setAttribute('aria-label',tr('inventory'));
 bind($('#overlay'));dialog.focus({preventScroll:true});
}
function dismissModal(restoreFocus=true){
 $('#overlay').innerHTML='';overlayReturn=null;
 if(modalScroll){const saved=modalScroll;modalScroll=null;document.body.classList.remove('modal-open');document.body.style.top=saved.top;document.body.style.left=saved.left;$('#app').inert=false;instantScroll(saved.x,saved.y);if(restoreFocus&&lastFocus?.isConnected)lastFocus.focus({preventScroll:true});lastFocus=null;}
}
function closeModal(){if(overlayReturn){const state=overlayReturn;overlayReturn=null;return openInventoryModal(state);}dismissModal();}
function openInventoryModal(state=null){overlayReturn=null;modal(inventoryContent(true));if(state){const search=$('#overlay [data-search]');search.value=state.query;search.dispatchEvent(new Event('input'));$('.modal').scrollTop=state.scroll;}}
function openTerm(id){const t=data.inventory.find(t=>t.id===id);if(!t)return;const search=$('#overlay [data-search]');if(search)overlayReturn={query:search.value,scroll:$('.modal').scrollTop};modal(`<div class="eyebrow">${tr('inventory')}</div><h2>${esc(text(t.title))}</h2><div class="term-symbol">${esc(t.symbol)}</div><div class="prose">${prose(text(t.body))}</div>${codebox(t.example,'example',runButton(t.run,'term:'+t.id))}<p class="help-note">${rich(text(t.explanation))}</p><div class="button-row"><button class="quiet" data-close>${tr('back')}</button></div>`);}
function showReview(){active=null;route='review';const due=lessons.filter(l=>{const r=progress.lessons[l.id];return r&&r.attempts>0&&r.due<=Date.now();});const done=lessons.filter(l=>progress.lessons[l.id]?.complete&&!due.includes(l));function cards(xs){return xs.map(l=>`<article class="review-card"><div><div class="review-count">${tr(l.optional?'optional':'checkpoint')}</div><h3>${esc(text(l.title))}</h3><p>${esc(text(data.chapters.find(c=>c.lessons.some(x=>x.id===l.id)).title))}</p></div><button class="quiet" data-lesson="${l.id}">${tr('practice')} →</button></article>`).join('');}
 frame(`<div class="page-heading"><div class="eyebrow">${tr('review')}</div><h1>${tr('reviewTitle')}</h1><p>${tr('reviewIntro')}</p></div><h2 class="section-title">${tr('due')} · ${due.length}</h2>${due.length?cards(due):`<p class="empty">${tr('reviewEmpty')}</p>`}<p class="small-note">${tr('reviewHint')}</p><h2 class="section-title">${tr('completedReview')}</h2>${done.length?cards(done):`<p class="muted">${tr('noCompleted')}</p>`}`);
}
function showSettings(){active=null;route='settings';frame(`<div class="page-heading"><div class="eyebrow">${tr('courseName')}</div><h1>${tr('settingsTitle')}</h1><p>${tr('settingsIntro')}</p></div><section class="settings-card"><h2>${tr('language')}</h2>${languageSelect()}<h2 style="margin-top:22px">${tr('readingSize')}</h2><div class="button-row">${['normal','large'].map(s=>`<button class="${progress.size===s?'primary':'quiet'}" data-size="${s}" aria-pressed="${progress.size===s}">${tr(s)}</button>`).join('')}</div></section><section class="settings-card"><h2>${tr('progress')}</h2><p>${tr('progressText')}</p><div class="button-row"><a class="primary" data-export href="${appLink('export')}">${tr('export')}</a><a class="quiet" data-import href="${appLink('import')}">${tr('import')}</a></div></section><section class="settings-card"><h2>${tr('limits')}</h2><p>${tr('limitsText')}</p></section><section class="settings-card"><h2>${tr('about')}</h2><p>${tr('aboutText')}</p><p>${tr('license')}</p><div class="button-row"><button class="quiet" data-source>${tr('source')}</button></div></section><section class="settings-card"><h2>${tr('reset')}</h2><p>${tr('resetText')}</p><div class="button-row"><button class="quiet danger" data-reset>${tr('reset')}</button></div></section>`);}
function navigate(to){
 dismissModal(false);const lesson=active,home=onHome();if(home)keepView();
 ({learn:showHome,inventory:showInventory,review:showReview,settings:showSettings}[to]||showHome)();
 if(route==='learn'&&!home)homePlace(lesson);else window.scrollTo(0,0);
}
window.nativeNotice=messageKey=>toast(tr(messageKey));
// The phone's Back: one level up, from an open card to the page, to the course's main page, to the app's.
window.leanOfflineBack=()=>{if($('#overlay').children.length)closeModal();else if(route!=='learn')navigate('learn');else{keepView();location.href=$('[data-games]').href;}return true;};
async function copyReaderCode(code,button){
 try{
  if(window.LeanBridge)window.LeanBridge.postMessage(JSON.stringify({type:'copy',text:code}));
  else if(window.ReaderAndroid)window.ReaderAndroid.copy(code);
  else await navigator.clipboard.writeText(code);
  if(!button){toast(tr('copied'));return;}
  button.textContent=tr('copied');
  clearTimeout(button.copyTimer);
  button.copyTimer=setTimeout(()=>{if(button.isConnected)button.textContent=tr('copy');},1600);
 }catch{toast(tr('copyFailed'));}
}
// The Android bridge already handles taps on code, including inline excerpts.
document.addEventListener('click',event=>{
 if(window.LeanBridge||event.defaultPrevented||event.button!==0||!getSelection()?.isCollapsed)return;
 const code=event.target.closest('code');
 if(!code||code.closest('button, a, label, [contenteditable], [role=button]'))return;
 copyReaderCode(code.textContent,code.closest('.codebox')?.querySelector('[data-copy]'));
});
function bind(root=document){
 $$('[data-route]',root).forEach(b=>b.onclick=()=>{if(active&&b.dataset.route==='inventory')openInventoryModal();else navigate(b.dataset.route);});
 $$('[data-language]',root).forEach(s=>s.onchange=()=>{lang=s.value;progress.language=lang;try{localStorage.setItem('i18nextLng',lang);}catch{}const currentUrl=new URL(location.href);currentUrl.searchParams.set('lang',lang);history.replaceState(null,'',currentUrl);save();const y=modalScroll?.y??scrollY;dismissModal(false);if(active)renderLesson();else ({learn:showHome,inventory:showInventory,review:showReview,settings:showSettings}[route]||showHome)();scrollTo(0,y);});
 $$('[data-lesson]',root).forEach(b=>b.onclick=()=>{if(onHome())keepView();openLesson(b.dataset.lesson,b.hasAttribute('data-resume'));});
 $$('[data-run]',root).forEach(b=>b.onclick=()=>openConsole(b.dataset.run));
 $$('[data-chapter]',root).forEach(b=>b.onclick=()=>{const id=b.dataset.chapter;if(b.getAttribute('aria-expanded')==='true'){opened.delete(id);b.setAttribute('aria-expanded','false');$('#list-'+id).hidden=true;b.lastElementChild.textContent='+';}else{opened.add(id);b.setAttribute('aria-expanded','true');$('#list-'+id).hidden=false;b.lastElementChild.textContent='−';}});
 $$('[data-world]',root).forEach(b=>b.onclick=()=>{const id=b.dataset.world,open=b.getAttribute('aria-expanded')!=='true';openWorlds.delete(open?'-'+id:id);openWorlds.add(open?id:'-'+id);b.setAttribute('aria-expanded',String(open));$('#world-'+id).hidden=!open;b.lastElementChild.textContent=open?'−':'+';});
 $$('[data-open-inventory]',root).forEach(b=>b.onclick=()=>openInventoryModal());
 $$('[data-term]',root).forEach(b=>b.onclick=()=>openTerm(b.dataset.term));
 $$('[data-close]',root).forEach(b=>b.onclick=closeModal);
 $$('[data-copy]',root).forEach(b=>b.onclick=()=>copyReaderCode($('code',b.closest('.codebox')).textContent,b));
 const ready=$('[data-ready]',root);if(ready)ready.onclick=()=>{stage='solve';record(active.id).read=true;remember();renderLesson();$('#exercise').scrollIntoView({block:'start',behavior:'smooth'});};
 const back=$('[data-back-read]',root);if(back)back.onclick=()=>{stage='read';remember();renderLesson();instantScroll(0,0);};
 $$('[data-option]',root).forEach(b=>b.onclick=()=>{selected=+b.dataset.option;feedback=null;remember();renderLesson();});
 $$('[data-item]',root).forEach(b=>b.onclick=()=>{
  // Update in place: keyboard focus stays on the chosen group.
  const answer=[...placement(currentExercise())];answer[+b.dataset.item]=b.dataset.group;typedAnswer=answer.join('');
  if(feedback){feedback=null;$('.feedback',$('#exercise'))?.remove();$$('.sort-item',root).forEach(row=>{row.classList.remove('correct','wrong');$('.sort-feedback',row)?.remove();});}
  $$(`[data-item="${b.dataset.item}"]`,root).forEach(x=>x.setAttribute('aria-pressed',String(x===b)));remember();
 });
 const fragment=$('[data-fragment]',root);if(fragment){fragment.oninput=()=>{typedAnswer=fragment.value;feedback=null;remember();const old=$('.feedback',$('#exercise'));old?.remove();};fragment.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing){e.preventDefault();check();}};}
 $$('[data-symbol]',root).forEach(b=>b.onclick=()=>{if(!fragment||fragment.disabled)return;const start=fragment.selectionStart,end=fragment.selectionEnd;fragment.setRangeText(b.dataset.symbol,start,end,'end');fragment.dispatchEvent(new Event('input'));fragment.focus({preventScroll:true});});
 const checkButton=$('[data-check]',root);if(checkButton)checkButton.onclick=check;
 const hint=$('[data-hint]',root);if(hint)hint.onclick=()=>{const r=record(active.id),er=exerciseRecord();er.sessionHints=Math.min(3,er.sessionHints+1);er.hints++;r.hints++;r.sessionHints++;remember();renderLesson();};
 const next=$('[data-next]',root);if(next)next.onclick=()=>{if(exerciseIndex<active.exercises.length-1){exerciseIndex++;resetAttempt();remember();renderLesson();$('#exercise').scrollIntoView({block:'start',behavior:'smooth'});}else{const n=nextAfter(active);if(n)openLesson(n.id);else{progress.last=null;save();navigate('learn');}}};
 const notes=$('.reflection',root);if(notes)notes.oninput=()=>{progress.notes[active.id]=notes.value;save();};
 const search=$('[data-search]',root);if(search)search.oninput=()=>{const terms=$('[data-terms]',root);terms.innerHTML=termCards(filteredTerms(search.value));$$('[data-term]',terms).forEach(b=>b.onclick=()=>openTerm(b.dataset.term));};
 $$('[data-filter]',root).forEach(b=>b.onclick=()=>{inventoryFilter=b.dataset.filter;$$('[data-filter]',root).forEach(x=>{x.classList.toggle('active',x===b);x.setAttribute('aria-pressed',x===b);});const terms=$('[data-terms]',root);terms.innerHTML=termCards(filteredTerms(search?.value||''));$$('[data-term]',terms).forEach(x=>x.onclick=()=>openTerm(x.dataset.term));});
 $$('[data-size]',root).forEach(b=>b.onclick=()=>{progress.size=b.dataset.size;save();showSettings();});
 const exp=$('[data-export]',root);if(exp)exp.onclick=event=>{if(unsaved)save();if(unsaved){event.preventDefault();exportUnsaved();}};
 const reset=$('[data-reset]',root);if(reset)reset.onclick=()=>{modal(`<h2>${tr('resetConfirm')}</h2><p>${tr('resetText')}</p><div class="button-row"><button class="quiet" data-close>${tr('cancel')}</button><button class="primary" data-clear>${tr('clear')}</button></div>`);$('[data-clear]').onclick=()=>{const oldlang=lang;progress=blank();progress.language=oldlang;save();homeScroll=null;opened.clear();openWorlds.clear();navigate('learn');toast(tr('resetDone'));};};
 const source=$('[data-source]',root);if(source)source.onclick=()=>modal(`<h2>${tr('source')}</h2>${prose(text(data.checkingNotes))}<p class="small-note">${esc(data.revision)}</p>`);
}
document.addEventListener('keydown',e=>{if(!$('#overlay').children.length)return;if(e.key==='Escape'){overlayReturn=null;closeModal();}if(e.key==='Tab'){const nodes=$$('button,input,select,textarea,[tabindex="0"]',$('.modal')).filter(n=>!n.disabled);const first=nodes[0],last=nodes[nodes.length-1];if(e.shiftKey&&(document.activeElement===first||document.activeElement===$('.modal'))){e.preventDefault();last?.focus();}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first?.focus();}}});
// See save.
window.addEventListener('storage',event=>{if(event.key===KEY||event.key===null)stale=true;});
window.addEventListener('focus',readAgain);
document.addEventListener('visibilitychange',readAgain);
window.addEventListener('pageshow',event=>{if(!event.persisted)return;if((localStorage.getItem(KEY)??null)!==stored){stale=true;readAgain();}else takeReturn();});
(async()=>{try{useCourse(await fetch('course.json').then(r=>{if(!r.ok)throw Error('content');return r.json();}));let updated=false;try{const raw=stored=localStorage.getItem(KEY),parsed=raw?JSON.parse(raw):null;updated=!!parsed&&parsed.courseRevision!==COURSE_REVISION;progress=parsed?validate(parsed):blank();}catch(e){progress=blank();}lang=requestedLanguage()||progress.language;progress.language=lang;readView();const last=progress.last;let back=takeReturn();if(back?.route==='lesson'&&back.lesson!==last?.id)back=null;
 if(back&&['inventory','review','settings'].includes(back.route))navigate(back.route);else if(back?.route==='learn'||!last)navigate('learn');else openLesson(last.id,true);
 if(back){instantScroll(0,back.scroll||0);if(back.term)openTerm(back.term);}
 if(updated)toast(tr('updatedCourse'));window.readerReady=true;}catch(e){$('#boot-message').textContent='Could not open the course. Please reinstall the complete APK. / Не удалось открыть курс. Установите полный APK заново.';console.error(e);}})();
