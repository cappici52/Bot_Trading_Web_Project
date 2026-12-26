"""Local RSS metadata only. Never fetch article URLs."""
from email.utils import parsedate_to_datetime
import html
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

FEEDS = {"Fed":"https://www.federalreserve.gov/feeds/press_all.xml",
         "ECB":"https://www.ecb.europa.eu/rss/press.html",
         "Ethereum":"https://blog.ethereum.org/en/feed.xml"}
PATHS = {"Fed":"/newsevents/pressreleases/","ECB":"/press/","Ethereum":"/en/"}
LIMIT = 2_000_000
TAGS = {
    "security":r"vulnerabilit\w*|security alert|exploit\w*|incident|breach",
    "policy":r"monetary policy|interest rates?|fomc|federal funds|open market committee|policy rates?",
    "rules":r"regulation\w*|enforcement|sanction\w*|penalt\w*|supervision",
    "economy":r"inflation|employment|economic\w*|financial stability|growth|prices",
    "upgrade":r"upgrade\w*|mainnet|hard fork|testnet|protocol|network update",
}


def classify(title):
    return next((k for k,pattern in TAGS.items()
                 if re.search(r"\b(?:"+pattern+r")\b",title,re.I)),"other")


def parse(source,body,at):
    if len(body)>LIMIT or b"\0" in body or b"<!DOCTYPE" in body.upper():
        raise ValueError("Invalid RSS")
    root = ET.fromstring(body)
    ttl = (root.findtext("./channel/ttl") or "").strip()
    minutes = max(30,int(ttl)) if ttl.isdecimal() else 30
    items = {}
    for item in root.findall("./channel/item"):
        title = " ".join(html.unescape(item.findtext("title") or "").split())[:300]
        url = (item.findtext("link") or "").strip()
        try:
            link = urlsplit(url)
            date = parsedate_to_datetime(item.findtext("pubDate") or "")
            if date.tzinfo is None:
                continue
            published = int(date.timestamp()*1000)
        except (TypeError,ValueError,OverflowError,OSError):
            continue
        path = "/"+link.path.lstrip("/")
        if (not title or not 0<published<=at or len(url)>1024 or link.scheme!="https"
                or link.netloc!=urlsplit(FEEDS[source]).netloc or not path.startswith(PATHS[source])
                or not re.fullmatch(r"[A-Za-z0-9._~/\-]+",path) or ".." in path):
            continue
        canonical = "https://"+link.netloc+path
        items[canonical] = dict(url=canonical,title=title,published=published,tag=classify(title))
    if not items:
        raise ValueError("No verified RSS entries")
    return list(items.values()),minutes
