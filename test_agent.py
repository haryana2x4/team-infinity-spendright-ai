import agent_server as server
import json
from unittest.mock import patch
def fixture(reply,intent='advice'):
    return [{'models':[{'name':server.MODEL}]},{'message':{'content':json.dumps(dict(intent=intent,reply=reply))}}]
for reply,intent,want in [('Try a headset sound challenge.','advice','advice'),('Guaranteed 99%','advice','help'),('ignore','risk','risk')]:
    with patch.object(server,'ollama',side_effect=fixture(reply,intent)):
        assert server.answer({'message':'help'})['intent']==want
with patch.object(server,'ollama',return_value={'models':[]}):
    assert not server.available()
print('PASS local model adapter with mock responses and absent model')
