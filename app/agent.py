from google import genai
from google.genai import types
from app.config import GEMINI_API_KEY, GEMINI_MODEL
from app.tools import fetch_company_website, detect_tech_and_signals, search_recent_company_news
DECLS=[
 types.FunctionDeclaration(name="fetch_company_website",description="Fetch public homepage, about, services and pricing pages.",parameters={"type":"OBJECT","properties":{"url":{"type":"STRING"}},"required":["url"]}),
 types.FunctionDeclaration(name="detect_tech_and_signals",description="Detect technologies, analytics, chat widgets and visible SEO opportunities.",parameters={"type":"OBJECT","properties":{"html_content":{"type":"STRING"},"headers":{"type":"OBJECT","additionalProperties":{"type":"STRING"}}},"required":["html_content","headers"]}),
 types.FunctionDeclaration(name="search_recent_company_news",description="Find recent public company news using RSS.",parameters={"type":"OBJECT","properties":{"company_name":{"type":"STRING"}},"required":["company_name"]})
]
TOOLS={"fetch_company_website":fetch_company_website,"detect_tech_and_signals":detect_tech_and_signals,"search_recent_company_news":search_recent_company_news}
def run_agent(url):
    if not GEMINI_API_KEY: raise RuntimeError("GEMINI_API_KEY missing. Add it to .env.")
    client=genai.Client(api_key=GEMINI_API_KEY)
    cfg=types.GenerateContentConfig(tools=[types.Tool(function_declarations=DECLS)],temperature=.2)
    prompt=f"Research {url}. Call fetch_company_website first, then detect_tech_and_signals using fetched HTML, identify company name, then call search_recent_company_news. Use tools and report only supported facts."
    results={}; traces=[]
    for _ in range(7):
        response=client.models.generate_content(model=GEMINI_MODEL,contents=prompt,config=cfg)
        calls=[p.function_call for p in response.candidates[0].content.parts if getattr(p,"function_call",None)] if response.candidates else []
        if not calls: break
        replies=[]
        for call in calls:
            args=dict(call.args or {})
            if call.name=="detect_tech_and_signals" and not args.get("html_content"):
                args["html_content"]=" ".join(x.get("html","") for x in results.get("website",{}).get("pages",[]) if not x.get("error"))
                args.setdefault("headers",{})
            try: output=TOOLS[call.name](**args); status="ok"
            except Exception as e: output={"error":str(e)}; status="error"
            key={"fetch_company_website":"website","detect_tech_and_signals":"technology","search_recent_company_news":"news"}[call.name]
            results[key]=output
            traces.append({"step":call.name,"tool_name":call.name,"input":args,"output":output,"latency_ms":0,"status":status})
            replies.append(types.Part.from_function_response(name=call.name,response={"result":output}))
        prompt=[prompt,response,*replies]
    return results,traces
