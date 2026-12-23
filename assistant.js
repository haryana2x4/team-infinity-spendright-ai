const router=typeof module!=='undefined'?require('./intent_weights'):weights;
const positions=new Map(router.vocab.map((v,i)=>[v,i]));
function classify(s){
 let features=new Map();
 for(let t of s.toLowerCase().match(/[a-z0-9]+/g)||[]){
 let i=positions.get(t==='risks'?'risk':t);if(i!==undefined)features.set(i,(features.get(i)||0)+router.idf[i])
 }
 if(!features.size)return '';
 let norm=Math.hypot(...features.values()),scores=router.w.map((w,k)=>{
 let v=router.b[k];for(let [i,val] of features)v+=w[i]*val/norm;return v});
 let winner=scores.indexOf(Math.max(...scores)),label=router.labels[winner];
 let confidence=1/scores.reduce((a,x)=>a+Math.exp(x-scores[winner]),0);
 return confidence<.29||label==='other'?'':label
}
if(typeof module!=='undefined')module.exports={classify}
