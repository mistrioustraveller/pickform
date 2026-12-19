"""Daily editorial feed plus a captioned silent 9:16 draft. No paid services."""
import datetime as dt
import os, subprocess, textwrap, tempfile
from pathlib import Path
from email.utils import format_datetime
from xml.etree import ElementTree as ET
from pickform import SITE, today, NY, choose, catalog, notice

IMAGES=['pin-moisture-meters','laser-distance-meters','digital-calipers',
        'portable-work-lights','thermal-cameras','tire-pressure-gauges',
        'cad-laptops','pc-parts','ai-workstations']
def feed(checks, path,ranking=()):
    root=ET.Element('rss',version='2.0')
    channel=ET.SubElement(root,'channel')
    for key,value in [('title','Pickform | Daily buying tips'),('link',SITE),
                      ('description','One practical buying tip for designers, homeowners and PC builders.'),
                      ('language','en-US')]:
        ET.SubElement(channel,key).text=value
    # Keep stable IDs across retries and avoid republishing old content as new.
    old=[]
    if path.exists():
        old=ET.parse(path).findall('./channel/item')
    published={i.findtext('link') for i in old}
    day=today
    history=[i.findtext('link','') for i in old]
    used={u.removeprefix(SITE).removesuffix('-comparison') for u in history[:3]}
    choices=[s for s in ranking if s.removesuffix('-comparison') not in used]
    rotation=[choose(today,i) for i in range(len(catalog))]
    already=any(i.findtext('pubDate','').startswith(day.strftime('%a, %d %b %Y')) for i in old)
    for slug in ([] if already else choices+rotation):
        url=SITE+slug
        if url in published or not checks.get(slug): continue
        item=ET.SubElement(channel,'item')
        for key,value in [('title',checks[slug][0]),('link',url),('guid',url),
                          ('description',catalog[slug]+' '+notice),
                          ('pubDate',format_datetime(dt.datetime.combine(day,dt.time(3),NY)))]:
            ET.SubElement(item,key).text=value
        published.add(url)
        break
    for item in old:
        url=item.findtext('link','')
        if url.startswith(SITE) and checks.get(url[len(SITE):]): channel.append(item)
    if not channel.findall('item'): raise RuntimeError('Empty feed')
    ET.indent(root)
    ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)

def video(slug,title,img,dest,item=None):
    with tempfile.TemporaryDirectory() as tmp:
        def caption(key,text,size,y,width,color='white',window='1',bold=True):
            path=Path(tmp)/(key+'.txt')
            path.write_text(textwrap.fill(text,width,break_long_words=False))
            font='/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf'
            return (f"drawtext=fontfile={font}:textfile={path}:expansion=none:fontsize={size}:"
                    f"fontcolor={color}:x=54:y={y}:line_spacing=10:enable='{window}'")
        frames=item['frames'] if item else [title,catalog[slug][:68],catalog[slug][68:],'Find the full guide on Pickform']
        mode=item['mode'] if item else 'Quick check'
        vf=','.join([
            'scale=1450:1000:force_original_aspect_ratio=increase,crop=1450:1000',
            "zoompan=z='1+on*0.00022':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=432:s=720x496:fps=24",
            'pad=720:1280:0:135:color=0x171424',
            caption('brand','pickform',40,55,24,'0xd7c4ff'),
            caption('mode',mode.upper(),22,76,24,'0x9bedd1') .replace('x=54','x=405'),
            *[f"drawbox=x={54+i*146}:y=669:w=133:h=6:color=0x9bedd1:t=fill:enable='gte(t,{t})'" for i,t in enumerate([0,4,9,14])],
            caption('title',frames[0],37,718,22,'white','lt(t,4)'),
            caption('one',frames[1],32,718,28,'white','gte(t,4)*lt(t,9)',False),
            caption('two',frames[2],32,718,28,'white','gte(t,9)*lt(t,14)',False),
            caption('cta',frames[3],36,718,23,'0xd7c4ff','gte(t,14)'),
            caption('url','pickform.mindmasher.chatgpt.site',26,910,38,'white','gte(t,14)',False),
            caption('disclosure','Amazon affiliate · I may earn commissions on qualifying purchases.',22,1025,44,'0xe4ddfa','1',False),
            'format=yuv420p'])
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(img),
            '-vf',vf,'-frames:v','432','-an','-c:v','libx264','-preset','veryfast',
            '-movflags','+faststart',str(dest)],check=True,timeout=150)

def generate(checks,out,ranking=(),hook=None):
    path=Path('ops/feed.xml')
    feed(checks,path,ranking)
    (out/'feed.xml').write_bytes(path.read_bytes())
    slug=choose(today,2)
    if checks.get(slug):
        n=IMAGES.index(slug.removesuffix('-comparison'))
        import json
        data=json.loads((out/'campaign.json').read_text())['TikTok']
        video(slug,hook or checks[slug][0],Path('p%d.webp'%n),out/'Pickform.mp4',data if 'frames' in data else None)

