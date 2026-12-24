"use strict";
const defaults={budget:1000000,risk:30,max:3,share:35,mega:2,drop:[],brief:'Budget gaming headset for students',avoid:'violence, violent, gore, adult, nsfw'};
const rate=n=>n>=1e6?300000:n>=250000?120000:n>=50000?40000:n>=10000?12000:5000;
const sum=(a,f)=>a.reduce((s,x)=>s+f(x),0);
const words=s=>s.toLowerCase().match(/[\p{L}\d]+/gu)||[];
function fit(c,p){
 if(p.match&&p.brief===defaults.brief&&p.avoid===defaults.avoid&&typeof c.defaultFit==="boolean")return c.defaultFit;
 if(p.match)return c.active>=3&&!(c.unsafe>.15)&&!p.match.unsafe.includes(c.id)&&(p.match.matched.includes(c.id)||p.match.semantic[c.id]>=.18||(p.brief===defaults.brief&&c.semantic>=.11));
 let key=words(p.brief).filter(x=>!('a an for of the and to with our we are launching budget affordable new in on avoid'.split(' ').includes(x)));
 let groups=['gaming game gamers controller console esports','headset headphones earbuds audio wireless','pc setup desk lighting streamer streamers','keyboard mechanical coding coders programming','laptop laptops engineering computer','tech technology review reviews gadgets','college student students'];
 let domain=groups.filter(g=>words(g).some(x=>key.includes(x))).flatMap(words);
 let test=terms=>c.titles.filter(t=>words(t).some(x=>terms.includes(x))).length/c.titles.length;
 return c.active>=3&&(test([...key,...domain])>=.25||(p.brief===defaults.brief&&c.semantic>=.11))&&!(c.unsafe>.15)&&test(words(p.avoid))<=.15
}
function options(c,p){
 let a=[];
 for(let k=1;k<=p.max&&k<=3;k++){
 let cost=rate(c.subs)*k;
 if(cost*100>p.budget*Math.min(35,p.share))break;
 let factor=c.fill[k-1]*c.trend*c.trust;
 let v=c.v*factor,l=Math.min(v,c.lo*factor),h=Math.max(v,c.hi*factor);
 a.push({c,k,cost,v,l,h,score:v-p.risk/100*(v-l)})
 }
 return a
}
function check(a,p){
 return a.length>=4&&new Set(a.map(x=>x.c.id)).size===a.length&&sum(a,x=>x.cost)<=p.budget&&a.filter(x=>x.c.subs>=1e6).length<=Math.min(2,p.mega)&&a.every(x=>Number.isInteger(x.k)&&x.k>0&&x.k<=Math.min(3,p.max)&&x.cost===rate(x.c.subs)*x.k&&100*x.cost<=p.budget*Math.min(35,p.share)&&!p.drop.includes(x.c.id)&&!x.c.veto&&fit(x.c,p))
}
function finish(a,p){
 if(!check(a,p))return null;
 return {a:a.sort((a,b)=>b.v-a.v),score:sum(a,x=>x.score),spend:sum(a,x=>x.cost),views:sum(a,x=>x.v)}
}
// Multiple choice knapsack. State = spend in thousands, number of megas, creators capped at 4.
// Dense exact DP. Descending spend avoids reusing a creator. A byte records
// the chosen slot count and the previous capped count for reconstruction.
function fastSolve(pool,p,force,posts){
 const capacity=Math.floor(p.budget/1000),size=(capacity+1)*15;
 const candidates=[],trace=[],values=new Float64Array(size).fill(-Infinity);
 values[0]=0;
 let peak=0;
 for(const c of pool){
  const must=c.id===force;
  if(c.veto||p.drop.includes(c.id)||!fit(c,p)){if(must)return null;continue}
  const opts=options(c,p).filter(x=>!must||!posts||x.k===posts);
  if(!opts.length){if(must)return null;continue}
  const mega=+(c.subs>=1e6),steps=opts.map(x=>x.cost/1000*15+5*mega),actions=new Uint8Array(size);
  for(let b=peak;b>=0;b--)for(let m=0;m<=p.mega;m++)for(let n=0;n<=4;n++){
   const idx=b*15+m*5+n,old=values[idx];if(old===-Infinity)continue;
   if(must)values[idx]=-Infinity;
   if(m+mega>p.mega)continue;
   for(let j=0;j<opts.length;j++){
    const dest=idx+steps[j]+(n<4?1:0);
    if(dest>=size)break;
    const score=old+opts[j].score;
    if(score>values[dest]){values[dest]=score;actions[dest]=(j+1)*8+n}
   }
  }
  peak=Math.min(capacity,peak+opts.at(-1).cost/1000);
  candidates.push(opts);trace.push(actions)
 }
 let best=-1;
 for(let i=4;i<size;i+=5)if(values[i]>-Infinity&&(best<0||values[i]>values[best]))best=i;
 if(best<0)return null;
 let a=[];
 for(let i=trace.length-1;i>=0;i--){
  const code=trace[i][best];if(!code)continue;
  const x=candidates[i][(code>>3)-1];a.push(x);
  best-=x.cost/1000*15+5*(x.c.subs>=1e6)+(best%5)-(code&7)
 }
 return force&&!a.some(x=>x.c.id===force)?null:finish(a,p)
}
function solve(pool,p,force='',posts=0){
 if(pool.length>25)return fastSolve(pool,p,force,posts);
 return sparseSolve(pool,p,force,posts)
}
function sparseSolve(pool,p,force='',posts=0){
 let d=new Map([[0,{s:0,n:0,m:0,b:0}]]);
 for(let c of pool){
 let must=c.id===force;
 if(c.veto||p.drop.includes(c.id)||!fit(c,p)){if(must)return null;continue}
 let opts=options(c,p).filter(x=>!must||!posts||x.k===posts),e=must?new Map():new Map(d);
 for(let t of d.values()){
 let m=t.m+(c.subs>=1e6),n=Math.min(4,t.n+1);
 if(m>p.mega)continue;
 for(let x of opts){
 let b=t.b+x.cost/1000;if(b*1000>p.budget)break;
 let key=b*15+m*5+n,s=t.s+x.score;
 if(!(e.get(key)?.s>=s))e.set(key,{s,m,n,b,x,prev:t})
 }}
 d=e
 }
 let best;
 for(let t of d.values())if(t.n===4&&(!best||t.s>best.s))best=t;
 if(!best)return null;
 let a=[];for(let t=best;t.x;t=t.prev)a.push(t.x);
 return force&&!a.some(x=>x.c.id===force)?null:finish(a,p)
}
function why(pool,p,r,c){
 if(!fit(c,p))return 'Outside the topic, safety or activity filter. Review the brief and recent posts.';
 if(c.veto)return 'Audit hold · '+c.flag+'. Verify the history and rerun the audit before reconsidering.';
 if(p.drop.includes(c.id))return 'Excluded by your edit. Reset to reconsider.';
 if(c.subs>=1e6&&!p.mega)return 'Mega creators disabled. Reset to reconsider.';
 if(!options(c,p).length)return 'Above the '+p.share+'% cap. One slot requires a budget of at least ₹'+Math.ceil(rate(c.subs)*100/p.share).toLocaleString('en-IN')+'.';
 let best=-Infinity,threshold=Infinity,swap;
 for(let x of options(c,p)){
 let f=solve(pool,p,c.id,x.k);if(!f)continue;
 if(f.score>best){best=f.score;swap=r.a.filter(y=>!f.a.some(z=>z.c.id===y.c.id)).map(y=>y.c.id)}
 if(x.score>0)threshold=Math.min(threshold,Math.max(0,r.score-f.score)/x.score)
 }
 if(!isFinite(best))return 'No feasible combination can include this creator.';
 const unit=typeof metricWord==='function'?metricWord():'views';
 return 'Forcing inclusion costs '+Math.round(r.score-best).toLocaleString('en-IN')+' risk-adjusted '+unit+'. '+(swap.length?'Displaces '+swap.join(', ')+'. ':'Other slot counts change. ')+(isFinite(threshold)?'Break-even lift across all slot scores ≈ '+(threshold*100).toFixed(2)+'%.':'No positive slot score.')
}
function minimum(pool,p){
 let a=pool.filter(c=>!c.veto&&fit(c,p)&&!p.drop.includes(c.id)).map(c=>rate(c.subs)).sort((a,b)=>a-b),m=0;
 a=a.filter(x=>x<300000||++m<=p.mega).slice(0,4);
 return a.length<4?null:Math.max(sum(a,x=>x),Math.ceil(a[3]*100/p.share))
}
function followed(pool,p){
 let a=[],b=p.budget,m=0;
 for(let k=1;k<=p.max;k++)for(let c of [...pool].sort((a,b)=>b.subs-a.subs)){
 if(!fit(c,p)||c.veto||p.drop.includes(c.id))continue;
 let x=options(c,p)[k-1],i=a.findIndex(y=>y.c===c);
 if(!x||rate(c.subs)>b||k>1&&i<0)continue;
 if(k===1){if(c.subs>=1e6&&++m>p.mega)continue;a.push(x)}else a[i]=x;
 b-=rate(c.subs)
 }
 return finish(a,p)
}
function edit(str,p,pool){
 let s=str.toLowerCase().replace(/[,₹]/g,'').trim(),q={...p},m;
 if(s==='reset')return {...defaults};
 if(m=s.match(/^(?:drop|exclude) (.+)$/)){
 let c=pool.find(c=>c.id.toLowerCase()===m[1]);if(!c)throw Error('Check the creator ID.');
 return {...p,drop:[...p.drop,c.id]}
 }
 s=s.replace(/(?:cut |set |reduce )?(?:the )?budget(?: to| of)?\s*(\d+(?:\.\d+)?)\s*(lakh|lac|l|k)?\b/,(_,n,u)=>{q.budget=Math.round(+n*(u==='k'?1000:u?100000:1));return ''})
 .replace(/max(?:imum)? ([123]) posts?( per creator)?/,(_,n)=>{q.max=+n;return ''})
 .replace(/max (\d+)%(( of budget)? (on|per) (any single )?creator)?/,(_,n)=>{q.share=+n;return ''})
 .replace(/(?:no|exclude|don't use any) (?:creators over 1m followers|1m\+ creators|mega[ -]creators)/,()=>{q.mega=0;return ''})
 .replace(/(?:make (?:the plan )?(?:much )?|switch to )?(lower risk|conservative|balanced|growth|aggressive)(?: mode)?/,(_,n)=>{q.risk=/risk|conservative/.test(n)?60:n==='balanced'?30:0;return ''})
 if(s.replace(/\band\b/g,'').trim()||q.share<1||q.share>35||q.budget<1||q.budget>3000000||JSON.stringify(p)===JSON.stringify(q))throw Error('No change. Try “Budget 6L and max 2 posts” or “Drop C01”. Budget limit ₹30 lakh.');
 return q
}
if(typeof module!=='undefined')module.exports={fastSolve,sparseSolve,solve,check,followed,why,minimum,edit,defaults,options,fit,rate}

// Scenario simulation. Quantile interpolation with clipped tails, independent draws.
// Successive differences of E[min(N,k)] equal P(N>=k).
function simulate(plan){
 let seed=42;
 function rand(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296}
 const values=Array.from({length:2000},()=>sum(plan.a,({c,k})=>{
   const u=rand();let total=0;
   for(let i=0;i<k;i++){
     if(u>=c.fill[i]-(c.fill[i-1]||0))break;
     const t=Math.max(-1,Math.min(1,(rand()-.5)/.4));
     total+=c.v+(t<0?c.v-Math.min(c.v,c.lo):Math.max(c.v,c.hi)-c.v)*t
   }
   return total*c.trust*c.trend
 })).sort((a,b)=>a-b);
 return [values[199],values[999],values[1799]]
}
if(typeof module!=='undefined')module.exports.simulate=simulate
