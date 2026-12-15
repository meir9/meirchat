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

// The connection and generation tabs share this drawer. Exercise the real event handlers.
async function checkSettingsDrawer() {
  const nodes = new Map(), sent = [];
  const status = {settings: {temperature: .85, top_p: .92, top_k: 0, repeat_penalty: 1.06,
    max_tokens: 517, history_window_messages: 17, context_length: 16384, rp_pacing: 'slow_burn'}};
  status.director_policy = {
    targets: {dialogue_pure:90, dialogue_max:80, cinematic_script:75, dialogue_heavy:65, dialogue_slight:60,
      balanced:50, narration_slight:40, narration_heavy:30, narration_deep:20},
    min_words:35, tolerance:{ironclad:8,strict:14}
  };
  let markup = '';
  const panel = {
    set innerHTML(value) {
      markup = value;
      nodes.clear();
      for (const match of value.matchAll(/<[^>]*\bid="([^"]+)"[^>]*>/g)) {
        const el = fake();
        el.checked = match[0].includes(' checked');
        el.value = match[0].match(/value="([^"]*)"/)?.[1] || '';
        nodes.set(match[1], el);
      }
      for (const m of value.matchAll(/<select [^>]*id="([^"]+)"[^>]*>(.*?)<\/select>/gs)) {
        nodes.get(m[1]).value = m[2].match(/value="([^"]+)" selected/)?.[1] || '';
      }
    },
    querySelectorAll(selector) {
      return selector === '[id^="f-"]' ? [...nodes].filter(([k]) => k.startsWith('f-')).map(([,v])=>v) : [];
    }
  };
  const env = {
    document: {getElementById: id => id === 'mc-lms-body' ? panel : nodes.get(id)},
    fetch: async (url, opts) => {
      if (url.endsWith('/settings')) sent.push(JSON.parse(opts.body));
      return {ok:true, json:async () => url.endsWith('/status') ? status : sent.at(-1)};
    }
  };
  vm.runInNewContext(source.slice(0, start) +
    'globalThis.ui={state,PROVIDERS,renderDrawerBody};})();', env);
  const {state, PROVIDERS, renderDrawerBody} = env.ui;
  assert.equal(PROVIDERS.length, 7);
  state.status = status;
  for (const cfg of PROVIDERS) {
    status.active_provider = cfg.id;
    status[cfg.statusKey] = {settings:{}, selected_model:'test', connected:true,
      models:[{name:'test',id:'test',is_chat:true,is_free:true}]};
    status.telemetry = {model:'test',provider:cfg.id,sampling:{top_p:.92,temperature:0}};
    state.tab = 'connection';
    renderDrawerBody();
    assert.ok(markup.includes(cfg.name));
    assert.equal(nodes.has('conn-local-url'), cfg.id === 'custom_local');
    state.tab = 'generation';
    renderDrawerBody();
    assert.match(markup, /Sıcaklık 0 · Top-P 0.92/);
    assert.equal(nodes.get('f-topk').disabled, ['groq','nvidia','oneai'].includes(cfg.id));
    for (const range of markup.matchAll(/min="([\d.]+)" max="([\d.]+)" step="([\d.]+)" value="([\d.]+)"/g)) {
      const [,lo,hi,step,v] = range.map(Number);
      assert.ok(v >= lo && v <= hi && Math.abs((v-lo)/step - Math.round((v-lo)/step)) < 1e-6);
    }
  }
  for (const preset of ['default','dark','novel','fast','natural']) {
    nodes.get('rp-pre-' + preset).onclick();
    assert.equal(nodes.get('mc-save-state').textContent, 'Kaydedilmedi');
    assert.equal(nodes.get('f-topk').value, '0');
    assert.equal(sent.length, 0);
  }
  const expected = {maxtok:'700', ctx:'16384', temp:'0.8', topp:'0.9', strictness:'ironclad',
    content:'uncensored_nsfw', pov:'3rd_person', fmt:'spicychat_strict', style:'natural_vivid',
    emotion:'concise', pacing:'proactive', dialogue:'sharp_authentic', dialratio:'narration_slight'};
  for (const [key,val] of Object.entries(expected)) assert.equal(nodes.get('f-' + key).value, val, key);
  assert.equal(nodes.get('mc-split-label').textContent, '%40 konuşma  ·  %60 anlatım');
  assert.match(nodes.get('mc-director-note').textContent, /35 kelimeden itibaren ±8/);
  for (const [key, val] of Object.entries(status.director_policy.targets)) {
    nodes.get('f-dialratio').value = key;
    nodes.get('f-dialratio').onchange();
    assert.equal(nodes.get('mc-split').value, val);
  }
  nodes.get('f-dialratio').value = 'adaptive';
  nodes.get('f-dialratio').onchange();
  assert.equal(nodes.get('mc-split').hidden, true);
  nodes.get('mc-discard').onclick();
  assert.equal(nodes.get('f-maxtok').value,'517');
  assert.equal(nodes.get('mc-discard').disabled, true);
  status.telemetry.director = {target:'narration_slight', marked:true, percent:42, repaired:true};
  renderDrawerBody();
  assert.match(markup, /Hedef %40 · Konuşma %42 · Düzeltildi/);
  nodes.get('f-fmt').value = 'free';
  nodes.get('f-fmt').onchange();
  assert.equal(nodes.get('f-norm-fmt').disabled, true);
  renderDrawerBody();
  assert.equal(nodes.get('f-fmt').value, 'free');
  nodes.get('mc-lms-save-settings').onclick();
  await new Promise(setImmediate);
  for (const [k,v] of Object.entries(status.settings)) assert.equal(sent[0][k], v, k);
  assert.equal(sent[0].rp_formatting_mode, 'free');
  console.log('PASS: seven providers, numeric precision, telemetry, draft and generation controls');
}

async function test() {
  await checkSettingsDrawer();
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
