"""Refresh permitted public feeds. No client-side direct traffic to poe.ninja."""
import os, json, pathlib, urllib.request, urllib.parse, datetime, tempfile
ROOT=pathlib.Path(__file__).resolve().parent
OUT=ROOT/'site'/'data'/'snapshot.json'
NINJA='https://poe.ninja/poe2/api/economy/'
STEAM='https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/?appid=2694490&count=30&maxlength=1'
POB='https://api.github.com/repos/PathOfBuildingCommunity/PathOfBuilding-PoE2/releases/latest'

def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
def get(url):
    contact=os.environ.get('POE2_CONTACT','').strip()
    if url.startswith(NINJA) and not contact: raise ValueError('請先設定 POE2_CONTACT（行情 API 要求聯絡方式）')
    req=urllib.request.Request(url,headers={'User-Agent':'WraeclastAtlas/0.6 '+(contact or '(personal fan project)'), 'Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=20) as res:
        raw=res.read(8_000_001)
        if len(raw)>8_000_000: raise ValueError('response too large')
        return json.loads(raw)

def market(fetch):
    leagues=fetch(NINJA+'leagues')
    if not isinstance(leagues,list) or not leagues or not isinstance(leagues[0].get('id'),str): raise ValueError('invalid league response')
    league=leagues[0]['id']
    data=fetch(NINJA+'exchange/current/overview?'+urllib.parse.urlencode({'league':league,'type':'Currency'}))
    core=data['core']; primary=core['primary']; lines=data['lines']; items=core.get('items',[])
    if not isinstance(primary,str) or not primary or not isinstance(lines,list) or not lines: raise ValueError('invalid price response')
    names={str(i['id']):str(i.get('name',i['id'])) for i in items if isinstance(i,dict) and 'id' in i} if isinstance(items,list) else {str(k):str(v.get('name',k)) for k,v in items.items() if isinstance(v,dict)} if isinstance(items,dict) else {}
    import math
    rows=[]
    for x in lines:
        v=x.get('primaryValue'); ident=x.get('id')
        if isinstance(ident,str) and isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>=0:
            rows.append({'id':ident,'name':names.get(ident,ident),'value':v})
    if not rows: raise ValueError('no valid prices')
    return {'league':league,'leagueName':str(leagues[0].get('name',league)), 'unit':names.get(primary,primary),'rows':rows}

def news(fetch):
    d=fetch(STEAM)['appnews']; rows=[]
    if int(d['appid'])!=2694490: raise ValueError('wrong app')
    for n in d['newsitems']:
        if n.get('feedname')!='steam_community_announcements' and n.get('feedlabel')!='Community Announcements': continue
        title=n.get('title'); u=n.get('url'); date=n.get('date'); gid=n.get('gid')
        if not isinstance(title,str) or not isinstance(date,(int,float)) or not isinstance(u,str) or not u.startswith('https://'): continue
        rows.append({'id':str(gid),'title':title,'date':datetime.datetime.fromtimestamp(date,datetime.timezone.utc).isoformat(),'url':u})
    if not rows: raise ValueError('no official Steam news in response')
    return {'rows':sorted(rows,key=lambda n:n['date'],reverse=True)}

def pob(fetch):
    d=fetch(POB)
    if not isinstance(d.get('tag_name'),str) or not d['tag_name']: raise ValueError('invalid release')
    return {'tag':d['tag_name'],'date':d.get('published_at'),'url':d.get('html_url')}

SOURCES={'market':market,'news':news,'pob':pob}
def load(path=OUT):
    try:
        d=json.loads(path.read_text()); return d if d.get('schema')==1 else {'schema':1,'sources':{}}
    except (OSError,ValueError,AttributeError): return {'schema':1,'sources':{}}

def record_history(d, stamp):
    m=d['sources'].get('market',{})
    if m.get('status')!='ok': return
    data=m['data']; scope=[data['league'],data['unit']]
    h=d.get('marketHistory',{})
    if h.get('scope')!=scope: h={'scope':scope,'samples':[]}
    samples=h['samples']; hour=stamp[:13]
    sample={'at':stamp,'values':{r['id']:r['value'] for r in data['rows']}}
    if samples and samples[-1]['at'][:13]==hour: samples[-1]=sample
    else: samples.append(sample)
    cutoff=datetime.datetime.fromisoformat(stamp)-datetime.timedelta(days=7)
    h['samples']=[x for x in samples if datetime.datetime.fromisoformat(x['at'])>=cutoff][-169:]
    d['marketHistory']=h

def refresh(fetch=get,path=OUT):
    d=load(path); src=d.setdefault('sources',{}); attempt=now()
    for key,fn in SOURCES.items():
        old=src.get(key,{})
        try:
            payload=fn(fetch); src[key]={'status':'ok','checkedAt':attempt,'lastSuccess':now(),'data':payload}
        except Exception as e:
            src[key]={**old,'status':'error','checkedAt':attempt,'error':str(e)[:200]}
        print(key,src[key]['status'],flush=True)
    record_history(d,attempt)
    d['checkedAt']=attempt
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as f:
        json.dump(d,f,ensure_ascii=False,indent=2,allow_nan=False); tmp=f.name
    os.replace(tmp,path)
    return d

if __name__=='__main__': refresh()
