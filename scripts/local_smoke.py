"""Optional real local generation smoke. Run as python -m scripts.local_smoke."""
import os
os.environ['KAELIX_LOCAL']='1'
from api.server import app
from fastapi.testclient import TestClient
c=TestClient(app,base_url='http://127.0.0.1:8765',client=('127.0.0.1',32000))
for msg in ['Write a short tagline for a gaming headset.', 'Explain what a marketing brief is in simple English.', 'Suggest a creative, short sound challenge for students.']:
    res=c.post('/assistant',json={'message':msg,'brief':'Budget gaming headset for students','plan':'Arithmetic tests'})
    res.raise_for_status()
    print(res.json())
