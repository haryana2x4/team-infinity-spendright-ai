"""Train local text routing on authored requests. No private chats or campaign outcomes."""
import numpy as np,json,re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
requests={
'summary':'budget left|plan overview|how much is spent|remaining budget|budget kitna bacha hai|kitna spend hua|paisa kitna hai|spending summary|total posts|creators booked|summarize plan|unspent amount|current allocation|number of creators|campaign stats|kitne creators hain',
'risk':'risk analysis|riskiest pick|biggest downside|who has more risk|sabse risky kaun hai|risk kitna hai|downside gap|risk exposure|volatile creator|biggest uncertainty|most risky creator|least stable option|check my risk|kiska risk zyada hai',
'efficient':'cheapest creator|highest value|best value|most efficient creator|lowest cpm|value for money|paisa vasool|best roi|kaun sabse sasta hai|sabse sasta creator|best views per rupee|best deal|most cost effective|cost per thousand views|best creator|kispe paisa lagau',
'debate':'agent debate|disagreements|agent room|agents disagree|audit problems|audit flags|rejected creators|conflicts|kaun reject hua|kis ko nahi liya|why did they disagree|hidden red flags|why rejected|reasons for rejection',
'rules':'budget rules|constraints|plan checks|what are the limits|verify rules|maximum share|kitni limit hai|rules kya hai|is this allowed|all five checks|validate my budget|mega cap|is this feasible',
'range':'expected views|forecast range|accuracy|kitne views milenge|estimated reach|coverage|view predictions|how many views|views kitne honge|view estimates|prediction interval|estimate impressions|scenario range',
'creative':'write a campaign hook|promo ideas|script for a reel|give me a slogan|creative brief|brainstorm an ad|make a pitch|content idea|high impact hook|campaign ideas|kuch creative bata|tagline chahiye|help me launch|write ad copy|viral concept|marketing strategy|unique reel concepts|suggest something creative',
'help':'hello|hi|hey|what can you do|how can you help|show commands|how to use this|help|namaste|kya kar sakte ho|guide me|hi kaelix',
'other':'what is the weather|solve math|life advice|write python code|who is the president|random question|tell me a joke|tell me about india|what is ai|play music|study tips|who won the game|teach me coding|how are you'}
def tokens(s):
    return [w for w in re.findall('[a-z0-9]+',s.lower()) if w not in 'is the this a what how and are my i can to for of me on do about you in'.split()]
def train():
    pairs=[(phrase,k) for k,v in requests.items() for phrase in v.split('|')]
    vec=TfidfVectorizer(analyzer=tokens,sublinear_tf=False)
    x=vec.fit_transform([a for a,b in pairs])
    m=LogisticRegression(C=15,class_weight='balanced',max_iter=500,random_state=42).fit(x,[b for a,b in pairs])
    data=dict(vocab=vec.get_feature_names_out().tolist(),idf=vec.idf_.round(6).tolist(),labels=m.classes_.tolist(),w=m.coef_.round(6).tolist(),b=m.intercept_.round(6).tolist(),examples=len(pairs))
    (ROOT/'intent_weights.js').write_text('const weights='+json.dumps(data,separators=(',',':'))+';\nif(typeof module!=="undefined")module.exports=weights;\n')
    print('Trained',len(pairs),'phrases',len(m.classes_),'intents')
if __name__=='__main__':train()
