// before/after: scenery triangles per map with the ModelForge kit off and on, and the layout check (same solids)
const S=(process.env.CG||'/home/claude/car-game')+'/src/'; const fs=await import('fs');
const {Track}=await import(S+'track.js');const M=await import(S+'maps.js');await import(S+'battle_maps.js');await import(S+'battle_worlds.js');
const K=await import(S+'mfkit.js');
const bufs=K.KIT_FILES.map(f=>{const b=fs.readFileSync((process.env.CG||'/home/claude/car-game')+'/assets/props/mf/'+f+'.glb');return b.buffer.slice(b.byteOffset,b.byteOffset+b.length)});
const R={createMesh:(v,i)=>({v,i}),vegDist:1000,texture:()=>({})};
const run=(id)=>{const T=new Track(M.MAPS[id]);const out=T.buildMeshes(R)||[];let tris=0,leaf=0;for(const o of out){if(!o.mesh||!o.mesh.i)continue;const t=o.mesh.i.length/3;tris+=t;if(o.mode===12)leaf+=t;}
 return {tris,leaf,solids:(T.solids||[]).length,sig:(T.solids||[]).slice(0,4000).reduce((a,o)=>a+Math.round((o.x||0)*10)+Math.round((o.z||0)*7),0)}};
const ids=process.argv.slice(2);const rows=[];
for(const id of ids){K.KIT.on=false;const a=run(id);K.setKit(bufs);for(const k in K.KIT.stats)K.KIT.stats[k]=0;const b=run(id);const st={...K.KIT.stats};K.KIT.on=false;
 rows.push({id,off:a.tris,on:b.tris,ratio:+(b.tris/a.tris).toFixed(2),leafOff:a.leaf,leafOn:b.leaf,sameLayout:a.solids===b.solids&&a.sig===b.sig,kit:st});console.log(JSON.stringify(rows.at(-1)));}
fs.writeFileSync((process.env.OUT||'.')+'/kitcmp.json',JSON.stringify(rows,null,1));
