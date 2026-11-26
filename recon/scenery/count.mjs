const S=(process.env.SRC||'/tmp/cg_src/src')+'/'; // a copy of car-game src/ run through instr.py
const {Track}=await import(S+'track.js');const M=await import(S+'maps.js');
await import(S+'battle_maps.js');await import(S+'battle_worlds.js');try{await import(S+'battle_big.js')}catch(e){}
const BW=(await import(S+'worlds.js')).buildWorldProps;
const ids=process.argv.slice(2).length?process.argv.slice(2):M.MAP_ORDER.filter(id=>!M.MAPS[id].custom);
const R={createMesh:(v,i)=>({v,i}),vegDist:1000,texture:()=>({})};
const res={};
for(const id of ids){globalThis.__C={m:{}};let T,tris=0,byMode={};
 try{T=new Track(M.MAPS[id]);const out=T.buildMeshes(R)||[];if(M.MAPS[id].world&&BW)out.push(...BW(T,R));
  for(const o of out){if(!o.mesh||!o.mesh.i)continue;const t=o.mesh.i.length/3;tris+=t;byMode[o.mode]=(byMode[o.mode]||0)+t;}}catch(e){res[id]={err:e.message};continue}
 const props={};for(const p of T.propSpots||[])props[p.kind]=(props[p.kind]||0)+1;
 res[id]={name:M.MAPS[id].name,biome:M.MAPS[id].biome,segs:[...new Set((T.segs||[]).map(s=>s.biome))],closed:!!M.MAPS[id].closed,len:Math.round(T.N*T.ds),tris,byMode,calls:globalThis.__C.m,props,marks:(M.MAPS[id].marks||[]).map(k=>k.kind),feat:Object.keys(M.MAPS[id].features||{}),hidden:M.PICKER_HIDDEN.has(id)};
 process.stderr.write(id+' '+tris+'\n');}
const fs=await import('fs');fs.writeFileSync((process.env.OUT||'.')+'/counts.json',JSON.stringify(res,null,1));
