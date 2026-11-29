"use strict";
/* SAMAJH tab: niyam, aaj ka pocket, paisa ka hisaab, dimaag ke jaal, sawal-jawab. Sirf padhne ke liye. */
(function(){
const rs=n=>(n<0?"-":"")+"Rs "+Math.abs(Math.round(n)).toLocaleString("en-IN");
const sign=n=>(n>0?"+":"")+rs(n);
const d2=s=>{const [,m,d]=String(s).split("-").map(Number);return d+" "+["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][m-1]};
const H2={style:"margin:0 0 6px"};
const para=t=>el("p",{style:"margin:6px 0"},t);
const list=items=>el("ul",{style:"margin:6px 0;padding-left:20px"},items.map(t=>el("li",{style:"margin-bottom:4px"},t)));
const table=(head,rows)=>el("div",{style:"overflow-x:auto"},el("table",{},
 el("thead",{},el("tr",{},head.map(h=>el("th",{},h)))),
 el("tbody",{},rows.map(r=>el("tr",{},r.map(c=>el("td",{},c)))))));
const card=(title,...body)=>el("div",{class:"card"},el("h2",H2,title),...body);
const fold=(title,...body)=>el("div",{class:"card"},el("details",{},
 el("summary",{style:"cursor:pointer;font-weight:700;min-height:32px"},title),...body));
const sub=(title,...body)=>el("div",{class:"card flat"},el("b",{},title),...body);

function niyam(){
 return card("1. Aaj ka niyam",list([
  "Pehle se tay 30 jodi hi follow karo. Koi number kitna bhi \"pakka\" lage, beech me mat jodo.",
  "Pass hote hi us din ruk jao.",
  "Budget pehle se tay karo. Usse bahar nahi.",
  "Haar ke baad rakam mat badhao.",
  "2 din LAGATAR fail ho to ruko (tumhara apna niyam).",
  "Sirf pass yaad mat rakho. Fail bhi likho."]))}

function onePocket(p,capital,compare){
 const net=p.balance-capital,t=p.totals;
 const done=p.lines.filter(x=>x.status==="hit"||x.status==="no_hit");
 const stop=!compare&&done.length>1&&done[0].status==="no_hit"&&done[1].status==="no_hit";
 return sub(p.naam+(compare?" (sirf tulna)":""),
  el("p",{class:"small",style:"margin:4px 0"},"Balance "+rs(p.balance)+" | Fayda/Nuksan ",
   el("b",{class:net>0?"ok":net<0?"bad":"mut"},sign(net))),
  el("p",{class:"small",style:"margin:4px 0"},`Hit din ${t.hit_days}/${t.days} | random me ummeed ${t.expected_hit_days}`),
  el("div",{class:"small"},`Aaj ke number (${p.today.length}):`),
  p.today.length?el("div",{style:"display:flex;flex-wrap:wrap;gap:4px;margin-top:4px"},p.today.map(n=>el("span",{class:"chip grey sm"},p2(n))))
   :el("div",{class:"mut small"},"Abhi tokri nahi bani."),
  stop?el("div",{class:"warn",style:"margin-top:6px"},"2 din lagatar fail - niyam: ruko"):null)}

function pocketCard(){
 const body=el("div",{},el("p",{class:"mut"},"Load ho raha hai..."));
 const fail=e=>body.replaceChildren(el("div",{class:"warn"},"Pocket nahi aaye: "+e.message));
 api("GET","/pockets").then(j=>{
  const found=["top30","haal30","random"].map(k=>j.pockets.find(p=>p.key===k)).filter(Boolean);
  const started=found.some(p=>p.lines.length);
  body.replaceChildren(
   el("p",{class:"mut small",style:"margin:0 0 6px"},`Shuru: ${d2(j.start)}. Har pocket ${rs(j.capital)} (kagaz ka).`),
   ...(started?[]:[el("div",{class:"note",style:"margin-bottom:6px"},"Ginti 01 Dec se shuru hogi")]),
   ...found.map(p=>onePocket(p,j.capital,p.key==="random")))
 }).catch(fail);
 return card("2. Aaj ka pocket (Rs 15,000)",body)}

function unit(){
 return fold("3. Jodi, paisa aur unit",
  para("1 unit = tumhari tay ki hui rakam."),
  para("Har jodi par seedhi: FB Rs 10, GB Rs 15, GL Rs 20, DS Rs 25. Jodi 30."),
  table(["Game","Kharch yahan tak","Jeet milti","Bacha"],[
   ["FB","300","950","+650"],["GB","750","1425","+675"],["GL","1350","1900","+550"],["DS","2100","2375","+275"]]),
  el("div",{class:"warn",style:"margin-top:6px"},"Poora fail din = -2100 (Rs 10 ke 210 unit). 15,000 me sirf 7 poore fail din."))}

function percent(){
 return fold("4. Percent profit kaise nikalta hai",
  el("div",{class:"note"},"ROI % = (wapas mila - lagaya) / lagaya x 100"),
  table(["Din","Kya hua","Lagaya","Mila"],[
   ["1","FB par pass","300","950"],["2","Poora fail","2100","0"],["3","GL par pass","1350","1900"],["Kul","","3750","2850"]]),
  para("Net = 2850 - 3750 = -900. ROI = -900 / 3750 x 100 = -24%."),
  para("3 me se 2 din pass, phir bhi paisa ghata. \"Pass din zyada\" aur \"paisa bacha\" alag cheez hai."))}

function ganit(){
 return fold("5. Asli ganit (kyun bacho)",list([
  "95 guna par saari 100 jodi lagao: 100 lagaya, 95 wapas. Ausat Rs 100 par Rs 5 ka ghata.",
  "Random 30 jodi bhi 100 me se lagbhag 76 din \"pass\" hoti hai (4 game milakar).",
  "Ek result par random 30 jodi ka hit 30% hai. Barabar rehne ko 31.58% chahiye."]))}

const JAAL=[
 ["Lalach","Thoda jeet kar aur chahiye.","Pass ho gaya, phir bhi agla game khelna.","Pass hote hi us din band."],
 ["Nuksan ka darr","Haar ka dukh jeet ki khushi se bada lagta hai.","Fail se bachne ko aakhri waqt number badalna.","Niyam subah tay karo, din me mat chhedo."],
 ["Haar wapas paane ki zid","Gaya hua paisa turant lautana.","Fail ke baad unit double karna.","Rakam fix. 2 din lagatar fail to ruko."],
 ["\"Ab to aana chahiye\"","Lagta hai ruka number ab pakka aayega.","Kai din se nahi aaya number par zyada bharosa.","Har result naya hai. Purana intezaar chance nahi badhata."],
 ["\"Bas thoda se chook gaya\"","Paas wali haar ko jeet jaisa maanna.","56 chuna, 57 aaya, laga tarika sahi hai.","Chook bhi fail hai. Fail hi likho."],
 ["\"Sab mere control me hai\"","Mehnat se lagta hai natija bas me hai.","Pattern banaya to laga result samajh aa gaya.","Har list ko random 30 se milao."],
 ["Sirf pass yaad rakhna","Jeet yaad rehti, haar bhool jati.","\"Kal to aaya tha\" par poore mahine ka hisaab gayab.","Pocket ka balance dekho, yaadon ko nahi."],
 ["\"Itna samay lagaya, ab kaise chhodu\"","Lagi mehnat ke karan galat cheez pakde rehna.","Pattern fail hai phir bhi chalate rehna.","Poochho: aaj naya shuru karta to bhi chunta?"]];

function jaal(){
 return fold("6. Dimaag ke jaal",
  JAAL.map(([naam,matlab,udaharan,bachao])=>sub(naam,
   el("p",{class:"small",style:"margin:4px 0"},"Matlab: "+matlab),
   el("p",{class:"small",style:"margin:4px 0"},"Apne khel me: "+udaharan),
   el("p",{class:"small ok",style:"margin:4px 0"},"Bachao: "+bachao))),
  el("b",{},"Padhne layak kitabein"),list([
   "Daniel Kahneman - Thinking, Fast and Slow",
   "Morgan Housel - The Psychology of Money",
   "Thomas Gilovich - How We Know What Isn't So",
   "Nassim Taleb - Fooled by Randomness"]))}

function samajhPaisa(){
 return fold("7. Paisa samajh (3 unit)",
  sub("Unit 1: Umeed ka hisaab (expected value)",
   para("Har nateeje ka paisa x uska chance, sab jodo. Yahi lambe samay ka ausat hai."),
   para("Ek jodi Rs 100: 1/100 chance par 9500 milte, yaani ausat 95 wapas. Umeed = -5.")),
  sub("Unit 2: Sab doobne ka khatra (risk of ruin)",
   para("Poora fail din 2100 ka. 15,000 me 7 aise din ke baad poori seedhi ka paisa nahi bachta."),
   para("Fail din lagatar bhi aa sakte hain. Umeed ghate ki ho to lamba khelne par khatra badhta jata hai.")),
  sub("Unit 3: Kelly ka niyam",
   para("Kelly batata hai kitna daanv sahi hai. Jab umeed ghate ki ho, to sahi daanv = ZERO.")))}

function appKaise(){
 return fold("8. App kaise chalti hai",
  table(["Result","Lagbhag samay"],[["FB","6:20 pm"],["GB","10:15 pm"],["GL","12:15 am"],["DS","5:30 am"]]),
  list([
   "DS ke baad poori line banti hai.",
   "Phir naya scan hota hai.",
   "Us din ki tokri lock hoti hai. Baad me nahi badalti.",
   "13 auto pocket 01 Dec se ginti me.",
   "Nayi cheezein \"Testing\" tab me parakh me hain."]))}

const SAWAL=[
 ["Kya ye pakka number deta hai?","Nahi. Ab tak natija random jaisa hai."],
 ["Pocket asli paisa hai?","Nahi. Sirf kagaz ka hisaab."],
 ["30 jodi roz pass kyun lagti hai?","4 game milakar random 30 bhi lagbhag 76% din pass hoti hai."],
 ["Pass zyada din hai to fayda hai?","Zaruri nahi. Balance dekho, sirf pass ginti nahi."],
 ["Fail ke baad rakam badhayein?","Nahi."],
 ["Kaunsa pocket sahi hai?","Faisla December-January ke baad."],
 ["Naya vichar kahan jata hai?","Testing tab me, pehle parakh hoti hai."]];

tabs.samajh=async function(m){
 m.append(
  el("div",{class:"warn",style:"margin-bottom:12px"},el("b",{},"Kagaz ka khel hai. Asli paisa kabhi nahi. Ye salah ya bhavishyavani nahi.")),
  niyam(),pocketCard(),unit(),percent(),ganit(),jaal(),samajhPaisa(),appKaise(),
  fold("9. Zaruri sawal-jawab",SAWAL.map(([q,a])=>sub(q,el("p",{class:"small",style:"margin:4px 0 0"},a)))))};
})();
