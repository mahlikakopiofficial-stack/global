"""MAHLIKA local editorial desk. Python standard library only; no financial execution."""
import html, json, os, secrets, sqlite3, threading, time, urllib.parse, urllib.request, urllib.error, xml.etree.ElementTree as ET
import market_data
import economic_calendar
import publisher
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(ROOT, "mahlika.db")
CFG = os.path.join(ROOT, "config.json")
DEFAULT = {
    "host": "127.0.0.1", "port": 8765, "refresh_minutes": 30,
    "auto_collect": True, "auto_publish": False, "max_articles_per_category": 15,
    "request_timeout_seconds": 20, "market_data_refresh_hours": 12, "auto_refresh_public_data": True,
    "auto_crypto_refresh": True, "crypto_refresh_minutes": 15,
    "publisher": {
        "enabled": False, "dry_run": True, "market_brief_interval_hours": 12,
        "auto_publish_market_briefs": False, "auto_publish_major_news": False,
        "major_news_requires_review": True, "platforms": ["instagram", "youtube"]
    },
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
        {"name": "Bank of England", "url": "https://www.bankofengland.co.uk/rss/news", "category": "Central Banks"},
        {"name": "BLS Latest Releases", "url": "https://www.bls.gov/feed/bls_latest.rss", "category": "Economic Data"},
        {"name": "BLS Consumer Price Index", "url": "https://blsmon1.bls.gov/feed/cpi_latest.rss", "category": "Economic Data"},
        {"name": "BLS Employment Situation", "url": "https://blsmon1.bls.gov/feed/empsit.rss", "category": "Economic Data"},
        {"name": "EIA Today in Energy", "url": "https://www.eia.gov/rss/todayinenergy.xml", "category": "Energy and Commodities"},
        {"name": "EIA Press Releases", "url": "https://www.eia.gov/rss/press_rss.xml", "category": "Energy and Commodities"},
        {"name": "Bank for International Settlements", "url": "https://www.bis.org/doclist/all_pressrels.rss", "category": "Central Banks"},
        {"name": "Bank of Japan — What's New", "url": "https://www.boj.or.jp/en/rss/whatsnew.xml", "category": "Central Banks"},
        {"name": "Reserve Bank of Australia — Media Releases", "url": "https://www.rba.gov.au/rss/rss-cb-media-releases.xml", "category": "Central Banks"},
        {"name": "Bank of Canada — Press Releases", "url": "https://www.bankofcanada.ca/content_type/press-releases/feed/", "category": "Central Banks"},
        {"name": "US Securities and Exchange Commission — Press Releases", "url": "https://www.sec.gov/rss/news/press.xml", "category": "Regulation and Markets"},
        {"name": "Eurostat — Economy and Finance News Releases", "url": "https://ec.europa.eu/eurostat/en/search?_estatsearchportlet_WAR_estatsearchportlet_collection=CAT_PREREL&_estatsearchportlet_WAR_estatsearchportlet_theme=PER_ECOFIN&p_p_id=estatsearchportlet_WAR_estatsearchportlet&p_p_lifecycle=2&p_p_mode=view&p_p_resource_id=atom&p_p_state=maximized", "category": "Economic Data"}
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
    db.execute("PRAGMA foreign_keys=ON")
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
    db.execute("""CREATE TABLE IF NOT EXISTS source_health(
      name TEXT PRIMARY KEY, url TEXT NOT NULL, category TEXT NOT NULL DEFAULT '',
      last_checked TEXT NOT NULL, last_success TEXT DEFAULT '', latest_published TEXT DEFAULT '',
      latest_title TEXT DEFAULT '', item_count INTEGER NOT NULL DEFAULT 0,
      status TEXT NOT NULL, error TEXT DEFAULT '')""")
    db.execute("""CREATE TABLE IF NOT EXISTS fx_rates(
      base TEXT NOT NULL, quote TEXT NOT NULL, rate REAL NOT NULL, rate_date TEXT NOT NULL,
      provider TEXT NOT NULL, source_url TEXT NOT NULL, data_type TEXT NOT NULL,
      fetched_at TEXT NOT NULL, PRIMARY KEY(base, quote))""")
    db.execute("""CREATE TABLE IF NOT EXISTS asset_rates(
      base TEXT NOT NULL, quote TEXT NOT NULL, label TEXT NOT NULL, asset_class TEXT NOT NULL,
      rate REAL NOT NULL, rate_date TEXT NOT NULL, provider TEXT NOT NULL,
      source_url TEXT NOT NULL, data_type TEXT NOT NULL, fetched_at TEXT NOT NULL,
      PRIMARY KEY(base, quote))""")
    db.execute("""CREATE TABLE IF NOT EXISTS market_history(
      base TEXT NOT NULL, quote TEXT NOT NULL, label TEXT NOT NULL, asset_class TEXT NOT NULL,
      rate REAL NOT NULL, rate_date TEXT NOT NULL, provider TEXT NOT NULL,
      captured_at TEXT NOT NULL, PRIMARY KEY(base, quote, rate_date))""")
    db.execute("""CREATE TABLE IF NOT EXISTS crypto_market(
      symbol TEXT PRIMARY KEY, base TEXT NOT NULL, quote TEXT NOT NULL, last_price REAL NOT NULL,
      price_change_percent_24h REAL NOT NULL, high_price_24h REAL NOT NULL, low_price_24h REAL NOT NULL,
      base_volume_24h REAL NOT NULL, quote_volume_24h REAL NOT NULL,
      observed_at TEXT NOT NULL, provider TEXT NOT NULL, source_url TEXT NOT NULL, fetched_at TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS crypto_history(
      symbol TEXT NOT NULL, observed_at TEXT NOT NULL, last_price REAL NOT NULL,
      price_change_percent_24h REAL NOT NULL, provider TEXT NOT NULL,
      PRIMARY KEY(symbol, observed_at))""")
    db.execute("""CREATE TABLE IF NOT EXISTS publishing_queue(
      id INTEGER PRIMARY KEY, content_type TEXT NOT NULL, content_key TEXT NOT NULL UNIQUE,
      title TEXT NOT NULL, caption TEXT NOT NULL, video_script TEXT NOT NULL,
      source_urls_json TEXT NOT NULL, platforms_json TEXT NOT NULL, status TEXT NOT NULL,
      created_at TEXT NOT NULL, media_path TEXT DEFAULT '', media_url TEXT DEFAULT '',
      published_at TEXT DEFAULT '', last_error TEXT DEFAULT '')""")
    db.execute("""CREATE TABLE IF NOT EXISTS macro_indicators(
      series_id TEXT PRIMARY KEY, label TEXT NOT NULL, unit TEXT NOT NULL, value REAL NOT NULL,
      period TEXT NOT NULL, observation_year INTEGER NOT NULL, observation_period TEXT NOT NULL,
      footnote TEXT DEFAULT '', provider TEXT NOT NULL, source_url TEXT NOT NULL,
      data_type TEXT NOT NULL, fetched_at TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS calendar_events(
      uid TEXT PRIMARY KEY, summary TEXT NOT NULL, start_utc TEXT NOT NULL, start_local TEXT NOT NULL,
      timezone TEXT NOT NULL, country TEXT NOT NULL, classification TEXT NOT NULL,
      status TEXT NOT NULL DEFAULT 'CONFIRMED', description TEXT DEFAULT '',
      event_url TEXT DEFAULT '', source TEXT NOT NULL, source_url TEXT NOT NULL,
      fetched_at TEXT NOT NULL)""")
    calendar_columns={row[1] for row in db.execute("PRAGMA table_info(calendar_events)").fetchall()}
    if "status" not in calendar_columns:
        db.execute("ALTER TABLE calendar_events ADD COLUMN status TEXT NOT NULL DEFAULT 'CONFIRMED'")
    if "event_url" not in calendar_columns:
        db.execute("ALTER TABLE calendar_events ADD COLUMN event_url TEXT NOT NULL DEFAULT ''")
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
def parse_rss(xml_text, feed):
    """Parse RSS 2.0, RSS 1.0/RDF and Atom entries into normalized article records."""
    if "<!DOCTYPE" in xml_text.upper() or "<!ENTITY" in xml_text.upper():
        raise ValueError("RSS feed includes a prohibited DTD/entity declaration.")
    root=ET.fromstring(xml_text)
    entries=[node for node in root.iter() if node.tag.split("}")[-1] in ("item","entry")]
    parsed=[]
    for item in entries[:50]:
        children=list(item)
        def child_text(names):
            for node in children:
                if node.tag.split("}")[-1] in names and node.text and node.text.strip():
                    return node.text.strip()
            return ""
        title=child_text({"title"})
        url=child_text({"link"})
        link_candidates=[]
        for node in children:
            if node.tag.split("}")[-1]=="link":
                href=node.attrib.get("href","").strip()
                if href:
                    rel=node.attrib.get("rel","alternate").lower()
                    link_candidates.append((0 if rel in ("alternate","") else 1,href))
        if not url and link_candidates:
            url=sorted(link_candidates)[0][1]
        if not url:
            about=next((value for key,value in item.attrib.items() if key.split("}")[-1]=="about"),"")
            url=about.strip()
        if not url:
            continue
        url=urllib.parse.urljoin(feed["url"],url)
        if not title or not safe_http_url(url):
            continue
        published=child_text({"pubDate","published","updated","date"})
        summary=child_text({"description","summary","content"})
        parsed.append({
            "url":url,"title":title,"source":feed.get("name","RSS"),
            "published":published,"category":feed.get("category","Global Finance"),
            "summary":summary
        })
    return parsed

def record_source_health(db, feed, status, item_count=0, latest=None, error=""):
    """Persist the last poll result while retaining the last successful check on failures."""
    latest = latest or {}
    stamp = now()
    success = stamp if status == "OK" else None
    db.execute("""INSERT INTO source_health(name,url,category,last_checked,last_success,latest_published,
      latest_title,item_count,status,error) VALUES(?,?,?,?,?,?,?,?,?,?)
      ON CONFLICT(name) DO UPDATE SET
      url=excluded.url, category=excluded.category, last_checked=excluded.last_checked,
      last_success=COALESCE(excluded.last_success,source_health.last_success),
      latest_published=CASE WHEN excluded.status='OK' THEN excluded.latest_published ELSE source_health.latest_published END,
      latest_title=CASE WHEN excluded.status='OK' THEN excluded.latest_title ELSE source_health.latest_title END,
      item_count=excluded.item_count, status=excluded.status, error=excluded.error""",
      (feed.get("name","RSS"),feed.get("url",""),feed.get("category",""),stamp,success,
       latest.get("published",""),latest.get("title",""),int(item_count),status,str(error)[:300]))


def collect_rss(db):
    added=0; errors=[]
    for feed in C.get("rss_feeds",[]):
        try:
            xml_text=http_get(feed["url"],"application/rss+xml, application/atom+xml, application/xml")
            items=parse_rss(xml_text,feed)
            for item in items:
                added += save_article(db,item["url"],item["title"],item["source"],
                                      item["published"],item["category"],item["summary"])
            record_source_health(db,feed,"OK",len(items),items[0] if items else {})
        except Exception as e:
            message=str(e)[:180]
            errors.append(str(feed.get("name","RSS"))+": "+message)
            record_source_health(db,feed,"ERROR",0,error=message)
    return added,errors
def collect():
    db=db_connect()
    try:
        a,e=collect_gdelt(db); b,f=collect_rss(db); db.commit()
        for issue in e+f:
            event("WARN","Source collection issue: "+issue)
        event("INFO",f"Collection finished: {a+b} new items; {len(e+f)} source errors.")
        return a+b,e+f
    finally: db.close()
def make_draft(article, format_type="news_brief"):
    title=article["title"]; source=article["source"]; url=article["url"]; category=article["category"]
    common=(f"MAHLIKA | {category.upper()}\n\n{title}\n\n")
    templates={
      "news_brief": common +
        "What happened:\n[Summarise only after reading and verifying the original source.]\n\n"
        "Why it matters:\n[Explain the context neutrally. Separate facts from analysis.]\n\n"
        "What remains unclear:\n[Note missing context or uncertainty.]\n\n",
      "social_caption": common +
        "[Write a concise, factual summary in original wording after checking the linked report.]\n\n"
        "Key context: [One useful, neutral point.]\n"
        "Read more: [Keep the original source link.]\n\n",
      "youtube_short": common +
        "Target duration: 30–60 seconds\n\n"
        "0–5 sec — Opening:\n[Introduce the verified development clearly; avoid sensationalism.]\n\n"
        "5–20 sec — What happened:\n[State the key facts, date and source.]\n\n"
        "20–45 sec — Why it matters:\n[Explain one important point in plain language.]\n\n"
        "45–60 sec — Closing:\n[Summarise the context and say: Understand the World. Follow the Markets.]\n\n",
      "youtube_briefing": common +
        "Target duration: 2–4 minutes\n\n"
        "Opening:\n[Set the topic and date.]\n\n"
        "Verified developments:\n[Explain the central facts with source attribution.]\n\n"
        "Background and context:\n[Explain what viewers need to know.]\n\n"
        "Why it matters:\n[Explain broad implications without predicting markets.]\n\n"
        "Uncertainties and caveats:\n[State what is unknown or data limitations.]\n\n"
        "Closing:\nUnderstand the World. Follow the Markets.\n\n",
      "youtube_script": common +
        "Opening:\n[Introduce the development without sensationalism.]\n\n"
        "What happened:\n[Explain the verified facts and date.]\n\n"
        "Why it matters:\n[Explain the wider context in plain language.]\n\n"
        "Important caveat:\n[State what is uncertain or not yet known.]\n\n"
        "Closing:\nUnderstand the World. Follow the Markets.\n\n",
      "explainer": common +
        "The key question:\n[State the question viewers need answered.]\n\n"
        "Background:\n[Add independently verified context.]\n\n"
        "What this could mean:\n[Explain possible broad implications without predicting outcomes.]\n\n"
        "What we do not know:\n[Explain the limits of available information.]\n\n"
    }
    if format_type not in templates: raise ValueError("Unknown editorial format.")
    return (templates[format_type] +
      f"Source: {source}\nOriginal report: {url}\n\n"
      "MAHLIKA — Understand the World. Follow the Markets.\n"
      "For information and education only. Not investment advice.")
def create_draft(article_id, format_type="news_brief"):
    db=db_connect(); a=db.execute("SELECT * FROM articles WHERE id=?",(article_id,)).fetchone()
    if not a: db.close(); raise ValueError("Story not found.")
    body=make_draft(a,format_type)
    cur=db.execute("INSERT INTO drafts(article_id,title,body,channel,status,created,updated) VALUES(?,?,?,?,?,?,?)",
      (article_id,a["title"],body,format_type,"draft",now(),now()))
    db.commit(); did=cur.lastrowid; db.close(); event("INFO",f"{format_type} draft #{did} created from story #{article_id}."); return did
def set_draft(draft_id,status,body=None):
    if status not in ("draft","review","approved","rejected"): raise ValueError("Invalid editorial status.")
    db=db_connect(); row=db.execute("SELECT * FROM drafts WHERE id=?",(draft_id,)).fetchone()
    if not row: db.close(); raise ValueError("Draft not found.")
    newbody=(body if body is not None else row["body"])[:12000]
    db.execute("UPDATE drafts SET status=?,body=?,updated=? WHERE id=?",(status,newbody,now(),draft_id))
    db.commit(); db.close(); event("INFO",f"Draft #{draft_id} moved to {status}.")
def _table_is_due(table, refresh_hours):
    result=rows(f"SELECT MAX(fetched_at) AS latest FROM {table}")
    latest=result[0]["latest"] if result else None
    if not latest: return True
    try:
        stamp=datetime.fromisoformat(latest)
        if stamp.tzinfo is None: stamp=stamp.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc)-stamp).total_seconds() >= max(1,int(refresh_hours))*3600
    except (TypeError,ValueError):
        return True

def refresh_crypto_market_data(force=False):
    """Refresh exchange-specific public Spot tickers; no account or trading credentials."""
    latest=rows("SELECT MAX(fetched_at) AS latest FROM crypto_market")
    stamp=latest[0]["latest"] if latest else None
    refresh_minutes=max(1,int(C.get("crypto_refresh_minutes",15)))
    due=True
    if stamp and not force:
        try:
            previous=datetime.fromisoformat(stamp)
            if previous.tzinfo is None: previous=previous.replace(tzinfo=timezone.utc)
            due=(datetime.now(timezone.utc)-previous).total_seconds() >= refresh_minutes*60
        except (TypeError,ValueError):
            due=True
    if not due:
        return {"updated":0,"skipped":True,"errors":[]}
    db=None
    try:
        records=market_data.fetch_crypto_spot_tickers()
        captured=market_data.fetched_at()
        db=db_connect()
        for item in records:
            db.execute("""INSERT INTO crypto_market(symbol,base,quote,last_price,price_change_percent_24h,
              high_price_24h,low_price_24h,base_volume_24h,quote_volume_24h,observed_at,provider,source_url,fetched_at)
              VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(symbol) DO UPDATE SET
              last_price=excluded.last_price,price_change_percent_24h=excluded.price_change_percent_24h,
              high_price_24h=excluded.high_price_24h,low_price_24h=excluded.low_price_24h,
              base_volume_24h=excluded.base_volume_24h,quote_volume_24h=excluded.quote_volume_24h,
              observed_at=excluded.observed_at,provider=excluded.provider,source_url=excluded.source_url,
              fetched_at=excluded.fetched_at""",
              (item["symbol"],item["base"],item["quote"],item["last_price"],item["price_change_percent_24h"],
               item["high_price_24h"],item["low_price_24h"],item["base_volume_24h"],item["quote_volume_24h"],
               item["observed_at"],item["provider"],item["source_url"],captured))
            db.execute("""INSERT OR IGNORE INTO crypto_history(symbol,observed_at,last_price,price_change_percent_24h,provider)
              VALUES(?,?,?,?,?)""",
              (item["symbol"],item["observed_at"],item["last_price"],item["price_change_percent_24h"],item["provider"]))
        db.commit()
        event("INFO",f"Updated {len(records)} public Binance Spot crypto tickers.")
        return {"updated":len(records),"skipped":False,"errors":[]}
    except Exception as exc:
        if db: db.rollback()
        issue=str(exc)[:200]
        event("ERROR","Crypto spot refresh failed: "+issue)
        return {"updated":0,"skipped":False,"errors":[issue]}
    finally:
        if db: db.close()


def _insert_publishing_package(package):
    db=db_connect()
    try:
        cur=db.execute("""INSERT OR IGNORE INTO publishing_queue(
          content_type,content_key,title,caption,video_script,source_urls_json,platforms_json,status,created_at)
          VALUES(?,?,?,?,?,?,?,?,?)""",
          (package["content_type"],package["content_key"],package["title"],package["caption"],
           package["video_script"],json.dumps(package["source_urls"]),json.dumps(package["platforms"]),
           package["status"],now()))
        db.commit()
        return cur.rowcount == 1
    finally:
        db.close()


def prepare_publishing_queue():
    """Prepare only attributed market briefs and conservative official-news candidates."""
    created={"market_brief":0,"major_news":0}
    # Price brief cadence is controlled independently from data collection.
    interval=max(1,int(C.get("publisher",{}).get("market_brief_interval_hours",12)))
    recent=rows("SELECT created_at FROM publishing_queue WHERE content_type='market_brief' ORDER BY id DESC LIMIT 1")
    due=not recent
    if recent:
        try:
            previous=datetime.fromisoformat(recent[0]["created_at"])
            if previous.tzinfo is None: previous=previous.replace(tzinfo=timezone.utc)
            due=(datetime.now(timezone.utc)-previous).total_seconds() >= interval*3600
        except (TypeError,ValueError):
            due=True
    if due:
        crypto_all=rows("SELECT * FROM crypto_market ORDER BY symbol")
        freshness_minutes=max(60,int(C.get("crypto_refresh_minutes",15))*4)
        crypto_cutoff=datetime.now(timezone.utc)-timedelta(minutes=freshness_minutes)
        crypto=[]
        for row in crypto_all:
            try:
                captured=datetime.fromisoformat(row["fetched_at"])
                if captured.tzinfo is None: captured=captured.replace(tzinfo=timezone.utc)
                if captured >= crypto_cutoff: crypto.append(row)
            except (TypeError,ValueError):
                continue
        fx_cutoff=(datetime.now(timezone.utc)-timedelta(days=5)).date().isoformat()
        fx=rows("SELECT * FROM fx_rates WHERE base='USD' AND rate_date>=? ORDER BY quote",(fx_cutoff,))
        if crypto or fx:
            snapshot=max([str(x["observed_at"]) for x in crypto] +
                         [str(x["rate_date"]) for x in fx], default=now())
            package=publisher.build_market_brief([dict(x) for x in crypto],
                                                  [dict(x) for x in fx], snapshot)
            if _insert_publishing_package(package):
                created["market_brief"]+=1
    stories=rows("SELECT * FROM articles ORDER BY collected DESC LIMIT 60")
    for story in stories:
        item=dict(story)
        if publisher.is_major_official_news(item):
            package=publisher.build_major_news_package(item)
            if _insert_publishing_package(package):
                created["major_news"]+=1
    if created["market_brief"] or created["major_news"]:
        event("INFO",f"Prepared publishing queue: {created['market_brief']} market brief(s), {created['major_news']} major-news candidate(s). Nothing was published.")
    return created


def refresh_public_data(force=False):
    """Refresh free reference FX, selected official US macro series and the BLS calendar."""
    result={"fx":0,"assets":0,"macro":0,"calendar":0,"skipped":[],"errors":[]}
    refresh_hours=int(C.get("market_data_refresh_hours",12))
    jobs=[
      ("fx","fx_rates",market_data.fetch_fx_rates,refresh_hours),
      ("assets","asset_rates",market_data.fetch_asset_reference_rates,refresh_hours),
      ("macro","macro_indicators",market_data.fetch_bls_indicators,24),
      ("calendar","calendar_events",economic_calendar.fetch_bls_calendar,refresh_hours)
    ]
    for name,table,fetcher,hours in jobs:
        # BLS v1 has a small daily request allowance; even manual refresh cannot bypass its 24h cache.
        if name=="macro" and not _table_is_due(table,24):
            result["skipped"].append(name); continue
        if not force and not _table_is_due(table,hours):
            result["skipped"].append(name); continue
        db=None
        try:
            payload=fetcher()
            if name=="assets":
                records=payload.get("records",[])
                result["errors"].extend("Asset reference: "+str(issue)[:180] for issue in payload.get("errors",[]))
                for issue in payload.get("errors",[]):
                    event("WARN","Asset reference unavailable: "+str(issue)[:300])
                if not records:
                    raise ValueError("No supported asset reference records were returned.")
            else:
                records=payload
            stamp=market_data.fetched_at()
            db=db_connect()
            if name=="fx":
                for item in records:
                    db.execute("""INSERT INTO fx_rates(base,quote,rate,rate_date,provider,source_url,data_type,fetched_at)
                      VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(base,quote) DO UPDATE SET
                      rate=excluded.rate,rate_date=excluded.rate_date,provider=excluded.provider,
                      source_url=excluded.source_url,data_type=excluded.data_type,fetched_at=excluded.fetched_at""",
                      (item["base"],item["quote"],item["rate"],item["rate_date"],item["provider"],item["source_url"],item["data_type"],stamp))
                    db.execute("""INSERT INTO market_history(base,quote,label,asset_class,rate,rate_date,provider,captured_at)
                      VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(base,quote,rate_date) DO UPDATE SET
                      rate=excluded.rate,provider=excluded.provider,captured_at=excluded.captured_at""",
                      (item["base"],item["quote"],item["base"]+"/"+item["quote"],"Foreign exchange",
                       item["rate"],item["rate_date"],item["provider"],stamp))
            elif name=="assets":
                for item in records:
                    db.execute("""INSERT INTO asset_rates(base,quote,label,asset_class,rate,rate_date,provider,
                      source_url,data_type,fetched_at) VALUES(?,?,?,?,?,?,?,?,?,?)
                      ON CONFLICT(base,quote) DO UPDATE SET
                      label=excluded.label,asset_class=excluded.asset_class,rate=excluded.rate,
                      rate_date=excluded.rate_date,provider=excluded.provider,source_url=excluded.source_url,
                      data_type=excluded.data_type,fetched_at=excluded.fetched_at""",
                      (item["base"],item["quote"],item["asset_label"],item["asset_class"],item["rate"],
                       item["rate_date"],item["provider"],item["source_url"],item["data_type"],stamp))
                    db.execute("""INSERT INTO market_history(base,quote,label,asset_class,rate,rate_date,provider,captured_at)
                      VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(base,quote,rate_date) DO UPDATE SET
                      label=excluded.label,asset_class=excluded.asset_class,rate=excluded.rate,
                      provider=excluded.provider,captured_at=excluded.captured_at""",
                      (item["base"],item["quote"],item["asset_label"],item["asset_class"],
                       item["rate"],item["rate_date"],item["provider"],stamp))
            elif name=="macro":
                for item in records:
                    db.execute("""INSERT INTO macro_indicators(series_id,label,unit,value,period,observation_year,
                      observation_period,footnote,provider,source_url,data_type,fetched_at)
                      VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(series_id) DO UPDATE SET
                      label=excluded.label,unit=excluded.unit,value=excluded.value,period=excluded.period,
                      observation_year=excluded.observation_year,observation_period=excluded.observation_period,
                      footnote=excluded.footnote,provider=excluded.provider,source_url=excluded.source_url,
                      data_type=excluded.data_type,fetched_at=excluded.fetched_at""",
                      (item["series_id"],item["label"],item["unit"],item["value"],str(item["period"]),
                       item["observation_year"],item["observation_period"],item["footnote"],item["provider"],
                       item["source_url"],item["data_type"],stamp))
            else:
                # A valid non-empty provider response is authoritative: remove withdrawn future items
                # before replacing this provider's snapshot, inside the same SQLite transaction.
                provider_names={item.get("source","") for item in records if item.get("source")}
                for provider_name in provider_names:
                    db.execute("DELETE FROM calendar_events WHERE source=?", (provider_name,))
                for item in records:
                    db.execute("""INSERT INTO calendar_events(uid,summary,start_utc,start_local,timezone,country,
                      classification,status,description,event_url,source,source_url,fetched_at)
                      VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(uid) DO UPDATE SET
                      summary=excluded.summary,start_utc=excluded.start_utc,start_local=excluded.start_local,
                      timezone=excluded.timezone,country=excluded.country,classification=excluded.classification,
                      status=excluded.status,description=excluded.description,event_url=excluded.event_url,
                      source=excluded.source,source_url=excluded.source_url,fetched_at=excluded.fetched_at""",
                      (item["uid"],item["summary"],item["start_utc"],item["start_local"],item["timezone"],
                       item["country"],item["classification"],item["status"],item["description"],item["event_url"],
                       item["source"],item["source_url"],stamp))
                cutoff=(datetime.now(timezone.utc)-timedelta(days=365)).isoformat()
                db.execute("DELETE FROM calendar_events WHERE start_utc < ?",(cutoff,))
            db.commit()
            result[name]=len(records)
        except Exception as e:
            if db:
                db.rollback()
            result["errors"].append(name+": "+str(e)[:200])
            event("ERROR",name+" data refresh failed: "+str(e)[:300])
        finally:
            if db:
                db.close()
    if result["fx"] or result["assets"] or result["macro"] or result["calendar"]:
        event("INFO",f"Public data refresh: {result['fx']} FX rates, {result['assets']} metal/crypto references, {result['macro']} macro observations and {result['calendar']} calendar events updated.")
    return result

def rows(query,args=()):
    db=db_connect(); out=db.execute(query,args).fetchall(); db.close(); return out
def esc(v): return html.escape(str(v or ""),quote=True)

def market_line_chart(title, points):
    """Render a small SVG line chart from dated daily reference snapshots."""
    if len(points) < 2:
        return (f'<div class="chart-card"><h3>{esc(title)}</h3>'
                '<p class="muted">History is building from dated reference snapshots. '
                'No intraday/live candles are available in this version.</p></div>')
    values=[float(p["rate"]) for p in points]
    low,high=min(values),max(values)
    width,height,pad=520,150,18
    span=(high-low) or max(abs(high)*0.01,0.000001)
    coords=[]
    for index,value in enumerate(values):
        x=pad+(width-2*pad)*index/(len(values)-1)
        y=height-pad-(value-low)/span*(height-2*pad)
        coords.append(f"{x:.1f},{y:.1f}")
    poly=" ".join(coords)
    return (f'<div class="chart-card"><div class="chart-head"><h3>{esc(title)}</h3>'
            f'<b>{values[-1]:,.4f}</b></div>'
            f'<svg class="market-chart" viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)} dated reference history">'
            '<line x1="18" y1="132" x2="502" y2="132" stroke="#333b45" stroke-width="1"/>'
            f'<polyline points="{poly}" fill="none" stroke="#d6b66d" stroke-width="3" '
            'stroke-linecap="round" stroke-linejoin="round"/>'
            '</svg><div class="chart-dates"><span>'+esc(points[0]["rate_date"])+'</span><span>'
            +esc(points[-1]["rate_date"])+'</span></div></div>')

def page(message="", csrf_token=""):
    articles=rows("SELECT * FROM articles ORDER BY collected DESC LIMIT 100")
    drafts=rows("SELECT d.*,a.source,a.url FROM drafts d LEFT JOIN articles a ON a.id=d.article_id ORDER BY d.updated DESC LIMIT 100")
    fx_rates=rows("SELECT * FROM fx_rates ORDER BY quote")
    asset_rates=rows("SELECT * FROM asset_rates ORDER BY base")
    macro_rows=rows("SELECT * FROM macro_indicators ORDER BY label")
    calendar_rows=rows("SELECT * FROM calendar_events WHERE start_utc >= ? ORDER BY start_utc LIMIT 30",(now(),))
    recent_events=rows("SELECT * FROM events ORDER BY id DESC LIMIT 5")
    source_health=rows("SELECT * FROM source_health ORDER BY name")
    fx_sync=rows("SELECT MAX(fetched_at) AS updated FROM fx_rates")[0]["updated"]
    asset_sync=rows("SELECT MAX(fetched_at) AS updated FROM asset_rates")[0]["updated"]
    macro_sync=rows("SELECT MAX(fetched_at) AS updated FROM macro_indicators")[0]["updated"]
    calendar_sync=rows("SELECT MAX(fetched_at) AS updated FROM calendar_events")[0]["updated"]
    crypto_rows=rows("SELECT * FROM crypto_market ORDER BY symbol")
    publishing_rows=rows("SELECT * FROM publishing_queue ORDER BY id DESC LIMIT 20")
    fx_html="".join(f'<tr><td>{esc(x["base"]+"/"+x["quote"])}</td><td>{float(x["rate"]):,.5f}</td><td>{esc(x["rate_date"])}</td></tr>' for x in fx_rates)
    crypto_html="".join(
      f'<tr><td>{esc(x["symbol"])}</td><td>{float(x["last_price"]):,.6g} USDT</td>'
      f'<td>{float(x["price_change_percent_24h"]):+.2f}%</td><td>{esc(x["observed_at"])}</td></tr>'
      for x in crypto_rows)
    queue_html="".join(
      f'<tr><td>{esc(x["content_type"])}</td><td>{esc(x["title"])}</td><td>{esc(x["status"])}</td><td>{esc(x["created_at"])}</td></tr>'
      for x in publishing_rows)
    asset_html="".join(
      f'<tr><td>{esc(x["label"])}</td><td>{esc(x["base"]+"/"+x["quote"])}</td>'
      f'<td>{float(x["rate"]):,.4f}</td><td>{esc("USD per troy ounce" if x["base"] in ("XAU","XAG") else "USD per unit")}</td>'
      f'<td>{esc(x["rate_date"])}</td></tr>' for x in asset_rates)
    macro_html="".join(f'<tr><td>{esc(x["label"])}</td><td>{float(x["value"]):,.3f} {esc(x["unit"])}</td><td>{esc(x["period"])}</td><td>{esc(x["footnote"] or "—")}</td></tr>' for x in macro_rows)
    calendar_html="".join(f'<tr><td>{esc(x["start_local"])}</td><td>{esc(x["timezone"])}</td><td><a href="{esc(x["event_url"])}" target="_blank" rel="noopener noreferrer">{esc(x["summary"])}</a></td><td>{esc(x["classification"])}</td><td>{esc(x["status"])}</td></tr>' for x in calendar_rows)
    source_health_html=""
    for source_row in source_health:
        source_status=source_row["status"]
        try:
            checked=datetime.fromisoformat(source_row["last_checked"])
            if checked.tzinfo is None: checked=checked.replace(tzinfo=timezone.utc)
            stale_after=max(60,int(C.get("refresh_minutes",30))*3)
            if source_status=="OK" and (datetime.now(timezone.utc)-checked).total_seconds()>stale_after*60:
                source_status="STALE"
        except (TypeError,ValueError):
            source_status="STALE"
        latest_item=source_row["latest_title"] or "—"
        if source_row["latest_published"]:
            latest_item += " · "+source_row["latest_published"]
        source_health_html += (
          f'<tr><td>{esc(source_row["name"])}<br><small><a href="{esc(source_row["url"])}" target="_blank" rel="noopener noreferrer">Open feed</a></small></td>'
          f'<td>{esc(source_status)}</td><td>{esc(source_row["last_checked"])}</td>'
          f'<td>{esc(source_row["last_success"] or "not yet")}</td><td>{int(source_row["item_count"])}</td>'
          f'<td>{esc(latest_item)}</td><td>{esc(source_row["error"] or "—")}</td></tr>')
    events_html="".join(f'<li><small>{esc(x["created"])} · {esc(x["level"])}</small> {esc(x["message"])}</li>' for x in recent_events)
    sync_html=(f'<p class="muted">Last retrieved (UTC) — FX: {esc(fx_sync or "not yet loaded")} · Metal/crypto references: {esc(asset_sync or "not yet loaded")} · US macro: {esc(macro_sync or "not yet loaded")} · BLS calendar: {esc(calendar_sync or "not yet loaded")}</p>')
    counts={s:sum(1 for d in drafts if d["status"]==s) for s in ("draft","review","approved","rejected")}
    category_counts={}
    for item in articles:
        category=item["category"] or "Other"
        category_counts[category]=category_counts.get(category,0)+1
    max_count=max(category_counts.values(),default=1)
    chart_rows="".join(
        f'<div class="bar-row"><span>{esc(k)}</span><div class="bar-track"><i style="width:{max(3,int(v/max_count*100))}%"></i></div><b>{v}</b></div>'
        for k,v in sorted(category_counts.items(),key=lambda pair:(-pair[1],pair[0]))
    ) or '<p class="muted">This chart populates after the first news collection.</p>'
    market_charts=[]
    for code,label in (("BTC","Bitcoin / USD"),("ETH","Ethereum / USD"),("XAU","Gold / USD"),("XAG","Silver / USD")):
        history=rows("SELECT rate,rate_date FROM market_history WHERE base=? AND quote='USD' ORDER BY rate_date DESC LIMIT 30",(code,))
        history=list(reversed(history))
        market_charts.append(market_line_chart(label,history))
    market_charts_html="".join(market_charts)
    article_html="".join(
      f'<article><small>{esc(a["category"])} · {esc(a["source"])} · {esc(a["published"] or "Date unavailable")}</small>'
      f'<h3>{esc(a["title"])}</h3><p class="muted">{esc(a["summary"])}</p><a target="_blank" rel="noopener noreferrer" href="{esc(a["url"])}">Read original source</a>'
      f'<form method="post" action="/draft"><input type="hidden" name="csrf_token" value="{esc(csrf_token)}"><input type="hidden" name="article_id" value="{a["id"]}">'
      f'<select name="format_type"><option value="news_brief">News brief</option><option value="social_caption">Social caption</option><option value="youtube_short">YouTube Short (30–60s)</option><option value="youtube_briefing">YouTube briefing (2–4 min)</option><option value="youtube_script">YouTube script</option><option value="explainer">Explainer</option></select><button>Create draft</button></form></article>'
      for a in articles)
    draft_html=""
    for d in drafts:
        draft_html += (f'<article><small>Draft #{d["id"]} · {esc(d["channel"])} · <b>{esc(d["status"].upper())}</b></small>'
          f'<h3>{esc(d["title"])}</h3><form method="post" action="/save"><input type="hidden" name="csrf_token" value="{esc(csrf_token)}">'
          f'<input type="hidden" name="draft_id" value="{d["id"]}"><textarea name="body">{esc(d["body"])}</textarea>'
          f'<div class="actions"><button name="status" value="draft">Save draft</button>'
          f'<button name="status" value="review">Send to review</button>'
          f'<button name="status" value="approved">Approve copy (publishing OFF)</button>'
          f'<button name="status" value="rejected">Reject</button></div></form>'
          f'<small>Source: {esc(d["source"])} · <a href="{esc(d["url"])}" target="_blank" rel="noopener">Open original</a></small></article>')
    msg=f'<p class="notice">{esc(message)}</p>' if message else ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="60"><title>MAHLIKA — Global Market Brief</title><style>
*{{box-sizing:border-box}}body{{background:#0d1014;color:#f1f2f4;font:14px/1.55 Arial,sans-serif;margin:0}}
header{{padding:22px max(18px,calc((100% - 1120px)/2));background:#12161b;border-bottom:1px solid #303640}}
main{{max-width:1120px;margin:20px auto;padding:0 16px}}a,summary{{color:#dfc27b}}.brand{{letter-spacing:4px;color:#dfc27b;font-weight:700}}
.panel,article,.chart-card{{background:#151a20;border:1px solid #2a3038;border-radius:10px;padding:15px;margin-bottom:12px}}
button{{background:#d6b66d;color:#17130b;border:0;border-radius:6px;padding:9px 12px;font-weight:bold;cursor:pointer;margin:5px 5px 5px 0}}
textarea,select{{width:100%;background:#0e1217;color:#eee;padding:10px;border:1px solid #3b424c;border-radius:6px;font:14px/1.5 Arial}}
small,.muted{{color:#9ba3ad}}article h3{{font-size:16px}}.notice{{color:#f3d58d}}.stats{{display:flex;gap:8px;flex-wrap:wrap}}.stat{{background:#222932;padding:8px 12px;border-radius:8px}}
table{{width:100%;border-collapse:collapse;margin:8px 0;display:block;overflow-x:auto;white-space:nowrap}}th,td{{text-align:left;padding:8px;border-bottom:1px solid #303640}}
details{{border:1px solid #2a3038;border-radius:8px;padding:12px;margin:10px 0;background:#12171c}}summary{{cursor:pointer;font-weight:600}}
.bar-row{{display:grid;grid-template-columns:145px 1fr 28px;gap:10px;align-items:center;margin:9px 0;color:#cbd0d7}}
.bar-track{{height:9px;background:#29313a;border-radius:9px;overflow:hidden}}.bar-track i{{display:block;height:100%;background:#c6a45c;border-radius:9px}}
.chart-head{{display:flex;justify-content:space-between;gap:12px;align-items:center}}.chart-head h3{{margin:0}}.chart-head b{{color:#dfc27b}}
.market-chart{{width:100%;height:150px;display:block;margin-top:8px}}.chart-dates{{display:flex;justify-content:space-between;color:#929ba7;font-size:11px}}
@media(max-width:600px){{.bar-row{{grid-template-columns:105px 1fr 22px;font-size:12px}}main{{margin:14px auto}}}}
</style></head><body><header><div class="brand">MAHLIKA</div><h1>Global Market Brief</h1><div class="muted">Understand the World. Follow the Markets. · Auto-refreshes every 60 seconds</div></header>
<main>{msg}<section class="panel"><h2>Overview</h2><p class="muted">Local editorial workspace · public source discovery · local SQLite archive</p>
<div class="stats"><span class="stat">Stories: {len(articles)}</span><span class="stat">Drafts: {counts["draft"]}</span><span class="stat">In review: {counts["review"]}</span><span class="stat">Approved: {counts["approved"]}</span></div>
<p class="muted">Auto-collection: {"On" if C.get("auto_collect") else "Off"} · Interval: {int(C.get("refresh_minutes",30))} minutes · Social publishing: OFF until official account setup and tests.</p>
<p class="muted">GDELT is discovery, not verification. Review each original source. No trading execution is provided.</p></section>
<section class="panel"><h2>News by topic</h2><p class="muted">Story volume by category. This is editorial activity, not market performance.</p>{chart_rows}</section>
<section class="panel"><h2>Market reference charts</h2><p class="muted">Dated daily reference snapshots only; no intraday candles or broker-executable prices. History accumulates as successful refreshes arrive.</p>{market_charts_html}</section>
<section class="panel"><h2>Crypto spot snapshot</h2><p class="muted">Binance Spot public market-data endpoint · 24-hour change · exchange-specific prices, not a market-wide composite.</p>
<table><thead><tr><th>Pair</th><th>Last price</th><th>24h change</th><th>Observed at (UTC)</th></tr></thead><tbody>{crypto_html or '<tr><td colspan="4">Waiting for first scheduled crypto refresh.</td></tr>'}</tbody></table></section>
<details><summary>Market data & economic calendar</summary>
<form method="post" action="/market-refresh"><input type="hidden" name="csrf_token" value="{esc(csrf_token)}"><button>Refresh public data</button></form>
{sync_html}
<h3>Foreign exchange reference rates</h3><p class="muted">USD base · Frankfurter multi-provider reference rates · not live broker quotes or executable prices.</p>
<table><thead><tr><th>Pair</th><th>Reference rate</th><th>Rate date</th></tr></thead><tbody>{fx_html or '<tr><td colspan="3">No rates loaded yet. Use Refresh public data.</td></tr>'}</tbody></table>
<h3>Selected metal and digital-asset reference rates</h3><p class="muted">Dated Frankfurter reference data · USD per troy ounce for gold/silver; USD per unit for supported digital assets. Not live exchange quotes or executable prices. Availability depends on provider coverage.</p>
<table><thead><tr><th>Asset</th><th>Pair</th><th>Reference rate</th><th>Unit</th><th>Rate date</th></tr></thead><tbody>{asset_html or '<tr><td colspan="5">No supported asset references loaded.</td></tr>'}</tbody></table>
<h3>US economic release calendar</h3><p class="muted">Official BLS iCalendar feed · event times shown in the source timezone · PFEI identifies a designated Principal Federal Economic Indicator. This is a US-only calendar, not a global calendar.</p>
<table><thead><tr><th>Scheduled time</th><th>Timezone</th><th>Release</th><th>Class</th><th>Status</th></tr></thead><tbody>{calendar_html or '<tr><td colspan="5">No upcoming BLS events loaded yet. Use Refresh public data.</td></tr>'}</tbody></table>
<p class="muted">US Bureau of Labor Statistics schedule: <a href="https://www.bls.gov/schedule/" target="_blank" rel="noopener noreferrer">official source</a>. Event times may be revised by the publisher.</p>
<p class="muted">Values retain provider observation periods. Reference rates and historical macro observations must not be described as real-time market prices.</p></details>
<details><summary>RSS source health</summary><p class="muted">Each configured RSS/Atom source reports its most recent poll, last successful poll, item count and latest headline. Failures are shown as ERROR; a healthy source becomes STALE if it has not been checked for three collection intervals (minimum one hour). An error does not erase the last successful timestamp.</p>
<table><thead><tr><th>Publisher</th><th>Status</th><th>Last checked (UTC)</th><th>Last success (UTC)</th><th>Items</th><th>Latest item</th><th>Last issue</th></tr></thead>
<tbody>{source_health_html or '<tr><td colspan="7">No RSS source checks yet. Collect latest news to initialize monitoring.</td></tr>'}</tbody></table></details>
<details><summary>Recent system activity</summary><ul>{events_html or '<li>No activity logged yet.</li>'}</ul></details>
<details><summary>Social publishing queue</summary><p class="muted">Content is prepared for Instagram and YouTube. Publishing is disabled until approved platform connections, media hosting and rendering are configured. Major-news candidates require editorial review.</p>
<table><thead><tr><th>Type</th><th>Title</th><th>Status</th><th>Queued (UTC)</th></tr></thead><tbody>{queue_html or '<tr><td colspan="4">The queue will populate after market data and news sources are collected.</td></tr>'}</tbody></table></details>
<details><summary>Editorial queue</summary>{draft_html or '<p class="muted">No drafts yet. Create a draft from a story below.</p>'}</details>
<section><h2>Latest headlines</h2>{article_html or '<p class="muted">No stories collected yet. Select Collect latest news now.</p>'}</section>
<details><summary>Manual controls</summary><p class="muted">Normally not needed. News and public reference data are scheduled automatically while this app is running.</p>
<form method="post" action="/collect"><input type="hidden" name="csrf_token" value="{esc(csrf_token)}"><button>Collect news now</button></form>
<form method="post" action="/market-refresh"><input type="hidden" name="csrf_token" value="{esc(csrf_token)}"><button>Refresh public data now</button></form></details>
<p class="muted">MAHLIKA is an educational financial-media project. For information and education only; not investment advice.</p></main></body></html>"""
class Handler(BaseHTTPRequestHandler):
    def send_page(self,message="",status=200):
        token=""
        for part in self.headers.get("Cookie","").split(";"):
            key,sep,value=part.strip().partition("=")
            if sep and key=="mahlika_csrf": token=value
        new_cookie=not (token and 24 <= len(token) <= 64 and all(ch.isalnum() or ch in "-_" for ch in token))
        if new_cookie: token=secrets.token_urlsafe(24)
        body=page(message,token).encode("utf-8"); self.send_response(status)
        self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Content-Length",str(len(body)))
        self.send_header("X-Content-Type-Options","nosniff"); self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Cross-Origin-Resource-Policy","same-origin")
        if new_cookie:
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
        if origin and origin not in ("http://"+self.headers.get("Host",""),): return False
        return bool(cookie and submitted and secrets.compare_digest(cookie,submitted))
    def do_GET(self):
        if self.path!="/": self.send_error(404); return
        self.send_page()
    def do_POST(self):
        if self.path not in ("/collect","/draft","/save","/market-refresh"): self.send_error(404); return
        try:
            f=self.form()
            if not self.csrf_valid(f):
                self.send_page("Request rejected by local security check. Reload the dashboard and try again.",403); return
            if self.path=="/collect":
                n,errors=collect(); msg=f"Collection complete: {n} new stories. {len(errors)} source issue(s)."
            elif self.path=="/market-refresh":
                result=refresh_public_data(force=True)
                msg=f"Public data refresh: {result['fx']} FX rates, {result['assets']} asset references, {result['macro']} macro observations, {result.get('calendar',0)} calendar events; {len(result['errors'])} issue(s)."
            else:
                if self.path=="/draft":
                    did=create_draft(int(f.get("article_id","0")),f.get("format_type","news_brief")); msg=f"Draft #{did} created. Edit it in the editorial queue."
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
        if C.get("auto_refresh_public_data",True):
            try:
                refresh_public_data(force=False)
            except Exception as e: event("ERROR","Scheduled public-data refresh failed: "+str(e))
        try:
            refresh_crypto_market_data(force=False)
            prepare_publishing_queue()
        except Exception as e:
            event("ERROR","Publishing preparation failed: "+str(e))
        time.sleep(max(5,int(C.get("refresh_minutes",30)))*60)

def crypto_scheduler():
    while True:
        try:
            refresh_crypto_market_data(force=False)
            prepare_publishing_queue()
        except Exception as e:
            event("ERROR","Crypto/publishing schedule failed: "+str(e))
        time.sleep(max(1,int(C.get("crypto_refresh_minutes",15)))*60)

if __name__=="__main__":
    db_connect().close()
    if C.get("auto_collect",True) or C.get("auto_refresh_public_data",True):
        threading.Thread(target=scheduler,daemon=True).start()
    if C.get("auto_crypto_refresh",True):
        threading.Thread(target=crypto_scheduler,daemon=True).start()
    host,port=C.get("host","127.0.0.1"),int(C.get("port",8765))
    print(f"MAHLIKA running at http://{host}:{port} — Ctrl+C to stop")
    ThreadingHTTPServer((host,port),Handler).serve_forever()
