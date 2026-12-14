/* 함대 시뮬레이터 + 게임 데이터 불러오기
   index.html의 전역(S, $, esc, N, fmt, KINDS, ROWS, isAir, used, shipOptions, put, drop, uid, aaRate, defaultRow, draft, cs, curDef, renderSys)을 사용합니다. */
(function(){
'use strict';
/* ---------- 공통 ---------- */
const SMALL=['호위함','구축함'],MID=['순양함'],LARGE=['전투순양함','항공모함','전투함','지원함'],AIRK=['전투기','호위정'];
const SHIPK=[...SMALL,...MID,...LARGE];
const ALIAS={'소형':SMALL,'중형':MID,'대형':LARGE,'함재기':AIRK,'함선':SHIPK};
const DIRECT=new Set(['','캐논','레일건','이온 캐논','펄스 캐논']);
const LAUNCH=new Set(['미사일','어뢰']);
const hitKey=k=>SMALL.includes(k)?'hitS':k==='순양함'?'hitM':k==='전투기'?'hitF':k==='호위정'?'hitC':'hitL';
function parsePrio(s){if(!s)return null;const t=String(s).split('>').map(x=>x.split(/[,/·、]/).map(y=>y.trim()).filter(Boolean).flatMap(y=>ALIAS[y]||[y])).filter(x=>x.length);return t.length?t:null}
const focusK=n=>n>=15?6:n>=13?5:n>=10?4:n>=8?3:n>=5?2:0;
const rnd=a=>a[Math.floor(Math.random()*a.length)];
const clone=o=>JSON.parse(JSON.stringify(o));
/* ---------- 테크 ---------- */
let TECH=null,techLoading=false;
function loadTech(){if(TECH||techLoading)return;techLoading=true;fetch('data/tech.json?t='+Math.floor(Date.now()/36e5)).then(r=>r.ok?r.json():Promise.reject()).then(j=>{TECH=j.ships||{};techLoading=false;if(!$('sim').classList.contains('hidden'))renderSim();if(!$('lib').classList.contains('hidden'))renderLib();if(!$('graph').classList.contains('hidden'))renderLines()}).catch(()=>{TECH={};techLoading=false})}
const ET={sysTaken:'받는 시스템 피해 감소',critDmgAir:'함재기 대상 치명타 피해',rep:'1회 공격당 타격 횟수',row:'배치',syshpMain:'주무기 시스템 체력',critTaken:'받는 치명타 피해 감소',sysCritTaken:'시스템이 받는 치명타 피해 감소',lockSlow:'적 록온 시간 증가',dmg:'대미지',cd:'쿨타임 감소',dur:'지속시간 감소',rt:'비행시간 감소',hit:'명중',hp:'체력',armor:'장갑',shield:'실드',evade:'회피',evM:'미사일 회피',evT:'어뢰 회피',evD:'직사 회피',crit:'치명타율',critDmg:'치명타 피해',icpt:'미사일 요격률',antiIcpt:'피요격 감소',lockEff:'록온 효율',lockT:'록온 시간 감소',syshp:'시스템 체력',repair:'수리 효과'};
function effText(n,lv){if(n.dk)return n.dk+(n.tac==='근사'&&!n.dk.includes('근사')?' (시뮬은 근사 반영)':'');if(!n.e.length)return n.fx?'(시간·조건 효과) '+(Array.isArray(n.fx)?n.fx:[n.fx]).map(f=>fxText(f)).join(' / '):'(시뮬 미반영) '+n.d;const l=Math.max(1,lv||n.max);return n.e.map(e=>{const v=e.v[Math.min(l,e.v.length)-1]||0;const who=e.f?e.f.join('·')+' ':e.cls?e.cls.join('·')+' 대상 ':'';return who+ET[e.t]+' +'+fmt(v)+(e.t==='armor'?'':'%')+(e.t==='crit'?' (피해 '+e.d+'%)':'')}).join(', ')}
const SHIPSTAT=['sysTaken','syshpMain','critTaken','sysCritTaken','lockSlow','hp','armor','shield','evade','evM','evT','evD','icpt','syshp','repair'];
function techMods(gid,lv){const M={ship:{},sys:{},sysHp:{}};const T=TECH&&TECH[gid];if(!T||!lv)return M;
 T.nodes.forEach(n=>{const l=Math.min(n.max,N(lv[n.k]));if(!l)return;n.e.forEach(e=>{const v=e.v[Math.min(l,e.v.length)-1]||0;
  if(e.t==='row'){M.row=v;return}if(e.t==='syshp'){M.sysHp[n.sys]=(M.sysHp[n.sys]||0)+v;return}if(SHIPSTAT.includes(e.t)&&!e.hangar){M.ship[e.t]=(M.ship[e.t]||0)+v;return}(M.sys[n.sys]=M.sys[n.sys]||[]).push({t:e.t,v,f:e.f,cls:e.cls,d:e.d,hangar:e.hangar})})});return M}
function wMods(M,gsys,m,cls){const o={dmg:0,cd:0,dur:0,rt:0,hit:0,rep:0,critDmgAir:0,crit:0,critD:0,critDmg:0,lockT:0,lockEff:0,antiIcpt:0};
 (M.sys[gsys]||[]).forEach(e=>{if(e.f&&!e.f.includes(m.wk||''))return;if(e.t==='hit'&&e.cls&&!(cls&&e.cls.includes(cls)))return;if(e.t==='crit'){o.crit+=e.v;o.critD=Math.max(o.critD,e.d||0);return}if(o[e.t]!==undefined)o[e.t]+=e.v});return o}
const techCost=(gid,lv)=>{const T=TECH&&TECH[gid];if(!T)return 0;return T.nodes.reduce((a,n)=>{const l=Math.min(n.max,N(lv[n.k]));for(let i=0;i<l;i++)a+=N(n.cost[i]);return a},0)};
const techCount=lv=>Object.values(lv||{}).filter(x=>N(x)>0).length;
/* 선행 테크: 선행 칸 중 하나라도 찍혀 있어야 열려요(게임처럼 왼쪽부터). 시스템별 강화 개수 상한도 지켜요. */
function peakMax(n,pk){if(!n.peak)return n.max;let a=0;Object.keys(n.peak).forEach(g=>{if(N(pk)>=+g)a=Math.max(a,N(n.peak[g]))});return Math.min(n.max,a)}
const peakMin=n=>Math.min(...Object.keys(n.peak).map(Number));
const lvOpts=(n,pk)=>n.peak?peakMax(n,pk):n.max;
function techLock(T,lv,n,pk){if(n.peak&&!peakMax(n,pk))return{why:'peak',txt:'정점 '+peakMin(n)+'등급부터'};if(N(lv[n.k])>0)return null;const nm=k=>{const m=T.nodes.find(x=>x.k===k);return m?(m.nm||m.k):k};
 if(n.par.length&&!n.par.some(p=>N(lv[p])>0))return{why:'par',txt:'선행: '+n.par.map(nm).join(' 또는 ')};
 if(n.kind==='enh'){const sy=T.systems.find(x=>x.id===n.sys);const lim=sy&&sy.lim!=null?sy.lim:99;if(T.nodes.filter(m=>m.sys===n.sys&&m.kind==='enh'&&!m.peak&&N(lv[m.k])>0).length>=lim)return{why:'lim',txt:'강화 개수 상한('+lim+'개)'}}
 return null}
/* 선행 칸을 내리면 그 뒤로 이어진 칸도 같이 내려요. 지워진 칸 수를 돌려줘요. */
function techFix(T,lv){if(!T||!lv)return 0;const ok=new Set();let ch=true;while(ch){ch=false;T.nodes.forEach(n=>{if(ok.has(n.k)||!(N(lv[n.k])>0))return;if(!n.par.length||n.par.some(p=>ok.has(p))){ok.add(n.k);ch=true}})}
 let gone=0;Object.keys(lv).forEach(k=>{if(N(lv[k])>0&&!ok.has(k)&&T.nodes.some(n=>n.k===k)){delete lv[k];gone++}});return gone}
window.techLock=techLock;window.peakMax=peakMax;window.techFix=techFix;
function profile(sd){const en=ST[sd==='A'?'B':'A'].entries;const P=[];
 en.forEach(e=>{const sh=shipById(e.sid);if(!sh)return;const d=defOf(sh,e.variant);P.push({kind:sh.kind,air:isAir(sh.kind),w:Math.max(1,N(e.count)),evade:N(d.evade),evM:0,icpt:N(d.icpt)/100})});
 if(!P.length)SHIPK.forEach(k=>P.push({kind:k,air:false,w:1,evade:0,evM:0,icpt:0}));
 const W=P.reduce((a,p)=>a+p.w,0);const icAll=1-P.filter(p=>!p.air&&p.icpt).reduce((a,p)=>a*(1-p.icpt),1);P.forEach(p=>{p.w/=W;if(!p.air)p.icpt=Math.min(.9,icAll)});return P}
const ARMG=Array.from({length:21},(_,i)=>i*50);
const avgArmor=raw=>ARMG.reduce((a,x)=>a+Math.max(raw-x,raw*.1),0)/ARMG.length;
function dpmScore(sh,variant,lv,P,b,pk){const gid=defOf(sh,variant).gid;const M=techMods(gid,lv);let tot=0;
 (used(sh,{variant:variant||'',pick:pk||{},off:{}})||[]).forEach(sy=>(sy.weapons||[]).forEach(w=>P.forEach(p=>{const m=p.air?w.aa:w.ship;if(!m||m.wk==='수리 무인기')return;const o=wMods(M,sy.gsys,m,p.kind);
  let raw=N(m.damage)*(1+(N(b.d)+o.dmg)/100);const cr=N(m.crit)+o.crit,cdm=(N(m.critDmg)||o.critD)+o.critDmg;raw*=1+cr/100*cdm/100;
  const h=m[hitKey(p.kind)];const base=(h===undefined||h==='')?100:N(h);const hit=Math.min(.95,Math.max(0,base/100*(1+o.hit/100-p.evade/100-(LAUNCH.has(m.wk)?p.evM:0)/100)));
  const icf=LAUNCH.has(m.wk)&&!p.air?1-p.icpt*(1-o.antiIcpt/100):1;const per=m.type==='energy'?raw*.5:avgArmor(raw);
  const rt=(N(m.roundtrip)||N(m.out)+N(m.inb))*(1-(N(b.r)+o.rt)/100);const cyc=Math.max(.01,N(m.cooldown)*(1-(N(b.c)+o.cd)/100))+N(m.duration)*(1-(N(b.u)+o.dur)/100)+(rt>0?Math.max(1,rt):0);
  tot+=p.w*per*(N(m.weapons)||1)*(N(m.attacks)||1)*60/cyc*hit*icf*(p.air?N(m.coop||100)/100:1)})));return tot}
function ehpScore(sh,variant,lv,b){const d=defOf(sh,variant);const M=techMods(d.gid,lv).ship;const hp=N(d.hp)*(1+(N(b.hp)+N(M.hp))/100);const ev=Math.min(.9,(N(d.evade)+N(M.evade))/100);
 return hp/(1-ev)*(1+(N(d.armor)+N(b.ar)+N(M.armor))/500)*(1+(N(d.shield)+N(b.sh)+N(M.shield))/200)*(1+N(M.evM)/400+N(M.evT)/400)}
function recommend(sd,e,P0){const sh=shipById(e.sid);if(!sh)return null;const d=defOf(sh,e.variant);const T=TECH&&TECH[d.gid];if(!T)return null;
 const P=P0||profile(sd),b=e.own,mode=e.techMode||'균형',budget=N(e.techBudget);
 const lim={};T.systems.forEach(x=>lim[x.id]=x.lim==null?99:x.lim);
 const nodes=T.nodes.filter(n=>(n.kind==='enh'&&(!n.peak||peakMax(n,e.peak)>0))||(e.techUnlock&&n.kind==='unlock'&&n.e.length)),byK={};nodes.forEach(n=>byK[n.k]=n);
 const lv={};if(e.techUnlock)nodes.filter(n=>n.kind==='unlock').forEach(n=>lv[n.k]=1);
 const d0=dpmScore(sh,e.variant,{},P,b,e.pick)||1,h0=ehpScore(sh,e.variant,{},b)||1;
 const sc=l=>(mode==='생존'?0:dpmScore(sh,e.variant,l,P,b,e.pick)/d0)+(mode==='화력'?0:ehpScore(sh,e.variant,l,b)/h0);
 const cnt=x=>nodes.reduce((a,n)=>a+(n.kind==='enh'&&!n.peak&&n.sys===x&&N(lv[n.k])>0?1:0),0);
 const chain=(n,dep)=>{if(dep>6)return null;if(!n.par.length||n.par.some(p=>N(lv[p])>0))return[];let best=null;n.par.forEach(p=>{const pn=byK[p];if(!pn)return;const c=chain(pn,dep+1);if(c===null)return;const f=[...c,pn];if(!best||f.length<best.length)best=f});return best};
 let cur=sc(lv),spent=0;
 for(let it=0;it<300;it++){let best=null,br=0;
  nodes.forEach(n=>{if(n.kind!=='enh')return;const l=N(lv[n.k]);if(l>=lvOpts(n,e.peak))return;let steps=[[n,l+1]];
   if(l===0){const c=chain(n,0);if(c===null)return;steps=[...c.map(x=>[x,1]),[n,1]]}
   const add={};steps.forEach(([x])=>{if(!(N(lv[x.k])>0)&&!x.peak)add[x.sys]=(add[x.sys]||0)+1});for(const k in add)if(cnt(k)+add[k]>lim[k])return;
   const cost=steps.reduce((a,[x,ll])=>a+N(x.cost[ll-1]),0);if(budget&&spent+cost>budget)return;
   const tl=Object.assign({},lv);steps.forEach(([x,ll])=>tl[x.k]=ll);const g=sc(tl)-cur;if(g<=1e-6)return;const r=g/Math.max(.5,cost);if(r>br){br=r;best={tl,cost}}});
  if(!best)break;Object.assign(lv,best.tl);cur=sc(lv);spent+=best.cost}
 return{lv,dpm:dpmScore(sh,e.variant,lv,P,b,e.pick)/d0-1,ehp:ehpScore(sh,e.variant,lv,b)/h0-1,cost:spent}}

/* ---------- 특수 효과 (고유 능력·지원 장비·전략 스킬) ---------- */
const FXS={evAir:'함재기 공격 회피',repair:'수리 효과',lockT:'록온 시간 감소',critDmg:'치명타 피해',flat:'1발 대미지',rep:'1회 공격당 타격 횟수',critTaken:'받는 치명타 피해 감소',sysCritTaken:'시스템이 받는 치명타 피해 감소',hit:'명중률',dmg:'대미지',cd:'쿨타임 감소',dur:'공격 시간 감소',crit:'치명타',evade:'회피',evM:'미사일 회피',evT:'어뢰 회피',evD:'직사 회피',evAir:'함재기 공격 회피',dmgTE:'받는 에너지 피해 감소',dmgTP:'받는 실탄 피해 감소',lockEff:'록온 효율',shield:'실드',armor:'장갑',antiIcpt:'피요격 감소'};
function fxText(f){if(!f)return'';const who=f.ownAir?'탑재 함재기':f.who==='ally'?'아군'+(f.sameCo?' 같은 회사':'')+(f.co?' '+f.co:'')+(f.cls&&f.cls.length?' '+f.cls.join('·'):'')+(f.row?' '+f.row:'')+(f.air?' 함재기':'')+(f.count?' 최대 '+f.count+'척':''):f.who==='enemy'?'적'+(f.air?' 함재기':'')+(f.count?' 최대 '+f.count+'척':''):'자신';
 const SPX={repTaken:e=>'받는 수리 효과 +'+e.v+'%',fxDur:e=>(e.who==='enemy'?'방해':'지원')+' 효과 지속시간 +'+e.v+'%',fxBoost:e=>(e.who==='enemy'?'방해':'지원')+' 효과 강화',fxGive:e=>'지원 시 '+(FXS[e.st]||e.st)+' +'+e.v+'%',fxCount:e=>(e.who==='enemy'?'방해':'지원')+' 대상 +'+e.v,fxPrio:e=>(e.cls||[]).join('·')+' 먼저 지원',fxFresh:()=>'방해받지 않은 목표 먼저 방해',sysPrio:e=>e.type+' 시스템 먼저 공격',sysDmg:e=>'시스템 피해 +'+e.v+'%',sysChain:e=>e.p+'% 확률로 다른 시스템 '+e.n+'개에도 피해',sysEff:e=>'시스템 피해 확률 +'+e.v+'%',nth:e=>(e.wk?e.wk.join('·'):'주무기')+' '+e.n+'라운드마다 강화',firstN:e=>'첫 '+e.n+'라운드 강화',afterN:e=>e.n+'라운드 후 강화',perRound:e=>'라운드마다 '+(e.st==='sysDmg'?'시스템 피해 ':'대미지 ')+(e.v>0?'+':'')+e.v+'%',onBreak:()=>'시스템 파괴 시 추가 효과',shPen:e=>'실드 '+e.v+'% 무시',spAmmo:e=>'특수탄',spread:e=>'목표 '+e.v+'개로 분산',lowHp:()=>'내구도 낮은 목표 우선',onKill:()=>'격침 시 추가 효과',dmgAcc:()=>'누적 피해 보너스',prioBy:e=>({aa:'방공 최고',lowhp:'내구도 최저',armor:'장갑 최고',hp:'내구도 최고',fire:'화력 최고'})[e.by]+' 목표 우선',prioRow:e=>e.row+' 우선',distinct:()=>'서로 다른 목표 우선',sync:()=>'같은 목표 집중',noPrio:()=>'목표 우선순위 무시',disguise:e=>e.kind+'(으)로 위장',onAirHit:()=>'함재기에 맞으면 추가 효과',bail:()=>'귀환',airRet:e=>'귀환 함재기 '+e.rep+'% 수리',icptAdj:()=>'요격 범위 인접 열까지',muteAll:()=>'무기 정지',fillFront:()=>'전열이 비면 전열로',volley:e=>'목표 '+e.v+'개 추가 사격',streak:()=>'연속 타격 보너스',repCo:e=>'같은 회사 수리 +'+e.v+'%',prio:e=>(e.main?'주무기 ':'')+(e.wk?e.wk.join('·')+' ':'')+(e.cls||[]).join('·')+' 우선 타격',follow:e=>(e.wk?e.wk.join('·'):'모든 무기')+'가 주무기 목표를 같이 공격',mute:()=>'주무기 외 무기 정지',fleetFocus:()=>'함대 집중 공격 규칙 적용',cover:e=>e.row?`${e.dur}초 동안 ${e.row} 아군 함선 엄호`:`아군 ${(e.cls||[]).join('·')} 내구도 ${e.hp}% 미만이면 ${e.dur}초 엄호(최대 ${e.max}회)`,coverDur:e=>'엄호 시간 +'+e.v+'초',coverMax:e=>'엄호 대상 수 +'+e.v,coverRep:e=>'엄호 대상 내구도 '+e.v+'% 수리',coveredDmg:e=>'엄호받는 아군 대미지 +'+e.v+'%',coverArm:e=>'엄호 1개당 장갑 +'+e.v,coverFlat:e=>'엄호 1개당 발사형 무기 1발 대미지 +'+e.v,coverDmg:e=>'엄호 1개당 발사형 무기 대미지 +'+e.v+'%',selfRep:e=>'수리 무인기가 자신을 수리'+(N(e.v)?' (수리 효과 +'+e.v+'%)':''),execRep:e=>'목표 내구도 '+e.hp+'% 미만이면 타격 +'+e.v,execCritDmg:e=>'목표 내구도 '+e.hp+'% 미만이면 치명타 피해 +'+e.v+'%',execHit:e=>'목표 내구도 '+e.hp+'% '+(e.above?'초과':'미만')+'면 명중 +'+e.v+'%',execCrit:e=>'목표 내구도 '+e.hp+'% 미만이면 치명타율 +'+e.v+'%',stepCrit:e=>'목표 내구도 '+e.per+'% 감소마다 치명타율 +'+e.v+'%',retreat:e=>e.row+'로 철수'+(e.free?'하고 록온에서 벗어남':''),shake:e=>(N(e.p)<100?e.p+'% 확률로 ':'')+'적 록온에서 벗어남'};
 const ef=(f.eff||[]).map(e=>SPX[e.s]?SPX[e.s](e):(e.main?'주무기 ':'')+(e.wk?e.wk.join('·')+' ':'')+(e.dtype==='energy'?'에너지 무기 ':'')+(e.vs?e.vs.join('·')+' 대상 ':'')+(e.vsAir?'함재기 대상 ':'')+(e.vsShip?'함선 대상 ':'')+(FXS[e.s]||e.s)+' '+(N(e.v)>0?'+':'')+fmt(e.v)+(e.s==='armor'?'':'%')+(e.s==='crit'&&e.d?' (피해 '+e.d+'%)':'')).join(', ');
 const tm=f.hp?` · 체력 ${f.hp}% 이하일 때${f.dur?' '+f.dur+'초 동안':''}`:f.period?` · ${fmt(f.period)}초마다${f.dur?' '+fmt(f.dur)+'초 동안':''}`:f.dur?` · 전투 시작 후 ${fmt(f.dur)}초 동안`:' · 상시';
 return `${who}: ${ef}${tm}${f.est?' (추정값)':''}`}
window.fxText=fxText;
function fxFor(sh,variant,pick){const d=defOf(sh,variant);const all=sysOf(sh,{variant})||[],us=used(sh,{variant:variant||'',pick:pick||{},off:{}})||[];
 const modG=new Set(all.filter(x=>x.mod&&x.gsys).map(x=>x.gsys)),useG=new Set(us.map(x=>x.gsys));return (d.fx||[]).filter(f=>!f.gsys||!modG.has(f.gsys)||useG.has(f.gsys))}
function techFx(gid,lv){const T=TECH&&TECH[gid];if(!T||!lv)return[];return T.nodes.filter(n=>n.fx&&N(lv[n.k])>0).flatMap(n=>Array.isArray(n.fx)?n.fx:[n.fx])}
window.techTreeHTML=function(gid){if(!gid)return'';if(!TECH){loadTech();return'<p class="note">테크 트리 불러오는 중…</p>'}const T=TECH[gid];if(!T)return'<p class="note">테크 트리 데이터가 없어요.</p>';
 const nm=k=>{const n=T.nodes.find(x=>x.k===k);return n?(n.nm||k):k};
 return `<details class="group" style="margin:8px 0"><summary><b>테크 트리</b> <span class="note">(${T.nodes.filter(n=>n.kind==='enh').length}개 항목)</span></summary>`+T.systems.map(sy=>{const ns=T.nodes.filter(n=>n.sys===sy.id&&!(n.kind==='unlock'&&!n.e.length));if(!ns.length)return'';
  return `<h3 class="libhd" style="font-size:14px">${esc(sy.name)} <span class="badge">강화 가능 ${sy.lim==null?'-':sy.lim}개</span></h3><div class="tblwrap"><table class="tbl"><tr><th>항목</th><th style="text-align:left">최대 효과</th><th>최대 레벨</th><th>포인트</th><th style="text-align:left">선행</th></tr>`+ns.map(n=>`<tr><td>${esc(n.nm||n.k)}${n.kind==='unlock'?' <span class="badge">영구 해금</span>':''}${n.peak?' <span class="badge">정점</span>':''}</td><td style="text-align:left;white-space:normal;min-width:220px">${esc(effText(n,n.max))}</td><td>${n.max}</td><td>${n.cost.map(x=>fmt(x)).join('/')}</td><td style="text-align:left">${esc([n.par.map(nm).join(' 또는 '),n.peak?'정점 등급별 최대 레벨: '+[...new Set(Object.values(n.peak))].map(a=>'Lv'+a+'='+Math.min(...Object.keys(n.peak).filter(g=>n.peak[g]===a).map(Number))+'등급').join(', '):''].filter(Boolean).join(' / '))||'-'}</td></tr>`).join('')+'</table></div>'}).join('')+'</details>'};
const LTC=new WeakMap();
window.lineHangarO=function(sh,l,sys){const gid=defOf(sh,l.variant).gid;if(!gid||!TECH||!l.tech||!Object.keys(l.tech).length)return null;const M=techMods(gid,l.tech);const o={dmg:0,cd:0,dur:0,rt:0,hit:0,lockT:0};hangarEffects(M,sys).forEach(e=>{if(o[e.t]!==undefined&&!e.cls)o[e.t]+=e.v});return o};const HC2K={hitS:'호위함',hitM:'순양함',hitL:'전투순양함',hitF:'전투기',hitC:'호위정'};
window.lineTechO=function(sh,l,sy,m,hc){const gid=defOf(sh,l.variant).gid;if(!gid||!TECH||!l.tech||!Object.keys(l.tech).length)return null;const key=gid+JSON.stringify(l.tech);let c=LTC.get(l);if(!c||c.k!==key){c={k:key,m:techMods(gid,l.tech)};LTC.set(l,c)}return wMods(c.m,sy.gsys,m,HC2K[hc]||null)};
window.lineTechHTML=function(l,i){const sh=shipById(l.sid);if(!sh)return'';const d=defOf(sh,l.variant);if(!d.gid)return'';if(!TECH){loadTech();return'<p class="note">테크 불러오는 중…</p>'}const T=TECH[d.gid];if(!T)return'';
 const lv=l.tech||{};const allL=sysOf(sh,l)||[],usedL=used(sh,l)||[];const hide=new Set(allL.filter(x=>x.mod&&x.gsys&&!usedL.includes(x)).map(x=>x.gsys));
 const wsys=new Set([...usedL.map(x=>x.gsys),...activeDocks(sh,l).map(k=>k.sys)]);let body='';
 T.systems.forEach(sy=>{if(hide.has(sy.id)||!wsys.has(sy.id))return;const rel=new Set(T.nodes.filter(n=>n.sys===sy.id&&n.e.some(x=>['dmg','cd','dur','rt','hit','lockT','rep'].includes(x.t))).map(n=>n.k));if(!rel.size)return;let grow=true;while(grow){grow=false;T.nodes.forEach(n=>{if(rel.has(n.k))n.par.forEach(p=>{if(!rel.has(p)){rel.add(p);grow=true}})})}const ns=T.nodes.filter(n=>n.sys===sy.id&&rel.has(n.k));
  const used_=T.nodes.filter(n=>n.sys===sy.id&&n.kind==='enh'&&N(lv[n.k])>0).length;
  body+=`<h3 class="libhd" style="font-size:14px">${esc(sy.name)} <span class="badge">강화 ${used_}/${sy.lim==null?'-':sy.lim}</span></h3>`+ns.map(n=>{const v=N(lv[n.k]);const lk=techLock(T,lv,n);return `<div class="row" style="margin:4px 0"><div style="flex:3;min-width:0"><b style="font-size:14px">${esc(n.nm||n.k)}</b>${n.kind==='unlock'?' <span class="badge">영구 해금</span>':''}${lk?` <span class="badge" style="background:#f2f4f7;color:#667085">🔒 ${esc(lk.txt)}</span>`:''}<br><small>${esc(effText(n,v||n.max))}${v?'':' (최대 기준)'}</small></div><select style="flex:0 0 76px" data-ltk="${i}:${n.k}" ${lk?'disabled':''}>${Array.from({length:n.max+1},(_,x)=>`<option value="${x}" ${x===v?'selected':''}>${x?'Lv'+x:'—'}</option>`).join('')}</select></div>`}).join('')});
 if(!body)return'';const cnt=Object.values(lv).filter(x=>N(x)>0).length;
 return `<details class="group" style="margin-top:10px" ${l._topen?'open':''} data-ltopen="${i}"><summary><b>테크</b> <span class="note">${cnt}개 찍음 · 포인트 ${fmt(techCost(d.gid,lv))} · 대미지에 영향 주는 항목과 그 선행 테크만 표시</span></summary><div class="actions"><button data-lrec="${i}" class="primary">화력 추천 테크 적용</button><button data-lreset="${i}">무강화</button></div>${body}</details>`};
window.lineTechAct=function(l,act,k,v){if(act==='set'){l.tech=l.tech||{};if(v)l.tech[k]=v;else delete l.tech[k];const sh=shipById(l.sid),g=sh&&defOf(sh,l.variant).gid;const gone=g&&TECH?techFix(TECH[g],l.tech):0;if(gone)setTimeout(()=>toast('cmpMsg','선행 테크가 빠져서 뒤에 이어진 테크 '+gone+'개도 해제했어요'),0);return}
 if(act==='reset'){l.tech={};return}
 if(act==='rec'){const hc=$('hitCls').value;const P=hc?[{kind:HC2K[hc],air:hc==='hitF'||hc==='hitC',w:1,evade:0,evM:0,icpt:0}]:SHIPK.map(k=>({kind:k,air:false,w:1/SHIPK.length,evade:0,evM:0,icpt:0}));
  const r=recommend('A',{sid:l.sid,variant:l.variant,pick:l.pick,own:Object.assign({hp:0,ar:0,sh:0},l.own),techMode:'화력',techBudget:'',techUnlock:true},P);if(r)l.tech=r.lv}};
const openTech=new Set();
function techHTML(sd,e,i){const sh=shipById(e.sid);if(!sh)return'';const d=defOf(sh,e.variant);
 if(!d.gid)return `<p class="note">테크: 이 함선은 게임 데이터와 연결되지 않았어요. 위키 편집기에서 "게임 데이터에서 불러오기"를 하면 테크를 찍을 수 있어요.</p>`;
 if(!TECH)return '<p class="note">테크 데이터를 불러오는 중…</p>';const T=TECH[d.gid];if(!T)return '<p class="note">테크 데이터가 없는 함선이에요.</p>';
 const lv=e.tech||{},key=sd+i;const nm=x=>(T.systems.find(s=>s.id===x)||{}).name||x;
 const allL=sysOf(sh,{variant:e.variant})||[],usedL=used(sh,{variant:e.variant||'',pick:e.pick||{},off:{}})||[];const hide=new Set(allL.filter(x=>x.mod&&x.gsys&&!usedL.includes(x)).map(x=>x.gsys));
 let body='';T.systems.forEach(sy=>{if(hide.has(sy.id))return;const ns=T.nodes.filter(n=>n.sys===sy.id&&(n.kind==='enh'||n.e.length));if(!ns.length)return;
  const used_=ns.filter(n=>n.kind==='enh'&&!n.peak&&N(lv[n.k])>0).length;const over=sy.lim!=null&&used_>sy.lim;
  body+=`<h3 class="libhd" style="font-size:14px">${esc(sy.name)} <span class="badge" ${over?'style="background:#fee4e2;color:#b42318"':''}>강화 ${used_}/${sy.lim==null?'-':sy.lim}</span></h3>`+ns.map(n=>{const l=N(lv[n.k]);const miss=l>0&&n.par.length&&!n.par.some(p=>N(lv[p])>0);const lk=techLock(T,lv,n,e.peak);
   return `<div class="row" style="margin:4px 0;align-items:center"><div style="flex:3;min-width:0"><b style="font-size:14px">${esc(n.nm||n.k)}</b>${n.kind==='unlock'?' <span class="badge">영구 해금</span>':''}${n.peak?' <span class="badge">정점</span>':''}${miss?' <span class="badge" style="background:#fee4e2;color:#b42318">선행 테크 필요</span>':''}${lk?` <span class="badge" style="background:#f2f4f7;color:#667085">🔒 ${esc(lk.txt)}</span>`:''}<br><small>${esc(effText(n,l||n.max))}${l?'':' (최대 기준)'}</small></div><select style="flex:0 0 76px" data-s="${sd}" data-i="${i}" data-tk="${n.k}" ${lk?'disabled':''}>${Array.from({length:Math.max(l,lvOpts(n,e.peak))+1},(_,x)=>`<option value="${x}" ${x===l?'selected':''}>${x?'Lv'+x:'—'}</option>`).join('')}</select></div>`}).join('')});
 const rec=e._rec?`<p class="note">추천 적용 결과: 화력 지수 ${e._rec.dpm>=0?'+':''}${fmt(Math.round(e._rec.dpm*1000)/10)}%, 생존 지수 ${e._rec.ehp>=0?'+':''}${fmt(Math.round(e._rec.ehp*1000)/10)}%, 테크 포인트 ${fmt(e._rec.cost)}</p>`:'';
 return `<details style="margin-top:8px" data-topen="${key}" ${openTech.has(key)?'open':''}><summary class="note"><b>테크</b> · ${techCount(lv)}개 찍음 · 포인트 ${fmt(techCost(d.gid,lv))}</summary><div class="group" style="margin-top:8px">
 <div class="grid3"><div><label>추천 기준</label><select data-s="${sd}" data-i="${i}" data-tf="techMode">${['균형','화력','생존'].map(x=>`<option ${(e.techMode||'균형')===x?'selected':''}>${x}</option>`).join('')}</select></div><div><label>테크 포인트 상한 (비우면 무제한)</label><input type="number" min="0" step="1" data-s="${sd}" data-i="${i}" data-tf="techBudget" value="${esc(e.techBudget||'')}"></div><div><label class="itemline" style="margin-top:24px"><input type="checkbox" data-s="${sd}" data-i="${i}" data-tf="techUnlock" ${e.techUnlock?'checked':''}> 영구 해금 포함</label></div>${T.peakHp?`<div><label>정점 등급 (0~${T.peakHp.length})</label><input type="number" min="0" max="${T.peakHp.length}" step="1" data-s="${sd}" data-i="${i}" data-tf="peak" value="${esc(e.peak||0)}"></div>`:''}</div>${T.peakHp&&N(e.peak)?`<p class="note">정점 ${N(e.peak)}등급: 내구도 +${fmt(T.peakHp[Math.min(T.peakHp.length,N(e.peak))-1])}</p>`:''}
 <div class="actions"><button data-s="${sd}" data-i="${i}" data-trec="1" class="primary">추천 테크 적용</button><button data-s="${sd}" data-i="${i}" data-treset="1">무강화로 되돌리기</button></div>${rec}
 <p class="note">추천은 상대 함대(없으면 함선 전체 평균)의 명중률·회피·요격을 반영해, 실탄은 장갑 0~1000, 에너지는 실드 0~100%에 걸친 DPM 평균(그래프 아래 넓이)과 유효 체력이 가장 많이 오르는 순서로 골라요. 시스템별 강화 개수 제한과 선행 테크를 지켜요.</p>${body}</div></details>`}


/* ---------- 게임 데이터 불러오기 (위키 편집기) ---------- */
let GAME=null,gameLoading=false,gq='',gsel='';
function loadGame(){if(GAME||gameLoading)return;gameLoading=true;
 fetch('data/game_data.json?t='+Math.floor(Date.now()/36e5)).then(r=>r.ok?r.json():Promise.reject()).then(j=>{GAME=j;gameLoading=false;renderImport()}).catch(()=>{gameLoading=false;GAME={ships:[],err:1};renderImport()})}
const codes=n=>new Set((String(n||'').match(/[A-Za-z]{1,5}[0-9]*-[0-9A-Za-z\-x/]+|[A-Za-z]+[0-9]{2,}/g)||[]).map(x=>x.toUpperCase()));
const SIMK=['shred','shredDur','shredMax','wk','lock','prio','hitS','hitM','hitL','hitF','hitC','out','inb','crit','critDmg','sysEff','sysCoef','lockEff'];
function matchW(uw,gws){const uc=codes(uw.name);let best=null,bs=0;
 gws.forEach(gw=>{let sc=0;codes(gw.name).forEach(c=>{if(uc.has(c))sc+=10});['ship','aa'].forEach(m=>{const a=uw[m],b=gw[m];if(a&&b&&Number(a.damage)===Number(b.damage)&&Number(a.cooldown)===Number(b.cooldown))sc+=3});if(sc>bs){best=gw;bs=sc}});return bs>0?best:null}
function fillDef(d,g){Object.assign(d,{hp:g.hp,armor:g.armor,shield:g.shield,gid:g.id,role:g.roleKo||'',fx:clone(g.fx||[]),co:g.co||'',flag:clone(g.flag||[]),src:'비리비리 위키 공식 설정 덤프 #'+g.id+' '+g.name});if(g.row)d.row=g.row;if(g.icpt){d.icpt=g.icpt;d.icptScope=g.icptScope}
 const by={};g.systems.forEach(s=>{if(by[s.kind]===undefined)by[s.kind]=s.hp});
 [['armor','armorSysHp'],['power','powerSysHp'],['cmd','cmdSysHp'],['energy','energySysHp'],['hangar','hangarSysHp']].forEach(([k,f])=>{if(by[k]!==undefined)d[f]=by[k]})}
function importStats(g){fillDef(curDef(),g);const hp={};g.systems.forEach(s=>hp[s.name]=s.hp);let n=0,miss=[];
 cs().forEach(sy=>(sy.weapons||[]).forEach(uw=>{let gw=matchW(uw,g.weapons);if(!gw&&/^M/.test(sy.label))gw=g.weapons.find(x=>x.main);if(!gw){miss.push(uw.name);return}n++;
  if(hp[gw.sys])sy.sysHp=hp[gw.sys];sy.gsys=String(gw.sysId);sy.sysType=gw.main?'주무기':'무기';['ship','aa'].forEach(m=>{if(uw[m]&&gw[m])SIMK.forEach(k=>{if(gw[m][k]!==undefined&&gw[m][k]!=='')uw[m][k]=gw[m][k]})})}));
 return `전투 스탯을 채웠고 무기 ${n}개에 시뮬레이터 값을 넣었어요.`+(miss.length?` 짝을 못 찾은 무기: ${miss.join(', ')}`:'')+' 저장을 눌러야 반영돼요.'}
function importAll(g){fillDef(curDef(),g);const groups=[];g.weapons.forEach(w=>{let gr=groups.find(x=>x.sys===w.sys);if(!gr){gr={sys:w.sys,main:false,ws:[]};groups.push(gr)}gr.ws.push(w);if(w.main)gr.main=true});
 groups.sort((a,b)=>b.main-a.main);const names=['M','A','B','C','D','E','F','G','H','I','J','K','L'],hp={};g.systems.forEach(s=>hp[s.name]=s.hp);
 const list=cs();list.splice(0,list.length,...groups.map((gr,i)=>({label:names[i]||'S'+i,mod:false,slot:'',sysHp:hp[gr.sys]||'',gsys:String(gr.ws[0].sysId),sysType:gr.main?'주무기':'무기',weapons:gr.ws.map(w=>({name:w.name,ship:w.ship?clone(w.ship):null,aa:w.aa?clone(w.aa):null}))})));
 if(!$('f_name').value.trim())$('f_name').value=g.name;if(KINDS.includes(g.kind)&&vi0())$('f_kind').value=g.kind;
 return `무기 시스템 ${groups.length}개를 불러왔어요. 무기 이름은 중국어 원문이라 필요하면 고쳐 주세요. 저장을 눌러야 반영돼요.`}
function vi0(){try{return cs()===draft.systems}catch{return true}}
window.renderImport=function(){const box=$('gameImport');if(!box)return;if(!GAME){box.innerHTML='<h3>게임 데이터에서 불러오기</h3><p class="note">불러오는 중…</p>';loadGame();return}
 if(GAME.err){box.innerHTML='<h3>게임 데이터에서 불러오기</h3><p class="note">data/game_data.json을 불러오지 못했어요.</p>';return}
 const q=gq.trim().toLowerCase(),list=GAME.ships.filter(s=>!q||s.name.toLowerCase().includes(q)||(s.nameCn||'').includes(q)||s.kind.includes(q)||s.id.includes(q)||(s.roleKo||'').includes(q)).slice(0,300);
 if(!list.some(s=>s.id===gsel))gsel=(list[0]||{}).id||'';
 box.innerHTML=`<h3>게임 데이터에서 불러오기</h3><p class="note" style="margin:0 0 8px">비리비리 위키의 공식 설정값(${GAME.ships.length}척, 강화 전 기본값)이에요. 한국어 이름, 중국어 원문, 함종(예: 순양함), 모델 번호로 찾을 수 있어요. 지금 편집 중인 변형에 적용돼요.</p><div class="grid"><div><label>검색</label><input id="gImpQ" value="${esc(gq)}" placeholder="예: 라이트콘, FG300, 순양함"></div><div><label>게임 함선 (${list.length})</label><select id="gImpSel">${list.map(s=>`<option value="${esc(s.id)}" ${s.id===gsel?'selected':''}>${esc(s.name)} · ${esc(s.kind)}${s.roleKo?' · '+esc(s.roleKo):''}</option>`).join('')}</select></div></div><div class="actions"><button id="gImpStats">전투 스탯·시뮬 값만 채우기</button><button id="gImpAll" class="secondary">무기 시스템까지 전부 덮어쓰기</button></div><p class="note" id="gImpMsg"></p>`;
 $('gImpQ').oninput=e=>{gq=e.target.value;const c=e.target.selectionStart;renderImport();const i=$('gImpQ');i.focus();i.setSelectionRange(c,c)};
 $('gImpSel').onchange=e=>{gsel=e.target.value};
 const g=()=>GAME.ships.find(s=>s.id===gsel);
 $('gImpStats').onclick=()=>{const x=g();if(!x)return;const m=importStats(x);renderSys();$('gImpMsg').textContent=m};
 $('gImpAll').onclick=e=>arm(e.target,()=>{const x=g();if(!x)return;const m=importAll(x);renderSys();$('gImpMsg').textContent=m})};

/* ---------- 시뮬레이터 상태 ---------- */
const newEntry=sid=>({sid:sid||'',variant:'',pick:{},count:1,row:'',carrier:'',tech:{},techMode:'균형',techBudget:'',techUnlock:false,peak:0,own:{d:0,c:0,u:0,r:0,hp:0,ar:0,sh:0},car:{d:0,c:0,u:0,r:0,hp:0}});
const newSide=()=>({entries:[],opt:{focus:true,red:0,flag:''}});
let ST={name:'',A:newSide(),B:newSide(),opt:{runs:100,maxT:1200,hitOn:true,overlap:true,sysOn:true}};
let RES=null,running=false,curFleetId='';
const SIDEN={A:'아군',B:'적군'};
function shipById(id){return S.ships.find(s=>s.id===id)}
function defOf(sh,variant){const v=variant&&(sh.variants||[]).find(x=>x.label===variant);return (v?v.def:sh.def)||{}}

function entryHTML(sd,e,i){const sh=shipById(e.sid);const air=sh&&isAir(sh.kind);const d=sh?defOf(sh,e.variant):{};
 const vs=sh&&(sh.variants||[]).length?`<div><label>변형</label><select data-s="${sd}" data-i="${i}" data-f="variant">${[['',sh.vlabel||'A'],...sh.variants.map(v=>[v.label,v.label])].map(([v,n])=>`<option value="${esc(v)}" ${(e.variant||'')===v?'selected':''}>${esc(n)}형</option>`).join('')}</select></div>`:'';
 const rowSel=air?'':`<div><label>열</label><select data-s="${sd}" data-i="${i}" data-f="row"><option value="">기본 (${esc(d.row||defaultRow(sh?sh.kind:''))})</option>${ROWS.map(r=>`<option ${e.row===r?'selected':''}>${r}</option>`).join('')}</select></div>`;
 const carSel='';
 const inp=(g,k,l)=>`<div><label>${l}</label><input type="number" step="any" data-s="${sd}" data-i="${i}" data-g="${g}" data-f="${k}" value="${esc(e[g][k])}"></div>`;
 const buffs=g=>[['d','대미지 증가 (%)'],['c','쿨타임 감소 (%)'],['u','지속시간 감소 (%)'],['r','왕복시간 감소 (%)'],['hp','체력 증가 (%)']].map(([k,l])=>inp(g,k,l)).join('')+inp(g,'ar','장갑 +')+inp(g,'sh','실드 + (%p)');
 const mlist=sh?(sysOf(sh,{variant:e.variant})||[]):[];const slots=[...new Set(mlist.filter(x=>x.mod).map(x=>x.slot||x.label))];
 const modSel=slots.map(k=>{const ms=mlist.filter(x=>x.mod&&(x.slot||x.label)===k),pk=(e.pick||{})[k],c=pk!==undefined?pk:ms[0].label;return `<div><label>모듈 ${esc(k)}</label><select data-s="${sd}" data-i="${i}" data-pk="${esc(k)}">${ms.map(m=>`<option value="${esc(m.label)}" ${m.label===c?'selected':''}>${esc(m.label)}${m.sysName?' '+esc(m.sysName):''}</option>`).join('')}<option value="" ${c===''?'selected':''}>사용 안 함</option></select></div>`}).join('');
 const warn=sh&&!N(d.hp)?'<p class="note" style="color:#b42318">이 함선은 체력이 입력되지 않았어요. 위키에서 전투 스탯을 먼저 채워 주세요.</p>':'';
 return `<div class="item"><div class="row"><b style="flex:0 0 auto">${i+1}.</b><select data-s="${sd}" data-i="${i}" data-f="sid">${KINDS.filter(k=>!AIRK.includes(k)).map(k=>shipOptions(e.sid,k)).join('')||'<option value="">위키에 함선이 없어요</option>'}</select><button class="danger" data-s="${sd}" data-del="${i}" style="flex:0 0 auto">삭제</button></div>${warn}
 <div class="grid3" style="margin-top:8px">${vs}<div><label>수량</label><input type="number" min="1" step="1" data-s="${sd}" data-i="${i}" data-f="count" value="${esc(e.count)}"></div>${rowSel}${carSel}</div>${modSel?`<div class="grid3" style="margin-top:8px">${modSel}</div>`:''}
 <details style="margin-top:8px" ${['d','c','u','r','hp','ar','sh'].some(k=>N(e.own[k]))?'open':''}><summary class="note"><b>버프 입력</b></summary><div class="group" style="margin-top:8px"><h3>자체 버프</h3><div class="grid">${buffs('own')}</div></div></details>${sh?hangUI(sh,e,sd+':'+i):''}${fxHTML(sd,e,i)}${techHTML(sd,e,i)}</div>`}
function fxHTML(sd,e,i){const sh=shipById(e.sid);if(!sh)return'';const d=defOf(sh,e.variant);const L=[...fxFor(sh,e.variant,e.pick),...techFx(d.gid,e.tech)];if(!L.length)return'';
 return `<details style="margin-top:8px"><summary class="note"><b>특수 효과</b> · ${L.length}개${e.fxOff?' · 꺼짐':''}</summary><div class="group" style="margin-top:8px"><label class="itemline"><input type="checkbox" data-s="${sd}" data-i="${i}" data-tf="fxOn" ${e.fxOff?'':'checked'}> 시뮬레이션에 반영</label>${L.map(f=>`<p class="note" style="margin:6px 0"><b>${esc(f.n||'')}</b> <span class="badge">${esc(f.src||'')}</span><br>${esc(fxText(f))}</p>`).join('')}</div></details>`}
const FLAG={'舰队集火':'함대 집중 공격: 선택 가능한 적이 5/8/10/13/15개 이상이면 2/3/4/5/6개에 우선 집중해요.','激进战损':'공격적 손실 감수: 함대 전체가 최대한 화력을 모아요. 집중 타깃 수 −1로 계산해요(추정).','激进战损I':'공격적 손실 감수 I: 집중 타깃 수 −1로 계산해요(추정).','庇护作战':'비호 작전: 여러 함대에게 동시에 공격받을 때 주 목표가 아닌 함대 최대 3개의 피해를 줄여요. 1:1 전투에서는 적용되지 않아요.'};
const flagOf=(sd,i)=>{const e=ST[sd].entries[i];const sh=e&&shipById(e.sid);return sh?(defOf(sh,e.variant).flag||[]):[]};
function sideHTML(sd){const s=ST[sd],o=s.opt;const fi=o.flag===''||o.flag===undefined?-1:+o.flag;const fl=fi>=0?flagOf(sd,fi):[];
 return `<div class="panel"><h2>${SIDEN[sd]} 함대</h2>${s.entries.map((e,i)=>entryHTML(sd,e,i)).join('')||'<p class="note">함선을 추가해 주세요.</p>'}<div class="actions"><button class="primary" data-s="${sd}" data-add="1">+ 함선 추가</button></div>
 <details class="group" style="margin-top:10px" open><summary><b>기함 · 기함 전술</b></summary><div class="grid" style="margin-top:8px"><div><label>기함</label><select data-s="${sd}" data-o="flag"><option value="">지정 안 함</option>${s.entries.map((e,i)=>{const sh=shipById(e.sid);return sh?`<option value="${i}" ${fi===i?'selected':''}>${i+1}. ${esc(sh.name)}</option>`:''}).join('')}</select></div><div><label>집중 타깃 수 감소</label><select data-s="${sd}" data-o="red">${[0,1,2,3].map(n=>`<option value="${n}" ${N(o.red)===n?'selected':''}>${n?'−'+n:'없음'}</option>`).join('')}</select></div><div class="wide"><label class="itemline"><input type="checkbox" data-s="${sd}" data-o="focus" ${o.focus?'checked':''}> 함대 집중 공격 적용</label></div></div>${fl.length?fl.map(x=>`<p class="note" style="margin:6px 0"><b>${esc(x)}</b> ${esc(FLAG[x]||'(시뮬 미반영)')}</p>`).join(''):'<p class="note">기함을 고르면 그 함선의 기함 전술이 표시돼요. 디버프는 각 함선의 테크에서 적용돼요.</p>'}</details></div>`}
window.renderSim=function(){const r=$('simRoot');if(!r)return;const o=ST.opt;loadTech();
 const fl=S.fleets.slice().sort((a,b)=>(b.updatedAt||0)-(a.updatedAt||0));
 r.innerHTML=`<div class="panel"><h2>함대 시뮬레이터</h2><p class="note">위키에 입력한 전투 스탯으로 아군과 적군이 싸우는 과정을 시간 순서대로 계산해요. 같은 순위 타깃은 랜덤이라 여러 번 돌려서 평균을 보여 줘요. 모듈은 슬롯마다 첫 번째 모듈을 써요.</p>
 <div class="grid"><div><label>저장된 편성</label><select id="simLoad"><option value="">새 편성</option>${fl.map(x=>`<option value="${esc(x.id)}" ${x.id===curFleetId?'selected':''}>${esc(x.name)}</option>`).join('')}</select></div><div><label>편성 이름</label><input id="simName" value="${esc(ST.name)}"></div></div>
 <div class="actions"><button id="simSave">편성 저장</button><button id="simSwap" class="secondary">아군 ↔ 적군 바꾸기</button>${curFleetId?'<button id="simDel" class="danger">이 편성 삭제</button>':''}</div><p class="note" id="simMsg"></p></div>
 <div class="grid" id="simSides" style="align-items:start">${sideHTML('A')}${sideHTML('B')}</div>
 <div class="panel"><h3>계산 옵션</h3><div class="grid"><div><label>반복 횟수</label><input type="number" min="1" max="2000" step="1" id="o_runs" value="${esc(o.runs)}"></div><div><label>최대 전투 시간 (초)</label><input type="number" min="10" step="10" id="o_maxT" value="${esc(o.maxT)}"></div></div>
 <div style="margin-top:8px"><label class="itemline"><input type="checkbox" id="o_hitOn" ${o.hitOn?'checked':''}> 명중률·회피 반영 (끄면 DPM 계산기처럼 100% 명중, 대공 보정 적용)</label><label class="itemline"><input type="checkbox" id="o_overlap" ${o.overlap?'checked':''}> 록온과 쿨타임을 동시에 진행</label><label class="itemline"><input type="checkbox" id="o_sysOn" ${o.sysOn?'checked':''}> 시스템 공격·시스템 파괴 반영</label></div>
 <div class="actions"><button class="primary" id="simRun">${running?'계산 중…':'시뮬레이션 실행'}</button></div><p class="note" id="simProg"></p></div><div id="simOut">${RES?resultHTML(RES):''}</div>
 <details class="panel"><summary><b>계산 규칙과 가정</b></summary><div class="note" style="margin-top:8px">${RULES}</div></details>`;
 if(RES)drawRes(RES);bindSim()};
const RULES=`• 0.1초 단위로 진행해요. 무기는 타깃 선택 → 록온 → 지속시간 동안 공격 횟수만큼 발사 → 쿨타임을 반복해요.<br>• 타깃 우선순위는 무기마다 입력한 순서를 따르고, 같은 순위 안에서는 랜덤이에요. 우선순위에 없는 함종은 마지막 순위로 공격해요.<br>• 직사 무기(캐논·레일건·이온·펄스, 미지정 포함)는 앞 열부터 공격해요. 미사일·어뢰·플라즈마·무인기·함재기는 모든 열을 공격해요.<br>• 함대 집중 공격: 선택 가능한 적이 5/8/10/13/15개 이상이면 2/3/4/5/6개 타깃에 우선 집중해요. 특수 전술로 줄인 값은 최소 1개로 가정해요.<br>• 요격: 미사일·어뢰만 대상이에요. 대미지 × Π(1 − 요격률), 범위는 자신 / 같은 열 / 모든 열이에요.<br>• 명중: 기본 명중률 × (1 + 명중 보너스 − 회피), 상한 95%로 기댓값 계산해요. 동력 시스템이 파괴되면 회피가 0이 돼요.<br>• 치명타는 기댓값으로 곱해요: 1 + 치명타율 × 추가 피해.<br>• 실탄: 대미지 − 장갑 (최소 10%), 에너지: 대미지 × (1 − 실드%).<br>• 시스템 공격: 명중의 (시스템 공격 효율)%가 무작위 시스템에 (계수)배로 들어가요. 시스템이 파괴되면 최대 체력의 5% 피해, 주무기·무기·격납고는 25초 뒤 최대 2번, 지휘는 3번 수리되고 동력은 수리되지 않아요. 장갑·에너지 시스템 파괴 효과는 반영하지 않아요(미확인).<br>• 함재기는 모함의 격납고에 탑재해요. 모함마다 고른 모듈의 격납고 크기·수에 맞춰 전투기·호위정을 넣고, 모함의 격납고 테크 효과를 받아요.<br>• 왕복형 함재기: 록온(처음 한 번, 타깃이 죽으면 다시) → 출항 → 공격(지속시간) → 귀항 → 쿨타임. 귀항·쿨타임 중에는 공격받지 않고, 적 방공 무기의 록온이 풀려요(록온 효율 확률로 유지). 모함이 격침되면 즉시 소멸, 모함 격납고가 파괴되면 출격하지 못해요.<br>• 독립형 함재기: 처음 한 번 록온 후 출항해서 전장에 머물며 함선 무기처럼 싸워요.<br>• 수리 무인기: 체력 비율이 가장 낮은 아군을 매 사이클 록온해서 수리해요.<br>• 특수 효과: 고유 능력·지원 장비·전략 스킬 문구에서 읽은 버프와 디버프(명중, 회피, 대미지, 쿨타임, 치명타, 피해 감소, 록온 효율 등)를 주기·지속시간·체력 조건에 맞춰 적용해요. "본사 함선" 조건은 위키에 입력한 회사가 같은 아군에게만 적용해요(회사가 비어 있으면 적용 안 됨). 교정 사격 무인기(+20%)와 정보 교란(−15%)은 추정값이에요. 피격 시 발동, N회 공격마다 발동, 엄호, 실드 무인기처럼 조건이 복잡한 효과는 아직 반영하지 않아요.<br>• 테크: 함선마다 찍은 테크의 대미지·쿨타임·명중·체력·장갑·실드·회피·요격·록온·치명타·비행시간 효과를 반영해요. 이동 속도, 공성, 주기형 전략 스킬 같은 효과는 반영하지 않아요.<br>• 반격 방공, 전략 스킬, 지속 피해 같은 특수 효과는 아직 반영하지 않아요.`;

/* ---------- UI 이벤트 ---------- */
function bindSim(){const r=$('simRoot');
 r.querySelector('#simSides').addEventListener('toggle',e=>{const k=e.target.dataset&&e.target.dataset.topen;if(k===undefined)return;if(e.target.open)openTech.add(k);else openTech.delete(k)},true);
 r.querySelector('#simSides').oninput=e=>{const d=e.target.dataset;if(d.hg){const[sd,ii]=d.hg.split(':');if(d.hf==='count')hangAct(ST[sd].entries[+ii],d,e.target);return}if(d.s===undefined)return;const side=ST[d.s];
  if(d.o!==undefined&&e.target.type!=='checkbox'){side.opt[d.o]=e.target.value;return}
  if(d.g!==undefined){side.entries[+d.i][d.g][d.f]=e.target.value;return}
  if(d.f==='count'){side.entries[+d.i].count=e.target.value}
  if(d.tf==='techBudget'){side.entries[+d.i].techBudget=e.target.value}};
 r.querySelector('#simSides').onchange=e=>{const d=e.target.dataset;if(d.hg){const[sd,ii]=d.hg.split(':');if(hangAct(ST[sd].entries[+ii],d,e.target))renderSim();return}if(d.s===undefined)return;const side=ST[d.s];
  if(d.o==='flag'){side.opt.flag=e.target.value;const fl=e.target.value===''?[]:flagOf(d.s,+e.target.value);side.opt.red=fl.some(x=>/^激进战损/.test(x))?1:0;renderSim();return}
  if(d.o!==undefined){side.opt[d.o]=e.target.type==='checkbox'?e.target.checked:e.target.value;return}
  if(d.pk!==undefined){const en=side.entries[+d.i];en.pick=en.pick||{};en.pick[d.pk]=e.target.value;en._rec=null;en.hang={};renderSim();return}
  if(d.tk!==undefined){const en=side.entries[+d.i];en.tech=en.tech||{};const v=+e.target.value;if(v)en.tech[d.tk]=v;else delete en.tech[d.tk];const sh0=shipById(en.sid),g0=sh0&&defOf(sh0,en.variant).gid;const gone=g0&&TECH?techFix(TECH[g0],en.tech):0;en._rec=null;renderSim();if(gone)toast('simMsg','선행 테크가 빠져서 뒤에 이어진 테크 '+gone+'개도 해제했어요');return}
  if(d.tf==='fxOn'){side.entries[+d.i].fxOff=!e.target.checked;return}
  if(d.tf==='peak'){const en=side.entries[+d.i];en.peak=Math.max(0,Math.round(N(e.target.value)));const sh0=shipById(en.sid),T0=sh0&&TECH&&TECH[defOf(sh0,en.variant).gid];if(T0){en.peak=Math.min(en.peak,(T0.peakHp||[]).length);T0.nodes.forEach(n=>{if(n.peak&&N(en.tech[n.k])>peakMax(n,en.peak)){const a=peakMax(n,en.peak);if(a)en.tech[n.k]=a;else delete en.tech[n.k]}})}en._rec=null;renderSim();return}
  if(d.tf!==undefined){const en=side.entries[+d.i];en[d.tf]=e.target.type==='checkbox'?e.target.checked:e.target.value;return}
  if(d.f&&d.g===undefined&&d.f!=='count'){const en=side.entries[+d.i];en[d.f]=e.target.value;if(d.f==='sid'||d.f==='variant'){en.tech={};en._rec=null;en.pick={};en.hang={}}if(d.f==='sid'){en.variant='';en.row='';en.carrier=''}renderSim()}};
 r.querySelector('#simSides').onclick=e=>{const d=e.target.dataset;if(d.hg&&(d.hadd||d.hdel!==undefined)){const[sd,ii]=d.hg.split(':');hangAct(ST[sd].entries[+ii],d,e.target);renderSim();return}if(d.s===undefined)return;
  if(d.trec){const en=ST[d.s].entries[+d.i];const r=recommend(d.s,en);if(r){en.tech=r.lv;en._rec=r;openTech.add(d.s+d.i)}renderSim();return}
  if(d.treset){const en=ST[d.s].entries[+d.i];en.tech={};en._rec=null;renderSim();return}
  if(d.add){const last=ST[d.s].entries.slice(-1)[0];ST[d.s].entries.push(newEntry(last?last.sid:(S.ships.find(x=>!isAir(x.kind))||{}).id));renderSim()}
  if(d.del!==undefined){const L=ST[d.s].entries;L.splice(+d.del,1);L.forEach(x=>{if(x.carrier!==''){const c=+x.carrier;x.carrier=c===+d.del?'':c>+d.del?String(c-1):x.carrier}});renderSim()}};
 const opt=(id,k,cb)=>{$(id).onchange=$(id).oninput=e=>{ST.opt[k]=cb?e.target.checked:e.target.value}};
 opt('o_runs','runs');opt('o_maxT','maxT');opt('o_hitOn','hitOn',1);opt('o_overlap','overlap',1);opt('o_sysOn','sysOn',1);
 $('simName').oninput=e=>{ST.name=e.target.value};
 $('simLoad').onchange=e=>{curFleetId=e.target.value;const f=S.fleets.find(x=>x.id===curFleetId);ST=f?normST(clone(f.data)):{name:'',A:newSide(),B:newSide(),opt:ST.opt};RES=null;renderSim()};
 $('simSave').onclick=()=>{const n=ST.name.trim();if(!n){toast('simMsg','편성 이름을 입력해 주세요.');return}
  const ex=S.fleets.find(x=>x.id===curFleetId&&x.name===n);const o={id:ex?ex.id:uid(),name:n,data:clone(ST)};put('fleets',o);curFleetId=o.id;renderSim();toast('simMsg','저장했어요. 공용으로 올리려면 ④ 저장·관리에서 GitHub에 저장해 주세요.')};
 if($('simDel'))$('simDel').onclick=e=>arm(e.target,()=>{drop('fleets',curFleetId);curFleetId='';renderSim()});
 $('simSwap').onclick=()=>{const t=ST.A;ST.A=ST.B;ST.B=t;RES=null;renderSim()};
 $('simRun').onclick=run}
function normST(o){o.A=Object.assign(newSide(),o.A||{});o.B=Object.assign(newSide(),o.B||{});['A','B'].forEach(k=>{o[k].opt=Object.assign(newSide().opt,o[k].opt||{});o[k].entries=(o[k].entries||[]).map(e=>Object.assign(newEntry(),e,{own:Object.assign(newEntry().own,e.own||{}),car:Object.assign(newEntry().car,e.car||{})}))});o.opt=Object.assign({runs:100,maxT:1200,hitOn:true,overlap:true,sysOn:true},o.opt||{});return o}

/* ---------- 전투 엔진 ---------- */
const DT=0.1;
function mkUnit(o){const{sh,variant,pick,tech,own,si,grp,gname,label,M,fxOff}=o;const def=defOf(sh,variant);const air=isAir(sh.kind);const sq=sh.kind==='전투기'?Math.max(1,N(sh.squad)):1;
 const b={d:N(own.d),c:N(own.c),u:N(own.u),r:N(own.r),hp:N(own.hp)};const MS=M.ship;const list=used(sh,{variant:variant||'',pick:pick||{},off:{}})||[];const docks=new Set((def.docks||[]).map(k=>k.sys));
 const hpMax=Math.max(1,N(def.hp)*(1+(b.hp+N(MS.hp))/100)*sq);
 const u={side:si,grp,gname,M,co:def.co||'',label,kind:sh.kind,air,sq,hpMax,hp:hpMax,armor:N(def.armor)+N(own.ar)+N(MS.armor),shield:N(def.shield)+N(own.sh)+N(MS.shield),evade:N(def.evade)+N(MS.evade),evM:N(MS.evM),evT:N(MS.evT),evD:N(MS.evD),rep:N(MS.repair),lockSlow:N(MS.lockSlow),sysT:N(MS.sysTaken),critT:N(MS.critTaken),sysCritT:N(MS.sysCritTaken),shred:[],
  row:air?'':(o.row||M.row||def.row||defaultRow(sh.kind)),icpt:(N(def.icpt)+N(MS.icpt))/100,icptScope:def.icptScope||(N(MS.icpt)?'자신':''),airType:def.airType==='독립형'?'독립형':'왕복형',alive:true,b,deadAt:null,systems:[],weps:[],carrier:null,hsys:null,phase:null,pt:0};
 list.forEach(sy=>{const ty=docks.has(sy.gsys)&&!(sy.weapons||[]).length?'격납고':(sy.sysType||(/^M1?$/.test(sy.label)?'주무기':'무기'));const sh_=N(sy.sysHp)*(1+(N(M.sysHp&&M.sysHp[sy.gsys])+(ty==='주무기'?N(MS.syshpMain):0))/100);
  const s={label:sy.label,gsys:sy.gsys,type:ty,hpMax:sh_,hp:sh_,off:false,rt:0,left:2,noT:false};u.systems.push(s);
  (sy.weapons||[]).forEach(w=>{if(!w.ship&&!w.aa)return;u.weps.push({sys:s,gsys:sy.gsys,mc:new Map(),ship:w.ship,aa:w.aa,rep:!!(w.ship&&w.ship.wk==='수리 무인기'),target:null,lockT:0,cdT:0,burst:0,shotT:0,iv:0,keep:false,cm:null})})});
 [['armorSysHp','장갑',0],['powerSysHp','동력',0],['cmdSysHp','지휘',3],['energySysHp','에너지',0]].forEach(([f,t,l])=>{const h=N(def[f]);if(h)u.systems.push({label:t,type:t,hpMax:h,hp:h,off:false,rt:0,left:l,noT:false})});
 u.fxl=fxOff?[]:[...fxFor(sh,variant,pick),...techFx(def.gid,tech)];u.st=[];u.bf=[];u.weps.forEach(w=>{w.main=w.sys.type==='주무기'});return u}
function hangarEffects(M,sys){return (M.sys[sys]||[]).filter(e=>e.hangar||['dmg','cd','rt','hit','lockT','dur'].includes(e.t)).map(e=>Object.assign({},e,{f:null}))}
function buildSide(sd,si,warn){const side=ST[sd],units=[];
 side.entries.forEach((e,ei)=>{const sh=shipById(e.sid);if(!sh)return;const def=defOf(sh,e.variant);if(!N(def.hp))warn.add(sh.name);
  const cnt=Math.max(1,Math.floor(N(e.count)||1));const M=techMods(def.gid,e.tech||{});
  for(let k=0;k<cnt;k++){const u=mkUnit({sh,variant:e.variant,pick:e.pick,tech:e.tech,own:e.own,si,grp:'e'+ei,gname:sh.name,label:sh.name+(cnt>1?' #'+(k+1):''),M,fxOff:e.fxOff,row:e.row});
   {const PT=TECH&&TECH[def.gid];const pk=Math.min(N(e.peak),PT&&PT.peakHp?PT.peakHp.length:0);if(pk){u.hpMax+=N(PT.peakHp[pk-1])*u.sq;u.hp=u.hpMax}}
   if(u.air)initAir(u);units.push(u);
   activeDocks(sh,e).forEach(dk=>((e.hang||{})[dk.i]||[]).forEach((r,j)=>{const s2=shipById(r.sid);if(!s2)return;const d2=defOf(s2,r.variant);if(!N(d2.hp))warn.add(s2.name);
    const M2=techMods(d2.gid,{});const he0=hangarEffects(M,dk.sys);he0.filter(x=>SHIPSTAT.includes(x.t)).forEach(x=>{M2.ship[x.t]=(M2.ship[x.t]||0)+N(x.v)});const he=he0.filter(x=>!SHIPSTAT.includes(x.t));if(he.length){(used(s2,{variant:r.variant||'',pick:{},off:{}})||[]).forEach(sy=>{(M2.sys[sy.gsys]=M2.sys[sy.gsys]||[]).push(...he)})}
    const n=Math.max(1,Math.floor(N(r.count)||1));
    for(let q=0;q<n;q++){const a=mkUnit({sh:s2,variant:r.variant,pick:{},tech:{},own:{},si,grp:'e'+ei+'h'+dk.i+'r'+j,gname:s2.name+' ('+sh.name+' 탑재)',label:s2.name+' #'+(q+1)+' ('+sh.name+(cnt>1?' #'+(k+1):'')+')',M:M2,fxOff:e.fxOff});
     a.carrier=u;a.hsys=u.systems.find(x=>x.gsys===dk.sys)||null;if(a.air)initAir(a);units.push(a)}}))}});
 return units}
function mainMode(u){const w=u.weps.find(x=>x.ship&&!x.rep)||u.weps.find(x=>x.aa);return w?(w.ship&&!w.rep?w.ship:w.aa):null}
const wm=(u,w,m,tg)=>{const k=(m===w.aa?'a':'s')+(tg?tg.kind:'');let c=w.mc.get(k);if(!c){c=wMods(u.M,w.gsys,m,tg&&tg.kind);w.mc.set(k,c)}return c};
function initAir(u){const m=mainMode(u)||{};const mw=u.weps.find(w=>w.ship===m||w.aa===m);const o=mw?wm(u,mw,m,null):{rt:0,cd:0,dur:0,lockT:0};let out=N(m.out),inb=N(m.inb);if(!out&&!inb){out=inb=N(m.roundtrip)/2}
 const tot=out+inb;if(tot>0){const t2=Math.max(1,tot*(1-(u.b.r+o.rt)/100));out=out*t2/tot;inb=inb*t2/tot}
 u.tOut=out;u.tIn=inb;u.tAtk=Math.max(.5,N(m.duration)*(1-(u.b.u+o.dur)/100));u.tCd=N(m.cooldown)*(1-(u.b.c+o.cd)/100);u.tLock=N(m.lock)*(1-o.lockT/100);u.phase='lock';u.pt=u.tLock}
const tgt=e=>e.alive&&(!e.air||e.phase==='out'||e.phase==='atk'||e.phase==='field');

function simulate(opt){const warn=new Set();const sides=[buildSide('A',0,warn),buildSide('B',1,warn)];const SO=[ST.A.opt,ST.B.opt];
 if(warn.size)return{warn:[...warn]};
 const all=[...sides[0],...sides[1]],focus=[new Set(),new Set()],log=[],series=[[],[]];let t=0;
 function sumB(u,s,c){let v=0,d=0;const chk=e=>{if(e.s!==s)return;if(e.main&&!c.main)return;if(e.wk&&!e.wk.includes(c.wk||''))return;if(e.vs&&!(c.vs&&e.vs.includes(c.vs)))return;if(e.vsAir&&!c.air)return;if(e.vsShip&&c.air)return;if(e.vsRow&&c.row!==e.vsRow)return;if(e.dtype&&e.dtype!==c.dtype)return;v+=N(e.v);if(e.d)d=Math.max(d,N(e.d))};
  u.st.forEach(chk);for(let i=u.bf.length-1;i>=0;i--){const b=u.bf[i];if(b.until<t){u.bf.splice(i,1);continue}chk(b.e)}return s==='crit'?[v,d]:v}
 const effL=(u,s)=>{const L=u.st.filter(e=>e.s===s);u.bf.forEach(b=>{if(b.until>=t&&b.e.s===s)L.push(b.e)});return L};
 const effOk=(e,w,m)=>(!e.main||w.main)&&(!e.wk||e.wk.includes(m.wk||''));
 const shuffle=a=>{for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a};
 function recv(u,f){let L;if(f.who==='self')return[u];
  const coOk=r=>(!f.sameCo||(u.co&&r.co===u.co))&&(!f.co||r.co===f.co);
  if(f.who==='ally'&&f.ownAir)L=sides[u.side].filter(r=>r.alive&&r.air&&r.carrier===u);
  else if(f.who==='ally')L=sides[u.side].filter(r=>r.alive&&(f.air?r.air:!r.air)&&(!f.sameRow||r.row===u.row)&&(!f.cls||!f.cls.length||f.cls.includes(r.kind))&&(!f.row||r.row===f.row)&&coOk(r));
  else L=sides[1-u.side].filter(r=>tgt(r)&&(f.air?r.air:!r.air)&&(!f.cls||!f.cls.length||f.cls.includes(r.kind)));
  shuffle(L);if(f.who==='ally'){const pc=effL(u,'fxPrio').flatMap(e=>e.cls||[]);if(pc.length)L.sort((a,b)=>(pc.includes(b.kind)?1:0)-(pc.includes(a.kind)?1:0))}
  if(f.who==='enemy'&&effL(u,'fxFresh').length){const db=r=>r.bf.some(b=>b.until>=t&&N(b.e.v)<0)?1:0;L.sort((a,b)=>db(a)-db(b))}
  return f.count?L.slice(0,f.count):L}
 function modFx(g,f){if(!g||!g.st)return f;const W=f.who==='enemy'?'enemy':f.who==='ally'?'ally':'';if(!W)return f;
  const pick_=k=>effL(g,k).filter(e=>e.who===W);const D=pick_('fxDur'),C=pick_('fxCount'),B=pick_('fxBoost'),G=pick_('fxGive');if(!D.length&&!C.length&&!B.length&&!G.length)return f;
  const o=Object.assign({},f);if(o.dur&&D.length)o.dur=N(o.dur)*(1+D.reduce((a,e)=>a+N(e.v),0)/100);if(o.count&&C.length)o.count=N(o.count)+C.reduce((a,e)=>a+N(e.v),0);
  o.eff=(f.eff||[]).map(e=>{let v=e.v;B.forEach(b=>{if(b.st!==e.s)return;if(b.mul)v=N(v)*(1+N(b.mul)/100);else v=N(v)+N(b.v)});return v===e.v?e:Object.assign({},e,{v})});
  G.forEach(x=>o.eff.push({s:x.st,v:x.v}));return o}
 const give=(r,f)=>{const until=f.dur?t+N(f.dur):Infinity;(f.eff||[]).forEach(e=>{if(e.s==='retreat'){if(e.row&&ROWS.indexOf(e.row)>ROWS.indexOf(r.row))r.row=e.row;if(e.free)unlock(r);return}if(e.s==='shake'){if(Math.random()*100<N(e.p))unlock(r);return}if(e.s==='volley'){volley(r,N(e.v),!!e.one,false);return}r.bf.push({e,until})})};
 function unlock(u){all.forEach(x=>{if(!x.alive||x.side===u.side)return;x.weps.forEach(w=>{if(w.target===u&&!w.rep){w.target=null;w.keep=false;w.burst=0;w.cm=null}})})}
 const COV=[];const buildCov=()=>all.forEach(u=>u.st.filter(e=>e.s==='cover').forEach(e=>{const sv=k=>u.st.filter(x=>x.s===k).reduce((a,x)=>a+N(x.v),0);COV.push({u,e,dur:N(e.dur)+(e.row?0:sv('coverDur')),max:N(e.max)+(e.row?0:sv('coverMax')),used:0,rep:sv('coverRep'),arm:sv('coverArm'),dmg:sv('coverDmg'),flat:sv('coverFlat'),bd:sv('coveredDmg'),row0:u.row})}));
 const isCov=x=>{const c=x.cov;if(!c||t>=x.covUntil)return false;if(!c.u.alive||(c.e.row&&c.u.row!==c.row0)){x.cov=null;return false}return true};
 function doCover(c,x){c.used++;x.cov=c;x.covUntil=t+c.dur;x.covOnce=true;if(c.rep)x.hp=Math.min(x.hpMax,x.hp+x.hpMax*c.rep/100);const until=x.covUntil;
  if(c.arm)c.u.bf.push({e:{s:'armor',v:c.arm},until});if(c.dmg)c.u.bf.push({e:{s:'dmg',v:c.dmg,wk:[...LAUNCH]},until});if(c.flat)c.u.bf.push({e:{s:'flat',v:c.flat,wk:[...LAUNCH]},until});if(c.bd)x.bf.push({e:{s:'dmg',v:c.bd},until})}
 function covCheck(x){if(x.air||x.covOnce||!COV.length)return;const r=x.hp/x.hpMax*100;for(const c of COV){if(c.e.row||c.u===x||!c.u.alive||c.u.side!==x.side||c.used>=c.max)continue;if(r>=N(c.e.hp))continue;if(c.e.cls&&c.e.cls.length&&!c.e.cls.includes(x.kind))continue;doCover(c,x);return}}
 const timers=[],conds=[];
 all.forEach(u=>(u.fxl||[]).forEach(f=>{if(f.ramp)return;if(f.hp){conds.push({u,f,used:new Set()});return}
  if(f.period){timers.push({u,f,next:f.start!==undefined?N(f.start):N(f.period),per:N(f.period)});return}
  if(f.dur){timers.push({u,f,next:N(f.start)||0,per:0});return}
  if(f.who==='self')u.st.push(...(f.eff||[]));else timers.push({u,f,next:0,per:0,perm:true})}));
 buildCov();COV.filter(c=>c.e.row).forEach(c=>sides[c.u.side].filter(x=>x!==c.u&&!x.air&&x.row===c.e.row).forEach(x=>{x.cov=c;x.covUntil=c.dur;c.used++}));
 const FF=[0,1].map(si=>sides[si].some(u=>u.st.some(e=>e.s==='fleetFocus')));
 function checkConds(u){if(!u.alive)return;const r=u.hp/u.hpMax*100;conds.forEach(c=>{if(!c.u.alive||c.used.has(u)||r>N(c.f.hp))return;const f=c.f;
  if(f.who==='self'){if(c.u!==u)return}else if(f.who==='ally'){if(c.u.side!==u.side||(f.sameCo&&(!c.u.co||u.co!==c.u.co))||(f.co&&u.co!==f.co)||(f.air?!u.air:u.air)||(f.cls&&f.cls.length&&!f.cls.includes(u.kind))||(f.row&&u.row!==f.row))return;if(f.count&&c.used.size>=f.count)return}else return;
  c.used.add(u);give(u,modFx(c.u,f))})}
 const tot=si=>sides[si].reduce((a,u)=>a+u.hpMax,0),T0=[tot(0),tot(1)];
 const effEv=u=>(u.systems.some(s=>s.type==='동력'&&s.off)?0:u.evade)+sumB(u,'evade',{});
 function kill(u){if(!u.alive)return;u.alive=false;u.hp=0;u.deadAt=t;log.push([t,u.side,u.label]);
  const K=u.lastBy;if(K&&K.alive)effL(K,'onKill').forEach((e,i)=>{if(e.stack){K.kst=Math.min(N(e.cap)||999,(K.kst||0)+N(e.stack));return}K.okN=K.okN||{};if(t<(K.okN[i]||0))return;K.okN[i]=t+N(e.cd);(e.eff||[]).forEach(x=>K.bf.push({e:x,until:t+N(e.dur||10)}))});
  if(!u.air&&!sides[u.side].some(x=>x.alive&&!x.air&&x.row==='전열'))sides[u.side].forEach(x=>{if(x.alive&&!x.air&&effL(x,'fillFront').length)x.row='전열'});
  all.forEach(x=>{if(x.alive&&x.air&&x.airType==='왕복형'&&x.carrier===u){x.alive=false;x.hp=0;x.deadAt=t;log.push([t,x.side,x.label+' (모함 격침)'])}})}
 function hurt(u,x){if(!u.alive)return;u.hp-=x;if(u.hp<=0)kill(u);else{if(conds.length)checkConds(u);if(COV.length)covCheck(u)}}
 function sysHit(u,x,A,w,m){const el=u.systems.filter(s=>s.hpMax>0&&!s.off&&!s.noT);if(!el.length)return false;
  let pool=el;if(A){const ty=effL(A,'sysPrio').filter(e=>effOk(e,w,m)).map(e=>e.type);for(const k of ty){const q=el.filter(s=>s.type===k||(k==='무기'&&s.type==='주무기'));if(q.length){pool=q;break}}}
  const s=rnd(pool);const L=[s];if(A)effL(A,'sysChain').forEach(e=>{if(Math.random()*100<N(e.p)){const o=el.filter(z=>!L.includes(z));shuffle(o);L.push(...o.slice(0,N(e.n)||1))}});
  L.forEach(s=>{s.hp-=x*(1-Math.min(90,N(u.sysT))/100);
  if(s.hp<=0&&!s.off){s.off=true;s.hp=0;if(['주무기','무기','격납고','지휘','동력'].includes(s.type))hurt(u,u.hpMax*.05);if(s.left>0)s.rt=25;
   if(A){effL(A,'onBreak').forEach(e=>{if(e.st)u.bf.push({e:{s:e.st,v:N(e.v)},until:Infinity});if(e.stack)A.brk=Math.min(N(e.cap)||999,(A.brk||0)+N(e.stack))});
    if(['주무기','무기'].includes(s.type))effL(A,'spAmmo').filter(e=>e.brk).forEach(e=>spHit(u,e))}}});return true}
 function spHit(tg,e){if(e.k==='res'){tg.resDown=Math.min(15,(tg.resDown||0)+N(e.v))}else{tg.hp0=tg.hp0||tg.hpMax;const cut=Math.min(N(e.v),tg.hp0*.15-(tg.hp0-tg.hpMax));if(cut>0){tg.hpMax-=cut;tg.hp=Math.min(tg.hp,tg.hpMax)}}}
 const kindOf=e=>{const d=effL(e,'disguise');return d.length?d[d.length-1].kind:e.kind};
 const fireOf=e=>e.weps.reduce((a,w)=>a+(w.ship&&!w.rep?N(w.ship.damage)*(N(w.ship.attacks)||1)*(N(w.ship.weapons)||1)/Math.max(1,N(w.ship.cooldown)):0),0);
 const SY=[new Map(),new Map()];
 function volley(u,n,one,air){const w=u.weps.find(x=>x.main&&x.ship&&!x.rep)||u.weps.find(x=>x.ship&&!x.rep);if(!w||w.sys.off)return;const L=shuffle(sides[1-u.side].filter(e=>tgt(e)&&(air?e.air&&w.aa:!e.air))).slice(0,n);
  L.forEach(tg=>{const m=tg.air?w.aa:w.ship;if(!m)return;const k=one?1:Math.max(1,N(m.attacks)||1);for(let i=0;i<k&&tg.alive;i++)shot(u,w,tg)})}
 function pick(u,w){const si=1-u.side;let c=sides[si].filter(e=>tgt(e)&&(e.air?!!w.aa:!!w.ship));if(!c.length)return null;
  if(COV.length){const cu=c.filter(e=>!isCov(e));if(cu.length)c=cu}
  const m0=w.ship||w.aa;if(!u.air&&DIRECT.has(m0.wk||'')){for(const r of ROWS){if(c.some(e=>!e.air&&e.row===r)){c=c.filter(e=>e.air||e.row===r);break}}}
  if(!w.main&&effL(u,'follow').some(e=>effOk(e,w,m0))){const mw=u.weps.find(x=>x.main&&x.target&&tgt(x.target));if(mw&&c.includes(mw.target))return mw.target}
  const pr=effL(u,'prioRow');if(pr.length){const q=c.filter(e=>e.row===pr[0].row);if(q.length)c=q}
  const sy=effL(u,'sync').length?SY[u.side]:null;if(sy){const x=sy.get('t');if(x&&c.includes(x)&&tgt(x))return x}
  let tiers=parsePrio(m0.prio)||(w.ship?[SHIPK,AIRK]:[AIRK]);tiers=[...tiers,[...SHIPK,...AIRK]];
  const pc=[...new Set(effL(u,'prio').filter(e=>effOk(e,w,m0)).flatMap(e=>e.cls||[]))];if(pc.length)tiers=[pc,...tiers];
  if(effL(u,'noPrio').length)tiers=[[...SHIPK,...AIRK]];
  const lh=effL(u,'lowHp'),pb=effL(u,'prioBy'),ds=effL(u,'distinct').length&&u.carrier;
  const choose=tc=>{let q=tc;if(ds){const used_=new Set();sides[u.side].forEach(x=>{if(x!==u&&x.alive&&x.carrier===u.carrier)x.weps.forEach(v=>{if(v.target)used_.add(v.target)})});const q2=q.filter(e=>!used_.has(e));if(q2.length)q=q2}
   if(pb.length){const by=pb[pb.length-1].by;const sc=e=>by==='aa'?e.weps.filter(v=>v.aa).length:by==='lowhp'?-e.hp/e.hpMax:by==='armor'?e.armor:by==='hp'?e.hp:fireOf(e);const b=Math.max(...q.map(sc));q=q.filter(e=>sc(e)===b)}
   if(lh.length){q=[...q].sort((a,b)=>a.hp/a.hpMax-b.hp/b.hpMax).slice(0,Math.max(1,N(lh[0].v)))}const x=rnd(q);if(sy)sy.set('t',x);return x};
  const so=SO[u.side];let K=0;if(so.focus||FF[u.side]){const n=sides[si].filter(tgt).length;K=focusK(n);if(K)K=Math.max(1,K-N(so.red))}
  const F=focus[u.side];F.forEach(x=>{if(!tgt(x))F.delete(x)});
  for(const tier of tiers){const tc=c.filter(e=>tier.includes(kindOf(e)));if(!tc.length)continue;
   if(K){const inF=tc.filter(e=>F.has(e));if(inF.length)return choose(inF);if(F.size<K){const x=choose(tc);F.add(x);return x}}return choose(tc)}
  return null}
 function pickRep(u){if(u.hp<u.hpMax&&effL(u,'selfRep').length)return u;const c=sides[u.side].filter(e=>e.alive&&!e.air&&e.hp<e.hpMax);if(!c.length)return null;return c.reduce((a,b)=>a.hp/a.hpMax<=b.hp/b.hpMax?a:b)}
 function shot(u,w,tg){const m=w.rep?w.ship:(tg.air?w.aa:w.ship);if(!m)return;
  if(w.rep){const rc=tg.co&&tg.co===u.co?effL(u,'repCo').reduce((a,e)=>a+N(e.v),0):0;tg.hp=Math.min(tg.hpMax,tg.hp+N(m.damage)*(1+u.b.d/100)*(1+(u.rep+sumB(u,'repair',{})+rc+(tg===u?sumB(u,'selfRep',{}):0))/100)*(1+sumB(tg,'repTaken',{})/100)*(N(m.weapons)||1)*u.sq);return}
  if(isCov(tg))tg=tg.cov.u;
  const o=wm(u,w,m,tg),cx={wk:m.wk,main:w.main,vs:tg.kind,air:tg.air,row:tg.row,dtype:m.type};const bm=w.bm||{};const kb=Math.min(effL(u,'onKill').reduce((a,e)=>Math.max(a,N(e.cap)),0)||999,(u.kst||0)+(u.accOn?u.accV:0));let raw=(N(m.damage)+sumB(u,'flat',cx))*(1+(u.b.d+o.dmg+sumB(u,'dmg',cx)+N(bm.dmg)+kb)/100);
  const [cb,cbd]=sumB(u,'crit',cx);const bd=N(m.critDmg)||o.critD||cbd;const cdx=o.critDmg+(tg.air?o.critDmgAir:0);const hr=tg.hp/tg.hpMax*100;let xc=0,xd=0;effL(u,'execCrit').forEach(e=>{if(effOk(e,w,m)&&hr<N(e.hp)&&(!e.air||tg.air)){xc+=N(e.v);xd=Math.max(xd,N(e.d))}});effL(u,'stepCrit').forEach(e=>{if(effOk(e,w,m)){xc+=Math.floor((100-hr)/N(e.per||100))*N(e.v);xd=Math.max(xd,N(e.d))}});const ecd=effL(u,'execCritDmg').reduce((a,e)=>a+(effOk(e,w,m)&&hr<N(e.hp)?N(e.v):0),0);const cm=(N(m.crit)*(bd+cdx+ecd)+o.crit*((o.critD||bd)+cdx)+cb*((cbd||bd)+cdx)+xc*((xd||bd)+cdx))/10000;
  const ct=Math.min(100,N(tg.critT)+sumB(tg,'critTaken',{})),sct=Math.min(100,N(tg.sysCritT)+sumB(tg,'sysCritTaken',{}));const cmS=(1+cm*(1-ct/100)),cmY=(1+cm*(1-sct/100));
  let hit=1;if(opt.hitOn){const h=m[hitKey(tg.kind)];const base=(h===undefined||h==='')?100:N(h);const ek=LAUNCH.has(m.wk)?(m.wk==='어뢰'?'evT':'evM'):DIRECT.has(m.wk||'')?'evD':'';const evx=ek?N(tg[ek])+sumB(tg,ek,{}):0;const eva=u.air?sumB(tg,'evAir',{}):0;
   const eh=effL(u,'execHit').reduce((a,e)=>a+(effOk(e,w,m)&&(e.above?tg.hp/tg.hpMax*100>N(e.hp):tg.hp/tg.hpMax*100<N(e.hp))?N(e.v):0),0);hit=Math.min(.95,Math.max(0,base/100*(1+(o.hit+sumB(u,'hit',cx)+N((w.bm||{}).hit)+eh)/100-(effEv(tg)+evx+eva)/100)))}
  let icf=1;if(LAUNCH.has(m.wk)&&!tg.air)sides[tg.side].forEach(d=>{if(!d.alive||d.air||!d.icpt)return;if((d.icptScope==='자신'&&d===tg)||(d.icptScope==='동일 열'&&d.row===tg.row)||d.icptScope==='전체'||(effL(d,'icptAdj').length&&Math.abs(ROWS.indexOf(d.row)-ROWS.indexOf(tg.row))<=1))icf*=1-Math.min(.95,d.icpt)*(1-Math.min(100,o.antiIcpt+sumB(u,'antiIcpt',cx))/100)});
  if(tg.shred.length)tg.shred=tg.shred.filter(x=>x.until>t);const shr=tg.shred.reduce((a,x)=>a+x.v,0);
  if(u.air&&hit>0)effL(tg,'onAirHit').forEach((e,i)=>{tg.oah=tg.oah||{};if(t<(tg.oah[i]||0))return;tg.oah[i]=t+N(e.cd);(e.eff||[]).forEach(x=>{if(x.s==='bail'){if(tg.air&&tg.phase==='atk'){tg.weps.forEach(v=>{v.burst=0;v.cm=null});tg.phase='in';tg.pt=tg.tIn;release(tg)}return}tg.bf.push({e:x,until:t+N(e.dur||15)})})});
  const pen=Math.min(100,N(bm.pen));const ar=Math.max(0,(tg.armor+sumB(tg,'armor',{})-shr)*(1-pen/100)),sh=Math.min(100,Math.max(0,tg.shield+sumB(tg,'shield',{})))*(1-Math.min(100,sumB(u,'shPen',cx))/100);
  if(hit>0&&!tg.air)effL(u,'spAmmo').forEach(e=>{if(!e.brk&&Math.random()*100<N(e.p)*hit)spHit(tg,e)});
  const per=m.type==='energy'?raw*(1-sh/100):Math.max(raw-ar,raw*.1);
  if(N(m.shred)&&!tg.air&&hit>0){tg.shred.push({v:N(m.shred),until:t+(N(m.shredDur)||30)});const mx=N(m.shredMax)||20;if(tg.shred.length>mx)tg.shred.splice(0,tg.shred.length-mx)}
  let x=per*(N(m.weapons)||1)*u.sq*hit*icf*(1-Math.min(90,sumB(tg,m.type==='energy'?'dmgTE':'dmgTP',{}))/100)*(m.type==='energy'?1:1+N(tg.resDown)/100);if(tg.air)x*=N(m.coop||100)/100*(opt.hitOn?1:aaRate(u.kind));
  const p=opt.sysOn&&!tg.air?Math.min(1,(N(m.sysEff)+sumB(u,'sysEff',cx))/100):0;tg.lastBy=u;
  const sd=1+(sumB(u,'sysDmg',cx)+N(bm.sysDmg)+N(u.brk))/100;let dealt;
  if(p>0&&sysHit(tg,x*cmY*p*(N(m.sysCoef)||1.5)*sd,u,w,m)){dealt=x*cmS*(1-p)+x*cmS*p*N(bm.spill)/100;hurt(tg,dealt)}else{dealt=x*cmS;hurt(tg,dealt)}
  if(!u.accOn){const ac=effL(u,'dmgAcc');if(ac.length){u.dealt=(u.dealt||0)+dealt;if(u.dealt>=N(ac[0].at)){u.accOn=true;u.accV=N(ac[0].v)}}}
  if(bm.deb&&hit>0&&tg.alive)tg.bf.push({e:bm.deb,until:t+N(bm.debDur||30)})}
 const cdOf=(u,w,m)=>Math.max(.01,N(m.cooldown)*(1-Math.min(95,u.b.c+wm(u,w,m,null).cd+N((w.bm||{}).cd)+sumB(u,'cd',{wk:m.wk,main:w.main,air:m===w.aa}))/100));
 const durOf=(u,w,m,tg)=>Math.max(0,N(m.duration)*(1-Math.min(95,u.b.u+wm(u,w,m,null).dur+N((w.bm||{}).dur)+sumB(u,'dur',{wk:m.wk,main:w.main,vs:tg&&tg.kind,air:tg&&tg.air}))/100));
 function fireLoop(u,w){while(w.burst>0&&w.shotT<=1e-9){if(w.spr>1&&!w.rep&&w.sh>0){const nt=pick(u,w);if(nt)w.target=nt}w.sh=(w.sh||0)+1;const tg=w.target;if(!tg||!tg.alive||(!w.rep&&!tgt(tg))){w.target=null;break}shot(u,w,tg);w.burst--;w.shotT+=w.iv;if(!tg.alive){w.target=null;if(u.air&&u.phase==='atk'&&w.burst>0){w.target=pick(u,w);if(!w.target)w.burst=0}break}}
  if(w.burst<=0&&w.cm){w.cdT=cdOf(u,w,w.cm);w.cm=null;if(w.rep)w.target=null}}
 function burstMods(u,w,m,tg){const r=w.rounds||0;w.rounds=r+1;const bm={dmg:0,hit:0,pen:0,spill:0,sysDmg:0,rep:0,cd:0,dur:0,extra:0,deb:null,debDur:0};let any=false;
  const ok=e=>e.drone?w.rep:(!w.rep&&effOk(e,w,m));
  const add=e=>{any=true;['dmg','hit','pen','spill','sysDmg','rep','cd','dur'].forEach(k=>{if(e[k]&&typeof e[k]==='number')bm[k]+=e[k]});if(e.extra){bm.extra+=e.extra;bm.air=!!e.air}if(e.tgDeb){bm.deb=e.tgDeb;bm.debDur=e.tgDur}};
  effL(u,'nth').forEach(e=>{if(ok(e)&&(r+1)%(N(e.n)+1)===0)add(e)});effL(u,'firstN').forEach(e=>{if(ok(e)&&r<N(e.n))add(e)});effL(u,'afterN').forEach(e=>{if(ok(e)&&r>=N(e.n))add(e)});
  effL(u,'perRound').forEach(e=>{if(!ok(e))return;any=true;const v=N(e.v)*r,c=N(e.cap);const x=v<0?Math.max(c,v):Math.min(c,v);bm[e.st==='sysDmg'?'sysDmg':'dmg']+=x});
  effL(u,'streak').forEach(e=>{if(!ok(e))return;any=true;w.stk=w.lastTg===tg?(w.stk||0)+1:0;bm.dmg+=Math.min(N(e.cap),Math.floor(w.stk/N(e.n))*N(e.v))});w.lastTg=tg;
  w.bm=any?bm:null;const sp=effL(u,'spread').filter(e=>ok(e));w.spr=sp.length?N(sp[sp.length-1].v):0;w.sh=0;return bm}
 function startBurst(u,w,dur){const tg=w.target;const m=w.rep?w.ship:(tg.air?w.aa:w.ship);if(!m)return;const bm=burstMods(u,w,m,tg);const n=Math.max(1,Math.round((N(m.attacks)||1)+N(wm(u,w,m,null).rep)+bm.rep+(w.rep?0:sumB(u,'rep',{wk:m.wk,main:w.main,air:tg.air})+effL(u,'execRep').filter(e=>effOk(e,w,m)&&tg.hp/tg.hpMax*100<N(e.hp)).reduce((a,e)=>a+N(e.v),0))));w.cm=m;w.burst=n;w.iv=(dur===undefined?durOf(u,w,m,tg):dur)/n;w.shotT=0;if(bm.extra)volley(u,bm.extra,false,bm.air);fireLoop(u,w)}
 function stepW(u,w){if(w.sys.off){w.burst=0;w.cm=null;return}
  if(w.target){const tg=w.target;if(!tg.alive||(w.rep&&tg.hp>=tg.hpMax&&w.burst<=0))w.target=null;else if(!w.rep&&!tgt(tg)&&!w.keep){w.target=null}}
  if(!w.target){const tg=w.rep?pickRep(u):pick(u,w);if(tg){w.target=tg;w.keep=false;const m=w.rep?w.ship:(tg.air?w.aa:w.ship);w.lockT=m?N(m.lock)*(1-Math.min(95,wm(u,w,m,null).lockT+sumB(u,'lockT',{wk:m.wk,main:w.main}))/100)*(1+N(tg.lockSlow)/100):0}}
  if(opt.overlap||w.lockT<=0)w.cdT=Math.max(0,w.cdT-DT);
  if(w.lockT>0){w.lockT-=DT;return}
  if(!w.target||(!w.rep&&!tgt(w.target)))return;
  if(!w.main&&w.burst<=0&&effL(u,'mute').length)return;
  if(w.burst<=0&&effL(u,'muteAll').length)return;
  if(w.burst>0){w.shotT-=DT;fireLoop(u,w)}else if(w.cdT<=0)startBurst(u,w)}
 function release(u){all.forEach(x=>{if(!x.alive||x.side===u.side)return;x.weps.forEach(w=>{if(w.target===u){const le=w.aa?(N(w.aa.lockEff)+wm(x,w,w.aa,null).lockEff+sumB(x,'lockEff',{}))/100:0;if(Math.random()<le){w.keep=true}else{w.target=null;w.keep=false}w.burst=0;w.cm=null}})})}
 const hangarOff=u=>!!(u.hsys&&u.hsys.off);
 function stepAir(u){
  if(u.airType==='독립형'){if(u.phase==='lock'){u.weps.forEach(w=>{if(!w.target)w.target=pick(u,w)});u.pt-=DT;if(u.pt<=0){u.phase='out';u.pt=u.tOut}}
   else if(u.phase==='out'){u.pt-=DT;if(u.pt<=0)u.phase='field'}else u.weps.forEach(w=>stepW(u,w));return}
  const ph=u.phase;
  if(ph==='lock'){u.weps.forEach(w=>{if(!w.target||!w.target.alive)w.target=pick(u,w)});u.pt-=DT;if(u.pt<=0){u.phase='out';u.pt=u.tOut}}
  else if(ph==='out'){u.pt-=DT;if(u.pt<=0){u.phase='atk';u.weps.forEach(w=>{if(w.sys.off||w.rep)return;if(!w.target||!tgt(w.target))w.target=pick(u,w)});const tg0=(u.weps.find(w=>w.target)||{}).target;const ta=Math.max(.5,u.tAtk*(1-Math.min(90,sumB(u,'dur',{main:true,vs:tg0&&tg0.kind,wk:(mainMode(u)||{}).wk}))/100));u.pt=ta;u.weps.forEach(w=>{if(w.sys.off||w.rep||!w.target)return;startBurst(u,w,ta)})}}
  else if(ph==='atk'){u.weps.forEach(w=>{if(w.burst>0){w.shotT-=DT;fireLoop(u,w)}});u.pt-=DT;if(u.pt<=0){u.weps.forEach(w=>{w.burst=0;w.cm=null});u.phase='in';u.pt=u.tIn;release(u)}}
  else if(ph==='in'){u.pt-=DT;if(u.pt<=0){u.phase='cd';u.pt=u.tCd;const C=u.carrier;if(C&&C.alive){const L=effL(C,'airRet');if(L.length){u.hp=Math.min(u.hpMax,u.hp+u.hpMax*L.reduce((a,e)=>a+N(e.rep),0)/100);u.pt*=1+L.reduce((a,e)=>a+N(e.cd),0)/100}}}}
  else if(ph==='cd'){if(hangarOff(u))return;u.pt-=DT;if(u.pt<=0){const m=u.weps.find(w=>w.ship&&!w.rep)||u.weps[0];if(m&&m.target&&m.target.alive){u.phase='out';u.pt=u.tOut}else{u.weps.forEach(w=>{if(w.target&&!w.target.alive)w.target=null});u.phase='lock';u.pt=u.tLock}}}}
 const maxT=Math.max(10,N(opt.maxT)||600);let nextS=0;
 while(t<maxT){
  if(t>=nextS){series[0].push(sides[0].reduce((a,u)=>a+Math.max(0,u.hp),0)/T0[0]);series[1].push(sides[1].reduce((a,u)=>a+Math.max(0,u.hp),0)/T0[1]);nextS+=1}
  const a0=sides[0].some(u=>u.alive),a1=sides[1].some(u=>u.alive);if(!a0||!a1)break;
  timers.forEach(tm=>{if(tm.next>t+1e-9)return;if(tm.u.alive){const f0=modFx(tm.u,tm.f);const f=tm.perm?Object.assign({},f0,{dur:0}):f0;recv(tm.u,f0).forEach(r=>give(r,f))}tm.next=tm.per?tm.next+tm.per:Infinity});
  all.forEach(u=>{if(!u.alive)return;u.systems.forEach(s=>{if(s.off&&s.rt>0){s.rt-=DT;if(s.rt<=0){s.off=false;s.hp=s.hpMax;s.left--;if(s.type==='지휘'&&s.left<=0)s.noT=true}}});
   if(u.air)stepAir(u);else u.weps.forEach(w=>stepW(u,w))});
  t=Math.round((t+DT)*10)/10}
 const a0=sides[0].some(u=>u.alive),a1=sides[1].some(u=>u.alive);
 return{win:a0&&!a1?0:a1&&!a0?1:-1,t,log,series,units:sides.map(s=>s.map(u=>({grp:u.grp,gname:u.gname,label:u.label,alive:u.alive,deadAt:u.deadAt,hp:Math.max(0,u.hp),hpMax:u.hpMax})))}}

function run(){if(running)return;if(!ST.A.entries.length||!ST.B.entries.length){$('simProg').textContent='아군과 적군에 함선을 한 척 이상 넣어 주세요.';return}
 const opt=Object.assign({},ST.opt),R=Math.min(2000,Math.max(1,Math.floor(N(opt.runs)||100)));
 const first=simulate(opt);if(first.warn){$('simProg').textContent='체력이 입력되지 않은 함선이 있어요: '+first.warn.join(', ');return}
 running=true;$('simRun').textContent='계산 중…';const res=[first];
 const step=()=>{const t0=performance.now();while(res.length<R&&performance.now()-t0<40)res.push(simulate(opt));$('simProg').textContent=`${res.length} / ${R}회 계산`;
  if(res.length<R){setTimeout(step,0);return}running=false;RES=aggregate(res);renderSim();$('simOut').scrollIntoView({behavior:'smooth'})};
 setTimeout(step,0)}
function aggregate(res){const n=res.length,w=[0,0,0];res.forEach(r=>w[r.win<0?2:r.win]++);
 const L=Math.max(...res.map(r=>r.series[0].length));const avg=si=>Array.from({length:L},(_,i)=>res.reduce((a,r)=>a+(r.series[si][Math.min(i,r.series[si].length-1)]||0),0)/n);
 const ent=si=>{const G=[];res[0].units[si].forEach(u=>{if(!G.some(g=>g.grp===u.grp))G.push({grp:u.grp,name:u.gname})});return G.map(g=>{let alive=0,cnt=0,dt=0,dn=0;res.forEach(r=>r.units[si].filter(u=>u.grp===g.grp).forEach(u=>{cnt++;if(u.alive)alive++;else{dt+=u.deadAt;dn++}}));
  return{name:g.name,count:cnt/n,alive:alive/n,death:dn?dt/dn:null,lost:dn/n}})};
 return{n,w,t:res.reduce((a,r)=>a+r.t,0)/n,tw:[0,1].map(si=>{const x=res.filter(r=>r.win===si);return x.length?x.reduce((a,r)=>a+r.t,0)/x.length:null}),
  hp:[avg(0),avg(1)],end:[0,1].map(si=>res.reduce((a,r)=>a+r.series[si][r.series[si].length-1],0)/n),ent:[ent(0),ent(1)],log:res[0].log.slice(0,80),maxT:N(ST.opt.maxT)||600}}
const pct=x=>fmt(Math.round(x*1000)/10)+'%';
function resultHTML(R){const et=(si)=>`<div class="tblwrap"><table class="tbl"><tr><th>${SIDEN[si?'B':'A']} 함선</th><th>투입</th><th>평균 생존</th><th>평균 격침 시각</th></tr>${R.ent[si].map(e=>`<tr><td>${esc(e.name)}</td><td>${fmt(e.count)}</td><td>${fmt(Math.round(e.alive*100)/100)}</td><td>${e.death===null?'-':fmt(Math.round(e.death))+'초'}</td></tr>`).join('')}</table></div>`;
 return `<div class="panel result"><h2>결과 (${R.n}회 평균)</h2><div class="metricrow"><div class="stat"><small>아군 승리</small><strong>${pct(R.w[0]/R.n)}</strong></div><div class="stat"><small>적군 승리</small><strong>${pct(R.w[1]/R.n)}</strong></div><div class="stat"><small>시간 초과</small><strong>${pct(R.w[2]/R.n)}</strong></div></div>
 <div class="metricrow"><div class="stat"><small>평균 전투 시간</small><strong>${fmt(Math.round(R.t))}초</strong></div><div class="stat"><small>아군 남은 체력</small><strong>${pct(R.end[0])}</strong></div><div class="stat"><small>적군 남은 체력</small><strong>${pct(R.end[1])}</strong></div></div>
 <div class="chart-wrap"><canvas id="simChart"></canvas></div><div class="legend"><span><i class="swatch" style="background:#2563eb"></i>아군 체력 합계</span><span><i class="swatch" style="background:#db2777"></i>적군 체력 합계</span></div>
 <h3 class="libhd">함선별 결과</h3>${et(0)}${et(1)}
 <details><summary class="note"><b>첫 번째 전투 격침 기록</b></summary><div class="tblwrap"><table class="tbl"><tr><th>시각</th><th>진영</th><th>격침</th></tr>${R.log.map(([t,s,l])=>`<tr><td>${fmt(t)}초</td><td>${s?'적군':'아군'}</td><td style="text-align:left">${esc(l)}</td></tr>`).join('')||'<tr><td colspan="3">격침 없음</td></tr>'}</table></div></details></div>`}
function drawRes(R){const cv=$('simChart');if(!cv)return;const wp=cv.parentElement,w=wp.clientWidth-16,h=wp.clientHeight-16,dpr=window.devicePixelRatio||1;if(w<=0)return;cv.width=w*dpr;cv.height=h*dpr;const c=cv.getContext('2d');c.scale(dpr,dpr);
 const L=48,Rr=12,T=12,B=34,gw=w-L-Rr,gh=h-T-B,n=Math.max(2,R.hp[0].length);c.font='11px system-ui';c.strokeStyle='#e5e7eb';c.fillStyle='#667085';c.lineWidth=1;
 for(let i=0;i<=4;i++){const y=T+gh*i/4;c.beginPath();c.moveTo(L,y);c.lineTo(L+gw,y);c.stroke();c.textAlign='right';c.fillText((100-25*i)+'%',L-6,y+4)}
 const step=n>300?60:n>120?30:n>60?10:5;for(let s=0;s<n;s+=step){const x=L+gw*s/(n-1);c.textAlign='center';c.fillText(s+'초',x,T+gh+16)}
 [['#2563eb',R.hp[0]],['#db2777',R.hp[1]]].forEach(([col,a])=>{c.beginPath();c.lineWidth=3;c.strokeStyle=col;a.forEach((v,i)=>{const x=L+gw*i/(n-1),y=T+gh*(1-v);i?c.lineTo(x,y):c.moveTo(x,y)});c.stroke()})}
window.addEventListener('resize',()=>{if(RES&&!$('sim').classList.contains('hidden'))drawRes(RES)});
window.__simTest={units:sd=>buildSide(sd||'A',sd==='B'?1:0,new Set()).map(u=>({l:u.label,hpMax:u.hpMax,fx:u.fxl.length,air:u.air,row:u.row,car:u.carrier?u.carrier.label:''})),simulate:o=>simulate(o||ST.opt),setST:o=>{ST=normST(o)},getST:()=>ST,aggregate};
})();
