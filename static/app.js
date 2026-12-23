const $=i=>document.getElementById(i);
const n4=v=>Math.abs(v)>0&&Math.abs(v)<1e-4?v.toExponential(3):+v.toFixed(5)+'';
let key='normal',R=null,sim=[],timer=null,hist=[];
try{hist=JSON.parse(localStorage.getItem('peluang')||'[]')}catch(e){}
const save=()=>{try{localStorage.setItem('peluang',JSON.stringify(hist))}catch(e){}$('count').textContent=hist.length?`${hist.length} hasil hitungan akan dirangkum.`:'Belum ada hasil. Tekan Hitung lebih dulu.'};
const icons={normal:'M0 32C35 32 35 3 50 3S65 32 100 32',uniform:'M0 32H20V10H80V32H100',gamma:'M0 32C12 0 25 0 40 15S70 31 100 32',beta:'M0 32C20-8 45 5 100 32',binomial:'M10 34V28M30 34V16M50 34V4M70 34V16M90 34V28',hipergeometrik:'M10 34V14M30 34V4M50 34V18M70 34V28M90 34V32',geometrik:'M10 34V4M30 34V14M50 34V22M70 34V27M90 34V30',poisson:'M10 34V18M30 34V5M50 34V10M70 34V23M90 34V31'};
async function api(url,body){const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const d=await r.json().catch(()=>({}));if(!r.ok)throw Error(d.error||'Server gagal menjawab.');return d}
const field=(i,l,v)=>`<label for="${i}">${l}</label><input id="${i}" type="number" step="any" value="${v}">`;
for(const k in M){const b=document.createElement('button');b.dataset.k=k;b.innerHTML=`<svg viewBox="0 0 100 36" preserveAspectRatio="none" aria-hidden="true"><path d="${icons[k]}"/></svg>${M[k].nama}<small>${M[k].diskrit?'Diskrit':'Kontinu'}</small>`;b.onclick=()=>pick(k);$('menu').append(b)}
function pick(k,v={}){key=k;const m=M[k];document.querySelectorAll('nav button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.k===k));
$('name').textContent=m.nama;$('desc').textContent=m.ket;$('formula').innerHTML=m.rumus;
const modes={le:'P(X ≤ x)',ge:'P(X ≥ x)',bt:'P(x ≤ X ≤ x₂)',...(m.diskrit?{eq:'P(X = x)'}:{})};
$('form').innerHTML=m.params.map(([i,l,d])=>field('p_'+i,l,v[i]??d)).join('')+`<label for="mode">Yang dicari</label><select id="mode">${Object.entries(modes).map(([a,b])=>`<option value="${a}">${b}</option>`).join('')}</select>`+field('x','Nilai x',v.x??m.x)+field('x2','Nilai x₂ (untuk selang)',v.x2??m.x2);
if(modes[v.mode])$('mode').value=v.mode;return hitung()}
const stop=()=>{clearInterval(timer);timer=null;$('run').textContent='Jalankan simulasi'};
const isi=()=>({dist:key,mode:$('mode').value,x:$('x').value,x2:$('x2').value,params:Object.fromEntries(M[key].params.map(([i])=>[i,$('p_'+i).value]))});
let urut=0;
async function hitung(){stop();sim=[];const no=++urut,q=isi();R=null;try{const d=await api('/api/hitung',q);if(no!==urut)return;R={...d,q};$('err').textContent='';
$('steps').innerHTML=d.steps.map(s=>`<li>${s}</li>`).join('');$('ans').textContent=`${d.label} = ${n4(d.P)}`;
$('tabel').innerHTML=d.diskrit?'<table><tr><th>k<th>P(X=k)<th>P(X≤k)<th>P(X≥k)</tr>'+d.x.map((k,i)=>`<tr><td>${k}<td>${n4(d.y[i])}<td>${n4(d.cdf[i])}<td>${n4(Math.max(0,1-d.cdf[i]+d.y[i]))}</tr>`).join('')+'</table>':'';
draw('chart',d.y,true);draw('cdf',d.cdf);return d}catch(e){if(no!==urut)return;$('err').textContent=e.message;$('steps').innerHTML=$('ans').textContent=$('chart').innerHTML=$('cdf').innerHTML=$('tabel').innerHTML=''}}
const hit=v=>{const a=+R.q.x,b=+R.q.x2;return{eq:v===a,le:v<=a,ge:v>=a,bt:v>=a&&v<=b}[R.q.mode]};
function draw(id,ys,main){const{x,diskrit:dk}=R,n=x.length,lo=x[0],hi=x[n-1],w=(hi-lo)/(n-1||1),bins=dk?n:40,bw=dk?1:(hi-lo)/40,c=Array(bins).fill(0);
if(main)sim.forEach(v=>{const i=dk?v-lo:Math.floor((v-lo)/bw);if(i>=0&&i<bins)c[i]++});
const h=c.map(q=>sim.length?q/sim.length/bw:0),top=Math.max(...ys,...(main?h:[]))*1.08||1;
const X=v=>30+(dk?(v-lo+.5)/n:(v-lo)/(hi-lo))*650,Y=v=>265-v/top*245,cw=650/bins;
let o=`<path d="M30 265H680M30 265V15" stroke="var(--line)"/><text x="34" y="14">${n4(top)}</text>`;
if(dk)x.forEach((k,i)=>{o+=`<rect x="${X(k)-325/n*.8}" y="${Y(ys[i])}" width="${650/n*.8}" height="${265-Y(ys[i])}" fill="var(${hit(k)?'--hot':'--line'})"/>`;if(main&&sim.length)o+=`<rect x="${X(k)-130/n}" y="${Y(h[i])}" width="${260/n}" height="${265-Y(h[i])}" fill="var(--sim)"/>`});
else{if(main){x.forEach((v,i)=>{if(hit(v))o+=`<path d="M${X(v)} 265V${Y(ys[i])}" stroke="var(--hot)" stroke-width="${650/n+.5}" opacity=".4"/>`});
if(sim.length)h.forEach((v,i)=>o+=`<rect x="${30+i*cw+1}" y="${Y(v)}" width="${cw-2}" height="${265-Y(v)}" fill="var(--sim)" opacity=".55"/>`)}
o+=`<polyline fill="none" stroke="var(--ink)" stroke-width="2.5" points="${x.map((v,i)=>X(v)+','+Y(ys[i])).join(' ')}"/>`}
for(let i=0;i<=5;i++){const v=dk?Math.round(lo+(hi-lo)*i/5):lo+(hi-lo)*i/5;o+=`<text text-anchor="middle" x="${X(v)}" y="285">${+v.toFixed(2)}</text>`}
$(id).innerHTML=o}
function catat(){if(!R)return;const t=`${M[R.q.dist].nama} ${JSON.stringify(R.q.params)}: ${R.label} = ${n4(R.P)}; E(X)=${n4(R.mean)}`;hist=hist.filter(h=>h!==t).concat(t).slice(-20);save()}
$('calc').onclick=async()=>{if(await hitung())catat()};
$('run').onclick=async()=>{if(timer)return stop();if(!R)return;const cur=R;let s;$('run').disabled=true;try{s=(await api('/api/simulasi',cur.q)).sampel}catch(e){$('err').textContent=e.message}$('run').disabled=false;if(!s||R!==cur)return;
stop();sim=[];$('run').textContent='Jeda';
timer=setInterval(()=>{sim.push(...s.slice(sim.length,sim.length+50));draw('chart',R.y,true);const n=sim.length;$('stat').textContent=`${n} sampel. Rata-rata ${n4(sim.reduce((a,b)=>a+b,0)/n)} (teori ${n4(R.mean)}). Proporsi kejadian ${n4(sim.filter(hit).length/n)} (teori ${n4(R.P)}).`;if(n>=s.length)stop()},80)};
$('reset').onclick=()=>{stop();sim=[];if(R)draw('chart',R.y,true)};
$('clear').onclick=()=>{hist=[];$('aiOut').textContent='';save()};
$('ai').onclick=async()=>{if(!hist.length){$('aiNote').textContent='Tekan Hitung dulu.';return}$('ai').disabled=true;$('aiNote').textContent='AI sedang menulis…';try{$('aiOut').textContent=(await api('/api/ai',{riwayat:hist.join('\n')})).teks;$('aiNote').textContent='Selesai. Periksa kembali sebelum dipakai.'}catch(e){$('aiNote').textContent=e.message}$('ai').disabled=false};
$('solve').onclick=async()=>{const soal=$('story').value.trim();if(!soal)return;$('solve').disabled=true;$('storyNote').textContent='AI sedang membaca soal…';try{const r=await api('/api/soal',{soal});if(M[r.dist]){if(await pick(r.dist,{...r.params,mode:r.mode,x:r.x,x2:r.x2}))catat()}$('storyNote').textContent=r.alasan||''}catch(e){$('storyNote').textContent=e.message}$('solve').disabled=false};
pick('normal');save();
