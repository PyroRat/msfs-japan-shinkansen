// Runs all tests that need no simulator at the same time: node modul/alle.mjs [NAME]   -> one line per test, the end of the output only when it fails. PYTHON: command for infra/pruef.py and gates_pruef.py
import {spawn} from 'child_process'; import fs from 'fs'; import os from 'os'; import path from 'path';
process.chdir(path.join(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/,'$1')),'..')); const W='modul/japan-shinkansen.wasm',T=fs.mkdtempSync(path.join(os.tmpdir(),'jst-')),PY=process.env.PYTHON||'python',E5='community/japan-shinkansen-tohoku-trains',S='community/japan-shinkansen-sound';
const fp=(place,day,from,mins,env={})=>['node',['modul/fahrplan_test.mjs',W,...place,day,from,mins],{SCHRITT:'4',...env}],TOKYO=['35.6810','139.7670'],OMIYA=['35.9064','139.6239'],NAGOYA=['35.1709','136.8815'],OSAKA=['34.7335','135.5002'],HAKATA=['33.5897','130.4207'];
const ALL={
 pruef:[PY,['infra/pruef.py']], modul:['node',['modul/pruef.mjs',W,...NAGOYA,'60']], efb:['node',['modul/efb_test.mjs',W,...NAGOYA,'60','9',T+'/state.json']],
 tokyo:fp(TOKYO,'1','08:00','15',{TORE:T+'/tokyo.json'}), omiya:fp(OMIYA,'1','08:00','25',{TORE:T+'/omiya.json'}), nagoya:fp(NAGOYA,'1','08:00','15',{TORE:T+'/nagoya.json'}), osaka:fp(OSAKA,'5','17:00','10',{TORE:T+'/osaka.json'}), hakata:fp(HAKATA,'1','18:00','20',{TORE:T+'/hakata.json'}),
 tohoku:['node',['modul/tohoku_test.mjs',W,...TOKYO,'240',E5],{GATES:'40'}], ton:['node',['modul/ton_test.mjs',W,S,...OMIYA,'900','ansage_omiya']], fototool:['node',['modul/fototool_test.mjs',W]],
};
const AFTER={tore:[PY,['infra/gates_pruef.py',...['tokyo','omiya','nagoya','osaka','hakata'].map(x=>T+`/${x}.json`)]]};      // needs the files of the others
const run=([c,a,env={}],name)=>new Promise(r=>{ const t=Date.now(); let out=''; const p=spawn(c,a,{env:{...process.env,PYTHONUTF8:'1',...env}}); p.stdout.on('data',d=>out+=d); p.stderr.on('data',d=>out+=d); p.on('error',e=>{out+=e.message;r(end(-1));}); p.on('close',n=>r(end(n)));
  const end=n=>{ const ok=n===0; console.log(`${ok?'ok    ':'FAILED'} ${name} ${Math.round((Date.now()-t)/1000)} s`); if(!ok)console.log(out.trim().slice(-1500)); return ok; }; });
const want=process.argv[2],todo=Object.entries(ALL).filter(([k])=>!want||k===want),n=Math.max(2,Math.min(6,os.cpus().length-2)); if(!todo.length){console.log('tests: '+Object.keys(ALL).join(' '));process.exit(2);}
let good=true; await Promise.all(Array.from({length:n},async()=>{for(let j;j=todo.shift();)good=await run(j[1],j[0])&&good;})); if(!want)for(const [k,j] of Object.entries(AFTER))good=await run(j,k)&&good;
fs.rmSync(T,{recursive:true,force:true}); process.exit(good?0:1);
