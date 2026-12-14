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

/* ---------- 게임 데이터 불러오기 (위키 편집기) ---------- */
let GAME=null,gameLoading=false,gq='',gsel='';
function loadGame(){if(GAME||gameLoading)return;gameLoading=true;
 fetch('data/game_data.json?t='+Math.floor(Date.now()/36e5)).then(r=>r.ok?r.json():Promise.reject()).then(j=>{GAME=j;gameLoading=false;renderImport()}).catch(()=>{gameLoading=false;GAME={ships:[],err:1};renderImport()})}
const codes=n=>new Set((String(n||'').match(/[A-Za-z]{1,5}[0-9]*-[0-9A-Za-z\-x/]+|[A-Za-z]+[0-9]{2,}/g)||[]).map(x=>x.toUpperCase()));
const SIMK=['wk','lock','prio','hitS','hitM','hitL','hitF','hitC','out','inb','crit','critDmg','sysEff','sysCoef','lockEff'];
function matchW(uw,gws){const uc=codes(uw.name);let best=null,bs=0;
 gws.forEach(gw=>{let sc=0;codes(gw.name).forEach(c=>{if(uc.has(c))sc+=10});['ship','aa'].forEach(m=>{const a=uw[m],b=gw[m];if(a&&b&&Number(a.damage)===Number(b.damage)&&Number(a.cooldown)===Number(b.cooldown))sc+=3});if(sc>bs){best=gw;bs=sc}});return bs>0?best:null}
function fillDef(d,g){Object.assign(d,{hp:g.hp,armor:g.armor,shield:g.shield,src:'비리비리 위키 공식 설정 덤프 #'+g.id+' '+g.name});if(g.row)d.row=g.row;
 const by={};g.systems.forEach(s=>{if(by[s.kind]===undefined)by[s.kind]=s.hp});
 [['armor','armorSysHp'],['power','powerSysHp'],['cmd','cmdSysHp'],['energy','energySysHp'],['hangar','hangarSysHp']].forEach(([k,f])=>{if(by[k]!==undefined)d[f]=by[k]})}
function importStats(g){fillDef(curDef(),g);const hp={};g.systems.forEach(s=>hp[s.name]=s.hp);let n=0,miss=[];
 cs().forEach(sy=>(sy.weapons||[]).forEach(uw=>{let gw=matchW(uw,g.weapons);if(!gw&&/^M/.test(sy.label))gw=g.weapons.find(x=>x.main);if(!gw){miss.push(uw.name);return}n++;
  if(hp[gw.sys])sy.sysHp=hp[gw.sys];sy.sysType=gw.main?'주무기':'무기';['ship','aa'].forEach(m=>{if(uw[m]&&gw[m])SIMK.forEach(k=>{if(gw[m][k]!==undefined&&gw[m][k]!=='')uw[m][k]=gw[m][k]})})}));
 return `전투 스탯을 채웠고 무기 ${n}개에 시뮬레이터 값을 넣었어요.`+(miss.length?` 짝을 못 찾은 무기: ${miss.join(', ')}`:'')+' 저장을 눌러야 반영돼요.'}
function importAll(g){fillDef(curDef(),g);const groups=[];g.weapons.forEach(w=>{let gr=groups.find(x=>x.sys===w.sys);if(!gr){gr={sys:w.sys,main:false,ws:[]};groups.push(gr)}gr.ws.push(w);if(w.main)gr.main=true});
 groups.sort((a,b)=>b.main-a.main);const names=['M','A','B','C','D','E','F','G','H','I','J','K','L'],hp={};g.systems.forEach(s=>hp[s.name]=s.hp);
 const list=cs();list.splice(0,list.length,...groups.map((gr,i)=>({label:names[i]||'S'+i,mod:false,slot:'',sysHp:hp[gr.sys]||'',sysType:gr.main?'주무기':'무기',weapons:gr.ws.map(w=>({name:w.name,ship:w.ship?clone(w.ship):null,aa:w.aa?clone(w.aa):null}))})));
 if(!$('f_name').value.trim())$('f_name').value=g.name;if(KINDS.includes(g.kind)&&vi0())$('f_kind').value=g.kind;
 return `무기 시스템 ${groups.length}개를 불러왔어요. 무기 이름은 중국어 원문이라 필요하면 고쳐 주세요. 저장을 눌러야 반영돼요.`}
function vi0(){try{return cs()===draft.systems}catch{return true}}
window.renderImport=function(){const box=$('gameImport');if(!box)return;if(!GAME){box.innerHTML='<h3>게임 데이터에서 불러오기</h3><p class="note">불러오는 중…</p>';loadGame();return}
 if(GAME.err){box.innerHTML='<h3>게임 데이터에서 불러오기</h3><p class="note">data/game_data.json을 불러오지 못했어요.</p>';return}
 const q=gq.trim().toLowerCase(),list=GAME.ships.filter(s=>!q||s.name.toLowerCase().includes(q)||s.kind.includes(q)||s.id.includes(q)).slice(0,300);
 if(!list.some(s=>s.id===gsel))gsel=(list[0]||{}).id||'';
 box.innerHTML=`<h3>게임 데이터에서 불러오기</h3><p class="note" style="margin:0 0 8px">비리비리 위키의 공식 설정값(${GAME.ships.length}척, 강화 전 기본값)이에요. 함선 이름은 중국어 원문이라 중국어나 함종(예: 순양함), 모델 번호로 찾아 주세요. 지금 편집 중인 변형에 적용돼요.</p><div class="grid"><div><label>검색</label><input id="gImpQ" value="${esc(gq)}" placeholder="예: 光锥, FG300, 순양함"></div><div><label>게임 함선 (${list.length})</label><select id="gImpSel">${list.map(s=>`<option value="${esc(s.id)}" ${s.id===gsel?'selected':''}>${esc(s.name)} · ${esc(s.kind)}</option>`).join('')}</select></div></div><div class="actions"><button id="gImpStats">전투 스탯·시뮬 값만 채우기</button><button id="gImpAll" class="secondary">무기 시스템까지 전부 덮어쓰기</button></div><p class="note" id="gImpMsg"></p>`;
 $('gImpQ').oninput=e=>{gq=e.target.value;const c=e.target.selectionStart;renderImport();const i=$('gImpQ');i.focus();i.setSelectionRange(c,c)};
 $('gImpSel').onchange=e=>{gsel=e.target.value};
 const g=()=>GAME.ships.find(s=>s.id===gsel);
 $('gImpStats').onclick=()=>{const x=g();if(!x)return;const m=importStats(x);renderSys();$('gImpMsg').textContent=m};
 $('gImpAll').onclick=e=>arm(e.target,()=>{const x=g();if(!x)return;const m=importAll(x);renderSys();$('gImpMsg').textContent=m})};

/* ---------- 시뮬레이터 상태 ---------- */
const newEntry=sid=>({sid:sid||'',variant:'',count:1,row:'',carrier:'',own:{d:0,c:0,u:0,r:0,hp:0,ar:0,sh:0},car:{d:0,c:0,u:0,r:0,hp:0}});
const newSide=()=>({entries:[],opt:{focus:true,red:0,debAr:0,debSh:0,hit:0}});
let ST={name:'',A:newSide(),B:newSide(),opt:{runs:100,maxT:600,hitOn:true,overlap:true,sysOn:true}};
let RES=null,running=false,curFleetId='';
const SIDEN={A:'아군',B:'적군'};
function shipById(id){return S.ships.find(s=>s.id===id)}
function defOf(sh,variant){const v=variant&&(sh.variants||[]).find(x=>x.label===variant);return (v?v.def:sh.def)||{}}

function entryHTML(sd,e,i){const sh=shipById(e.sid);const air=sh&&isAir(sh.kind);const d=sh?defOf(sh,e.variant):{};
 const vs=sh&&(sh.variants||[]).length?`<div><label>변형</label><select data-s="${sd}" data-i="${i}" data-f="variant">${[['',sh.vlabel||'A'],...sh.variants.map(v=>[v.label,v.label])].map(([v,n])=>`<option value="${esc(v)}" ${(e.variant||'')===v?'selected':''}>${esc(n)}형</option>`).join('')}</select></div>`:'';
 const rowSel=air?'':`<div><label>열</label><select data-s="${sd}" data-i="${i}" data-f="row"><option value="">기본 (${esc(d.row||defaultRow(sh?sh.kind:''))})</option>${ROWS.map(r=>`<option ${e.row===r?'selected':''}>${r}</option>`).join('')}</select></div>`;
 const carriers=ST[sd].entries.map((x,j)=>[x,j]).filter(([x,j])=>j!==i&&shipById(x.sid)&&!isAir(shipById(x.sid).kind));
 const carSel=air?`<div><label>모함 (격침 시 왕복형 소멸)</label><select data-s="${sd}" data-i="${i}" data-f="carrier"><option value="">지정 안 함</option>${carriers.map(([x,j])=>`<option value="${j}" ${String(e.carrier)===String(j)?'selected':''}>${j+1}. ${esc(shipById(x.sid).name)}</option>`).join('')}</select></div>`:'';
 const inp=(g,k,l)=>`<div><label>${l}</label><input type="number" step="any" data-s="${sd}" data-i="${i}" data-g="${g}" data-f="${k}" value="${esc(e[g][k])}"></div>`;
 const buffs=g=>[['d','대미지 증가 (%)'],['c','쿨타임 감소 (%)'],['u','지속시간 감소 (%)'],['r','왕복시간 감소 (%)'],['hp','체력 증가 (%)']].map(([k,l])=>inp(g,k,l)).join('')+(g==='own'?inp(g,'ar','장갑 +')+inp(g,'sh','실드 + (%p)'):'');
 const warn=sh&&!N(d.hp)?'<p class="note" style="color:#ffb3b3">이 함선은 체력이 입력되지 않았어요. 위키에서 전투 스탯을 먼저 채워 주세요.</p>':'';
 return `<div class="item"><div class="row"><b style="flex:0 0 auto">${i+1}.</b><select data-s="${sd}" data-i="${i}" data-f="sid">${shipOptions(e.sid,'')||'<option value="">위키에 함선이 없어요</option>'}</select><button class="danger" data-s="${sd}" data-del="${i}" style="flex:0 0 auto">삭제</button></div>${warn}
 <div class="grid3" style="margin-top:8px">${vs}<div><label>수량</label><input type="number" min="1" step="1" data-s="${sd}" data-i="${i}" data-f="count" value="${esc(e.count)}"></div>${rowSel}${carSel}</div>
 <details style="margin-top:8px" ${['d','c','u','r','hp','ar','sh'].some(k=>N(e.own[k]))||['d','c','u','r','hp'].some(k=>N(e.car[k]))?'open':''}><summary class="note"><b>버프 입력</b></summary><div class="group" style="margin-top:8px"><h3>${air?'함재기 자체 버프':'자체 버프'}</h3><div class="grid">${buffs('own')}</div></div>${air?`<div class="group" style="margin-top:8px"><h3>모함 버프</h3><div class="grid">${buffs('car')}</div></div>`:''}</details></div>`}
function sideHTML(sd){const s=ST[sd],o=s.opt;const f=(k,l)=>`<div><label>${l}</label><input type="number" step="any" data-s="${sd}" data-o="${k}" value="${esc(o[k])}"></div>`;
 return `<div class="panel"><h2>${SIDEN[sd]} 함대</h2>${s.entries.map((e,i)=>entryHTML(sd,e,i)).join('')||'<p class="note">함선을 추가해 주세요.</p>'}<div class="actions"><button class="primary" data-s="${sd}" data-add="1">+ 함선 추가</button></div>
 <details class="group" style="margin-top:10px"><summary><b>함대 전체 설정</b></summary><div class="grid" style="margin-top:8px"><div><label class="itemline"><input type="checkbox" data-s="${sd}" data-o="focus" ${o.focus?'checked':''}> 함대 집중 공격 (기함 전술)</label></div><div><label>집중 타깃 수 감소 (특수 전술)</label><select data-s="${sd}" data-o="red">${[0,1,2,3].map(n=>`<option value="${n}" ${N(o.red)===n?'selected':''}>${n?'−'+n:'없음'}</option>`).join('')}</select></div>${f('debAr','적 장갑 감소 (디버프)')}${f('debSh','적 실드 감소 (%p, 디버프)')}${f('hit','명중 보너스 (%)')}</div></details></div>`}
window.renderSim=function(){const r=$('simRoot');if(!r)return;const o=ST.opt;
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
const RULES=`• 0.1초 단위로 진행해요. 무기는 타깃 선택 → 록온 → 지속시간 동안 공격 횟수만큼 발사 → 쿨타임을 반복해요.<br>• 타깃 우선순위는 무기마다 입력한 순서를 따르고, 같은 순위 안에서는 랜덤이에요. 우선순위에 없는 함종은 마지막 순위로 공격해요.<br>• 직사 무기(캐논·레일건·이온·펄스, 미지정 포함)는 앞 열부터 공격해요. 미사일·어뢰·플라즈마·무인기·함재기는 모든 열을 공격해요.<br>• 함대 집중 공격: 선택 가능한 적이 5/8/10/13/15개 이상이면 2/3/4/5/6개 타깃에 우선 집중해요. 특수 전술로 줄인 값은 최소 1개로 가정해요.<br>• 요격: 미사일·어뢰만 대상이에요. 대미지 × Π(1 − 요격률), 범위는 자신 / 같은 열 / 모든 열이에요.<br>• 명중: 기본 명중률 × (1 + 명중 보너스 − 회피), 상한 95%로 기댓값 계산해요. 동력 시스템이 파괴되면 회피가 0이 돼요.<br>• 치명타는 기댓값으로 곱해요: 1 + 치명타율 × 추가 피해.<br>• 실탄: 대미지 − 장갑 (최소 10%), 에너지: 대미지 × (1 − 실드%).<br>• 시스템 공격: 명중의 (시스템 공격 효율)%가 무작위 시스템에 (계수)배로 들어가요. 시스템이 파괴되면 최대 체력의 5% 피해, 주무기·무기·격납고는 25초 뒤 최대 2번, 지휘는 3번 수리되고 동력은 수리되지 않아요. 장갑·에너지 시스템 파괴 효과는 반영하지 않아요(미확인).<br>• 왕복형 함재기: 록온(처음 한 번, 타깃이 죽으면 다시) → 출항 → 공격(지속시간) → 귀항 → 쿨타임. 귀항·쿨타임 중에는 공격받지 않고, 적 방공 무기의 록온이 풀려요(록온 효율 확률로 유지). 모함이 격침되면 즉시 소멸, 모함 격납고가 파괴되면 출격하지 못해요.<br>• 독립형 함재기: 처음 한 번 록온 후 출항해서 전장에 머물며 함선 무기처럼 싸워요.<br>• 수리 무인기: 체력 비율이 가장 낮은 아군을 매 사이클 록온해서 수리해요.<br>• 반격 방공, 전략 스킬, 지속 피해 같은 특수 효과는 아직 반영하지 않아요.`;

/* ---------- UI 이벤트 ---------- */
function bindSim(){const r=$('simRoot');
 r.querySelector('#simSides').oninput=e=>{const d=e.target.dataset;if(d.s===undefined)return;const side=ST[d.s];
  if(d.o!==undefined&&e.target.type!=='checkbox'){side.opt[d.o]=e.target.value;return}
  if(d.g!==undefined){side.entries[+d.i][d.g][d.f]=e.target.value;return}
  if(d.f==='count'){side.entries[+d.i].count=e.target.value}};
 r.querySelector('#simSides').onchange=e=>{const d=e.target.dataset;if(d.s===undefined)return;const side=ST[d.s];
  if(d.o!==undefined){side.opt[d.o]=e.target.type==='checkbox'?e.target.checked:e.target.value;return}
  if(d.f&&d.g===undefined&&d.f!=='count'){const en=side.entries[+d.i];en[d.f]=e.target.value;if(d.f==='sid'){en.variant='';en.row='';en.carrier=''}renderSim()}};
 r.querySelector('#simSides').onclick=e=>{const d=e.target.dataset;if(d.s===undefined)return;
  if(d.add){const last=ST[d.s].entries.slice(-1)[0];ST[d.s].entries.push(newEntry(last?last.sid:(S.ships[0]||{}).id));renderSim()}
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
function normST(o){o.A=Object.assign(newSide(),o.A||{});o.B=Object.assign(newSide(),o.B||{});['A','B'].forEach(k=>{o[k].opt=Object.assign(newSide().opt,o[k].opt||{});o[k].entries=(o[k].entries||[]).map(e=>Object.assign(newEntry(),e,{own:Object.assign(newEntry().own,e.own||{}),car:Object.assign(newEntry().car,e.car||{})}))});o.opt=Object.assign({runs:100,maxT:600,hitOn:true,overlap:true,sysOn:true},o.opt||{});return o}

/* ---------- 전투 엔진 ---------- */
const DT=0.1;
function buildSide(sd,si,warn){const side=ST[sd],units=[],byEntry=[];
 side.entries.forEach((e,ei)=>{byEntry[ei]=[];const sh=shipById(e.sid);if(!sh)return;const def=defOf(sh,e.variant);const air=isAir(sh.kind);
  if(!N(def.hp))warn.add(sh.name);const sq=sh.kind==='전투기'?Math.max(1,N(sh.squad)):1;
  const b={d:N(e.own.d)+(air?N(e.car.d):0),c:N(e.own.c)+(air?N(e.car.c):0),u:N(e.own.u)+(air?N(e.car.u):0),r:N(e.own.r)+(air?N(e.car.r):0),hp:N(e.own.hp)+(air?N(e.car.hp):0)};
  const list=used(sh,{variant:e.variant||'',pick:{},off:{}})||[];const cnt=Math.max(1,Math.floor(N(e.count)||1));
  for(let k=0;k<cnt;k++){const hpMax=Math.max(1,N(def.hp)*(1+b.hp/100)*sq);
   const u={side:si,ei,label:(sh.name)+(cnt>1?' #'+(k+1):''),kind:sh.kind,air,sq,hpMax,hp:hpMax,armor:N(def.armor)+N(e.own.ar),shield:N(def.shield)+N(e.own.sh),evade:N(def.evade),
    row:air?'':(e.row||def.row||defaultRow(sh.kind)),icpt:N(def.icpt)/100,icptScope:def.icptScope||'',airType:def.airType==='독립형'?'독립형':'왕복형',alive:true,b,deadAt:null,systems:[],weps:[],carrier:null,phase:null,pt:0};
   list.forEach(sy=>{const ty=sy.sysType||(/^M1?$/.test(sy.label)?'주무기':'무기');const s={label:sy.label,type:ty,hpMax:N(sy.sysHp),hp:N(sy.sysHp),off:false,rt:0,left:2,noT:false};u.systems.push(s);
    (sy.weapons||[]).forEach(w=>{if(!w.ship&&!w.aa)return;u.weps.push({sys:s,ship:w.ship,aa:w.aa,rep:!!(w.ship&&w.ship.wk==='수리 무인기'),target:null,lockT:0,cdT:0,burst:0,shotT:0,iv:0,keep:false,cm:null})})});
   [['armorSysHp','장갑',0],['powerSysHp','동력',0],['cmdSysHp','지휘',3],['energySysHp','에너지',0],['hangarSysHp','격납고',2]].forEach(([f,t,l])=>{const h=N(def[f]);if(h)u.systems.push({label:t,type:t,hpMax:h,hp:h,off:false,rt:0,left:l,noT:false})});
   if(air)initAir(u);units.push(u);byEntry[ei].push(u)}});
 side.entries.forEach((e,ei)=>{if(e.carrier===''||e.carrier===undefined)return;const cs_=byEntry[+e.carrier]||[];if(!cs_.length)return;byEntry[ei].forEach((u,k)=>{u.carrier=cs_[k%cs_.length]})});
 return units}
function mainMode(u){const w=u.weps.find(x=>x.ship&&!x.rep)||u.weps.find(x=>x.aa);return w?(w.ship&&!w.rep?w.ship:w.aa):null}
function initAir(u){const m=mainMode(u)||{};let out=N(m.out),inb=N(m.inb);if(!out&&!inb){out=inb=N(m.roundtrip)/2}
 const tot=out+inb;if(tot>0){const t2=Math.max(1,tot*(1-u.b.r/100));out=out*t2/tot;inb=inb*t2/tot}
 u.tOut=out;u.tIn=inb;u.tAtk=Math.max(.5,N(m.duration)*(1-u.b.u/100));u.tCd=N(m.cooldown)*(1-u.b.c/100);u.tLock=N(m.lock);u.phase='lock';u.pt=u.tLock}
const tgt=e=>e.alive&&(!e.air||e.phase==='out'||e.phase==='atk'||e.phase==='field');

function simulate(opt){const warn=new Set();const sides=[buildSide('A',0,warn),buildSide('B',1,warn)];const SO=[ST.A.opt,ST.B.opt];
 if(warn.size)return{warn:[...warn]};
 const all=[...sides[0],...sides[1]],focus=[new Set(),new Set()],log=[],series=[[],[]];let t=0;
 const tot=si=>sides[si].reduce((a,u)=>a+u.hpMax,0),T0=[tot(0),tot(1)];
 const effEv=u=>u.systems.some(s=>s.type==='동력'&&s.off)?0:u.evade;
 function kill(u){if(!u.alive)return;u.alive=false;u.hp=0;u.deadAt=t;log.push([t,u.side,u.label]);
  all.forEach(x=>{if(x.alive&&x.air&&x.airType==='왕복형'&&x.carrier===u){x.alive=false;x.hp=0;x.deadAt=t;log.push([t,x.side,x.label+' (모함 격침)'])}})}
 function hurt(u,x){if(!u.alive)return;u.hp-=x;if(u.hp<=0)kill(u)}
 function sysHit(u,x){const el=u.systems.filter(s=>s.hpMax>0&&!s.off&&!s.noT);if(!el.length)return false;const s=rnd(el);s.hp-=x;
  if(s.hp<=0){s.off=true;s.hp=0;if(['주무기','무기','격납고','지휘','동력'].includes(s.type))hurt(u,u.hpMax*.05);if(s.left>0)s.rt=25}return true}
 function pick(u,w){const si=1-u.side;let c=sides[si].filter(e=>tgt(e)&&(e.air?!!w.aa:!!w.ship));if(!c.length)return null;
  const m0=w.ship||w.aa;if(!u.air&&DIRECT.has(m0.wk||'')){for(const r of ROWS){if(c.some(e=>!e.air&&e.row===r)){c=c.filter(e=>e.air||e.row===r);break}}}
  let tiers=parsePrio(m0.prio)||(w.ship?[SHIPK,AIRK]:[AIRK]);tiers=[...tiers,[...SHIPK,...AIRK]];
  const so=SO[u.side];let K=0;if(so.focus){const n=sides[si].filter(tgt).length;K=focusK(n);if(K)K=Math.max(1,K-N(so.red))}
  const F=focus[u.side];F.forEach(x=>{if(!tgt(x))F.delete(x)});
  for(const tier of tiers){const tc=c.filter(e=>tier.includes(e.kind));if(!tc.length)continue;
   if(K){const inF=tc.filter(e=>F.has(e));if(inF.length)return rnd(inF);if(F.size<K){const x=rnd(tc);F.add(x);return x}}return rnd(tc)}
  return null}
 function pickRep(u){const c=sides[u.side].filter(e=>e.alive&&!e.air&&e.hp<e.hpMax);if(!c.length)return null;return c.reduce((a,b)=>a.hp/a.hpMax<=b.hp/b.hpMax?a:b)}
 function shot(u,w,tg){const m=w.rep?w.ship:(tg.air?w.aa:w.ship);if(!m)return;
  if(w.rep){tg.hp=Math.min(tg.hpMax,tg.hp+N(m.damage)*(1+u.b.d/100)*(N(m.weapons)||1)*u.sq);return}
  let raw=N(m.damage)*(1+u.b.d/100);if(N(m.crit))raw*=1+N(m.crit)/100*N(m.critDmg)/100;
  let hit=1;if(opt.hitOn){const h=m[hitKey(tg.kind)];const base=(h===undefined||h==='')?100:N(h);hit=Math.min(.95,Math.max(0,base/100*(1+N(SO[u.side].hit)/100-effEv(tg)/100)))}
  let icf=1;if(LAUNCH.has(m.wk)&&!tg.air)sides[tg.side].forEach(d=>{if(!d.alive||d.air||!d.icpt)return;if((d.icptScope==='자신'&&d===tg)||(d.icptScope==='동일 열'&&d.row===tg.row)||d.icptScope==='전체')icf*=1-d.icpt});
  const so=SO[u.side],ar=Math.max(0,tg.armor-N(so.debAr)),sh=Math.min(100,Math.max(0,tg.shield-N(so.debSh)));
  const per=m.type==='energy'?raw*(1-sh/100):Math.max(raw-ar,raw*.1);
  let x=per*(N(m.weapons)||1)*u.sq*hit*icf;if(tg.air)x*=N(m.coop||100)/100*(opt.hitOn?1:aaRate(u.kind));
  const p=opt.sysOn&&!tg.air?Math.min(1,N(m.sysEff)/100):0;
  if(p>0&&sysHit(tg,x*p*(N(m.sysCoef)||1.5)))hurt(tg,x*(1-p));else hurt(tg,x)}
 const cdOf=(u,m)=>Math.max(.01,N(m.cooldown)*(1-u.b.c/100));
 const durOf=(u,m)=>Math.max(0,N(m.duration)*(1-u.b.u/100));
 function fireLoop(u,w){while(w.burst>0&&w.shotT<=1e-9){const tg=w.target;if(!tg||!tg.alive||(!w.rep&&!tgt(tg))){w.burst=0;break}shot(u,w,tg);w.burst--;w.shotT+=w.iv;if(!tg.alive){w.burst=0;w.target=null}}
  if(w.burst<=0&&w.cm){w.cdT=cdOf(u,w.cm);w.cm=null;if(w.rep)w.target=null}}
 function startBurst(u,w,dur){const tg=w.target;const m=w.rep?w.ship:(tg.air?w.aa:w.ship);if(!m)return;const n=Math.max(1,Math.round(N(m.attacks)||1));w.cm=m;w.burst=n;w.iv=(dur===undefined?durOf(u,m):dur)/n;w.shotT=0;fireLoop(u,w)}
 function stepW(u,w){if(w.sys.off){w.burst=0;w.cm=null;return}
  if(w.target){const tg=w.target;if(!tg.alive||(w.rep&&tg.hp>=tg.hpMax&&w.burst<=0))w.target=null;else if(!w.rep&&!tgt(tg)&&!w.keep){w.target=null;w.burst=0}}
  if(!w.target&&w.burst<=0){const tg=w.rep?pickRep(u):pick(u,w);if(tg){w.target=tg;w.keep=false;const m=w.rep?w.ship:(tg.air?w.aa:w.ship);w.lockT=N(m&&m.lock)}}
  if(opt.overlap||w.lockT<=0)w.cdT=Math.max(0,w.cdT-DT);
  if(w.lockT>0){w.lockT-=DT;return}
  if(!w.target||(!w.rep&&!tgt(w.target)))return;
  if(w.burst>0){w.shotT-=DT;fireLoop(u,w)}else if(w.cdT<=0)startBurst(u,w)}
 function release(u){all.forEach(x=>{if(!x.alive||x.side===u.side)return;x.weps.forEach(w=>{if(w.target===u){const le=N(w.aa&&w.aa.lockEff)/100;if(Math.random()<le){w.keep=true}else{w.target=null;w.keep=false}w.burst=0;w.cm=null}})})}
 const hangarOff=u=>u.carrier&&u.carrier.systems.some(s=>s.type==='격납고'&&s.off)&&!u.carrier.systems.some(s=>s.type==='격납고'&&!s.off);
 function stepAir(u){
  if(u.airType==='독립형'){if(u.phase==='lock'){u.weps.forEach(w=>{if(!w.target)w.target=pick(u,w)});u.pt-=DT;if(u.pt<=0){u.phase='out';u.pt=u.tOut}}
   else if(u.phase==='out'){u.pt-=DT;if(u.pt<=0)u.phase='field'}else u.weps.forEach(w=>stepW(u,w));return}
  const ph=u.phase;
  if(ph==='lock'){u.weps.forEach(w=>{if(!w.target||!w.target.alive)w.target=pick(u,w)});u.pt-=DT;if(u.pt<=0){u.phase='out';u.pt=u.tOut}}
  else if(ph==='out'){u.pt-=DT;if(u.pt<=0){u.phase='atk';u.pt=u.tAtk;u.weps.forEach(w=>{if(w.sys.off||w.rep)return;if(!w.target||!tgt(w.target))w.target=pick(u,w);if(w.target)startBurst(u,w,u.tAtk)})}}
  else if(ph==='atk'){u.weps.forEach(w=>{if(w.burst>0){w.shotT-=DT;fireLoop(u,w)}});u.pt-=DT;if(u.pt<=0){u.weps.forEach(w=>{w.burst=0;w.cm=null});u.phase='in';u.pt=u.tIn;release(u)}}
  else if(ph==='in'){u.pt-=DT;if(u.pt<=0){u.phase='cd';u.pt=u.tCd}}
  else if(ph==='cd'){if(hangarOff(u))return;u.pt-=DT;if(u.pt<=0){const m=u.weps.find(w=>w.ship&&!w.rep)||u.weps[0];if(m&&m.target&&m.target.alive){u.phase='out';u.pt=u.tOut}else{u.weps.forEach(w=>{if(w.target&&!w.target.alive)w.target=null});u.phase='lock';u.pt=u.tLock}}}}
 const maxT=Math.max(10,N(opt.maxT)||600);let nextS=0;
 while(t<maxT){
  if(t>=nextS){series[0].push(sides[0].reduce((a,u)=>a+Math.max(0,u.hp),0)/T0[0]);series[1].push(sides[1].reduce((a,u)=>a+Math.max(0,u.hp),0)/T0[1]);nextS+=1}
  const a0=sides[0].some(u=>u.alive),a1=sides[1].some(u=>u.alive);if(!a0||!a1)break;
  all.forEach(u=>{if(!u.alive)return;u.systems.forEach(s=>{if(s.off&&s.rt>0){s.rt-=DT;if(s.rt<=0){s.off=false;s.hp=s.hpMax;s.left--;if(s.type==='지휘'&&s.left<=0)s.noT=true}}});
   if(u.air)stepAir(u);else u.weps.forEach(w=>stepW(u,w))});
  t=Math.round((t+DT)*10)/10}
 const a0=sides[0].some(u=>u.alive),a1=sides[1].some(u=>u.alive);
 return{win:a0&&!a1?0:a1&&!a0?1:-1,t,log,series,units:sides.map(s=>s.map(u=>({ei:u.ei,label:u.label,alive:u.alive,deadAt:u.deadAt,hp:Math.max(0,u.hp),hpMax:u.hpMax})))}}

function run(){if(running)return;if(!ST.A.entries.length||!ST.B.entries.length){$('simProg').textContent='아군과 적군에 함선을 한 척 이상 넣어 주세요.';return}
 const opt=Object.assign({},ST.opt),R=Math.min(2000,Math.max(1,Math.floor(N(opt.runs)||100)));
 const first=simulate(opt);if(first.warn){$('simProg').textContent='체력이 입력되지 않은 함선이 있어요: '+first.warn.join(', ');return}
 running=true;$('simRun').textContent='계산 중…';const res=[first];
 const step=()=>{const t0=performance.now();while(res.length<R&&performance.now()-t0<40)res.push(simulate(opt));$('simProg').textContent=`${res.length} / ${R}회 계산`;
  if(res.length<R){setTimeout(step,0);return}running=false;RES=aggregate(res);renderSim();$('simOut').scrollIntoView({behavior:'smooth'})};
 setTimeout(step,0)}
function aggregate(res){const n=res.length,w=[0,0,0];res.forEach(r=>w[r.win<0?2:r.win]++);
 const L=Math.max(...res.map(r=>r.series[0].length));const avg=si=>Array.from({length:L},(_,i)=>res.reduce((a,r)=>a+(r.series[si][Math.min(i,r.series[si].length-1)]||0),0)/n);
 const ent=si=>ST[si?'B':'A'].entries.map((e,ei)=>{const sh=shipById(e.sid);let alive=0,cnt=0,dt=0,dn=0;res.forEach(r=>r.units[si].filter(u=>u.ei===ei).forEach(u=>{cnt++;if(u.alive)alive++;else{dt+=u.deadAt;dn++}}));
  return{name:sh?sh.name:'(삭제됨)',count:cnt/n,alive:alive/n,death:dn?dt/dn:null,lost:dn/n}});
 return{n,w,t:res.reduce((a,r)=>a+r.t,0)/n,tw:[0,1].map(si=>{const x=res.filter(r=>r.win===si);return x.length?x.reduce((a,r)=>a+r.t,0)/x.length:null}),
  hp:[avg(0),avg(1)],end:[0,1].map(si=>res.reduce((a,r)=>a+r.series[si][r.series[si].length-1],0)/n),ent:[ent(0),ent(1)],log:res[0].log.slice(0,80),maxT:N(ST.opt.maxT)||600}}
const pct=x=>fmt(Math.round(x*1000)/10)+'%';
function resultHTML(R){const et=(si)=>`<div class="tblwrap"><table class="tbl"><tr><th>${SIDEN[si?'B':'A']} 함선</th><th>투입</th><th>평균 생존</th><th>평균 격침 시각</th></tr>${R.ent[si].map(e=>`<tr><td>${esc(e.name)}</td><td>${fmt(e.count)}</td><td>${fmt(Math.round(e.alive*100)/100)}</td><td>${e.death===null?'-':fmt(Math.round(e.death))+'초'}</td></tr>`).join('')}</table></div>`;
 return `<div class="panel result"><h2>결과 (${R.n}회 평균)</h2><div class="metricrow"><div class="stat"><small>아군 승리</small><strong>${pct(R.w[0]/R.n)}</strong></div><div class="stat"><small>적군 승리</small><strong>${pct(R.w[1]/R.n)}</strong></div><div class="stat"><small>시간 초과</small><strong>${pct(R.w[2]/R.n)}</strong></div></div>
 <div class="metricrow"><div class="stat"><small>평균 전투 시간</small><strong>${fmt(Math.round(R.t))}초</strong></div><div class="stat"><small>아군 남은 체력</small><strong>${pct(R.end[0])}</strong></div><div class="stat"><small>적군 남은 체력</small><strong>${pct(R.end[1])}</strong></div></div>
 <div class="chart-wrap"><canvas id="simChart"></canvas></div><div class="legend"><span><i class="swatch" style="background:#69b7ff"></i>아군 체력 합계</span><span><i class="swatch" style="background:#ed8da8"></i>적군 체력 합계</span></div>
 <h3 class="libhd">함선별 결과</h3>${et(0)}${et(1)}
 <details><summary class="note"><b>첫 번째 전투 격침 기록</b></summary><div class="tblwrap"><table class="tbl"><tr><th>시각</th><th>진영</th><th>격침</th></tr>${R.log.map(([t,s,l])=>`<tr><td>${fmt(t)}초</td><td>${s?'적군':'아군'}</td><td style="text-align:left">${esc(l)}</td></tr>`).join('')||'<tr><td colspan="3">격침 없음</td></tr>'}</table></div></details></div>`}
function drawRes(R){const cv=$('simChart');if(!cv)return;const wp=cv.parentElement,w=wp.clientWidth-16,h=wp.clientHeight-16,dpr=window.devicePixelRatio||1;if(w<=0)return;cv.width=w*dpr;cv.height=h*dpr;const c=cv.getContext('2d');c.scale(dpr,dpr);
 const L=48,Rr=12,T=12,B=34,gw=w-L-Rr,gh=h-T-B,n=Math.max(2,R.hp[0].length);c.font='11px system-ui';c.strokeStyle='#2a3a50';c.fillStyle='#a9b7ca';c.lineWidth=1;
 for(let i=0;i<=4;i++){const y=T+gh*i/4;c.beginPath();c.moveTo(L,y);c.lineTo(L+gw,y);c.stroke();c.textAlign='right';c.fillText((100-25*i)+'%',L-6,y+4)}
 const step=n>300?60:n>120?30:n>60?10:5;for(let s=0;s<n;s+=step){const x=L+gw*s/(n-1);c.textAlign='center';c.fillText(s+'초',x,T+gh+16)}
 [['#69b7ff',R.hp[0]],['#ed8da8',R.hp[1]]].forEach(([col,a])=>{c.beginPath();c.lineWidth=3;c.strokeStyle=col;a.forEach((v,i)=>{const x=L+gw*i/(n-1),y=T+gh*(1-v);i?c.lineTo(x,y):c.moveTo(x,y)});c.stroke()})}
window.addEventListener('resize',()=>{if(RES&&!$('sim').classList.contains('hidden'))drawRes(RES)});
window.__simTest={simulate:o=>simulate(o||ST.opt),setST:o=>{ST=normST(o)},getST:()=>ST,aggregate};
})();
