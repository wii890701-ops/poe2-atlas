"""Generate connected Ice Shot research presets from GGG's pinned 1.0 tree."""
import base64, collections, json, pathlib, re, sys, urllib.request
URL="https://raw.githubusercontent.com/grindinggear/poe2-skilltree-export/1.0.0/data.json"
DEST=pathlib.Path("site/data/ice-tree-presets.json")
TARGETS=[
("16142","Deep Freeze","深度冷凍"),("32683","Essence of the Mountain","山地精華"),("28044","Coming Calamity","災難臨頭"),
("50884","Primal Sundering","原始震擊"),("33542","Quick Fingers","迅捷手指"),("59720","Beastial Skin","野獸皮膚"),
("63830","Marked for Sickness","病痛印記"),("44756","Marked Agility","印記靈敏"),("2745","The Noble Wolf","高貴之狼"),
("5802","Stand and Deliver","攔路搶劫"),("34168","Crashing Wave","震波")]
def clean(s):
    return re.sub(r'\[([^\]|]+)\|([^\]]+)\]',r'\2',str(s)).strip()
def main(data):
    nodes={str(k):v for k,v in data["nodes"].items()}
    idx,cls=next((i,c) for i,c in enumerate(data["classes"]) if c["name"]=="Ranger")
    start=next(k for k,n in nodes.items() if idx in (n.get("classStartIndex") or []))
    asc=next(a for a in cls["ascendancies"] if a.get("name")=="Deadeye")
    aid=asc["id"]
    ast=next(k for k,n in nodes.items() if n.get("isAscendancyStart") and n.get("ascendancyId")==aid)
    def allowed(k,root,asc_id=None):
        if k==root:return True
        n=nodes[k]
        if not isinstance(n.get("x"),(float,int)) or not isinstance(n.get("y"),(float,int)):return False
        if n.get("classStartIndex") is not None or n.get("isAscendancyStart"):return False
        if n.get("ascendancyId")!=asc_id and (n.get("ascendancyId") or asc_id):return False
        return not any(n.get(f) for f in ("isMastery","isProxy","hideConnection","isBlighted","unlockConstraint","isMultipleChoice","isMultipleChoiceVariant","isKeystone","isJewelSocket"))
    def graph(root,asc_id=None):
        g={k:set() for k in nodes if allowed(k,root,asc_id)}
        for k in g:
            for v in list(nodes[k].get("out") or [])+list(nodes[k].get("in") or []):
                v=str(v)
                if v in g:
                    g[k].add(v);g[v].add(k)
        return g
    def path(g,roots,target):
        prev={r:None for r in roots}
        q=collections.deque(sorted(roots))
        while q:
            cur=q.popleft()
            if cur==target:
                p=[]
                while prev[cur] is not None:
                    p.append(cur);cur=prev[cur]
                return p[::-1]
            for v in sorted(g[cur]):
                if v not in prev:prev[v]=cur;q.append(v)
        return None
    def connected(g,root,selected):
        reach={root};q=collections.deque([root])
        while q:
            for v in g[q.popleft()]:
                if v in selected and v not in reach:reach.add(v);q.append(v)
        return selected<=reach
    g=graph(start);ag=graph(ast,aid)
    verified=[];missing=[]
    for id,en,zh in TARGETS:
        # prefer exact original ID; if changed, only accept a unique exact name match
        matches=[k for k in g if k!=start and clean(nodes[k].get("name","")).casefold()==en.casefold()]
        chosen=id if id in matches else matches[0] if len(matches)==1 else None
        if chosen:verified.append((chosen,en,zh))
        else:missing.append(en)
    if len(verified)<6:raise ValueError("Too few verified target nodes: "+str(verified))
    amap={}
    for name in ["Point Blank","Endless Munitions","Gathering Winds","Mirage Deadeye"]:
        m=[k for k in ag if k!=ast and clean(nodes[k].get("name",""))==name]
        if len(m)==1:amap[name]=m[0]
    def add_asc(seq):
        selected=set();used=[]
        for name in seq:
            if name not in amap:continue
            p=path(ag,{ast}|selected,amap[name])
            if p is not None and len(selected|set(p))<=8:
                selected.update(p);used.append(name)
        assert connected(ag,ast,selected)
        return selected,used
    selected=set();chosen=[];presets=[]
    for label,limit,nt,ac in [("拓荒核心",40,3,1),("異界核心",80,9,3),("後期暴擊候選",123,11,4)]:
        for original,en,zh in TARGETS[:nt]:
            v=next((v for v in verified if v[1]==en),None)
            if not v or v[0] in [x[0] for x in chosen]:continue
            p=path(g,{start}|selected,v[0])
            if p is not None and len(selected|set(p))<=limit:
                selected.update(p);chosen.append(v)
        if not selected:raise ValueError("No connected allocations")
        assert connected(g,start,selected) and len(selected)<=limit
        aa,an=add_asc(["Point Blank","Endless Munitions","Gathering Winds","Mirage Deadeye"][:ac])
        obj={"v":1,"name":"Ice Shot - "+label,"c":"ranger","a":aid,"n":sorted(selected|aa),"w1":[],"w2":[],"r":[],"at":{},"j":[],"b":0}
        code="POE2_10_"+base64.urlsafe_b64encode(json.dumps(obj,ensure_ascii=False,separators=(",",":")).encode()).decode().rstrip("=")
        decoded=json.loads(base64.urlsafe_b64decode(code[8:]+"="*((-len(code[8:]))%4)))
        assert decoded==obj
        presets.append({"name":label,"points":len(selected),"ascPoints":len(aa),"targets":[{"id":i,"en":en,"zh":zh} for i,en,zh in chosen],"ascTargets":an,"code":code})
    return {"version":"1.0.0","source":URL,"note":"Connected core research routes, not a verified Fubgun build; all main nodes shared.","presets":presets,"unmatched":missing}
if __name__=="__main__":
    if len(sys.argv)>1:data=json.loads(pathlib.Path(sys.argv[1]).read_text())
    else:
        req=urllib.request.Request(URL,headers={"User-Agent":"POE2-Atlas (public fan planner)"})
        with urllib.request.urlopen(req,timeout=30) as response:data=json.load(response)
    out=main(data)
    DEST.parent.mkdir(parents=True,exist_ok=True)
    DEST.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"presets":[{k:v for k,v in p.items() if k!="code"} for p in out["presets"]],"unmatched":out["unmatched"]},ensure_ascii=False))
