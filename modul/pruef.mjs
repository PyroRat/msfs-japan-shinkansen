// Runs the module in node against a stand-in for SimConnect: 60 frames per second of simulated time.
import fs from 'fs';
const [,,file,lat,lon,secs,start]=process.argv; const LA=+lat,LO=+lon,N=+secs*60; let now=1000n*1000000000n, epoch=BigInt(start||1798456200)*1000000000n;
let I,mem,cb,no=100,out='',fds=new Map(),nfd=10; const q=[],ob=new Map(),ev=[],bad=[]; const dv=()=>new DataView(mem.buffer),u8=()=>new Uint8Array(mem.buffer);
const str=p=>{let e=p,b=u8();while(b[e])e++;return Buffer.from(b.slice(p,e)).toString();}; const T=()=>Number(now)/1e9-1000;
const msg=(id,n,f)=>{const b=Buffer.alloc(n);b.writeUInt32LE(n,0);b.writeUInt32LE(id,8);f&&f(b);q.push(b);};
const sizes={1:48,2:24,3:8,4:8,5:8}; let max=0,sets=0,removed=0,created={};
const env={
 SimConnect_Open:(h)=>{dv().setBigUint64(h,1n,true);msg(2,300);return 0;},SimConnect_Close:()=>0,SimConnect_AddToDataDefinition:()=>0,SimConnect_MapClientEventToSimEvent:()=>0,SimConnect_TransmitClientEvent:()=>0,SimConnect_SubscribeToSystemEvent:()=>0,
 SimConnect_CallDispatch:(h,f)=>{cb=I.exports.__indirect_function_table.get(f);return 0;},
 SimConnect_RequestDataOnSimObject:(h,r,d,o)=>{if(o){const p=ob.get(o);if(p)msg(8,64,b=>{b.writeUInt32LE(r,12);b.writeUInt32LE(o,16);b.writeDoubleLE(p.p[0],40);b.writeDoubleLE(p.p[1],48);b.writeDoubleLE(p.p[2],56);});}return 0;},
 SimConnect_CameraGet:()=>{msg(40,96,b=>{b.writeDoubleLE(LA,12);b.writeDoubleLE(LO,20);b.writeDoubleLE(45,28);b.writeInt32LE(2,36);});return 0;},
 fsCameraGet:(ref,p)=>{const v=dv(),F=process.env.KAM; if(F==="aus")return 0; const g=57.29577951308232; const w=F==="rad"?[LO/g,45,LA/g]:F==="lon"?[LO,LA,45]:[LA,LO,45]; w.forEach((x,i)=>v.setFloat64(p+8*i,x,true)); return 1;},
 SimConnect_SetDataOnSimObject:(h,d,o,f,c,n,p)=>{sets++;const x=ob.get(o);if(!x||n!==sizes[d]){bad.push([T(),d,o,n]);return 0;} const v=dv();const a=[...Array(n/8)].map((_,i)=>v.getFloat64(p+8*i,true)); if(a.some(z=>!isFinite(z)))bad.push(['nan',x.t]); if(d===1)x.p=a;else x.v=a[0];return 0;},
 SimConnect_AICreateSimulatedObject:(h,t,p,r)=>{const v=dv(),o=++no,n=str(t);created[n]=(created[n]||0)+1;ob.set(o,{t:n,p:[v.getFloat64(p,true),v.getFloat64(p+8,true),v.getFloat64(p+16,true)*.3048],at:T()});if(n.includes('Ton'))ev.push([T().toFixed(1),'+',n]);max=Math.max(max,ob.size);msg(12,20,b=>{b.writeUInt32LE(r,12);b.writeUInt32LE(o,16);});return 0;},
 SimConnect_AIRemoveObject:(h,o)=>{const x=ob.get(o);if(!x)bad.push(['rm',o]);else if(x.t.includes('Ton'))ev.push([T().toFixed(1),'-',x.t]);ob.delete(o);removed++;return 0;}};
const wasi={fd_write:(fd,iov,n,nw)=>{let t=0,v=dv();for(let i=0;i<n;i++){const p=v.getUint32(iov+8*i,true),l=v.getUint32(iov+8*i+4,true);if(fd===2)out+=Buffer.from(u8().slice(p,p+l)).toString();t+=l;}v.setUint32(nw,t,true);return 0;},
 clock_time_get:(id,p,r)=>{dv().setBigUint64(r,id===0?epoch+now:now,true);return 0;},environ_sizes_get:(a,b)=>{dv().setUint32(a,0,true);dv().setUint32(b,0,true);return 0;},environ_get:()=>0};
const m=new WebAssembly.Module(fs.readFileSync(file)); const imp={env:{},wasi_snapshot_preview1:{}}; const missing=new Set();
for(const i of WebAssembly.Module.imports(m)){const s=i.module==='env'?env:wasi; imp[i.module]??={}; imp[i.module][i.name]=s[i.name]||((...a)=>{missing.add(i.name);return i.module==='env'?0:8;});}
I=new WebAssembly.Instance(m,imp); mem=I.exports.memory; I.exports.__wasm_call_ctors(); I.exports.module_init();
const buf=I.exports.malloc(512); const pump=()=>{while(q.length){const b=q.shift();u8().set(b,buf);cb(buf,b.length,0);}};
const t0=process.hrtime.bigint(); let sound=[]; for(let f=0;f<N;f++){now+=16666667n;msg(8,64,b=>{b.writeUInt32LE(10,12);b.writeDoubleLE(LA+.5,40);b.writeDoubleLE(LO,48);b.writeDoubleLE(100,56);});pump(); if(f%300===0)for(const x of ob.values())if(x.t.endsWith('Ton_zug'))sound.push(T().toFixed(0)+': '+(x.v||0).toFixed(0)+' ft/s, '+Math.round(Math.hypot((x.p[0]-LA)*111195,(x.p[1]-LO)*111195*Math.cos(LA/57.3)))+' m');}
const ms=Number(process.hrtime.bigint()-t0)/1e6/N; console.log(out); console.log({ms:ms.toFixed(3),max,sets_pro_bild:(sets/N).toFixed(1),removed,bad:bad.slice(0,5),nbad:bad.length,missing:[...missing],created}); console.log(ev.map(e=>e.join(' ')).join('\n')); console.log(sound.join(' | '));
const warm=[...ob.values()].filter(x=>x.p[2]===-80&&x.p[3]===0&&Math.hypot((x.p[0]-LA)*111195,(x.p[1]-LO)*111195*Math.cos(LA/57.3))<100); console.log('vorgeladen:',warm.length,'Wagen,',new Set(warm.map(x=>x.t)).size,'verschiedene');
I.exports.module_deinit(); pump(); console.log('nach Ende:',ob.size);
