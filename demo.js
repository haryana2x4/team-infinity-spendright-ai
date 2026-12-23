const {defaults,edit,why,solve}=require('./engine')
const pool=Function(require('fs').readFileSync('cases.js','utf8')+';return cases')()
function frame(p){
 let r=solve(pool,p)
 return {spend:r.spend,views:Math.round(r.views),rows:r.a.map(x=>[x.c.id,x.k,x.cost,Math.round(x.v)]),decision:why(pool,p,r,pool[6])}
}
console.log(JSON.stringify([frame(defaults),frame(edit('Budget 6L and max 2 posts',defaults,pool))]))
