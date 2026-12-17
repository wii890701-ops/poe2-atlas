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
        # Allow the verified Deadeye proximity-choice parent; its Point Blank option must be selected in game.
        blocked=("isMastery","isProxy","hideConnection","isBlighted","unlockConstraint","isKeystone","isJewelSocket")
        return not any(n.get(f) for f in blocked) and (k=="42416" and asc_id==aid or not (n.get("isMultipleChoice") or n.get("isMultipleChoiceVariant")))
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
    # Names and IDs checked against the official 1.0.0 export; retain conditional effects.
    EXTRA=[
        ("30341","Master Fletching","箭袋增益（Master Fletching）"),
        ("30132","Wrapped Quiver","箭袋增益（Wrapped Quiver）"),
        ("19722","Thin Ice","冰凍目標擊中（Thin Ice）"),
        ("47270","Inescapable Cold","冰凍累積（Inescapable Cold）"),
        ("26518","Cold Nature","冰冷傷害（Cold Nature）"),
        ("5257","Echoing Frost","冰緩後元素傷害（Echoing Frost）"),
        ("42103","Enduring Deflection","閃避與偏斜（Enduring Deflection）"),
        ("34908","Staunch Deflection","閃避轉偏斜（Staunch Deflection）"),
        ("52180","Trained Deflection","偏斜減傷（Trained Deflection）"),
        ("34541","Energising Deflection","護盾回充與偏斜（Energising Deflection）"),
        ("9652","Mending Deflection","偏斜與生命回補（Mending Deflection）"),
        ("35618","Cold Coat","冰凍與防禦（Cold Coat）"),
        ("9421","Piercing Ice","冰冷穿透（Piercing Ice）"),
        ("61027","Mana Blessing","魔力續航（Mana Blessing）"),
        ("36976","Marked for Death","印記撲殺（Marked for Death）")]
    for id,en,zh in EXTRA:
        if id in g and clean(nodes[id].get("name",""))==en:verified.append((id,en,zh))
    V={v[0]:v for v in verified}
    asc_steps=[("42416","Projectile Proximity Specialisation","投射物近接專精（遊戲內選零點射擊）"),
               ("12033","Endless Munitions","無限彈藥"),("30","Gathering Winds","集風"),("5817","Mirage Deadeye","幻影銳眼")]
    def add_asc(count):
        chosen=set();names=[];details=[]
        for id,en,zh in asc_steps[:count]:
            assert id in ag and clean(nodes[id].get("name",""))==en, "Ascendancy changed: "+en
            p=path(ag,{ast}|chosen,id)
            assert p is not None, "Disconnected ascendancy: "+en
            chosen.update(p)
            names.append(zh)
            details.append({"id":id,"name":zh})
        cost=sum(not nodes[i].get("isFree") for i in chosen)
        assert connected(ag,ast,chosen) and cost==count*2 and cost<=8,(count,cost,chosen)
        return chosen,cost,names,details
    def add_targets(selected,ids,limit,roots=None,blocked=None):
        selected=set(selected);picked=[]
        roots=set(roots or {start});blocked=set(blocked or [])
        sub={k:{v for v in adj if v not in blocked} for k,adj in g.items() if k not in blocked}
        for id in ids:
            if id not in V or id not in sub or id in roots:continue
            p=path(sub,roots|selected,id)
            if p is not None and len(selected|set(p))<=limit:
                selected.update(p);picked.append(id)
        return selected,picked
    # Core nodes first. Weapon set II uses mark nodes only; ordinary nodes never overlap sets.
    cold=["16142","32683","28044"]
    common=cold+["59720","30341","30132","19722","42103","34908","52180","34541","9652","47270","26518","5257","35618","61027"]
    hit=["50884","33542","9421","19722","5257","26518","47270"]
    marks=["63830","44756","2745","36976"]
    crit=["5802","34168"]
    presets=[]
    def pack(label,limit,sc,shared,w1,w2,chosen):
        assert not (shared&w1 or shared&w2 or w1&w2),"Overlapping weapon points"
        assert connected(g,start,shared) and connected(g,start,shared|w1) and connected(g,start,shared|w2),"Invalid connectivity"
        assert len(w1)<=20 and len(w2)<=20,"Conservative weapon point budget exceeded"
        pts=len(shared)+max(len(w1),len(w2))
        assert pts<=limit<=123,(label,pts,limit)
        aa,cost,an,ad=add_asc(sc)
        obj={"v":1,"name":"Ice Shot - "+label,"c":"ranger","a":aid,"n":sorted(shared|aa),"w1":sorted(w1),"w2":sorted(w2),"r":[],"at":{},"j":[],"b":0}
        code="POE2_10_"+base64.urlsafe_b64encode(json.dumps(obj,ensure_ascii=False,separators=(",",":")).encode()).decode().rstrip("=")
        assert json.loads(base64.urlsafe_b64decode(code[8:]+"="*((-len(code[8:]))%4)))==obj
        targets=[]
        for i in dict.fromkeys(chosen):
            if i in V and i in shared|w1|w2:
                _,en,zh=V[i];targets.append({"id":i,"en":en,"zh":zh,"set":"I" if i in w1 else "II" if i in w2 else "共用","stats":[clean(x) for x in nodes[i].get("stats",[])]})
        presets.append({"name":label,"points":pts,"sharedPoints":len(shared),"weapon1":len(w1),"weapon2":len(w2),"budget":limit,"ascPoints":cost,"targets":targets,"ascTargets":an,"ascDetails":ad,"code":code})
    early,e=add_targets(set(),cold,40)
    pack("拓荒冰凍核心",40,1,early,set(),set(),e)
    mid,m=add_targets(early,common+hit+marks,80)
    pack("異界非暴擊",80,3,mid,set(),set(),e+m)
    # Keep damage and mark nodes out of shared trunk so each can be set-specific.
    # Build a shared trunk excluding selected endpoints; either branch may attach only to shared.
    for label,limit,includecrit in [("終局非暴擊雙武器組",110,False),("後期暴擊雙武器組",123,True)]:
        exclusive=set(marks+hit+crit)
        trunk,t=add_targets(early,common,limit-20,blocked=exclusive)
        # Add defensive/utility notables, with a budget reserve for both branches.
        set2,s2=add_targets(set(),marks,20,roots={start}|trunk,blocked=set(hit+crit)-trunk)
        set1,s1=add_targets(set(),(crit if includecrit else [])+hit,20,roots={start}|trunk,blocked=set2|set(marks))
        # Spend remaining shared budget on verified relevant notables only, not filler.
        shared_cap=limit-max(len(set1),len(set2))
        extras=["35618","61027","34541","9652","52180","42103","34908","30132","30341","47270"]
        trunk,t2=add_targets(trunk,extras,shared_cap,blocked=set1|set2|exclusive)
        assert all(i in set2 for i in s2),"Mark assignment failed"
        assert "63830" in set2,"Critical mark node missing"
        assert set1 and set2,"Both weapon sets must contain allocations"
        pack(label,limit,4,trunk,set1,set2,e+t+t2+s1+s2)
    return {"version":"1.0.0","source":URL,"note":"Connected research presets; not a Fubgun export. Point Blank choice is manual. Weapon sets capped at 20 each.","presets":presets,"unmatched":missing}
if __name__=="__main__":
    if len(sys.argv)>1:data=json.loads(pathlib.Path(sys.argv[1]).read_text())
    else:
        req=urllib.request.Request(URL,headers={"User-Agent":"POE2-Atlas (public fan planner)"})
        with urllib.request.urlopen(req,timeout=30) as response:data=json.load(response)
    out=main(data)
    DEST.parent.mkdir(parents=True,exist_ok=True)
    DEST.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"presets":[{k:v for k,v in p.items() if k!="code"} for p in out["presets"]],"unmatched":out["unmatched"]},ensure_ascii=False))
