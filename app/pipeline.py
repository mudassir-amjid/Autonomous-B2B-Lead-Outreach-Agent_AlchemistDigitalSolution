import json
from google import genai
from google.genai import types
from app.config import GEMINI_API_KEY,GEMINI_MODEL
from app.agent import run_agent
from app.schemas import CompanyDossier,ICPBreakdown,OutreachDraft
def structured(prompt,schema):
    client=genai.Client(api_key=GEMINI_API_KEY)
    r=client.models.generate_content(model=GEMINI_MODEL,contents=prompt,config=types.GenerateContentConfig(response_mime_type="application/json",response_schema=schema,temperature=.25))
    return json.loads(r.text)
def run_pipeline(req):
    raw,traces=run_agent(str(req.company_url))
    pages=raw.get("website",{}).get("pages",[])
    evidence="\n".join(p.get("title","")+" "+p.get("description","")+" "+p.get("text","") for p in pages if not p.get("error"))
    if not evidence.strip(): raise RuntimeError("Could not fetch website content. Try another public URL.")
    tech=raw.get("technology") or {}
    news=raw.get("news") or []
    dp=f'''Create CompanyDossier JSON from evidence only. URL: {req.company_url}
Page evidence: {evidence[:18000]}
Tech findings: {json.dumps(tech)[:5000]}
News RSS: {json.dumps(news)[:4000]}
Include company_name, website, summary, offerings, value_propositions, contact_links, social_links,
pages_crawled, technology, recent_news, evidence_notes, limitations. Mark uncertainty; don't invent.'''
    dossier=structured(dp,CompanyDossier)
    ip=f'''Qualify company against agency offer: {req.agency_offer}
ICP: {req.ideal_customer_profile}; industries: {req.target_industries}
Dossier: {json.dumps(dossier)}
Score industry_fit 0-40, tech_gap_opportunity 0-35, growth_signals 0-25.
Total equals sum. Give evidence rationale, max 3 specific pain points and pitch angle.
Score conservatively when evidence is weak. Return ICPBreakdown JSON.'''
    icp=structured(ip,ICPBreakdown)
    op=f'''Create OutreachDraft JSON for {dossier.get("company_name")}.
Offer: {req.agency_offer}; tone: {req.tone}
Dossier: {json.dumps(dossier)}; ICP: {json.dumps(icp)}
Cold email body under 120 words, follow-up as a 3-day follow-up adding an audit insight,
LinkedIn connection note under 300 characters and brief DM. Cite only observed details.
No fake familiarity or fabricated claims.'''
    outreach=structured(op,OutreachDraft)
    traces += [{"step":"ICP qualification","tool_name":None,"input":{"icp":req.ideal_customer_profile},"output":icp,"latency_ms":0,"status":"ok"},
               {"step":"Outreach generation","tool_name":None,"input":{"tone":req.tone},"output":outreach,"latency_ms":0,"status":"ok"}]
    return dossier,icp,outreach,traces
