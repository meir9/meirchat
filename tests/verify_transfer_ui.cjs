// Isolated UI logic tests. No network, real account, browser or stored conversation is used.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const vm = require('node:vm');
// Simulate a swipe while the original bank request is in flight.
{
  const js = fs.readFileSync(path.join(__dirname, '../meirchat/meirchat-v2-phone.js'), 'utf8');
  const calls = [];
  const ctx = {
    selectedConvId: 'c', suppressReduxRefreshUntil: 0,
    findReduxStore: () => ({getState: () => ({}), dispatch: a => calls.push(a)}),
    getActiveBotMessageFromReact: () => ({id: 'second', rulebook: {version: 2}}),
  };
  vm.runInNewContext(js.slice(js.indexOf('  function pushRulebookSnapshotToHud'),
    js.indexOf('  function scheduleLiveSyncRefresh')), ctx);
  ctx.pushRulebookSnapshotToHud('first', {version: 1});
  assert.equal(calls.length, 0);
  ctx.pushRulebookSnapshotToHud('second', {version: 3});
  assert.equal(calls[0].payload.message_id, 'second');
  assert.equal(calls[0].meta.arg.replacedSnapshot.version, 2);
}


const source = fs.readFileSync(path.join(__dirname, '../meirchat/lmstudio-ui.js'), 'utf8');
const start = source.indexOf('  if (document.readyState === "loading")');
assert(start > source.indexOf('function renderSystemTab('));
const ids = new Map();
const calls = [];
const row = {id: 'conv-1', character: 'Test', label: '<örnek>', messages: 4, updated: 1000,
             memories: 1, rulebooks: 1, lorebooks: 1, images: 2, mode: 'copy'};
const counts = {custom_characters: 3, conversations: 4, rulebooks: 12, personas: 2, lorebooks: 1};
let html;
let downloads = [];
const fake = () => ({
  isConnected: true, options: [], value: '', innerHTML: '', files: [], actions: {},
  add(opt) { this.options.push(opt); if (!this.value) this.value = opt.value; },
  click() { if (this.download) downloads.push(this.download); },
  addEventListener(name, handler) { this['on' + name] = handler; },
  scrollIntoView() {},
  querySelector(selector) {
    if (!this.innerHTML.includes(selector.slice(1, -1))) return null;
    return (this.actions[selector] ||= {});
  }
});
const body = {
  set innerHTML(value) {
    html = value;
    for (const match of value.matchAll(/\bid="([^"]+)"/g)) ids.set(match[1], fake());
  }
};
ids.set('mc-lms-body', body);
const ctx = {
  document: { getElementById: id => ids.get(id), body: {appendChild(){}, removeChild(){}}, createElement: fake },
  URL, setTimeout() {}, Option: class { constructor(text, value) { Object.assign(this, {text, value}); } },
  fetch: async (url, opts) => {
    calls.push([url, opts]);
    let data = {ok: true};
    if (url.endsWith('/chats')) data.chats = [row];
    if (url.endsWith('/preview')) {
      data.preview = url.endsWith('chat/preview') ? row : {current: counts, incoming: counts};
      data.confirmation = 'proof';
    }
    return {ok: true, json: async () => data, blob: async () => new Blob(['{}'])};
  }
};
vm.runInNewContext(source.slice(0, start) +
  'state.tab="system"; state.status={}; globalThis.test={renderDrawerBody, previewHtml, transfer}; })();', ctx);

async function test() {
  ctx.test.renderDrawerBody();
  await new Promise(setImmediate);
  assert.match(html, /Sohbet aktarımı/);
  assert.match(html, /Tam yedek seç/);
  assert.equal(ids.get('mc-chat-select').options.length, 1);
  await ids.get('mc-chat-download').onclick();
  assert.deepEqual(downloads, ['Meirchat-sohbet-conv-1.json']);
  const input = ids.get('mc-chat-file');
  input.files = [{size: 256, name: 'test.json'}];
  await input.onchange();
  const box = ids.get('mc-chat-preview');
  assert.match(box.innerHTML, /Ayrı kayıt ekle/);
  assert.match(box.innerHTML, /&lt;örnek&gt;/);
  assert(!calls.some(([url]) => url.endsWith('/import')));
  box.querySelector('[data-action="cancel"]').onclick();
  assert.equal(box.innerHTML, '');
  assert.equal(ctx.test.transfer.pending, null);
  const duplicate = ctx.test.previewHtml({single: true, preview: {...row, mode:'duplicate'}});
  assert(!duplicate.includes('data-action="accept"'));
  const full = ids.get('mc-backup-file-inp');
  full.files = [{name: '<test>.json', size: 500}];
  await full.onchange();
  const restore = ids.get('mc-backup-preview');
  assert.match(restore.innerHTML, /Yedekte olmayan kayıtlar silinecek/);
  assert.match(restore.innerHTML, /&lt;test&gt;/);
  assert(!calls.some(([url]) => url.endsWith('/import')));
  restore.querySelector('[data-action="accept"]').onclick();
  await new Promise(setImmediate);
  const sent = calls.filter(([url]) => url.endsWith('/import'));
  assert.equal(sent.length, 1);
  assert.equal(sent[0][1].headers['X-Meirchat-Confirm'], 'proof');
  assert.equal(sent[0][1].body, full.files[0]);
  assert.match(html, /Tam yedek geri yüklendi/);
  console.log('PASS: listing, download, preview, cancellation, duplicates, escaping and confirmation');
}
test().catch(e => { console.error(e); process.exitCode = 1; });

function verifyLife(js, assert) {
  const html = {};
  const el = () => ({style:{},classList:{toggle(){},add(){},remove(){}},querySelectorAll:()=>[],addEventListener(){},prepend(){},querySelector:node});
  function node(id) {return html[id] ||= el();}
  const api={location:{pathname:"/chat/abc",search:""}};
  const source = js.slice(0,js.lastIndexOf("  if (document.readyState"))+
    'window.launch = (app, p) => { isOpen=true; phoneState=p; v2State={world:{temperature:"17"}}; selectedConvId="abc"; openApp(app); };})();';
  new Function('window','document','localStorage',source)(api,{createElement:el,getElementById:node},{getItem:()=> "Şafak"});
  const p={story_date:"2026-06-05",story_location:"<script>",story_time:"15:30",bank:{balance:8000,currency:"₺",accounts:[],transactions:[]},
    listings:[{id:"loft",name:"Merkez Loft",price:4000}],portfolio:[{id:"a",kind:"Borsa",name:"Denge",currency:"₺",value:100,basis:90,history:[90,100]}],
    shop:{cart:[],inventory:[],catalog:[]}};
  const show = app=>{api.launch(app,p);return node("#mc-ios-screen").innerHTML;};
  const home=show("home");
  assert.equal((home.match(/data-open-app="/g)||[]).length,14);
  assert.ok(!home.includes("<script>"));
  assert.ok(show("invest").includes("Denge"));
  assert.ok(show("invest").includes("disabled"));
  p.market_open=true;
  assert.ok(!show("invest").includes(" disabled"));
  assert.ok(show("world").includes("mc-date"));
  assert.ok(show("assets").includes("Satın al"));
  p.shop.inventory.push({listing_id:"loft",name:"Merkez Loft"});
  assert.ok(!show("assets").includes("Satın al"));
  assert.ok(show("wallpaper").includes("Duvar Kâğıdı"));
  assert.ok(show("shop").includes("MeirShop"));
  assert.ok(show("bank").includes("MeirBank"));
  assert.ok(show("settings").includes("Ayarlar"));
}
verifyLife(fs.readFileSync(path.join(__dirname,"../meirchat/meirchat-v2-phone.js"),"utf8"), assert);
