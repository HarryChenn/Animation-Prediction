/* Draws the page from data.js, names.js and text.js. */
{
const D=window.DATA,P=D.prediction,E=D.estimator,T=P.titles,N=window.NAMES,TEXT=window.TEXT,LOGO=D.logos,H=D.history,$=i=>document.getElementById(i),L=Math.log10;
const esc=s=>String(s).replace(/[&<>"']/g,c=>`&#${c.charCodeAt(0)};`),n=v=>Math.round(v).toLocaleString('en-US'),x=v=>v>=9.95?v.toFixed(0):v.toFixed(1),times=v=>v<.095?'<0.1×':x(v)+'×',signed=(v,d=1)=>Math.abs(v)<.5/10**d?'0':(v<0?'−':'+')+Math.abs(v).toFixed(d),cap=s=>s[0].toUpperCase()+s.slice(1);

/* The page is one file; each topic is a view, chosen by the part of the address after #. A topic's parts can be opened directly. */
const VIEWS=['home','predict','hits','studios','quality','make','method'],INSIDE={predict:['look','chart','accuracy'],hits:['clues','source','genre'],studios:['follow','rise','top5','beat'],quality:['foresee','liked','sequels','blame']};
const WHERE={all:['predict','chart'],studio:['studios','beat'],try:['make'],how:['method']};for(const v in INSIDE)for(const i of INSIDE[v])WHERE[i]=[v,i];
let view='home';

/* language: X holds the words in use */
const CODE={en:'en',zh:'zh-CN',ja:'ja'},still=[...document.querySelectorAll('[data-i]')];
let lang=document.documentElement.lang.slice(0,2),X=TEXT[lang];
for(const e of still)TEXT.en[e.dataset.i]??=e.innerHTML;
Object.assign(TEXT.en,{title:document.title,find:$('q').placeholder,cloud:$('cloud').getAttribute('aria-label'),exp:$('exp').getAttribute('aria-label')});
const name=s=>{const c=cap(s.replace(/^from /,''));return X.names[s]||X.names[c]||c},stu=s=>X.studios[s]||s;
const at=new Map(T.map((t,i)=>[t,i])),own=(pair,en)=>lang==='en'?en:pair[lang==='ja'?0:1];
const title=t=>own(N.titles[at.get(t)],t[0]),second=t=>{const o=lang==='en'?t[1]:lang==='zh'?N.titles[at.get(t)][0]:t[0];return o===title(t)?'':o};
const brief=t=>title(t).replace(/:.*| Season 2$| 第二季$| 最终季$| The Final Season$| \(第.*\)$/,'').replace(/[[\]【】]/g,'');

/* logos: a studio whose image does not load is shown by name */
document.addEventListener('error',e=>{const i=e.target;if(!i.matches?.('.logo img'))return;delete LOGO[i.dataset.s];const p=i.parentNode;p.classList.add('txt');p.textContent=stu(i.dataset.s)},true);
const logo=s=>`<span class="logo">${LOGO[s]?`<img src="${LOGO[s]}" alt="${esc(stu(s))}" data-s="${esc(s)}">`:esc(stu(s))}</span>`;
/* covers come from MyAnimeList; under each lies the title, which shows if the image does not */
document.addEventListener('error',e=>{if(e.target.matches?.('.cv img'))e.target.remove()},true);
const cover=(path,words,c='')=>`<span class="cv ${c}"><b>${esc(words)}</b>${path?`<img src="https://cdn.myanimelist.net/images/anime/${path}.jpg" alt="" loading="lazy" decoding="async">`:''}</span>`;
const ic=(k,c='')=>`<svg class="ic ${c}" aria-hidden="true"><use href="#i-${k}"/></svg>`,CLUE={source:'source',genre:'genre',franchise:'franchise',people:'people',studio:'studios'},tag=(k,w)=>`<span class="tag">${ic(k)}<span>${w}</span></span>`;
const EX=N.examples,said=e=>own([e[1],e[2]],e[0]),coverOf=t=>N.covers[at.get(t)];
const pm=(v,m)=>`<span class="pm"><i style="--l:${v<0?50-Math.min(1,-v/m)*50:50}%;--w:${Math.min(1,Math.abs(v)/m)*50}%;--c:var(--${v<0?'hot':'blue'})"></i></span>`;

const tip=$('tip'),hide=()=>tip.style.opacity=0;

/* scene */
const C=[[960,500,84],[1040,420,100],[1140,330,112],[1230,220,112],[1330,130,104],[1410,60,84],[1430,190,126],[1300,300,150],[1500,310,120],[1160,450,120],[1330,440,140],[1580,420,100],[1470,470,110],[330,560,50],[395,530,62],[475,548,58],[545,570,42],[60,560,44],[120,545,40]];
$('puffs').innerHTML=C.map((c,i)=>`<circle${i>12?' class="left"':''} cx="${c[0]}" cy="${c[1]}" r="${c[2]}"/>`).join('');
$('cc').innerHTML=$('puffs').innerHTML;
$('shade').innerHTML=C.map((c,i)=>`<circle${i>12?' class="left"':''} cx="${c[0]+c[2]*.34}" cy="${c[1]+c[2]*.62}" r="${c[2]*.8}"/>`).join('')+'<circle cx="1467" cy="449" r="18"/>';
$('stars').innerHTML=Array.from({length:90},(_,i)=>[i*397%1600,i*211%560-130,i]).filter(([a,b])=>a<90||a>790||b>250).map(([a,b,i])=>`<circle cx="${a}" cy="${b}" r="${1+i%3*.5}" opacity="${.35+i%4*.18}"/>`).join('');

/* one show */
const PICKS=["Frieren: Beyond Journey's End",'Attack on Titan: Final Season','Jujutsu Kaisen','Bocchi the Rock!','Spy x Family','Solo Leveling','[Oshi No Ko]','The Promised Neverland Season 2','The Apothecary Diaries','Chainsaw Man'].map(a=>T.find(t=>t[0]===a)).filter(Boolean);
let now=PICKS[0];
const verdict=(p,a)=>{const q=a/p,em=(v,c)=>`<em style="--c:var(--${c})">${x(v)}</em>`;return q>=1.25?X.above(em(q,'hot')):q<=.8?X.below(em(1/q,'blue')):X.right};
/* A show up to 2019 has a guess of its own, from earlier years; one before 2010 has none, and stands next to the average of its year. */
function show(t){now=t;const bare=t.length<8,m=Math.max(t[5],t[6]),l={genre:X.genre,source:X.from(t[3]),studio:X.studio(stu(t[4])),franchise:X.franchise,people:X.people},v=t.slice(7),base=t[5]/10**(v.reduce((a,b)=>a+b,0)/100);
  $('out').innerHTML=`<div class="who">${cover(coverOf(t),brief(t))}<div><h2>${esc(title(t))}</h2><p>${esc(X.sub(second(t),t[2]))}</p></div>${logo(t[4])}</div>
  <div class="duel">${[[bare?X.typical:X.expected,t[5],'blue'],[X.actual,t[6],'hot']].map(([w,q,c])=>`<div><span>${w}</span><span class="bar"><i style="--w:${q/m*72}%;--c:var(--${c})"></i><b>${X.short(q)}</b></span></div>`).join('')}</div>
  <p id="verdict">${bare?X.timesAverage(`<em style="--c:var(--${t[6]<t[5]?'blue':'hot'})">${x(t[6]/t[5])}</em>`):verdict(t[5],t[6])}</p>
  ${bare?'':`<div class="why"><div>${tag('crowd',X.average(t[2]))}<span></span><b>${X.short(base)}</b></div>${P.parts.map((q,i)=>`<div>${tag(CLUE[q],esc(l[q]))}${pm(v[i],50)}<b>${(10**(v[i]/100)).toFixed(1)}×</b></div>`).join('')}</div>`}${t[2]>2019?'':`<p class="when">${bare?X.tooEarly:X.earlier(t[2])}</p>`}`;
  $('picks').innerHTML=PICKS.map((q,i)=>`<button type="button" data-p="${i}" aria-pressed="${q===t}" aria-label="${esc(title(q))}">${cover(coverOf(q),brief(q))}</button>`).join('');drawCloud()}
$('picks').onclick=e=>{const b=e.target.closest('[data-p]');if(b){const s=$('picks').scrollLeft;show(PICKS[b.dataset.p]);$('picks').scrollLeft=s}};
$('any').onclick=()=>{const w=T.filter(t=>t[6]>15e4);show(w[Math.floor(Math.random()*w.length)])};
const flat=s=>s.normalize('NFKC').toLowerCase().replace(/[\s·・:：!！?？~～\-]/g,'');
/* Search: every show of the study, by any name it is known by. The older shows and the further names load when the search is first used. */
let ALL=T,ALSO=[],OUT=[],SAME=new Map(),index=[],hits=[],asked=false;
const NTH='一二三四五六七八九',fold=s=>[...s.normalize('NFKD').replace(/[\u0300-\u036f]/g,'').normalize('NFC').toLowerCase()].map(c=>c==='×'?'x':c>='ァ'&&c<='ヶ'?String.fromCharCode(c.charCodeAt(0)-96):SAME.get(c)||c).join('').replace(/[\s\p{P}\p{S}]/gu,'').replace(/第(.)[季期]/g,(m,c)=>`第${NTH.indexOf(c)+1||c}季`);
const short=s=>/^[\x20-\x7f’]+$/.test(s)?s.split(/[\s:;.\-]+/).map(w=>w[0]||'').join('').toLowerCase():'';
const entry=(names,also='')=>{const [own_='',series='']=also.split('||');return [...[...names,...own_.split('|')].map(s=>[s,3]),...series.split('|').map(s=>[s,2])].filter(e=>e[0]).map(([s,most])=>[fold(s),s,short(s),/[a-z]/i.test(s)?' '+s.split(/[\s:;.,/\-]+/).map(fold).join(' '):'',most]).filter(e=>e[0])};
const learn=()=>{index=ALL.map((t,i)=>entry([t[0],t[1],...N.titles[i]],ALSO[i]))};learn();
const CJK=/[^\x00-\u024f]/,pieces=s=>{const k=CJK.test(s)?2:3,o=new Set();for(let i=0;i+k<=s.length;i++)o.add(s.slice(i,i+k));return o};
/* 3 the very name, 2 a part of it or the name of its series, and the name closest to what was typed; a few letters have to begin a word */
const exact=(names,q,typed='')=>{let best=[0],close=0;for(const [s,w,a,words,most] of names){const v=s===q||a.length>2&&a===q?most:(q.length<5&&!CJK.test(q)&&words?words.includes(' '+q)||s.startsWith(q):s.includes(q))?2:0,c=(typed&&w.toLowerCase().includes(typed)?1e3:0)-s.length;if(v&&(v>best[0]||v===best[0]&&c>close)){best=[v,w];close=c}}return best};
/* a differently worded name: the share of pieces in common */
const alike=(names,q,p,typed)=>{let best=[0];for(const [s,w] of names){if(CJK.test(s)!==CJK.test(q))continue;const r=pieces(s);let k=0;for(const c of p)if(r.has(c))k++;const v=k<2?0:k/p.size*.6+2*k/(p.size+r.size)*.4+[...typed].filter(c=>w.includes(c)).length/1e4;if(v>best[0])best=[v,w]}return best};
/* a short form made of characters of the name, in order: two from its start, more from anywhere if close together */
const brevity=(names,q)=>{let best=[0];for(const [s,w] of names){if(!CJK.test(s))continue;for(let a=s.indexOf(q[0]);a>=0;a=q.length>2?s.indexOf(q[0],a+1):-1){if(a&&q.length<3)break;let i=0,e=a;for(;e<s.length&&i<q.length;e++)if(s[e]===q[i])i++;if(i<q.length)break;const v=q.length<3?1:q.length/(e-a);if(v>best[0])best=[v,w]}}return best};
function find(text){const q=fold(text),typed=text.trim().toLowerCase();if(!q)return null;const lone=q.length<2&&!CJK.test(q);
  const run=(f,min)=>index.map((names,i)=>[...f(names),ALL[i]]).filter(h=>h[0]>min).sort((a,b)=>b[0]-a[0]||b[2][6]-a[2][6]);
  const found=run(e=>exact(e,q,typed),lone?2:0),other=OUT.map(o=>[...exact(o.names,q),o]).filter(o=>o[0]>(lone||found.length>3?2:0)).sort((a,b)=>b[0]-a[0]||b[2][5]-a[2][5]);
  const first=other[0]?.[0]===3&&!(found[0]?.[0]===3&&found[0][2][6]>other[0][2][5]);
  /* little by that name: the nearest others too, and short forms if all of it is little known */
  let near=[];if(!lone&&!first&&found.length<3&&!found.some(h=>h[0]===3)){const p=pieces(q);if(p.size>1)near=run(e=>alike(e,q,p,typed),.5);if(!near.length&&CJK.test(q)&&q.length>1&&q.length<6&&!found.some(h=>h[2][6]>1e5))near=run(e=>brevity(e,q),.3);near=near.filter(h=>!found.some(f=>f[2]===h[2])).slice(0,4)}
  if(lone&&!found.length&&!other.length)return null;
  return {q,first,near,found:found.slice(0,8),out:other.slice(0,first||found.length||near.length?1:3).map(o=>o[2])}}
function look(){const r=find($('q').value);hits=r?[...r.found,...r.near].map(h=>h[2]):[];if(!r){$('hits').innerHTML='';return}
  const seen=t=>fold(title(t)),out=r.out.map(o=>`<li class="say"><b>${esc(own([o[1],o[2]],o[0]))}</b> ${X.out[o[3]]}</li>`).join('');
  const row=([v,w,t],i)=>`<li><button type="button" data-h="${i}">${cover(coverOf(t),'')}<span>${esc(X.sub(title(t),t[2]))}${seen(t).includes(fold(w))||seen(t).includes(r.q)?'':`<small>${esc(w)}</small>`}</span></button></li>`;
  $('hits').innerHTML=(r.first?out:'')+r.found.map(row).join('')+(r.near.length?`<li class="say">${X.near}</li>`+r.near.map((h,i)=>row(h,i+r.found.length)).join(''):'')+(r.first?'':out)||`<li class="say">${asked&&ALL===T?X.wait:X.none}</li>`}
function more(){if(asked)return;asked=true;const e=document.createElement('script');e.src='search.js';
  e.onload=()=>{const M=window.MORE;const to=[...M.same[1]];[...M.same[0]].forEach((c,i)=>SAME.set(c,to[i]));ALSO=M.also;M.titles.forEach(t=>at.set(t,at.size));N.titles.push(...M.names);N.covers.push(...M.covers);ALL=[...T,...M.titles];OUT=M.out;for(const o of OUT)o.names=entry(o.slice(0,3),o[4]);learn();if($('q').value)look()};
  e.onerror=()=>{e.remove();asked=false};document.head.append(e)}
$('q').onfocus=more;$('q').oninput=()=>{more();look()};
const choose=i=>{if(!hits[i])return;show(hits[i]);$('q').value='';$('hits').innerHTML='';hits=[]};
$('hits').onclick=e=>{const b=e.target.closest('[data-h]');if(b)choose(b.dataset.h)};
$('q').onkeydown=e=>{if(e.isComposing)return;if(e.key==='Enter')choose(0);if(e.key==='Escape')$('hits').innerHTML=''};
document.addEventListener('click',e=>{if(!e.target.closest('.find'))$('hits').innerHTML=''});

/* all shows */
let cloud=[];
const wide=s=>[...s].reduce((a,c)=>a+(c>'\u2e80'?14.5:7.8),0);
function drawCloud(){const s=$('cloud'),w=s.clientWidth,h=s.clientHeight;if(!w)return;const l=46,b=h-50,lo=L(3e3),hi=L(4.6e6),lx=L(4e3),hx=L(2.8e6),X0=v=>l+(L(Math.min(2.8e6,Math.max(v,4e3)))-lx)/(hx-lx)*(w-l-8),Y=v=>b-(L(Math.max(v,3e3))-lo)/(hi-lo)*(b-26);
  let o='';for(const v of [1e4,1e5,1e6])o+=`<path d="M${l} ${Y(v)}H${w}" stroke="var(--line)"/><text x="${l-8}" y="${Y(v)+5}" text-anchor="end">${X.short(v)}</text><text x="${X0(v)}" y="${b+22}" text-anchor="middle">${X.short(v)}</text>`;
  o+=`<text x="${l}" y="12">${X.actualAxis}</text><text x="${w}" y="${b+44}" text-anchor="end">${X.expectedAxis}</text>`;
  cloud=T.map(t=>[X0(t[5]),Y(t[6]),t]);o+=`<g fill="var(--blue)" fill-opacity=".34">${cloud.map(c=>`<circle cx="${c[0].toFixed(1)}" cy="${c[1].toFixed(1)}" r="${w<600?3.6:4.8}"/>`).join('')}</g><path d="M${X0(4e3)} ${Y(4e3)}L${X0(2.8e6)} ${Y(2.8e6)}" stroke="var(--ink)" stroke-width="1.5" stroke-dasharray="6 5"/>`;
  const box=[],put=(c,txt)=>{const tw=wide(txt)+8;for(const [ax,dx,dy] of [['start',12,5],['end',-12,5],['middle',0,-13],['middle',0,24]]){const x0=ax==='start'?c[0]+dx:ax==='end'?c[0]+dx-tw:c[0]-tw/2,r=[x0,c[1]+dy-13,x0+tw,c[1]+dy+5];if(r[0]<l||r[2]>w||r[1]<14||box.some(q=>q[0]<r[2]&&q[2]>r[0]&&q[1]<r[3]&&q[3]>r[1]))continue;box.push(r);return `<text class="in" x="${c[0]+dx}" y="${c[1]+dy}" text-anchor="${ax}" paint-order="stroke" stroke="var(--bg)" stroke-width="4" stroke-linejoin="round">${esc(txt)}</text>`}return ''};
  const own_=cloud.find(c=>c[2]===now),sel=own_||now.length>7&&[X0(now[5]),Y(now[6]),now],rest=PICKS.slice(0,w<600?4:9).filter(t=>t!==now).map(t=>cloud.find(c=>c[2]===t));
  for(const c of sel?[sel,...rest]:rest)box.push([c[0]-9,c[1]-9,c[0]+9,c[1]+9]);
  o+=`<g fill="var(--hot)" stroke="var(--bg)" stroke-width="2">${rest.map(c=>`<circle cx="${c[0]}" cy="${c[1]}" r="6.5"/>`).join('')}${sel?`<circle cx="${sel[0]}" cy="${sel[1]}" ${own_?'r="10"':'r="8" fill="var(--bg)" stroke="var(--hot)" stroke-width="4"'}/>`:''}</g>`+(sel?put(sel,brief(now)):'')+rest.map(c=>put(c,brief(c[2]))).join('');s.innerHTML=o}
const near=e=>{const b=$('cloud').getBoundingClientRect(),px=e.clientX-b.left,py=e.clientY-b.top;let best=null,d=260;for(const c of cloud){const q=(c[0]-px)**2+(c[1]-py)**2;if(q<d){d=q;best=c[2]}}return best};
$('cloud').onclick=e=>{const t=near(e);if(t){show(t);if(innerWidth<=820)$('show').scrollIntoView({block:'center'})}};

/* hits, and the wall of studios */
const F=Object.fromEntries(D.factors.rows.map(f=>[f.factor,f])),lo=L(.25),hi=L(4.2),pos=v=>(L(Math.min(4.2,Math.max(.25,v)))-lo)/(hi-lo)*100;
const axis='<div><span></span><div class="ax">'+[[.25,'¼×'],[.5,'½×'],[1,'1×'],[2,'2×'],[4,'4×']].map(([v,t])=>`<span style="left:${pos(v)}%">${t}</span>`).join('')+'</div><b></b></div>';
const dots=fs=>fs.map(f=>{const [m,a,b]=f.ratio;return `<div data-t="${esc(X.range(name(f.factor),m,a,b,n(f.titles)))}"><span>${esc(name(f.factor))}</span><div class="pl" style="--one:${pos(1)}%;--a:${pos(a)}%;--w:${pos(b)-pos(a)}%;--m:${pos(m)}%;--c:var(--${a>1?'blue':b<1?'hot':'soft'})"><i></i><em></em></div><b>${m.toFixed(1)}×</b></div>`}).join('')+axis;
const by=(a,b)=>b.ratio[0]-a.ratio[0],G=D.factors.rows.filter(f=>f.kind==='genre').sort(by),ST=D.studios;
const MIX=[[s=>s.original,'light-dark(#b9d6ee,#2f4a78)','light-dark(#13253c,#edf2fb)'],[s=>s['from shounen manga']+s['from seinen manga']+s['from shoujo or josei manga']+s['from 4-koma manga'],'var(--blue)','light-dark(#fff,#0c1428)'],[s=>s['from light novel'],'var(--hot)','light-dark(#fff,#0c1428)'],[s=>s['from web manga'],'light-dark(#123f73,#9cc6f2)','light-dark(#fff,#0c1428)']];
MIX.push([s=>100-MIX.slice(0,4).reduce((a,q)=>a+q[0](s),0),'light-dark(#e3e8ee,#26314f)','light-dark(#13253c,#edf2fb)']);
const tile=s=>{const i=ST.indexOf(s),best=own(N.studios[i],s.best).replace(/: (Kimetsu|Brotherhood|Lelouch).*| FULLMETAL ALCHEMIST$|（.*）$/,'');return `<div data-t="${esc(X.range(stu(s.studio),...s.ratio,s.titles))}">${logo(s.studio)}<div>${cover(N.best[i],best)}<p><b>${s.ratio[0].toFixed(1)}×</b>${LOGO[s.studio]?`<span class="nm">${esc(stu(s.studio))}</span>`:''}<span>${esc(best)}</span></p></div></div>`};
const card=(e,top,below)=>`<figure>${cover(e[3],said(e))}<figcaption>${top?`<b>${top}</b>`:''}${below||''}</figcaption></figure>`;
function sections(){
  $('alone').innerHTML=[['predict',X.all,P.all.r2,1],...Object.entries(P.alone).map(([q,v])=>[CLUE[q],X.clue[q],v.r2]).sort((a,b)=>b[2]-a[2])].map(([k,t,v,h])=>`<div class="row">${tag(k,h?`<b>${t}</b>`:t)}<span class="bar"><i style="--w:${v/.55*100}%;--c:var(--${h?'hot':'blue'})"></i><b>${Math.round(v*100)}%</b></span></div>`).join('');
  $('skey').innerHTML=MIX.map((q,i)=>`<span><i style="--c:${q[1]}"></i>${X.mix[i]}</span>`).join('');
  $('mix').innerHTML='<div class="stack">'+D.change.map(c=>`<b>${c.period}</b><div class="st">${MIX.map((q,i)=>{const v=q[0](c.share);return `<i style="--w:${v}%;--c:${q[1]};--t:${q[2]}" data-t="${X.share(X.mix[i],Math.round(v),n(c.titles))}">${v>=8?Math.round(v)+'%':''}</i>`}).join('')}</div>`).join('')+'</div>';
  $('srcEx').innerHTML=[X.original,...D.factors.rows.filter(f=>f.kind==='source'&&f.factor!=='from other').sort(by).map(f=>f.factor)].map((k,i)=>card(EX.source[i?k:'original'],i?name(k):k,esc(said(EX.source[i?k:'original'])))).join('');
  $('src').innerHTML=dots(D.factors.rows.filter(f=>f.kind==='source'&&f.factor!=='from other').sort(by));
  $('gup').innerHTML=dots(G.filter(f=>f.ratio[1]>1).slice(0,9));$('gdown').innerHTML=dots(G.filter(f=>f.ratio[2]<1).reverse().slice(0,9));
  $('wall').innerHTML=ST.filter(s=>s.ratio[1]>1).slice(0,12).map(tile).join('');$('low').innerHTML=ST.filter(s=>s.ratio[2]<1).reverse().map(tile).join('');
  $('tab').innerHTML=`<thead><tr>${X.table.map(t=>`<th>${t}</th>`).join('')}</tr></thead><tbody>`+ST.map(s=>`<tr><td>${esc(stu(s.studio))}<td>${s.titles}<td>${s.ratio[0].toFixed(2)}×<td>${s.ratio[1].toFixed(2)}–${s.ratio[2].toFixed(2)}</tr>`).join('');
  $('lk').innerHTML=`<div class="h"><span></span>${tag('star',X.score)}${tag('crowd',X.audience)}</div>`+['Gag Humor','Iyashikei','sequel','Adult Cast','Drama','Detective','Martial Arts','Harem','Horror','Ecchi'].map(q=>F[q]).sort((a,b)=>b.score[0]-a.score[0]).map(f=>{const v=f.score[0],w=Math.abs(v)/1.15*50,sure=f.ratio[1]>1||f.ratio[2]<1,sign=v>0?'+':'−';return `<div data-t="${esc(X.liked(name(f.factor),sign+Math.abs(v),...f.ratio))}"><span>${esc(name(f.factor))}</span><span class="pm"><i style="--l:${v<0?50-w:50}%;--w:${w}%;--c:var(--${v<0?'hot':'blue'})"></i><s style="${v<0?`right:${50+w}%`:`left:${50+w}%`}">${sign}${Math.abs(v).toFixed(1)}</s></span><span><b${sure?'':' class="un"'}>${f.ratio[0].toFixed(1)}×</b></span></div>`}).join('');
  quality();leaders();rises();$('steps').innerHTML=[D.sample.anime,...D.sample.steps.map(s=>s.left)].map((v,i)=>`<div class="row"><span>${X.steps[i]}</span><span class="bar"><i style="--w:${v/D.sample.anime*82}%;--c:var(--blue)"></i><b>${n(v)}</b></span></div>`).join('')}

/* good or bad */
const row=(t,v,m,l,c='blue')=>`<div class="row"><span>${t}</span><span class="bar"><i style="--w:${v/m*82}%;--c:var(--${c})"></i><b>${l}</b></span></div>`;
function quality(){const Q=D.sequels,S=D.score,B=D.beliefs;
  $('k2').innerHTML=[['blue',X.audience],['hot',X.mScore]].map(([c,t])=>`<span><i style="--c:var(--${c})"></i>${t}</span>`).join('');
  $('both').innerHTML=[['predict',X.all,P.all.r2,S.r2],...Object.keys(S.alone).sort((a,b)=>P.alone[b].r2-P.alone[a].r2).map(q=>[CLUE[q],X.clue[q],P.alone[q].r2,S.alone[q]])].map(([k,t,a,b])=>`<div>${tag(k,t)}<div>${[[a,'blue'],[b,'hot']].map(([v,c])=>`<span class="bar"><i style="--w:${v/.55*100}%;--c:var(--${c})"></i><b>${Math.round(v*100)}%</b></span>`).join('')}</div></div>`).join('');
  for(const k of ['seen_not_liked','liked_not_seen'])$(k).innerHTML=EX[k].map(e=>card(e,e[5].toFixed(1),esc(said(e)))).join('');
  for(const k of ['crash','recover'])$(k).innerHTML=EX[k].map(([a,b])=>`<figure>${cover(a[3],said(a),'old')}${cover(b[3],said(b))}<figcaption><b>${a[5].toFixed(1)} → ${b[5].toFixed(1)}</b>${esc(said(b))}</figcaption></figure>`).join('');
  $('keep').innerHTML=row(X.nth(1),100,100,'100%','soft')+Q.season.map(s=>row(X.nth(s.season),s.of_first,100,s.of_first+'%')).join('');
  $('wait').innerHTML=Q.wait.map((w,i)=>row(X.waits[i],w.kept,100,`${w.kept}% <small>${X.points(signed(w.score))}</small>`)).join('');
  const line=(k,f)=>{const [r,a,b]=f.ratio,[s,c,d]=f.score;return `<div data-t="${esc(X.belief(X.beliefs[k],x(r),a,b,signed(s),signed(c),signed(d)))}"><span>${X.beliefs[k]}</span>${pm(L(r)*100,25)}<b${a>1||b<1?'':' class="un"'}>${r.toFixed(1)}×</b>${pm(s,.5)}<b${c>0||d<0?'':' class="un"'}>${signed(s)}</b></div>`};
  $('bel').innerHTML=`<div class="h"><span></span>${tag('crowd',X.audience)}<b></b>${tag('star',X.mScore)}<b></b></div><h3>${X.belA}</h3>`+['new studio','new director','wait doubled'].map(k=>line(k,Q.factors[k])).join('')+`<h3>${X.belB}</h3>`+['twice the workload','long title','first-time director','well-known voices','14 to 26 episodes','more than 26 episodes','rated 17+','several studios'].map(k=>line(k,B[k])).join('')}

/* studios over the years */
const BY=new Map(H.map(h=>[h.studio,h])),years=h=>Object.entries(h.audience).map(([y,v])=>[+y,v]),edge=h=>{const v=years(h);return [v[0],v[v.length-1]].map(q=>10**q[1])};
const PAIRS=[['Wit Studio','MAPPA'],['ufotable','Gonzo'],['Kyoto Animation',''],['TMS Entertainment','Studio Deen'],['Bones','Madhouse'],['A-1 Pictures','CloverWorks']];
let A=PAIRS[0][0],B=PAIRS[0][1],mode='audience',SHOWS=null,spots=[],picked=null;
/* A line breaks where a studio has too few shows to say anything. */
const path=(v,X0,Y)=>v.map(([y,q],i)=>`${i&&y-v[i-1][0]===1?'L':'M'}${X0(y).toFixed(1)} ${Y(q).toFixed(1)}`).join('');
const spark=h=>{const v=years(h),X0=y=>(y-2000)/25*200,Y=q=>58-(Math.max(-1.3,Math.min(1.2,q))+1.3)/2.5*54;return `<svg viewBox="0 0 200 62" preserveAspectRatio="none" aria-hidden="true"><path d="M0 ${Y(0)}H200" stroke="var(--soft)" stroke-width="1" vector-effect="non-scaling-stroke" opacity=".6"/><path d="${path(v,X0,Y)}" fill="none" stroke="var(--blue)" stroke-width="3" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/></svg>`};
const RISE={mUp:H.filter(h=>h.trend?.[1]>1).sort((a,b)=>b.trend[0]-a.trend[0]),mDown:H.filter(h=>h.trend?.[2]<1).sort((a,b)=>edge(b)[0]-edge(a)[0]),mTop:H.filter(h=>h.trend&&h.trend[1]<=1&&h.trend[2]>=1&&h.last>=2023&&+edge(h)[1].toFixed(1)>=2).sort((a,b)=>edge(b)[1]-edge(a)[1])};
function rises(){for(const [id,l] of Object.entries(RISE))$(id).innerHTML=l.map(h=>{const [a,b]=edge(h),v=years(h);return `<button type="button" data-s="${esc(h.studio)}"><b>${esc(stu(h.studio))}</b>${spark(h)}<span>${times(a)} → ${times(b)}</span> <small>${v[0][0]}–${v[v.length-1][0]}</small></button>`}).join('')}
function leaders(){$('eras').innerHTML=D.leaders.map(p=>`<div><h3>${p.period}</h3><ol>${p.studios.map((s,i)=>{const t=`${i?'':ic('crown')}<span>${esc(stu(s.studio))}</span><b>${s.ratio.toFixed(1)}×</b>`;return `<li>${BY.has(s.studio)?`<button type="button" data-s="${esc(s.studio)}">${t}</button>`:`<div>${t}</div>`}</li>`}).join('')}</ol></div>`).join('')}
const label=s=>own([s[6]||s[0],s[7]||s[0]],s[0]);
function drawStudios(){const s=$('exp'),w=s.clientWidth,h=s.clientHeight;if(!w||!SHOWS)return;
  const au=mode==='audience',l=au?46:36,b=h-26,both=[A,B].filter(Boolean).map(q=>BY.get(q)),start=Math.min(2015,...both.map(q=>q.first-q.first%5)),X0=y=>l+14+(y-start)/(2025.6-start)*(w-l-26);
  const values=SHOWS.filter(q=>both.some(k=>q[5].includes(H.indexOf(k)))).map(q=>au?q[3]/100:(q[4]||0)/100),lo=Math.max(au?-1.7:-2.5,Math.min(-.4,...values)-.1),hi=Math.max(.6,...values)+.2,small=w<600,Y=v=>b-(Math.max(lo,Math.min(hi,v))-lo)/(hi-lo)*(b-14);
  let o=(au?[[.1,'0.1×'],[1,'1×'],[10,'10×'],[100,'100×']].map(([v,t])=>[L(v),t]):[-2,-1,0,1,2].map(v=>[v,signed(v,0)])).filter(([v])=>v>=lo&&v<=hi).map(([v,t])=>`<path d="M${l} ${Y(v)}H${w}" stroke="var(--${v?'line':'soft'})"${v?'':' stroke-width="1.5"'}/><text x="${l-8}" y="${Y(v)+5}" text-anchor="end">${t}</text>`).join('');
  for(const y of [2000,2005,2010,2015,2020,2025].filter(y=>y>=start&&(!small||start>2005||y%10===0)))o+=`<text x="${X0(y)}" y="${b+22}" text-anchor="middle">${y}</text>`;
  spots=[];const box=[],text=[];
  [[B,'hot'],[A,'blue']].forEach(([st,c])=>{if(!st)return;const i=H.indexOf(BY.get(st)),mine=SHOWS.filter(q=>q[5].includes(i)&&(au||q[4]!==null)),count={},seen={};for(const q of mine)count[q[1]]=(count[q[1]]||0)+1;
    const own_=mine.map(q=>{const k=seen[q[1]]=(seen[q[1]]||0)+1,off=(k-.5)/count[q[1]]-.5;return {q,c,x:X0(q[1]+off*.8),y:Y((au?q[3]:q[4])/100)}});spots.push(...own_);
    o+=`<g fill="var(--${c})" fill-opacity=".38">${own_.map(p=>`<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${small?4:5}"/>`).join('')}</g>`;
    const d=path(Object.entries(BY.get(st)[mode]).map(([y,v])=>[+y,v]),X0,Y);o+=`<path d="${d}" fill="none" stroke="var(--bg)" stroke-width="7" stroke-linejoin="round"/><path d="${d}" fill="none" stroke="var(--${c})" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>`});
  /* names: the chosen dot, then the highest dots of each studio, one per franchise */
  const hit=r=>box.some(z=>z[0]<r[2]&&z[2]>r[0]&&z[1]<r[3]&&z[3]>r[1]),put=p=>{const t=label(p.q),tw=wide(t)+6,me=[p.x-8,p.y-8,p.x+8,p.y+8];if(hit(me))return false;for(const [an,dx,dy] of [['start',11,5],['end',-11,5],['middle',0,-12],['middle',0,22]]){const x0=an==='start'?p.x+dx:an==='end'?p.x+dx-tw:p.x-tw/2,r=[x0,p.y+dy-13,x0+tw,p.y+dy+5];if(r[0]<l||r[2]>w+4||r[1]<0||hit(r))continue;box.push(r,me);text.push(`<circle cx="${p.x}" cy="${p.y}" r="7" fill="var(--${p.c})" stroke="var(--bg)" stroke-width="2"/><text class="in" x="${p.x+dx}" y="${p.y+dy}" text-anchor="${an}" paint-order="stroke" stroke="var(--bg)" stroke-width="4" stroke-linejoin="round">${esc(t)}</text>`);return true}return false};
  const pick=spots.find(p=>p.q===picked);if(pick)put(pick);
  for(const c of ['blue','hot']){let k=0;const used=[];for(const p of spots.filter(p=>p.c===c).sort((a,b)=>a.y-b.y)){if(k>=(small?2:4))break;const f=flat(p.q[0]).slice(0,7);if(used.includes(f)||wide(label(p.q))>(small?170:250))continue;if(put(p)){k++;used.push(f)}}}
  s.innerHTML=o+text.join('')}
const about=st=>{const h=BY.get(st),v=years(h).map(([y,q])=>[y,10**q]),s=Object.entries(h.score),top=v.reduce((a,b)=>b[1]>a[1]?b:a),i=H.indexOf(h),best=SHOWS.filter(q=>q[5].includes(i)).sort((a,b)=>b[3]-a[3])[0];
  if(mode==='score'&&!s.length)return X.few();
  return mode==='audience'?X.path(h.titles,times(v[0][1]),v[0][0],times(v[v.length-1][1]),v[v.length-1][0],times(top[1]),top[0],esc(label(best)),times(10**(best[3]/100))):X.pathS(h.titles,signed(s[0][1]),s[0][0],signed(s[s.length-1][1]),s[s.length-1][0])};
const strip=st=>{const i=H.indexOf(BY.get(st)),used=[];return SHOWS.map((q,k)=>[q,k]).filter(([q])=>q[5].includes(i)).sort((a,b)=>b[0][3]-a[0][3]).filter(([q])=>{const f=flat(q[0]).slice(0,7);return !used.includes(f)&&used.push(f)}).slice(0,B?6:10).sort((a,b)=>a[0][1]-b[0][1]).map(([q,k])=>`<button type="button" data-k="${k}">${cover(q[8],label(q))}<b>${times(10**(q[3]/100))}</b> <small>${q[1]}</small><span>${esc(label(q))}</span></button>`).join('')};
function studios(){const list=H.map(h=>h.studio).sort((a,b)=>stu(a).localeCompare(stu(b),CODE[lang])),opt=on=>list.map(s=>`<option value="${esc(s)}"${s===on?' selected':''}>${esc(stu(s))}</option>`).join('');
  $('sA').innerHTML=opt(A);$('sB').innerHTML=`<option value="">${X.nobody}</option>`+opt(B);
  $('pairs').innerHTML=PAIRS.map((p,i)=>`<button class="pill" type="button" data-p="${i}" aria-pressed="${p[0]===A&&p[1]===B}">${esc(p[1]?X.and(stu(p[0]),stu(p[1])):stu(p[0]))}</button>`).join('');
  for(const b of $('seg').children)b.setAttribute('aria-pressed',b.dataset.m===mode);
  $('expP').innerHTML=mode==='audience'?X.expP:X.expS;
  if(!SHOWS)return load();
  const i=PAIRS.findIndex(p=>p[0]===A&&p[1]===B);$('tale').innerHTML=i<0?'':`<p>${X.tales[i]}</p>`;
  $('best').className=B?'pairs2':'';$('best').innerHTML=[A,B].filter(Boolean).map((s,k)=>`<div><h3 style="--c:var(--${k?'hot':'blue'})">${esc(stu(s))}</h3><p class="note">${about(s)}</p><div class="strip">${strip(s)}</div></div>`).join('');drawStudios()}
/* The list of all shows is only fetched when someone opens the studios. */
function load(){if($('shows'))return;const e=document.createElement('script');e.id='shows';e.src='shows.js';e.onload=()=>{SHOWS=window.SHOWS;studios();aim?.scrollIntoView({behavior:'instant'})};e.onerror=()=>{e.remove();$('tale').textContent=X.failed};document.body.append(e)}
const follow=(a,b)=>{A=a;B=b===a?'':b;picked=null;studios()};
$('sA').onchange=e=>follow(e.target.value,B);$('sB').onchange=e=>follow(A,e.target.value);
$('pairs').onclick=e=>{const p=PAIRS[e.target.closest('[data-p]')?.dataset.p];if(!p)return;const s=$('pairs').scrollLeft;follow(...p);$('pairs').scrollLeft=s};
$('seg').onclick=e=>{if(e.target.dataset.m){mode=e.target.dataset.m;studios()}};
document.querySelector('main').addEventListener('click',e=>{const b=e.target.closest('.minis [data-s],#eras [data-s]');if(b){mode='audience';follow(b.dataset.s,'');$('follow').scrollIntoView()}});
$('best').onclick=e=>{const b=e.target.closest('[data-k]');if(!b)return;picked=SHOWS[b.dataset.k];if(mode==='score'&&picked[4]===null)mode='audience';drawStudios();const r=$('exp').getBoundingClientRect();if(r.top<60||r.bottom>innerHeight)$('exp').scrollIntoView({block:'center'})};
const nearSpot=e=>{const b=$('exp').getBoundingClientRect(),px=e.clientX-b.left,py=e.clientY-b.top;let best=null,d=300;for(const p of spots){const q=(p.x-px)**2+(p.y-py)**2;if(q<d){d=q;best=p}}return best};
$('exp').onclick=e=>{picked=nearSpot(e)?.q||null;drawStudios()};

/* make your own */
let mine='';
const chosen=()=>[...document.querySelectorAll('#fGen :checked')].map(e=>e.value);
function choices(){const first=!$('fSrc').options.length,src=first?'from light novel':$('fSrc').value,st=first?'MAPPA':$('fSt').value,gs=first?['Fantasy','Isekai','Action']:chosen(),opt=(v,t,on)=>`<option value="${esc(v)}"${on?' selected':''}>${esc(t)}</option>`;
  $('fSrc').innerHTML=opt('',X.original,!src)+E.sources.map(s=>opt(s,name(s),s===src)).join('');
  $('fSt').innerHTML=opt('',X.unknown,!st)+Object.keys(E.studios).map(s=>opt(s,stu(s),s===st)).join('');
  $('fGen').innerHTML=E.genres.map((g,i)=>[g,i]).sort(([a],[b])=>name(a).localeCompare(name(b),CODE[lang])).map(([g,i])=>`<label><input type="checkbox" id="g${i}" value="${esc(g)}"${gs.includes(g)?' checked':''}>${esc(name(g))}</label>`).join('')}
function make(){const c=E.coef,V=E.average,src=$('fSrc').value,gs=chosen();
  const part=[(src?c[src]:0)-V.source,c['studio record']*(E.studios[$('fSt').value]||0)-V.studio,gs.reduce((s,g)=>s+c[g],0),c.sequel*$('fSeq').checked-V.sequel];
  const reach=E.level+part.reduce((a,b)=>a+b,0),rd=v=>{const p=10**Math.max(0,Math.floor(L(v))-1);return X.round(Math.round(v/p)*p)},v=10**reach,[a,b]=P.simple_miss_p10_p90.map(m=>10**(reach+m)),pc=E.last_year_members.filter(m=>m<v).length;
  $('est').textContent=rd(v);mine=`<b>${rd(v)}</b><div>`+[src?name(src):X.original,$('fSt').value?stu($('fSt').value):X.unknown,...gs.slice(0,1).map(name)].map(t=>`<span>${esc(t)}</span>`).join('')+'</div>';$('estT').textContent=X.guess(Math.min(99,Math.max(1,pc-1)),rd(a),rd(b));
  const sl=L(300),sh=L(8e6),to=v=>Math.max(0,Math.min(100,(L(v)-sl)/(sh-sl)*100));
  $('scale').innerHTML=`<i style="left:0;right:0;background:var(--track)"></i><i style="left:${to(a)}%;width:${to(b)-to(a)}%;background:var(--blue);opacity:.35"></i><i style="left:calc(${to(v)}% - 9px);width:18px;background:var(--blue)"></i>`+[1e3,1e4,1e5,1e6].map(m=>`<span style="left:${to(m)}%">${X.short(m)}</span>`).join('');
  $('parts').innerHTML=part.map((m,i)=>`<div>${tag(['source','studios','genre','franchise'][i],X.parts[i])}${pm(m*100,50)}<b>${(10**m).toFixed(1)}×</b></div>`).join('')}
document.querySelector('.try').addEventListener('change',make);

/* front page: a picture for each topic, its name, its question, and what is inside */
const links=v=>(INSIDE[v]||[]).map((i,k)=>`<a href="#${i}"><span>${X.inside[v][k]}</span>${ic('more')}</a>`).join('');
function doors(){const fig=(c_,top,below)=>`<figure>${c_}<figcaption><span>${top}</span><b>${below}</b></figcaption></figure>`;
  const seen=['Jujutsu Kaisen','Attack on Titan: Final Season','My Hero Academia Season 5'].map(n_=>T.find(t=>t[0]===n_)),ends=['ufotable','TMS Entertainment','Gonzo'].map(s=>[s,edge(BY.get(s))]);
  const pics={predict:seen.map(t=>fig(cover(coverOf(t),brief(t)),X.guessed(t[6]/t[5]),x(t[6]/t[5])+'×')),
    hits:[['from shounen manga'],['from light novel'],[X.original,1]].map(([k,v],i)=>fig(cover(EX.hits[i][3],said(EX.hits[i])),v?k:name(k),(v||F[k].ratio[0]).toFixed(1)+'×')),
    studios:ends.map(([s,[a,b]],i)=>fig(cover(EX.studios[i][3],said(EX.studios[i])),esc(stu(s)),`${x(a)}→${x(b)}×`)),
    quality:EX.quality.map((e,i)=>fig(cover(e[3],said(e)),X.nth(i+1),e[5].toFixed(1)))};
  const box=(v,q,body,more='')=>`<article class="k-${v}"><div class="pic"><h3><a href="#${v}"><span class="bd">${ic(v)}</span><span>${X['n'+cap(v)]}</span>${ic('go')}</a></h3><p>${q}</p>${body}</div>${more}</article>`;
  $('doors').innerHTML=Object.keys(pics).map(v=>box(v,X['t'+cap(v)],`<div class="trio">${pics[v].join('')}</div><p class="cap">${X.pics[v]}</p>`,`<div class="in">${links(v)}</div>`)).join('')
   +box('make',X.lMake,`<div class="mix">${cover('','?','blank')}<div>${mine}</div></div>`)
   +box('method',X.lMethod,`<div class="mix funnel">${[D.sample.anime,D.sample.steps.at(-1).left,T.length].map((v,i)=>`<div><b>${n(v)}</b><span>${X.funnel[i]}</span></div>`).join('')}</div>`)}

/* views */
let aim=null;for(const k of ['wheel','touchmove','keydown','pointerdown'])addEventListener(k,()=>aim=null,{passive:true});
function go(first){const id=location.hash.slice(1),[to,part]=WHERE[id]||[VIEWS.includes(id)?id:'home'],moved=first||to!==view;view=to;
  if(moved){document.body.className=view==='home'?'home':'sub k-'+view;
    for(const e of document.querySelectorAll('[data-v]'))e.hidden=e.dataset.v!==view;
    const host=$(view==='predict'?'look':'hostHome');if($('show').parentNode!==host)host.append($('show'));
    for(const a of document.querySelectorAll('.top nav a')){const on=a.hash==='#'+view;if(on){a.setAttribute('aria-current','page');const n_=a.parentNode;n_.scrollLeft=a.offsetLeft-n_.offsetLeft-(n_.clientWidth-a.offsetWidth)/2}else a.removeAttribute('aria-current')}
    hide();heading();if(view==='studios')studios();if(view==='home')doors()}
  const behavior=moved?'instant':'smooth';aim=part?$(part):null;
  if(aim)aim.scrollIntoView({behavior});else if(!first||id)scrollTo({top:0,behavior})}
const cap2=v=>'t'+cap(v);
function heading(){document.title=view==='home'?X.title:`${X[cap2(view)]} · ${X.title}`;
  $('toc').innerHTML=links(view);$('toc').hidden=!INSIDE[view];const host=document.querySelector(`.lead[data-v=${view}]`);if(host)host.append($('toc'));
  const i=VIEWS.indexOf(view),to=VIEWS[i+1];$('next').hidden=view==='home';$('end').className=view==='home'?'':'k-'+(to||'home');
  $('next').href='#'+(to||'home');$('next').innerHTML=`<span class="bd">${ic(to||'mark')}</span><span><small>${to?X.next:X.done}</small>${X[to?cap2(to):'doorsH']}</span>${ic('go')}`}
/* The back button may also change ?lang=, and then there is no hashchange. */
addEventListener('popstate',()=>{if(/[?&]lang=/.test(location.search))keep();go()});addEventListener('hashchange',()=>go());
$('up').onclick=()=>{scrollTo({top:0});document.querySelector('.brand').focus({preventScroll:true})};
const far=()=>$('up').classList.toggle('on',scrollY>innerHeight*.8);addEventListener('scroll',far,{passive:true});

/* all words at once */
function speak(l){lang=l;X=TEXT[l];document.documentElement.lang=CODE[l];
  if(l==='zh'&&!$('sc'))document.head.insertAdjacentHTML('beforeend','<link id="sc" rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;500;700&display=swap">');
  for(const e of still)e.innerHTML=X[e.dataset.i];
  $('q').placeholder=X.find;$('q').setAttribute('aria-label',X.find);$('cloud').setAttribute('aria-label',X.cloud);$('exp').setAttribute('aria-label',X.exp);$('up').setAttribute('aria-label',X.up);$('hits').innerHTML='';
  for(const b of $('lang').children)b.setAttribute('aria-pressed',b.dataset.l===l);
  sections();choices();make();show(now);doors();if(view==='studios')studios();heading()}
const keep=()=>{try{const u=new URL(location);u.searchParams.set('lang',lang);history.replaceState(null,'',u)}catch{}};
$('lang').onclick=e=>{const l=e.target.dataset.l;if(!l)return;speak(l);try{localStorage.setItem('lang',l)}catch{}keep()};
speak(lang);go(true);document.documentElement.classList.remove('wait');

const size=new ResizeObserver(()=>{drawCloud();drawStudios();});for(const i of ['cloud','exp'])size.observe($(i));
const point=e=>{const g=e.target.closest?.('[data-t],#cloud,#exp');if(!g)return hide();let t=g.dataset.t;if(g.id==='cloud'){const c=near(e);g.style.cursor=c?'pointer':'';if(!c)return hide();t=X.dot(title(c),c[2],X.short(c[5]),X.short(c[6]))}
  if(g.id==='exp'){const p=nearSpot(e);g.style.cursor=p?'pointer':'';if(!p)return hide();t=X.spot(label(p.q),p.q[1],times(10**(p.q[3]/100)),p.q[4]===null?'':signed(p.q[4]/100),X.short(p.q[2]))}
  tip.textContent=t;tip.style.opacity=1;const w=tip.offsetWidth,h=tip.offsetHeight;tip.style.transform=`translate(${Math.max(8,Math.min(innerWidth-w-8,e.clientX-w/2))}px,${e.clientY-h-16<4?e.clientY+20:e.clientY-h-16}px)`};
addEventListener('pointermove',point);addEventListener('pointerdown',point);
addEventListener('scroll',hide,{passive:true});
}
