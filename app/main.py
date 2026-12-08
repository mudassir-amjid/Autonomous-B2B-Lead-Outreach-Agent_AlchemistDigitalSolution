from pathlib import Path
import csv,io,json
from fastapi import FastAPI,HTTPException,UploadFile,File
from fastapi.responses import FileResponse,StreamingResponse
from fastapi.staticfiles import StaticFiles
from app.schemas import ResearchRequest,ApprovalUpdate,RegenerateRequest,OutreachDraft
from app.pipeline import run_pipeline,structured
from app.db import init_db,save,list_all,get,set_drafts,set_status
from app.config import GEMINI_API_KEY
app=FastAPI(title="Autonomous B2B Lead Research & Outreach Agent",version="1.0.0")
BASE=Path(__file__).resolve().parent.parent
app.mount("/static",StaticFiles(directory=BASE/"frontend"),name="static")
@app.on_event("startup")
def startup():init_db()
@app.get("/")
def home():return FileResponse(BASE/"frontend"/"index.html")
@app.get("/health")
def health():return {"status":"healthy","gemini_configured":bool(GEMINI_API_KEY)}
@app.post("/api/research")
def research(req:ResearchRequest):
    try:
        d,i,o,t=run_pipeline(req); lid=save(str(req.company_url),d,i,o,t)
        return {"id":lid,"dossier":d,"icp":i,"outreach":o,"traces":t,"status":"pending_approval"}
    except Exception as e:raise HTTPException(500,str(e))
@app.get("/api/leads")
def leads():return list_all()
@app.get("/api/leads/{lid}")
def lead(lid:str):
    x=get(lid)
    if not x:raise HTTPException(404,"Lead not found")
    return x
@app.put("/api/leads/{lid}/outreach")
def edit(lid:str,d:OutreachDraft):
    if not get(lid):raise HTTPException(404,"Lead not found")
    set_drafts(lid,d.model_dump());return {"message":"Draft saved"}
@app.post("/api/leads/{lid}/regenerate")
def regen(lid:str,r:RegenerateRequest):
    x=get(lid)
    if not x:raise HTTPException(404,"Lead not found")
    if r.channel not in OutreachDraft.model_fields:raise HTTPException(400,"Unknown channel")
    prompt=f"Rewrite only {r.channel} using feedback {r.feedback}. Preserve all other fields. Company dossier: {json.dumps(x['dossier'])}. ICP: {json.dumps(x['icp'])}. Current draft: {json.dumps(x['outreach'])}. Return complete OutreachDraft."
    try:
        n=structured(prompt,OutreachDraft);set_drafts(lid,n);return {"outreach":n}
    except Exception as e:raise HTTPException(500,str(e))
@app.patch("/api/leads/{lid}/approval")
def approval(lid:str,r:ApprovalUpdate):
    if r.status not in ("pending_approval","approved","rejected"):raise HTTPException(400,"Invalid status")
    if not get(lid):raise HTTPException(404,"Lead not found")
    set_status(lid,r.status,r.notes);return {"status":r.status}
@app.get("/api/export/{lid}.json")
def export(lid:str):
    x=get(lid)
    if not x:raise HTTPException(404,"Lead not found")
    return x
@app.get("/api/export.csv")
def export_csv():
    rows=list_all();s=io.StringIO();w=csv.DictWriter(s,fieldnames=["id","company_url","company_name","fit_score","status","created_at"]);w.writeheader();w.writerows(rows)
    return StreamingResponse(iter([s.getvalue()]),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=leads.csv"})
@app.post("/api/batch")
async def batch(file:UploadFile=File(...)):
    if not file.filename.lower().endswith(".csv"):raise HTTPException(400,"CSV required")
    rows=list(csv.DictReader(io.StringIO((await file.read()).decode("utf-8-sig"))))
    urls=[(r.get("company_url") or r.get("url") or "").strip() for r in rows]
    urls=[u for u in urls if u]
    if not urls or len(urls)>5:raise HTTPException(400,"CSV must contain 1 to 5 URLs")
    return {"accepted_urls":urls,"note":"Validated only; submit each URL separately from the dashboard."}
