"""Meirchat | Deterministic scene simulation. Time advances in fictional minutes."""
from datetime import datetime, timedelta
import hashlib
import math
import re
import uuid

TRAITS = {"trust": "Güven", "love": "Sevgi", "anger": "Öfke", "jealousy": "Kıskançlık", "bond": "Bağlılık"}
NEEDS = {"food": "Tokluk", "water": "Su", "energy": "Enerji", "rest": "Dinlenme", "clean": "Temizlik"}
ACTIONS = {"talk": ("Konuşma", 2), "eat": ("Yemek", 25), "drink": ("Su içme", 2),
           "sleep": ("Uyku", 480), "shower": ("Duş", 15), "work": ("Çalışma", 60),
           "travel": ("Yolculuk", 30), "sport": ("Spor", 45), "wait": ("Bekleme", 30)}
CLIMATE = {"istanbul": (15, 10), "ankara": (12, 13), "izmir": (18, 10), "antalya": (20, 10),
           "sivas": (9, 14), "miami": (25, 4), "londra": (11, 7), "paris": (13, 8),
           "moskova": (6, 15), "tokyo": (16, 11), "berlin": (10, 10), "dubai": (29, 8),
           "sidney": (18, -5), "sydney": (18, -5), "new york": (13, 12), "monako": (17, 8)}
RULE_OPS = {"gt": lambda x,y:x>y, "gte": lambda x,y:x>=y, "eq": lambda x,y:x==y,
            "lte":lambda x,y:x<=y, "lt":lambda x,y:x<y}
SIGNALS = {
    "care": (r"teşekkür|tesekkur|sağ ol|sarıl|sarıld|yardım et|yardımcı ol|yanındayım|seni sev", (3,4,-3,-1,2)),
    "repair": (r"özür dile|özür diler|affet|barışt|hatalıyım", (2,1,-7,0,2)),
    "hurt": (r"yalan söyle|hakaret et|bağırd|aldatt|ihanet et|nefret ediyor", (-8,-4,10,2,-4)),
    "envy": (r"başkasıyla flört|kıskan|eski sevgilimle", (-2,0,2,6,0)),
    "promise": (r"söz ver|söz verd|sözünü tut|sözümü tut", (4,0,-1,0,4))}
REACTIONS = {"care":"Yaptığını unutmadım. Akşam biraz konuşalım mı?",
             "repair":"Az önce söylediklerini düşündüm. Bunu yüz yüze konuşsak?",
             "hurt":"O konuşma aklımdan çıkmıyor. Biraz zamana ihtiyacım var.",
             "envy":"Bugün olanları konuşmadan uyumak istemiyorum.",
             "promise":"Sözümüzü unutmadın, değil mi?"}


class Problem(ValueError):
    pass


def check(ok, text="Geçersiz işlem."):
    if not ok:
        raise Problem(text)


def ident():
    return uuid.uuid4().hex


def text(v, n=120, required=False):
    v=str(v or "").strip()
    check(len(v)<=n, f"En çok {n} karakter kullan.")
    if required:
        check(v, "Zorunlu alanı doldur.")
    return v


def num(v, lo=-1e12, hi=1e12):
    try:
        x = float(v)
    except (ValueError,TypeError,OverflowError):
        raise Problem("Sayısal bir değer gir.")
    check(math.isfinite(x) and lo<=x<=hi, f"Değer {lo:g} ile {hi:g} arasında olmalı.")
    return round(x,2)


def clamp(v):
    return max(0,min(100,round(v,3)))


def fold(v):
    return str(v).replace("İ","i").lower().translate(str.maketrans("ğıüşöç","giusoc"))


def dt(stamp):
    try:
        d=datetime.fromisoformat(str(stamp)[:16])
        check(1 < d.year < 9999, "Tarih aralık dışında.")
        return d.replace(second=0,microsecond=0)
    except (TypeError, ValueError):
        raise Problem("Geçerli bir tarih ve saat seç.")


def iso(d):
    return d.isoformat(timespec="minutes")


def weather(w):
    if w.get("phone_weather"):
        return w["phone_weather"]
    d=dt(w["at"])
    city=fold(w["city"])
    mean,span=next((v for k,v in CLIMATE.items() if k in city), (16,10))
    seed=hashlib.sha256((city+str(d.date())).encode()).digest()
    temp=round(mean-span*math.cos((d.timetuple().tm_yday-18)*math.tau/365.25)
               +3*math.cos((d.hour-15)*math.tau/24)+(seed[0]%7)-3)
    wet=seed[1]%100 < (45 if "miami" in city and 5<=d.month<=10 else 26)
    sky=("Kar" if temp<=1 else "Yağmurlu") if wet else ["Açık","Parçalı bulutlu","Bulutlu"][seed[2]%3]
    return f"{temp} °C · {sky}"


def person(name, role="Arkadaş", location="Ev", goal="Akşam görüşmek"):
    return dict(id=ident(),name=name,role=role,location=location,home=location,work="İş yeri",
                goal=goal,begin=9,end=17,traits=dict(zip(TRAITS,(50,25,0,0,25))),
                private="",thought="Bugün nasıl geçecek acaba?",mood="Temkinli",habit="Dengeli",
                contacts=0,inbox=True,last_ping="",active=True,plan=goal)


def new(name,at,city="İstanbul",loc="Ev",balance=0,currency="₺",debt=0):
    hero=person(name, "Ana karakter", loc, "Birlikte vakit geçirmek")
    return {"live":dict(at=iso(dt(at)),city=city,location=loc,needs={k:90 for k in NEEDS},
                        balance=balance,debt=debt,salary=0,bills=0,payday=1,currency=currency,
                        people=[hero],speaker=hero["id"],links=[],rules=[],meters=[],books={},
                        lore=[],auto_lore=True,delay=[],auto=False,elapsed=0,rumors=[],consequences=[]),
            "events":[],"phone":[],"photos":[],"bookmarks":[],"points":{},"rev":0}


def event(s,reason,kind="world",label="",old=None,new=None,**kw):
    w=s["live"]
    if old is not None and old==new:
        return
    s["events"].append(dict(at=w["at"],reason=str(reason)[:300],kind=kind,label=label,old=old,new=new,**kw))


def change(s,box,k,value,label,reason,kind="world",**kw):
    old=box.get(k)
    if old!=value:
        box[k]=value
        event(s,reason,kind,label,old,value,**kw)


def npc(w,pid=None):
    p=next((p for p in w["people"] if p["id"]==(pid or w["speaker"])),None)
    check(p, "Karakter bulunamadı.")
    return p


def post(s,p,msg,side="in",voice=""):
    s["phone"].append(dict(id=ident(),at=s["live"]["at"],who=p["id"],side=side,
                            body=msg,voice=voice,seen=side!="in"))


def routine(s,p,now):
    if not p["active"]:
        return
    day=now.weekday()<5
    working=day and p["begin"]<=now.hour<p["end"]
    goal_time=18<=now.hour<21 and bool(p["goal"])
    loc=p["work"] if working else (p.get("outing") or "Kafe") if goal_time else p["home"]
    plan="Çalışıyor" if working else p["goal"] if goal_time else ("Uyuyor" if now.hour<7 or now.hour>=23 else "Evde dinleniyor")
    change(s,p,"location",loc,p["name"],plan,"npc")
    p["plan"]=plan
    if p["inbox"] and now.hour==18 and p["last_ping"]!=str(now.date()):
        p["last_ping"]=str(now.date())
        msgs=[f"Bugün planım şuydu — {p['goal']}. Senin günün nasıl geçti?",
              f"{loc} tarafındayım. Vaktin olursa buluşalım mı?",
              "Bir süredir aklımdasın. Bu akşam müsait misin?"]
        if p["traits"]["anger"]>=45:
            msgs=["Biraz sakinleştim ama hâlâ kırgınım. Konuşmamız lazım."]
        post(s,p,msgs[(now.toordinal()+p["contacts"])%len(msgs)])


def personality(p):
    t=p["traits"]
    p["habit"]=("Mesafeli" if t["trust"]<30 else "Koruyucu" if t["bond"]>=60 else
                "Açık sözlü" if t["trust"]>=65 else "Dengeli")
    p["mood"]="Kırgın" if t["anger"]>=30 else "Kuşkulu" if t["jealousy"]>=30 else "Yakın" if t["love"]>=40 else "Temkinli"


def relate(s,p,signal):
    w=s["live"]
    check(signal in SIGNALS)
    for key,delta in zip(TRAITS,SIGNALS[signal][1]):
        change(s,p["traits"],key,clamp(p["traits"][key]+delta),p["name"]+" · "+TRAITS[key],
               {"care":"Yakınlık","repair":"Özür","hurt":"Kırgınlık","envy":"Kıskançlık","promise":"Verilen söz"}[signal],"social")
    p["contacts"]+=1
    old=p["habit"]
    personality(p)
    p["thought"]={"hurt":"Bir dahaki sefere daha dikkatli olmalıyım.","envy":"Benden uzaklaşıyor mu?",
        "care":"Bana verdiği değeri hissediyorum.","repair":"Tekrar güvenebilir miyim?",
        "promise":"Bu sözü tutacak mı, bekleyip göreceğim."}[signal]
    if old!=p["habit"]:
        event(s,"İlişki geçmişi","social",p["name"],old,p["habit"])
    if p["inbox"]:
        w["delay"]=[q for q in w["delay"] if not(q.get("signal") and q["who"]==p["id"])]
        w["delay"].append(dict(at=iso(dt(w["at"])+timedelta(minutes=45)),who=p["id"],
                               body=REACTIONS[signal],signal=signal))
    if signal in ("hurt","promise","repair"):
        w["consequences"].append({"at":w["at"],"who":p["id"],"text":p["thought"]})
        if signal=="hurt":
            for link in w["links"]:
                if p["id"] in (link["a"],link["b"]) and link.get("share"):
                    target=npc(w,link["b"] if p["id"]==link["a"] else link["a"])
                    w["delay"].append(dict(at=iso(dt(w["at"])+timedelta(hours=3)),who=target["id"],
                        rumor=True,body=f"{p['name']} ile aranızın gerildiğini duydum. İyi misin?"))


def money(s,mode,amount,reason):
    amount=num(amount,0)
    w=s["live"]
    check(mode in ("spend","income","loan","pay"))
    if mode=="pay":
        check(amount<=min(w["balance"],w["debt"]),"Ödeme tutarı borcu veya bakiyeyi aşıyor.")
    b=w["balance"] + (amount if mode in ("loan","income") else -amount)
    debt=w["debt"]+max(-b,0)+(amount if mode=="loan" else -amount if mode=="pay" else 0)
    change(s,w,"balance",max(0,round(b,2)),"Bakiye",reason,"money")
    change(s,w,"debt",round(debt,2),"Borç",reason,"money")


def infer_action(raw):
    t=fold(raw)
    if re.search(r"\b(yapmad|uyumad|gitmed|icmed|yemek yemed)\w*\b",t):
        return "talk",2
    actions=[("sleep",r"uyudum|uykuya dal|uyuyorum|uyurum|uyudu\b"),
             ("shower",r"dus al|dus ald|yikandim"),("sport",r"spor yap|kosuya cik|yuzdum"),
             ("work",r"calistim|calisiyorum"),("drink",r"su ic|suyu ic"),
             ("eat",r"yemek ye|yemegi ye|kahvalti yap|yemek yedi|doydum"),
             ("travel",r"yola cik|gittim|vardim|otobuse bin|eve don|arabayla gi")]
    action=next((a for a,pattern in actions if re.search(pattern,t)),"talk")
    times=re.findall(r"\b(\d{1,4})\s*(dakika|dk|saat|gun)\b",t)
    mins=sum(int(x)*{"dk":1,"dakika":1,"saat":60,"gun":1440}[u] for x,u in times)
    return action, min(43200,mins or ACTIONS[action][1])


def advance(s,minutes,action="wait",to="",reason=""):
    w=s["live"]
    start=dt(w["at"])
    minutes=int(num(minutes,0,43200))
    check(action in ACTIONS)
    reason=reason or ACTIONS[action][0]
    target=start+timedelta(minutes=minutes)
    # Process all hourly boundaries, even during a long skip.
    cur=start.replace(minute=0)+timedelta(hours=1)
    while cur<=target:
        w["at"]=iso(cur)
        if cur.hour==0 and cur.day==w["payday"]:
            money(s,"income",w["salary"],"Aylık maaş")
            money(s,"spend",w["bills"],"Aylık faturalar")
        for p in w["people"]:
            if cur.hour in {0,7,p["begin"],p["end"],18,21,23}:
                routine(s,p,cur)
        cur+=timedelta(hours=1)
    w["at"]=iso(target)
    w["elapsed"]+=minutes
    for q in list(w["delay"]):
        if dt(q["at"])<=target:
            p=npc(w,q["who"])
            if q.get("rumor"):
                w["rumors"].append(dict(who=p["id"],body=q["body"]))
                change(s,p["traits"],"trust",clamp(p["traits"]["trust"]-1),p["name"]+" · Güven","Duyum","social")
            if p["inbox"]:
                post(s,p,q["body"])
                s["phone"][-1]["at"]=q["at"]
            w["delay"].remove(q)
    s["phone"].sort(key=lambda m:m["at"])
    h=minutes/60
    rates={"food":-4,"water":-5,"energy":-3,"clean":-2,"rest":-4}
    if action=="sleep":
        rates.update(energy=10,rest=13,food=-2,water=-3)
    if action in ("sport","work"):
        rates.update(energy=-10,clean=-8,water=-9)
    for k,rate in rates.items():
        value=w["needs"][k]+h*rate
        if k=="food" and action=="eat": value+=45
        if k=="water" and action=="drink": value+=40
        if k=="clean" and action=="shower": value=100
        change(s,w["needs"],k,clamp(value),NEEDS[k],reason,"need")
    if to:
        change(s,w,"location",text(to,80),"Konum",reason,"location")
    event(s,reason,"time","Zaman",iso(start),w["at"])


def exchange(s,p,body):
    w=s["live"]
    post(s,p,text(body,2000,True),"out")
    msg=fold(body)
    answer=(f"Şu an {p['location']} tarafındayım." if "nerede" in msg else
        "Yarın konuşalım mı? Biraz kırgınım." if p["traits"]["anger"]>=30 else
        f"{p['goal']} istiyorum. Sonra seni arayabilir miyim?" if "plan" in msg else
        "Tabii, saat kaçta buluşalım?" if "bulus" in msg or "gorus" in msg else
        f"Mesajını gördüm. {p['plan']}. Birazdan konuşabiliriz.")
    w["delay"].append({"who":p["id"],"body":answer,"at":iso(dt(w["at"])+timedelta(minutes=3))})


def metric_map(w):
    return {m["id"]:m for m in w["meters"]}


def run_rules(s):
    """A rising edge fires once. Chained rules run to a fixed point with bounded cycles."""
    w=s["live"]
    meters=metric_map(w)
    fired=set()
    def val(k):
        if k in NEEDS: return w["needs"][k]
        if k in ("balance","debt"): return w[k]
        if k in TRAITS: return npc(w)["traits"][k]
        return meters[k]["value"]
    for _ in range(len(w["rules"])+1):
        changed=False
        for r in w["rules"]:
            if not r.get("enabled",True) or r["id"] in fired:
                continue
            yes=RULE_OPS[r["op"]](val(r["source"]),r["threshold"])
            if not yes:
                r["latched"]=False
                continue
            if r.get("latched"): continue
            r["latched"]=True
            fired.add(r["id"])
            changed=True
            m=meters[r["target"]]
            value=max(m["min"],min(m["max"],m["value"]+r["delta"]))
            change(s,m,"value",round(value,2),m["label"],r["name"],"meter",hidden=m["hidden"])
            if r.get("effect"):
                w["consequences"].append({"at":w["at"],"text":r["effect"]})
                event(s,r["effect"],"rule",r["name"],hidden=m["hidden"])
        if not changed: break
    return fired


def evaluate_action(s,raw,minutes=None,action=None,to=""):
    w=s["live"]
    p=npc(w)
    inferred,delta=infer_action(raw)
    action=action or inferred
    if minutes is None:
        phrase=fold(raw)
        explicit=re.search(r"\bsaat\s+([01]?\d|2[0-3])[:.]([0-5]\d)\s*(?:oldu|olur|a geld|e geld)",phrase)
        when=re.search(r"\b(ertesi gun|ertesi sabah|sabah oldu|sabah olur|aksam oldu|aksam olur|gece oldu|gece olur)\b",phrase)
        if explicit or when:
            current=dt(w["at"])
            target=(int(explicit[1])*60+int(explicit[2]) if explicit else
                    (19 if when[1].startswith("aksam") else 23 if when[1].startswith("gece") else 7)*60)
            delta=target-current.hour*60-current.minute
            if delta<0 or (when and when[1].startswith("ertesi")): delta+=1440
    if not to and action=="travel":
        m=re.search(r"\b(eve|okula|ofise|markete|kafeye|sahile|işe|parka)\b",raw,re.I)
        if m: to={"eve":"Ev","okula":"Okul","ofise":"Ofis","markete":"Market","kafeye":"Kafe","sahile":"Sahil","işe":"İş yeri","parka":"Park"}.get(m.group().lower(),"")
    advance(s,delta if minutes is None else minutes,action,to)
    for signal,(pattern,_) in SIGNALS.items():
        if re.search(pattern,raw,re.I) and not re.search(r"etmedim|söylemedim|vermedim|yapmadım",raw,re.I):
            relate(s,p,signal)
            break
    match=re.search(r"(\d+(?:[.,]\d{1,2})?)\s*(?:₺|tl|lira|dolar|euro|€|\$)\s*(ödedim|harcadım|kazandım|aldım|borç aldım)",raw,re.I)
    if match:
        money(s,{"borç aldım":"loan","kazandım":"income","aldım":"income"}.get(match[2].lower(),"spend"),
              match[1].replace(",","."),match[0])
    run_rules(s)
