"""One SQLite database per deployment instance. Reserve cost before provider calls."""
import os,time,sqlite3,tempfile,datetime as dt
from fastapi import HTTPException
from src.llm.telemetry import rates
def db():
    conn=sqlite3.connect(os.getenv('USAGE_DB',os.path.join(tempfile.gettempdir(),'kaelix-usage.sqlite3')),timeout=5)
    conn.execute('CREATE TABLE IF NOT EXISTS hits(ip TEXT, at REAL)')
    conn.execute('CREATE TABLE IF NOT EXISTS daily(day TEXT PRIMARY KEY, usd REAL)')
    return conn
def admit(ip):
    now=time.time()
    with db() as c:
        c.execute('DELETE FROM hits WHERE at<=?',(now-60,))
        n=c.execute('SELECT count(*) FROM hits WHERE ip=?',(ip,)).fetchone()[0]
        if n>=int(os.getenv('RPM','20')):raise HTTPException(429,'Please wait a minute.',headers={'Retry-After':'60'})
        c.execute('INSERT INTO hits VALUES(?,?)',(ip,now))
def reserve(model):
    i,o,c=rates(model)
    # 2 attempts, up to 14k UTF-8 request bytes plus tool schemas and instructions.
    amount=2*(25000*max(i,c)+600*o)/1e6
    day=dt.datetime.now(dt.timezone.utc).date().isoformat()
    with db() as conn:
        conn.execute('INSERT OR IGNORE INTO daily VALUES(?,0)',(day,))
        cur=conn.execute('UPDATE daily SET usd=usd+? WHERE day=? AND usd+?<=?',(amount,day,amount,float(os.getenv('DAILY_USD_CAP','1'))))
        if not cur.rowcount:raise HTTPException(429,'Daily AI budget reached.')
    return day,amount
def settle(ticket,actual):
    day,amount=ticket
    with db() as conn:conn.execute('UPDATE daily SET usd=max(0,usd+?) WHERE day=?',(actual-amount,day))
