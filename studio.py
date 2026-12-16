"""Chrome scene workspace, sharing the existing Meirchat store and generation bridge."""
import base64
import copy
import os
import re
import time
import uuid
from datetime import datetime

import world as sim
import phone_os
from meirchat_v2_engine import CharacterPsychEngine
import story_location
import phone_credit
import dating
import onlyfans
import uber
import hotsecret
import meirair
from world import Problem, check, ident, text, num, fold, event, npc

app = None  # assigned by server during startup


def now():
    return int(time.time()*1000)


def find(items,key):
    return next((item for item in items if item.get("id")==key),None)


def get(items,key):
    value=find(items,key)
    check(value,"Kayıt bulunamadı. Sayfayı yenile.")
    return value


def conv_by_id(db,cid):
    c=next((c for c in db["conversations"].values() if c.get("conversation_id")==cid),None)
    check(c,"Sohbet bulunamadı.")
    return c


def identity(db,c):
    ch=get(db["custom_characters"],c["character_id"])
    person=find(db["personas"],c.get("user_persona_id")) or next((p for p in db["personas"] if p.get("is_default")),None)
    return ch,person or {"name":"Sen"}


def books(db,c):
    ch,person=identity(db,c)
    cid=c["conversation_id"]
    rb=db.get("conversation_rulebooks",{}).get(cid,{})
    primary=rb.get("rulebook_id") or (rb.get("snapshot") or {}).get("rulebook_id")
    attached=[]
    for kind,owner in (("conversation",c),("persona",person),("character",ch)):
        key=kind+":"+(cid if kind=="conversation" else str(owner.get("id","")))
        primary=primary or db.get("rulebook_attachments",{}).get(key) or owner.get("rulebook_id")
        for ref in (db.get("lorebook_attachments",{}).get(key),owner.get("lorebook_ids"),owner.get("lorebook_id"),owner.get("attached_lorebook_ids"),owner.get("attached_lorebook_id"),owner.get("attachedLorebookId")):
            for item in (ref if isinstance(ref,list) else [ref]):
                if item and item not in attached: attached.append(item)
    if rb.get("disabled") or rb.get("enabled") is False: primary=None
    return primary,attached


def definition(db,rid):
    return app.normalize_rulebook(get(db["rulebooks"],rid))


def fresh_book(db,rid,existing=None):
    norm=definition(db,rid)
    state=app.build_rulebook_hud(norm)["initial_state"]
    if existing and existing.get("rulebook_id")==rid:
        for mid in state["meters"]:
            if mid in existing.get("meters",{}):
                state["meters"][mid]=copy.deepcopy(existing["meters"][mid])
        for k in ("clock","_turn_index","_fired_triggers","_trigger_last_turn"):
            if k in existing: state[k]=copy.deepcopy(existing[k])
    return state


# IDs used by the bundled Rulebooks. Their hunger gauge represents fullness.
# Unknown meter names remain under the control of the original Rulebook.
NEED_LINK={"aclik":("food",False),"tokluk":("food",False),"enerji":("energy",False),
           "uyku-yorgunluk":("rest",True),"hijyen":("clean",False),"susuzluk":("water",True)}


def bound_need(m):
    return NEED_LINK.get(m["id"]) if m.get("type")=="bar" and m.get("min",0)==0 and m.get("max")==100 else None


def need_value(m,value):
    return sim.clamp(100-value if bound_need(m)[1] else value)


def setup(db,c):
    if c.get("studio"):
        return c["studio"]
    char,persona=identity(db,c)
    cid=c["conversation_id"]
    rid,lbs=books(db,c)
    saved=db.get("conversation_rulebooks",{}).get(cid,{}).get("snapshot") or {}
    primary=find(db["rulebooks"],rid)
    state=fresh_book(db,rid,saved) if primary else {}
    at=state.get("clock",{}).get("at") or datetime.now().isoformat(timespec="minutes")
    city="Miami" if "miami" in fold((primary or {}).get("name","")+" "+char.get("name","")) else "İstanbul"
    balance=debt=0
    currency="$" if city=="Miami" else "₺"
    loc=story_location.read(definition(db,rid),state) if primary else ""
    loc=loc or "Ev"
    for m in (primary or {}).get("meters",[]):
        current=state.get("meters",{}).get(m["id"],{})
        if m["id"] in ("para","money","balance"):
            balance=max(0,float(current.get("value") or 0))
            currency=m.get("unit") or currency
        if m["id"] in ("toplam-borc","debt"): debt=max(0,float(current.get("value") or 0))
    s=sim.new(char.get("name") or "Karakter",at,city,loc,balance,currency,debt)
    w=s["live"]
    # Stable IDs allow previewing legacy chats without migrating them on read.
    def actor_id(key):
        return uuid.uuid5(uuid.NAMESPACE_URL,"meirchat/"+cid+"/"+key).hex
    w["speaker"]=w["people"][0]["id"]=actor_id(c["character_id"])
    if primary:
        w["books"][rid]=state
        for m in primary.get("meters",[]):
            if bound_need(m):
                v=state["meters"].get(m["id"],{}).get("value")
                if isinstance(v,(int,float)): w["needs"][bound_need(m)[0]]=need_value(m,v)
        if any(key==fold(loc) for key in sim.CLIMATE):
            w["city"]=loc
            w["location"]="Ev"
            w["people"][0].update(location="Ev",home="Ev")
    w["lbs"]=[rid for rid in lbs if find(db["lorebooks"],rid)]
    w["primary"]=rid if primary else ""
    w["day0"]=sim.iso(sim.dt(at))
    w["frozen"]=bool(db.get("conversation_rulebooks",{}).get(cid,{}).get("frozen"))
    # Phone memories have explicit participants. Never grant them to the default speaker.
    w["facts"]=copy.deepcopy([m for m in db.get("conversation_memories",{}).get(cid,[])
                              if not m.get("phone_private")])
    for fact in w["facts"]:
        fact.setdefault("known", [w["speaker"]])
        fact.setdefault("weight", 3 if fact.get("is_pinned") else 2)
        fact.setdefault("born",0)
    w["summary"]=db.get("conversation_summaries",{}).get(cid,"")
    w["summary_owner"]=w["speaker"]
    for member in app._extract_sub_char_ids(char):
        other=find(db["custom_characters"],member)
        if other and other["id"]!=char["id"]:
            other_actor=sim.person(other["name"],"Grup üyesi",loc)
            other_actor["id"]=actor_id(member)
            other_actor["character_id"]=member
            w["people"].append(other_actor)
    c["studio"]=s
    return s


def sync(db,c):
    cid=c["conversation_id"]
    s=c["studio"]
    w=s["live"]
    memories=db.setdefault("conversation_memories",{})
    private=[m for m in memories.get(cid,[]) if m.get("phone_private")]
    memories[cid]=copy.deepcopy(w["facts"])+private
    db.setdefault("conversation_summaries",{})[cid]=w.get("summary","")
    db.setdefault("conversation_memory_meta",{})[cid]={"studio_rev":s["rev"]}
    cfg=db.setdefault("conversation_rulebooks",{}).setdefault(cid,{})
    main=w.get("primary")
    cfg.update(enabled=bool(main),disabled=not bool(main),frozen=w["frozen"])
    if main:
        cfg.update(rulebook_id=main,snapshot=copy.deepcopy(w["books"][main]))
    else:
        cfg.pop("rulebook_id",None)
        cfg.pop("snapshot",None)
    db.setdefault("lorebook_attachments",{})["conversation:"+cid]=w["lbs"].copy()


def capture(c,mid=None):
    """Save the scene at the last message before moving forward. Logs are append-only."""
    if not c["messages"]: return
    s=c["studio"]
    key=mid or c["messages"][-1]["id"]
    s["points"][key]=dict(live=copy.deepcopy(s["live"]),events=len(s["events"]),
                            phone=[m["id"] for m in s["phone"]],photos=len(s["photos"]))


def legacy_cleanup(db,c):
    """v37 messages have no scene snapshots. Keep only facts provably older than the cut."""
    cid=c["conversation_id"]
    ids={m["id"] for m in c["messages"]}
    cutoff=max((m.get("createdAt",0) for m in c["messages"]),default=0)
    rows=db.get("conversation_memories",{}).get(cid,[])
    db.setdefault("conversation_memories",{})[cid]=[m for m in rows if (
        m["source_id"] in ids if m.get("source_id") else 0 < (m.get("createdAt") or 0) <=cutoff)]
    for k in ("conversation_summaries","conversation_memory_meta"):
        db.setdefault(k,{}).pop(cid,None)
    snap=next((m.get("rulebook") for m in reversed(c["messages"]) if m.get("rulebook")),None)
    cfg=db.setdefault("conversation_rulebooks",{}).setdefault(cid,{})
    if snap: cfg["snapshot"]=copy.deepcopy(snap)
    else: cfg.pop("snapshot",None)


def restore(db,c,keep):
    s=c.get("studio")
    c["messages"]=keep
    ids={m["id"] for m in keep}
    point=s.get("points",{}).get(keep[-1]["id"]) if s and keep else None
    if not point:
        c.pop("studio",None)
        legacy_cleanup(db,c)
        if s:
            setup(db,c)
            for item in c["studio"]["live"]["facts"]:
                item["known"]=[c["studio"]["live"]["speaker"]]
    else:
        s["live"]=copy.deepcopy(point["live"])
        s["events"]=s["events"][:point["events"]]
        s["photos"]=s["photos"][:point["photos"]]
        s["phone"]=[m for m in s["phone"] if m["id"] in point["phone"]]
        s["bookmarks"]=[key for key in s["bookmarks"] if key in ids]
        s["points"]={key:v for key,v in s["points"].items() if key in ids}
        s["tick"]=time.time()
    if c.get("studio"):
        c["studio"]["rev"]=s["rev"]+1
        sync(db,c)
    for i,m in enumerate(keep):
        m["is_last_id"]=i==len(keep)-1
    c["updatedAt"]=now()


def remap(c,new_id):
    c["conversation_id"]=new_id
    remap_ids={m["id"]:"msg-"+str(uuid.uuid4()) for m in c["messages"]}
    for m in c["messages"]:
        m["id"]=remap_ids[m["id"]]
        m["conversation_id"]=new_id
        m["prev_id"]=remap_ids.get(m.get("prev_id"),"")
    if "studio" in c:
        remap_scene(c["studio"],new_id,remap_ids)


def remap_scene(s,cid,ids):
    s["bookmarks"]=[ids[m] for m in s.get("bookmarks",[]) if m in ids]
    s["points"]={ids[k]:p for k,p in s.get("points",{}).items() if k in ids}
    mem_ids={}
    for w in [s["live"]]+[p["live"] for p in s["points"].values()]:
        for fact in w["facts"]:
            fact["id"]=mem_ids.setdefault(fact["id"],"mem-"+str(uuid.uuid4()))
            fact["conversation_id"]=cid
        for item in w["facts"]+w["lore"]:
            if "source_id" in item: item["source_id"]=ids.get(item["source_id"],"")
    s["tick"]=time.time()


def branch(db,c,mid,label,rewind=False):
    check(mid in {m["id"] for m in c["messages"]},"Mesaj bulunamadı.")
    seq=app.build_linear_history(c["messages"],stop_at_id=mid,chosen_alt_id=mid)
    check(seq and seq[-1]["id"]==mid)
    new_id="conv-"+str(uuid.uuid4())
    origin=c["conversation_id"]
    other=copy.deepcopy(c)
    remap(other,new_id)
    other["label"]=label or (("Geri sarma öncesi" if rewind else "Alternatif")+
                             " · "+(c.get("label") or identity(db,c)[0]["name"]))
    other["createdAt"]=other["updatedAt"]=now()
    other["started_new"]=True
    db["conversations"][new_id]=other
    if rewind:
        other["studio"]["live"]["auto"]=False
        sync(db,other)
        restore(db,c,seq)
        out=c
    else:
        if mid!=c["messages"][-1]["id"]:
            cut=len(app.build_linear_history(c["messages"],stop_at_id=mid,chosen_alt_id=mid))
            # Rewind on source IDs in a detached copy, then allocate new message keys.
            fork=copy.deepcopy(c)
            fork["conversation_id"]=new_id
            for name in ("conversation_memories","conversation_rulebooks"):
                if origin in db.get(name,{}):
                    db[name][new_id]=copy.deepcopy(db[name][origin])
            restore(db,fork,copy.deepcopy(seq[:cut]))
            remap(fork,new_id)
            fork.update(label=other["label"],started_new=True,createdAt=other["createdAt"])
            db["conversations"][new_id]=other=fork
        other["studio"]["parent"]=origin
        other["studio"]["live"]["auto"]=False
        sync(db,other)
        out=other
    # Each fork inherits the psychology at its own cut, never the other timeline's later edits.
    for item in (other, c) if rewind else (other,):
        snapshot=next((m["psych_snapshot"] for m in reversed(item["messages"]) if m.get("psych_snapshot")),None)
        db.setdefault("conversation_psych",{})[item["conversation_id"]]=copy.deepcopy(snapshot or {"characters":{}})
    db.setdefault("latest_conv_by_char",{})[c["character_id"]]=out["conversation_id"]
    return out


def memory_state(w,item,viewer=None):
    if item.get("known") and (viewer or w["speaker"]) not in item["known"]:
        return "private"
    if item.get("is_pinned") or item.get("weight",2)>=3:
        return "fixed"
    age=max(0,w["elapsed"]-item.get("born",0))
    return "faded" if age>=1440*(3 if item.get("weight")==1 else 30) else "active"


def add_fact(c,body,mid="",auto=False):
    s=c["studio"]
    w=s["live"]
    content=text(body.get("content"),600,True)
    if auto and any(fold(x["content"])==fold(content) and memory_state(w,x)!="private" for x in w["facts"]): return
    owners=body.get("known",[w["speaker"]])
    check(isinstance(owners,list) and len(owners)>0)
    names=[npc(w,oid)["name"] for oid in owners]
    f=dict(id="mem-"+str(uuid.uuid4()),conversation_id=c["conversation_id"],content=content,
           known=owners,owners=names,createdAt=now(),weight=int(num(body.get("weight",2),1,3)),
           is_pinned=bool(body.get("pinned")),born=w["elapsed"],source_id=mid,
           memory_type="auto" if auto else "user")
    if auto and body.get("npc_name"):
        f.update(npc_name=body["npc_name"], category=body.get("category") or "identity")
    if body.get("edit"):
        old=get(w["facts"],body["edit"])
        f.update(id=old["id"],createdAt=old.get("createdAt",now()),source_id=old.get("source_id",""))
        w["facts"][w["facts"].index(old)]=f
        for note in w["lore"]:
            if note["content"]==old["content"] and note["known"]==old.get("known"):
                note.update(name=content[:60],content=content,known=owners,keywords=terms(content))
    else:
        w["facts"].append(f)
    if w["auto_lore"] and (auto or f["is_pinned"] or f["weight"]==3):
        lore(w,content,mid,owners)


def terms(content):
    return list(dict.fromkeys(re.findall(r"\b[\wÇŞİÖÜĞçşıöüğ]{4,}\b",content)))[:6]


def lore(w,content,mid,owners,keywords="",edit=None):
    tags=list(dict.fromkeys(x.strip()[:60] for x in re.split(r"[,;\n]",keywords) if x.strip()))[:30]
    duplicate=next((e for e in w["lore"] if e["content"]==content and e["known"]==owners and e["id"]!=edit),None)
    if duplicate:
        if edit: raise Problem("Bu not zaten var.")
        return
    if edit:
        row=get(w["lore"],edit)
    else:
        row=dict(id=ident(),source_id=mid)
        w["lore"].append(row)
    row.update(name=content[:60],keywords=tags or terms(content),content=content[:1000],known=owners)


def harvest(w,m):
    for piece in re.split(r"(?<=[.!?])\s+|\n",m["content"]):
        if re.search(r"yaşıyor|oturuyor|taşınd|çalışıyor|tanışt|kardeş|doğdu|söz ver|arkadaş|adım |seviyor|evlendi|okuyor",piece,re.I):
            lore(w,piece.strip()[:500],m["id"],m.get("witnesses",[w["people"][0]["id"]]))
            break


def visible_lore(w):
    expired={m["content"] for m in w["facts"] if memory_state(w,m)=="faded"}
    return [e for e in w["lore"] if (not e.get("known") or w["speaker"] in e["known"]) and e["content"] not in expired]


def context(w,s):
    p=npc(w)
    known=[f for f in w["facts"] if memory_state(w,f) in ("fixed","active")]
    fixed=[m["content"] for m in known if memory_state(w,m)=="fixed"]
    relevant=[q["text"] for q in w["consequences"] if q.get("who") in (None,p["id"])]
    lines=["SAHNE KAYDI / SCENE RECORD. Follow established facts. Never invent unknown events or disclose private thoughts.",
        f"Tarih ve saat {w['at']}, şehir {w['city']}, kullanıcının konumu {w['location']}, hava {sim.weather(w)}.",
        f"Bakiye {w['balance']} {w['currency']}, borç {w['debt']}. "+
        ", ".join(f"{sim.NEEDS[k]} {v:.0f}/100" for k,v in w["needs"].items()),
        f"Speak as {p['name']}. {p['role']}. Konumun {p['location']}. Planın {p['plan']}. Hedefin {p['goal']}.",
        "Davranışın "+p["habit"]+", ruh halin "+p["mood"]+". "+
        ", ".join(f"{sim.TRAITS[k]} {v}" for k,v in p["traits"].items()),
        "Private thought (never speak it aloud): "+p["thought"]+" "+p.get("private",""),
        "Kesin bilgiler: "+" | ".join(fixed[-12:]),
        "Kalıcı sonuçlar: "+" / ".join(relevant[-8:]),
        "Özel telefon: "+" / ".join(("Sen " if m["side"]=="in" else "Kullanıcı ")+m["body"][:240]
                       for m in [m for m in s["phone"] if m["who"]==p["id"]][-5:]),
        "Göstergeler: "+", ".join(f"{m['label']} {m['value']}" for m in w["meters"] if not m["hidden"])]
    # The scene map is private to this branch and does not publish links into a shared book.
    for link in w.get("links", []):
        if p["id"] not in (link["a"],link["b"]): continue
        a,b=find(w["people"],link["a"]),find(w["people"],link["b"])
        if a and b:
            lines.append(f"Direct scene relationship (data only): {a['name']} ↔ {b['name']} · {link['label']}.")
    for rid,state in w["books"].items():
        if rid==w["primary"]: continue
        state=copy.deepcopy(state)
        if state.get("clock") and not w["frozen"]: align_clock(state,state["clock"].get("at"),w["at"])
        book=find(app.LOCAL_STORE["rulebooks"],rid)
        if book:
            lines.append(app.LMS_BRIDGE._format_rulebook_prompt(app.normalize_rulebook(book),state,p["name"],"Kullanıcı",False)[:2500])
    return "\n".join(lines),known


def check_reply(s,reply):
    """Correct explicit structured contradictions, never rewrite a free-form memory by guessing."""
    w=s["live"]
    claims={"Şu anki saat":w["at"][11:16],"Güncel bakiye":str(w["balance"])+" "+w["currency"]}
    for f in w["facts"]:
        if memory_state(w,f)=="fixed":
            m=re.fullmatch(r"([^=\n]{2,44})\s*=\s*([^\n]{1,140})",f["content"])
            if m: claims[m[1].strip()]=m[2].strip()
    for k,value in claims.items():
        pat=r"(?im)(?<!\w)("+re.escape(k)+r"[ \t]*[:=][ \t]*)([^\n.,;!?*]+)"
        def correct(match):
            if fold(match[2].strip())==fold(value): return match[0]
            event(s,"Sabit bilgiyle çelişen ifade düzeltildi","check",k,match[2].strip(),value)
            return match[1]+value
        reply=re.sub(pat,correct,reply)
    return reply


def align_clock(state,old_at,new_at):
    clock=state["clock"]
    d=sim.dt(new_at)
    clock.update(at=new_at,minute_of_day=d.hour*60+d.minute,label=new_at.replace("T"," · "),
                 day=max(1,clock.get("day",1)+(d.date()-sim.dt(old_at or new_at).date()).days))


def update_books(db,s,raw="",answer="",primary_result=None,turn=False,reason="Sahne"):
    w=s["live"]
    if w["frozen"]: return
    for rid,prev in list(w["books"].items()):
        original=find(db["rulebooks"],rid)
        if not original: continue
        book=app.normalize_rulebook(original)
        state=copy.deepcopy(prev)
        loc_meter=story_location.meter(book)
        if turn:
            if rid==w["primary"] and primary_result:
                state=copy.deepcopy(primary_result)
            else:
                _,state=app.LMS_BRIDGE._extract_and_apply_rulebook_update(answer,book,prev,
                    char_name=npc(w)["name"],user_name="Kullanıcı",user_message=raw,auto_update=True,allow_utility_audit=False)
        if "clock" in state:
            state["clock"]["day"]=prev.get("clock",{}).get("day",1)
            align_clock(state,prev.get("clock",{}).get("at"),w["at"])
        for m in book["meters"]:
            key=m["id"]
            entry=state["meters"].get(key,{})
            old=prev.get("meters",{}).get(key,{})
            if rid==w["primary"] and m.get("type")=="number" and key in ("para","money","balance","debt","toplam-borc"):
                field="debt" if key in ("debt","toplam-borc") else "balance"
                if turn and old.get("value")==w[field] and entry.get("value")!=old.get("value"):
                    sim.change(s,w,field,max(0,num(entry.get("value",0))),"Borç" if field=="debt" else "Bakiye",reason,"money")
                entry["value"]=w[field]
            if rid==w["primary"] and bound_need(m):
                need=bound_need(m)[0]
                entry["value"]=need_value(m,w["needs"][need])
            if rid==w["primary"] and m is loc_meter:
                # A venue is not the city. Never reset a room to the city on a quiet turn.
                if turn and entry!=old and story_location.read(book,state)!=story_location.read(book,prev):
                    loc=story_location.read(book,state)
                    sim.change(s,w,"location",loc,"Konum",reason,"location")
                    if fold(loc) in sim.CLIMATE:
                        sim.change(s,w,"city",loc,"Şehir",reason,"location")
                elif m.get("type")=="select":
                    match=next((opt for opt in m.get("items",[]) if fold(opt.get("label",""))==fold(w["location"])),None)
                    if match:
                        entry.update(selected=match["id"],value=1)
                else:
                    entry["text"]=w["location"]
            if m.get("type")=="clock":
                a,b=prev.get("clock",{}).get("at"),state.get("clock",{}).get("at")
            else:
                def read(row):
                    return row.get("items",row.get("selected",row.get("text",row.get("value"))))
                a,b=read(old),read(entry)
            if a!=b:
                event(s,reason,"book",book["name"]+" · "+m.get("label",key),a,b,hidden=m.get("visible") in (False,"hidden"))
        w["books"][rid]=state


def record(c,role,content,stamp,**fields):
    s=c["studio"]
    w=s["live"]
    previous=app.build_linear_history(c["messages"])
    if previous: previous[-1]["is_last_id"]=False
    row=dict(id="msg-"+str(uuid.uuid4()),conversation_id=c["conversation_id"],character_id=c["character_id"],
             role=role,content=content,prev_id=previous[-1]["id"] if previous else "",createdAt=stamp,
             created_at=datetime.utcfromtimestamp(stamp/1000).isoformat(timespec="milliseconds")+"Z",
             is_last_id=True,scene_at=w["at"],witnesses=[w["speaker"]],**fields)
    c["messages"].append(row)
    c["updatedAt"]=stamp
    return row


def turn(db,c,b):
    s=c["studio"]
    w=s["live"]
    char,user=identity(db,c)
    raw=text(b.get("message"),20000)
    image=text(b.get("image_key"),160)
    check(not image or re.fullmatch(r"_local/uploads/[0-9a-f]{32}\.(?:png|jpg|webp|gif)",image),"Görsel yolu hatalı.")
    mode=b.get("mode","chat")
    if mode=="continue" and (raw or image): mode="chat"
    check(raw or image or mode=="continue","Bir mesaj yaz.")
    capture(c)
    t=max(now(),max((m.get("createdAt") or 0 for m in c["messages"]),default=0)+1)
    p=npc(w)
    primary=w.get("primary")
    norm=definition(db,primary) if primary and find(db["rulebooks"],primary) else None
    history=app.build_linear_history(c["messages"])
    history=[m for m in history if p["id"] in m.get("witnesses",[w["people"][0]["id"]])]
    if mode!="continue":
        to=b.get("to","")
        if not to and not w["frozen"]:
            if story_location.meter(norm):
                draft=copy.deepcopy(w["books"][primary])
                story_location.apply(norm,draft,raw,p["name"],user["name"])
                if draft != w["books"][primary]:
                    to=story_location.read(norm,draft)
            else:
                to=story_location.destination(raw,char_name=p["name"],user_name=user["name"])
        sim.evaluate_action(s,raw,b.get("minutes"),b.get("action"),to)
        fields={"image_url":"https://cdn.nd-api.com/"+image} if image else {}
        row=record(c,"user",raw,t,**fields)
        if b.get("voice"): row["voice"]=b["voice"]
        if w["auto_lore"]: harvest(w,row)
        capture(c)
    if mode=="action":
        update_books(db,s,raw,turn=True,reason=raw[:130])
        sim.run_rules(s)
        if w["primary"]: row["rulebook"]=copy.deepcopy(w["books"][w["primary"]])
        capture(c)
        return
    # Keep the Studio speaker's own viewpoint. For shared traits, a phone edit takes priority.
    phone_psych=db.setdefault("conversation_psych",{}).setdefault(c["conversation_id"],{"characters":{}})
    key,entry=CharacterPsychEngine.get_character_entry(phone_psych,p["name"])
    key=key or p["name"]
    entry=copy.deepcopy(entry or CharacterPsychEngine.seed_from_profile(key,p["role"]))
    previous_traits=p["traits"].copy()
    for axis in ("trust","love","anger","jealousy"):
        if axis in (entry.get("manual_axes") or {}):
            p["traits"][axis]=entry["axes"][axis]
        else:
            entry["axes"][axis]=p["traits"][axis]
    if p["traits"]!=previous_traits:
        sim.personality(p)
    prompt,memories=context(w,s)
    lorebooks=[app.normalize_lorebook(x) for x in db["lorebooks"] if x["id"] in w["lbs"]]
    lorebooks.append({"name":"Sahne defteri","entries":visible_lore(w)})
    speaker=copy.deepcopy(char) if p is w["people"][0] else {"name":p["name"],"id":p["id"],"persona":p["role"]+" · "+p["habit"]+" · "+p["goal"]}
    preview=copy.deepcopy(w["books"].get(primary))
    if preview and not w["frozen"]:
        if preview.get("clock"): align_clock(preview,preview["clock"].get("at"),w["at"])
        for m in (norm or {}).get("meters",[]):
            if bound_need(m) and m["id"] in preview["meters"]:
                preview["meters"][m["id"]]["value"]=need_value(m,w["needs"][bound_need(m)[0]])
    if p.get("character_id"):
        speaker=copy.deepcopy(find(db["custom_characters"],p["character_id"]) or speaker)
    # The real provider remains the user's existing selection. No simulation advances on an error.
    phone = db.get("conversation_phone", {}).get(c["conversation_id"])
    phone_context = "\n".join(filter(None, [phone_os.story_assets(phone, norm, preview),
                                             phone_os.format_recent_calls_context(phone),
                                             dating.context(phone, raw, history),
                                             onlyfans.context(phone),
                                             uber.context(phone),
                                             hotsecret.context(phone), meirair.context(phone)]))
    gen=app.LMS_BRIDGE.generate_chat_reply(character=speaker,persona=user,history_messages=history,
        user_message=raw,memories=memories,rolling_summary=w["summary"] if w["summary_owner"]==p["id"] and len(w["people"])==1 else "",
        mode="continue" if mode=="continue" else "normal",story_mode=c.get("mode")=="story",
        lorebooks=lorebooks,rulebook_norm=norm,rulebook_snapshot=preview,rulebook_frozen=w["frozen"],
        image_key=image,language="tr",scene_context=prompt,phone_context=phone_context,
        studio_speaker=p["name"],studio_age_limited=CharacterPsychEngine.age_limited(char),
        psych_state={"characters":{key:entry}},
        world_state={"location":w["location"],"weather":sim.weather(w),"date":w["at"][:10],"time":w["at"][11:16]})
    check(gen.get("ok"),str(gen.get("error") or "Model yanıt vermedi.")[:500])
    answer=check_reply(s,gen["content"])
    update_books(db,s,raw,answer,gen.get("rulebook_snapshot"),mode!="continue",raw[:130] or "Devam")
    sim.run_rules(s)
    reply=record(c,"bot",answer,t+1,speaker=p["name"],model=gen.get("model",""))
    name,updated=CharacterPsychEngine.get_character_entry(gen.get("psych_state"),p["name"])
    if updated:
        phone_psych.setdefault("characters",{}).pop(key,None)
        phone_psych["characters"][name]=updated
        phone_psych["updated_at"]=updated.get("updated_at",now())
        reply["psych_snapshot"]=copy.deepcopy(phone_psych)
    if gen.get("lorebook_report"):
        reply["lorebook_report"]=gen["lorebook_report"]
    if not w["frozen"]:
        market_world = dict(date=w["at"][:10], time=w["at"][11:16])
        phone_credit.collect(db, c, phone, norm, w["books"].get(primary), market_world["date"], reply["id"])
        if phone_os.market_open(market_world) and (phone or phone_os.find_all_money_meters(norm)):
            portfolio = phone_os.get_or_init_phone(db, c["conversation_id"], w["currency"])
            phone_os.settle_market(portfolio, norm, w["books"].get(primary), market_world, reply["id"])
    if w["auto_lore"]: harvest(w,reply)
    if primary: reply["rulebook"]=copy.deepcopy(w["books"][primary])
    if mode!="continue" and gen.get("image_description"): row["image_description"]=gen["image_description"]
    for item in gen.get("new_memories") or []:
        if isinstance(item,dict) and item.get("text"):
            add_fact(c,dict(content=item["text"][:480], npc_name=item.get("npc_name"),
                            category=item.get("category")),reply["id"],True)
    if gen.get("trimmed_messages") and len(w["people"])==1:
        w["summary"]=app.LMS_BRIDGE._fallback_rolling_summary(w.get("summary",""),gen["trimmed_messages"][-12:],p["name"],user["name"])[:2400]
    capture(c)


def upload(b):
    data=b.get("data","")
    check(isinstance(data,str) and len(data)<12_000_000,"Medya en fazla 8 MB olmalı.")
    try: raw=base64.b64decode(data.split(",",1)[-1],validate=True)
    except ValueError: raise Problem("Dosya okunamadı.")
    check(len(raw)<=8*1024*1024,"Medya en fazla 8 MB olmalı.")
    audio=b.get("kind")=="voice"
    if audio:
        check(raw.startswith(b"\x1aE\xdf\xa3"),"WebM ses kaydı bekleniyor.")
        ext=".webm"
    else:
        import chat_transfer
        ext=app.detect_image_ext(raw)
        check(ext in (".jpg",".png",".gif",".webp") and chat_transfer._image_valid("x"+ext,raw),"JPG, PNG, GIF veya WebP seç.")
    name=ident()+ext
    with open(os.path.join(app.UPLOADS_DIR,name),"xb") as f: f.write(raw)
    return "_local/uploads/"+name


def adjust(db,c,b):
    op=b["op"]
    s=c["studio"]
    w=s["live"]
    key=b.get("key")
    if op=="tick":
        passed=int((time.time()-s.get("tick",time.time()))/60)
        if not w["auto"] or passed<1: return False
        s["tick"]+=min(passed,1440)*60
        sim.advance(s,min(passed,1440),reason="Otomatik zaman")
    elif op=="clock":
        check(not s.get("time_set"),"Başlangıç saati zaten ayarlandı. Zamanı ilerlet seçeneğini kullan.")
        check(not w["elapsed"],"Hikâye ilerledi. Tarihi değiştirmek için başlangıca dön.")
        w["day0"]=w["at"]=sim.iso(sim.dt(b.get("at")))
        s["time_set"]=True
        event(s,"Başlangıç zamanı seçildi","time")
    elif op=="settings":
        for k in ("city","location","currency"):
            sim.change(s,w,k,text(b[k],64,True),{"city":"Şehir","location":"Konum","currency":"Para birimi"}[k],"Dünya ayarları")
        for k,label in (("balance","Bakiye"),("salary","Maaş"),("bills","Faturalar"),("debt","Borç")):
            sim.change(s,w,k,num(b[k],0),label,"Dünya ayarları","money")
        w["payday"]=int(num(b["payday"],1,28))
        w["auto"]=bool(b.get("auto"))
        w["auto_lore"]=bool(b.get("auto_lore"))
        s["tick"]=time.time()
    elif op=="money":
        sim.money(s,b["type"],b["amount"],text(b.get("note"),100) or "Manuel işlem")
    elif op=="advance":
        sim.advance(s,int(num(b["minutes"],1,43200)),b.get("action","wait"),b.get("to",""))
    elif op=="switch":
        w["speaker"]=npc(w,key)["id"]
    elif op=="person":
        p=npc(w,key) if key else sim.person(text(b.get("name"),50,True))
        if not key:
            check(len(w["people"])<40,"En fazla 40 karakter eklenebilir.")
            check(all(fold(q["name"])!=fold(p["name"]) for q in w["people"]),"Bu ad kullanılıyor.")
            w["people"].append(p)
        for k in ("role","home","work","location","goal","private","outing"):
            p[k]=text(b.get(k,p.get(k)),350 if k in ("private","goal") else 80,k not in ("private","outing"))
        p["begin"]=int(num(b["begin"],0,22))
        p["end"]=int(num(b["end"],p["begin"]+1,23))
        p["active"]=bool(b.get("active"))
        p["inbox"]=bool(b.get("inbox"))
        p["plan"]=p["goal"]
        for k,label in sim.TRAITS.items():
            if k in b: sim.change(s,p["traits"],k,num(b[k],0,100),p["name"]+" · "+label,"Elle ayarlandı","social")
        sim.personality(p)
        event(s,p["role"],"npc",p["name"])
    elif op=="link":
        a,d=npc(w,b["a"]),npc(w,b["b"])
        check(a!=d,"Farklı iki karakter seç.")
        w["links"]=[l for l in w["links"] if {l["a"],l["b"]}!={a["id"],d["id"]}]
        w["links"].append(dict(id=ident(),a=a["id"],b=d["id"],label=text(b["label"],64,True),share=bool(b.get("share"))))
    elif op=="relate": sim.relate(s,npc(w,key),b["signal"])
    elif op=="phone":
        p=npc(w,key)
        sim.exchange(s,p,b["body"])
        sim.advance(s,1,"talk",reason="Mesajlaşma")
    elif op=="read":
        for m in s["phone"]:
            if m["who"]==key: m["seen"]=True
    elif op=="bookmark":
        get(c["messages"],key)
        if key in s["bookmarks"]: s["bookmarks"].remove(key)
        else: s["bookmarks"].append(key)
    elif op=="memory":
        if key: get(c["messages"],key)
        add_fact(c,b,key or (c["messages"][-1]["id"] if c["messages"] else ""))
    elif op=="pin":
        f=get(w["facts"],key)
        f["is_pinned"]=not f.get("is_pinned")
        f["born"]=w["elapsed"]
    elif op=="remove":
        check(b["type"] in ("facts","rules","meters","lore","links"))
        items=w[b["type"]]
        old=get(items,key)
        if b["type"]=="meters":
            check(not any(key in (r["source"],r["target"]) for r in w["rules"]),"Önce bağlı kuralları kaldır.")
        if b["type"]=="facts":
            w["lore"]=[v for v in w["lore"] if (v["content"],v["known"])!=(old["content"],old.get("known"))]
        items.remove(old)
    elif op=="lore":
        value=text(b.get("content"),1000,True)
        owners=b.get("known",[w["speaker"]])
        check(isinstance(owners,list) and owners,"En az bir karakter seç.")
        for who in owners: npc(w,who)
        lore(w,value,key,owners,text(b.get("keywords"),500),b.get("edit"))
    elif op=="extract":
        seq=app.build_linear_history(c["messages"])
        for m in seq:
            harvest(w,m)
        for fact in w["facts"]:
            if memory_state(w,fact) in ("fixed","active"):
                lore(w,fact["content"],fact.get("source_id",""),fact.get("known",[w["speaker"]]))
    elif op=="meter":
        label=text(b["label"],55,True)
        lo=num(b["min"]);hi=num(b["max"])
        check(hi>lo,"Üst sınır alt sınırdan büyük olmalı.")
        m=get(w["meters"],key) if key else {"id":ident()}
        if not key: w["meters"].append(m)
        m.update(label=label,min=lo,max=hi,hidden=bool(b.get("hidden")))
        sim.change(s,m,"value",num(b["value"],lo,hi),label,"Editör","meter",hidden=m["hidden"])
    elif op=="rule":
        check(b["optest"] in sim.RULE_OPS)
        check(b["source"] in {*sim.NEEDS,*sim.TRAITS,"balance","debt",*sim.metric_map(w)})
        get(w["meters"],b["target"])
        r=get(w["rules"],key) if key else {"id":ident()}
        if not key: w["rules"].append(r)
        r.update(name=text(b["name"],70,True),source=b["source"],op=b["optest"],threshold=num(b["threshold"]),
                 target=b["target"],delta=num(b["delta"]),effect=text(b.get("effect"),220),enabled=True,latched=False)
    elif op=="toggle":
        r=get(w["rules"],key)
        r["enabled"]=not r["enabled"]
        r["latched"]=False
    elif op=="sort":
        order=b["order"]
        check(len(order)==len(w["meters"]) and set(order)==set(sim.metric_map(w)))
        w["meters"]=[get(w["meters"],k) for k in order]
    elif op=="books":
        ids=b.get("ids",[])
        check(isinstance(ids,list) and len(ids)==len(set(ids)))
        if b.get("primary"):
            check(b["primary"] in ids,"Ana kitabı da etkinleştir.")
            ids=[b["primary"]]+[rid for rid in ids if rid!=b["primary"]]
        if ids and b.get("initialize") and ids[0]!=w["primary"]:
            check(w["elapsed"]==0,"Başlangıç değerleri yalnızca zaman ilerlemeden alınabilir.")
            # Read defaults through the same path as a new conversation. Leave personal links and notes alone.
            temp_id="init-"+ident()
            temp=dict(conversation_id=temp_id,character_id=c["character_id"],user_persona_id=c.get("user_persona_id"))
            source={**db,"conversation_rulebooks":{temp_id:{"rulebook_id":ids[0]}}}
            init=setup(source,temp)["live"]
            meter_ids=set(init["books"][ids[0]]["meters"])
            if "clock" in init["books"][ids[0]]:
                w.update(at=init["at"],day0=init["at"])
            if meter_ids.intersection(("para","money","balance")):
                w.update(balance=init["balance"],currency=init["currency"])
            if meter_ids.intersection(("debt","toplam-borc")): w["debt"]=init["debt"]
            if story_location.meter(definition(db,ids[0])):
                w.update(city=init["city"],location=init["location"])
            for key in meter_ids.intersection(NEED_LINK):
                state_key=NEED_LINK[key][0]
                w["needs"][state_key]=init["needs"][state_key]
            event(s,"Ana kitabın başlangıç değerleri uygulandı","book")
        w["off_books"]={**w.get("off_books",{}),**w["books"]}
        w["books"]={rid:fresh_book(db,rid,w["off_books"].pop(rid,None)) for rid in ids}
        w["primary"]=ids[0] if ids else ""
        w["lbs"]=[get(db["lorebooks"],x)["id"] for x in b.get("lbs",[])]
        w["frozen"]=bool(b.get("frozen"))
        event(s,"Etkin kitaplar değişti","book")
    elif op=="book_value":
        check(not w["frozen"],"Önce kitapları çöz.")
        book=definition(db,b["book"])
        m=get(book["meters"],key)
        check(m["type"] in ("bar","number","pips","text","select"))
        entry=w["books"][b["book"]]["meters"][key]
        field="value"
        if m["type"]=="text":
            field="text"; value=text(b["value"],500)
        elif m["type"]=="select":
            field="selected";value=get(m["items"],b["value"])["id"]
        else:
            lo=m.get("min");hi=m.get("max")
            value=num(b["value"],lo if lo is not None else -1e12,hi if hi is not None else 1e12)
            if w["primary"]==b["book"]:
                if key in ("para","money","balance"): w["balance"]=max(value,0)
                if key in ("debt","toplam-borc"): w["debt"]=max(value,0)
        if w["primary"]==b["book"]:
            if bound_need(m):
                need=bound_need(m)[0]
                sim.change(s,w["needs"],need,need_value(m,value),sim.NEEDS[need],"Editör","need")
            if m is story_location.meter(book):
                loc=get(m["items"],value)["label"] if m["type"]=="select" else value
                sim.change(s,w,"location",loc,"Konum","Editör","location")
                if fold(loc) in sim.CLIMATE:
                    sim.change(s,w,"city",loc,"Şehir","Editör","location")
        sim.change(s,entry,field,value,m.get("label",key),"Editör","book",hidden=m.get("visible") in (False,"hidden"))
    elif op=="photo":
        key=upload(b)
        s["photos"].append({"image_url":key,"at":w["at"],"caption":text(b.get("caption"),150),"who":npc(w,b["who"])["id"]})
    elif op=="rename": c["label"]=text(b["label"],100,True)
    else: raise Problem("İşlem tanınmadı.")
    sim.run_rules(s)
    update_books(db,s,reason="Dünya güncellemesi")
    return True


def listing(db):
    def mini(items,fields=("id","name","avatar_url")):
        return [{k:v.get(k) for k in fields} for v in items]
    convs=[]
    for c in db["conversations"].values():
        ch=find(db["custom_characters"],c.get("character_id"))
        if not ch: continue
        rows=app.build_linear_history(c.get("messages",[]))
        convs.append(dict(id=c["conversation_id"],char=ch["id"],title=c.get("label") or ch["name"],
                          at=c.get("updatedAt") or c.get("createdAt") or 0,count=len(rows),
                          last=rows[-1].get("content","")[:112] if rows else "",
                          parent=c.get("studio",{}).get("parent")))
    return dict(chats=sorted(convs,key=lambda x:x["at"],reverse=True),
                chars=mini(db["custom_characters"]),personas=mini(db["personas"],("id","name","is_default")),
                rules=mini(db["rulebooks"]),lore=mini(db["lorebooks"]))


def present(db,c):
    s=c["studio"]
    w=s["live"]
    char,user=identity(db,c)
    defs=[]
    for rid in w["books"]:
        book=find(db["rulebooks"],rid)
        if book: defs.append(dict(id=rid,name=book["name"],meters=[{k:m.get(k) for k in
                    ("id","label","type","unit","min","max","visible","items")} for m in book["meters"]]))
    msgs=[{k:m[k] for k in ("id","content","role","createdAt","scene_at","speaker","image_url","voice","witnesses") if k in m}
          for m in app.build_linear_history(c["messages"])]
    visible={k:v for k,v in s.items() if k not in ("points","tick")}
    return dict(id=c["conversation_id"],char=char["id"],name=char["name"],user=user.get("name") or "Sen",
                title=c.get("label") or char["name"],messages=msgs,studio=visible,
                weather=sim.weather(w),books=defs,point_ids=list(s["points"]),
                states={m["id"]:memory_state(w,m) for m in w["facts"]})


def dispatch(b):
    check(isinstance(b,dict))
    op=b.get("op")
    live=app.LOCAL_STORE
    if op=="upload":
        return {"path":upload(b)}
    with app.STORE_LOCK:
        if op=="list": return listing(live)
        if op=="new":
            ch=get(live["custom_characters"],b.get("char"))
            if b.get("user"): get(live["personas"],b["user"])
            label=text(b.get("label"),100)
            c=app.create_new_conversation(ch["id"],b.get("user") or "",persist=False)
            c["started_new"]=True
            if label: c["label"]=label
            b["id"]=c["conversation_id"]
            original=c
        else:
            original=conv_by_id(live,b.get("id"))
        if op=="load" and original.get("studio"):
            return copy.deepcopy(present(live,original))
        db=copy.deepcopy(live)
        baseline=set(live["conversations"])
        if op=="new": db["conversations"][b["id"]]=original
        c=conv_by_id(db,original["conversation_id"])
        had=bool(c.get("studio"))
        s=setup(db,c)
        if not had: capture(c)
        if op=="load": return present(db,c)
        rev=s["rev"]
        if op not in ("new","load"):
            check(b.get("rev")==rev,"Sohbet başka bir sekmede değişti. Yenile ve tekrar dene.")
        if op=="send":
            check(b.get("mode","chat") in ("chat","action","continue"))
            if b.get("voice"):
                check(re.fullmatch(r"_local/uploads/[0-9a-f]{32}\.webm",b["voice"]))
        elif op in ("fork","rewind"):
            c=branch(db,c,b.get("key"),text(b.get("label"),100),op=="rewind")
        elif op=="publish_lore":
            entries=copy.deepcopy(visible_lore(s["live"]))
            check(entries,"Bu karakterin görünür hikâye notu yok.")
            lid=str(uuid.uuid4())
            for item in entries:
                item.pop("known",None);item.pop("source_id",None)
            db["lorebooks"].append(app.normalize_lorebook({"id":lid,"name":text(b.get("name"),90,True),"entries":entries}))
        elif op not in ("load","new"):
            if not adjust(db,c,b): return {"unchanged":True}
        token=copy.deepcopy(original)
        if op=="send":
            phone_before=copy.deepcopy(db.get("conversation_phone",{}).get(c["conversation_id"],{}))
            bank_before=phone_before.get("bank")
    if op=="send":
        turn(db,c,b)
    with app.STORE_LOCK:
        check(op=="new" or conv_by_id(live,b["id"])==token,"Sohbet bu sırada değişti. Güncel kaydı açıp tekrar dene.")
        c["studio"]["rev"]=max(rev,c["studio"]["rev"])+1
        if op not in ("load","tick","read"):
            c["updatedAt"]=max(c.get("updatedAt") or 0,now())
        if op=="send":
            db.setdefault("latest_conv_by_char",{})[c["character_id"]]=c["conversation_id"]
        sync(db,c)
        # Merge just the affected conversations. Another chat may have changed during inference.
        ids={c["conversation_id"]}
        newkeys=set(db["conversations"])-set(live["conversations"])
        if op=="rewind": ids.update(k for k in newkeys if k not in baseline)
        proposed=app.snapshot_local_store()
        for key,row in db["conversations"].items():
            if row["conversation_id"] in ids: proposed["conversations"][key]=row
        for bucket in ("conversation_memories","conversation_summaries","conversation_memory_meta","conversation_rulebooks"):
            for cid in ids:
                if cid in db.get(bucket,{}):
                    proposed.setdefault(bucket,{})[cid]=db[bucket][cid]
        for cid in ids:
            key="conversation:"+cid
            if key in db.get("lorebook_attachments",{}):
                proposed.setdefault("lorebook_attachments",{})[key]=db["lorebook_attachments"][key]
        if op in ("send","fork","rewind"):
            for cid in ids:
                if cid in db.get("conversation_psych",{}):
                    proposed.setdefault("conversation_psych",{})[cid]=db["conversation_psych"][cid]
        if op in ("send","fork","rewind","new"):
            proposed.setdefault("latest_conv_by_char",{})[c["character_id"]]=c["conversation_id"]
        if op=="publish_lore": proposed["lorebooks"].append(db["lorebooks"][-1])
        if op=="send":
            cid=c["conversation_id"]
            current=proposed.get("conversation_phone",{}).get(cid,{})
            check(current.get("bank")==bank_before,"Hesap hareketleri değişti. Yeniden dene.")
            check(all(current.get(k)==phone_before.get(k) for k in ("dating","threads","calls","onlyfans")),
                  "Telefon bilgileri değişti. Yeniden dene.")
            if current.get("onlyfans") and c["messages"][-1].get("role")=="bot":
                at=c["studio"]["live"]["at"]
                onlyfans.advance(current, dict(date=at[:10],time=at[11:16]), c["messages"][-1]["id"])
            portfolio=db.get("conversation_phone",{}).get(cid)
            if portfolio and portfolio.get("bank",{}).get("market_turn")==c["messages"][-1]["id"]:
                phone_os.get_or_init_phone(proposed,cid)["bank"]=portfolio["bank"]
        app.write_store_snapshot(proposed)
        if op=="send" and cid in proposed.get("conversation_phone",{}):
            live.setdefault("conversation_phone",{})[cid]=proposed["conversation_phone"][cid]
        for k in ("conversations","conversation_memories","conversation_summaries","conversation_memory_meta",
                  "conversation_rulebooks","conversation_psych","lorebook_attachments","latest_conv_by_char"):
            if k in proposed:
                values=proposed[k]
                if k=="conversations": values={key:r for key,r in values.items() if r.get("conversation_id") in ids}
                elif k=="latest_conv_by_char": values={key:v for key,v in values.items() if key==c["character_id"]}
                elif k=="lorebook_attachments": values={key:v for key,v in values.items() if key.startswith("conversation:") and key[13:] in ids}
                else: values={key:v for key,v in values.items() if key in ids}
                live.setdefault(k,{}).update(values)
        if op=="publish_lore": live["lorebooks"].append(db["lorebooks"][-1])
        result=copy.deepcopy(present(live,c))
    app.CLOUD_SYNC.schedule_sync()
    return result
