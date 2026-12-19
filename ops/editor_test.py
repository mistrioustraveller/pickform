from pathlib import Path
import json,tempfile
from datetime import date,timedelta
from creative import creative,variant,catalog,extras,notice
from editor import observe,beats
def verify():
    assert set(beats)==set(catalog)|set(extras)
    for k in beats:
        for p in ['Facebook','YouTube','TikTok','Discourse']:
            for style in ['comparison','test','tutorial','checklist']:
                a,b=[creative(k,p,{},style,x) for x in 'AB']
                assert a['hook']!=b['hook'] and a['frames'][1]!=b['frames'][1]
                for item in [a,b]:
                    assert notice in item['caption'] and item['caption'].count('https://')==1
                    assert all(x in item['script'] for x in item['frames'])
    d=date(2026,12,19)
    while not d.toordinal()%5:d+=timedelta(days=1)
    def score(a,b):
        return variant('TikTok',d,{'TikTok':{k:dict(impressions=1000,orders=0,clicks=v) for k,v in zip('AB',[a,b])}})
    assert score(10,12)[1]=='inconclusive'
    assert score(100,12)==('A','clicks') and score(8,101)==('B','clicks')
    assert score(-1,120)[1]=='rotation'
    with tempfile.TemporaryDirectory() as folder:
        out=Path(folder)
        path=out/'observations.json'
        def trial(day,growth):
            rows=[dict(url=str(i),views=10+(growth if i<2 else 0),title='test' if i<2 else 'guide') for i in range(4)]
            return observe({'mouse':{'PeerTube':rows}},d+timedelta(days=day),out,path)
        assert trial(0,0)==({},1)
        assert trial(0,15)==({},1)
        assert trial(2,15)==({'mouse':'test'},2)
        assert trial(32,120)==({},1)
