import re,glob,os
skip={'maps.js','math.js','geom.js','track.js','gl.js','main.js','game.js'}
for f in glob.glob('src/*.js'):
    b=os.path.basename(f)
    if b in skip: continue
    s=open(f).read()
    names=re.findall(r'^export function (\w+)\(',s,re.M)
    if not names: continue
    mod=b[:-3]
    for n in names:
        s=re.sub(r'^export function %s\('%n,'function __o_%s('%n,s,count=1,flags=re.M)
    s+='\n'+''.join("export function %s(...a){const g=a.find(x=>x&&Array.isArray(x.i));const t0=g?g.i.length:0;const C=globalThis.__C;const fr=C&&C.depth;if(C)C.depth=(C.depth||0)+1;try{return __o_%s(...a)}finally{if(C){C.depth--;if(!fr){const k='%s.%s';const e=C.m[k]||(C.m[k]=[0,0]);e[0]++;if(g)e[1]+=(g.i.length-t0)/3}}}}\n"%(n,n,mod,n) for n in names)
    open(f,'w').write(s)
