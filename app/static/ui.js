"use strict";
const $=id=>document.getElementById(id);
const paths={
  plus:"M12 5v14M5 12h14",x:"M6 6l12 12M6 18L18 6",arrow:"M12 20V4M5 11l7-7 7 7",
  menu:"M3 6h18M3 12h18M3 18h18",upload:"M12 16V3M7 8l5-5 5 5M4 15v5h16v-5",
  moon:"M21 14A9.5 9.5 0 0110 3a9.5 9.5 0 1011 11Z",
  sun:"M16 12a4 4 0 11-8 0 4 4 0 018 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1",
  code:"M7 7l-5 5 5 5M17 7l5 5-5 5M14 4l-4 16",
  external:"M6 18L18 6M7 6h11v11",
  settings:"M3 7h5m4 0h9M3 17h9m4 0h5M8 5h4v4H8zM12 15h4v4h-4z",
  book:"M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
  clip:"M20 11L11 20a5 5 0 01-7-7L14 3a3.5 3.5 0 015 5L9 18a2 2 0 01-3-3l9-9",
  trash:"M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7",
  copy:"M8 8h12v13H8zM15 5V3H4v13h1",chat:"M3 4h18v13H9l-6 4z",
  doc:"M5 3h10l4 4v14H5zM14 3v5h5M9 12h6m-6 4h6",
  list:"M4 6h1m4 0h11M4 12h1m4 0h11M4 18h1m4 0h11"
};
function node(tag,cls="",text=""){
  const n=document.createElement(tag);n.className=cls;n.textContent=text;return n;
}
function icon(name){
  const i=node("i");
  i.innerHTML='<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[name]+'"/></svg>';
  return i;
}
document.querySelectorAll("[data-icon]").forEach(n=>n.append(icon(n.dataset.icon)));
function button(label,fn,symbol,cls=""){
  const b=node("button",cls);b.type="button";b.title=label;b.setAttribute("aria-label",label);
  if(symbol)b.append(icon(symbol));
  if(cls!=="icon")b.append(node("span","",label));
  b.onclick=fn;return b;
}
function theme(dark){
  document.documentElement.classList.toggle("dark",dark);
  $("theme").replaceChildren(icon(dark?"sun":"moon"),dark?"Light mode":"Dark mode");
}
theme((localStorage.citeTheme||"light")==="dark");
$("theme").onclick=()=>{
  const dark=!document.documentElement.classList.contains("dark");
  theme(dark);localStorage.citeTheme=dark?"dark":"light";
};
const hideMenu=()=>document.body.classList.remove("open");
$("menu").onclick=()=>document.body.classList.add("open");
$("close").onclick=$("shade").onclick=hideMenu;
document.addEventListener("keydown",e=>{if(e.key==="Escape")hideMenu()});

const KEY="citedesk.chat.v3",TTL=86400000;
let state={docs:[],chats:[],current:null,selected:null};
try{
  const cached=JSON.parse(localStorage.getItem(KEY));
  if(cached?.docs&&cached?.chats)state=cached;
  const old=JSON.parse(sessionStorage.citedesk||"null");
  if(old&&!state.docs.length){
    state.docs.push({...old,created:Date.now()});state.selected=old.document_id;
  }
}catch{}
const activeDoc=()=>state.docs.find(d=>d.document_id===state.selected);
const activeChat=()=>state.chats.find(c=>c.id===state.current);
let busy=false, models=null, storageProblem=false;
function save(){
  try{
    localStorage.setItem(KEY,JSON.stringify(state));
    sessionStorage.removeItem("citedesk");storageProblem=false;
  }catch{storageProblem=true}
}
function prune(){
  state.docs=state.docs.filter(d=>Date.now()-d.created<TTL);
  state.chats=state.chats.filter(c=>state.docs.some(d=>c.token===d.document_id));
  if(!activeDoc())state.selected=null;
  if(!activeChat())state.current=null;
  save();
}
prune();
async function api(url,options){
  const r=await fetch(url,options);
  if(!r.ok){
    const data=await r.json().catch(()=>({}));
    throw Error(typeof data.detail==="string"?data.detail:"Request failed. Check the document or server.");
  }
  return r.json();
}
function status(text,loading=false){
  const n=$("notice");n.classList.toggle("loading",loading);n.textContent=text;
  if(loading){const dots=node("span","dots");dots.append(node("i"),node("i"),node("i"));n.append(dots)}
}
function controls(){
  const doc=activeDoc(), ai=(doc?.mode||$("mode").value)==="ai";
  $("send").disabled=busy||!doc||!$("question").value.trim();
  $("question").disabled=busy||!doc;
  $("question").placeholder=!doc?"Choose a document to begin…":ai?"Ask a question about this document…":"Search for keywords…";
  $("filename").textContent=doc?.name||"PDF, DOCX, TXT or MD · 5 MB max";
  $("model").textContent=ai?(models?.chat||"Ollama"):"Keyword preview";
  $("model").classList.toggle("off",!ai||!models?.ready);
  $("note").textContent=storageProblem?"Browser storage full. New messages may be lost on refresh.":doc?
    (ai?"Follow-ups use the last cited answer in this chat. Check the sources.":"Keyword search only. Choose AI in settings and upload again for generated answers."):
    "Chats and excerpts stay in this browser for up to 24 hours. Use sample documents.";
  for(const id of ["new","add","upload","sample","attach","settings"])$(id).disabled=busy;
  document.querySelectorAll("#history button,#document button,#suggestions button").forEach(n=>n.disabled=busy);
}
async function task(text,fn){
  if(busy)return;
  busy=true;controls();status(text,true);hideMenu();
  try{await fn();status("");save();render()}
  catch(e){status(e.message)}
  finally{busy=false;controls()}
}
function resetQuestion(text=""){
  $("question").value=text;resize();
}
function openChat(id,token){
  if(busy)return;
  state.current=id;state.selected=token;resetQuestion();save();hideMenu();status("");render();
}
$("new").onclick=()=>openChat(null,state.selected);
function confirmDelete(title,body,fn){
  $("confirmTitle").textContent=title;$("confirmBody").textContent=body;
  $("delete").onclick=()=>{$("confirm").close();fn()};
  $("confirm").showModal();
}
$("cancel").onclick=()=>$("confirm").close();
function removeDoc(d){
  confirmDelete("Remove document?","This deletes "+d.name+" from the server and clears its chats from this browser.",()=>{
    task("Removing document",async()=>{
      await api("/api/documents/"+d.document_id,{method:"DELETE"});
      state.docs=state.docs.filter(v=>v!==d);
      if(state.selected===d.document_id)resetQuestion();
      prune();
    });
  });
}
function sidebar(){
  const docs=$("document"),history=$("history");docs.replaceChildren();history.replaceChildren();
  if(!state.docs.length)docs.append(node("div","muted","No file selected"));
  for(const d of state.docs){
    const row=node("div","entry"+(d===activeDoc()?" current":""));
    const open=button(d.name,()=>openChat(null,d.document_id),"doc","info");
    const copy=node("div");copy.append(node("b","",d.name),node("small","",d.chunks+" passages · "+d.mode.toUpperCase()));
    open.lastChild.replaceWith(copy);
    row.append(open,button("Remove "+d.name,()=>removeDoc(d),"trash","icon"));docs.append(row);
  }
  if(!state.chats.length)history.append(node("div","muted","Your conversations will appear here."));
  for(const c of state.chats){
    const row=node("div","entry"+(c===activeChat()?" current":""));
    const jump=button(c.turns[0].question,()=>openChat(c.id,c.token),"chat");
    row.append(jump,button("Delete chat",()=>confirmDelete("Delete this chat?","The document will remain available.",()=>{
      state.chats=state.chats.filter(v=>v!==c);
      if(state.current===c.id)state.current=null;
      save();render();
    }),"trash","icon"));history.append(row);
  }
}
function welcome(doc){
  $("actions").hidden=!!doc;
  $("intro").textContent=doc?"What would you like to know?":"Ask your document.";
  $("description").textContent=doc?doc.name+(doc.mode==="ai"?" · Ask a question or start with a suggestion.":" · Search for a word or phrase."):"Upload a document to find answers and explore the passages behind them.";
  const ideas=$("suggestions");ideas.replaceChildren();
  if(!doc)return;
  let prompts=["What is the main topic?","What are the most important details?","Which dates or numbers are mentioned?"];
  if(/handbook/i.test(doc.name))prompts=["How many days of annual leave do employees get?","What is the training budget?","When are travel expenses due?"];
  else if(/cv|resume/i.test(doc.name))prompts=["What degrees and grades are listed?","Which technical skills are mentioned?","What projects has the candidate built?"];
  if(doc.mode==="preview")prompts=/handbook/i.test(doc.name)?["Annual leave","Training budget","Travel expenses"]:["Education","Projects","Experience"];
  prompts.forEach((text,i)=>ideas.append(button(text,()=>{resetQuestion(text);controls();$("question").focus()},["book","list","chat"][i])));
}
function turn(t){
  const block=node("section"),author=node("div","author"),answer=node("div","answer");
  author.append(node("span","mark","“"),"CiteDesk",node("small","",(t.latency_ms/1000).toFixed(2)+" s"));
  const links=node("div","links"),refs=node("div");
  refs.hidden=true;
  const toggle=button("",()=>show(refs.hidden),"book");
  function show(on){
    refs.hidden=!on;
    const n=t.sources.length;
    const label=(on?"Hide ":"Show ")+n+" "+(n===1?"passage":"passages");
    toggle.lastChild.textContent=label;toggle.setAttribute("aria-label",label);
    toggle.setAttribute("aria-expanded",String(on));toggle.title=label;
  }
  show(false);
  const byId=new Map();
  for(const s of t.sources){
    const detail=node("details");
    detail.append(node("summary","","["+s.ref+"] "+(s.page?"Page "+s.page+" · ":"")+"Passage "+s.chunk+(s.score==null?" · Previous source":" · Similarity "+s.score.toFixed(3))),node("p","",s.text));
    refs.append(detail);byId.set(s.ref,detail);
  }
  for(const piece of t.answer.split(/(\[\d+\])/g)){
    const id=Number(piece.slice(1,-1)),detail=byId.get(id);
    if(detail&&/^\[\d+\]$/.test(piece)){
      const cite=button(piece,()=>{show(true);detail.open=true;detail.scrollIntoView({block:"nearest"})},null,"cite");
      cite.title="Open supporting passage";answer.append(cite);
    }else answer.append(piece);
  }
  const copy=button("Copy answer",async()=>{
    try{
      await navigator.clipboard.writeText(t.answer);
      copy.lastChild.textContent="Copied!";
    }catch{
      const range=document.createRange();range.selectNodeContents(answer);
      const selection=window.getSelection();selection.removeAllRanges();selection.addRange(range);
      copy.lastChild.textContent=document.execCommand("copy")?"Copied!":"Press Ctrl+C";
    }
    setTimeout(()=>copy.lastChild.textContent="Copy answer",2000);
  },"copy");
  links.append(toggle,copy);toggle.disabled=!t.sources.length;
  block.append(node("div","user",t.question),author,answer,links,refs);
  return block;
}
function render(){
  const c=activeChat(),d=activeDoc();
  sidebar();$("heading").textContent=c?.turns[0].question||"New chat";
  $("welcome").hidden=!!c;
  if(!c)welcome(d);
  $("thread").replaceChildren(...(c?.turns||[]).map(turn));
  controls();$("scroll").scrollTop=c?$("scroll").scrollHeight:0;
}
function resize(){
  const input=$("question");input.style.height="auto";input.style.height=Math.min(138,input.scrollHeight)+"px";
}
$("question").oninput=()=>{resize();controls()};
$("question").onkeydown=e=>{
  if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();if(!$("send").disabled)$("send").form.requestSubmit()}
};
$("send").form.onsubmit=e=>{
  e.preventDefault();
  const doc=activeDoc(),question=$("question").value.trim();
  if(!question||!doc||busy)return;
  const pending=node("div","user",question);
  $("welcome").hidden=true;$("thread").append(pending);$("scroll").scrollTop=$("scroll").scrollHeight;
  resetQuestion();
  task(doc.mode==="ai"?"Reading passages and writing an answer":"Searching passages",async()=>{
    let result;
    try{
      const chat=activeChat();
      let previous;
      if(doc.mode==="ai" && chat?.token===doc.document_id){
        for(const t of [...chat.turns].reverse()){
          const refs=[...t.answer.matchAll(/\[(\d+)\]/g)].map(m=>Number(m[1]));
          const chunks=t.sources.filter(s=>refs.includes(s.ref)).map(s=>s.chunk);
          if(chunks.length){
            previous={document_id:doc.document_id,topic:t.topic||t.question,chunks};
            break;
          }
        }
      }
      result=await api("/api/ask",{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({document_id:doc.document_id,question,previous})});
    }catch(err){pending.remove();$("welcome").hidden=!!activeChat();resetQuestion(question);throw err}
    const c=activeChat()||{id:crypto.randomUUID(),token:doc.document_id,turns:[]};
    c.turns.push({question,...result});
    state.chats=[c,...state.chats.filter(x=>x.id!==c.id)];
    state.current=c.id;
  }).then(()=>$("question").focus());
};
async function upload(file){
  const data=new FormData();data.append("file",file);data.append("mode",$("mode").value);
  const doc=await api("/api/documents",{method:"POST",body:data});
  state.docs.unshift({...doc,created:Date.now()});
  state.selected=doc.document_id;state.current=null;resetQuestion();
}
$("add").onclick=$("attach").onclick=$("upload").onclick=()=>$("file").click();
$("file").onchange=e=>{
  const file=e.target.files[0];e.target.value="";
  if(file)task("Indexing your document",()=>upload(file));
};
$("sample").onclick=()=>task("Opening sample handbook",async()=>{
  const r=await fetch("/static/handbook.txt");if(!r.ok)throw Error("Handbook unavailable.");
  await upload(new File([await r.blob()],"Handbook.txt"));
});
$("settings").onclick=()=>$("options").showModal();
$("done").onclick=()=>{localStorage.citeMode=$("mode").value;$("options").close();controls()};
$("mode").value=localStorage.citeMode||"preview";
$("availability").textContent="Checking Ollama…";
render();
api("/api/models").then(m=>{
  models=m;
  $("availability").textContent=m.ready?"Ready · "+m.chat+" and "+m.embedding:"Ollama offline or missing models. Preview works without AI.";
  if(m.ready&&!localStorage.citeMode&&!busy&&!$("options").open)$("mode").value="ai";
  controls();
}).catch(()=>$("availability").textContent="Could not check Ollama.");
