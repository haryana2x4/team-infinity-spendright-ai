const {fit,defaults}=require('./engine')
console.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0,'utf8')).filter(c=>fit(c,defaults)).map(c=>c.id)))
