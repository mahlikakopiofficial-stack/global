"""MAHLIKA local editorial desk. Python standard library only; no financial execution."""
import html, json, os, secrets, sqlite3, threading, time, urllib.parse, urllib.request, urllib.error, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(ROOT, "mahlika.db")
CFG = os.path.join(ROOT, "config.json")
DEFAULT = {
    "host": "127.0.0.1", "port": 8765, "refresh_minutes": 30,
    "auto_collect": True, "auto_publish": False, "max_articles_per_category": 15,
    "request_timeout_seconds": 20,
    "categories": {
        "Global Finance": '"finance" OR "financial markets" OR economy',
        "Crypto": "cryptocurrency OR bitcoin OR ethereum",
        "Forex": "forex OR currency markets OR exchange rates",
        "Stocks": "stock market OR shares OR equities",
        "Commodities": "gold price OR oil price OR commodities",
        "Central Banks": "central bank OR interest rates OR monetary policy"
    },
    "rss_feeds": [
        {"name": "Federal Reserve", "url": "https://www.federalreserve.gov/feeds/press_all.xml", "category": "Central Banks"},
        {"name": "European Central Bank", "url": "https://www.ecb.europa.eu/rss/press.html", "category": "Central Banks"},
        {"name": "Bank of England", "url": "https://www.bankofengland.co.uk/rss/news", "category": "Central Banks"}
    ]
}
def load_config():
    if not os.path.exists(CFG):
        with open(CFG, "w", encoding="utf-8") as f: json.dump(DEFAULT, f, indent=2)
    with open(CFG, encoding="utf-8") as f: c = json.load(f)
    for k, v in DEFAULT.items(): c.setdefault(k, v)
    return c
C = load_config()
def now(): return datetime.now(timezone.utc).isoformat()
def db_connect():
    db = sqlite3.connect(DB, timeout=20)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS articles(
      id INTEGER PRIMARY KEY, url TEXT UNIQUE NOT NULL, title TEXT NOT NULL,
      source TEXT, published TEXT, category TEXT, collected TEXT NOT NULL,
      summary TEXT DEFAULT '')""")
    db.execute("""CREATE TABLE IF NOT EXISTS drafts(
      id INTEGER PRIMARY KEY, article_id INTEGER, title TEXT NOT NULL,
      body TEXT NOT NULL, channel TEXT DEFAULT 'manual', status TEXT NOT NULL DEFAULT 'draft',
      created TEXT NOT NULL, updated TEXT NOT NULL,
      FOREIGN KEY(article_id) REFERENCES articles(id))""")
    db.execute("""CREATE TABLE IF NOT EXISTS events(
      id INTEGER PRIMARY KEY, created TEXT NOT NULL, level TEXT NOT NULL, message TEXT NOT NULL)""")
    db.commit()
    return db
def event(level, message):
    db=db_connect(); db.execute("INSERT INTO events(created,level,message) VALUES(?,?,?)",(now(),level,str(message)[:500])); db.commit(); db.close()
def safe_http_url(url):
    try:
        p=urllib.parse.urlparse(url)
        return p.scheme in ("http","https") and bool(p.netloc) and not p.username and not p.password
    except Exception: return False
def http_get(url, accept="*/*"):
    if not safe_http_url(url): raise ValueError("Only valid public HTTP(S) source URLs are allowed.")
    req=urllib.request.Request(url,headers={"User-Agent":"MAHLIKA-NewsDesk/1.0 (source discovery)","Accept":accept})
    with urllib.request.urlopen(req,timeout=int(C.get("request_timeout_seconds",20))) as r:
        return r.read(4_000_000).decode("utf-8","replace")
def save_article(db, url, title, source, published, category, summary=""):
    if not safe_http_url(url) or not title.strip(): return 0
    cur=db.execute("""INSERT OR IGNORE INTO articles(url,title,source,published,category,collected,summary)
      VALUES(?,?,?,?,?,?,?)""",(url,title.strip()[:500],source or "Unknown",published or "",category,now(),summary[:1000]))
    return cur.rowcount
def collect_gdelt(db):
    added=0; errors=[]
    for category,query in C.get("categories",{}).items():
        try:
            params=urllib.parse.urlencode({"query":query,"mode":"ArtList","format":"json","sort":"DateDesc","maxrecords":min(50,int(C.get("max_articles_per_category",15)))})
            data=json.loads(http_get("https://api.gdeltproject.org/api/v2/doc/doc?"+params,"application/json"))
            for a in data.get("articles",[]):
                url=(a.get("url") or "").strip()
                added += save_article(db,url,(a.get("title") or "").strip(),a.get("domain","Unknown"),a.get("seendate",""),category)
            time.sleep(.5)
        except Exception as e: errors.append(category+": "+str(e)[:180])
    return added,errors
def collect_rss(db):
    added=0; errors=[]
    for feed in C.get("rss_feeds",[]):
        try:
            root=ET.fromstring(http_get(feed["url"],"application/rss+xml, application/atom+xml, application/xml"))
            entries=root.findall(".//item")
            if not entries:
                entries=[e for e in root.iter() if e.tag.endswith("entry")]
            for item in entries[:30]:
                def child_text(names):
                    for node in list(item):
                        if node.tag.split("}")[-1] in names:
                            if node.text: return node.text.strip()
                            href=node.attrib.get("href")
                            if href: return href
                    return ""
                title=child_text({"title"})
                url=child_text({"link"})
                if not url:
                    for node in list(item):
                        if node.tag.split("}")[-1]=="link" and node.attrib.get("href"): url=node.attrib["href"]; break
                published=child_text({"pubDate","published","updated","date"})
                summary=child_text({"description","summary","content"})
                added += save_article(db,url,title,feed.get("name","RSS"),published,feed.get("category","Global Finance"),summary)
        except Exception as e: errors.append(str(feed.get("name","RSS"))+": "+str(e)[:180])
    return added,errors
def collect():
    db=db_connect()
    try:
        a,e=collect_gdelt(db); b,f=collect_rss(db); db.commit()
        event("INFO",f"Collection finished: {a+b} new items; {len(e+f)} source errors.")
        return a+b,e+f
    finally: db.close()
def make_draft(article):
    title=article["title"]; source=article["source"]; url=article["url"]; category=article["category"]
    return (f"MAHLIKA | {category.upper()}\n\n{title}\n\n"
      "What happened:\n[Summarise only after reading and verifying the original source.]\n\n"
      "Why it matters:\n[Explain the context neutrally. Distinguish confirmed facts from analysis.]\n\n"
      f"Source: {source}\nOriginal report: {url}\n\n"
      "MAHLIKA — Understand the World. Follow the Markets.\n"
      "For information and education only. Not investment advice.")
def create_draft(article_id):
    db=db_connect(); a=db.execute("SELECT * FROM articles WHERE id=?",(article_id,)).fetchone()
    if not a: db.close(); raise ValueError("Story not found.")
    body=make_draft(a)
    cur=db.execute("INSERT INTO drafts(article_id,title,body,channel,status,created,updated) VALUES(?,?,?,?,?,?,?)",
      (article_id,a["title"],body,"manual","draft",now(),now()))
    db.commit(); did=cur.lastrowid; db.close(); event("INFO",f"Draft #{did} created from story #{article_id}."); return did
def set_draft(draft_id,status,body=None):
    if status not in ("draft","review","approved","rejected"): raise ValueError("Invalid editorial status.")
    db=db_connect(); row=db.execute("SELECT * FROM drafts WHERE id=?",(draft_id,)).fetchone()
    if not row: db.close(); raise ValueError("Draft not found.")
    newbody=(body if body is not None else row["body"])[:12000]
    db.execute("UPDATE drafts SET status=?,body=?,updated=? WHERE id=?",(status,newbody,now(),draft_id))
    db.commit(); db.close(); event("INFO",f"Draft #{draft_id} moved to {status}.")
def rows(query,args=()):
    db=db_connect(); out=db.execute(query,args).fetchall(); db.close(); return out
def esc(v): return html.escape(str(v or ""),quote=True)
def page(message="", csrf_token=""):
    articles=rows("SELECT * FROM articles ORDER BY collected DESC LIMIT 100")
    drafts=rows("SELECT d.*,a.source,a.url FROM drafts d LEFT JOIN articles a ON a.id=d.article_id ORDER BY d.updated DESC LIMIT 100")
    counts={s:sum(1 for d in drafts if d["status"]==s) for s in ("draft","review","approved","rejected")}
    article_html="".join(
      f'<article><small>{esc(a["category"])} · {esc(a["source"])} · {esc(a["published"] or "Date unavailable")}</small>'
      f'<h3>{esc(a["title"])}</h3><a target="_blank" rel="noopener noreferrer" href="{esc(a["url"])}">Read original source</a>'
      f'<form method="post" action="/draft"><input type="hidden" name="csrf_token" value="{esc(csrf_token)}"><input type="hidden" name="article_id" value="{a["id"]}"><button>Create editorial draft</button></form></article>'
      for a in articles)
    draft_html=""
    for d in drafts:
        draft_html += (f'<article><small>Draft #{d["id"]} · {esc(d["channel"])} · <b>{esc(d["status"].upper())}</b></small>'
          f'<h3>{esc(d["title"])}</h3><form method="post" action="/save"><input type="hidden" name="csrf_token" value="{esc(csrf_token)}">'
          f'<input type="hidden" name="draft_id" value="{d["id"]}"><textarea name="body">{esc(d["body"])}</textarea>'
          f'<div class="actions"><button name="status" value="draft">Save draft</button>'
          f'<button name="status" value="review">Send to review</button>'
          f'<button name="status" value="approved">Approve for publishing</button>'
          f'<button name="status" value="rejected">Reject</button></div></form>'
          f'<small>Source: {esc(d["source"])} · <a href="{esc(d["url"])}" target="_blank" rel="noopener">Open original</a></small></article>')
    msg=f'<p class="notice">{esc(message)}</p>' if message else ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MAHLIKA Control Center</title><style>
*{{box-sizing:border-box}}body{{background:#101010;color:#f5f1e8;font:15px Arial;margin:0;line-height:1.5}}
header{{padding:22px max(18px,calc((100% - 1080px)/2));background:#191919;border-bottom:1px solid #b49350}}
main{{max-width:1080px;margin:22px auto;padding:0 16px}}.gold,a,summary{{color:#dfc27b}}.brand{{letter-spacing:5px;color:#dfc27b;font-weight:bold}}
.panel,article{{background:#191919;border:1px solid #39342a;border-radius:10px;padding:16px;margin-bottom:14px}}
button{{background:#d0ae66;color:#17130b;border:0;border-radius:6px;padding:10px 13px;font-weight:bold;cursor:pointer;margin:5px 5px 5px 0}}
textarea{{width:100%;min-height:190px;background:#101010;color:#eee;padding:12px;border:1px solid #555;border-radius:6px;font:14px/1.5 Arial}}
small,.muted{{color:#b9b2a5}}article h3{{font-size:17px}}.notice{{color:#f3d58d}}.stats{{display:flex;gap:12px;flex-wrap:wrap}}.stat{{background:#24211b;padding:10px 14px;border-radius:8px}}
</style></head><body><header><div class="brand">MAHLIKA</div><h1>Global Financial News Desk</h1><div class="muted">Understand the World. Follow the Markets.</div></header>
<main>{msg}<section class="panel"><h2>Control center</h2><p class="muted">Local editorial workspace · public source discovery · local SQLite archive</p>
<form method="post" action="/collect"><input type="hidden" name="csrf_token" value="{esc(csrf_token)}"><button>Collect latest news now</button></form>
<div class="stats"><span class="stat">Stories: {len(articles)}</span><span class="stat">Drafts: {counts["draft"]}</span><span class="stat">In review: {counts["review"]}</span><span class="stat">Approved: {counts["approved"]}</span></div>
<p class="muted">Auto-collection: {"On" if C.get("auto_collect") else "Off"} · Interval: {int(C.get("refresh_minutes",30))} minutes · Social publishing: OFF until official account setup and tests.</p>
<p class="muted">GDELT is discovery, not verification. Review each original source. No live market prices or trading execution are provided.</p></section>
<section><h2>Editorial queue</h2>{draft_html or '<p class="muted">No drafts yet. Create a draft from a story below.</p>'}</section>
<section><h2>Latest source discoveries</h2>{article_html or '<p class="muted">No stories collected yet. Select Collect latest news now.</p>'}</section>
<p class="muted">MAHLIKA is an educational financial-media project. For information and education only; not investment advice.</p></main></body></html>"""
class Handler(BaseHTTPRequestHandler):
    def send_page(self,message="",status=200):
        token=secrets.token_urlsafe(24)
        body=page(message,token).encode("utf-8"); self.send_response(status)
        self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Content-Length",str(len(body)))
        self.send_header("X-Content-Type-Options","nosniff"); self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Cache-Control","no-store")
        self.send_header("Set-Cookie","mahlika_csrf="+token+"; HttpOnly; SameSite=Strict; Path=/")
        self.end_headers(); self.wfile.write(body)
    def form(self):
        raw_length=self.headers.get("Content-Length","0")
        if not raw_length.isdigit() or int(raw_length)>20000:
            raise ValueError("Invalid or oversized form submission.")
        data=urllib.parse.parse_qs(self.rfile.read(int(raw_length)).decode("utf-8","replace"))
        return {k:v[0] for k,v in data.items()}
    def csrf_valid(self,form):
        cookie=""
        for part in self.headers.get("Cookie","").split(";"):
            key,sep,value=part.strip().partition("=")
            if sep and key=="mahlika_csrf": cookie=value
        submitted=form.get("csrf_token","")
        host=self.headers.get("Host","").split(":")[0].strip("[]").lower()
        if host not in ("127.0.0.1","localhost","::1"): return False
        origin=self.headers.get("Origin")
        if origin and not origin.startswith("http://"+self.headers.get("Host","")): return False
        return bool(cookie and submitted and secrets.compare_digest(cookie,submitted))
    def do_GET(self):
        if self.path!="/": self.send_error(404); return
        self.send_page()
    def do_POST(self):
        if self.path not in ("/collect","/draft","/save"): self.send_error(404); return
        try:
            f=self.form()
            if not self.csrf_valid(f):
                self.send_page("Request rejected by local security check. Reload the dashboard and try again.",403); return
            if self.path=="/collect":
                n,errors=collect(); msg=f"Collection complete: {n} new stories. {len(errors)} source issue(s)."
            else:
                if self.path=="/draft":
                    did=create_draft(int(f.get("article_id","0"))); msg=f"Draft #{did} created. Edit it in the editorial queue."
                else:
                    did=int(f.get("draft_id","0")); set_draft(did,f.get("status","draft"),f.get("body","")); msg=f"Draft #{did} saved as {f.get('status','draft')}."
            self.send_page(msg)
        except Exception as e:
            event("ERROR",str(e)); self.send_page("Action could not be completed: "+str(e)[:180],400)
    def log_message(self,fmt,*args): print("[MAHLIKA]",fmt%args)
def scheduler():
    while True:
        if C.get("auto_collect",True):
            try:
                n,errors=collect(); print(f"[MAHLIKA] Scheduled collection: {n} new stories, {len(errors)} source issue(s).")
            except Exception as e: event("ERROR",str(e))
        time.sleep(max(5,int(C.get("refresh_minutes",30)))*60)
if __name__=="__main__":
    db_connect().close()
    if C.get("auto_collect",True): threading.Thread(target=scheduler,daemon=True).start()
    host,port=C.get("host","127.0.0.1"),int(C.get("port",8765))
    print(f"MAHLIKA running at http://{host}:{port} — Ctrl+C to stop")
    ThreadingHTTPServer((host,port),Handler).serve_forever()
