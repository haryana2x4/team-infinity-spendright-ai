const {solve,followed,defaults:p}=require('./engine')
const {pool,outcomes}=JSON.parse(require('fs').readFileSync(0,'utf8'))
let results={}
for(let name of ['full','mostFollowed','planner','noTrend','noIntel','noAudit']){
 let a=pool.map(c=>{
 let x={...c}
 if(['mostFollowed','planner','noAudit'].includes(name))Object.assign(x,{veto:false,trust:1})
 if(['planner','noTrend'].includes(name))x.trend=1
 if(['planner','noIntel'].includes(name))Object.assign(x,{v:c.usual,lo:c.baseLo,hi:c.baseHi})
 return x
 })
 let start=performance.now()
 let r=(name==='mostFollowed'?followed:solve)(a,p)
 results[name]=r?{solve_ms:performance.now()-start,spend:r.spend,views:r.a.reduce((n,x)=>n+outcomes[x.c.id].slice(0,x.k).reduce((s,v)=>s+v,0),0),posts:Object.fromEntries(r.a.map(x=>[x.c.id,x.k]))}:null
}
console.log(JSON.stringify(results))
