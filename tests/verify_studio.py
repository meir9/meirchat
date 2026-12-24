"""Offline HTTP, simulation, rollback, model boundary and transfer checks."""
import base64
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_chat_transfer as fixtures
import chat_transfer as tr
import world
import studio

ENDPOINT = "/__local_studio"


class Studio(unittest.TestCase):
    setUpClass = classmethod(fixtures.LocalHTTP.setUpClass.__func__)
    request = fixtures.LocalHTTP.request

    def setUp(self):
        fixtures.LocalHTTP.setUp(self)
        self.store = self.app.LOCAL_STORE
        self.store["rulebooks"] = [
            {"id": "rb", "name": "Takvim", "meters": [
                {"id":"time","type":"clock","start":"2026-05-31T17:50","label":"Saat"},
                {"id":"para","type":"number","default":100,"label":"Bakiye"}]},
            {"id":"rb2","name":"Şehir","meters":[
                {"id":"puan","label":"Puan","type":"bar","min":0,"max":100,"default":22}]}]
        self.store["lorebooks"][0]["name"]="Mahalle"
        self.store["conversations"][fixtures.CHAR]["messages"][0]["createdAt"]=1
        self.store["conversations"][fixtures.CHAR]["messages"][1]["createdAt"]=2
        self.app.write_store_snapshot(self.store)
        self.before=self.app.snapshot_local_store()
        self.load(fixtures.CID)

    def post(self,d,code=200,**headers):
        return self.request(ENDPOINT,d,code,**{"Content-Type":"application/json",**headers})

    def load(self,cid):
        self.r=self.post({"op":"load","id":cid})
        self.scene=self.r["studio"]
        self.w=self.scene["live"]

    def do(self,op,code=200,**kwargs):
        r=self.post(dict(op=op,id=self.r["id"],rev=self.scene["rev"],**kwargs),code)
        if code==200 and "studio" in r:
            self.r=r
            self.scene=r["studio"]
            self.w=self.scene["live"]
        return r

    def settings(self,auto=False):
        self.do("settings",city="İzmir",location="Ev",currency="₺",salary=4000,
            bills=500,payday=1,balance=100,debt=0,auto=auto,auto_lore=True)

    def test_tinder_stays_private_across_studio_sync(self):
        cid = fixtures.CID
        self.request("/__local_phone/dating/choose", dict(conv_id=cid, id="0", action="like"))
        self.load(cid)
        with patch.object(self.app.LMS_BRIDGE, "generate_chat_reply", return_value={
                "ok": True, "content": "Biraz bekledim."}) as generate:
            self.do("send", message="Telefonumu kontrol ediyorum.")
        self.assertIn("Aylin Erden", generate.call_args.kwargs["phone_context"])
        self.assertFalse(any(m.get("phone_private") for m in self.w["facts"]))
        private = [m for m in self.app.LOCAL_STORE["conversation_memories"][cid] if m.get("phone_private")]
        self.assertEqual([m["known_by"] for m in private], [["Deniz", "Aylin Erden"]])

    def test_creator_studio_turn(self):
        cid = fixtures.CID
        state = self.request(f"/__local_phone/state?conv_id={cid}")
        self.request("/__local_phone/onlyfans/action", dict(conv_id=cid, rev=0, action="publish",
                     currency=state["bank"]["currency"], text="Gece yazısı"))
        with patch.object(self.app.LMS_BRIDGE, "generate_chat_reply", return_value={
                "ok":True, "content":"Balkona çıktım."}) as generate:
            self.do("send", message="Telefonu kontrol ettim.")
        self.assertIn("Gece yazısı", generate.call_args.kwargs["phone_context"])
        self.assertEqual(self.app.LOCAL_STORE["conversation_phone"][cid]["onlyfans"]["turns"], 1)

    def test_phone_edits_reach_studio_turn(self):
        self.settings()
        cid = fixtures.CID
        self.request(f"/__local_lms/v2/world/{cid}", dict(date="2026-12-14", time="10:00",
                     location="Kütüphane", weather="Sisli", manual_weather=True))
        self.request("/__local_phone/bank/open", dict(conv_id=cid, label="Fonum", kind="fund"))
        bank = self.request(f"/__local_phone/state?conv_id={cid}")["bank"]
        self.request("/__local_phone/bank/internal-transfer", dict(conv_id=cid,
                     from_meter_id="para", to_meter_id=bank["accounts"][-1]["meter_id"], amount=50))
        self.load(cid)
        self.assertEqual(self.w["balance"], 50)
        with patch.object(self.app.LMS_BRIDGE, "generate_chat_reply", return_value={
                "ok": True, "content": "Geliyorum."}) as generate, patch("phone_os.random.uniform", return_value=1):
            self.do("send", message="Kütüphanedeyim.")
        self.assertIn("Sisli", generate.call_args.kwargs["scene_context"])
        self.assertIn("Fonum", generate.call_args.kwargs["phone_context"])
        self.assertAlmostEqual(self.request(f"/__local_phone/state?conv_id={cid}")["bank"]["accounts"][-1]["balance"], 50.1)

    def test_chrome_and_private_endpoint(self):
        self.assertEqual(self.before,self.store)
        self.assertEqual(json.loads((self.base/"local_data.json").read_text()),self.before)
        self.assertIn(b'mx-app',self.request("/studio"))
        self.assertIn(b'function startStudio()',self.request("/meirchat/lmstudio-ui.js?v=44"))
        self.assertIn(b'#mx-print',self.request("/meirchat/lmstudio-ui.css?v=43"))
        self.post({"op":"list"},403,Origin="https://other.invalid")
        with patch.object(self.app,"AUTH_PASSWORD","local-fixture"):
            self.post({"op":"list"},401)
        listing=self.post({"op":"list"})
        self.assertEqual(len(listing["chats"]),2)
        self.assertNotIn("api_key",json.dumps(listing))
        self.do("new",char=fixtures.CHAR,user="persona",label="Yeni")
        self.assertEqual(self.r["title"],"Yeni")
        self.assertEqual(len(self.r["messages"]),1)
        self.assertEqual(len(self.post({"op":"list"})["chats"]),3)

    def test_memory_witness_and_model(self):
        first=self.w["speaker"]
        self.do("memory",content="Göz rengi = mavi",pinned=True,known=[first])
        self.do("memory",content="Ayrıntı",weight=1)
        tiny=self.w["facts"][-1]["id"]
        self.do("lore",content="Gizli oda",known=[first])
        self.do("lore",400,content="Gizli",known=[])
        with patch.object(self.app.LMS_BRIDGE,"generate_chat_reply",return_value={"ok":True,
                  "content":"Göz rengi: yeşil.","new_memories":[{"text":"Yeni anı"}]}) as gen:
            self.do("send",message="Gizli toplantı için söz verdim.")
            self.assertEqual(self.r["messages"][-1]["content"],"Göz rengi: mavi.")
            self.assertTrue(any(x["kind"]=="check" for x in self.scene["events"]))
            self.assertIn("Gizli toplantı",[x["content"][:14] for x in self.w["lore"]])
            self.assertEqual(gen.call_args.kwargs["rulebook_snapshot"]["clock"]["at"],self.w["at"])
            self.assertIn("Yeni anı",[x["content"] for x in self.w["facts"]])
            self.do("person",name="Ege",begin=9,end=16,active=True,inbox=True)
            self.do("switch",key=self.w["people"][-1]["id"])
            self.do("send",message="Nasılsın?")
            last=gen.call_args.kwargs
            self.assertEqual(last["memories"],[])
            self.assertEqual(last["history_messages"],[])
            self.assertEqual(last["rolling_summary"],"")
            for word in ["mavi","Gizli oda","Gizli toplantı","Yeni anı"]:
                self.assertNotIn(word,str(last))
        self.do("switch",key=first)
        self.do("advance",minutes=4320)
        self.assertEqual(self.r["states"][tiny],"faded")
        self.do("pin",key=tiny)
        self.assertEqual(self.r["states"][tiny],"fixed")
        self.do("publish_lore",name="Deneme")
        self.assertGreater(len(self.store["lorebooks"][-1]["entries"]),0)
        self.assertNotIn("known",self.store["lorebooks"][-1]["entries"][0])

    def test_location_is_not_replaced_with_city_or_npc_destination(self):
        self.store["rulebooks"].append({"id":"places","name":"Sahne", "meters":[
            {"id":"scene","label":"Konum","type":"select","default":"home","items":[
                {"id":"home","label":"Ev"},{"id":"city","label":"İstanbul"},
                {"id":"out","label":"Dışarı"},{"id":"cafe","label":"Valeria/Restoran"}]}]})
        self.do("books",ids=["places"],primary="places",initialize=True)
        self.do("send",mode="action",message="*Dışarı çıkıldı*")
        self.assertEqual(self.w["location"],"Dışarı")
        self.do("advance",minutes=10)
        self.assertEqual(self.w["books"]["places"]["meters"]["scene"]["selected"],"out")
        with patch.object(self.app.LMS_BRIDGE, "generate_chat_reply", return_value={
                "ok":True,"content":"*Valeria eve gitti.*"}) as gen:
            self.do("send",message="*Valeria'nın restorana gidildi.*")
            self.assertIn("kullanıcının konumu Valeria/Restoran",gen.call_args.kwargs["scene_context"])
            self.assertEqual(self.w["location"],"Valeria/Restoran")
            self.do("send",mode="continue")
            self.assertEqual((self.w["city"],self.w["location"]),("İstanbul","Valeria/Restoran"))
        self.do("book_value",book="places",key="scene",value="home")
        self.assertEqual((self.w["city"],self.w["location"]),("İstanbul","Ev"))

    def test_rules_and_multibook(self):
        self.do("books",ids=["rb","rb2"],primary="rb",lbs=["lb"])
        self.assertEqual(len(self.r["books"]),2)
        self.do("book_value",book="rb2",key="puan",value=53)
        self.do("books",ids=["rb"],frozen=True)
        self.do("advance",minutes=60)
        self.assertNotEqual(self.w["books"]["rb"]["clock"]["at"],self.w["at"])
        self.do("books",ids=["rb","rb2"])
        self.assertEqual(self.w["books"]["rb2"]["meters"]["puan"]["value"],53)
        self.assertEqual(self.w["books"]["rb"]["clock"]["at"],self.w["at"])
        for name in ("Sosyal","Gizli"):
            self.do("meter",label=name,min=0,max=100,value=0,hidden=name=="Gizli")
        x,y=[m["id"] for m in self.w["meters"]]
        self.do("rule",name="İkinci",source=x,optest="gte",threshold=10,target=y,delta=9,effect="Yeni kapı açıldı")
        self.do("rule",name="İlk",source="balance",optest="gte",threshold=120,target=x,delta=10)
        self.do("money",amount=20,type="income")
        self.assertEqual(self.w["meters"][1]["value"],9)
        self.assertTrue(any(x.get("hidden") and x["reason"]=="İkinci" for x in self.scene["events"]))
        self.do("sort",order=[y,x])
        self.do("remove",400,type="meters",key=x)
        self.do("send",mode="action",message="Kısa bir eylem.")
        self.assertEqual(self.w["meters"][0]["value"],9)
        self.assertEqual(len(self.w["consequences"]),1)
        self.do("books",ids=[])
        self.assertFalse(self.w["books"])

    def test_clock_money_and_locations(self):
        self.do("clock",at="2026-05-31T23:50")
        self.settings()
        self.do("advance",minutes=15)
        self.assertEqual(self.w["balance"],3600)
        self.do("money",type="spend",amount=3700)
        self.assertEqual((self.w["balance"],self.w["debt"]),(0,100))
        self.do("money",type="loan",amount=120)
        self.do("money",type="pay",amount=100)
        self.assertEqual((self.w["balance"],self.w["debt"]),(20,120))
        self.do("money",400,type="pay",amount=100)
        self.do("send",mode="action",message="8 saat uyudum.")
        self.assertEqual(self.w["at"],"2026-06-01T08:05")
        self.assertEqual(self.w["needs"]["rest"],100)
        self.do("send",mode="action",message="Bir saat sonra parka gittim, 5 TL harcadım.")
        self.assertEqual((self.w["balance"],self.w["location"]),(15,"Park"))
        self.do("advance",minutes=60,action="sport")
        self.assertLess(self.w["needs"]["clean"],90)
        self.assertEqual(self.w["people"][0]["location"],"İş yeri")
        self.do("advance",minutes=15,action="shower")
        self.assertEqual(self.w["needs"]["clean"],100)
        self.assertIn("°C",self.r["weather"])
        self.assertEqual(self.r["weather"],world.weather(self.w))
        self.assertEqual(self.w["books"]["rb"]["meters"]["para"]["value"],15)
        self.do("clock",400,at="2026-01-02T00:00")

    def test_phone_and_rumors(self):
        first=self.w["speaker"]
        self.do("person",name="Ela",begin=8,end=16,active=True,inbox=True,home="Yurt")
        other=self.w["people"][-1]["id"]
        self.do("link",a=first,b=other,label="Kardeş",share=True)
        self.assertIn("↔ Ela · Kardeş",studio.context(self.w,self.scene)[0])
        self.do("relate",key=first,signal="hurt")
        self.assertEqual(self.w["people"][0]["traits"]["trust"],42)
        self.do("advance",minutes=195)
        self.assertEqual(self.w["rumors"][0]["who"],other)
        self.assertTrue(any(not m["seen"] for m in self.scene["phone"]))
        self.do("phone",key=other,body="Neredesin?")
        self.do("advance",minutes=3)
        self.assertIn("Yurt",self.scene["phone"][-1]["body"])
        self.do("read",key=other)
        self.assertTrue(all(m["seen"] for m in self.scene["phone"] if m["who"]==other))
        for i in range(3): self.do("relate",key=first,signal="hurt")
        self.assertEqual(self.w["people"][0]["habit"],"Mesafeli")
        self.assertGreater(len(self.w["consequences"]),0)
        self.settings(auto=True)
        with patch("studio.time.time",return_value=studio.conv_by_id(self.store,self.r["id"])["studio"]["tick"]+61):
            mins=self.w["elapsed"]
            self.do("tick")
            self.assertEqual(self.w["elapsed"],mins+1)
            self.assertTrue(self.do("tick")["unchanged"])

    def test_branch_and_rewind(self):
        self.do("send",mode="action",message="İlk kayıt")
        cut=self.r["messages"][-1]["id"]
        self.do("bookmark",key=cut)
        stamp=self.w["at"]
        self.do("send",mode="action",message="İkinci kayıt")
        self.do("memory",content="Gelecek")
        self.do("advance",minutes=1050)
        self.do("fork",key=cut,label="Farklı yol")
        self.assertEqual(self.w["at"],stamp)
        self.assertEqual(self.scene["bookmarks"],[self.r["messages"][-1]["id"]])
        self.assertNotIn(cut,self.r["point_ids"])
        self.assertNotIn("Gelecek",str(self.r))
        self.load(fixtures.CID)
        self.assertIn("Gelecek",str(self.r))
        rev=self.scene["rev"]
        self.do("rewind",key=cut)
        self.assertGreater(self.scene["rev"],rev)
        self.assertNotIn("Gelecek",str(self.r))
        self.assertEqual(self.w["at"],stamp)
        self.assertEqual(len(self.post({"op":"list"})["chats"]),4)
        self.do("rewind",key="msg-1")
        self.assertFalse(self.w["summary"])
        self.assertFalse(self.w["facts"])

    def test_transaction(self):
        with patch.object(self.app.LMS_BRIDGE,"generate_chat_reply",return_value={"ok":False,"error":"Fixture"}):
            self.do("send",400,message="8 saat uyudum.")
        self.assertEqual(self.store,self.before)
        self.do("advance",minutes=60)
        self.post({"op":"advance","id":fixtures.CID,"minutes":20,"rev":0},400)
        previous=self.app.snapshot_local_store()
        with patch.object(self.app,"write_store_snapshot",side_effect=OSError()):
            self.do("advance",500,minutes=20)
        self.assertEqual(previous,self.store)
        self.assertEqual(json.loads((self.base/"local_data.json").read_text()),self.store)

    def test_real_prompt_with_offline_provider(self):
        self.do("books",ids=["rb","rb2"],lbs=["lb"])
        self.do("memory",content="Kod = safir",pinned=True)
        self.do("lore",content="Sahilde bir çay bahçesi var.")
        self.request(f"/__local_lms/v2/psych/{fixtures.CID}",
                     dict(name="Ada",axes={"fatigue":93,"trust":12},active_msg_id="msg-2"))
        bridge=self.app.LMS_BRIDGE
        with patch.object(bridge,"get_active_provider",return_value="colab"), \
             patch.object(bridge.colab,"fetch_models",return_value=[]), \
             patch.object(bridge.colab,"complete_messages",return_value={
                "model":"fixture","ok":True,"content":'Biraz sahilde yürüyelim.\\n<rulebook_update>{"meters":{"para":{"delta":-1}}}</rulebook_update>'}) as provider:
            self.do("send",message="Sahilde 30 dakika yürüdüm.")
            messages=provider.call_args_list[0].kwargs["messages"]
            self.assertIn("SAHNE KAYDI",str(messages))
            for cue in ("Yorgunluk:93","Güven:12","mola ister","önce doğrulama ister"):
                self.assertIn(cue,str(messages))
            self.assertIn("trust",self.store["conversation_psych"][fixtures.CID]["characters"]["Ada"]["manual_axes"])
            self.assertIn("Kod = safir",str(messages))
            self.assertIn("çay bahçesi",str(messages))
            self.assertIn("Şehir",str(messages))
            self.assertIn("18:20",str(messages))
            self.assertEqual(self.w["at"],"2026-05-31T18:20")
            self.assertNotIn("rulebook_update",self.r["messages"][-1]["content"])

    def test_fact_editor_and_classic_chat(self):
        self.do("memory",content="Kod = safir",pinned=True)
        key=self.w["facts"][-1]["id"]
        self.do("memory",content="Kod = elmas",edit=key,pinned=True)
        self.assertEqual(self.w["facts"][-1]["id"],key)
        self.assertNotIn("safir",str(self.w["lore"]))
        note=self.w["lore"][-1]
        self.do("lore",edit=note["id"],content="İpucu",keywords="elmas, kılıf,elmas")
        self.assertEqual(self.w["lore"][-1]["keywords"],["elmas","kılıf"])
        self.do("person",name="Yeliz",begin=9,end=17,inbox=True)
        self.do("switch",key=self.w["people"][-1]["id"])
        with patch.object(self.app.LMS_BRIDGE,"generate_chat_reply",return_value={"ok":True,"content":"Elbette."}) as fake:
            got=self.request("/__local_api/v2/chat",{"character_id":fixtures.CHAR,"conversation_id":self.r["id"],"message":"Selam!"})
            self.assertEqual(got["message"]["content"],"Elbette.")
            self.assertNotIn("elmas",str(fake.call_args.kwargs))
            self.load(fixtures.CID)
            self.assertEqual(self.r["messages"][-1]["speaker"],"Yeliz")
            self.assertIn(self.r["messages"][-1]["id"],self.r["point_ids"])

    def test_book_initial_state_and_day_skip(self):
        self.do("books",ids=[])
        self.do("money",type="spend",amount=15)
        self.assertEqual(self.w["balance"],85)
        self.do("books",ids=["rb"],initialize=True)
        self.assertEqual(self.w["balance"],100)
        self.do("send",mode="action",message="Ertesi sabah gözlerimi açtım.")
        self.assertEqual(self.w["at"],"2026-06-01T07:00")
        self.do("send",mode="action",message="Saat 12:30 oldu.")
        self.assertEqual(self.w["at"],"2026-06-01T12:30")
        self.do("books",400,ids=["rb2"],initialize=True)

    def test_new_chat_atomic(self):
        with patch.object(self.app,"write_store_snapshot",side_effect=OSError()):
            self.do("new",500,char=fixtures.CHAR,label="Deneme")
        self.assertEqual(self.before,self.store)

    def test_media_transfer(self):
        encode=lambda b:base64.b64encode(b).decode()
        self.do("upload",400,kind="voice",data=encode(b"bad"))
        voice=self.do("upload",kind="voice",data=encode(b"\x1aE\xdf\xa3example"))["path"]
        self.do("photo",who=self.w["speaker"],data=encode(fixtures.IMG),caption="Kare")
        self.do("send",mode="action",message="Ses kaydı",voice=voice)
        self.assertEqual(self.r["messages"][-1]["voice"],voice)
        self.assertTrue(self.request(voice.replace("_local","")).startswith(b"\x1aE"))
        archive=json.loads(tr.export_chat(self.store,fixtures.CID,self.base/"uploads"))
        self.assertIn(voice.split("/")[-1],archive["images"])
        self.assertIn(self.scene["photos"][0]["image_url"].split("/")[-1],archive["images"])
        self.do("send",mode="action",message="Daha sonraki mesaj")
        info,additions,files=tr.plan_import(self.store,archive,self.base/"uploads")
        self.assertEqual(info["mode"],"copy")
        out=self.store
        tr.commit(out,self.app.snapshot_local_store(),additions,files,self.app.write_store_snapshot)
        self.assertEqual(len(out["conversations"]),3)
        imported=next(c for c in out["conversations"].values() if c["conversation_id"] not in (fixtures.CID,"conv-private"))
        self.assertEqual(imported["messages"][-1]["voice"],voice)
        self.assertEqual(imported["studio"]["live"]["facts"],out["conversation_memories"][info["id"]])
        self.assertIn(imported["messages"][-1]["id"],imported["studio"]["points"])


if __name__=="__main__":
    unittest.main()

