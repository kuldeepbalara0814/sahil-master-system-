"use strict";
/* TESTING WINDOW: naye vichar alag kagaz pocket me (/api/testing). Purane pocket aur 30 jodi isse alag. */
(function(){
const rs=n=>(n<0?"-":"")+"Rs "+Math.abs(Math.round(n)).toLocaleString("en-IN");
const d2=s=>{const [,m,d]=String(s).split("-").map(Number);return d+" "+["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][m-1]};
const p2n=n=>String(n).padStart(2,"0");
function table(head,rows){return el("div",{style:"overflow-x:auto"},el("table",{},el("thead",{},el("tr",{},head.map(h=>el("th",{},h)))),el("tbody",{},rows)))}
function pocket(p,j){
 const t=p.totals,net=p.balance-j.capital;
 return el("div",{class:"card tst-pocket"},
  el("h3",{style:"margin:0 0 6px"},p.naam),
  p.stop?el("div",{class:"warn"},"2 din lagatar fail - niyam: ruko"):null,
  el("p",{class:"small",style:"margin:4px 0"},`Balance ${rs(p.balance)} (`,el("span",{class:net>0?"ok":net<0?"bad":"mut"},rs(net)),`) | pass din ${t.pass_days}/${t.days} (random ${t.expected_pass}) | result hit ${t.hits}/${t.results} (random ${t.expected_hits}) | sabse lambi fail ${t.fail_max}`),
  el("div",{class:"small"},el("b",{},`${j.started?"Agle khel ("+d2(j.play_date)+")":"Abhi ke data se"} (${p.today.length}): `),p.today.map(p2n).join(" ")),
  p.weeks.length?table(["Hafta (se)","Din","Pass","Fayda/Nuksan"],p.weeks.map(w=>el("tr",{},el("td",{},d2(w.week)),el("td",{},w.days),el("td",{},w.pass_days),el("td",{class:w.net>=0?"ok":"bad"},rs(w.net))))):null)}
tabs.testing=async function(m){
 const j=await api("GET","/testing");
 const hafta=await api("GET","/hafta").catch(()=>({text:""}));
 m.append(el("div",{class:"card"},el("h2",{style:"margin:0 0 6px"},"Testing (parakh me)"),
  el("div",{class:"warn"},"Kagaz ka khel hai. Ye naye vichar sirf parakhe ja rahe hai; salah ya bhavishyavani nahi."),
  el("p",{class:"small",style:"margin:6px 0 0"},`Har pocket ${rs(j.capital)}. Ginti ${d2(j.start)} se. Purane pocket aur 30 jodi isse alag hai. Hafte me ek baar neeche ka hafta-wala hisaab dekho.`),
  el("p",{class:"mut small",style:"margin:6px 0 0"},"Pass din aur result hit ko 'random' se milao: usse zyada na ho to fayda saabit nahi. 95 guna par har khel lambe samay me ghate ka hai.")),
  el("div",{class:"card"},el("h3",{style:"margin:0 0 6px"},"Hafte ka tracker"),
   hafta.text?[el("pre",{class:"small",style:"white-space:pre-wrap;margin:0"},hafta.text),el("p",{class:"mut small",style:"margin:6px 0 0"},"Guna 1.00 = random jaisa. Sirf dekhne ke liye; isse tarika apne aap nahi badalta. Hafte me ek baar padho.")]:el("p",{class:"mut"},"Report abhi nahi bani.")),
  ...j.pockets.map(p=>pocket(p,j)))};
})();
