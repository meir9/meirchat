// Offline rendering and event tests for Studio. All requests, DOM and speech objects are test doubles.
const fs=require("node:fs"), path=require("node:path"), vm=require("node:vm"), assert=require("node:assert/strict");
const src=fs.readFileSync(path.join(__dirname,"../meirchat/lmstudio-ui.js"),"utf8");
const css=fs.readFileSync(path.join(__dirname,"../meirchat/lmstudio-ui.css"),"utf8");
const sample={
  list:{chars:[{id:"c",name:"Ece"}],personas:[],rules:[{id:"rb",name:"Puan"}],lore:[],
    chats:[{id:"a",title:"Örnek",char:"c",at:10000}]},
  scenes:[{id:"a",char:"c",title:"Örnek",user:"Oyuncu",name:"Ece",weather:"25 °C",
    point_ids:["m"],states:{f:"fixed"},
    messages:[{id:"m",role:"bot",createdAt:1000,content:"İzmir <svg> *sabah*",image_url:"_local/uploads/a.png"},
              {id:"n",role:"user",createdAt:9800000000,content:"Akşam",voice:"_local/uploads/a.webm"}],
    books:[{id:"rb",name:"Deneme",meters:[{id:"v",label:"Puan",type:"bar"}]}],
    studio:{rev:1,bookmarks:["m"],phone:[],photos:[],events:[{at:"2026-02-01T10:30",reason:"A",kind:"book",hidden:true,label:"Gizli değişim"}],
    live:{at:"2026-02-01T10:30",city:"İstanbul",location:"Ev",needs:{energy:50,rest:40,clean:90,food:80,water:50},
      currency:"₺",balance:120,debt:50,salary:0,bills:0,payday:1,speaker:"ada",primary:"rb",
      people:["ada","ege"].map(id=>({id,name:id,traits:{love:55,trust:45,anger:5,bond:70,jealousy:30},home:"Ev",goal:"Yürüyüş"})),
      links:[{id:"ln",a:"ada",b:"ege",label:"Arkadaş"}],facts:[{id:"f",known:["ada"],content:"Kalıcı"}],
      meters:[{id:"m1",label:"Enerji puanı",min:0,max:100,value:90},{id:"m2",label:"Gizli puan",hidden:true,min:0,max:200,value:155}],
      books:{rb:{meters:{v:{value:25}}}},lbs:[],rules:[],lore:[]}}}]
};
const elements=new Map(), downloads=[], spoken=[], calls=[];
let context,printed=0,current;
function fake(){
  return {innerHTML:"",scrollTop:0,scrollHeight:40,value:"",style:{},open:false,
    focus(){},showModal(){this.open=true},close(){this.open=false},querySelectorAll(){return []},
    click(){if(this.download) downloads.push(this.download)},addEventListener(k,f){this["on"+k]=f},
    elements:{namedItem:key=>get("field-"+key)}};
}
function get(id){if(!elements.has(id))elements.set(id,fake());return elements.get(id);}
const ctx={
  innerWidth:1440,document:{getElementById:get,addEventListener(){},createElement:fake},
  location:{hash:""},history:{replaceState(){}},setInterval(){},setTimeout(){},clearTimeout(){},navigator:{},URL,Blob,
  window:{print(){printed++},speechSynthesis:{cancel(){},getVoices(){return [{lang:"tr-TR",localService:true}]},speak(u){spoken.push(u)}}},
  SpeechSynthesisUtterance:class{constructor(t){this.text=t}},
  fetch:async(url,opt)=>{
    assert.equal(url,"/__local_studio");
    const body=JSON.parse(opt.body);calls.push(body);
    return {ok:true,json:async()=>body.op==="list"?context.list:current};
  }
};
const end=src.indexOf('  if (document.readyState === "loading")');
const js=src.slice(0,end).replace("    run(load);","    globalThis.ui={load,handle,mount,show,dialogFor,scene,thread,rules,logRows,people,memories,send};");
vm.runInNewContext(js+"startStudio();})();",ctx);
const ui=ctx.ui;
async function main(){
  assert.match(css,/@media print[\s\S]*#mx-print\{display:block!important/);
  for(context of [sample,...(process.argv[2]?[JSON.parse(fs.readFileSync(process.argv[2],"utf8"))]:[])]){
    for(current of context.scenes){
      await ui.load();
      assert.match(get("mx-thread").innerHTML,/mx-bubble/);
      for(const tab of ["world","memory","book","people","log"]){
        await ui.handle("tab",tab);
        assert.match(get("mx-side").innerHTML,/mx-inside/);
      }
      const mid=current.messages[0].id;
      for(const id of ["config","clock","new","money","advance","person","relate","memory","lore-new","lore","publish","connect","meter","rule","hidden","take","fork","rewind","more","rename","album","graph","phone"]){
        get("mx-dialog").innerHTML="";
        await ui.handle(id,["take","fork","rewind"].includes(id)?mid:"");
        assert.ok(get("mx-dialog").innerHTML.includes("mx-modalbody"),id);
        await ui.handle("close");
      }
      for(const [k,records] of [["memory-edit",current.studio.live.facts],["lore-edit",current.studio.live.lore]]){
        if(records.length){
          await ui.handle(k,records[0].id);
          assert.match(get("mx-dialog").innerHTML,/name="content"/);
          get("mx-dialog").close();
        }
      }
      for(const book of current.books){
        for(const m of book.meters.filter(m=>["number","bar","select","text","pips"].includes(m.type))){
          ui.dialogFor("book-edit",JSON.stringify([book.id,m.id]));
          assert.match(get("mx-dialog").innerHTML,/name="value"/);
          get("mx-dialog").close();
        }
      }
      await ui.handle("search");get("mx-q").oninput({target:{value:"__NONEXISTENT__"}});
      assert.equal(get("mx-found").textContent,"0 sonuç");
      await ui.handle("reset");await ui.handle("bookmarks");
      assert.equal(get("mx-found").textContent,current.studio.bookmarks.length+" sonuç");
      await ui.handle("reset");await ui.handle("pdf");assert.match(get("mx-print").innerHTML,/<section>/);
      if(context!==sample)continue;
      assert.doesNotMatch(ui.scene(),/Gizli puan/);
      assert.doesNotMatch(ui.logRows(),/Gizli değişim/);
      assert.match(ui.logRows(true),/Gizli değişim/);
      assert.match(ui.rules(),/draggable="true"/);
      assert.match(get("mx-thread").innerHTML,/&lt;svg&gt;/);
      assert.match(get("mx-thread").innerHTML,/\/uploads\/a.webm/);
      assert.match(get("mx-thread").innerHTML,/\/uploads\/a.png/);
      await ui.handle("search");
      get("mx-q").oninput({target:{value:"izmir"}});assert.equal(get("mx-found").textContent,"1 sonuç");
      get("mx-day").oninput({target:{value:"2030-01-01"}});assert.equal(get("mx-found").textContent,"0 sonuç");
      await ui.handle("reset");await ui.handle("readout",mid);assert.equal(spoken[0].lang,"tr-TR");
      await ui.handle("novel");assert.equal(downloads[0],"Meirchat-roman.txt");
      await assert.rejects(ui.handle("record"),/Mikrofon/);
      await ui.handle("mark",mid);assert.deepEqual(calls.at(-1),{op:"bookmark",key:"m",id:"a",rev:1});
      await ui.handle("up","m2");assert.deepEqual(calls.at(-1).order,["m2","m1"]);
      get("mx-text").value="Bir yürüyüş yaptım.";
      await ui.send("action");
      assert.equal(calls.at(-2).mode,"action");
      assert.equal(calls.at(-2).message,"Bir yürüyüş yaptım.");
      assert.ok(!get("mx-text").disabled);
    }
  }
  console.log("PASS Studio DOM, actions, filters, dialogs, speech and print hooks, scenes:",printed);
}
main().catch(e=>{console.error(e);process.exitCode=1});

