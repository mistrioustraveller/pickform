"""Read only preselected public feeds. Never follow article links or store raw titles."""
import datetime as dt
import re, time, json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, build_opener
from urllib.robotparser import RobotFileParser
from urllib.parse import urlsplit,urljoin
from urllib.error import HTTPError
from html.parser import HTMLParser
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET
from pickform import NoRedirect, SITE, today, catalog, NY

AGENT='PickformReader'
SOURCES={
    'PC': 'https://www.tomshardware.com/feeds.xml',
    'Tecnología': 'https://arstechnica.com/feed/',
    'Innovación': 'https://techcrunch.com/feed/',
    'Herramientas': 'https://www.protoolreviews.com/feed/',
    'Automóvil': 'https://www.motor1.com/rss/news/all/',
    'Techos': 'https://www.roofingcontractor.com/rss',
    'Diseño': 'https://hackaday.com/blog/feed/',
}
PATTERNS={
    'ai-workstations':r'\b(?:gpu|llm|vram|inference|ollama|local ai|cuda|open weights)\b',
    'pc-parts':r'\b(?:ryzen|geforce|gaming pc|rtx|ssd|nvme|ddr5|radeon|graphics card|cpu)\b',
    'cad-laptops':r'\b(?:cad|laptops?|4k monitor|workstations?|qhd|autocad|rhino 3d)\b',
    'digital-calipers':r'\b(?:calipers?|measurements?|3d print(?:ing|er|ed)?|machining|cnc|metrology)\b',
    'thermal-cameras':r'\b(?:thermal imaging|thermal cameras?|infrared camera|home inspection)\b',
    'pin-moisture-meters':r'\b(?:moisture|dampness|water damage|drywall|leak detection|flooding)\b',
    'laser-distance-meters':r'\b(?:laser measure|laser distance|floor plans?|renovations?|construction estimating)\b',
    'portable-work-lights':r'\b(?:roofing|roof leaks?|work light|floodlights?|roof repairs?)\b',
    'tire-pressure-gauges':r'\b(?:tires?|tire pressure|tpms|winter driving|road trip|roadside|car safety)\b'
}
class FeedLink(HTMLParser):
    href=None
    def handle_starttag(self,tag,attr):
        a=dict(attr)
        if self.href is None and ((tag=='link' and a.get('type') in ('application/rss+xml','application/atom+xml')) or
              (tag=='a' and '/rss/' in a.get('href',''))):
            self.href=a.get('href')

def read(url):
    req=Request(url,headers={'User-Agent':AGENT+'/1.0 (+'+SITE+')','Accept':'application/rss+xml, application/atom+xml, text/html, */*'})
    with build_opener(NoRedirect()).open(req,timeout=8) as f:
        data=f.read(2500001)
        if len(data)>2500000: raise ValueError('oversize')
        return data

def count(data):
    if b'<!ENTITY' in data.upper(): raise ValueError('entity')
    root=ET.fromstring(data)
    unique=set()
    counts=Counter()
    for item in list(root.findall('./channel/item'))+list(root.findall('{*}entry')):
        title=(item.findtext('{*}title') or '').strip().lower()
        stamp=item.findtext('pubDate') or item.findtext('{*}updated') or item.findtext('{*}published')
        if not stamp or not title or title in unique: continue
        try:
            try: when=parsedate_to_datetime(stamp)
            except ValueError: when=dt.datetime.fromisoformat(stamp)
            if not 0<=(today-when.astimezone(NY).date()).days<14: continue
        except (TypeError, ValueError, OverflowError): continue
        unique.add(title)
        counts.update(k for k,v in PATTERNS.items() if re.search(v,title))
        if len(unique)>=60: break
    return len(unique),dict(counts)

def crawl(url):
    try:
        root=urlsplit(url)
        robot=RobotFileParser()
        try: robot.parse(read(urljoin(url,'/robots.txt')).decode('utf8','replace').splitlines())
        except HTTPError as err:
            if err.code!=404: raise
            robot.parse([])
        delay=max(1,robot.crawl_delay(AGENT) or 0)
        rate=robot.request_rate(AGENT)
        if rate: delay=max(delay,rate.seconds/rate.requests)
        for _ in range(2):
            if delay>12 or not robot.can_fetch(AGENT,url):return {'estado':'omitida por normas'}
            time.sleep(delay)
            data=read(url)
            if b'<html' not in data[:1500].lower():
                n,hits=count(data)
                return {'estado':'ok','titulares':n,'temas':hits}
            link=FeedLink()
            link.feed(data.decode('utf8','replace'))
            if not link.href:break
            new=urljoin(url,link.href)
            if urlsplit(new).scheme!='https' or urlsplit(new).netloc!=root.netloc or new==url:break
            url=new
        return {'estado':'sin RSS local'}
    except Exception as exc:
        return {'estado':type(exc).__name__+' '+str(getattr(exc,'code',''))}

def research(out,checks):
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=dict(zip(SOURCES,pool.map(crawl,SOURCES.values())))
    scores=Counter()
    for x in results.values():
        for k,v in x.get('temas',{}).items(): scores[k]+=min(3,v)
    ranking=sorted((s for s in catalog if checks.get(s)),key=lambda s:-scores[s.removesuffix('-comparison')])
    report=['## Temas en fuentes públicas','Últimos 14 días. Máximo tres menciones por fuente y tema. No mide búsquedas, clics ni ventas.']
    for k,v in results.items():
        report.append(f"- {k} · {v['estado']} · {v.get('titulares',0)} titulares recientes")
    for k,v in scores.most_common():
        report.append(f'- {k} · {v} puntos')
    (out/'sources.json').write_text(json.dumps({'sources':SOURCES,'results':results,'scores':scores},ensure_ascii=False,indent=2))
    return report,ranking if scores else []
