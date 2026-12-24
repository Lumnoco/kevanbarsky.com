// How badly /projects freezes while the 3D cards load, in a phone-sized Chrome slowed to a quarter speed.
// Build, serve dist (python3 -m http.server 4401 in dist), then:
//   node scripts/measure-loading.mjs 9484 http://localhost:4401/projects/
// Prints shaders and uploads per card, when each card showed, and every gap between frames over 40 ms.
// The 3D runs in a background worker (KEV-558), which Chrome can't slow down: the gaps are right, but on a phone the cards
// show later than "ready at" says, and shaders and uploads aren't counted.
// Add ?3d=page to load the 3D in the page itself, as browsers without 3D in workers do.
// Single runs vary by about 100 ms: run it a few times, and compare builds in the same session.
import { spawn } from 'node:child_process'; import { mkdtempSync } from 'node:fs'; import { tmpdir } from 'node:os';
const [port,url]=process.argv.slice(2); const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const ch=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',['--headless=new','--use-angle=metal','--remote-debugging-port='+port,'--user-data-dir='+mkdtempSync(tmpdir()+'/pr-'),'about:blank'],{stdio:'ignore'});
let t;for(let i=0;i<60&&!t;i++){await sleep(250);try{t=(await(await fetch(`http://localhost:${port}/json`)).json()).find(x=>x.type==='page')}catch{}}
const ws=new WebSocket(t.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);let id=0;const w=new Map();ws.onmessage=m=>{const d=JSON.parse(m.data);w.get(d.id)?.(d.result)};
const send=(method,params={})=>new Promise(r=>{w.set(++id,r);ws.send(JSON.stringify({id,method,params}))});
await send('Page.enable');await send('Runtime.enable');await send('Emulation.setDeviceMetricsOverride',{width:440,height:956,deviceScaleFactor:3,mobile:true});
await send('Page.addScriptToEvaluateOnNewDocument',{source:`window.__n={};window.__gaps=[];{let l=0;const f=t=>{if(l&&t-l>40)__gaps.push([Math.round(l),Math.round(t-l)]);l=t;requestAnimationFrame(f)};requestAnimationFrame(f);const iv=setInterval(()=>{const c=[...document.querySelectorAll('canvas[data-row]')];c.forEach(x=>{if(x.classList.contains('ready')&&!(x.dataset.row in(window.__r??={})))__r[x.dataset.row]=Math.round(performance.now())})},16)};const P=WebGL2RenderingContext.prototype;for(const f of ['linkProgram','drawElements','drawArrays','bufferData']){const o=P[f];P[f]=function(...a){const s=this.canvas.dataset?.scene||'other';const k=(__n[s]??={});k[f]=(k[f]||0)+1;if(f==='linkProgram'){(k.at??=[]).push(Math.round(performance.now()))}if(f==='bufferData')k.bytes=(k.bytes||0)+(a[1]?.byteLength||0);return o.apply(this,a)}}`});
await send('Emulation.setCPUThrottlingRate',{rate:4});await send('Page.navigate',{url});
// Until every row on screen shows, then a second of drops; 7 s at most.
for(let i=0;i<24;i++){await sleep(250);const d=(await send('Runtime.evaluate',{expression:`document.readyState==='complete'&&[...document.querySelectorAll('canvas[data-row]')].filter(c=>c.getBoundingClientRect().top<innerHeight).every(c=>c.classList.contains('ready'))`,returnByValue:true}))?.result?.value;if(d)break}await sleep(1500);
const v=JSON.parse((await send('Runtime.evaluate',{expression:'JSON.stringify(__n)',returnByValue:true})).result.value);
for(const k in v){const a=v[k].at||[];console.log(k,'shaders',v[k].linkProgram,'from',a[0],'to',a.at(-1),'ms; draws',v[k].drawElements,'MB uploaded',(v[k].bytes/1e6).toFixed(1))}
const g=JSON.parse((await send('Runtime.evaluate',{expression:'JSON.stringify([__gaps,window.__r])',returnByValue:true})).result.value);console.log('ready at',JSON.stringify(g[1]),'\nframe gaps over 40 ms (start,length):',g[0].map(x=>x[0]+':'+x[1]).join(' '),'\ntotal',g[0].reduce((a,x)=>a+x[1],0),'longest',Math.max(0,...g[0].map(x=>x[1])));ws.close();ch.kill();
