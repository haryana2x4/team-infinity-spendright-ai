// Algebraic stress inputs, no observations or real channels.
const cases=Array.from({length:14},(_,i)=>{
 let terms=['Gaming headset review','PC setup gaming','College coding keyboard tech','Wireless earbuds audio students','Laptop engineering gaming','Gaming controller students'];
 let v=[380,205,131,98,87,58,52,41,32,22,19,15,12,9][i]*1000;
 return {id:'C'+String(i+1).padStart(2,'0'),subs:[1e6,1e6,250000,250000,50000,50000,50000,50000,10000,10000,10000,5000,5000,5000][i],v,lo:v*(i%3===0?.21:.73),hi:v*1.44,trend:i===1?1.26:1+(i%5-2)*.04,trust:i===1?0:.96,veto:i===1,flag:i===1?'14-day burst test trigger':'No hold',active:4,titles:[terms[i%6],terms[(i+1)%6],terms[(i+3)%6]],fill:i%3===0?[.9,1.65,2.1]:[1,1.94,2.77]}
})
