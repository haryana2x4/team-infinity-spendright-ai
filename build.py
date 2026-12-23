from pathlib import Path
from base64 import b64encode
def read(p):return Path(p).read_text(encoding='utf8')
Path('dist').mkdir(exist_ok=True)
s=read('studio.html').replace('/*ENGINE*/',read('engine.js')+'\n'+read('cases.js')+'\n'+read('intent_weights.js')+'\n'+read('assistant.js')).replace('<!--MASCOT-->',read('assets/kaelix.svg')).replace('/*STYLES*/',read('style.css')+read('hologram.css')).replace('/*HOLO*/',read('hologram.js'))
for name in ['400Regular','700Bold']:
 s=s.replace(name+'.ttf','data:font/ttf;base64,'+b64encode(Path('assets/'+name+'.ttf').read_bytes()).decode())
Path('dist/index.html').write_text(s+'\n<!-- DM Sans\n'+read('assets/OFL.txt')+'-->',encoding='utf8')
