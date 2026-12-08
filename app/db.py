import sqlite3,json,uuid
from datetime import datetime,timezone
from app.config import DATABASE_PATH
def db():
    c=sqlite3.connect(DATABASE_PATH); c.row_factory=sqlite3.Row; return c
def init_db():
    with db() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS leads(id TEXT PRIMARY KEY,company_url TEXT,company_name TEXT,dossier TEXT,icp TEXT,fit_score INTEGER,status TEXT,created_at TEXT);
        CREATE TABLE IF NOT EXISTS agent_runs(id TEXT PRIMARY KEY,lead_id TEXT,step TEXT,tool_name TEXT,input_json TEXT,output_json TEXT,latency_ms INTEGER,status TEXT,created_at TEXT);
        CREATE TABLE IF NOT EXISTS outreach_drafts(id TEXT PRIMARY KEY,lead_id TEXT,drafts TEXT,status TEXT,notes TEXT,updated_at TEXT);''')
def save(url,dossier,icp,drafts,traces):
    lid=str(uuid.uuid4()); now=datetime.now(timezone.utc).isoformat()
    with db() as c:
        c.execute("INSERT INTO leads VALUES(?,?,?,?,?,?,?,?)",(lid,url,dossier["company_name"],json.dumps(dossier),json.dumps(icp),icp["total"],"pending_approval",now))
        c.execute("INSERT INTO outreach_drafts VALUES(?,?,?,?,?,?)",(str(uuid.uuid4()),lid,json.dumps(drafts),"pending_approval","",now))
        for t in traces: c.execute("INSERT INTO agent_runs VALUES(?,?,?,?,?,?,?,?,?)",(str(uuid.uuid4()),lid,t["step"],t.get("tool_name"),json.dumps(t.get("input",{})),json.dumps(t.get("output",{})),t.get("latency_ms",0),t.get("status","ok"),now))
    return lid
def list_all():
    with db() as c: return [dict(x) for x in c.execute("SELECT id,company_url,company_name,fit_score,status,created_at FROM leads ORDER BY created_at DESC")]
def get(lid):
    with db() as c:
        x=c.execute("SELECT * FROM leads WHERE id=?",(lid,)).fetchone()
        if not x:return None
        d=c.execute("SELECT * FROM outreach_drafts WHERE lead_id=?",(lid,)).fetchone()
        runs=c.execute("SELECT * FROM agent_runs WHERE lead_id=? ORDER BY rowid",(lid,)).fetchall()
    o=dict(x); o["dossier"]=json.loads(o.pop("dossier")); o["icp"]=json.loads(o.pop("icp"))
    o["outreach"]=json.loads(d["drafts"]) if d else {}; o["approval_status"]=d["status"] if d else o["status"]
    o["traces"]=[]
    for r in runs:
        z=dict(r); z["input"]=json.loads(z.pop("input_json") or "{}"); z["output"]=json.loads(z.pop("output_json") or "{}"); o["traces"].append(z)
    return o
def set_drafts(lid,d):
    with db() as c:c.execute("UPDATE outreach_drafts SET drafts=?,updated_at=? WHERE lead_id=?",(json.dumps(d),datetime.now(timezone.utc).isoformat(),lid))
def set_status(lid,s,n=""):
    with db() as c:
        c.execute("UPDATE leads SET status=? WHERE id=?",(s,lid))
        c.execute("UPDATE outreach_drafts SET status=?,notes=?,updated_at=? WHERE lead_id=?",(s,n,datetime.now(timezone.utc).isoformat(),lid))
