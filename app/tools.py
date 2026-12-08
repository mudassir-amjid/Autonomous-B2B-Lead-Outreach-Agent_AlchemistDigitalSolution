import ipaddress, socket, time, re, xml.etree.ElementTree as ET
from urllib.parse import urlparse, urljoin, quote
import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; LeadResearchAssistant/1.0)"}
def validate_public_url(url):
    p=urlparse(url)
    if p.scheme not in ("http","https") or not p.hostname: raise ValueError("Only public http/https URLs are allowed")
    if p.hostname in ("localhost",) or p.hostname.endswith(".local"): raise ValueError("Local URLs are not allowed")
    for info in socket.getaddrinfo(p.hostname,None):
        if not ipaddress.ip_address(info[4][0]).is_global: raise ValueError("Private network URLs are blocked")
    return p
def fetch_one(url):
    validate_public_url(url)
    r=requests.get(url,headers=HEADERS,timeout=12,allow_redirects=False)
    if 300 <= r.status_code < 400:
        target=urljoin(url,r.headers.get("Location",""))
        validate_public_url(target)
        r=requests.get(target,headers=HEADERS,timeout=12,allow_redirects=False)
    r.raise_for_status()
    return r.text[:1500000],dict(r.headers)
def fetch_company_website(url):
    p=validate_public_url(url); base=f"{p.scheme}://{p.netloc}"
    pages=[]; contacts=[]; socials=[]; links=[]
    for path in dict.fromkeys([p.path or "/", "/about", "/services", "/pricing"]):
        u=urljoin(base,path)
        try:
            html,headers=fetch_one(u); soup=BeautifulSoup(html,"lxml")
            for tag in soup(["script","style","noscript","svg"]): tag.decompose()
            title=soup.title.get_text(" ",strip=True) if soup.title else ""
            meta=soup.find("meta",attrs={"name":re.compile("description",re.I)})
            text=" ".join(soup.stripped_strings)
            pages.append({"url":u,"title":title,"description":meta.get("content","") if meta else "",
                          "text":text[:7000],"html":html[:50000],"headers":headers})
            for a in soup.find_all("a",href=True):
                href=urljoin(u,a["href"])
                if href.startswith("mailto:") or "contact" in href.lower(): contacts.append(href)
                if any(x in href.lower() for x in ["linkedin.com","facebook.com","instagram.com","x.com","twitter.com"]): socials.append(href)
                if href.startswith(base): links.append(href)
        except Exception as e: pages.append({"url":u,"error":str(e)})
    return {"pages":pages,"contact_links":list(dict.fromkeys(contacts))[:15],
            "social_links":list(dict.fromkeys(socials))[:15],"internal_links":list(dict.fromkeys(links))[:30]}
def detect_tech_and_signals(html_content, headers):
    h=html_content.lower(); tech=[]; analytics=[]; chat=[]; platforms=[]; gaps=[]
    checks={"WordPress":("wp-content" in h or "wp-includes" in h),"Shopify":("cdn.shopify.com" in h),
            "React":("react" in h or "data-reactroot" in h),"Next.js":"_next/static" in h,
            "Webflow":"webflow" in h,"Wix":"wixstatic.com" in h,"WooCommerce":"woocommerce" in h}
    tech=[k for k,v in checks.items() if v]
    platforms=[k for k in ["WordPress","Shopify","WooCommerce"] if k in tech]
    for token,name in [("gtag(","Google Analytics"),("googletagmanager.com","Google Tag Manager"),("hotjar","Hotjar"),("clarity.ms","Microsoft Clarity")]:
        if token in h: analytics.append(name)
    for token,name in [("intercom","Intercom"),("tawk.to","Tawk.to"),("crisp.chat","Crisp"),("drift.com","Drift")]:
        if token in h: chat.append(name)
    if not analytics: gaps.append("No common analytics marker detected in inspected HTML; verify manually.")
    if not chat: gaps.append("No common live-chat marker detected; assess whether support chat is useful.")
    if not any(x in h for x in ["og:title","twitter:card"]): gaps.append("Open Graph/social metadata marker not detected.")
    if headers.get("Server"): tech.append("Server header: "+headers["Server"][:80])
    return {"technologies":tech,"analytics":analytics,"chat_tools":chat,"cms_or_platform":platforms,"observable_opportunities":gaps}
def search_recent_company_news(company_name):
    url="https://news.google.com/rss/search?q="+quote('"'+company_name+'"')+"&hl=en-US&gl=US&ceid=US:en"
    try:
        validate_public_url(url); r=requests.get(url,headers=HEADERS,timeout=10); r.raise_for_status()
        root=ET.fromstring(r.text); items=[]
        for item in root.findall(".//item")[:6]:
            items.append({"title":item.findtext("title",""),"link":item.findtext("link",""),"published":item.findtext("pubDate","")})
        return items
    except Exception as e: return [{"title":"News lookup unavailable","link":"","published":str(e)}]
