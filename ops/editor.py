"""Original two-beat scripts and bounded observations of public PeerTube videos."""
import json, hashlib, statistics, re, math
from pathlib import Path
from datetime import date, timedelta

# Concrete task | decision | discussion prompt | next step
copy="""digital-calipers|Measure the same spacer across two axes.|If the readings differ, check the part before modeling it.|Which dimension usually needs a second check?|Compare caliper features
digital-calipers-comparison|Use a rule for the panel and calipers for the bore.|Test one joint before cutting the whole batch.|Which fit causes the most rework?|Choose a measuring tool
pc-parts|Open your heaviest project and start a render.|Check CPU and GPU use before choosing an upgrade.|Where does your workflow slow down?|Plan your PC upgrade
pc-parts-comparison|Load the biggest scene you render, including textures.|Check peak video memory before paying for more VRAM.|Which textures push your memory limit?|Compare graphics options
tire-pressure-gauges|Find the cold tire pressure on the vehicle placard.|Check cold tires against that target with your gauge.|Where do you keep your gauge?|Compare tire gauges
tire-pressure-gauges-comparison|Lay out the roadside gear already in your car.|Test the flashlight and list gaps before buying a kit.|Which item was missing from your kit?|Review the kit checklist
laser-distance-meters|Check which end of the meter starts the measurement.|Verify a known distance with a tape before drawing.|Which reference edge do you use indoors?|Compare laser measures
laser-distance-meters-comparison|Mark the wall face and baseboard on your sketch.|Label the exact surface you measured to before cutting.|How do you mark changes in wall depth?|Check the measuring guide
pin-moisture-meters|Mark each test point on a photo of the stain.|Repeat readings at the same points and material setting.|How do you document a second visit?|Compare moisture meters
pin-moisture-meters-comparison|Check whether pin marks would damage the finish.|For a pinless scan, note changes in the wall backing.|Which finishes make testing difficult?|Compare pin and pinless
portable-work-lights|Photograph the ceiling with even light.|Try side lighting from the same spot to reveal texture.|Which light angle shows the most detail?|Compare work lights
portable-work-lights-comparison|Mark both camera and light positions on a sketch.|Repeat the setup for a consistent after photo.|How do you keep job photos consistent?|Plan your photo setup
ai-workstations|Run your local model with a typical long prompt.|Check peak GPU memory at that context length.|What context length do you use most?|Size your AI workstation
ai-workstations-comparison|Check whether the model runs on your PC or online.|A GPU upgrade cannot speed up a remote model.|Which AI tasks run on your own computer?|Check your hardware needs
cad-laptops|Open an assembly and your usual reference drawings.|Orbit the model and watch for pauses before you buy.|What would you load for a laptop demo?|Compare CAD laptops
cad-laptops-comparison|Share a detailed drawing at your usual screen scale.|Ask someone to read the smallest dimension aloud.|Which labels disappear during screen sharing?|Check display options
thermal-cameras|Take a normal photo from the same spot as the scan.|Include a corner in both shots to locate the reading.|How do you match scans to rooms later?|Compare thermal cameras
thermal-cameras-comparison|Record recent sunlight and room conditions.|A cold spot alone cannot confirm a water leak.|What else would you check before drawing a conclusion?|Compare inspection tools
mouse|Check for a USB port for the mouse receiver.|Try mapping Fit View to a side button in your CAD app.|Which shortcut saves you the most time?|Check the G305 guide
wiper|Check both front blades and the rear blade separately.|Match lengths and connectors to the exact vehicle trim.|Which connector does your rear blade use?|Check fit before buying"""
beats={r[0]:r[1:] for r in (s.split('|') for s in copy.splitlines())}
def kind(title):
    for mode,rx in [('comparison','vs|versus|comparison|compare'),('tutorial','how|guide|tutorial|setup'),('test','review|tested|test')]:
        if re.search(r'\b('+rx+r')\b',title,re.I):return mode
    return 'checklist'

def observe(data,day,out,source=Path('ops/observations.json')):
    # Keep one baseline per unique video per day. Never record titles or user IDs.
    h=json.loads(source.read_text()) if source.exists() else {}
    h={d:x for d,x in h.items() if 0<=(day-date.fromisoformat(d)).days<28}
    current=h.setdefault(str(day),{})
    selected={}
    for k,feeds in data.items():
        rows=feeds.get('PeerTube')
        if not isinstance(rows,list):continue
        for v in rows:
            key=hashlib.sha256(v['url'].encode()).hexdigest()[:24]
            current.setdefault(k,{}).setdefault(key,[v['views'],kind(v['title'])])
        groups={}
        for key,(views,style) in current.get(k,{}).items():
            for d in sorted(h):
                days=(day-date.fromisoformat(d)).days
                if not 2<=days<=14:continue
                prior=h[d].get(k,{}).get(key)
                if prior and prior[0]<=views:
                    groups.setdefault(style,[]).append((views-prior[0])/days)
                    break
        scores={s:statistics.median(a) for s,a in groups.items() if len(a)>=2}
        if len(scores)>=2:
            first,second=sorted(scores,key=scores.get,reverse=True)[:2]
            if scores[first]>1.2*scores[second] and scores[first]>=1:selected[k]=first
    (out/'observations.json').write_text(json.dumps(h,sort_keys=True,indent=1)+'\n')
    return selected,len(h)

def choose_copy(platform,day,metrics):
    fallback='AB'[(day.toordinal()+day.toordinal()//18)%2]
    try:
        a,b=[metrics[platform][k] for k in 'AB']
        for r in (a,b):
            if any(type(r[f])!=int for f in ('orders','clicks','impressions')):raise ValueError
            if not 0<=r['orders']<=r['clicks']<=r['impressions']<=10**12 or r['impressions']<500:raise ValueError
        field='orders' if min(a['orders'],b['orders'])>=5 else 'clicks'
        def interval(r):
            n=r['impressions']; p=r[field]/n; z=1.96
            m=p+z*z/(2*n); w=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
            return (m-w)/(1+z*z/n),(m+w)/(1+z*z/n)
        x,y=interval(a),interval(b)
        if x[0]>y[1] or y[0]>x[1]:
            best='A' if x[0]>y[1] else 'B'
            if day.toordinal()%5==0:return ('B' if best=='A' else 'A'),'exploration'
            return best,field
        return fallback,'inconclusive'
    except (ValueError,TypeError,KeyError):return fallback,'rotation'

def write_copy(k,p,style,head,v,url,tags,notice):
    one,two,prompt,action=beats[k]
    mode={'comparison':'Compare','tutorial':'Step by step','checklist':'Quick check','test':'Try this'}[style]
    cta=action if v=='A' else 'See my buying guide'
    # An alternate opening task for each guide, independent of the source title.
    if v=='B':
        one=alternate[k]
    # Vary the delivery as a package. Do not infer the effect of a single word.
    steps=[one,two]
    if v=='B':steps[0]='1. '+steps[0];steps[1]='2. '+steps[1]
    title=head if p!='YouTube' else head+' | '+mode
    line='\n' if p in ('TikTok','YouTube') else ' '
    if style=='comparison':
        steps[0]='First · '+one
        steps[1]='Then · '+two
    elif style=='test':
        steps[0]='Test · '+one
        steps[1]='Check · '+two
    elif style=='tutorial':
        steps=['Step 1 · '+one,'Step 2 · '+two]
    text=title+'\n\n'+line.join(steps)
    if p in ('Facebook','Discourse'):text+='\n\n'+prompt
    body=f'{text}\n\n{cta} on my site, Pickform. {notice}\n{url}'
    if p!='Discourse':body+='\n\n'+tags
    frames=[head,*steps,cta+' on Pickform']
    script='\n'.join(f'{t}s {s}' for t,s in zip(['0–4','4–9','9–14','14–18'],frames))
    if body.count('https://')!=1 or notice not in body or max(len(s.split()) for s in frames)>17:
        raise ValueError('Editorial QA failed for '+k)
    return dict(title=title,mode=mode,hook=head,tip=' '.join(steps),caption=body,variant=v,format=style,frames=frames,
                script=script+'\nOverlay: '+notice)

alternate=dict(x.split('|') for x in '''digital-calipers|Rotate the spacer a quarter turn and measure again.
digital-calipers-comparison|Measure a sample bore before sizing a full panel.
pc-parts|Render a scene you work with every week.
pc-parts-comparison|Open a scene with your largest texture files.
tire-pressure-gauges|Read the cold PSI listed on the door placard.
tire-pressure-gauges-comparison|Unpack the kit you already have in the trunk.
laser-distance-meters|Find the reference icon on the laser measure.
laser-distance-meters-comparison|Sketch the baseboard where it meets the wall.
pin-moisture-meters|Number the reading locations on your first visit.
pin-moisture-meters-comparison|Decide if the surface can tolerate tiny pin holes.
portable-work-lights|Start with a photo under even ceiling light.
portable-work-lights-comparison|Note your distance and light angle on a floor plan.
ai-workstations|Test your model with a full project document.
ai-workstations-comparison|Find out where your AI tool processes the prompt.
cad-laptops|Load your own CAD assembly with references open.
cad-laptops-comparison|Start a screen share with a busy drawing.
thermal-cameras|Pair the scan with a standard photo of the area.
thermal-cameras-comparison|Note which wall was in direct sunlight.
mouse|Look for a free USB port on your workstation.
wiper|List the driver, passenger and rear blade sizes.'''.splitlines())
