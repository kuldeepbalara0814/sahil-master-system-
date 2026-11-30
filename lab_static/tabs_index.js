"use strict";
/* SAB PATTERN (index): aaj ke scan ke saare pattern ek jagah. Number likho ya list se 'Kholo'; chart wahi neeche khulta hai. */
(function(){
tabs.index=async function(m){
 const P=window.PWIN,rep=await api("GET","/scanner");
 P.setRep(rep);
 const total=P.KINDS.reduce((a,[k])=>a+P.itemsOf(k).length,0);
 const top=el("div"),num=el("input",{type:"text",inputmode:"numeric",placeholder:"number likho (jaise 3)",style:"width:170px","aria-label":"Pattern number"});
 const open=(holder,k,no)=>P.openIn(holder,k,no);
 function find(){
  const n=parseInt(String(num.value).replace(/\D/g,""),10);
  if(!n){toast("Pattern ka number likho");return}
  const has=P.KINDS.filter(([k])=>P.itemsOf(k)[n-1]),holder=el("div");
  top.replaceChildren(has.length?el("div",{},el("p",{class:"small",style:"margin:6px 0"},`Pattern ${p2(n)} in me hai (dabao to khulega):`),
    el("div",{class:"row",style:"gap:6px"},has.map(([k,l])=>el("button",{type:"button",class:"b sm",on:{click:()=>open(holder,k,n)}},`${l} ${p2(n)}`))),holder)
   :el("div",{class:"warn"},`Aaj kisi me bhi Pattern ${p2(n)} nahi hai.`));
  if(has.length===1)open(holder,has[0][0],n)}
 num.addEventListener("keydown",e=>{if(e.key==="Enter")find()});
 const row=(k,it,no)=>{const st=P.STX[it.status]||P.STX.dekho,holder=el("div"),nums=[...new Set((it.targets||[]).flatMap(t=>t.numbers||[]))].sort((a,b)=>a-b);
  return el("div",{class:"wn-pat"},
   el("div",{class:"act-top"},el("b",{},`No. ${p2(no)} · ${it.name||""}`),el("span",{},el("span",{class:"pill "+st[0]},st[1]),it.new?el("span",{class:"pill g",style:"margin-left:6px"},"NAYA"):null)),
   el("p",{class:"mut small",style:"margin:2px 0"},it.title||""),
   nums.length?el("div",{class:"act-nums"},nums.map(n=>chip(n,"green","sm"))):null,
   el("div",{class:"row",style:"gap:6px"},el("button",{type:"button",class:"b sm",on:{click:()=>open(holder,k,no)}},"Kholo"),
    el("a",{href:"/api/scanner/xlsx?id="+encodeURIComponent(it.id)},el("button",{type:"button",class:"b g sm"},"Excel"))),
   holder)};
 m.append(el("div",{class:"card"},el("h2",{style:"margin:0 0 6px"},"Sab Pattern ",el("span",{class:"sub"},`(${total})`)),
   el("p",{class:"mut small",style:"margin:0"},"Aaj ke scan ke saare pattern ek jagah. Number wahi hai jo 'Pattern 03' likha dikhta hai. Number likho, ya neeche kisi naam ko dabakar list kholo."),
   el("div",{class:"row",style:"margin:8px 0"},num,el("button",{type:"button",class:"b",on:{click:find}},"Kholo")),top),
  ...P.KINDS.map(([k,l])=>{const items=P.itemsOf(k),aaj=items.filter(x=>x.status==="aaj").length,body=el("div");
   let bhara=false;
   const d=el("details",{on:{toggle:()=>{if(d.open&&!bhara){bhara=true;body.append(...(items.length?items.map((it,i)=>row(k,it,i+1)):[el("p",{class:"mut"},"Aaj is me koi pattern nahi.")]))}}}},
    el("summary",{style:"cursor:pointer;font-weight:700;min-height:32px"},`${l}: ${items.length} (aaj ke andaze wale ${aaj})`),body);
   return el("div",{class:"card"},d)}),
  el("p",{class:"mut small"},"Kagaz ka puzzle; salah ya bhavishyavani nahi. Ank-Chal (ank ka pattern) ka card Active tab me hai."))};
})();
