const {solve,defaults,check}=require('./engine')
const data=Function(require('fs').readFileSync('cases.js','utf8')+';return cases')()
for(let size of [14,420]){
 const pool=Array.from({length:size},(_,i)=>({...data[i%data.length],id:'B'+i}))
 const times=[]
 for(let i=0;i<31;i++){
  const start=performance.now(),r=solve(pool,defaults),duration=performance.now()-start
  if(!r||!check(r.a,defaults))throw Error('invalid')
  if(i)times.push(duration)
 }
 times.sort((a,b)=>a-b)
 console.log(size,'arithmetic inputs • 30 runs • median ms',((times[14]+times[15])/2).toFixed(2),'p95 ms',times[28].toFixed(2),'AI spend INR 0')
}
