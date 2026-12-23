const assert=require('node:assert/strict'),{solve,check,defaults:p,options,minimum,why,edit,fit,rate}=require('./engine');
const pool=Function(require('fs').readFileSync('cases.js','utf8')+';return cases')();
let count=0;
for(let i=0;i<30;i++){
 let a=pool.slice(i%8,i%8+6),q={...p,budget:20000+i*49000,risk:i%3*30,share:i%2?25:35,max:i%3+1,mega:i%3};
 let best=-1;
 function walk(j,list){
 if(j===a.length){if(check(list,q))best=Math.max(best,list.reduce((s,x)=>s+x.score,0));return}
 walk(j+1,list);for(let x of options(a[j],q))walk(j+1,[...list,x])
 }
 walk(0,[]);let r=solve(a,q);assert(Math.abs((r?.score??-1)-best)<.0001);count++
}
console.log(count,'exhaustive comparisons passed');
for(let brief of ['Ergonomic mechanical keyboard for college coders','Budget wireless earbuds for commuters and students','Affordable laptop for engineering students','Desk lighting & setup accessories for streamers','Mobile gaming controller for casual gamers']){
 let q={...p,brief};assert(check(solve(pool,q).a,q));console.log('PASS',brief)
}
for(let s of ['Cut budget to ₹6,00,000 and max 2 posts per creator','No creators over 1M followers','Max 2 posts per creator','Max 25% of budget on any single creator','Drop C01','Make the plan much lower risk']){
 let q=edit(s,p,pool),r=solve(pool,q);assert(check(r.a,q));console.log('PASS',s,r.spend,r.a.length)
}
assert.equal(solve(pool,{...p,budget:15000}),null);
assert.equal(minimum(pool,p),34286);assert.throws(()=>edit('max 4 posts',p,pool));
assert(!fit({...pool[0],titles:['adult gaming']},p));
assert.deepEqual([9999,10000,50000,250000,1000000].map(rate),[5000,12000,40000,120000,300000]);
for(let q of [p,edit('Budget 6L and max 2 posts',p,pool)]){
 let r=solve(pool,q);console.log(r.spend,r.views,r.a.map(x=>x.c.id+'×'+x.k).join(' '));
 for(let c of pool.filter(c=>!r.a.some(x=>x.c===c)))console.log(c.id,why(pool,q,r,c))
}
const {simulate}=require('./engine')
const sim=simulate(solve(pool,p))
assert.deepEqual(sim,simulate(solve(pool,p)))
assert(sim[0]<=sim[1]&&sim[1]<=sim[2])
assert.deepEqual(simulate({a:[{c:{...pool[0],fill:[0,0,0]},k:3}]}),[0,0,0])
assert.equal(solve(pool,{...p,budget:34285}),null)
assert(check(solve(pool,{...p,budget:34286}).a,{...p,budget:34286}))
console.log('PASS seeded 2,000 draws, zero-fill case and exact minimum')
const {classify}=require('./assistant')
for(let [s,label] of [['who gives best value','efficient'],['Explain the debate','debate'],['What are my risks?','risk'],['summarize this plan','summary'],['Explain forecast range','range'],['rules','rules'],['hello','help'],['write a new slogan','creative']])assert.equal(classify(s),label)
console.log('PASS eight assistant intent checks')
const {fastSolve,sparseSolve}=require('./engine')
for(let i=0;i<60;i++){
 let q={...p,budget:20000+i*21041,max:i%3+1,risk:i%61,mega:i%3,share:20+i%16};
 let force=i%2?pool[i%pool.length].id:''
 let a=fastSolve(pool,q,force,i%4),b=sparseSolve(pool,q,force,i%4)
 assert(Math.abs((a?.score??-1)-(b?.score??-1))<1e-6)
}
console.log('PASS 60 dense vs sparse solver checks including forced choices')
