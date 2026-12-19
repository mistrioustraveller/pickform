"""Independent Pickform campaign worker. Python 3.11+, no API calls to OpenAI."""
import os, sys, json, re, hashlib, html
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlencode, urlsplit, parse_qs
from urllib.error import HTTPError

SITE='https://pickform.mindmasher.chatgpt.site/'
NY=ZoneInfo('America/New_York')
now=datetime.now(NY)
today=now.date()
env=os.getenv
channel='UCZ_9D-ljMNNUCkqtdCjKWuQ'
notice='I may earn Amazon commissions from qualifying purchases through links on my site.'
tips="""digital-calipers|Measure a spacer across two directions before drawing a circle in Rhino. Keep measured dimensions on a separate layer.
pc-parts|Before upgrading a shared CAD and gaming PC, check how often you wait for CPU renders versus GPU tasks.
tire-pressure-gauges|Check cold tire pressure against the vehicle placard or manual. The tire sidewall shows a maximum.
laser-distance-meters|Check which end of your laser measure is the reference. Compare one known span with a tape before drawing a room.
pin-moisture-meters|Number the test locations around a stain and record material settings so you can compare the same points later.
portable-work-lights|Take a ceiling photo under even light and another with light from the side. Label the lighting direction for context.
ai-workstations-comparison|If AI runs in the cloud, a faster graphics card will not speed up the remote model. Check local workloads before upgrading.
cad-laptops|Try orbiting a detailed assembly in Rhino with your reference drawings open before choosing a workstation.
digital-calipers-comparison|Use a rule for overall panel length and calipers for small bores. Test one joint before cutting the full panel.
pc-parts-comparison|Measure peak GPU memory with your biggest scene and textures loaded before paying for extra graphics memory.
tire-pressure-gauges-comparison|Check the contents of a roadside kit against what your car already carries. Test flashlight batteries before a long trip.
laser-distance-meters-comparison|Record whether you measured to the baseboard or wall face before fabricating a fitted display.
pin-moisture-meters-comparison|A pinless survey avoids small holes on delicate finishes. Changes in wall backing can complicate comparisons.
portable-work-lights-comparison|Mark the camera and light positions on a sketch to make before and after photos easier to compare.
ai-workstations|Check GPU memory at the context length you actually use. Compare memory variants before ordering.
cad-laptops-comparison|Try sharing a CAD drawing at your normal display scaling. Ask a colleague whether the dimension labels are readable.
thermal-cameras|Take a visible photo with each thermal view. Include a recognizable corner to help locate the area later.
thermal-cameras-comparison|A cool patch alone cannot prove a leak. Record sunlight and room conditions before comparing wall temperatures."""
catalog=dict(row.split('|') for row in tips.splitlines())
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def fetch(url,headers=None,data=None):
    req=Request(url,headers={'User-Agent':'PickformDaily/1.0',**(headers or {})},data=data)
    with build_opener(NoRedirect()).open(req,timeout=14) as r:
        return r.read(2000000)

def validate(doc):
    urls=re.findall('href="(https://www.amazon.com/[^"]+)"',doc)
    if not urls or len(urls)!=doc.count('(paid link)') or 'As an Amazon Associate I earn from qualifying purchases.' not in doc:
        return None
    for url in urls:
        u=urlsplit(html.unescape(url))
        if u.netloc!='www.amazon.com' or parse_qs(u.query,keep_blank_values=True).get('tag')!=['pickform-20']:
            return None
    h=re.search('<h1>([^<]+)</h1>',doc)
    return (html.unescape(h[1]),len(urls)) if h else None

def inspect(slug):
    try: return validate(fetch(SITE+slug).decode())
    except Exception: return None

def api(url,headers,data=None):
    return json.loads(fetch(url,{'Content-Type':'application/json',**headers},None if data is None else json.dumps(data).encode()))

def duplicate(rows,slug):
    for stamp,body in rows:
        d=datetime.fromisoformat(stamp.replace('Z','+00:00')).astimezone(NY).date()
        if d>=today or (d>today-timedelta(days=7) and slug in body):
            return True
    return False

def youtube(slug,title,text):
    if env('YT_ENABLED')!='true':
        return 'Borrador · faltan acceso al piloto y OAuth'
    fields=dict(client_id=os.environ['YT_CLIENT'],client_secret=os.environ['YT_SECRET'],refresh_token=os.environ['YT_REFRESH'],grant_type='refresh_token')
    token=json.loads(fetch('https://oauth2.googleapis.com/token',data=urlencode(fields).encode()))['access_token']
    h={'Authorization':'Bearer '+token}
    url='https://youtube.googleapis.com/youtube/v3/posts?part=snippet,status'
    params=dict(channelId=channel,maxResults=50)
    for _ in range(20):
        res=api(url+'&'+urlencode(params),h)
        posts=res.get('items',[])
        if any(p['status']['publishingStatus']!='published' for p in posts) or duplicate([(p['snippet']['publishTime'],p['snippet']['textDisplay']) for p in posts],slug):
            return 'Omitido · actividad reciente o pendiente'
        if not res.get('nextPageToken'): break
        params['pageToken']=res['nextPageToken']
    else: return 'Omitido · historial incompleto'
    post=api(url,h,{'snippet':{'channelId':channel,'textDisplay':text}})
    pid=post['id']
    saved=api(url+'&'+urlencode({'postId':pid}),h)['items'][0]
    if saved['status']['publishingStatus']=='published' and saved['snippet']['channelId']==channel and SITE+slug in saved['snippet']['textDisplay']:
        return 'Publicado https://www.youtube.com/post/'+pid
    return 'Verificar en el canal antes de reenviar'

def forum(slug,title,text):
    host=env('FORUM_ORIGIN','')
    if not host or slug not in env('FORUM_GUIDES','').split(','):
        return 'Borrador · falta foro autorizado'
    rules=os.environ['RULES_URL']
    if not re.fullmatch(r'https://[a-z0-9.-]+',host) or not rules.startswith(host+'/'):
        return 'Bloqueado · revisar dominio'
    if hashlib.sha256(fetch(rules)).hexdigest()!=env('RULES_SHA256'):
        return 'Bloqueado · revisar normas'
    user=os.environ['FORUM_USER']
    h={'Api-Key':os.environ['FORUM_KEY'],'Api-Username':user}
    posts=api(host+'/user_actions.json?'+urlencode(dict(username=user,filter=4)),h)['user_actions']
    if duplicate([(p['created_at'],p['excerpt']+' '+p['title']) for p in posts],slug) or any(p['title']==title for p in posts):
        return 'Omitido · actividad reciente'
    r=api(host+'/posts.json',h,dict(title=title,raw=text,category=int(os.environ['FORUM_CATEGORY'])))
    if not r.get('id'): return 'Pendiente · no reenviar'
    p=api(host+'/posts/'+str(int(r['id']))+'.json',h)
    if p.get('username')==user and SITE+slug in p.get('raw',''):
        return 'Publicado '+host+'/t/'+str(int(p['topic_id']))
    return 'Revisar antes de reenviar'

def choose(day,offset):
    return list(catalog)[((day-date(2026,12,20)).days+offset)%len(catalog)]

def draft(platform,slug,title):
    tip=catalog[slug]
    if platform=='TikTok':
        return f'[0–4s] {title}\n[4–18s] {tip}\n[18–28s] See my guide on Pickform. {notice}\nCaption: {SITE+slug}'
    question={'Facebook':'What would you check first?', 'YouTube':'What would you try on your next project?', 'Discourse':'What other checks have worked for you, and why?'}[platform]
    return f'{title}\n\n{tip}\n\n{question}\n\nI wrote a guide on my site, Pickform. {notice}\n{SITE+slug}'


PRODUCTS=[
 ('pin-moisture-meters','General Tools MMD4E','B00275F5O2','Comprobar una mancha en madera o panel de yeso'),
 ('laser-distance-meters','Bosch GLM165-25G','B0931YY9LZ','Medir habitaciones para presupuestos'),
 ('digital-calipers','Mitutoyo 500-196-30','B00IG46NL2','Medir piezas para CAD'),
 ('thermal-cameras','FLIR C5','B08B9CBMY2','Documentar diferencias de temperatura'),
 ('pc-parts','Samsung 990 PRO 2TB','B0BHJJ9Y77','Almacenar proyectos y juegos'),
 ('pc-parts','AMD Ryzen 7 9800X3D','B0DKFMSMYK','Montar un equipo AM5 orientado a juegos')]
def direct(asin):
    if not re.fullmatch('[A-Z0-9]{10}',asin): raise ValueError('ASIN')
    return 'https://www.amazon.com/dp/'+asin+'/ref=nosim?tag=pickform-20'

def product_report(checks):
    rows=['## Productos para revisión editorial','As an Amazon Associate I earn from qualifying purchases.',
          'Selección por utilidad, sin datos de ventas. Verificar vendedor, variante y disponibilidad antes de publicar.']
    for slug,name,asin,reason in PRODUCTS:
        if checks.get(slug):
            rows.append(f'- [{name} (paid link)]({direct(asin)}) · {reason}')
    if not env('AMAZON_CREATORS_ID') or not env('AMAZON_CREATORS_SECRET'):
        return rows+['Creators API sin conectar. Enlaces construidos localmente.']
    try:
        token=api('https://api.amazon.com/auth/o2/token',{},dict(
            grant_type='client_credentials',scope='creatorsapi::default',
            client_id=env('AMAZON_CREATORS_ID'),client_secret=env('AMAZON_CREATORS_SECRET')))['access_token']
        slug,name,asin,_=PRODUCTS[(today.toordinal()+now.hour//6)%len(PRODUCTS)]
        if not checks.get(slug): return rows+['Guía bloqueada.']
        headers={'Authorization':'Bearer '+token,'x-marketplace':'www.amazon.com'}
        result=api('https://creatorsapi.amazon/catalog/v1/searchItems',headers,
                   dict(partnerTag='pickform-20',marketplace='www.amazon.com',keywords=name,
                        itemCount=10,resources=['itemInfo.title']))
        matches=[]
        for item in result['searchResult']['items']:
            title=item['itemInfo']['title']['displayValue'].lower()
            score=sum(w.lower() in title for w in name.split())
            if score==len(name.split()): matches.append(item['asin'])
        rows.append('Coincidencias del catálogo por nombre de modelo · '+name)
        for candidate in sorted(set(matches),key=lambda x:(x!=asin,x))[:3]:
            rows.append(f'- [{candidate} (paid link)]({direct(candidate)})')
        if not matches: rows.append('Sin coincidencias completas.')
    except Exception as err:
        rows.append('Catálogo sin verificar · '+type(err).__name__+(' '+str(err.code) if isinstance(err,HTTPError) else ''))
    return rows

def main():
    out=Path('out')
    out.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        checks=dict(zip(catalog,pool.map(inspect,catalog)))
    report=[f'# Pickform · {now:%Y-%m-%d %H:%M} NY',f'{sum(map(bool,checks.values()))}/18 guías verificadas · {sum(v[1] for v in checks.values() if v)} enlaces con etiqueta.','']
    from signals import research
    from creative import prepare, creative
    coverage,ranking=research(out,checks)
    pack,video_report=prepare(out,checks,ranking)
    scheduled=env('GITHUB_EVENT_NAME')=='schedule' and env('GITHUB_RUN_ATTEMPT')=='1' and today>date(2026,12,19)
    for name,offset,hour,fn in [('Facebook',0,9,None),('YouTube',4,15,youtube),('Discourse',9,9,forum),('TikTok',2,21,None)]:
        slug=choose(today,offset)
        status='Borrador · comprobar reglas e historial del grupo' if name=='Facebook' else 'Guion sin publicar' if name=='TikTok' else 'Borrador · sin envío en esta ejecución'
        if not checks[slug]:
            status='Bloqueado · verificación fallida'
            text='No compartir. '+catalog[slug]
        else:
            title=checks[slug][0]
            text=pack[name]['caption']
            if name=='TikTok':text=pack[name]['script']+'\n\n'+text
            if scheduled and now.hour==hour and fn:
                try: status=fn(slug,title,text)
                except Exception as err:
                    status='Revisar antes de reenviar · '+type(err).__name__+(' '+str(err.code) if isinstance(err,HTTPError) else '')
        report.extend([f'## {name} · {slug}',status,'',text,''])
        (out/(name+'.txt')).write_text(text)
    report+=['## Control de enlaces']+[f'- {k} · {v[1] if v else "ERROR"}' for k,v in checks.items()]
    report+=coverage+video_report
    if ranking:
        report+=['## Oportunidad editorial · solo para revisión', 'Seleccionada por coincidencia temática, sin pronóstico de ventas.']
        focus=ranking[0]
        idea=creative(focus,'YouTube',{},'checklist')['caption']
        (out/'top-topic.txt').write_text(idea)
        report+=[idea]
    products=product_report(checks)
    (out/'products.md').write_text('\n'.join(products))
    report+=products
    summary='\n'.join(report)
    (out/'report.md').write_text(summary)
    if env('GITHUB_STEP_SUMMARY'): Path(env('GITHUB_STEP_SUMMARY')).write_text(summary)
    print(report[1])
    if all(checks.values()):
        from media import generate
        generate(checks,out,ranking,pack['TikTok']['hook'])
    if not all(checks.values()): raise SystemExit(1)

if __name__=='__main__':
    if '--test' in sys.argv:
        s='<h1>Test</h1>As an Amazon Associate I earn from qualifying purchases.<a href="https://www.amazon.com/s?tag=pickform-20&amp;k=tool">Buy (paid link)</a>'
        assert validate(s) and not validate(s.replace('20','21')) and not validate(s.replace('Associate','X'))
        assert not validate(s.replace('.com','.com.example')) and not validate(s.replace('k=','tag=x&amp;k='))
        for i,p in enumerate(['Facebook','YouTube','Discourse','TikTok']):
            assert len({choose(today+timedelta(days=j),i) for j in range(18)})==18
            for g in catalog:
                t=draft(p,g,'Title')
                assert t.count('https://')==1 and SITE+g in t and notice in t
        assert duplicate([(now.isoformat(),'other')],'x')
        assert all(direct(a).endswith('tag=pickform-20') for _,_,a,_ in PRODUCTS)
        from creative import creative, variant, angle
        assert angle([{'title':'A vs B'}])=='comparison'
        for k in [*catalog,'mouse','wiper']:
            for p in ['Facebook','YouTube','Discourse','TikTok']:
                c=creative(k,p,{},'test')['caption']
                assert c.count('https://')==1 and SITE in c and notice in c and 'utm_content=' in c
        assert variant('x',today,{})[1]=='rotation'
        from editor_test import verify
        verify()
        print('Offline checks passed')
    else:
        main()

