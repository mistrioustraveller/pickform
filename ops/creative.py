"""Read public video metadata. Never download clips or post replies."""
import json, re, os, html
from urllib.parse import urlencode,urlsplit
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from pickform import SITE, today, catalog, notice, fetch, channel, choose
DATA="""digital-calipers|digital caliper|3DDesign PrecisionTools|Will that spacer fit?|Measure twice before modeling
pc-parts|gaming PC|PCBuild CAD|What slows down your PC?|Check your bottleneck first
tire-pressure-gauges|tire pressure|CarCare TirePressure|Which pressure should you use?|Find the right PSI before filling
laser-distance-meters|laser measure|LaserMeasure InteriorDesign|Where does zero start?|Check the reference edge
pin-moisture-meters|moisture meter|HomeInspection Restoration|Is that reading comparable?|Map your test points
portable-work-lights|work light|RoofInspection WorkLights|What did the photo miss?|Change the light angle
ai-workstations|local AI|LocalAI GPU|Where does your AI run?|Check the workload before buying
cad-laptops|CAD laptop|Rhino3D CAD|Can it handle your drawings?|Test a real project first
thermal-cameras|thermal camera|ThermalImaging HomeInspection|What does that cold spot mean?|Add context to thermal images
mouse|Logitech G305|LogitechG305 GamingMouse|One mouse for CAD and gaming?|Test a shortcut before upgrading
wiper|wiper blades|WiperBlades CarCare|Will all three blades fit?|Check the rear blade too"""
topics={r[0]:r[1:] for r in (x.split('|') for x in DATA.splitlines())}
extras={'mouse':('pc-parts','logitech-g305','Try assigning Fit View to a side button in CAD. Check shortcut support and a free USB port for the receiver.'),
        'wiper':('tire-pressure-gauges','wiper-blades','Compare both front blades and the rear blade separately. Check connector types against your exact year, model and trim.')}
def topic(slug):return slug.removesuffix('-comparison')
def assets(k):
    if k in extras:return extras[k]
    return k,'',catalog[k]

def peer(q):
    url='https://sepiasearch.org/api/v1/search/videos?'+urlencode(dict(search=q,nsfw='false',count=40))
    matches={}
    for v in json.loads(fetch(url))['data']:
        title=v.get('name','')
        link=v.get('url','')
        if v.get('nsfw',True) or v.get('isLive') or not v.get('views'):continue
        if not re.fullmatch(r'https://[a-zA-Z0-9.-]+/videos/watch/[a-zA-Z0-9-]+',link):continue
        if not all(w.lower() in title.lower() for w in q.split()):continue
        if re.search(r'\b(sexy|adult|war|drone|kill|weapon|nsfw)\b',title,re.I):continue
        matches[link]=dict(title=title[:140],url=link,views=int(v['views']),seconds=v['duration'])
    return sorted(matches.values(),key=lambda x:-x['views'])[:5]

def yt(endpoint,**params):
    return json.loads(fetch('https://www.googleapis.com/youtube/v3/'+endpoint+'?'+urlencode(params),
                            {'X-Goog-Api-Key':os.environ['VIDEO_API_KEY']}))['items']
def youtube(q):
    items=yt('search',q=q,part='snippet',type='video',maxResults=10,order='viewCount',
             regionCode='US',relevanceLanguage='en',safeSearch='strict',
             publishedAfter=(today-timedelta(days=90)).isoformat()+'T00:00:00Z')
    return [dict(title=html.unescape(v['snippet']['title']),url='https://www.youtube.com/watch?v='+v['id']['videoId'])
            for v in items if re.fullmatch('[A-Za-z0-9_-]{11}',v['id']['videoId'])][:5]
samples={'mouse':('09cL4pR20NQ','review'),'wiper':('voic6T392vk','tutorial'),'thermal-cameras':('O6xhlBu3Bho','test')}
def scan(k):
    q=topics[topic(k)][0]
    data={}
    for name,fn in [('PeerTube',peer),('YouTube',youtube)]:
        if name=='YouTube' and not os.getenv('VIDEO_API_KEY'):
            data[name]='Falta VIDEO_API_KEY'
            continue
        try:data[name]=fn(q)
        except Exception as e:data[name]='No disponible: '+type(e).__name__
    if k in samples and not any(isinstance(x,list) and x for x in data.values()):
        vid,kind=samples[k]
        data['Example']=[dict(url='https://www.youtube.com/watch?v='+vid,title=kind)]
    return k,data
def angle(rows):
    # Use only the format, never reuse a remote headline in the creative.
    labels=[]
    for r in rows:
        t=r['title'].lower()
        if re.search(r'\b(vs|versus|comparison|compare)\b',t):labels.append('comparison')
        elif re.search(r'\b(how|guide|tutorial|setup)\b',t):labels.append('tutorial')
        elif re.search(r'\b(review|tested|test)\b',t):labels.append('test')
    return max(labels,key=labels.count) if labels else 'checklist'

def variant(platform,day,metrics):
    fallback='AB'[(day.toordinal()+day.toordinal()//18)%2]
    try:
        a,b=[metrics[platform][key] for key in 'AB']
        for x in [a,b]:
            if any(type(x[f])!=int for f in ['impressions','clicks','orders']):raise ValueError
            if not 0<=x['orders']<=x['clicks']<=x['impressions'] or x['impressions']<500:raise ValueError
        field='orders' if min(a['orders'],b['orders'])>=5 else 'clicks'
        x,y=[r[field]/r['impressions'] for r in (a,b)]
        if max(x,y)>min(x,y)*1.15 and day.toordinal()%5:
            return ('A' if x>y else 'B'),field
    except (ValueError,TypeError,KeyError):pass
    return fallback,'rotation'

def creative(k,p,metrics,style):
    slug,fragment,tip=assets(k)
    query,tags,a,b=topics[topic(k)]
    if k.endswith('-comparison'):
        a,b={
         'tire-pressure-gauges':('What is missing from your kit?','Audit your roadside kit'),
         'pin-moisture-meters':('Pins or a surface scan?','Check the material first'),
         'laser-distance-meters':('Wall face or baseboard?','Mark the measurement plane'),
         'cad-laptops':('Can they read your drawing?','Check screen sharing first'),
         'pc-parts':('How much VRAM is enough?','Load your largest scene'),
         'digital-calipers':('Rule or calipers?','Choose by measurement size'),
         'portable-work-lights':('Can you repeat that photo?','Mark your lighting setup')
        }.get(topic(k),(a,b))
    if k=='tire-pressure-gauges-comparison':query,tags='roadside kit','RoadsideKit CarCare'
    v,why=variant(p,today,metrics)
    headline=a if v=='A' else b
    lead={'comparison':'Compare before buying','test':'One thing to test','tutorial':'Quick walkthrough','checklist':'Buying checklist'}[style]
    tracking=urlencode(dict(utm_source=p.lower(),utm_medium='organic_social',utm_campaign=k,utm_content=v))
    url=SITE+slug+'?'+tracking+('#'+fragment if fragment else '')
    hashtags=' '.join('#'+s for s in tags.split()) if p!='Discourse' else ''
    if p=='TikTok':hashtags+=' #BuyingTips'
    title=(query+' | '+headline) if p=='YouTube' else headline
    body=f'{title}\n{lead} · {tip}\n\nSee my guide on Pickform, my website. {notice}\n{url}\n{hashtags}'.strip()
    hook=lead+' · '+headline if style!='checklist' else headline
    return dict(title=title,hook=hook,tip=tip,caption=body,variant=v,basis=why,format=style,
                script=f'0–5s {hook}\n5–13s {tip}\n13–18s See my guide on Pickform.\nOverlay: {notice}')
def questions(checks):
    # No authors or comment bodies in public artifacts. Manual review only.
    result=[]
    for row in yt('commentThreads',part='snippet',allThreadsRelatedToChannelId=channel,
                  maxResults=50,order='time',textFormat='plainText'):
        sn=row['snippet']
        if sn.get('totalReplyCount',1) or sn.get('channelId')!=channel:continue
        text=sn['topLevelComment']['snippet']['textDisplay'].lower()
        if '?' not in text:continue
        for k,(q,*_) in topics.items():
            if q.lower() not in text:continue
            slug,_,tip=assets(k)
            if checks.get(slug) and k not in result:result.append(k)
            break
    return result

def prepare(out,checks,ranking):
    try:metrics=json.loads(os.getenv('CAMPAIGN_METRICS') or '{}')
    except ValueError:metrics={}
    keys=list(dict.fromkeys([choose(today,n) for n in [0,4,9,2]]+['mouse','wiper']+ranking[:1]))
    keys=[k for k in keys if checks.get(assets(k)[0])]
    unique=list(dict.fromkeys(map(topic,keys)))
    with ThreadPoolExecutor(max_workers=3) as pool:data=dict(pool.map(scan,unique))
    report=['## Video · metadatos públicos','PeerTube por vistas entre coincidencias de la muestra. YouTube por vistas en los últimos 90 días si se conecta.']
    styles={}
    for k,d in data.items():
        rows=[r for x in d.values() if isinstance(x,list) for r in x]
        styles[k]=angle(rows)
        report.append('- '+k+' · '+styles[k]+' · '+', '.join(p+' '+(str(len(x)) if isinstance(x,list) else x) for p,x in d.items()))
    (out/'references.json').write_text(json.dumps(data,indent=2,ensure_ascii=False))
    styles.update({k:styles[topic(k)] for k in keys})
    pack={}
    for p,i in [('Facebook',0),('YouTube',4),('Discourse',9),('TikTok',2)]:
        k=choose(today,i)
        if k not in styles:continue
        pack[p]=creative(k,p,metrics,styles[k])
        report.append(f"- {p} · {pack[p]['variant']} · {pack[p]['basis']}")
    for k in extras:
        if k in styles:pack[k]=creative(k,'YouTube',metrics,styles[k])
    (out/'campaign.json').write_text(json.dumps(pack,indent=2,ensure_ascii=False))
    if os.getenv('VIDEO_API_KEY'):
        try:
            found=questions(checks)
            report.append(f'Preguntas temáticas sin respuesta en el canal propio: {len(found)}. Revisar contexto antes de usar.')
            for key in found:report.append('Borrador orientativo · '+assets(key)[2])
        except Exception:report.append('No se pudo consultar el canal.')
    else:report.append('Sin clave de lectura de YouTube. No se consultaron conversaciones.')
    return pack,report
