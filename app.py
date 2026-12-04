"""MAHLIKA local free starter. Python standard library only."""
import html, json, os, sqlite3, threading, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(ROOT, "mahlika.db")
CFG = os.path.join(ROOT, "config.json")
DEFAULT = {
    "host": "127.0.0.1", "port": 8765, "refresh_minutes": 30,
    "auto_collect": True, "auto_publish": False, "max_articles_per_category": 15,
    "categories": {
        "Global Finance": '"finance" OR "financial markets" OR economy',
        "Crypto": "cryptocurrency OR bitcoin OR ethereum",
        "Forex": "forex OR currency markets OR exchange rates",
        "Stocks": "stock market OR shares OR equities",
        "Commodities": "gold price OR oil price OR commodities",
        "Central Banks": "central bank OR interest rates OR monetary policy"
    }
}
def config():
    if not os.path.exists(CFG):
        with open(CFG, "w", encoding="utf-8") as f: json.dump(DEFAULT, f, indent=2)
    with open(CFG, encoding="utf-8") as f: c = json.load(f)
    for k, v in DEFAULT.items(): c.setdefault(k, v)
    return c
C = config()

def connect():
    db = sqlite3.connect(DB, timeout=20)
    db.execute("""CREATE TABLE IF NOT EXISTS articles(
      id INTEGER PRIMARY KEY, url TEXT UNIQUE, title TEXT, source TEXT,
      published TEXT, category TEXT, collected TEXT)""")
    db.commit()
    return db

def collect():
    db = connect(); added = 0; errors = []
    for category, query in C["categories"].items():
        try:
            params = urllib.parse.urlencode({
                "query": query, "mode": "ArtList", "format": "json",
                "sort": "DateDesc", "maxrecords": min(50, int(C["max_articles_per_category"]))
            })
            req = urllib.request.Request(
                "https://api.gdeltproject.org/api/v2/doc/doc?" + params,
                headers={"User-Agent": "MAHLIKA-Free-Starter/1.0"})
            with urllib.request.urlopen(req, timeout=25) as r:
                articles = json.loads(r.read().decode("utf-8", "replace")).get("articles", [])
            for a in articles:
                url, title = (a.get("url") or "").strip(), (a.get("title") or "").strip()
                if not url or not title: continue
                cur = db.execute(
                    "INSERT OR IGNORE INTO articles(url,title,source,published,category,collected) VALUES(?,?,?,?,?,?)",
                    (url, title, a.get("domain", "Unknown"), a.get("seendate", ""),
                     category, datetime.now(timezone.utc).isoformat()))
                added += cur.rowcount
            db.commit()
            time.sleep(1)
        except Exception as e:
            errors.append(category + ": " + str(e))
    db.close()
    return added, errors

def stories():
    db = connect()
    rows = db.execute("SELECT title,source,published,category,url FROM articles ORDER BY collected DESC LIMIT 200").fetchall()
    db.close()
    return rows

def draft(r):
    title, source, published, category, url = r
    return (f"MAHLIKA | {category.upper()}\\n\\n{title}\\nSource: {source}\\n"
            f"Published: {published or 'Not supplied'}\\nOriginal: {url}\\n\\n"
            "Verify the original report and relevant facts before publication.\\n"
            "MAHLIKA — Understand the World. Follow the Markets.\\n"
            "For information and education only. Not investment advice.")

def esc(x): return html.escape(str(x or ""))
def render(message=""):
    rows = stories()
    items = "".join(
      f'<article><small>{esc(r[3])} · {esc(r[1])} · {esc(r[2] or "Date unavailable")}</small>'
      f'<h3>{esc(r[0])}</h3><a href="{esc(r[4])}" target="_blank" rel="noopener">Open source</a>'
      f'<details><summary>Prepare draft</summary><textarea readonly>{esc(draft(r))}</textarea></details></article>'
      for r in rows)
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>MAHLIKA Control Center</title><style>
body{{background:#101010;color:#f5f1e8;font:15px Arial;margin:0}}header{{padding:24px max(18px,calc((100% - 980px)/2));background:#191919;border-bottom:1px solid #b49350}}
main{{max-width:980px;margin:24px auto;padding:0 18px}}.gold,a,summary{{color:#dfc27b}}.gold{{letter-spacing:4px;font-weight:bold}}
.panel,article{{background:#191919;border:1px solid #39342a;border-radius:10px;padding:18px;margin-bottom:14px}}
button{{background:#d0ae66;border:0;border-radius:6px;padding:12px 18px;font-weight:bold;cursor:pointer}}
small,.muted{{color:#b9b2a5}}article h3{{font-size:17px}}textarea{{box-sizing:border-box;width:100%;height:180px;background:#101010;color:#eee;padding:10px;border:1px solid #555}}
</style></head><body><header><div class="gold">MAHLIKA</div><h1>Global Financial News</h1><div class="muted">Understand the World. Follow the Markets.</div></header>
<main><section class="panel"><h2>Control Center</h2><p class="muted">Free local starter · public GDELT news discovery · local SQLite archive</p>
<form method="post" action="/collect"><button>Collect now</button></form><p class="gold">{esc(message)}</p>
<p class="muted">Saved stories: {len(rows)} · Scheduled collection: {'On' if C.get('auto_collect') else 'Off'} · Social auto-publishing: Not connected</p>
<p class="muted">Headlines and links only. Source verification is required. This is not a live market-price feed.</p></section>
<section class="panel"><h2>Latest stories</h2>{items or '<p>No stories yet. Click Collect now.</p>'}</section>
<p class="muted">For information and education only. Not investment advice.</p></main></body></html>"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/": self.send_error(404); return
        body = render().encode()
        self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        if self.path != "/collect": self.send_error(404); return
        n, errors = collect()
        msg = f"Collection finished: {n} new stories saved."
        if errors: msg += f" {len(errors)} category request(s) failed; retry later."
        body = render(msg).encode()
        self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, fmt, *args): print("[MAHLIKA]", fmt % args)

def scheduler():
    while True:
        if C.get("auto_collect", True):
            try:
                n, errors = collect()
                print(f"[MAHLIKA] Scheduled: {n} new stories; {len(errors)} request issue(s).")
            except Exception as e: print("[MAHLIKA] Error:", e)
        time.sleep(max(5, int(C.get("refresh_minutes", 30))) * 60)

if __name__ == "__main__":
    connect().close()
    if C.get("auto_collect", True):
        threading.Thread(target=scheduler, daemon=True).start()
    host, port = C.get("host", "127.0.0.1"), int(C.get("port", 8765))
    print(f"MAHLIKA running at http://{host}:{port} — Ctrl+C to stop")
    ThreadingHTTPServer((host, port), Handler).serve_forever()
