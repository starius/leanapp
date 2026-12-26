// The rules of the reading notebook: what is valid, how two notebooks merge, what counts as
// progress. The reader uses them, and so does the app's progress dialog (client/
// zzzz-progress-whole-app.patch), which imports and exports the notebook with the games.
// A classic script that a page can also `import()`: it only defines this function.
'use strict';
globalThis.leanReaderNotebook=function(data){
const COURSE_REVISION=2, MAX_NOTE=100000; // The reader accepts 5000 characters; merged notes can be longer.
const lessons=data.chapters.flatMap(c=>c.lessons.map(l=>({...l,optional:!!c.optional})));
function blank(language='en'){return {format:'lean-reader',version:1,courseRevision:COURSE_REVISION,language,lessons:{},seen:[],notes:{},size:'normal',last:null};}
function freshExercise(){return {complete:false,attempts:0,hints:0,sessionHints:0,sessionWrong:false,selected:null,answer:'',checked:null};}
function freshRecord(l){return {complete:false,attempts:0,hints:0,sessionHints:0,sessionWrong:false,due:0,reviews:0,read:false,exercises:Object.fromEntries(l.exercises.map(e=>[e.id,freshExercise()]))};}

// A sorting answer has one character per item: its group number or a dash.
function validPlacement(e,answer){return answer.length===e.items.length&&[...answer].every(c=>c==='-'||(c>='0'&&c<String(e.groups.length)));}
function isAnswered(e,choice,answer){return e.kind==='fill'?!!answer.trim():e.kind==='sort'?!!answer&&!answer.includes('-'):choice!==null;}
function isCorrect(e,choice,answer){return e.kind==='fill'?e.accepted.some(a=>normalizeFragment(a)===normalizeFragment(answer)):e.kind==='sort'?answer===e.items.map(i=>i.group).join(''):choice===e.correct;}
function normalizeFragment(value){return value.trim().replace(/[ \t]+/g,' ');}

function count(v,max=1000000){return Number.isInteger(v)?Math.max(0,Math.min(max,v)):0;}
function normalizeRecord(l,r){
 if(!r||typeof r!=='object'||typeof r.complete!=='boolean'||!Number.isInteger(r.attempts)||r.attempts<0||r.attempts>1000000)throw Error('record');
 const out={complete:false,attempts:r.attempts,hints:count(r.hints),due:Number.isFinite(r.due)?Math.max(0,r.due):0,reviews:count(r.reviews),read:!!r.read,sessionHints:count(r.sessionHints),sessionWrong:!!r.sessionWrong,exercises:{}};
 if(r.exercises!==undefined&&(!r.exercises||typeof r.exercises!=='object'||Array.isArray(r.exercises)))throw Error('exercises');
 for(const e of l.exercises){
  const old=r.exercises?.[e.id];let result=freshExercise();
  if(old){
   if(typeof old.complete!=='boolean'||!Number.isInteger(old.attempts)||old.attempts<0||old.attempts>1000000)throw Error('exercise');
   const selected=Number.isInteger(old.selected)&&old.selected>=0&&old.selected<3?old.selected:null;
   let answer=typeof old.answer==='string'?old.answer.slice(0,200):'';
   if(e.kind==='sort'&&!validPlacement(e,answer))answer='';
   const validChecked=old.checked===true?isCorrect(e,selected,answer):old.checked===false&&isAnswered(e,selected,answer);
   result={complete:old.complete,attempts:old.attempts,hints:count(old.hints),sessionHints:count(old.sessionHints,3),sessionWrong:!!old.sessionWrong,selected,answer,checked:validChecked?old.checked:null};
  }else if(!r.exercises&&e.id==='read'){
   // Keep the answered reading question from the original one-question course.
   result={...result,complete:r.complete,attempts:r.attempts,hints:count(r.hints),sessionHints:count(r.sessionHints,3),sessionWrong:!!r.sessionWrong};
  }
  out.exercises[e.id]=result;
 }
 // A course update must never revoke an earned lesson completion.
 out.complete=r.complete||l.exercises.every(e=>out.exercises[e.id].complete);return out;
}
// The notebook in `value`, made to fit this version of the course. Throws if it is not one.
function validate(value){
 if(!value||value.format!=='lean-reader'||value.version!==1||!value.lessons||typeof value.lessons!=='object'||Array.isArray(value.lessons)||!value.notes||typeof value.notes!=='object'||Array.isArray(value.notes)||!Array.isArray(value.seen))throw Error('format');
 const out=blank(data.locales.includes(value.language)?value.language:'en');out.size=value.size==='large'?'large':'normal';
 for(const [id,r] of Object.entries(value.lessons)){const l=lessons.find(l=>l.id===id);if(l)out.lessons[id]=normalizeRecord(l,r);}
 for(const [id,note] of Object.entries(value.notes)){if(lessons.some(l=>l.id===id)&&typeof note==='string')out.notes[id]=note.slice(0,MAX_NOTE);}
 out.seen=[...new Set(value.seen.filter(id=>data.inventory.some(t=>t.id===id)))];
 const last=lessons.find(l=>l.id===value.last?.id);if(last)out.last={id:last.id,stage:value.last.stage==='solve'?'solve':'read',exerciseId:last.exercises.some(e=>e.id===value.last.exerciseId)?value.last.exerciseId:'read'};
 if(!out.last&&(!Number.isInteger(value.courseRevision)||value.courseRevision<COURSE_REVISION))out.last=inferLegacyPosition(out);
 return out;
}
function engaged(r){return !!r&&(r.read||r.complete||r.attempts>0||Object.values(r.exercises).some(e=>e.complete||e.attempts>0));}
function inferLegacyPosition(notebook){
 // v2 cleared its bookmark on returning home. Recover the furthest studied
 // lesson without marking any missing answers as completed.
 const core=lessons.filter(l=>!l.optional);
 let index=-1;for(let i=0;i<core.length;i++)if(engaged(notebook.lessons[core[i].id]))index=i;
 if(index<0)return null;
 let lesson=core[index];
 if(notebook.lessons[lesson.id].complete){lesson=core.slice(index+1).find(l=>!notebook.lessons[l.id]?.complete);if(!lesson)return null;}
 const r=notebook.lessons[lesson.id],exercise=lesson.exercises.find(e=>!r?.exercises[e.id]?.complete)||lesson.exercises[0];
 return {id:lesson.id,stage:r?.read?'solve':'read',exerciseId:exercise.id};
}

// Merging two valid notebooks: `mine` is on this device, `theirs` is in the file. Whatever is
// finished in one of them stays finished. For the rest, this device has priority.
function mergeExercise(mine,theirs){
 const rank=e=>e.complete?2:e.attempts||e.selected!==null||e.answer?1:0;
 return {...(rank(theirs)>rank(mine)?theirs:mine),attempts:Math.max(mine.attempts,theirs.attempts),hints:Math.max(mine.hints,theirs.hints)};
}
function mergeRecord(mine,theirs){
 const exercises=Object.fromEntries(Object.entries(mine.exercises).map(([id,e])=>[id,mergeExercise(e,theirs.exercises[id])]));
 return {...mine,exercises,complete:mine.complete||theirs.complete||Object.values(exercises).every(e=>e.complete),read:mine.read||theirs.read,
  attempts:Math.max(mine.attempts,theirs.attempts),hints:Math.max(mine.hints,theirs.hints),reviews:Math.max(mine.reviews,theirs.reviews),
  due:!mine.attempts?theirs.due:!theirs.attempts?mine.due:Math.min(mine.due,theirs.due)};
}
// Different notes are joined, so that none is lost; importing a file twice adds nothing.
// Throws rather than cutting a note.
function mergeNote(mine,theirs){
 if(!mine.trim()||theirs.includes(mine))return theirs;
 if(!theirs.trim()||mine.includes(theirs))return mine;
 const both=mine+'\n\n'+theirs;if(both.length>MAX_NOTE)throw Error('note length');return both;
}
function merge(mine,theirs){
 const out={...mine,lessons:{...theirs.lessons},notes:{...theirs.notes},seen:[...new Set([...mine.seen,...theirs.seen])],last:studied(mine)&&mine.last||theirs.last||mine.last};
 for(const [id,r] of Object.entries(mine.lessons))out.lessons[id]=theirs.lessons[id]?mergeRecord(r,theirs.lessons[id]):r;
 for(const [id,note] of Object.entries(mine.notes))out.notes[id]=mergeNote(note,theirs.notes[id]??'');
 return out;
}

// Answered, read or written something, as opposed to only having opened a lesson.
function studied(notebook){return Object.values(notebook.lessons).some(engaged)||Object.values(notebook.notes).some(note=>note.trim());}
// Whether there is anything to keep: also a bookmark or terms that a lesson has shown.
function hasProgress(notebook){return studied(notebook)||!!notebook.last||notebook.seen.length>0;}
// The numbers of the course's home page: optional lessons are not counted.
function summary(notebook){const core=lessons.filter(l=>!l.optional);return {lessons:core.filter(l=>notebook.lessons[l.id]?.complete).length,lessonsTotal:core.length};}

return {COURSE_REVISION,lessons,blank,freshRecord,validPlacement,isAnswered,isCorrect,validate,merge,hasProgress,summary};
};
