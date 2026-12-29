/* Meirchat 2.3 — Working In-Story iPhone 16 Pro OS (SMS, Bank, Shop, Dual-Tab Chrome, World, Psych, Notes, Settings) */
(function () {
  "use strict";
  if (window.__MEIRCHAT_V2_PHONE_LOADED) return;
  window.__MEIRCHAT_V2_PHONE_LOADED = true;

  const AXIS_LABELS = {
    trust: ["Güven", "#10b981"],
    love: ["Sevgi", "#ec4899"],
    attraction: ["Çekim", "#f43f5e"],
    libido: ["Libido", "#d946ef"],
    loyalty: ["Sadakat", "#3b82f6"],
    jealousy: ["Kıskançlık", "#f59e0b"],
    anger: ["Öfke", "#ef4444"],
    hurt: ["Kırgınlık", "#fb7185"],
    longing: ["Özlem", "#8b5cf6"],
    courage: ["Cesaret", "#06b6d4"],
    shyness: ["Utangaçlık", "#c084fc"],
    stress: ["Stres", "#f97316"],
    fatigue: ["Yorgunluk", "#64748b"],
  };

  const CAT_TR = {
    secret: "🔒 Gizli",
    promise: "🤝 Söz/Plan",
    relationship: "❤️ İlişki",
    emotion: "💭 Duygu",
    identity: "🪪 Kimlik",
    location: "📍 Mekân",
    event: "📌 Olay",
  };

  // Core runtime state
  let v2State = null;
  let phoneState = null;
  let trashItems = [];
  let localApiStatus = null;

  let selectedConvId = "";
  let isOpen = false;
  let userClosedInSession = false;
  let activeApp = "home"; // home | call | sms | bank | shop | chrome | world | psych | notes | settings

  // Sub-app UI state
  let callTab = "contacts"; // contacts | keypad | recents
  let callDialValue = "";
  let callDialing = false;
  let callSending = false;
  let callExpandedHistoryId = "";
  let callTimerInterval = null;

  let activeSmsContact = "";
  let smsSending = null;
  const messageDrafts = new Map();
  let showAddContact = false;

  let bankTab = "overview"; // overview | transfer | deposit

  let shopTab = "store"; // store | cart | inventory
  const stores = {
    luma: ["Luma", "Kozmetik ve bakım"], veste: ["Veste", "Giyim ve ayakkabı"], mira: ["Mira", "Aksesuar"],
    filem: ["Filem", "Market"], volt: ["Volt", "Teknoloji"]
  };
  const catalogCache = new Map();
  let shopGroup = "", shopBrand = "";
  let shopGender = "Tümü", shopLimit = 24;
  let shopCategory = "Tümü";
  let shopQuery = "";
  let shopSearchResults = null;
  let shopSearching = false;

  let chromeTab = "story"; // story | web
  let chromeBusy = false;
  let chromeStoryEntry = null;
  let chromeWebEntry = null;
  let chromeReaderPage = null; // {title, url, body, mode}

  let memFilter = "all";
  let memQuery = "";
  let editingMemId = "";

  let lastPathSnapshot = window.location.pathname + window.location.search;
  let mountScheduled = false;

  // Live Two-Way SpicyChat Redux <-> iPhone Sync state
  let cachedReduxStore = null;
  let reduxSubscribed = false;
  let lastReduxRbFingerprint = "";
  let lastActiveMsgFingerprint = "";
  let pendingRefresh = 0; // 1 = selected conversation, 2 = re-read route
  let syncRefreshTimer = null;
  let syncInFlight = false;
  let isDraggingPsych = false;

  function findReduxStore() {
    if (cachedReduxStore && typeof cachedReduxStore.getState === "function" && typeof cachedReduxStore.dispatch === "function") {
      return cachedReduxStore;
    }
    try {
      const seeds = [
        document.querySelector('[data-testid="ChatPage"]'),
        document.getElementById("root"),
        document.getElementById("__next"),
        document.body && document.body.firstElementChild,
      ].filter(Boolean);
      const visited = new Set();
      const queue = [];
      for (const el of seeds) {
        const fk = Object.keys(el).find((k) => k.startsWith("__reactFiber$") || k.startsWith("__reactContainer$"));
        if (fk && el[fk]) {
          let node = el[fk];
          if (node.current) node = node.current;
          // Walk UP to root first AND queue downward search
          let up = node;
          for (let i = 0; i < 80 && up; i++) {
            if (!visited.has(up)) { visited.add(up); queue.push(up); }
            up = up.return;
          }
        }
      }
      let steps = 0;
      while (queue.length && steps < 600) {
        const f = queue.shift();
        steps++;
        const mp = f.memoizedProps;
        if (mp && mp.value && mp.value.store && typeof mp.value.store.dispatch === "function" && typeof mp.value.store.getState === "function") {
          cachedReduxStore = mp.value.store;
          return cachedReduxStore;
        }
        if (f.stateNode && f.stateNode.store && typeof f.stateNode.store.dispatch === "function") {
          cachedReduxStore = f.stateNode.store;
          return cachedReduxStore;
        }
        if (f.child && !visited.has(f.child)) { visited.add(f.child); queue.push(f.child); }
        if (f.sibling && !visited.has(f.sibling)) { visited.add(f.sibling); queue.push(f.sibling); }
      }
    } catch (e) {}
    return null;
  }

  function getActiveBotMessageFromReact() {
    try {
      const chatEl = document.querySelector('[data-testid="ChatPage"]') || document.querySelector('[data-testid="RulebookHudChip"]');
      if (!chatEl) return null;
      const fk = Object.keys(chatEl).find((k) => k.startsWith("__reactFiber$"));
      if (!fk || !chatEl[fk]) return null;
      const visited = new Set();
      const queue = [chatEl[fk]];
      visited.add(chatEl[fk]);
      let up = chatEl[fk].return;
      for (let i = 0; i < 30 && up; i++) {
        if (!visited.has(up)) { visited.add(up); queue.push(up); }
        up = up.return;
      }
      let bestBot = null;
      let steps = 0;
      while (queue.length && steps < 900) {
        const f = queue.shift();
        steps++;
        const p = f.memoizedProps;
        if (p && typeof p === "object") {
          // Direct ChatPage/Rulebook container with conversation + altMsgs + altMsgPosition (exact SpicyChat xwe order!)
          if (Array.isArray(p.conversation) && p.conversation.length > 0) {
            const convArr = p.conversation;
            const altArr = Array.isArray(p.altMsgs) ? p.altMsgs : [];
            const altPos = typeof p.altMsgPosition === "number" ? p.altMsgPosition : -1;
            const activeAlt = altArr.length > 0 && altPos >= 0 && altPos < altArr.length ? altArr[altPos] : null;
            if (activeAlt && activeAlt.role === "bot" && activeAlt.id) {
              return { id: String(activeAlt.id), rulebook: activeAlt.rulebook || null };
            }
            for (let i = convArr.length - 1; i >= 0; i--) {
              const m = convArr[i];
              if (m && m.role === "bot" && m.id) {
                return { id: String(m.id), rulebook: m.rulebook || null };
              }
            }
          }
          // Individual message bubble component with message + isLastMessage
          if (p.message && typeof p.message === "object" && p.message.role === "bot" && p.message.id) {
            if (p.isLastMessage) {
              return { id: String(p.message.id), rulebook: p.message.rulebook || null };
            }
            bestBot = { id: String(p.message.id), rulebook: p.message.rulebook || null };
          }
        }
        if (f.child && !visited.has(f.child)) { visited.add(f.child); queue.push(f.child); }
        if (f.sibling && !visited.has(f.sibling)) { visited.add(f.sibling); queue.push(f.sibling); }
      }
      return bestBot;
    } catch (e) {}
    return null;
  }

  function pushRulebookSnapshotToHud(targetMsgId, newSnapshot) {
    if (!newSnapshot || typeof newSnapshot !== "object") return false;
    try {
      const store = findReduxStore();
      if (!store) return false;
      const activeMsg = getActiveBotMessageFromReact();
      const msgId = String(targetMsgId || (activeMsg && activeMsg.id) || "");
      if (activeMsg && activeMsg.id !== msgId) return false;
      if (!msgId) return false;

      // Crucial: SpicyChat checks editedSnapshotByMessageId[msgId].replacedKey === JSON.stringify(msg.rulebook ?? null)
      let replacedSnap = null;
      const st = store.getState();
      const existingEdit = st && st.rulebook && st.rulebook.editedSnapshotByMessageId
        ? st.rulebook.editedSnapshotByMessageId[msgId]
        : null;
      if (activeMsg && activeMsg.id === msgId) {
        replacedSnap = activeMsg.rulebook !== undefined ? activeMsg.rulebook : null;
      } else if (existingEdit && typeof existingEdit.replacedKey === "string") {
        try { replacedSnap = JSON.parse(existingEdit.replacedKey); } catch (e) { replacedSnap = null; }
      }

      store.dispatch({
        type: "rulebook/updateConversationRulebookMeter/fulfilled",
        payload: {
          message_id: msgId,
          rulebook: JSON.parse(JSON.stringify(newSnapshot)),
          savedAt: Date.now(),
        },
        meta: {
          arg: {
            conversationId: selectedConvId || "",
            replacedSnapshot: replacedSnap,
          },
        },
      });
      return true;
    } catch (e) {
      return false;
    }
  }

  function scheduleLiveSyncRefresh(delayMs) {
    if (!isOpen || !isChatRoute()) return;
    if (syncRefreshTimer) clearTimeout(syncRefreshTimer);
    syncRefreshTimer = setTimeout(() => {
      syncRefreshTimer = null;
      if (!isOpen || !isChatRoute()) return;
      if (smsSending || chromeBusy || callDialing || callSending || isDraggingPsych) {
        scheduleLiveSyncRefresh(300);
        return;
      }
      loadAllData(false);
    }, delayMs || 220);
  }

  function ensureReduxSubscription() {
    if (reduxSubscribed) return;
    const store = findReduxStore();
    if (!store || typeof store.subscribe !== "function") return;
    reduxSubscribed = true;
    try {
      const snapKey = () => {
        const rb = (store.getState() || {}).rulebook;
        if (!rb) return "";
        return JSON.stringify({
          ed: rb.editedSnapshotByMessageId || {},
          st: rb.settingsByConversationId || {},
          by: Object.keys(rb.byConversationId || {}),
        });
      };
      lastReduxRbFingerprint = snapKey();
      store.subscribe(() => {
        try {
          const cur = snapKey();
          if (cur !== lastReduxRbFingerprint) {
            lastReduxRbFingerprint = cur;
            scheduleLiveSyncRefresh(180);
          }
        } catch (e) {}
      });
    } catch (e) {}
  }

  function installFetchSyncObserver() {
    if (window.__MEIRCHAT_PHONE_FETCH_HOOKED || typeof window.fetch !== "function") return;
    window.__MEIRCHAT_PHONE_FETCH_HOOKED = true;
    const origFetch = window.fetch;
    window.fetch = function (input, init) {
      const p = origFetch.apply(this, arguments);
      try {
        const url = typeof input === "string" ? input : (input && input.url ? String(input.url) : "");
        const method = String((init && init.method) || (input && input.method) || "GET").toUpperCase();
        const isOwnPoll = url.indexOf("/__local_phone") !== -1 || url.indexOf("/__local_lms/v2/state") !== -1 || url.indexOf("/__local_lms/trash") !== -1 || url.indexOf("/__local_custom_local") !== -1;
        const isStoryMutation = !isOwnPoll && method !== "GET" && method !== "HEAD" && (
          url.indexOf("/conversations") !== -1 ||
          url.indexOf("/messages") !== -1 ||
          url.indexOf("/rulebook") !== -1 ||
          url.indexOf("/__local_lms/v2/world/") !== -1 || url.indexOf("/chat") !== -1
        );
        if (isStoryMutation && p && typeof p.then === "function") {
          p.then(() => {
            scheduleLiveSyncRefresh(260);
            scheduleFlights(800);
          }).catch(() => {});
        }
      } catch (e) {}
      return p;
    };
  }

  function checkActiveSwipeOrHudChanged() {
    if (!isOpen || !isChatRoute()) return;
    ensureReduxSubscription();
    try {
      const act = getActiveBotMessageFromReact();
      const hudChip = document.querySelector('[data-testid="RulebookHudChip"]');
      const hudTxt = hudChip ? (hudChip.textContent || "").trim().slice(0, 260) : "";
      const fp = (act ? act.id : "") + "|" + hudTxt;
      if (lastActiveMsgFingerprint && fp !== lastActiveMsgFingerprint) {
        lastActiveMsgFingerprint = fp;
        scheduleLiveSyncRefresh(200);
      } else {
        lastActiveMsgFingerprint = fp;
      }
    } catch (e) {}
  }

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function fmtMoney(val, cur) {
    const n = Number(val || 0);
    return n.toLocaleString("tr-TR", { minimumFractionDigits: n % 1 ? 2 : 0, maximumFractionDigits: 2 }) + " " + (cur || "₺");
  }

  function toast(msg) {
    const old = document.getElementById("mc-v2-toast");
    if (old) old.remove();
    const el = document.createElement("div");
    el.id = "mc-v2-toast";
    el.className = "mc-v2-toast";
    el.textContent = msg;
    document.body.appendChild(el);
    setTimeout(() => { if (el.parentNode) el.remove(); }, 2800);
  }

  async function apiJson(url, opts) {
    const r = await fetch(url, opts || {});
    return await r.json();
  }

  async function postJson(url, payload) {
    const scoped = /^\/__local_phone\/(bank|shop|sms|call|chrome|dating|onlyfans|uber|hotsecret|velvet|afterdark|vault|air|contacts|photos)\//.test(url)
      || /^\/__local_lms\/v2\/(world|psych|rulebook\/undo)\//.test(url);
    const cid = selectedConvId;
    const route = window.location.pathname + window.location.search;
    const visible = () => (getActiveBotMessageFromReact() || {}).id || "";
    if (scoped && payload) {
      const id = visible();
      const expected = payload.active_msg_id || (phoneState && phoneState.active_message_id);
      if ((id && expected && id !== expected) ||
          (phoneState && phoneState.conversation_id && phoneState.conversation_id !== cid)) {
        loadAllData(false);
        return { ok: false, error: "Sohbet değişti. Yenilendikten sonra tekrar deneyin." };
      }
      payload = { ...payload, active_msg_id: id || expected || "" };
    }
    const result = await apiJson(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload || {}),
    });
    if (scoped && payload) {
      const id = visible();
      if (cid !== selectedConvId || route !== window.location.pathname + window.location.search ||
          (id && payload.active_msg_id && id !== payload.active_msg_id)) {
        scheduleLiveSyncRefresh(100);
        return { ok: false, error: "Görünüm değişti. İşlemi önceki yanıtta kontrol edin." };
      }
    }
    return result;
  }

  function isChatRoute() {
    return /\/chat(?:\/|$|\?)/.test(window.location.pathname || "");
  }

  function detectChatContextFromUrl() {
    const out = { convId: "", charId: "" };
    try {
      const qs = new URLSearchParams(window.location.search || "");
      out.convId = (qs.get("conversationId") || qs.get("conversation_id") || qs.get("conv_id") || "").trim();
      out.charId = (qs.get("characterId") || qs.get("character_id") || "").trim();
      const path = window.location.pathname || "";
      const m = path.match(/\/chat\/([a-zA-Z0-9_-]+)(?:\/([a-zA-Z0-9_-]+))?/);
      if (m) {
        if (m[1] && !out.charId) out.charId = m[1];
        if (m[2] && !out.convId) out.convId = m[2];
      }
      if (!out.charId) {
        const profLink = document.querySelector('[data-testid="ChatPageHeaderRow"] a[aria-label="chatbot-profile"]');
        if (profLink && profLink.getAttribute("href")) {
          const hm = profLink.getAttribute("href").match(/\/chatbot\/([a-zA-Z0-9_-]+)/);
          if (hm && hm[1]) out.charId = hm[1];
        }
      }
    } catch (e) {}
    return out;
  }

  function injectChatText(text) {
    const box = document.querySelector("textarea[placeholder], textarea");
    if (!box) {
      toast("Aktif sohbet kutusu bulunamadı — sohbet ekranında deneyin.");
      return false;
    }
    const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, "value").set;
    nativeSetter.call(box, text);
    box.dispatchEvent(new Event("input", { bubbles: true }));
    box.focus();
    toast("Sohbet kutusuna aktarıldı — göndermek için Enter'a bas!");
    return true;
  }

  async function loadAllData(forceFromUrl) {
    if (syncInFlight) {
      pendingRefresh = Math.max(pendingRefresh, forceFromUrl ? 2 : 1);
      return;
    }
    const route = window.location.pathname + window.location.search;
    syncInFlight = true;
    try {
      ensureReduxSubscription();
      const params = new URLSearchParams();
      if (forceFromUrl) {
        const ctx = detectChatContextFromUrl();
        if (ctx.convId) {
          selectedConvId = ctx.convId;
          params.set("conv_id", ctx.convId);
        } else if (ctx.charId) {
          selectedConvId = "";
          params.set("char_id", ctx.charId);
        } else if (selectedConvId) {
          params.set("conv_id", selectedConvId);
        }
      } else if (selectedConvId) {
        params.set("conv_id", selectedConvId);
      }
      const urlCtx = detectChatContextFromUrl();
      const activeBot = getActiveBotMessageFromReact();
      const sameSpaConv = !selectedConvId || !urlCtx.convId || urlCtx.convId === selectedConvId;
      if (sameSpaConv && activeBot && activeBot.id) {
        params.set("active_msg_id", activeBot.id);
      }
      const requestedCid = selectedConvId;
      const q = params.toString() ? ("?" + params.toString()) : "";
      const requestedFilter = phoneState?.conversation_id === requestedCid ? datingFilter : allProfiles;
      const phoneParams = new URLSearchParams(params);
      for (const [key, value] of Object.entries(requestedFilter)) {
        if (value) phoneParams.set("dating_" + key, value);
      }
      const [v2, ph, tr, cl] = await Promise.all([
        apiJson("/__local_lms/v2/state" + q),
        apiJson("/__local_phone/state?" + phoneParams),
        apiJson("/__local_lms/trash"),
        apiJson("/__local_custom_local/status"),
      ]);
      if (route !== window.location.pathname + window.location.search) {
        pendingRefresh = 2;
        return;
      }
      const current = getActiveBotMessageFromReact();
      if (requestedFilter !== datingFilter && phoneState?.conversation_id === requestedCid) {
        pendingRefresh = Math.max(1, pendingRefresh);
        return;
      }
      if (requestedCid !== selectedConvId || (current && activeBot && current.id !== activeBot.id)) {
        pendingRefresh = Math.max(1, pendingRefresh);
        return;
      }
      if (v2 && ph && v2.conversation_id !== ph.conversation_id) {
        throw new Error("Telefon ve sohbet farklı konuşmalara bağlı.");
      }
      if (phoneState?.conversation_id !== ph?.conversation_id) {
        creator = newCreatorView(); airDraft = {}; selectedCard = ""; rotaView = newRota(); shopBrand = shopGroup = ""; shopGender = "Tümü";
        datingSelected = ""; datingTab = "cards"; datingProfileDraft = null; messageDrafts.clear(); activeSmsContact = ""; datingFilter = allProfiles;
        shopCategory = "Tümü"; shopQuery = ""; shopSearchResults = null;
        uberEatsView = newUberEatsView(); uberRideView = newUberRideView(); hotSecretView = newHotSecretView();
      }
      v2State = v2;
      phoneState = ph;
      applyWallpaper(document.getElementById("mc-v2-phone-drawer"));
      checkFlights(ph?.conversation_id, ph?.flights, ph?.active_message_id);
      if (v2 && v2.conversation_id) selectedConvId = v2.conversation_id;
      else if (ph && ph.conversation_id) selectedConvId = ph.conversation_id;
      trashItems = (tr && tr.items) ? tr.items : [];
      localApiStatus = cl;
      // Restore latest Chrome results for convenience
      if (ph && ph.chrome) {
        const sh = ph.chrome.story_history || [];
        const wh = ph.chrome.web_history || [];
        if (!chromeStoryEntry && sh.length) chromeStoryEntry = sh[sh.length - 1];
        if (!chromeWebEntry && wh.length) chromeWebEntry = wh[wh.length - 1];
      }
      render();
    } catch (e) {
      toast("Telefon verisi yüklenemedi: " + e.message);
    } finally {
      syncInFlight = false;
      if (pendingRefresh) {
        const fromUrl = pendingRefresh === 2;
        pendingRefresh = 0;
        if (isOpen && isChatRoute()) loadAllData(fromUrl);
      }
    }
  }

  function ensureDom() {
    if (!document.getElementById("mc-v2-phone-backdrop")) {
      const bd = document.createElement("div");
      bd.id = "mc-v2-phone-backdrop";
      bd.addEventListener("click", () => closeDrawer(true));
      document.body.appendChild(bd);
    }
    if (!document.getElementById("mc-v2-phone-drawer")) {
      const dr = document.createElement("aside");
      dr.id = "mc-v2-phone-drawer";
      dr.setAttribute("role", "dialog");
      dr.setAttribute("aria-label", "Meirchat iPhone");
      dr.innerHTML = [
        '<div class="mc-ios-statusbar">',
        '  <span class="mc-ios-time" id="mc-v2-clock-lbl">19:30</span>',
        '  <div class="mc-ios-island" id="mc-ios-island"><span class="mc-ios-island-cam"></span><span id="mc-ios-island-lbl">MeirOS</span></div>',
        '  <div class="mc-ios-right-status">',
        '    <svg class="mc-ios-signal" viewBox="0 0 42 13" fill="white" aria-hidden="true">' +
        '<path d="M0 8h3v4H0zm4-2h3v6H4zm4-3h3v9H8zm4-2h3v11h-3z"/>' +
        '<rect x="19" y="1" width="20" height="11" rx="3" stroke="white" fill="none"/>' +
        '<path d="M21 3h16v7H21zm19 1h2v5h-2z"/></svg>',
        '    <button type="button" class="mc-ios-rotate-btn" id="mc-v2-rotate" title="Telefonu yan çevir / dikey yap" aria-label="Telefonu yan çevir" aria-pressed="false">⟳</button>',
        '    <button type="button" class="mc-ios-close-x" id="mc-v2-close" title="Kapat" aria-label="Telefonu Kapat">✕</button>',
        '  </div>',
        '</div>',
        '<div class="mc-ios-screen is-home" id="mc-ios-screen"></div>',
        '<div class="mc-ios-homebar-wrap" id="mc-ios-homebar" title="Ana Ekrana Dön"><div class="mc-ios-homebar"></div></div>',
      ].join("");
      document.body.appendChild(dr);

      dr.querySelector("#mc-v2-rotate").addEventListener("click", (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
        toggleLandscape();
      });
      dr.querySelector("#mc-v2-close").addEventListener("click", (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
        closeDrawer(true);
      });
      dr.querySelector("#mc-ios-homebar").addEventListener("click", () => {
        if (activeApp !== "home") {
          activeApp = "home";
          activeSmsContact = "";
          chromeReaderPage = null;
          render();
        }
      });
      dr.querySelector("#mc-ios-island").addEventListener("click", () => {
        const actCall = phoneState && phoneState.calls && phoneState.calls.active;
        if (actCall) openApp("call");
      });
    }
  }

  const landscapeKey = "meirchat.phone.landscape.v1";
  let isLandscape = false;
  let savedScrollY = 0;
  try { isLandscape = localStorage.getItem(landscapeKey) === "1"; } catch {}

  function isTouchMobile() {
    return window.innerWidth < 1180 || (window.matchMedia && window.matchMedia("(pointer: coarse)").matches);
  }

  function syncSafariViewport() {
    const vv = window.visualViewport;
    const h = vv ? Math.round(vv.height) : window.innerHeight;
    const top = vv ? Math.max(0, Math.round(vv.offsetTop)) : 0;
    document.documentElement.style.setProperty("--mc-vvh", h + "px");
    document.documentElement.style.setProperty("--mc-vvt", top + "px");
  }
  syncSafariViewport();
  if (window.visualViewport) {
    window.visualViewport.addEventListener("resize", syncSafariViewport);
    window.visualViewport.addEventListener("scroll", syncSafariViewport);
  }
  window.addEventListener("resize", syncSafariViewport);
  window.addEventListener("orientationchange", () => setTimeout(syncSafariViewport, 120));

  function applyLandscapeState() {
    const dr = document.getElementById("mc-v2-phone-drawer");
    if (!dr) return;
    dr.classList.toggle("is-landscape", isLandscape);
    const btn = dr.querySelector("#mc-v2-rotate");
    if (btn) {
      btn.setAttribute("aria-pressed", String(isLandscape));
      btn.title = isLandscape ? "Dikey görünüme geç" : "Telefonu yan çevir";
    }
    if (isOpen && !isTouchMobile()) {
      document.body.classList.toggle("mc-ios-desktop-docked", !isLandscape);
    }
    syncSafariViewport();
  }

  function toggleLandscape(forced) {
    isLandscape = typeof forced === "boolean" ? forced : !isLandscape;
    try { localStorage.setItem(landscapeKey, isLandscape ? "1" : "0"); } catch {}
    applyLandscapeState();
    toast(isLandscape ? "📱 Telefon yatay moda çevrildi." : "📱 Telefon dikey moda alındı.");
  }

  function openDrawer(forcedApp) {
    ensureDom();
    applyWallpaper(document.getElementById("mc-v2-phone-drawer"));
    if (forcedApp) activeApp = forcedApp === "shop" ? "veste" : forcedApp;
    isOpen = true;
    const isMobile = isTouchMobile();
    if (isMobile) {
      savedScrollY = window.scrollY || 0;
      document.documentElement.classList.add("mc-v2-scroll-lock");
      document.body.classList.add("mc-v2-scroll-lock");
      document.body.classList.remove("mc-ios-desktop-docked");
    } else {
      document.body.classList.toggle("mc-ios-desktop-docked", !isLandscape);
    }
    applyLandscapeState();
    document.getElementById("mc-v2-phone-backdrop").classList.add("open");
    document.getElementById("mc-v2-phone-drawer").classList.add("open");
    loadAllData(true);
  }

  function closeDrawer(manual) {
    if (manual) userClosedInSession = true;
    isOpen = false;
    const wasLocked = document.body.classList.contains("mc-v2-scroll-lock");
    document.documentElement.classList.remove("mc-v2-scroll-lock");
    document.body.classList.remove("mc-v2-scroll-lock");
    document.body.classList.remove("mc-ios-desktop-docked");
    if (wasLocked && savedScrollY) {
      try { window.scrollTo(0, savedScrollY); } catch {}
    }
    const bd = document.getElementById("mc-v2-phone-backdrop");
    const dr = document.getElementById("mc-v2-phone-drawer");
    if (bd) bd.classList.remove("open");
    if (dr) dr.classList.remove("open");
  }

  function toggleDrawer() {
    if (isOpen) closeDrawer(true);
    else {
      userClosedInSession = false;
      openDrawer();
    }
  }

  // Preserve the selection across cart, quote and filter redraws in this app only.
  let selectedCard = "";
  function paymentOptions(bank = phoneState?.bank || {}) {
    const card = bank.credit;
    const reason = !card ? (selectedCard ? "Kart artık mevcut değil." : "")
      : card.currency !== bank.currency ? "Kartın para birimi bu ödemeyle uyuşmuyor."
      : card.debt && card.due <= phoneState?.story_date ? "Önce vadesi gelen borcunu öde." : "";
    const limit = card && fmtMoney(card.limit - card.debt, card.currency);
    const stale = selectedCard && (reason || card?.last4 !== selectedCard);
    return `<div class="mc-payment">
      <label for="mc-method">Ödeme yöntemi</label>
      <select id="mc-method" class="mc-v2-select" required>
        ${stale ? '<option value="" selected disabled>Yeniden seç</option>' : ""}
        <option value="cash">Ana hesap · ${esc(fmtMoney(bank.balance,bank.currency))}</option>
        ${card ? `<option value="credit" data-last4="${esc(card.last4)}"${reason ? " disabled" : ""}
          ${!stale && selectedCard ? " selected" : ""}>Kredi kartı •••• ${esc(card.last4)}</option>` : ""}
      </select>
      ${reason ? `<small>${esc(reason)}</small>` : card ? `<small>•••• ${esc(card.last4)} · Kullanılabilir limit ${esc(limit)}</small>` : ""}
    </div>`;
  }

  function paymentData(screen) {
    const method = screen.querySelector("#mc-method");
    return method?.value === "credit"
      ? {payment:"credit", card_last4:method.selectedOptions[0].dataset.last4}
      : {payment:method?.value || ""};
  }

  function openApp(appId) {
    if (activeApp !== appId) selectedCard = "";
    if (appId === "shop") appId = "veste";
    if (appId === "inventory") {
      appId = "veste";
      shopTab = "inventory";
    } else if (stores[appId] && activeApp !== appId) {
      shopTab = "store";
      shopBrand = shopGroup = ""; shopGender = shopCategory = "Tümü";
      shopSearchResults = null; shopQuery = ""; shopLimit = 24;
    }
    activeApp = appId;
    if (appId !== "sms") activeSmsContact = "";
    if (appId !== "chrome") chromeReaderPage = null;
    render();
  }

  function appBarHtml(title, rightBtnHtml, backLabel, backTarget) {
    return '<div class="mc-ios-appbar">' +
      '<button type="button" class="mc-ios-back" data-back="' + esc(backTarget || "home") + '">‹ ' + esc(backLabel || "Ana Ekran") + '</button>' +
      '<div class="mc-ios-apptitle">' + esc(title) + '</div>' +
      '<div>' + (rightBtnHtml || '<button type="button" class="mc-ios-appact" id="mc-ios-refresh-btn" title="Yenile">🔄</button>') + '</div>' +
      '</div>';
  }

  function bindAppBar(screen) {
    const method = screen.querySelector("#mc-method");
    if (method) method.onchange = () => { selectedCard = method.selectedOptions[0].dataset.last4 || ""; };
    const back = screen.querySelector(".mc-ios-back");
    if (back) {
      back.addEventListener("click", () => {
        const tgt = back.getAttribute("data-back") || "home";
        if (tgt === "dating") { datingSelected = ""; datingTab = "messages"; openApp("dating"); }
        else if (tgt === "sms-list") { activeSmsContact = ""; render(); }
        else if (tgt === "chrome-results") { chromeReaderPage = null; render(); }
        else openApp("home");
      });
    }
    const ref = screen.querySelector("#mc-ios-refresh-btn");
    if (ref) ref.addEventListener("click", () => loadAllData(false));
  }

  /* ==================== APP 0: iOS HOME SCREEN ==================== */
  const wallpapers = {
    dusk: ["Gün batımı", "radial-gradient(ellipse 86% 49% at 95% 75%,#100c34 45%,#5b289c 66%,#ee87c0 69%,transparent 70%),radial-gradient(ellipse 130% 51% at 1% 47%,#ffad72 12%,#ff596b 57%,#8338b5 71%,transparent 72%),linear-gradient(140deg,#382786,#b888ff 45%,#161147 75%)"],
    tide: ["Okyanus", "radial-gradient(ellipse 110% 54% at 110% 85%,#041b54 48%,#359fee 74%,#a9ffff 76%,transparent 77%),radial-gradient(ellipse 90% 70% at 0 0,#053fb1 25%,#5ee6f8 89%,#1067b5 91%,#05133c)"],
    leaf: ["Orman", "radial-gradient(ellipse at 94% 0%,#e8ffb5,#4fc8a2 40%,#133d40 41%,transparent 72%),linear-gradient(45deg,#011513,#22927a)"],
    night: ["Gece", "radial-gradient(ellipse 100% 54% at 50% 110%,#08080c 63%,#655f5b 79%,#f3d9bc 80%,#241f1c 82%,#070709 95%)"],
  };
  const wallpaperKey = "meirchat.wallpaper.v1";
  function applyWallpaper(dr) {
    let id = "dusk";
    try { id = localStorage.getItem(wallpaperKey) || id; } catch {}
    id = phoneState?.wallpaper || id;
    const image = /^\/uploads\/[a-zA-Z0-9_-]+\.jpe?g$/.test(id) || /^data:image\/jpeg;base64,[A-Za-z0-9+/=]+$/.test(id)
      ? `url("${id}")` : (wallpapers[id] || wallpapers.dusk)[1];
    dr.style.setProperty("--mc-paper", image);
  }

  function renderWallpaper(screen) {
    screen.innerHTML = appBarHtml("Duvar Kâğıdı") + `<div class="mc-v2-body">
      <div class="mc-papers">${Object.entries(wallpapers).map(([id,[name,fill]]) =>
        `<button type="button" data-paper="${id}"><span style="background:${fill}"></span>${name}</button>`).join("")}</div>
      <label class="mc-v2-btn mc-photo">Fotoğraf seç<input type="file" accept="image/*"></label>
      <button type="button" id="mc-migrate-wall" class="mc-v2-btn secondary" hidden>Bu cihazdaki eski fotoğrafı kaydet</button>
      <p class="mc-v2-muted">Seçimin sunucuda saklanır. Aynı sunucuya bağlı diğer cihazlarda telefonu yeniden açınca görünür.</p></div>`;
    bindAppBar(screen);
    const save = async value => {
      try {
        const r = await postJson("/__local_phone/wallpaper",{value});
        if (!r.ok) return toast(r.error);
        if (phoneState) phoneState.wallpaper = r.value;
        try { localStorage.setItem(wallpaperKey, r.value); } catch {}
        applyWallpaper(document.getElementById("mc-v2-phone-drawer"));
        openApp("home");
      } catch { toast("Kaydedilemedi. Bağlantıyı kontrol et."); }
    };
    try {
      const legacy = localStorage.getItem(wallpaperKey);
      const migrate = screen.querySelector("#mc-migrate-wall");
      if (legacy?.startsWith("data:image/jpeg;")) {
        migrate.hidden = false;
        migrate.onclick = () => save(legacy);
      }
    } catch {}
    screen.querySelectorAll("[data-paper]").forEach(b => b.onclick = () => save(b.dataset.paper));
    screen.querySelector("input").onchange = async ev => {
      const file = ev.target.files[0];
      if (!file) return;
      const url = URL.createObjectURL(file);
      try {
        const img = new Image();
        img.src = url;
        await img.decode();
        const canvas = document.createElement("canvas");
        canvas.width = 750;
        canvas.height = 1624;
        const zoom = Math.max(canvas.width / img.width, canvas.height / img.height);
        const w = img.width * zoom, h = img.height * zoom;
        canvas.getContext("2d").drawImage(img, (750 - w) / 2, (1624 - h) / 2, w, h);
        save(canvas.toDataURL("image/jpeg", 0.82));
      } catch { toast("Bu fotoğraf açılamadı."); }
      finally { URL.revokeObjectURL(url); }
    };
  }

  const glyphs = {
    onlyfans: '<circle cx="24" cy="30" r="16" fill="none" stroke="white" stroke-width="6"/><path d="M31 18Q39 6 53 9Q50 21 39 23L48 23Q44 31 36 31" fill="white"/><circle cx="24" cy="28" r="4.5" fill="white"/><path d="M24 30V36" stroke="white" stroke-width="4" stroke-linecap="round"/>',
    dating: '<path fill="white" d="M27 6c2 10-6 15-8 16 0-4-3-7-4-8-2 10-8 13-6 22 4 18 34 19 38-1C49 23 40 12 27 6Z"/><path fill="#ff426d" d="M28 42C9 30 23 23 28 30 34 23 47 30 28 42"/>',
    call: '<path fill="white" d="M14 8q4-1 5 2l4 10q1 3-5 6 4 9 12 12 4-6 6-5l10 4q4 2 0 8-3 6-12 3C21 44 10 33 7 19Q5 11 14 8"/>',
    sms: '<path fill="white" d="M15 40C-5 26 11 7 28 8c28 0 31 35 0 36l-6-1-12 5Z"/>',
    bank: '<rect x="7" y="13" width="42" height="30" rx="6" fill="#fff"/><path stroke="#096a55" stroke-width="6" d="M7 23h42"/><path stroke="#096a55" stroke-width="3" d="M13 35h11"/>',
    chrome: '<circle cx="28" cy="28" r="23" fill="#129bf5"/><circle cx="28" cy="28" r="20" fill="none" stroke="white" stroke-width="3" stroke-dasharray="1 2.14"/><path fill="#ff3b30" d="M42 14 31 31 25 25Z"/><path fill="white" d="M14 42 31 31 25 25Z"/>',
    world: '<circle cx="20" cy="20" r="11" fill="#ffda31"/><path fill="white" d="M15 43a9 9 0 0 1 1-18 13 13 0 0 1 25 2 8 8 0 0 1 0 16Z"/>',
    veste: '<path d="M20 10 7 17l5 11 6-3v21h20V25l6 3 5-11-13-7a8 8 0 0 1-16 0Z" fill="white"/>',
    mira: '<path d="m8 22 10-11h20l10 11L28 46ZM8 22h40M18 11l10 35 10-35M21 22l7-11 7 11" fill="none" stroke="white" stroke-width="2.5" stroke-linejoin="round"/>',
    volt: '<path d="M31 6 11 32h14l-2 18 22-29H30l5-15Z" fill="#142031"/>',
    air: '<path d="m7 28 18-8V9q3-7 6 0v11l18 8v5l-18-4v11l6 5v3l-9-2-9 2v-3l6-5V29L7 33Z" fill="white" transform="rotate(35 28 28)"/>',
    filem: '<path fill="white" d="M11 19h34l2 25q0 3-4 3H13q-4 0-4-3Z"/><path d="M20 21V16a8 8 0 0 1 16 0v5" fill="none" stroke="white" stroke-width="3"/>',
    assets: '<g stroke="white" fill="none" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><path d="M7 26 28 9l21 17M13 23v18h8M43 23v4"/><circle cx="29" cy="35" r="6"/><path d="m33 39 9 8 4-4m-8 0 3-3"/></g>',
    luma: '<path d="M16 42c-6-10 0-24 12-33 12 9 18 23 12 33-5 8-19 8-24 0ZM7 24q17 3 21 20Q32 27 49 24" fill="none" stroke="white" stroke-width="3" stroke-linejoin="round"/>',
    inventory: '<path d="m28 7 20 10v22L28 49 8 39V17Zm0 42V27L8 17m20 10 20-10M18 12l20 10v9" fill="none" stroke="white" stroke-width="3" stroke-linejoin="round"/>',
    psych: '<path fill="#ff315c" d="M28 47C-15 18 16-2 28 16 40-2 71 18 28 47"/>',
    notes: '<path stroke="#c5c5ca" d="M0 24h56M0 33h56M0 42h56"/>',
    wallpaper: '<circle cx="37" cy="18" r="6" fill="#ffdc68"/><path d="M4 46 20 19l10 16 7-7 15 18Z" fill="white"/>',
    ubereats: '<path d="M13 33a15 15 0 0 1 30 0Z" fill="white"/><rect x="10" y="36" width="36" height="4.5" rx="2.2" fill="white"/><circle cx="28" cy="15" r="3" fill="white"/><path d="M21 26c2-3 5-5 7-5" stroke="#06c167" stroke-width="2.5" stroke-linecap="round" fill="none"/>',
    uber: '<rect x="10" y="23" width="36" height="14" rx="5" fill="white"/><path d="M16 23l4-9h16l4 9Z" fill="white"/><circle cx="18" cy="38" r="4" fill="#111"/><circle cx="38" cy="38" r="4" fill="#111"/><rect x="20" y="17" width="16" height="5" rx="2" fill="#111"/>',
    hotsecret: '<path d="M28 46C12 35 8 24 14 16c4-5 11-4 14 2 3-6 10-7 14-2 6 8 2 19-14 30Z" fill="white"/><path d="M28 21c2 4 6 6 6 11a6 6 0 1 1-12 0c0-3 2-5 3-7 0 2 1 3 2 3 0-3 1-5 1-7Z" fill="#e11d48"/>',
    settings: '<g fill="none" stroke="#474851"><circle cx="28" cy="28" r="20" stroke-width="6" stroke-dasharray="3 2.24"/><circle cx="28" cy="28" r="16" stroke-width="4"/><circle cx="28" cy="28" r="11" stroke-dasharray="3 2.76" stroke-width="7"/><circle cx="28" cy="28" r="7" stroke-width="3"/></g>',
    agenda: '<rect x="10" y="13" width="36" height="33" rx="6" fill="white"/><rect x="10" y="13" width="36" height="10" rx="4" fill="#991b1b"/><circle cx="19" cy="12" r="3" fill="white"/><circle cx="37" cy="12" r="3" fill="white"/><rect x="16" y="29" width="7" height="6" rx="1.5" fill="#ea580c"/><rect x="25" y="29" width="7" height="6" rx="1.5" fill="#cbd5e1"/><rect x="34" y="29" width="6" height="6" rx="1.5" fill="#cbd5e1"/><rect x="16" y="37" width="7" height="5" rx="1.5" fill="#cbd5e1"/>',
    velvet: '<path d="M12 18l8 8 8-12 8 12 8-8-4 24H16L12 18Z" fill="white"/><circle cx="28" cy="34" r="3.2" fill="#be123c"/>',
    afterdark: '<path d="M35 12a16 16 0 1 0 9 29 13 13 0 1 1-9-29Z" fill="white"/><circle cx="37" cy="18" r="2.6" fill="#fde047"/><circle cx="43" cy="25" r="1.8" fill="#fde047"/>',
    vault: '<rect x="13" y="25" width="30" height="22" rx="6" fill="white"/><path d="M19 25v-6a9 9 0 0 1 18 0v6" fill="none" stroke="white" stroke-width="4" stroke-linecap="round"/><circle cx="28" cy="35" r="3.2" fill="#0f172a"/><path d="M28 38v4" stroke="#0f172a" stroke-width="2.5" stroke-linecap="round"/>',
  };

  let homePage = 0;
  function renderHomeScreen(screen) {
    const ph = phoneState || {};
    const w = v2State?.world || {};
    const date = ph.story_date || w.date;
    const validDate = /^\d{4}-\d{2}-\d{2}$/.test(String(date || ""));
    const day = validDate ? new Date(date + "T12:00").toLocaleDateString("tr-TR", {day:"numeric", month:"long"}) : "Bugün";
    const eatsCount = uberEatsView.cart.reduce((s, x) => s + x.qty, 0) ||
      (ph.uber?.eats_orders || []).filter(o => o.status === "Yolda").length;
    const hsBadge = hotSecretView.cart.reduce((s, x) => s + x.qty, 0) ||
      (ph.hotsecret?.pending_orders || 0);
    const app = (id, label, badge) => `<button type="button" class="mc-ios-app-btn" data-open-app="${id}" aria-label="${label}">
      <span class="mc-ios-icon ico-${id}"><svg aria-hidden="true" viewBox="0 0 56 56">${glyphs[id]}</svg>
      ${badge ? `<span class="mc-ios-badge-dot">${esc(badge)}</span>` : ""}</span>
      <span class="mc-ios-app-lbl">${label}</span></button>`;
    screen.innerHTML = `<div class="mc-ios-home-wrap">
      ${(ph.flights || []).filter(t => t.due).map(t =>
        `<button class="mc-air-alert" type="button" data-open-app="air">${esc(airMessage(t))}</button>`).join("")}
      <div class="mc-widget-pair">
        <button type="button" data-open-app="world"><span>${esc(ph.story_weekday || "Bugün")}</span>
          <strong>${esc(ph.story_time || w.time || "19:30")}</strong><span>${esc(day)}</span></button>
        <button type="button" data-open-app="world"><span>${esc(ph.story_location || w.location || "Dünya")}</span>
          <svg viewBox="0 0 56 56">${glyphs.world}</svg><span>${esc(ph.story_weather || w.weather || "Açık")}</span></button>
      </div>
      <div class="mc-home-pages">
        <div class="mc-ios-grid">
          ${app("world","Dünya")}${app("psych","İlişkiler")}${app("notes","Notlar")}${app("settings","Ayarlar")}
          ${app("dating","Tinder",datingInbox(ph).unread)}${app("hotsecret","HotSecret",hsBadge || "")}${app("onlyfans","OnlyFans",ph.onlyfans?.unread)}${app("inventory","Envanter")}
          ${["filem","veste","mira","volt"].map(id => app(id,stores[id][0],(ph.shop?.cart || []).filter(i=>i.store===id).length)).join("")}
          ${app("assets","Rota")}${app("ubereats","Uber Eats",eatsCount || "")}${app("uber","Uber",ph.uber?.active_ride ? "●" : "")}${app("air","MeirAir",(ph.flights || []).filter(t => t.due).length)}
        </div>
        <div class="mc-ios-grid">
          ${app("velvet","Velvet",ph.velvet?.active_count || "")}${app("afterdark","AfterDark",ph.afterdark?.active_count || "")}${app("vault","Kasa",ph.vault?.count || "")}${app("agenda","Ajanda",ph.agenda_due_count || "")}
          ${app("wallpaper","Duvar Kâğıdı")}${app("luma","Luma",(ph.shop?.cart || []).filter(i=>i.store==="luma").length)}
        </div>
      </div>
      <div class="mc-page-dots" aria-label="Ana ekran sayfaları">
        <button type="button" aria-label="İlk sayfa"></button><button type="button" aria-label="İkinci sayfa"></button>
      </div></div>
      <div class="mc-ios-dock">${app("call","Telefon",ph.calls?.active ? "●" : "")}${app("sms","Mesajlar",ph.unread_total)}
        ${app("chrome","Safari")}${app("bank","Banka")}</div>`;
    const pages = screen.querySelector(".mc-home-pages");
    const dots = screen.querySelectorAll(".mc-page-dots button");
    const show = index => {
      homePage = index;
      pages.style.setProperty("--page", index);
      Array.from(pages.children).forEach((grid,i) => { grid.inert = i !== index; });
      dots.forEach((b,i) => b.setAttribute("aria-pressed",String(i === index)));
    };
    show(homePage);
    dots.forEach((b,i) => b.onclick = () => show(i));
    let start, moved = false;
    pages.onpointerdown = e => { moved = false; start = [e.clientX,e.clientY]; };
    pages.onpointermove = e => {
      if (!start || moved) return;
      const dx = e.clientX - start[0], dy = e.clientY - start[1];
      if (Math.abs(dx) > 45 && Math.abs(dx) > 1.4 * Math.abs(dy)) {
        moved = true;
        show(1-homePage);
      }
    };
    pages.onpointerup = pages.onpointercancel = () => { start = null; };
    pages.addEventListener("click", e => {
      if (moved && e.detail) { e.stopPropagation(); e.preventDefault(); }
      moved = false;
    },true);
    screen.querySelectorAll("[data-open-app]").forEach(el => el.onclick = () => {
      const id = el.dataset.openApp;
      openApp(id);
    });
  }

  async function phoneAction(button, path, data, message) {
    if (!selectedConvId || button.disabled) return;
    button.disabled = true;
    try {
      const res = await postJson("/__local_phone/" + path, {conv_id:selectedConvId, ...data});
      if (!res?.ok) return toast(res?.error || "İşlem tamamlanamadı.");
      if (res.rulebook_snapshot) pushRulebookSnapshotToHud(res.target_message_id, res.rulebook_snapshot);
      if (path === "shop/product") { shopBrand = shopGroup = ""; shopCategory = "Tümü"; shopSearchResults = null; shopQuery = ""; }
      toast(message);
      await loadAllData(false);
    } catch { toast("Bağlantı kesildi. İşlemi kontrol et."); }
    finally { button.disabled = false; }
  }

  function newRota() {
    return {tab:"home",code:"TR",city:"",q:"",condition:"new",brand:"",offset:0,custom:"",colors:{}};
  }
  let rotaView = newRota(), rotaMeta, rotaSeq = 0;
  async function rotaGet(opts) {
    const params = new URLSearchParams({...opts,conv_id:selectedConvId,active_msg_id:phoneState?.active_message_id || ""});
    const result = await apiJson("/__local_phone/rota?" + params);
    if (!result.ok) throw new Error(result.error || "İlanlar yüklenemedi.");
    return result;
  }

  async function renderAssets(screen) {
    const seq = ++rotaSeq, v = rotaView, cid = selectedConvId;
    const valid = () => seq === rotaSeq && activeApp === "assets" && cid === selectedConvId;
    const {bank,shop} = phoneState || {};
    const isCar = v.tab === "car";
    const header = appBarHtml("Rota");
    screen.innerHTML = header + '<div class="mc-v2-body">İlanlar yükleniyor…</div>';
    bindAppBar(screen);
    if (!cid) {
      screen.querySelector(".mc-v2-body").textContent = "İlanları görmek için bir sohbet aç.";
      return;
    }
    try {
      const [meta,result] = await Promise.all([rotaMeta || rotaGet({tab:"meta"}),
        rotaGet({tab:v.tab,code:v.code,brand:v.brand,q:isCar?v.q:v.city,
          condition:v.condition,offset:v.offset,custom:isCar?v.custom:""})]);
      if (!valid()) return;
      rotaMeta = meta;
      const [country,iso,rate,capital] = meta.countries[v.code];
      const options = (values,current) => values.map(([k,name]) =>
        `<option value="${esc(k)}"${k===current?" selected":""}>${esc(name)}</option>`).join("");
      const list = Object.entries(meta.countries).map(([k,r])=>[k,r[0]]).sort((a,b)=>a[1].localeCompare(b[1],"tr"));
      const brandList = [["","Tüm markalar"],...meta.brands.map(n=>[n,n])];
      const rows = result.items.map((it,n)=>{
        const owned = shop.inventory.some(i=>i.listing_id===it.id);
        const selected = v.colors[it.id] || it.color;
        const price = fmtMoney(it.local_price,it.local_currency);
        const details = it.condition === "new" ? it.desc.split(" · ").slice(0,3).join(" · ") : it.desc;
        return `<article class="mc-rota-card">
          ${productPhoto(it)}
          <div><b>${esc(it.name)}</b><small>${esc(country)} · ${esc(details)}</small>
            ${it.condition === "new" ? `<select class="mc-v2-select" aria-label="Araç rengi" data-color="${n}">
              ${options(meta.colors.map(c=>[c,c]),selected)}</select>` : ""}
            <strong>${esc(price)}</strong>
            <small>Ödenecek · ${esc(fmtMoney(it.price,it.currency))}</small>
            <button class="mc-v2-btn" data-buy="${n}" type="button" ${owned?"disabled":""}>${owned?"Envanterde":"Satın al"}</button>
          </div></article>`;
      }).join("");
      const pager = result.total>24 ? `<div class="mc-v2-row">
        <button class="mc-v2-btn secondary" id="rt-prev" ${v.offset===0?"disabled":""}>‹ Önceki</button>
        <span>${v.offset/24+1} / ${Math.ceil(result.total/24)}</span>
        <button class="mc-v2-btn secondary" id="rt-next" ${v.offset+24>=result.total?"disabled":""}>Sonraki ›</button></div>` : "";
      screen.innerHTML = header+`<div class="mc-v2-body mc-rota">
        <div class="mc-rota-head"><svg viewBox="0 0 56 56">${glyphs.assets}</svg><div><b>Rota</b><small>Ev ve araç</small></div>
          <strong>${esc(fmtMoney(bank.balance,bank.currency))}</strong></div>
        <div class="mc-ios-seg">
          <button type="button" data-rt="home" class="${isCar?"":"active"}">Evler</button>
          <button type="button" data-rt="car" class="${isCar?"active":""}">Araçlar</button></div>
        <select class="mc-v2-select" id="rt-country" aria-label="Ülke">${options(list,v.code)}</select>
        ${isCar?`<div class="mc-pickers">
          <select class="mc-v2-select" id="rt-condition" aria-label="Durum">${options([["new","Sıfır"],["used","İkinci el"]],v.condition)}</select>
          <select class="mc-v2-select" id="rt-brand" aria-label="Marka">${options(brandList,v.brand)}</select></div>`:""}
        <div class="mc-shop-tools"><input class="mc-v2-input" type="search" id="rt-q" maxlength="70" autocomplete="off"
          value="${esc(isCar?v.q:v.city)}" placeholder="${isCar?"Marka veya model":esc(capital)}">
          <button class="mc-v2-btn" id="rt-search">${isCar?"Ara":"Şehir seç"}</button></div>
        <div id="rt-options" hidden></div>
        ${isCar ? `<details><summary>Listede olmayan araç</summary>
          <input class="mc-v2-input" id="rt-other-brand" maxlength="45" placeholder="Marka" value="${esc(v.custom)}">
          <input class="mc-v2-input" id="rt-other-model" maxlength="45" placeholder="Model" value="${esc(v.custom?v.q:"")}">
          <button class="mc-v2-btn" id="rt-custom">İlan oluştur</button></details>` : ""}
        <small>${result.total ?? result.items.length} ilan · ${esc(iso)} · Hikâye fiyatları</small>
        <small>${isCar?'Seçilen renk envantere işlenir. Fotoğraftaki yıl ve renk farklı olabilir. <a href="https://vehiclesdb.com" rel="noreferrer" target="_blank">Vehicle data by VehiclesDB</a>':'Ev fotoğrafları temsilidir. Şehrini listede bulamazsan adını yazıp seçebilirsin. <a href="https://github.com/lutangar/cities.json" rel="noreferrer" target="_blank">GeoNames</a>'}</small>
        ${paymentOptions()}
        ${rows || '<p>Bu filtrelere uygun ilan yok.</p>'}${pager}
        </div>`;
      bindAppBar(screen);
      const find = id => screen.querySelector("#rt-"+id);
      const update = changes => { Object.assign(v,{offset:0},changes); render(); };
      screen.querySelectorAll("[data-rt]").forEach(b=>b.onclick=()=>update({tab:b.dataset.rt,custom:"",q:""}));
      find("country").onchange = e=>update({code:e.target.value,city:""});
      const q = find("q");
      const search = () => update(isCar?{q:q.value.trim(),custom:""}:{city:q.value.trim()});
      find("search").onclick = search;
      q.onkeydown = e=>{ if(e.key==="Enter") { e.preventDefault(); search(); } };
      if (isCar) {
        find("condition").onchange = e=>update({condition:e.target.value});
        find("brand").onchange = e=>update({brand:e.target.value,q:"",custom:""});
        find("custom").onclick = () => {
          const custom = find("other-brand").value.trim(), model = find("other-model").value.trim();
          if (!custom || !model || /[|:<>[\]{}]/.test(custom+model)) return toast("Marka ve model gir.");
          update({custom,q:model,brand:""});
        };
        if (find("next")) {
          find("prev").onclick = ()=>update({offset:v.offset-24});
          find("next").onclick = ()=>update({offset:v.offset+24});
        }
      } else {
        const box=find("options");
        let timer;
        q.oninput = q.onfocus = () => {
          clearTimeout(timer);
          const text=q.value.trim();
          timer=setTimeout(async()=>{
            try {
              const data=await rotaGet({tab:"cities",code:v.code,q:text});
              if (!valid() || text!==q.value.trim()) return;
              box.hidden=!data.cities.length;
              box.innerHTML=data.cities.map(c=>`<button type="button">${esc(c)}</button>`).join("");
              box.querySelectorAll("button").forEach(b=>b.onclick=()=>update({city:b.textContent}));
            } catch { box.hidden=true; }
          },170);
        };
        q.onblur=()=>setTimeout(()=>{box.hidden=true;},250);
      }
      screen.querySelectorAll("[data-color]").forEach(s=>s.onchange=()=>{
        v.colors[result.items[s.dataset.color].id]=s.value;
      });
      bindProductPhotos(screen);
      screen.querySelectorAll("[data-buy]").forEach(b=>b.onclick=()=>{
        const it=result.items[b.dataset.buy], color=v.colors[it.id] || it.color;
        const payment = paymentData(screen);
        if (!payment.payment) return toast("Ödeme yöntemini seç.");
        const source = payment.payment === "credit" ? "•••• " + payment.card_last4 + " ile" : "ana hesaptan";
        if (confirm(`${it.name}${color?" · "+color:""} için ${source} ${fmtMoney(it.price,it.currency)} ödensin mi?`))
          phoneAction(b,"shop/checkout",{...payment,listing_id:it.id,price:it.price,currency:it.currency,color},"Envantere eklendi.");
      });
    } catch(e) {
      if (!valid()) return;
      screen.innerHTML = header+`<div class="mc-v2-body">${esc(e.message)}<button class="mc-v2-btn">Tekrar dene</button></div>`;
      bindAppBar(screen);
      screen.querySelector(".mc-v2-body button").onclick=()=>{rotaView=newRota();render();};
    }
  }

  /* ==================== APP 0.5: TELEFON (Yazılı Arama — Sesli Değil) ==================== */
  function fmtCallDuration(sec) {
    const s = Math.max(0, Math.floor(Number(sec || 0)));
    const mm = String(Math.floor(s / 60)).padStart(2, "0");
    const ss = String(s % 60).padStart(2, "0");
    return mm + ":" + ss;
  }

  function startCallTimer(startedAtMs) {
    if (callTimerInterval) { clearInterval(callTimerInterval); callTimerInterval = null; }
    callTimerInterval = setInterval(() => {
      const el = document.getElementById("mc-call-live-timer");
      if (!el) {
        clearInterval(callTimerInterval);
        callTimerInterval = null;
        return;
      }
      const sec = Math.max(0, Math.floor((Date.now() - Number(startedAtMs || Date.now())) / 1000));
      el.textContent = fmtCallDuration(sec) + " · Yazılı Görüşme";
    }, 1000);
  }

  async function initiateWrittenCall(contactName, phoneNumber) {
    if (callDialing) return;
    if (!contactName && !phoneNumber) { toast("Aranacak kişi veya numara girin."); return; }
    callDialing = true;
    activeApp = "call";
    render();
    try {
      const res = await postJson("/__local_phone/call/start", {
        conv_id: selectedConvId,
        contact: contactName || "",
        number: phoneNumber || "",
      });
      callDialing = false;
      if (res && res.ok && res.call) {
        if (!phoneState.calls) phoneState.calls = { active: null, history: [] };
        phoneState.calls.active = res.call;
        callDialValue = "";
        render();
        loadAllData(false);
      } else {
        toast((res && res.error) || "Arama başlatılamadı.");
        render();
      }
    } catch (e) {
      callDialing = false;
      toast("Bağlantı hatası: " + e.message);
      render();
    }
  }

  function renderCallApp(screen) {
    const callsObj = (phoneState && phoneState.calls) || { active: null, history: [] };
    const activeCall = callsObj.active;
    const history = (callsObj.history || []).slice().reverse();
    const contacts = (phoneState && phoneState.contacts) || [];
    const services = (phoneState && phoneState.service_lines) || [
      { id: "svc-police", name: "Polis İmdat (155 / 112)", number: "155", role: "Acil Polis Çağrı Hattı", emoji: "🚨", is_emergency: true },
      { id: "svc-ambulance", name: "Acil Ambulans (112)", number: "112", role: "Acil Sağlık & Kurtarma", emoji: "🚑", is_emergency: true },
      { id: "svc-taxi", name: "Özel Şoför / Taksi", number: "444 0 829", role: "7/24 Ulaşım & Transfer", emoji: "🚕", is_emergency: false },
      { id: "svc-security", name: "Güvenlik / Resepsiyon", number: "0212 555 0911", role: "Site / Otel Güvenliği", emoji: "🛡️", is_emergency: true },
    ];

    if (callDialing) {
      screen.innerHTML = appBarHtml("Aranıyor...") +
        '<div class="mc-call-ringing">' +
        '  <div class="mc-call-pulse">📞</div>' +
        '  <div class="mc-call-ring-title">Hat Bağlanıyor...</div>' +
        '  <div class="mc-v2-muted">Karşı taraf telefonu açtığında yazılı konuşma başlayacak.</div>' +
        '</div>';
      bindAppBar(screen);
      return;
    }

    // LIVE ACTIVE WRITTEN PHONE CALL VIEW
    if (activeCall && typeof activeCall === "object") {
      const tr = activeCall.transcript || [];
      const elapsedSec = Math.max(0, Math.floor((Date.now() - Number(activeCall.started_at || Date.now())) / 1000));
      let avSrc = String(activeCall.avatar_url || "").trim();
      if (avSrc && !/^https?:\/\/|^\//i.test(avSrc)) avSrc = "/" + avSrc.replace(/^\/+/, "");
      const avHtml = avSrc
        ? '<img src="' + esc(avSrc) + '" alt="" onerror="this.remove()">'
        : esc(activeCall.emoji || "📞");

      const linesHtml = tr.map((t) => {
        const isU = t.from === "user";
        return '<div class="mc-call-bubble ' + (isU ? 'user' : 'npc') + '">' +
          '<div class="mc-call-spk">' + esc(isU ? ((phoneState && phoneState.user_name) || "Sen") : (t.speaker || activeCall.contact)) + '</div>' +
          '<div>' + esc(t.text) + '</div>' +
          '<div class="mc-sms-ts">' + esc(t.story_time || "") + '</div>' +
          '</div>';
      }).join("") + (callSending ? '<div class="mc-call-bubble npc" style="opacity:0.75">••• konuşuyor...</div>' : '');

      screen.innerHTML = appBarHtml(
        "Görüşmede",
        '<button type="button" class="mc-ios-appact" id="mc-call-to-chat" title="Konuşmayı ana hikâyeye aktar">↩ Hikâye</button>'
      ) +
        '<div class="mc-call-live-head' + (activeCall.is_emergency ? ' is-emerg' : '') + '">' +
        '  <div class="mc-call-av">' + avHtml + '</div>' +
        '  <div class="mc-call-meta">' +
        '    <div class="mc-call-name">' + esc(activeCall.contact) + '</div>' +
        '    <div class="mc-call-sub">' + esc(activeCall.number || activeCall.role || "") + '</div>' +
        '    <div class="mc-call-status"><span class="mc-call-dot"></span><span id="mc-call-live-timer">' + esc(fmtCallDuration(elapsedSec)) + ' · Yazılı Görüşme</span></div>' +
        '  </div>' +
        '  <button type="button" class="mc-call-hangup-btn" id="mc-call-hangup" title="Aramayı Kapat">📵</button>' +
        '</div>' +
        '<div class="mc-call-transcript" id="mc-call-transcript">' + linesHtml + '</div>' +
        '<div class="mc-sms-composer">' +
        '  <input class="mc-v2-input" id="mc-call-input" placeholder="Telefonda söyleyeceğin sözü yaz..."' + (callSending ? ' disabled' : '') + '>' +
        '  <button type="button" class="mc-call-send-btn" id="mc-call-send"' + (callSending ? ' disabled' : '') + '>↑</button>' +
        '</div>';
      bindAppBar(screen);
      startCallTimer(activeCall.started_at);

      const trEl = screen.querySelector("#mc-call-transcript");
      if (trEl) trEl.scrollTop = trEl.scrollHeight;

      const doSpeak = async () => {
        if (callSending) return;
        const inp = screen.querySelector("#mc-call-input");
        const txt = (inp ? inp.value : "").trim();
        if (!txt) return;
        callSending = true;
        activeCall.transcript.push({
          from: "user",
          speaker: (phoneState && phoneState.user_name) || "Sen",
          text: txt,
          story_time: (phoneState && phoneState.story_time) || "",
        });
        render();
        try {
          const res = await postJson("/__local_phone/call/speak", { conv_id: selectedConvId, text: txt });
          callSending = false;
          if (res && res.ok && res.call) {
            phoneState.calls.active = res.call;
            if (v2State && res.psych) v2State.psych = res.psych;
            render();
            loadAllData(false);
          } else {
            toast((res && res.error) || "Yanıt alınamadı.");
            render();
          }
        } catch (e) {
          callSending = false;
          toast("Bağlantı hatası: " + e.message);
          render();
        }
      };

      screen.querySelector("#mc-call-send").addEventListener("click", doSpeak);
      screen.querySelector("#mc-call-input").addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" && !ev.shiftKey) { ev.preventDefault(); doSpeak(); }
      });
      screen.querySelector("#mc-call-hangup").addEventListener("click", async () => {
        const res = await postJson("/__local_phone/call/end", { conv_id: selectedConvId });
        if (res && res.ok) {
          if (callTimerInterval) { clearInterval(callTimerInterval); callTimerInterval = null; }
          phoneState.calls.active = null;
          if (res.history) phoneState.calls.history = res.history;
          toast("Arama sonlandırıldı ve hikâye hafızasına işlendi.");
          callTab = "recents";
          render();
          loadAllData(false);
        } else toast((res && res.error) || "Kapatılamadı.");
      });
      screen.querySelector("#mc-call-to-chat").addEventListener("click", () => {
        const lastNpc = tr.slice().reverse().find((x) => x.from === "npc");
        const lastUsr = tr.slice().reverse().find((x) => x.from === "user");
        const line = activeCall.is_emergency
          ? `*Telefonda ${activeCall.contact} ile konuştu${lastUsr ? ` ("${lastUsr.text.slice(0, 90)}")` : ""} — hattın diğer ucundan ekip yönlendirildiği bildirildi.*`
          : `*Telefonda ${activeCall.contact} ile görüşüyordu${lastNpc ? ` (${activeCall.contact}: ${lastNpc.text.slice(0, 100)})` : ""}.*`;
        injectChatText(line);
      });
      return;
    }

    if (callTimerInterval) { clearInterval(callTimerInterval); callTimerInterval = null; }

    // IDLE PHONE APP (3 TABS: KİŞİLER | KLAVYE | SON ARAMALAR)
    let tabHtml = "";
    if (callTab === "keypad") {
      const keys = [
        ["1", ""], ["2", "ABC"], ["3", "DEF"],
        ["4", "GHI"], ["5", "JKL"], ["6", "MNO"],
        ["7", "PQRS"], ["8", "TUV"], ["9", "WXYZ"],
        ["*", ""], ["0", "+"], ["#", ""],
      ];
      tabHtml = [
        '<div class="mc-dial-wrap">',
        '  <div class="mc-dial-display" id="mc-dial-disp">' + esc(callDialValue || "Numara çevir") + '</div>',
        '  <div class="mc-dial-quick">',
        '    <button type="button" class="mc-v2-chip mc-dial-qbtn" data-num="155">🚨 155 Polis</button>',
        '    <button type="button" class="mc-v2-chip mc-dial-qbtn" data-num="112">🚑 112 Acil</button>',
        '    <button type="button" class="mc-v2-chip mc-dial-qbtn" data-num="4440829">🚕 Taksi</button>',
        '  </div>',
        '  <div class="mc-dial-grid">',
        keys.map(([d, sub]) =>
          '<button type="button" class="mc-dial-key" data-digit="' + d + '"><span>' + d + '</span><small>' + sub + '</small></button>'
        ).join(""),
        '  </div>',
        '  <div class="mc-dial-actions">',
        '    <button type="button" class="mc-dial-clear" id="mc-dial-clear" title="Temizle">C</button>',
        '    <button type="button" class="mc-dial-call-btn" id="mc-dial-go" title="Yazılı Arama Başlat">📞</button>',
        '    <button type="button" class="mc-dial-back" id="mc-dial-back" title="Sil">⌫</button>',
        '  </div>',
        '</div>',
      ].join("");
    } else if (callTab === "recents") {
      tabHtml = history.length
        ? history.map((h) => {
            const isExp = callExpandedHistoryId === h.call_id;
            const trRows = isExp
              ? '<div class="mc-call-hist-tr">' +
                (h.transcript || []).map((t) =>
                  '<div><strong>' + esc(t.speaker || (t.from === "user" ? "Sen" : h.contact)) + ':</strong> ' + esc(t.text) + '</div>'
                ).join("") +
                '</div>'
              : "";
            return '<div class="mc-v2-card">' +
              '  <div class="mc-call-row-top">' +
              '    <div style="min-width:0">' +
              '      <div style="font-weight:700;font-size:13px">' + esc(h.emoji || "📞") + ' ' + esc(h.contact) + '</div>' +
              '      <div class="mc-v2-muted">' + esc(h.story_time || "") + ' · ' + esc(fmtCallDuration(h.duration_sec)) + ' · ' + esc(h.number || "") + '</div>' +
              '    </div>' +
              '    <button type="button" class="mc-call-mini-btn mc-call-start-btn" data-cname="' + esc(h.contact) + '" data-cnum="' + esc(h.number || "") + '" title="Tekrar Ara">📞</button>' +
              '  </div>' +
              '  <div class="mc-v2-muted" style="margin-top:6px;color:#d4d4d8">' + esc(h.summary || "") + '</div>' +
              trRows +
              '  <div class="mc-v2-btn-row" style="margin-top:6px">' +
              '    <button type="button" class="mc-v2-btn secondary mc-call-toggle-tr" data-cid="' + esc(h.call_id) + '" style="padding:4px 8px;font-size:11px">' + (isExp ? 'Gizle' : '📜 Döküm') + '</button>' +
              '    <button type="button" class="mc-v2-btn secondary mc-call-inject-hist" data-cname="' + esc(h.contact) + '" data-sum="' + esc(h.summary || "") + '" style="padding:4px 8px;font-size:11px">↩ Hikâyeye Aktar</button>' +
              '  </div>' +
              '</div>';
          }).join("")
        : '<div class="mc-v2-card"><p class="mc-v2-muted">Henüz arama kaydı yok. Kişiler veya Klavye sekmesinden yazılı arama başlatabilirsin.</p></div>';
    } else {
      const charRows = contacts.length
        ? contacts.map((c) => {
            let avSrc = String(c.avatar_url || "").trim();
            if (avSrc && !/^https?:\/\/|^\//i.test(avSrc)) avSrc = "/" + avSrc.replace(/^\/+/, "");
            const match = phoneState.dating?.matches.find(p => p.name === c.name);
            const av = match && !c.personal_photo ? datingPhoto(match) : avSrc ? '<img src="' + esc(avSrc) + '" alt="" onerror="this.remove()">' : esc(c.emoji || "👤");
            return '<div class="mc-call-contact-row">' +
              '<div class="mc-sms-av">' + av + '</div>' +
              '<div class="mc-sms-info">' +
              '  <div class="mc-sms-name"><span>' + esc(c.name) + '</span></div>' +
              '  <div class="mc-sms-prev">' + esc(c.phone_number || c.role || "") + '</div>' +
              '</div>' +
              '<button type="button" class="mc-edit-person" data-edit-person="' + esc(c.name) + '" aria-label="' + esc(c.name) + ' düzenle">•••</button>' +
              '<button type="button" class="mc-call-mini-btn mc-call-start-btn" data-cname="' + esc(c.name) + '" data-cnum="' + esc(c.phone_number || "") + '" title="Yazılı Ara">📞 Ara</button>' +
              '</div>';
          }).join("")
        : '<div class="mc-v2-card"><p class="mc-v2-muted">Rehberde karakter yok. Mesajlar uygulamasından + Kişi ekleyebilir veya Klavye ile doğrudan numara çevirebilirsin.</p></div>';

      const svcRows = services.map((s) =>
        '<div class="mc-call-contact-row">' +
        '<div class="mc-sms-av" style="background:' + (s.is_emergency ? 'rgba(239,68,68,0.22)' : 'rgba(16,185,129,0.2)') + '">' + esc(s.emoji || "📞") + '</div>' +
        '<div class="mc-sms-info">' +
        '  <div class="mc-sms-name"><span>' + esc(s.name) + '</span></div>' +
        '  <div class="mc-sms-prev">' + esc(s.number + ' · ' + (s.role || '')) + '</div>' +
        '</div>' +
        '<button type="button" class="mc-call-mini-btn' + (s.is_emergency ? ' emerg' : '') + ' mc-call-start-btn" data-cname="' + esc(s.name) + '" data-cnum="' + esc(s.number) + '">📞 Ara</button>' +
        '</div>'
      ).join("");

      tabHtml =
        '<div class="mc-v2-card" style="padding:10px 10px 4px"><h4>🚨 Acil & Servis Hatları (Yazılı Görüşme)</h4>' + svcRows + '</div>' +
        '<div class="mc-v2-card" style="padding:10px 10px 4px"><h4>👥 Hikâye Rehberi</h4>' + charRows + '</div>';
    }

    screen.innerHTML = appBarHtml("Telefon") +
      '<div class="mc-v2-body">' +
      '  <div class="mc-ios-seg">' +
      '    <button type="button" data-calltab="contacts" class="' + (callTab === "contacts" ? "active" : "") + '">👥 Kişiler</button>' +
      '    <button type="button" data-calltab="keypad" class="' + (callTab === "keypad" ? "active" : "") + '">⌨️ Klavye</button>' +
      '    <button type="button" data-calltab="recents" class="' + (callTab === "recents" ? "active" : "") + '">🕘 Son (' + history.length + ')</button>' +
      '  </div>' +
      tabHtml +
      '</div>';
    bindAppBar(screen);

    screen.querySelectorAll("[data-edit-person]").forEach(b => b.onclick = () => {
      const name = b.dataset.editPerson;
      const person = contacts.find(c => c.name === name);
      const row = b.closest(".mc-call-contact-row");
      const previous = screen.querySelector(".mc-person-editor");
      if (previous) {
        const same = previous.previousElementSibling === row;
        previous.parentNode.removeChild(previous);
        if (same) return;
      }
      const editor = document.createElement("div");
      editor.className = "mc-person-editor";
      editor.innerHTML = `<label class="mc-v2-btn mc-photo">Fotoğraf seç<input type="file" accept="image/*"></label>
        ${person.personal_photo ? '<button class="mc-v2-btn secondary" data-clear>Fotoğrafı kaldır</button>' : ""}
        <button class="mc-v2-btn danger" data-remove>Kişiyi kaldır</button>`;
      row.after(editor);
      const cid = selectedConvId;
      editor.querySelector("input").onchange = async e => {
        const file = e.target.files[0];
        if (!file) return;
        const url = URL.createObjectURL(file);
        try {
          const img = new Image(); img.src = url; await img.decode();
          const canvas = document.createElement("canvas");
          canvas.width = canvas.height = 400;
          const size = Math.min(img.width,img.height);
          canvas.getContext("2d").drawImage(img,(img.width-size)/2,(img.height-size)/2,size,size,0,0,400,400);
          if (cid === selectedConvId) await phoneAction(b,"contacts/edit",{name,value:canvas.toDataURL("image/jpeg",.84)},"Fotoğraf kaydedildi.");
        } catch { toast("Bu fotoğraf açılamadı."); }
        finally { URL.revokeObjectURL(url); }
      };
      const clear = editor.querySelector("[data-clear]");
      if (clear) clear.onclick = () => phoneAction(clear,"contacts/edit",{name,value:""},"Fotoğraf kaldırıldı.");
      editor.querySelector("[data-remove]").onclick = () => {
        if (window.confirm(name + " rehberden kaldırılsın mı? Mesaj geçmişi ve hikâye korunur."))
          phoneAction(b,"contacts/edit",{name,remove:true},"Kişi kaldırıldı.");
      };
    });
    screen.querySelectorAll("[data-calltab]").forEach((b) => {
      b.addEventListener("click", () => { callTab = b.getAttribute("data-calltab"); render(); });
    });
    screen.querySelectorAll(".mc-call-start-btn").forEach((b) => {
      b.addEventListener("click", () => initiateWrittenCall(b.getAttribute("data-cname"), b.getAttribute("data-cnum")));
    });
    screen.querySelectorAll(".mc-dial-key").forEach((b) => {
      b.addEventListener("click", () => {
        if (callDialValue.length < 18) {
          callDialValue += b.getAttribute("data-digit") || "";
          const disp = screen.querySelector("#mc-dial-disp");
          if (disp) disp.textContent = callDialValue || "Numara çevir";
        }
      });
    });
    screen.querySelectorAll(".mc-dial-qbtn").forEach((b) => {
      b.addEventListener("click", () => {
        callDialValue = b.getAttribute("data-num") || "";
        initiateWrittenCall("", callDialValue);
      });
    });
    const dClr = screen.querySelector("#mc-dial-clear");
    if (dClr) dClr.addEventListener("click", () => { callDialValue = ""; render(); });
    const dBk = screen.querySelector("#mc-dial-back");
    if (dBk) dBk.addEventListener("click", () => { callDialValue = callDialValue.slice(0, -1); render(); });
    const dGo = screen.querySelector("#mc-dial-go");
    if (dGo) dGo.addEventListener("click", () => initiateWrittenCall("", callDialValue));

    screen.querySelectorAll(".mc-call-toggle-tr").forEach((b) => {
      b.addEventListener("click", () => {
        const id = b.getAttribute("data-cid");
        callExpandedHistoryId = (callExpandedHistoryId === id) ? "" : id;
        render();
      });
    });
    screen.querySelectorAll(".mc-call-inject-hist").forEach((b) => {
      b.addEventListener("click", () => {
        const cn = b.getAttribute("data-cname") || "Kişi";
        const sm = b.getAttribute("data-sum") || "";
        injectChatText(`*${cn} ile yaptığı telefon görüşmesini kapattı (${sm.slice(0, 120)}).*`);
      });
    });
  }

  /* ==================== OnlyFans ==================== */
  const newCreatorView = () => ({tab:"feed", handle:"", drafts:new Map(), mediaMode:"", profileDraft:null, deleteArm:"", busy:false});
  let creator = newCreatorView();

  const savedPhoto = url => /^\/uploads\/[a-zA-Z0-9_-]+\.(?:jpg|jpeg|webp|png)$/i.test(url) ? url : "";
  const ofAvatarKey = cid => `meirchat.of.avatar.v1:${cid || ""}`;
  function getOfAvatar(cid) {
    if (phoneState?.conversation_id === cid && phoneState.photos?.onlyfans != null) return savedPhoto(phoneState.photos.onlyfans);
    try {
      const v = localStorage.getItem(ofAvatarKey(cid)) || "";
      return /^data:image\/(?:jpeg|png|webp);base64,[A-Za-z0-9+/=]+$/.test(v) ? v : "";
    } catch { return ""; }
  }
  async function saveProfilePhoto(cid, key, value) {
    if (cid !== selectedConvId) return;
    try {
      const r = await postJson("/__local_phone/photos/save",{conv_id:cid,key,value});
      if (!r.ok) return toast(r.error);
      if (phoneState?.conversation_id !== cid) return;
      phoneState.photos = r.photos;
      try { localStorage.removeItem(key === "dating" ? datingPhotoKey(cid) : ofAvatarKey(cid)); } catch {}
      render();
    } catch { toast("Profil fotoğrafı kaydedilemedi."); }
  }
  function setOfAvatar(cid, dataUrl) { return saveProfilePhoto(cid,"onlyfans",dataUrl); }
  function ofProfileToDraft(prof) {
    const p = prof || {};
    return {
      username: String(p.username || ""),
      display_name: String(p.display_name || ""),
      tagline: String(p.tagline || ""),
      location: String(p.location || ""),
      bio: String(p.bio || ""),
      photo_note: String(p.photo_note || ""),
    };
  }
  function ofCleanHandlePreview(raw, fallback) {
    const s = ofFoldTr(String(raw || "").trim().replace(/^@+/, "")).replace(/[^a-z0-9._]+/g, "").slice(0, 24);
    return s || fallback;
  }

  const ofFoldTr = s => String(s || "").replace(/İ/g, "i").replace(/I/g, "i").toLocaleLowerCase("tr")
    .replace(/ç/g, "c").replace(/ğ/g, "g").replace(/ı/g, "i").replace(/ö/g, "o").replace(/ş/g, "s").replace(/ü/g, "u");
  const ofSlug = s => ofFoldTr(s || "creator").replace(/[^a-z0-9]+/g, "").slice(0, 18) || "creator";
  const ofWordCounts = {iki:2, uc:3, dort:4, bes:5, alti:6, yedi:7, sekiz:8, dokuz:9, on:10};

  function parseCreatorPost(text, forcedMode="") {
    const raw = String(text || "").trim();
    const mode = String(forcedMode || "").trim().toLowerCase();
    if (!raw) return {caption:"", media:null};
    if (mode === "text") return {caption:raw, media:null};

    const re = /(\*{1,3})([^*]+?)\1/g;
    const stages = [];
    let out = "", pos = 0, m;
    while ((m = re.exec(raw)) !== null) {
      if (m[1] === "**") continue;
      out += raw.slice(pos, m.index);
      const body = m[2].replace(/\s+/g, " ").trim();
      if (body) stages.push(body);
      pos = m.index + m[0].length;
    }
    out += raw.slice(pos);
    const caption = out.replace(/[ \t]{2,}/g, " ").replace(/\n{3,}/g, "\n\n").trim();

    const extractMeta = (folded, kind) => {
      const meta = {};
      if (kind === "album") {
        const mn = folded.match(/\b([2-9]|[1-9]\d)\s*(?:adet\s+|tane\s+)?(?:fotograf\w*|foto\w*|resim\w*|resm\w*|poz\w*|kare\w*|selfie\w*|ozcekim\w*|goruntu\w*|photo\w*|picture\w*|pic\w*|image\w*)\b/);
        if (mn) {
          const cnt = Number(mn[1]);
          if (cnt >= 2 && cnt <= 99) meta.count = cnt;
        } else {
          const mw = folded.match(/\b(birkac|bir\s+kac|coklu|birden\s+fazla|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on)\s+(?:tane\s+|adet\s+)?(?:fotograf\w*|foto\w*|resim\w*|resm\w*|poz\w*|kare\w*|selfie\w*|ozcekim\w*)\b/);
          if (mw && ofWordCounts[mw[1]]) meta.count = ofWordCounts[mw[1]];
        }
      } else if (kind === "video") {
        const mm = folded.match(/\b(\d{1,2})\s*(?:dakika\w*|dk\.?)(?:\s*(\d{1,2})\s*(?:saniye\w*|sn\.?))?/);
        if (mm) {
          const mins = Number(mm[1]), secs = Math.min(59, Number(mm[2] || 0));
          if (mins > 0 && mins <= 60) meta.duration = `${mins}:${String(secs).padStart(2, "0")}`;
        } else {
          const ms = folded.match(/\b(\d{1,3})\s*(?:saniye\w*|sn\.?)/);
          if (ms) {
            const total = Number(ms[1]);
            if (total >= 1 && total <= 3600) meta.duration = `${Math.floor(total/60)}:${String(total%60).padStart(2, "0")}`;
          }
        }
      }
      return meta;
    };

    const classify = (scene, hasCap) => {
      const f = ofFoldTr(scene);
      const vidCheck = f.replace(/\bses\s+kay(?:d|it)\w*/g, " ");
      if (/\b(?:video\w*|klip\w*|klib\w*|clip\w*|reel\w*|vlog\w*|film\w*|canli\s+yayin\w*|kamera\s+kayd\w*|kamera\s+kayit\w*|kayd\w*|kayit\w*)/.test(vidCheck)) return "video";
      if (/\b(?:album\w*|galeri\w*|fotograflar\w*|fotolar\w*|resimler\w*|pozlar\w*|kareler\w*|selfieler\w*|ozcekimler\w*|goruntuler\w*|cekimler\w*|foto\w*\s+set\w*|resim\w*\s+set\w*|poz\w*\s+set\w*|photos\b|pictures\b|pics\b|images\b|gallery\b)/.test(f) ||
          /\b([2-9]|[1-9]\d)\s*(?:adet\s+|tane\s+)?(?:fotograf\w*|foto\w*|resim\w*|resm\w*|poz\w*|kare\w*|selfie\w*|ozcekim\w*|goruntu\w*|photo\w*|picture\w*|pic\w*|image\w*)\b/.test(f) ||
          /\b(?:birkac|bir\s+kac|coklu|birden\s+fazla|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on)\s+(?:tane\s+|adet\s+)?(?:fotograf\w*|foto\w*|resim\w*|resm\w*|poz\w*|kare\w*|selfie\w*|ozcekim\w*)\b/.test(f)) return "album";
      if (/\b(?:fotograf\w*|foto\w*|resim\w*|resm\w*|selfie\w*|ozcekim\w*|poz\w*|kare\w*|goruntu\w*|cekim\w*|photo\w*|picture\w*|pic\w*|image\w*|snap\w*|shot\w*)\b/.test(f)) return "photo";
      if (!hasCap && /\b(?:paylas\w*|yukle\w*|gonder\w*|atar\b|atip\b|atti\w*|ceker\b|cekip\b|cektig\w*|kamera\w*|ayna\w*)\b/.test(f)) return "photo";
      return "";
    };

    if (["photo", "album", "video"].includes(mode)) {
      const scene = stages.length ? stages.join(" ") : raw;
      const cap = stages.length ? caption : "";
      return {caption:cap, media:{kind:mode, summary:scene, ...extractMeta(ofFoldTr(scene), mode)}};
    }
    if (!stages.length) return {caption:raw, media:null};
    const scene = stages.join(" ");
    const kind = classify(scene, Boolean(caption));
    if (!kind) return {caption:raw, media:null};
    return {caption, media:{kind, summary:scene, ...extractMeta(ofFoldTr(scene), kind)}};
  }

  function ofMediaCardHtml(media, slug) {
    if (!media || !["photo", "album", "video"].includes(media.kind)) return "";
    const kind = media.kind;
    const badge = kind === "album"
      ? (media.count ? `🖼️ Albüm · ${Number(media.count)} fotoğraf` : "🖼️ Fotoğraf Albümü")
      : kind === "video"
        ? (media.duration ? `🎬 Video · ${esc(media.duration)}` : "🎬 Video · HD")
        : "📷 Fotoğraf · HD";
    const stageInner = kind === "album"
      ? `<div class="of-mosaic" aria-hidden="true">
           <div class="of-tile of-tile-main"><span>🖼️</span></div>
           <div class="of-tile"><span>📷</span></div>
           <div class="of-tile of-tile-more"><span>${media.count ? `+${Math.max(1, Number(media.count) - 2)}` : "+"}</span></div>
         </div>`
      : kind === "video"
        ? `<div class="of-video-play" aria-hidden="true"><span>▶</span></div>
           <div class="of-video-bar" aria-hidden="true"><i></i><span>${esc(media.duration || "HD")}</span></div>`
        : `<div class="of-photo-glyph" aria-hidden="true"><span>📷</span></div>`;
    return `<div class="of-media of-media-${kind}">
      <div class="of-media-stage">
        <span class="of-media-badge">${badge}</span>
        ${stageInner}
        <span class="of-watermark">onlyfans.com/${esc(slug)}</span>
      </div>
    </div>`;
  }

  function ofPreviewHtml(rawText, mode, slug) {
    const parsed = parseCreatorPost(rawText, mode);
    if (!parsed.media) return "";
    const kindNames = {photo:"Fotoğraf", album:"Fotoğraf Albümü", video:"Video"};
    const capHtml = parsed.caption
      ? `<p class="of-caption">${esc(parsed.caption)}</p>`
      : `<small class="of-preview-note">Açıklama boş — yalnızca medya kartı paylaşılacak.</small>`;
    return `<div class="of-preview-head"><b>Önizleme</b><span>${kindNames[parsed.media.kind]}</span></div>
      ${capHtml}${ofMediaCardHtml(parsed.media, slug)}
      <small class="of-preview-foot">Hikâye içi medya simülasyonu · Tarif hikâyede ve abone tepkilerinde kullanılır. Yalnızca yıldızların dışındaki açıklama görünür.</small>`;
  }

  function renderOnlyFans(screen) {
    const data = phoneState?.onlyfans;
    const view = creator;
    const cid = selectedConvId;
    if (!cid || !data) {
      screen.innerHTML = appBarHtml("OnlyFans") + '<div class="mc-v2-body">Önce bir sohbet aç.</div>';
      bindAppBar(screen);
      return;
    }
    const money = (cents, currency=data.currency) => esc(fmtMoney(cents/100, currency));
    const fee = data.price ? money(data.price) : "Ücretsiz";
    const fan = data.threads.find(t => t.handle === view.handle);
    const prof = data.profile || {};
    const hasProf = Object.keys(prof).length > 0;
    const dispNameRaw = prof.display_name || phoneState.user_name || "Profilim";
    const name = esc(dispNameRaw);
    const slug = prof.username || ofSlug(dispNameRaw);
    const myAvatarUrl = getOfAvatar(cid);
    const unread = data.unread ? ` · ${data.unread}` : "";
    const tabs = [["feed","Sayfam"],["inbox","DM"+unread],["wallet","Kazanç"],["profile",hasProf ? "Profil ●" : "Profil"]];
    const nav = `<nav>${tabs.map(([k,t]) => `<button data-of-tab="${k}" aria-pressed="${view.tab===k}">${t}</button>`).join("")}</nav>`;
    const avatar = (s, imgUrl="") => imgUrl
      ? `<span class="of-avatar of-avatar-img" style="background-image:url('${imgUrl}')"></span>`
      : `<span class="of-avatar">${esc(String(s || "OF").replace(/^@/,"").slice(0,2).toLocaleUpperCase("tr"))}</span>`;
    const coverHtml = (p, isPreview=false) => {
      const dn = (p.display_name || "").trim() || phoneState.user_name || "Profilim";
      const un = ofCleanHandlePreview(p.username, ofSlug(dn));
      const handleLine = p.username || isPreview
        ? `<span class="of-handle">@${esc(un)} · onlyfans.com/${esc(un)}</span>`
        : `<button type="button" class="of-handle-btn" data-of-tab="profile">@kullanıcı_adı_belirle ›</button>`;
      const meta = [p.tagline, p.location].map(x => String(x || "").trim()).filter(Boolean).join(" · ");
      return `<div class="of-cover">
        <div class="of-cover-id">${avatar(dn, myAvatarUrl)}
          <div class="of-cover-titles"><strong>${esc(dn)}</strong>${handleLine}</div>
        </div>
        ${meta ? `<small class="of-cover-meta">${esc(meta)}</small>` : ""}
        ${p.bio ? `<p class="of-cover-bio">${esc(p.bio)}</p>` : ""}
        ${p.photo_note && isPreview ? `<small class="of-cover-meta">📷 ${esc(p.photo_note)}</small>` : ""}
        <div><span><b>${data.subscribers}</b> abone · <b>${data.posts.length}</b> gönderi</span>
        ${isPreview ? `<span>${fee} / 30 gün</span>` : `<button data-of-tab="wallet">${fee} / 30 gün ›</button>`}</div>
      </div>`;
    };
    const draftKey = fan?.handle || view.tab;
    const rawDraft = view.drafts.get(draftKey) || "";
    const draft = esc(rawDraft);
    let content;
    if (view.tab === "feed") {
      const modes = [["","Otomatik"],["photo","📷 Fotoğraf"],["album","🖼️ Albüm"],["video","🎬 Video"],["text","✍️ Metin"]];
      const previewContent = ofPreviewHtml(rawDraft, view.mediaMode, slug);
      const postHtml = p => {
        const pid = String(p.id || "");
        const mediaHtml = p.media ? ofMediaCardHtml(p.media, slug) : "";
        const capText = p.media ? (p.caption || "") : (p.text || "");
        const capHtml = capText ? `<p class="${p.media ? "of-caption" : ""}">${esc(capText)}</p>` : "";
        const armed = pid && view.deleteArm === pid;
        const delBtn = pid
          ? `<button type="button" class="of-del-btn${armed ? " armed" : ""}" data-of-del="${esc(pid)}" title="Gönderiyi sil">${armed ? "Silmeyi onayla" : "🗑 Sil"}</button>`
          : "";
        const footHtml = p.media
          ? `<div class="of-row of-card-foot"><small>🔒 Yalnızca aboneler</small>${p.tips ? `<span class="of-plus">+${money(p.tips,p.currency)} bağış</span>` : ""}</div>`
          : (p.tips ? `<span class="of-plus">+${money(p.tips,p.currency)} bağış</span>` : "");
        return `<article class="of-card"><div class="of-row of-post-head">
          <div class="of-post-who"><b>${name}</b><small>@${esc(slug)} · ${esc(p.at)}</small></div>${delBtn}</div>
          ${capHtml}${mediaHtml}${footHtml}</article>`;
      };
      content = `${coverHtml(prof, false)}
        <form class="of-card" data-of-form="publish">
          <div class="of-row"><label for="of-text">Yeni gönderi</label><small>*...* medya tarifi</small></div>
          <div class="of-modes" role="group" aria-label="Gönderi türü">${modes.map(([k,lbl]) =>
            `<button type="button" data-of-mode="${k}" aria-pressed="${view.mediaMode===k}">${lbl}</button>`).join("")}</div>
          <textarea id="of-text" name="text" rows="4" maxlength="3000" required placeholder="*Ayna karşısında çektiği resimlerini paylaşır.* Açıklama (isteğe bağlı)…">${draft}</textarea>
          <div class="of-preview" id="of-preview"${previewContent ? "" : " hidden"}>${previewContent}</div>
          <div class="of-row"><small>Yalnızca aboneler</small><button class="of-action">Paylaş</button></div>
        </form>
        <div class="of-row"><b>Gönderiler</b><small>${data.posts.length}</small></div>
        ${data.posts.map(postHtml).join("") ||
          '<div class="of-empty">İlk paylaşımını yapınca hikâyendeki aboneler sana mesaj ve bağış gönderebilir.</div>'}`;
    } else if (view.tab === "profile") {
      const pd = view.profileDraft || ofProfileToDraft(prof);
      content = `<div id="of-prof-preview">${coverHtml(pd, true)}</div>
        <div class="of-row of-photo-bar">
          <label class="of-upload-btn"><input type="file" accept="image/*" hidden data-of-avatar>📷 Profil fotoğrafı seç</label>
          ${myAvatarUrl ? '<button type="button" class="of-sec-btn" data-of-avatar-clear>Kaldır</button>' : ""}
        </div>
        <form class="of-card of-prof-form" data-of-form="profile">
          <small>Kullanıcı adın, biyografin ve profil detayların abonelere ve DM sohbetlerine yansır.</small>
          <label>Kullanıcı adı (@)<div class="of-at-wrap"><span>@</span>
            <input name="username" maxlength="24" autocapitalize="none" autocomplete="off" spellcheck="false" placeholder="${esc(ofSlug(phoneState.user_name))}" value="${esc(pd.username)}">
          </div></label>
          <label>Görünen ad<input name="display_name" maxlength="80" placeholder="${esc(phoneState.user_name || "Adın")}" value="${esc(pd.display_name)}"></label>
          <div class="of-prof-grid">
            <label>Kısa başlık / Tarz<input name="tagline" maxlength="100" placeholder="Özel setler & DM" value="${esc(pd.tagline)}"></label>
            <label>Konum<input name="location" maxlength="80" placeholder="İstanbul" value="${esc(pd.location)}"></label>
          </div>
          <label>Biyografi / Hakkımda<textarea name="bio" rows="3" maxlength="500" placeholder="Sayfanda neler paylaştığını, abonelere özel içeriklerini yaz…">${esc(pd.bio)}</textarea></label>
          <label>Profil görseli tarifi (yapay zekâ görsün)<input name="photo_note" maxlength="240" placeholder="Örn: Neon ışık altında ayna karşısında çekilmiş profil fotoğrafı" value="${esc(pd.photo_note)}"></label>
          <div class="of-row">
            ${hasProf ? '<button type="button" class="of-sec-btn" data-of-prof-reset>Sıfırla</button>' : '<span></span>'}
            <button class="of-action">Profili Kaydet</button>
          </div>
        </form>`;
    } else if (view.tab === "inbox" && !fan) {
      content = data.threads.map(t => `<button class="of-thread" data-of-handle="${esc(t.handle)}">
        ${avatar(t.handle)}<span><b>${esc(t.handle)}</b><small>${esc(t.messages.at(-1).text)}</small></span>
        ${t.unread ? `<i>${t.unread}</i>` : "›"}</button>`).join("") ||
        '<div class="of-empty">Henüz mesajın yok. Abonelerinden gelen özel mesajlar burada görünecek.</div>';
    } else if (fan) {
      content = `<button class="of-person" data-of-tab="inbox">‹ ${avatar(fan.handle)} ${esc(fan.handle)}</button>
        <div class="of-chat">${fan.messages.map(m => `<div class="of-bubble ${m.sender==="creator"?"mine":""}">${esc(m.text)}<small>${esc(m.at)}</small></div>`).join("")}</div>
        <form class="of-compose" data-of-form="reply">
          <textarea rows="2" name="text" maxlength="800" required placeholder="Özel mesaj yaz…" aria-label="Özel mesaj">${draft}</textarea>
          <button class="of-action">Gönder</button></form>`;
    } else {
      const labels = {sub:"Yeni abonelik", renew:"Yenileme", tip:"Bağış", payout:"MeirBank’a aktarım"};
      const price = view.drafts.get("wallet") ?? (data.price/100).toFixed(2).replace(".",",");
      content = `<div class="of-cover"><small>Aktarılabilir bakiye</small><strong>${money(data.available)}</strong>
        <div><span>Abonelik<br><b>${money(data.fees)}</b></span><span>Bağış<br><b>${money(data.tips)}</b></span></div>
        <button data-of-pay ${data.available ? "" : "disabled"}>MeirBank’a aktar</button></div>
        <button class="of-row of-link" data-of-bank><span>${esc(phoneState.bank.meter_label || "Ana hesap")}</span>
          <b>${esc(fmtMoney(phoneState.bank.balance,data.currency))} ›</b></button>
        <form class="of-card" data-of-form="price">
          <label for="of-price">30 günlük abonelik (${esc(data.currency)})</label>
          <div class="of-row"><input id="of-price" name="price" inputmode="decimal" maxlength="9" required value="${esc(price)}">
          <button class="of-action">Kaydet</button></div>
          <small>0 girersen abonelik ücretsiz olur. Ücret yeni aboneliklerde ve yenilemelerde geçerli.</small>
        </form>
        <b>Son hareketler</b>
        ${data.events.map(e => `<div class="of-row of-event"><span>${labels[e.kind]}<small>${esc(e.source)} · ${esc(e.at)}</small></span>
          <b class="${e.amount>0?"of-plus":""}">${e.amount>0?"+":""}${money(e.amount,e.currency)}</b></div>`).join("") ||
          '<div class="of-empty">Abonelikler, bağışlar ve banka aktarımları burada listelenir.</div>'}`;
    }
    screen.innerHTML = appBarHtml("OnlyFans") + `<div class="mc-of">${nav}<div class="of-body ${fan?"of-dialog":""}">${content}</div></div>`;
    bindAppBar(screen);
    const root = screen.querySelector(".mc-of");
    const find = s => root.querySelector(s);
    const buttons = enabled => root.querySelectorAll("button:not([data-of-tab])").forEach(b => {
      b.disabled = !enabled || (b.hasAttribute("data-of-pay") && !data.available);
    });
    buttons(!view.busy);
    async function act(action, values={}) {
      if (view.busy || view!==creator || cid!==selectedConvId) return;
      view.busy = true;
      buttons(false);
      const submit = find("form button.of-action");
      if (submit && action==="reply") submit.textContent = "Bekle…";
      try {
        const result = await postJson("/__local_phone/onlyfans/action",
          {conv_id:cid, rev:data.rev, currency:data.currency, action, ...values});
        if (view!==creator || cid!==selectedConvId) return;
        if (!result.ok) toast(result.error || "İşlem tamamlanamadı.");
        else {
          if (["publish","reply","price"].includes(action)) view.drafts.delete(draftKey);
          if (action==="publish") view.mediaMode = "";
          if (action==="delete_post") { view.deleteArm = ""; toast("Gönderi silindi."); }
          if (action==="profile") {
            view.profileDraft = null;
            toast(Object.keys(result.profile || {}).length ? "OnlyFans profilin kaydedildi." : "OnlyFans profilin sıfırlandı.");
          }
          if (result.rulebook_snapshot) pushRulebookSnapshotToHud(result.target_message_id,result.rulebook_snapshot);
          if (action==="payout") toast("Kazancın MeirBank’a aktarıldı.");
          if (action==="price") toast("Abonelik ücreti kaydedildi.");
          if (action==="publish") toast("Gönderi paylaşıldı.");
          if (action==="reply" && !result.answered) toast("Mesaj kaydedildi. Modelden yanıt gelmedi.");
        }
      } catch { toast("Bağlantı kesildi. İşlemi kontrol et."); }
      finally {
        view.busy = false;
        if (view===creator && cid===selectedConvId) {
          buttons(true);
          if (submit && action==="reply") submit.textContent = "Gönder";
          await loadAllData(false);
        }
      }
    }
    root.querySelectorAll("[data-of-tab]").forEach(b => b.onclick = () => {
      view.tab=b.dataset.ofTab; view.handle=""; view.deleteArm=""; render();
    });
    root.querySelectorAll("[data-of-handle]").forEach(b => b.onclick = () => {
      const handle = b.dataset.ofHandle;
      view.handle = handle;
      if (data.threads.find(t=>t.handle===handle).unread) act("read",{handle});
      else render();
    });
    root.querySelectorAll("[data-of-del]").forEach(b => b.onclick = () => {
      const pid = b.dataset.ofDel || "";
      if (!pid) return;
      if (view.deleteArm === pid) {
        act("delete_post", {post_id: pid});
      } else {
        view.deleteArm = pid;
        root.querySelectorAll("[data-of-del]").forEach(btn => {
          const isMe = btn.dataset.ofDel === pid;
          btn.classList.toggle("armed", isMe);
          btn.textContent = isMe ? "Silmeyi onayla" : "🗑 Sil";
        });
      }
    });
    const refreshPreview = () => {
      const box = find("#of-preview");
      const ta = find("#of-text");
      if (!box || !ta) return;
      const html = ofPreviewHtml(ta.value, view.mediaMode, slug);
      box.innerHTML = html;
      box.hidden = !html;
    };
    root.querySelectorAll("[data-of-mode]").forEach(b => b.onclick = () => {
      view.mediaMode = b.dataset.ofMode || "";
      root.querySelectorAll("[data-of-mode]").forEach(btn =>
        btn.setAttribute("aria-pressed", String((btn.dataset.ofMode || "") === view.mediaMode)));
      refreshPreview();
    });
    const avatarInput = find("[data-of-avatar]");
    if (avatarInput) avatarInput.onchange = () => {
      const file = avatarInput.files?.[0];
      if (!file) return;
      const img = new Image();
      const url = URL.createObjectURL(file);
      img.onload = () => {
        URL.revokeObjectURL(url);
        const canvas = document.createElement("canvas");
        canvas.width = 360; canvas.height = 360;
        const zoom = Math.max(360 / img.width, 360 / img.height);
        const w = img.width * zoom, h = img.height * zoom;
        canvas.getContext("2d").drawImage(img, (360 - w) / 2, (360 - h) / 2, w, h);
        setOfAvatar(cid, canvas.toDataURL("image/jpeg", 0.8));
        render();
      };
      img.onerror = () => { URL.revokeObjectURL(url); toast("Fotoğraf okunamadı."); };
      img.src = url;
    };
    const clearAvatar = find("[data-of-avatar-clear]");
    if (clearAvatar) clearAvatar.onclick = () => { setOfAvatar(cid, ""); render(); };
    const resetProf = find("[data-of-prof-reset]");
    if (resetProf) resetProf.onclick = () => act("profile", {profile: {}});
    const form = find("form");
    if (form) {
      form.oninput = ev => {
        if (form.dataset.ofForm === "profile") {
          view.profileDraft = Object.fromEntries(new FormData(form));
          const pbox = find("#of-prof-preview");
          if (pbox) pbox.innerHTML = coverHtml(view.profileDraft, true);
          return;
        }
        view.drafts.set(draftKey, ev.target.value);
        if (form.dataset.ofForm === "publish") refreshPreview();
      };
      form.onsubmit = ev => {
        ev.preventDefault();
        if (form.dataset.ofForm === "profile") {
          act("profile", {profile: Object.fromEntries(new FormData(form))});
          return;
        }
        const extra = form.dataset.ofForm === "publish" ? {media_kind: view.mediaMode} : {};
        act(form.dataset.ofForm,{handle:fan?.handle,...Object.fromEntries(new FormData(form)),...extra});
      };
    }
    if (fan) find(".of-chat").scrollTop = find(".of-chat").scrollHeight;
    if (find("[data-of-pay]")) find("[data-of-pay]").onclick = () => act("payout");
    if (find("[data-of-bank]")) find("[data-of-bank]").onclick = () => openApp("bank");
  }

  /* ==================== Tinder ==================== */
  function datingPhotoUrl(card) {
    return `/meirchat/dating-v2/${Number(card.photo)}.webp`;
  }

  function datingPhoto(card, large = false) {
    const url = datingPhotoUrl(card);
    const name = esc(card.name);
    const img = `<img class="mc-date-photo" draggable="false" decoding="async"
      loading="${large ? "eager" : "lazy"}" src="${url}" alt="${name}">`;
    if (!large) return img;
    return `<button class="mc-date-open" type="button" data-photo="${url}"
      data-caption="${name} · ${Number(card.age)} · AI portre" aria-label="${name} fotoğrafını büyüt">
      ${img}
      <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M14 4h6v6M20 4l-7 7M10 20H4v-6M4 20l7-7"/>
      </svg>
    </button>`;
  }

  let datingTab = "cards", datingSelected = "", datingBusy = false, datingProfileDraft = null;
  const datingGenders = {F:"Kadın", M:"Erkek", TW:"Trans kadın"};
  const allProfiles = {gender:"", country:"", min:18, max:80};
  let datingFilter = allProfiles;

  function datingPhotoKey(cid) { return `meirchat.tinder.photo.v1:${cid || ""}`; }
  function getDatingMyPhoto(cid) {
    if (phoneState?.conversation_id === cid && phoneState.photos?.dating != null) return savedPhoto(phoneState.photos.dating);
    try {
      const v = localStorage.getItem(datingPhotoKey(cid)) || "";
      return /^data:image\/(?:jpeg|png|webp);base64,[A-Za-z0-9+/=]+$/.test(v) ? v : "";
    } catch { return ""; }
  }
  function setDatingMyPhoto(cid, dataUrl) { return saveProfilePhoto(cid,"dating",dataUrl); }

  function datingProfileToDraft(prof) {
    const p = prof || {};
    return {
      name: String(p.name || ""),
      age: p.age ? String(p.age) : "",
      gender: String(p.gender || ""),
      city: String(p.city || ""),
      job: String(p.job || ""),
      looking_for: String(p.looking_for || ""),
      bio: String(p.bio || ""),
      interests: Array.isArray(p.interests) ? p.interests.join(", ") : String(p.interests || ""),
      photo_note: String(p.photo_note || ""),
    };
  }

  function datingMyCardHtml(draft, fallbackName, photoUrl) {
    const dispName = (draft.name || "").trim() || fallbackName || "Profilin";
    const ageHtml = draft.age ? ` <span>${esc(draft.age)}</span>` : "";
    const metaBits = [draft.job, draft.gender, draft.city].map(s => String(s || "").trim()).filter(Boolean);
    const tags = String(draft.interests || "").split(/[\n,]+/).map(s => s.trim()).filter(Boolean).slice(0, 12);
    const initials = dispName.slice(0, 2).toLocaleUpperCase("tr");
    const avatarStyle = photoUrl ? ` style="background-image:url('${photoUrl}')"` : "";
    return `<article class="mc-date-card mc-date-me-card">
      <div class="mc-date-me-hero${photoUrl ? " has-photo" : ""}"${avatarStyle}>
        ${photoUrl ? "" : `<span class="mc-date-me-init" aria-hidden="true">${esc(initials)}</span>`}
        <span class="mc-date-note">${draft.looking_for ? esc(draft.looking_for) : "Senin profilin"}</span>
        <div><h3>${esc(dispName)}${ageHtml}</h3>
          ${metaBits.length ? `<div class="mc-date-origin">${esc(metaBits.join(" · "))}</div>` : ""}
        </div>
      </div>
      <div class="mc-date-bio">
        ${draft.bio ? `<p>${esc(draft.bio)}</p>` : '<p class="mc-date-me-empty">Henüz biyografi yazmadın. Eşleşmelerin burada yazdıklarını görür.</p>'}
        ${draft.photo_note ? `<small class="mc-date-me-pnote">📷 ${esc(draft.photo_note)}</small>` : ""}
        ${tags.length ? `<div>${tags.map(t => `<span>${esc(t)}</span>`).join("")}</div>` : ""}
      </div>
    </article>`;
  }

  function datingProfileViewHtml(draft, fallbackName, photoUrl, saved) {
    const gOpts = ["", "Kadın", "Erkek", "Trans kadın", "Non-binary"];
    if (draft.gender && !gOpts.includes(draft.gender)) gOpts.push(draft.gender);
    return `<p class="mc-date-me-hint">Eşleştiğin kişiler mesajlaşırken, yazılı aramada ve hikâyede buradaki bilgilerini ve biyografini görür.</p>
      <div id="mc-date-me-preview">${datingMyCardHtml(draft, fallbackName, photoUrl)}</div>
      <div class="mc-date-me-photo-bar">
        <label class="mc-date-me-upload"><input type="file" accept="image/*" hidden data-me-photo>📷 Fotoğraf seç</label>
        ${photoUrl ? '<button type="button" class="mc-date-me-clear" data-me-photo-clear>Fotoğrafı kaldır</button>' : ""}
      </div>
      <form class="mc-date-me-form" data-profile-form>
        <div class="mc-date-me-grid">
          <label>Görünen isim<input name="name" maxlength="80" placeholder="${esc(fallbackName || "Adın")}" value="${esc(draft.name)}"></label>
          <label>Yaş<input name="age" type="number" min="18" max="99" placeholder="24" value="${esc(draft.age)}"></label>
          <label>Cinsiyet<select name="gender">${gOpts.map(g =>
            `<option value="${esc(g)}" ${draft.gender===g?"selected":""}>${esc(g || "Belirtme")}</option>`).join("")}</select></label>
          <label>Ne arıyorsun?<input name="looking_for" list="mc-date-looking" maxlength="80" placeholder="Flört, ciddi ilişki…" value="${esc(draft.looking_for)}"></label>
          <label>Şehir / Ülke<input name="city" maxlength="80" placeholder="İstanbul, Türkiye" value="${esc(draft.city)}"></label>
          <label>Meslek / Okul<input name="job" maxlength="80" placeholder="Mimar, Öğrenci…" value="${esc(draft.job)}"></label>
        </div>
        <datalist id="mc-date-looking">
          <option value="Ciddi ilişki"><option value="Flört & eğlence"><option value="Yeni insanlar"><option value="Akışına bırakıyorum">
        </datalist>
        <label>Hakkımda (Biyografi)<textarea name="bio" rows="3" maxlength="800" placeholder="Kendinden, tarzından ve nasıl biri olduğundan bahset…">${esc(draft.bio)}</textarea></label>
        <label>İlgi alanları (virgülle ayır)<input name="interests" maxlength="300" placeholder="Kahve, Seyahat, Gece hayatı, Müzik" value="${esc(draft.interests)}"></label>
        <label>Profil fotoğrafı tarifi (eşleşmelerin görsün)<input name="photo_note" maxlength="300" placeholder="Örn: Siyah ceketle deniz kenarında gülümseyen fotoğraf" value="${esc(draft.photo_note)}"></label>
        <div class="mc-date-me-actions">
          <button type="submit" class="mc-date-me-save">Profili Kaydet</button>
          ${saved ? '<button type="button" class="mc-date-me-clear" data-profile-reset>Temizle</button>' : ""}
        </div>
      </form>`;
  }

  // Share the per-story SMS threads, but only list mutual matches in Tinder.
  function datingInbox(ph) {
    let unread = 0;
    const rows = (ph.dating?.matches || []).map(profile => {
      const msgs = ph.threads?.[profile.name] || [];
      const count = msgs.filter(m => m.from === "npc" && !m.read).length;
      unread += count;
      return {profile, last:msgs.at(-1), count};
    });
    rows.sort((a,b) => (b.last?.ts || 0) - (a.last?.ts || 0));
    return {rows, unread};
  }

  function datingMessages(rows) {
    if (!rows.length) return '<p class="mc-date-empty">Henüz eşleşmen yok. Keşfet’te karşılıklı beğendiğin kişiler burada görünür.</p>';
    return rows.map(({profile:c,last,count}) => {
      const preview = last ? (last.from === "user" ? "Sen: " : "") + last.text : "İlk mesajı yaz";
      return `<button class="mc-date-person mc-date-chat" data-thread="${c.id}">
        <span>${datingPhoto(c)}</span><span><b>${esc(c.name)}</b><small>${esc(preview)}</small></span>
        <span class="mc-date-meta">${esc(last?.story_time || "")}${count ? `<i>${count}</i>` : ""}</span>
      </button>`;
    }).join("");
  }

  function passesDatingFilter(c, {gender, country, min, max}) {
    return (!gender || c.gender === gender) && (!country || c.country === country) &&
      c.age >= min && c.age <= max;
  }

  function renderDating(screen) {
    const data = phoneState?.dating;
    if (!data) {
      screen.innerHTML = appBarHtml("Tinder") + '<div class="mc-v2-body">Önce bir sohbet aç.</div>';
      bindAppBar(screen);
      return;
    }
    const {gender, country, min, max} = datingFilter;
    const countries = data.countries.slice()
      .sort((a,b) => a.localeCompare(b,"tr"));
    const deck = data.cards.filter(c => passesDatingFilter(c, datingFilter));
    const matched = data.matches.find(p => p.id === datingSelected);
    const waiting = data.likes.find(p => p.id === datingSelected);
    if (datingTab === "messages" && matched) return renderThread(screen, matched.name, matched);
    const card = matched || waiting || deck[0];
    const inbox = datingInbox(phoneState);
    const savedProfile = data.profile || {};
    const hasProf = Object.keys(savedProfile).length > 0;
    const tabs = [
      ["cards","Keşfet"],
      ["likes",data.likes.length ? `Beğeni·${data.likes.length}` : "Beğeni"],
      ["matches",data.matches.length ? `Eşleşme·${data.matches.length}` : "Eşleşme"],
      ["messages",inbox.unread ? `Mesaj·${inbox.unread}` : "Mesaj"],
      ["profile",hasProf ? "Profil●" : "Profil"],
    ];
    const undo = `<button type="button" class="mc-date-undo" data-vote="undo" aria-label="Son geçilen kişiyi geri al"
      ${data.undo_id ? "" : "disabled"}><span aria-hidden="true">↶</span> Geri al</button>`;
    const filters = `<form class="mc-date-filters"><label>Göster
      <select name="gender">${[["","Herkes"],["F","Kadınlar"],["M","Erkekler"],["TW","Trans kadınlar"]].map(([k,v]) =>
        `<option value="${k}" ${gender===k?"selected":""}>${v}</option>`).join("")}</select></label>
      <label>En az<input name="min" type="number" required value="${min}" min="18" max="80"></label>
      <label>En çok<input name="max" type="number" required value="${max}" min="18" max="80"></label>
      <label class="mc-date-country">Ülke
        <select name="country"><option value="">Tüm ülkeler</option>${countries.map(c =>
          `<option value="${esc(c)}" ${country===c?"selected":""}>${esc(c)}</option>`).join("")}</select>
      </label>
      <button>Uygula</button></form>`;
    let body;
    if (datingTab === "profile") {
      const draft = datingProfileDraft || datingProfileToDraft(savedProfile);
      body = datingProfileViewHtml(draft, phoneState.user_name, getDatingMyPhoto(selectedConvId), hasProf);
    } else if (datingTab === "messages") {
      body = datingMessages(inbox.rows);
    } else if (!matched && !waiting && datingTab !== "cards") {
      body = data[datingTab].map(c => {
        const last = phoneState.threads[c.name]?.at(-1);
        return `<button class="mc-date-person" type="button" data-person="${c.id}">
          <span>${datingPhoto(c)}</span><span><b>${esc(c.name)}, ${c.age}</b>
          <small>${esc(last?.text || c.interests.join(" · "))}</small></span><i>›</i></button>`;
      }).join("") || `<p class="mc-date-empty">${datingTab === "likes" ?
        "Tek taraflı beğenilerin burada görünür." : "İkiniz de birbirinizi beğendiğinizde burada mesajlaşabilirsiniz."}</p>`;
    } else if (!card) {
      body = `<p class="mc-date-empty">Bu filtrelerde başka profil kalmadı.</p>
        ${data.undo_id ? undo : ""}
        <button type="button" data-reset>Filtreleri temizle</button>
        ${data.passed ? `<button type="button" data-vote="revisit">Geçtiklerimi yeniden göster (${data.passed})</button>` : ""}`;
    } else {
      body = `<article class="mc-date-card">
        <div class="mc-date-hero">${datingPhoto(card, true)}
          <span class="mc-date-note">${matched ? "♥ Eşleştiniz" : waiting ? "Beğendin" : "AI portre"}</span>
          <div><h3>${esc(card.name)} <span>${card.age}</span></h3>${esc(card.job)} · ${esc(datingGenders[card.gender])}
            <div class="mc-date-origin">${esc(card.city)}, ${esc(card.country)}</div>
          </div>
        </div>
        <div class="mc-date-bio"><p>${esc(card.bio)}</p>
          <div>${card.interests.map(t => `<span>${esc(t)}</span>`).join("")}</div>
        </div>
        ${matched ? `<button type="button" data-remember ${data.saved.includes(card.id) ? "disabled" : ""}>
          ${data.saved.includes(card.id) ? "✓ Hafızada" : "Hafızaya ekle"}</button>` : ""}
      </article>
      <div class="mc-date-choices">${waiting ? '<button type="button" data-dtab="likes">Beğenilerime dön</button>' : matched ?
        `<button type="button" data-message>Mesaj yaz</button><button type="button" data-invite>Buluşma öner</button>
         <button type="button" data-call>Ara</button>` :
        `<button type="button" data-vote="pass" aria-label="Geç">✕</button>
        <div class="mc-date-count">${undo}<small>${esc(country || "Tüm ülkeler")} · ${min}–${max}</small></div>
        <button type="button" data-vote="like" aria-label="Beğen">♥</button>`}</div>`;
    }
    const showFilter = datingTab !== "messages" && datingTab !== "profile";
    screen.innerHTML = appBarHtml("Tinder", showFilter ?
      '<button type="button" class="mc-ios-appact" data-filters>Filtre</button>' : "") +
      `<div class="mc-date"><nav>${tabs.map(([k,v]) =>
        `<button type="button" data-dtab="${k}" aria-pressed="${!matched && datingTab===k}">${v}</button>`).join("")}</nav>
        <div class="mc-date-body">${filters}${body}</div></div>`;
    bindAppBar(screen);
    const find = sel => screen.querySelector(sel);
    const form = find(".mc-date-filters");
    if (find("[data-filters]")) find("[data-filters]").onclick = () => {
      form.classList.toggle("show");
      find(".mc-date-body").scrollTop = 0;
    };
    form.onsubmit = ev => {
      ev.preventDefault();
      const f = new FormData(form);
      if (+f.get("min") > +f.get("max")) return toast("Yaş aralığını kontrol et.");
      datingFilter = {min:+f.get("min"), max:+f.get("max"), gender:f.get("gender"), country:f.get("country")};
      datingTab = "cards"; datingSelected = ""; loadAllData(false);
    };
    if (find("[data-reset]")) find("[data-reset]").onclick = () => {
      datingFilter = allProfiles; loadAllData(false);
    };
    screen.querySelectorAll("[data-dtab]").forEach(b => b.onclick = () => {
      datingTab = b.dataset.dtab; datingSelected = ""; render();
    });
    screen.querySelectorAll("[data-person]").forEach(b => b.onclick = () => {
      datingSelected = b.dataset.person; render();
    });
    if (datingTab === "profile") {
      const pForm = find("[data-profile-form]");
      const preview = find("#mc-date-me-preview");
      const cid = selectedConvId;
      const readDraft = () => Object.fromEntries(new FormData(pForm));
      const updatePreview = () => {
        datingProfileDraft = readDraft();
        if (preview) preview.innerHTML = datingMyCardHtml(datingProfileDraft, phoneState.user_name, getDatingMyPhoto(cid));
      };
      pForm.oninput = updatePreview;
      pForm.onchange = updatePreview;
      const photoInput = find("[data-me-photo]");
      if (photoInput) photoInput.onchange = () => {
        const file = photoInput.files?.[0];
        if (!file) return;
        const img = new Image();
        const url = URL.createObjectURL(file);
        img.onload = () => {
          URL.revokeObjectURL(url);
          const canvas = document.createElement("canvas");
          canvas.width = 480; canvas.height = 480;
          const zoom = Math.max(480 / img.width, 480 / img.height);
          const w = img.width * zoom, h = img.height * zoom;
          canvas.getContext("2d").drawImage(img, (480 - w) / 2, (480 - h) / 2, w, h);
          setDatingMyPhoto(cid, canvas.toDataURL("image/jpeg", 0.8));
          render();
        };
        img.onerror = () => { URL.revokeObjectURL(url); toast("Fotoğraf okunamadı."); };
        img.src = url;
      };
      const clearPhoto = find("[data-me-photo-clear]");
      if (clearPhoto) clearPhoto.onclick = () => { setDatingMyPhoto(cid, ""); render(); };
      const saveProfile = async payload => {
        if (datingBusy || !cid) return;
        datingBusy = true;
        const btn = pForm.querySelector(".mc-date-me-save");
        if (btn) btn.disabled = true;
        try {
          const res = await postJson("/__local_phone/dating/profile", {conv_id:cid, profile:payload});
          if (cid !== selectedConvId) return;
          if (!res?.ok) toast(res?.error || "Profil kaydedilemedi.");
          else {
            datingProfileDraft = null;
            toast(Object.keys(res.profile || {}).length ? "Tinder profilin kaydedildi." : "Tinder profilin temizlendi.");
            await loadAllData(false);
          }
        } catch { toast("Bağlantı kesildi. Tekrar dene."); }
        finally {
          datingBusy = false;
          if (btn) btn.disabled = false;
        }
      };
      pForm.onsubmit = ev => { ev.preventDefault(); saveProfile(readDraft()); };
      const resetBtn = find("[data-profile-reset]");
      if (resetBtn) resetBtn.onclick = () => saveProfile({});
      return;
    }
    if (datingTab === "messages") {
      screen.querySelectorAll("[data-thread]").forEach(b => b.onclick = () => {
        datingSelected = b.dataset.thread; render();
      });
      return;
    }
    bindProductPhotos(screen);
    if (!matched && !waiting && deck.length > 1) {
      // Warm only the next card. Opening the app never downloads the whole library.
      const next = new Image();
      next.src = datingPhotoUrl(deck[1]);
    }
    if (waiting) return;
    if (matched) {
      const write = invite => {
        datingTab = "messages";
        if (invite && !messageDrafts.has(matched.name)) {
          messageDrafts.set(matched.name,"İlk buluşmamız için kahve içelim mi? ");
        }
        render();
        find("#mc-sms-input").focus();
      };
      find("[data-remember]").onclick = async event => {
        const cid = selectedConvId;
        const button = event.currentTarget;
        button.disabled = true;
        try {
          const res = await postJson("/__local_phone/dating/remember", {conv_id:cid, id:matched.id});
          if (cid !== selectedConvId) return;
          if (!res.ok) throw new Error(res.error || "Profil kaydedilemedi.");
          toast(matched.name + " özel hafızaya eklendi.");
          await loadAllData(false);
        } catch (err) {
          button.disabled = false;
          if (cid === selectedConvId) toast(err.message);
        }
      };
      find("[data-message]").onclick = () => write(false);
      find("[data-invite]").onclick = () => write(true);
      find("[data-call]").onclick = () => initiateWrittenCall(matched.name, "");
      return;
    }
    const vote = async action => {
      if (datingBusy || !selectedConvId) return;
      datingBusy = true;
      const cid = selectedConvId;
      const hero = find(".mc-date-card");
      try {
        if (hero) hero.dataset.exit = action;
        const id = action === "undo" ? data.undo_id : card?.id;
        const res = await postJson("/__local_phone/dating/choose", {conv_id:cid, action, id});
        if (cid !== selectedConvId) return;
        if (!res.ok) toast(res.error || "Tekrar dene.");
        else if (res.outcome === "undo") {
          if (res.profile && !passesDatingFilter(res.profile, datingFilter)) {
            datingFilter = allProfiles;
            toast("Profil geri geldi. Filtreler temizlendi.");
          }
        }
        else if (res.outcome === "match" && activeApp === "dating" && datingTab === "cards") {
          datingSelected = card.id;
        } else if (res.outcome === "like") toast("Beğeni gönderildi.");
        await loadAllData(false);
      } catch { toast("Bağlantı kesildi. Tinder’ı yenile."); }
      finally {
        if (hero) delete hero.dataset.exit;
        datingBusy = false;
      }
    };
    screen.querySelectorAll("[data-vote]").forEach(b => b.onclick = () => vote(b.dataset.vote));
    const hero = find(".mc-date-card");
    if (!hero) return;
    let start = null, dragged = false;
    hero.addEventListener("click", ev => {
      if (dragged && ev.detail) {
        ev.preventDefault();
        ev.stopPropagation();
      }
    }, true);
    hero.onpointerdown = ev => {
      if (!ev.isPrimary || ev.button !== 0 || datingBusy) return;
      start = ev.clientX;
      dragged = false;
      (ev.target.closest(".mc-date-open") || hero).setPointerCapture(ev.pointerId);
    };
    hero.onpointermove = ev => {
      if (start === null || !ev.isPrimary) return;
      const dx = ev.clientX - start;
      if (Math.abs(dx) > 8) dragged = true;
      hero.style.transform = `translateX(${dx}px) rotate(${dx/18}deg)`;
    };
    hero.onpointerup = hero.onpointercancel = ev => {
      if (start === null || !ev.isPrimary) return;
      const dx = ev.clientX - start;
      start = null;
      hero.style.transform = "";
      if (Math.abs(dx) > 8 || ev.type === "pointercancel") dragged = true;
      if (ev.type === "pointerup" && Math.abs(dx) > 65) vote(dx > 0 ? "like" : "pass");
    };
  }

  /* ==================== APP 1: MESAJLAR (iMessage) ==================== */
  function renderSmsApp(screen) {
    const contacts = (phoneState && phoneState.contacts) || [];

    if (!activeSmsContact) {
      const addForm = showAddContact
        ? '<div class="mc-v2-card">' +
          '  <h4>➕ Yeni Kişi Ekle</h4>' +
          '  <input class="mc-v2-input" id="mc-sms-new-name" placeholder="Kişi adı (ör. Valeria, Mert...)">' +
          '  <input class="mc-v2-input" id="mc-sms-new-role" placeholder="Rol / Yakınlık (ör. İş arkadaşı, Komşu)">' +
          '  <div class="mc-v2-btn-row">' +
          '    <button type="button" class="mc-v2-btn good" id="mc-sms-new-save">Kaydet</button>' +
          '    <button type="button" class="mc-v2-btn secondary" id="mc-sms-new-cancel">Vazgeç</button>' +
          '  </div>' +
          '</div>'
        : "";

      const rowsHtml = contacts.length
        ? contacts.map((c) => {
            let avSrc = String(c.avatar_url || "").trim();
            if (avSrc && !/^https?:\/\/|^\//i.test(avSrc)) avSrc = "/" + avSrc.replace(/^\/+/, "");
            const match = phoneState.dating?.matches.find(p => p.name === c.name);
            const av = match && !c.personal_photo ? datingPhoto(match) : avSrc
              ? '<img src="' + esc(avSrc) + '" alt="" onerror="this.remove()">'
              : esc(c.emoji || "👤");
            const badge = c.unread ? '<span class="mc-v2-badge good">' + c.unread + '</span>' : '';
            return '<button type="button" class="mc-sms-row" data-contact="' + esc(c.name) + '">' +
              '<div class="mc-sms-av">' + av + '</div>' +
              '<div class="mc-sms-info">' +
              '  <div class="mc-sms-name"><span>' + esc(c.name) + '</span>' + badge + '</div>' +
              '  <div class="mc-sms-prev">' + esc(c.last_text || c.role || "Mesaj göndermek için dokun") + '</div>' +
              '</div></button>';
          }).join("")
        : '<div class="mc-v2-card"><p class="mc-v2-muted">Henüz rehberde kişi yok. Sağ üstten <b>+ Kişi</b> ile hikâyedeki istediğin karakteri ekleyebilirsin.</p></div>';

      screen.innerHTML = appBarHtml("Mesajlar", '<button type="button" class="mc-ios-appact" id="mc-sms-add-btn">+ Kişi</button>') +
        '<div class="mc-v2-body">' + addForm + rowsHtml + '</div>';
      bindAppBar(screen);

      screen.querySelector("#mc-sms-add-btn").addEventListener("click", () => {
        showAddContact = !showAddContact;
        render();
      });
      if (showAddContact) {
        screen.querySelector("#mc-sms-new-cancel").addEventListener("click", () => { showAddContact = false; render(); });
        screen.querySelector("#mc-sms-new-save").addEventListener("click", async () => {
          const nm = (screen.querySelector("#mc-sms-new-name").value || "").trim();
          const rl = (screen.querySelector("#mc-sms-new-role").value || "").trim();
          if (!nm) { toast("Kişi adı yaz."); return; }
          const res = await postJson("/__local_phone/contacts/add", { conv_id: selectedConvId, name: nm, role: rl });
          if (res && res.ok) {
            showAddContact = false;
            activeSmsContact = nm;
            toast(nm + " rehbere eklendi!");
            loadAllData(false);
          } else toast((res && res.error) || "Eklenemedi.");
        });
      }
      screen.querySelectorAll(".mc-sms-row").forEach((r) => {
        r.addEventListener("click", async () => {
          activeSmsContact = r.getAttribute("data-contact") || "";
          render();
        });
      });
      return;
    }

    renderThread(screen, activeSmsContact);
  }

  function renderThread(screen, contact, match=null) {
    const cid = selectedConvId;
    const history = phoneState.threads?.[contact] || [];
    const pending = smsSending?.cid === cid && smsSending.contact === contact;
    const msgs = pending ? history.concat({from:"user",text:smsSending.text,story_time:phoneState.story_time}) : history;
    if (isOpen && history.some(m => m.from === "npc" && !m.read)) {
      const through_id = history.at(-1).id;
      postJson("/__local_phone/sms/read", {conv_id:cid, contact, through_id}).then(res => {
        if (!res.ok || cid !== selectedConvId) return;
        const thread = phoneState?.threads?.[contact] || [];
        const end = through_id ? thread.findIndex(m => m.id === through_id) + 1 : thread.length;
        let read = 0;
        for (const m of thread.slice(0,end)) {
          if (m.from === "npc" && !m.read) { m.read = true; read++; }
        }
        const person = phoneState.contacts.find(c => c.name === contact);
        if (person) person.unread = Math.max(0,person.unread - read);
        phoneState.unread_total = Math.max(0,phoneState.unread_total - read);
        if (read && activeApp==="home") render();
        if (read && activeApp==="dating" && !datingSelected) render();
      }).catch(() => {});
    }
    const bubblesHtml = msgs.length
      ? msgs.map((m) =>
          '<div class="mc-sms-bubble ' + (m.from === "user" ? "user" : "npc") + '">' +
          '<div>' + esc(m.text) + '</div>' +
          '<div class="mc-sms-ts">' + esc(m.story_time || "") + (m.from === "user" ? " ✓✓" : "") + '</div>' +
          '</div>'
        ).join("")
      : '<div class="mc-v2-muted" style="text-align:center;margin-top:24px">💬 ' + esc(contact) + ' ile sohbet başlat. Gönderdiğin mesaja aktif yapay zeka karakterin ağzından anında cevap verir.</div>';

    const typingHtml = pending
      ? '<div class="mc-sms-bubble npc" style="opacity:0.75">••• yazıyor...</div>'
      : "";

    screen.innerHTML = appBarHtml(
      match ? "Tinder" : contact,
      '<button type="button" class="mc-ios-appact" id="mc-sms-to-chat" title="Son mesajı ana hikâyeye aktar">↩ Hikâye</button>',
      match ? "Mesajlar" : "Kişiler",
      match ? "dating" : "sms-list"
    ) + (match ? `<div class="mc-date-thread">
        <button type="button" data-view-profile><span>${datingPhoto(match)}</span>
          <span>${esc(contact)}, ${match.age}<small>Profili görüntüle ›</small></span></button>
        <button type="button" data-call>Ara</button>
      </div>` : "") +
      '<div class="mc-sms-thread" id="mc-sms-thread">' + bubblesHtml + typingHtml + '</div>' +
      '<div class="mc-sms-composer">' +
      '  <input class="mc-v2-input" id="mc-sms-input" placeholder="' + esc(contact) + ' kişisine mesaj..."' + (smsSending ? ' disabled' : '') + '>' +
      '  <button type="button" class="mc-sms-send-btn" id="mc-sms-send"' + (smsSending ? ' disabled' : '') + '>↑</button>' +
      '</div>';
    bindAppBar(screen);

    const input = screen.querySelector("#mc-sms-input");
    input.maxLength = 800;
    input.value = messageDrafts.get(contact) || "";
    input.oninput = () => input.value ? messageDrafts.set(contact,input.value) : messageDrafts.delete(contact);
    if (match) {
      input.placeholder = "Mesaj yaz…";
      screen.querySelector("[data-view-profile]").onclick = () => {
        datingTab = "matches"; datingSelected = match.id; render();
      };
      screen.querySelector("[data-call]").onclick = () => initiateWrittenCall(contact, "");
    }
    const thEl = screen.querySelector("#mc-sms-thread");
    if (thEl) thEl.scrollTop = thEl.scrollHeight;

    const toChatBtn = screen.querySelector("#mc-sms-to-chat");
    if (toChatBtn) {
      toChatBtn.addEventListener("click", () => {
        const last = msgs[msgs.length - 1];
        const line = last
          ? `*Telefonundan ${contact} ile olan mesajlaşmasına baktı.*`
          : `*Telefonundan ${contact} kişisine mesaj atmaya hazırlandı.*`;
        injectChatText(line);
      });
    }

    const doSend = async () => {
      if (smsSending) return;
      const inp = screen.querySelector("#mc-sms-input");
      const txt = (inp ? inp.value : "").trim();
      if (!txt) return;
      smsSending = {cid, contact, text:txt};
      messageDrafts.delete(contact);
      render();
      try {
        const res = await postJson("/__local_phone/sms/send", {conv_id:cid, contact, text:txt});
        if (cid !== selectedConvId) return;
        if (!res?.ok) {
          messageDrafts.set(contact,txt);
          toast(res?.error || "Mesaj gönderilemedi.");
        } else if (v2State && res.psych) v2State.psych = res.psych;
      } catch (e) {
        if (cid === selectedConvId) {
          messageDrafts.set(contact,txt);
          toast("Bağlantı hatası: " + e.message);
        }
      } finally {
        smsSending = null;
        if (cid === selectedConvId) await loadAllData(false);
        else render();
      }
    };
    screen.querySelector("#mc-sms-send").addEventListener("click", doSend);
    screen.querySelector("#mc-sms-input").addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" && !ev.shiftKey) { ev.preventDefault(); doSend(); }
    });
  }

  /* ==================== APP 2: BANKA (MeirBank — Live Rulebook Sync) ==================== */
  function renderBankApp(screen) {
    const bank = (phoneState && phoneState.bank) || { balance: 0, currency: "₺", accounts: [], transactions: [], iban: "" };
    const accounts = Array.isArray(bank.accounts) ? bank.accounts : [];
    const contacts = (phoneState && phoneState.contacts) || [];
    const uName = (phoneState && phoneState.user_name) || "Deniz";
    const txs = (bank.transactions || []).slice().reverse();
    const rbHist = (v2State && v2State.rb_history) || [];
    const activeBot = getActiveBotMessageFromReact();
    const activeMid = (activeBot && activeBot.id) || (phoneState && phoneState.active_message_id) || "";

    const accOptsHtml = accounts.length > 1
      ? accounts.map((a) =>
          '<option value="' + esc(a.meter_id) + '">' + esc((a.kind === "investment" ? "📈 " : "🏦 ") + a.label + " (" + fmtMoney(a.balance, a.currency) + ")") + '</option>'
        ).join("")
      : "";

    let tabBody = "";
    if (bankTab === "credit") {
      const card = bank.credit;
      const due = card?.debt && card.due <= phoneState?.story_date;
      tabBody = card ? `<section class="mc-credit">
        <div class="mc-credit-top"><span>MeirBank · Kredi</span><b>•••• ${esc(card.last4)}</b></div>
        <small>Dönem borcu</small><strong>${esc(fmtMoney(card.debt,card.currency))}</strong>
        <progress value="${card.debt}" max="${card.limit}"></progress>
        <div>Kullanılabilir limit · ${esc(fmtMoney(card.limit-card.debt,card.currency))}</div>
        <div>Kart limiti · ${esc(fmtMoney(card.limit,card.currency))}</div></section>
        <div class="mc-v2-card">
          <h4>Her ayın ${card.day}. günü otomatik ödeme</h4>
          <p>${card.due ? "Son ödeme · " + esc(card.due.split("-").reverse().join(".")) : "Ödenecek borç yok."}</p>
          ${due ? '<p class="mc-late">Ödeme bekliyor. Ana hesapta yeterli bakiye ve aynı para birimi gerekli.</p>' : ""}
          <button class="mc-v2-btn good" id="mc-pay-card" ${card.debt ? "" : "disabled"}>Borcun tamamını öde</button>
          <p class="mc-v2-muted">Kartını MeirAir, Rota, Uber, Uber Eats, HotSecret ve mağazalarda ödeme sırasında seçebilirsin. İptal için borcu kapat.</p>
          <button class="mc-v2-btn danger" id="mc-cancel-card" ${card.debt ? "disabled" : ""}>Kartı iptal et</button>
        </div>` : `<div class="mc-v2-card">
          <h4>Kredi kartı çıkar</h4>
          <label>Kart limiti (${esc(bank.currency)})<input class="mc-v2-input" type="number" min="1" max="1000000000" id="mc-card-limit" value="10000"></label>
          <label>Aylık ödeme günü<select class="mc-v2-select" id="mc-card-day">
          ${Array.from({length:28},(_,i)=>`<option value="${i+1}"${i===9?" selected":""}>Her ayın ${i+1}. günü</option>`).join("")}</select></label>
          <p class="mc-v2-muted">Hikâyede ödeme günü geldiğinde borcun tamamı ana hesabından alınır. Bakiye yetmezse borç açık kalır.</p>
          <button class="mc-v2-btn good" id="mc-issue-card">Kartı oluştur</button></div>`;
    } else if (bankTab === "transfer") {
      const opts = contacts.map((c) => '<option value="' + esc(c.name) + '">' + esc(c.name) + '</option>').join("");
      const internalCard = accounts.length > 1
        ? '<div class="mc-v2-card">' +
          '  <h4>🔁 Hesaplar Arası Virman</h4>' +
          '  <label class="mc-v2-muted" style="font-size:11px">Kaynak Hesap</label>' +
          '  <select class="mc-v2-select" id="mc-bank-v-from">' + accOptsHtml + '</select>' +
          '  <label class="mc-v2-muted" style="font-size:11px">Hedef Hesap</label>' +
          '  <select class="mc-v2-select" id="mc-bank-v-to">' +
          accounts.map((a, i) => '<option value="' + esc(a.meter_id) + '"' + (i === 1 ? ' selected' : '') + '>' + esc((a.kind === "investment" ? "📈 " : "🏦 ") + a.label + " (" + fmtMoney(a.balance, a.currency) + ")") + '</option>').join("") +
          '  </select>' +
          '  <input class="mc-v2-input" id="mc-bank-v-amt" type="number" min="1" step="any" placeholder="Virman Tutarı (' + esc(bank.currency) + ')">' +
          '  <button type="button" class="mc-v2-btn" id="mc-bank-virman-btn" style="width:100%">🔁 Hesaplar Arası Aktar</button>' +
          '</div>'
        : "";
      tabBody = [
        '<div class="mc-v2-card">',
        '  <h4>💸 Kişiye Para Gönder (Havale / EFT)</h4>',
        (accOptsHtml ? '<select class="mc-v2-select" id="mc-bank-src-acc">' + accOptsHtml + '</select>' : ''),
        (opts ? '<select class="mc-v2-select" id="mc-bank-to-sel"><option value="">Rehberden seç (veya aşağıya yaz)</option>' + opts + '</select>' : ''),
        '  <input class="mc-v2-input" id="mc-bank-to" placeholder="Alıcı adı (ör. Valeria)">',
        '  <input class="mc-v2-input" id="mc-bank-amt" type="number" min="1" step="any" placeholder="Tutar (' + esc(bank.currency) + ')">',
        '  <input class="mc-v2-input" id="mc-bank-note" placeholder="Açıklama (isteğe bağlı)">',
        '  <button type="button" class="mc-v2-btn good" id="mc-bank-send-btn" style="width:100%">💸 Gönder</button>',
        '</div>',
        internalCard,
      ].join("");
    } else if (bankTab === "deposit") {
      tabBody = [
        '<div class="mc-v2-card">',
        '  <h4>➕ Gelir / Nakit Ekle</h4>',
        (accOptsHtml ? '<select class="mc-v2-select" id="mc-bank-dep-acc">' + accOptsHtml + '</select>' : ''),
        '  <input class="mc-v2-input" id="mc-bank-dep-title" placeholder="Kaynak (ör. Maaş, Prim, Satış)" value="Maaş / Gelir">',
        '  <input class="mc-v2-input" id="mc-bank-dep-amt" type="number" min="1" step="any" placeholder="Tutar (' + esc(bank.currency) + ')">',
        '  <button type="button" class="mc-v2-btn good" id="mc-bank-dep-btn" style="width:100%">➕ Hesaba Ekle</button>',
        '</div>',
      ].join("");
    } else {
      const multiAccCard = accounts.length > 1
        ? '<div class="mc-v2-card">' +
          '  <h4>📊 Hesaplarım <span class="mc-v2-badge good">Toplam ' + esc(fmtMoney(bank.total_net_worth != null ? bank.total_net_worth : bank.balance, bank.currency)) + '</span></h4>' +
          accounts.map((a) =>
            '<div class="mc-bank-acc-row">' +
            '  <span>' + (a.kind === "investment" ? "📈 " : "🏦 ") + esc(a.label) + (a.local && bank.account_types?.[a.kind] ? " · " + esc(bank.account_types[a.kind]) : "") + (a.kind === "primary" ? ' <span class="mc-v2-badge good" style="font-size:9px">Ana</span>' : '') + '</span>' +
            '  <strong>' + esc(fmtMoney(a.balance, a.currency)) + '</strong>' +
            (a.local && a.meter_id !== "local-main" && !a.balance ?
              `<button class="mc-v2-btn danger" data-close-account="${esc(a.meter_id)}">Sil</button>` : "") +
            '</div>'
          ).join("") +
          '</div>'
        : "";
      const txHtml = txs.length
        ? txs.slice(0, 15).map((tx) => {
            const isPos = Number(tx.amount) >= 0;
            const sign = isPos ? "+" : "";
            return '<div class="mc-tx-row">' +
              '<div style="min-width:0"><div style="font-weight:600;overflow:hidden;text-overflow:ellipsis">' + esc(tx.title) + '</div>' +
              '<div class="mc-v2-muted">' + esc(tx.story_time || "") + (tx.account ? ' · ' + esc(tx.account) : (tx.party ? ' · ' + esc(tx.party) : '')) + '</div></div>' +
              '<div class="mc-tx-amt ' + (isPos ? 'pos' : 'neg') + '">' + sign + esc(fmtMoney(tx.amount, tx.currency || bank.currency)) + '</div></div>';
          }).join("")
        : '<p class="mc-v2-muted">Henüz hesap hareketi yok. Havale veya alışveriş yaptığında dekontlar burada görünür.</p>';

      const types = bank.account_types || {};
      const open = `<div class="mc-v2-card">
        <h4>Piyasa <span class="mc-v2-badge ${bank.market_open ? "good" : ""}">${bank.market_open ? "Açık" : "Kapalı"}</span></h4>
        <p class="mc-v2-muted">Hikâyede hafta içi 09.00–17.00 arasında her yeni turda yatırım değerleri değişir. Tutarlar simülasyondur.</p>
        <details><summary>Yeni hesap aç</summary>
          <input class="mc-v2-input" id="mc-label" maxlength="36" placeholder="Hesap adı">
          <select class="mc-v2-select" id="mc-kind" aria-label="Hesap türü">${Object.entries(types).map(([k,v]) =>
            `<option value="${esc(k)}">${esc(v)}</option>`).join("")}</select>
          <button type="button" class="mc-v2-btn" id="mc-create-account">Hesap aç</button>
          <p class="mc-v2-muted">Yeni hesabına Transfer sekmesinden para aktarabilirsin.</p>
        </details></div>`;
      tabBody = multiAccCard + open + '<div class="mc-v2-card"><h4>📜 Son Hareketler ' +
        (rbHist.length ? '<button type="button" class="mc-v2-btn secondary" id="mc-v2-rb-undo" style="padding:3px 8px;font-size:11px">↩️ Geri Al</button>' : '') +
        '</h4>' + txHtml + '</div>';
    }

    screen.innerHTML = appBarHtml("MeirBank") +
      '<div class="mc-v2-body">' +
      '  <div class="mc-bank-card">' +
      '    <div style="display:flex;justify-content:space-between;align-items:center;gap:6px">' +
      '      <span style="font-size:12px;font-weight:700;color:#a7f3d0">MEIRBANK BLACK</span>' +
      '      <span class="mc-v2-badge ' + (bank.linked_rulebook ? 'good' : 'warn') + '">' + (bank.linked_rulebook ? ('● ' + esc(bank.meter_label || 'Rulebook')) : 'Yerel Hesap') + '</span>' +
      '    </div>' +
      '    <div class="mc-bank-bal">' + esc(fmtMoney(bank.balance, bank.currency)) + '</div>' +
      (bank.debt > 0 ? '<div style="font-size:11.5px;color:#fca5a5;margin-bottom:8px">Toplam Borç: ' + esc(fmtMoney(bank.debt, bank.currency)) + '</div>' : '') +
      '    <div style="display:flex;justify-content:space-between;font-size:11px;opacity:0.85;margin-bottom:8px"><span>' + esc(uName.toUpperCase()) + '</span><span>•••• ' + esc(bank.card_last4 || "4829") + '</span></div>' +
      '    <div class="mc-bank-iban"><span>' + esc(bank.iban) + '</span><button type="button" class="mc-ios-appact" id="mc-copy-iban" style="padding:2px 6px;font-size:10px">Kopyala</button></div>' +
      '  </div>' +
      '  <div class="mc-ios-seg">' +
      '    <button type="button" data-btab="overview" class="' + (bankTab === "overview" ? "active" : "") + '">Hesaplar</button>' +
      '    <button type="button" data-btab="credit" class="' + (bankTab === "credit" ? "active" : "") + '">Kart</button>' +
      '    <button type="button" data-btab="transfer" class="' + (bankTab === "transfer" ? "active" : "") + '">Transfer</button>' +
      '    <button type="button" data-btab="deposit" class="' + (bankTab === "deposit" ? "active" : "") + '">Gelir</button>' +
      '  </div>' +
      tabBody +
      '</div>';
    bindAppBar(screen);

    screen.querySelectorAll("[data-btab]").forEach((b) => {
      b.addEventListener("click", () => { bankTab = b.getAttribute("data-btab"); render(); });
    });
    const issue = screen.querySelector("#mc-issue-card");
    if (issue) issue.onclick = () => phoneAction(issue,"bank/issue",{
      limit:screen.querySelector("#mc-card-limit").value, day:screen.querySelector("#mc-card-day").value
    },"Kredi kartın hazır.");
    const cancel = screen.querySelector("#mc-cancel-card");
    if (cancel) cancel.onclick = () => {
      if (confirm("Kredi kartı iptal edilsin mi?")) phoneAction(cancel,"bank/cancel",{},"Kart iptal edildi.");
    };
    const pay = screen.querySelector("#mc-pay-card");
    if (pay) pay.onclick = () => phoneAction(pay,"bank/pay",{},"Kart borcu ödendi.");
    screen.querySelectorAll("[data-close-account]").forEach(b => b.onclick = () => {
      if (confirm("Bu sıfır bakiyeli hesap silinsin mi?"))
        phoneAction(b,"bank/close",{meter_id:b.dataset.closeAccount},"Hesap silindi.");
    });
    const create = screen.querySelector("#mc-create-account");
    if (create) create.onclick = () => phoneAction(create, "bank/open", {
      label: screen.querySelector("#mc-label").value, kind: screen.querySelector("#mc-kind").value
    }, "Hesap açıldı.");
    const cpBtn = screen.querySelector("#mc-copy-iban");
    if (cpBtn) {
      cpBtn.addEventListener("click", () => {
        if (navigator.clipboard) navigator.clipboard.writeText(bank.iban || "").catch(() => {});
        toast("IBAN kopyalandı!");
      });
    }
    const selTo = screen.querySelector("#mc-bank-to-sel");
    if (selTo) {
      selTo.addEventListener("change", () => {
        if (selTo.value) screen.querySelector("#mc-bank-to").value = selTo.value;
      });
    }
    const sendBtn = screen.querySelector("#mc-bank-send-btn");
    if (sendBtn) {
      sendBtn.addEventListener("click", async () => {
        const to = (screen.querySelector("#mc-bank-to").value || "").trim();
        const amt = Number(screen.querySelector("#mc-bank-amt").value || 0);
        const note = (screen.querySelector("#mc-bank-note").value || "").trim();
        const srcAccEl = screen.querySelector("#mc-bank-src-acc");
        const meterId = srcAccEl ? srcAccEl.value : (bank.meter_id || "");
        if (!to || amt <= 0) { toast("Alıcı ve tutar girin."); return; }
        const res = await postJson("/__local_phone/bank/transfer", { conv_id: selectedConvId, to, amount: amt, note, meter_id: meterId, active_msg_id: activeMid });
        if (res && res.ok) {
          if (res.rulebook_snapshot) pushRulebookSnapshotToHud(res.target_message_id || activeMid, res.rulebook_snapshot);
          if (phoneState && res.bank) phoneState.bank = res.bank;
          toast(to + " hesabına " + fmtMoney(amt, bank.currency) + " gönderildi!");
          bankTab = "overview";
          render();
          loadAllData(false);
        } else toast((res && res.error) || "Havale başarısız.");
      });
    }
    const virmanBtn = screen.querySelector("#mc-bank-virman-btn");
    if (virmanBtn) {
      virmanBtn.addEventListener("click", async () => {
        const fromId = (screen.querySelector("#mc-bank-v-from").value || "").trim();
        const toId = (screen.querySelector("#mc-bank-v-to").value || "").trim();
        const amt = Number(screen.querySelector("#mc-bank-v-amt").value || 0);
        if (!fromId || !toId || amt <= 0) { toast("Kaynak, hedef ve tutar girin."); return; }
        const res = await postJson("/__local_phone/bank/internal-transfer", {
          conv_id: selectedConvId, from_meter_id: fromId, to_meter_id: toId, amount: amt, active_msg_id: activeMid,
        });
        if (res && res.ok) {
          if (res.rulebook_snapshot) pushRulebookSnapshotToHud(res.target_message_id || activeMid, res.rulebook_snapshot);
          if (phoneState && res.bank) phoneState.bank = res.bank;
          toast("Hesaplar arası virman tamamlandı!");
          bankTab = "overview";
          render();
          loadAllData(false);
        } else toast((res && res.error) || "Virman başarısız.");
      });
    }
    const depBtn = screen.querySelector("#mc-bank-dep-btn");
    if (depBtn) {
      depBtn.addEventListener("click", async () => {
        const title = (screen.querySelector("#mc-bank-dep-title").value || "Gelir").trim();
        const amt = Number(screen.querySelector("#mc-bank-dep-amt").value || 0);
        const dstAccEl = screen.querySelector("#mc-bank-dep-acc");
        const meterId = dstAccEl ? dstAccEl.value : (bank.meter_id || "");
        if (amt <= 0) { toast("Geçerli tutar girin."); return; }
        const res = await postJson("/__local_phone/bank/deposit", { conv_id: selectedConvId, title, amount: amt, meter_id: meterId, active_msg_id: activeMid });
        if (res && res.ok) {
          if (res.rulebook_snapshot) pushRulebookSnapshotToHud(res.target_message_id || activeMid, res.rulebook_snapshot);
          if (phoneState && res.bank) phoneState.bank = res.bank;
          toast("Hesaba " + fmtMoney(amt, bank.currency) + " eklendi!");
          bankTab = "overview";
          render();
          loadAllData(false);
        } else toast((res && res.error) || "İşlem başarısız.");
      });
    }
    const undoBtn = screen.querySelector("#mc-v2-rb-undo");
    if (undoBtn) {
      undoBtn.addEventListener("click", async () => {
        const res = await postJson("/__local_lms/v2/rulebook/undo/" + encodeURIComponent(selectedConvId), { active_msg_id: activeMid });
        if (res && res.ok) {
          if (res.rulebook_snapshot) pushRulebookSnapshotToHud(res.target_message_id || activeMid, res.rulebook_snapshot);
          if (phoneState && res.bank) phoneState.bank = res.bank;
          render();
        }
        toast((res && res.ok) ? "Son Rulebook işlemi geri alındı!" : ((res && res.error) || "Geri alınamadı."));
        loadAllData(false);
      });
    }
  }

  // Store data is loaded only when a department is opened. No photos in story prompts.
  function productPhoto(item) {
    if (!item.image) return `<span class="mc-shop-ico">${esc(item.emoji || "📦")}</span>`;
    const label = (item.representative ? "Temsili görsel · " : "") + item.name;
    return `<button type="button" class="mc-product-photo" data-photo="${esc(item.image)}" data-caption="${esc(label)}" aria-label="${esc(label)} fotoğrafını büyüt">
      <span>${esc(item.emoji || "📦")}</span><img alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" src="${esc(item.image)}">
      ${item.representative ? "<small>Temsili</small>" : ""}
    </button>`;
  }

  function bindProductPhotos(root) {
    root.querySelectorAll("[data-photo]").forEach(b => {
      const img = b.querySelector("img");
      img.onerror = () => { img.hidden = true; };
      if (img.complete && !img.naturalWidth && img.loading !== "lazy") img.hidden = true;
      b.onclick = () => {
        const dialog = document.createElement("dialog");
        dialog.className = "mc-photo-viewer";
        dialog.setAttribute("aria-label", b.dataset.caption);
        const url = b.dataset.photo;
        const large = url.replace("_small.jpg", "_large.jpg").replace("_thumb.jpg",".jpg")
          .replace("w=640&","w=1400&").replace("/UrunResimleri/thumb/","/UrunResimleri/buyuk/")
          .replace(/mnpadding\/(480\/640|600\/800)\//, "mnpadding/1200/1600/");
        dialog.innerHTML = `<button type="button" aria-label="Kapat">×</button>
          <img alt="${esc(b.dataset.caption)}" referrerpolicy="no-referrer">
          <p>${esc(b.dataset.caption)}</p>`;
        const photo = dialog.querySelector("img");
        photo.onerror = () => {
          if (photo.getAttribute("src") !== url) photo.src = url;
          else { photo.hidden = true; dialog.querySelector("p").textContent = "Görsel şu an yüklenemiyor."; }
        };
        photo.src = large;
        dialog.onclick = () => dialog.close();
        dialog.onclose = () => dialog.parentNode?.removeChild(dialog);
        document.body.appendChild(dialog);
        dialog.showModal();
      };
    });
  }

  function loadStore(store, currency) {
    const key = store + currency;
    if (catalogCache.has(key)) return catalogCache.get(key);
    if (!selectedConvId) return null;
    catalogCache.set(key, null);
    const params = new URLSearchParams({store, conv_id:selectedConvId, active_msg_id:phoneState.active_message_id || ""});
    apiJson("/__local_phone/shop/catalog?" + params).then(r => {
      if (!r.items || r.currency !== currency) throw Error();
      // Interleave categories so a department opens on a varied selection.
      const counts = new Map();
      const ranked = r.items.map(item => {
        const group = item.category + "|" + item.gender;
        const rank = counts.get(group) || 0;
        counts.set(group, rank + 1);
        return {item, rank};
      });
      catalogCache.set(key, ranked.sort((a,b) => a.rank - b.rank).map(e => e.item));
    }).catch(() => catalogCache.set(key, false)).finally(() => {
      if (activeApp === store && shopTab === "store") render();
    });
    return null;
  }

  function renderShopApp(screen) {
    const bank = (phoneState && phoneState.bank) || { balance: 0, currency: "₺" };
    const shop = (phoneState && phoneState.shop) || { catalog: [], cart: [], inventory: [] };
    const store = activeApp, [storeTitle, department] = stores[store];
    const title = shopTab === "inventory" ? "Envanter" : storeTitle;
    const gendered = store === "veste" || store === "mira";
    const cart = shop.cart || [];
    const inv = shop.inventory || [];
    const cur = bank.currency || "₺";

    let subHtml = "";
    if (shopTab === "cart") {
      const total = cart.reduce((acc, x) => acc + Number(x.price || 0), 0);
      const rows = cart.length
        ? cart.map((it) =>
            '<div class="mc-shop-item">' +
            '<div class="mc-shop-ico">' + esc(it.emoji || "🛍️") + '</div>' +
            '<div class="mc-shop-info"><div style="font-size:12.5px;font-weight:700">' + esc(it.name) + '</div>' +
            '<div class="mc-shop-price">' + esc(fmtMoney(it.price, cur)) + '</div></div>' +
            '<button type="button" class="mc-v2-btn danger mc-cart-rm" data-id="' + esc(it.id) + '" style="padding:5px 8px;font-size:11px">✕</button>' +
            '</div>'
          ).join("") +
          '<div class="mc-v2-card">' +
          '  <div class="mc-v2-row"><span class="mc-v2-muted">Toplam</span><strong>' + esc(fmtMoney(total, cur)) + '</strong></div>' +
          '  <button type="button" class="mc-v2-btn good" id="mc-shop-checkout" style="width:100%;margin-top:8px">💳 Siparişi Tamamla</button>' +
          '</div>'
        : '<div class="mc-v2-card"><p class="mc-v2-muted">Sepetin boş. Mağazadan ürün ekleyebilirsin.</p></div>';
      subHtml = rows;
    } else if (shopTab === "inventory") {
      subHtml = inv.length
        ? inv.slice().reverse().map((it) =>
            '<div class="mc-shop-item">' +
            (it.listing_id && /^(home|car)\|/.test(it.listing_id) && /^https:\/\/(images\.unsplash\.com|www\.auto-data\.net)\//.test(it.image)
              ? productPhoto(it) : '<div class="mc-shop-ico">' + esc(it.emoji || "📦") + '</div>') +
            '<div class="mc-shop-info">' +
            '  <div style="font-size:12.5px;font-weight:700">' + esc(it.name) + (it.equipped ? ' <span class="mc-v2-badge good">Giydi</span>' : '') + '</div>' +
            '  <div class="mc-v2-muted">' + esc(it.category || "Ürün") + ' · ' + esc(fmtMoney(it.price, it.currency || cur)) + '</div>' +
            (it.listing_id ? '<div class="mc-v2-muted">' + esc([it.country,it.desc].filter(Boolean).join(" · ")) + '</div>' : '') +
            '  <div class="mc-v2-btn-row" style="margin-top:6px">' +
            (it.is_outfit ? '<button type="button" class="mc-v2-btn secondary mc-inv-equip" data-inv="' + esc(it.inv_id) + '" style="padding:4px 8px;font-size:11px">👕 Giydir</button>' : '') +
            '    <button type="button" class="mc-v2-btn secondary mc-inv-use" data-name="' + esc(it.name) + '" style="padding:4px 8px;font-size:11px">🎁 Sohbette Kullan</button>' +
            '  </div>' +
            '</div></div>'
          ).join("")
        : '<div class="mc-v2-card"><p class="mc-v2-muted">Henüz satın alınmış ürün yok.</p></div>';
    } else {
      const catalog = loadStore(store, cur);
      const extras = (shop.catalog || []).filter(i => i.store === store ||
        (!i.store && /^(manual-|shop-ai-|shop-c-)/.test(i.id) &&
          store === (i.is_outfit ? "veste" : i.category === "Teknoloji" ? "volt" : "filem")));
      const allRows = [...extras, ...(catalog || [])].filter(i =>
        !gendered || shopGender === "Tümü" || !i.gender || i.gender === "Unisex" || i.gender === shopGender);
      const groups = store === "veste" ? ["Lüks","Spor giyim","Günlük","İç giyim","Ayakkabı","Şık & Klasik","Dış giyim","Ev giyimi","Plaj"]
        : store === "luma" ? ["Prestij","Günlük"] : [];
      const grouped = allRows.filter(i => !shopGroup || i.group === shopGroup || i.section === shopGroup ||
        (store === "luma" && shopGroup === "Günlük" && !i.group));
      const brands = [...new Set(grouped.map(i => i.brand).filter(Boolean))].sort((a,b)=>a.localeCompare(b,"tr"));
      const base = grouped.filter(i => !shopBrand || shopBrand === i.brand);
      const cats = [...new Set(base.map(i => i.category))].sort((a,b) => a.localeCompare(b, "tr"));
      const tokens = ofFoldTr(shopQuery).split(/\s+/).filter(Boolean);
      const filtered = shopSearchResults || base.filter(i => {
        if (shopCategory !== "Tümü" && i.category !== shopCategory) return false;
        const key = ofFoldTr([i.name, i.desc, i.brand, i.category, i.gender].join(" "));
        return tokens.every(t => key.includes(t));
      });
      const cards = filtered.slice(0, shopLimit).map(it => {
        const payload = esc(JSON.stringify(it.image ? {id:it.id, name:it.name} : it));
        return `<article class="mc-shop-item mc-product">
          ${productPhoto(it)}
          <div class="mc-shop-info">
            <small>${esc(it.brand || "Özel ürün")} · ${esc(it.category)}</small>
            <strong>${esc(it.name)}</strong>
            ${!it.image ? `<small>${esc(it.desc)}</small>` : ""}
            <b>${esc(fmtMoney(it.price,cur))}</b>
            <div><button type="button" class="mc-shop-add" data-item="${payload}">+ Sepet</button>
              <button type="button" class="mc-shop-buy" data-item="${payload}">Satın al</button></div>
          </div></article>`;
      }).join("");
      subHtml = `<section class="mc-store mc-store-${store}">
        <div class="mc-department"><b>${department}</b><span>${filtered.length} ürün</span></div>
        ${gendered ? `<div class="mc-ios-seg">${["Tümü","Kadın","Erkek"].map(g =>
          `<button type="button" data-gender-store="${g}" class="${g === shopGender ? "active" : ""}">${g}</button>`).join("")}</div>` : ""}
        ${groups.length ? `<div class="mc-dept-groups">${["",...groups].map(g =>
          `<button type="button" data-dept="${g}" aria-pressed="${g === shopGroup}">${g || "Hepsi"}</button>`).join("")}</div>` : ""}
        <div class="mc-shop-tools"><input type="search" class="mc-v2-input" id="mc-shop-q" maxlength="80" placeholder="Ürün veya marka" value="${esc(shopQuery)}">
          <button type="button" class="mc-v2-btn" id="mc-shop-go">Ara</button></div>
        <div class="mc-pickers"><select class="mc-v2-input" aria-label="Marka" id="mc-shop-brand">
          <option value="">Tüm markalar</option>${brands.map(b=>`<option${b===shopBrand?" selected":""}>${esc(b)}</option>`).join("")}</select>
        <select class="mc-v2-input" aria-label="Kategori" id="mc-shop-category">${["Tümü",...cats].map(cat =>
          `<option value="${esc(cat)}"${cat === shopCategory ? " selected" : ""}>${esc(cat === "Tümü" ? "Tüm kategoriler" : cat)}</option>`).join("")}</select>
        </div><details><summary>+ Ürün ekle</summary>
          <input class="mc-v2-input" id="mc-product" maxlength="70" placeholder="Ürün adı">
          <input class="mc-v2-input" id="mc-category" maxlength="24" placeholder="Kategori">
          <input class="mc-v2-input" id="mc-price" type="number" min="0.01" step="0.01" placeholder="Fiyat (${esc(cur)})">
          <input class="mc-v2-input" id="mc-desc" maxlength="100" placeholder="Açıklama">
          <label class="mc-v2-row">Giyilebilir <input type="checkbox" id="mc-wear"${store==="veste"?" checked":""}></label>
          <button class="mc-v2-btn" type="button" id="mc-add-product">Kataloğa ekle</button>
        </details>
        ${catalog === null ? "Katalog yükleniyor…" : catalog === false ?
          '<button class="mc-v2-btn" id="mc-shop-retry">Kataloğu tekrar yükle</button>' : ""}
        ${cards || (catalog ? '<div class="mc-v2-muted">Eşleşen ürün yok.</div>' : "")}
        ${filtered.length > shopLimit ? '<button class="mc-v2-btn" id="mc-shop-more">Daha fazla göster</button>' : ""}
        ${shopQuery ? `<button class="mc-v2-btn secondary" id="mc-shop-ai" ${shopSearching ? "disabled" : ""}>${shopSearching ? "Aranıyor…" : "Yapay zekâyla özel ürün oluştur"}</button>` : ""}
      </section>`;
    }

    if (shopTab !== "inventory") subHtml = paymentOptions(bank) + subHtml;
    screen.innerHTML = appBarHtml(title, '<span class="mc-v2-badge good">' + esc(fmtMoney(bank.balance, cur)) + '</span>') +
      '<div class="mc-v2-body">' +
      '  <div class="mc-ios-seg">' +
      '    <button type="button" data-stab="store" class="' + (shopTab === "store" ? "active" : "") + '">🛍️ Mağaza</button>' +
      '    <button type="button" data-stab="cart" class="' + (shopTab === "cart" ? "active" : "") + '">🛒 Sepet (' + cart.length + ')</button>' +
      '    <button type="button" data-stab="inventory" class="' + (shopTab === "inventory" ? "active" : "") + '">📦 Envanter (' + inv.length + ')</button>' +
      '  </div>' +
      subHtml +
      '</div>';
    bindAppBar(screen);

    screen.querySelectorAll("[data-stab]").forEach((b) => {
      b.addEventListener("click", () => { shopTab = b.getAttribute("data-stab"); render(); });
    });
    bindProductPhotos(screen);
    const redraw = () => { shopLimit = 24; shopSearchResults = null; render(); };
    const brandPicker = screen.querySelector("#mc-shop-brand");
    if (brandPicker) brandPicker.onchange = () => {
      shopBrand = brandPicker.value; shopQuery = ""; shopCategory = "Tümü"; redraw();
    };
    screen.querySelectorAll("[data-dept]").forEach(b => b.onclick = () => {
      shopGroup = b.dataset.dept; shopQuery = shopBrand = ""; shopCategory = "Tümü"; redraw();
    });
    const picker = screen.querySelector("#mc-shop-category");
    if (picker) picker.onchange = () => {
      shopCategory = picker.value; shopQuery = ""; redraw();
    };
    screen.querySelectorAll("[data-gender-store]").forEach(b => b.onclick = () => {
      shopGender = b.dataset.genderStore; shopQuery = shopBrand = ""; shopCategory = "Tümü"; redraw();
    });
    const more = screen.querySelector("#mc-shop-more");
    if (more) more.onclick = () => {
      const y = screen.querySelector(".mc-v2-body").scrollTop;
      shopLimit += 24; render(); screen.querySelector(".mc-v2-body").scrollTop = y;
    };
    const retry = screen.querySelector("#mc-shop-retry");
    if (retry) retry.onclick = () => { catalogCache.delete(store + cur); render(); };
    const add = screen.querySelector("#mc-add-product");
    if (add) add.onclick = () => phoneAction(add, "shop/product", {
      name: screen.querySelector("#mc-product").value, category: screen.querySelector("#mc-category").value,
      price: screen.querySelector("#mc-price").value, desc: screen.querySelector("#mc-desc").value,
      store, gender:shopGender, is_outfit: screen.querySelector("#mc-wear").checked
    }, "Ürün kataloğa eklendi.");
    const doShopSearch = () => {
      const q = (screen.querySelector("#mc-shop-q").value || "").trim();
      shopQuery = q; shopCategory = "Tümü"; redraw();
    };
    const generate = screen.querySelector("#mc-shop-ai");
    if (generate) generate.onclick = async () => {
      const q = shopQuery, cid = selectedConvId;
      shopSearching = true;
      render();
      try {
        const res = await postJson("/__local_phone/shop/search", { conv_id: cid, query: q, store, gender:shopGender });
        shopSearching = false;
        if (activeApp !== store || selectedConvId !== cid || shopQuery !== q) return;
        shopSearchResults = res?.items || [];
        shopCategory = "Tümü";
        render();
      } catch (e) {
        shopSearching = false;
        toast("Arama hatası.");
        render();
      }
    };
    const goBtn = screen.querySelector("#mc-shop-go");
    if (goBtn) goBtn.addEventListener("click", doShopSearch);
    const qInp = screen.querySelector("#mc-shop-q");
    if (qInp) qInp.addEventListener("keydown", (ev) => { if (ev.key === "Enter") { ev.preventDefault(); doShopSearch(); } });

    screen.querySelectorAll(".mc-shop-add").forEach((b) => {
      b.addEventListener("click", async () => {
        const item = JSON.parse(b.getAttribute("data-item"));
        const result = await postJson("/__local_phone/shop/cart", { conv_id: selectedConvId, action: "add", item });
        if (!result.ok) return toast(result.error);
        toast(item.name + " sepete eklendi!");
        const y = screen.querySelector(".mc-v2-body")?.scrollTop || 0;
        await loadAllData(false);
        if (activeApp === store && shopTab === "store") screen.querySelector(".mc-v2-body").scrollTop = y;
      });
    });
    const activeBotShop = getActiveBotMessageFromReact();
    const activeMidShop = (activeBotShop && activeBotShop.id) || (phoneState && phoneState.active_message_id) || "";
    screen.querySelectorAll(".mc-shop-buy").forEach((b) => {
      b.addEventListener("click", async () => {
        const item = JSON.parse(b.getAttribute("data-item"));
        const res = await postJson("/__local_phone/shop/checkout", { conv_id: selectedConvId, item, ...paymentData(screen), active_msg_id: activeMidShop });
        if (res && res.ok) {
          if (res.rulebook_snapshot) pushRulebookSnapshotToHud(res.target_message_id || activeMidShop, res.rulebook_snapshot);
          if (phoneState && res.bank) phoneState.bank = res.bank;
          if (phoneState && phoneState.shop && res.inventory) phoneState.shop.inventory = res.inventory;
          toast("Satın alındı: " + item.name + "!");
          shopTab = "inventory";
          render();
          loadAllData(false);
        } else toast((res && res.error) || "Satın alınamadı.");
      });
    });
    screen.querySelectorAll(".mc-cart-rm").forEach((b) => {
      b.addEventListener("click", async () => {
        await postJson("/__local_phone/shop/cart", { conv_id: selectedConvId, action: "remove", item_id: b.getAttribute("data-id") });
        loadAllData(false);
      });
    });
    const chk = screen.querySelector("#mc-shop-checkout");
    if (chk) {
      chk.addEventListener("click", async () => {
        const res = await postJson("/__local_phone/shop/checkout", { conv_id: selectedConvId, ...paymentData(screen), active_msg_id: activeMidShop });
        if (res && res.ok) {
          if (res.rulebook_snapshot) pushRulebookSnapshotToHud(res.target_message_id || activeMidShop, res.rulebook_snapshot);
          if (phoneState && res.bank) phoneState.bank = res.bank;
          if (phoneState && phoneState.shop) {
            if (res.inventory) phoneState.shop.inventory = res.inventory;
            if (res.cart) phoneState.shop.cart = res.cart;
          }
          toast("Sipariş tamamlandı ve envantere eklendi!");
          shopTab = "inventory";
          render();
          loadAllData(false);
        } else toast((res && res.error) || "Sipariş tamamlanamadı.");
      });
    }
    screen.querySelectorAll(".mc-inv-equip").forEach((b) => {
      b.addEventListener("click", async () => {
        const res = await postJson("/__local_phone/shop/equip", { conv_id: selectedConvId, inv_id: b.getAttribute("data-inv"), active_msg_id: activeMidShop });
        if (res && res.ok) {
          if (res.rulebook_snapshot) pushRulebookSnapshotToHud(res.target_message_id || activeMidShop, res.rulebook_snapshot);
          toast(res.rulebook_synced ? "Kıyafet giyildi ve Rulebook güncellendi!" : "Kıyafet giyildi!");
          loadAllData(false);
        }
      });
    });
    screen.querySelectorAll(".mc-inv-use").forEach((b) => {
      b.addEventListener("click", () => {
        const nm = b.getAttribute("data-name") || "ürün";
        injectChatText(`*Aldığı ${nm} paketini çıkardı.*`);
      });
    });
  }

  /* ==================== APP 4: CHROME (Dual-Tab: Hikâye Ağı + Gerçek Web) ==================== */
  function renderChromeApp(screen) {
    if (chromeReaderPage) {
      const p = chromeReaderPage;
      screen.innerHTML = appBarHtml(
        p.title || "Sayfa",
        p.mode === "web" ? '<a class="mc-ios-appact" href="' + esc(p.url) + '" target="_blank" rel="noopener noreferrer" style="text-decoration:none">↗ Aç</a>' : '',
        "Sonuçlar",
        "chrome-results"
      ) +
        '<div class="mc-v2-body">' +
        '  <div class="mc-chrome-site">' + esc(p.url) + '</div>' +
        '  <div class="mc-chrome-reader"><strong style="display:block;font-size:14px;margin-bottom:8px;color:#fff">' + esc(p.title) + '</strong>' + esc(p.body) + '</div>' +
        '</div>';
      bindAppBar(screen);
      return;
    }

    const isStory = chromeTab === "story";
    const curEntry = isStory ? chromeStoryEntry : chromeWebEntry;
    const curQ = (curEntry && curEntry.query) || "";

    let contentHtml = "";
    if (chromeBusy) {
      contentHtml = '<div class="mc-v2-card" style="text-align:center;padding:24px"><div style="font-size:22px;margin-bottom:6px">🌐</div><div class="mc-v2-muted">' + (isStory ? "Hikâye ağı taranıyor..." : "Gerçek web aranıyor...") + '</div></div>';
    } else if (curEntry) {
      const feat = (curEntry.featured_summary || curEntry.summary)
        ? '<div class="mc-v2-card" style="border-color:rgba(96,165,250,0.35)">' +
          '<h4>✨ ' + esc(curEntry.featured_title || curEntry.query) + '</h4>' +
          '<div style="font-size:12px;line-height:1.5;color:#e4e4e7">' + esc(curEntry.featured_summary || curEntry.summary) + '</div>' +
          '</div>'
        : "";
      const resCards = (curEntry.results || []).map((r, idx) =>
        '<div class="mc-chrome-res">' +
        '  <div class="mc-chrome-site">' + esc(r.site || r.url) + '</div>' +
        '  <div class="mc-chrome-title">' + esc(r.title) + '</div>' +
        '  <div class="mc-chrome-snip">' + esc(r.snippet) + '</div>' +
        '  <div class="mc-v2-btn-row" style="margin-top:6px">' +
        '    <button type="button" class="mc-v2-btn secondary mc-chrome-open" data-idx="' + idx + '" style="padding:4px 9px;font-size:11px">📖 Burada Oku</button>' +
        (!isStory ? '<a class="mc-v2-btn secondary" href="' + esc(r.url) + '" target="_blank" rel="noopener noreferrer" style="padding:4px 9px;font-size:11px;text-decoration:none">↗ Yeni Sekme</a>' : '') +
        '  </div>' +
        '</div>'
      ).join("");
      contentHtml = feat + (resCards || '<div class="mc-v2-card"><p class="mc-v2-muted">' + esc(curEntry.error_note || "Sonuç bulunamadı.") + '</p></div>');
    } else {
      contentHtml = '<div class="mc-v2-card" style="text-align:center;padding:20px 14px">' +
        '<div style="font-size:32px;margin-bottom:6px">' + (isStory ? "🌌" : "🌍") + '</div>' +
        '<div style="font-size:14px;font-weight:700;margin-bottom:6px">' + (isStory ? "Hikâye Ağı (AI Chrome)" : "Gerçek İnternet Araması") + '</div>' +
        '<p class="mc-v2-muted" style="margin:0">' +
        (isStory
          ? "Hikâye evrenindeki haberleri, mekânları, restoranları veya karakter profillerini arat."
          : "Gerçek internette anlık arama yap, sayfaları telefon içi Okuma Modunda aç veya yeni sekmede gez.") +
        '</p></div>';
    }

    screen.innerHTML = appBarHtml("Safari") +
      '<div style="padding:8px 10px 0;background:#131520">' +
      '  <div class="mc-ios-seg">' +
      '    <button type="button" data-ctab="story" class="' + (isStory ? "active" : "") + '">🌌 Hikâye Ağı</button>' +
      '    <button type="button" data-ctab="web" class="' + (!isStory ? "active" : "") + '">🌍 Gerçek Web</button>' +
      '  </div>' +
      '</div>' +
      '<div class="mc-chrome-bar">' +
      '  <input class="mc-v2-input" id="mc-chrome-q" placeholder="' + (isStory ? "Hikâyede ara (ör. lüks restoran, haberler)..." : "Web'de ara veya https:// URL yaz...") + '" value="' + esc(curQ) + '">' +
      '  <button type="button" class="mc-v2-btn" id="mc-chrome-go"' + (chromeBusy ? ' disabled' : '') + '>Ara</button>' +
      '</div>' +
      '<div class="mc-v2-body">' + contentHtml + '</div>';
    bindAppBar(screen);

    screen.querySelectorAll("[data-ctab]").forEach((b) => {
      b.addEventListener("click", () => { chromeTab = b.getAttribute("data-ctab"); render(); });
    });

    const runSearch = async () => {
      const q = (screen.querySelector("#mc-chrome-q").value || "").trim();
      if (!q || chromeBusy) return;
      chromeBusy = true;
      render();
      try {
        if (!isStory && /^https?:\/\//i.test(q)) {
          const r = await postJson("/__local_phone/chrome/read", { url: q });
          chromeBusy = false;
          if (r && r.ok) chromeReaderPage = { title: r.title, url: r.url, body: r.body, mode: "web" };
          else toast((r && r.error) || "Sayfa açılamadı.");
          render();
          return;
        }
        const ep = isStory ? "/__local_phone/chrome/story" : "/__local_phone/chrome/web";
        const res = await postJson(ep, { conv_id: selectedConvId, query: q });
        chromeBusy = false;
        if (res && res.ok && res.entry) {
          if (isStory) chromeStoryEntry = res.entry;
          else chromeWebEntry = res.entry;
        } else toast((res && res.error) || "Arama yapılamadı.");
        render();
      } catch (e) {
        chromeBusy = false;
        toast("Arama hatası: " + e.message);
        render();
      }
    };
    screen.querySelector("#mc-chrome-go").addEventListener("click", runSearch);
    screen.querySelector("#mc-chrome-q").addEventListener("keydown", (ev) => {
      if (ev.key === "Enter") { ev.preventDefault(); runSearch(); }
    });

    screen.querySelectorAll(".mc-chrome-open").forEach((b) => {
      b.addEventListener("click", async () => {
        const idx = Number(b.getAttribute("data-idx"));
        const item = curEntry && curEntry.results && curEntry.results[idx];
        if (!item) return;
        chromeBusy = true;
        render();
        try {
          if (isStory) {
            const r = await postJson("/__local_phone/chrome/story/open", {
              conv_id: selectedConvId, query: curEntry.query, title: item.title, url: item.url, snippet: item.snippet,
            });
            chromeBusy = false;
            if (r && r.ok) chromeReaderPage = { title: r.title, url: r.url, body: r.body, mode: "story" };
          } else {
            const r = await postJson("/__local_phone/chrome/read", { url: item.url });
            chromeBusy = false;
            if (r && r.ok) chromeReaderPage = { title: r.title, url: r.url, body: r.body, mode: "web" };
            else toast((r && r.error) || "Okuma modu açılamadı — Yeni Sekme ile açabilirsin.");
          }
          render();
        } catch (e) {
          chromeBusy = false;
          toast("Sayfa yüklenemedi.");
          render();
        }
      });
    });
  }

  /* ==================== APP 5: DÜNYA & HAVA ==================== */
  function renderWorldApp(screen) {
    const w = (v2State && v2State.world) || {};
    const clk = (v2State && v2State.rulebook_clock) || {};
    const rbMeters = (v2State && v2State.rulebook_meters) || [];
    const tel = (v2State && v2State.telemetry) || {};
    const qScore = tel.quality && tel.quality.score != null ? tel.quality.score : null;
    const qCls = qScore == null ? "" : (qScore >= 85 ? "good" : (qScore >= 65 ? "warn" : "danger"));

    const liveDate = (phoneState && phoneState.story_date) || w.date || "—";
    const liveWeekday = (phoneState && phoneState.story_weekday) || w.weekday || "—";
    const liveTime = (phoneState && phoneState.story_time) || (clk.at ? String(clk.at).slice(11, 16) : (w.time || "—"));
    const liveLoc = (phoneState && phoneState.story_location) || w.location || "Belirtilmedi";
    const liveWeather = (phoneState && phoneState.story_weather) || w.weather || "Açık";

    const rbMetersHtml = rbMeters.length
      ? '<div class="mc-v2-card"><h4>📋 Canlı Rulebook Sayaçları <span class="mc-v2-badge good">' + rbMeters.length + '</span></h4>' +
        rbMeters.map((m) => {
          const st = m.state || {};
          let disp = "—";
          if (m.type === "clock") disp = (clk.at ? String(clk.at).replace("T", " ") : liveTime);
          else if (m.type === "select") disp = st.selected_label || st.text || st.selected || "—";
          else if (m.type === "text") disp = st.text || "—";
          else if (m.type === "collection" || m.type === "journal") disp = String((st.items || []).length || st.value || 0) + " öğe";
          else if (st.value != null) disp = Number(st.value).toLocaleString("tr-TR", { maximumFractionDigits: 2 }) + (m.unit ? (" " + m.unit) : "");
          return '<div class="mc-v2-row"><span class="mc-v2-muted">' + esc(m.label) + '</span><strong style="max-width:58%;text-align:right;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">' + esc(disp) + '</strong></div>';
        }).join("") + '</div>'
      : "";

    screen.innerHTML = appBarHtml("Dünya & Hava") +
      '<div class="mc-v2-body">' +
      '<div class="mc-v2-card">' +
      '  <h4>🌍 Yaşayan Dünya Durumu <span class="mc-v2-badge">' + esc(w.season || "İlkbahar") + '</span></h4>' +
      '  <div class="mc-v2-row"><span class="mc-v2-muted">Tarih & Gün</span><strong>' + esc(liveDate + " · " + liveWeekday) + '</strong></div>' +
      '  <div class="mc-v2-row"><span class="mc-v2-muted">Saat / Vakit</span><strong>' + esc(liveTime + (w.time_of_day ? (" (" + w.time_of_day + ")") : "")) + '</strong></div>' +
      '  <div class="mc-v2-row"><span class="mc-v2-muted">Hava Durumu</span><strong>' + esc(liveWeather) + '</strong></div>' +
      '  <div class="mc-v2-row"><span class="mc-v2-muted">Aktif Konum</span><strong>' + esc(liveLoc) + '</strong></div>' +
      '</div>' +
      rbMetersHtml +
      '<div class="mc-v2-card">' +
      '  <h4>Hikâye dünyasını düzenle</h4>' +
      `<label>Tarih<input class="mc-v2-input" type="date" id="mc-date" value="${esc(liveDate)}"></label>
       <label>Saat<input class="mc-v2-input" type="time" id="mc-time" value="${esc(liveTime)}"></label>` +
      (phoneState && phoneState.location_options && phoneState.location_options.length
        ? '<select class="mc-v2-select" id="mc-v2-w-loc">' +
          phoneState.location_options.map(opt => '<option value="' + esc(opt.id) + '"' +
            (opt.label === liveLoc ? ' selected' : '') + '>' + esc(opt.label) + '</option>').join("") + '</select>'
        : '<input class="mc-v2-input" id="mc-v2-w-loc" placeholder="Konum (ör. Miami / Sahil)" value="' + esc(liveLoc === "Belirtilmedi" ? "" : liveLoc) + '">') +
      `<input class="mc-v2-input" list="mc-weather-list" maxlength="80" id="mc-v2-w-weather" aria-label="Hava durumu" value="${esc(liveWeather)}">
       <datalist id="mc-weather-list">${["Açık","Bulutlu","Yağmurlu","Rüzgârlı","Fırtınalı","Karlı","Sisli"].map(v =>
          `<option value="${v}"></option>`).join("")}</datalist>
       <label class="mc-v2-row">Havayı sabitle<input type="checkbox" id="mc-fixed" ${w.manual_weather ? "checked" : ""}></label>` +
      '  <button type="button" class="mc-v2-btn" id="mc-v2-w-save" style="width:100%">💾 Kaydet</button>' +
      '</div>' +
      '<div class="mc-v2-card">' +
      '  <h4>📊 Son Yanıt Özeti ' + (qScore != null ? '<span class="mc-v2-badge ' + qCls + '">Kalite ' + qScore + '/100</span>' : '') + '</h4>' +
      '  <div class="mc-v2-row"><span class="mc-v2-muted">Model</span><span>' + esc(tel.model || "—") + '</span></div>' +
      '  <div class="mc-v2-row"><span class="mc-v2-muted">Hız / Süre</span><span>' + esc((tel.tokens_per_sec || 0) + ' tok/s · ' + ((tel.latency_ms || 0) / 1000).toFixed(2) + ' sn') + '</span></div>' +
      '  <div class="mc-v2-row"><span class="mc-v2-muted">Gizlenen Sırlar</span><span class="mc-v2-badge good">' + esc(tel.withheld_secrets || 0) + '</span></div>' +
      '</div>' +
      (() => {
        const rbHist = Array.isArray(v2State?.rb_history) ? v2State.rb_history.slice().reverse().slice(0, 12) : [];
        const rows = rbHist.length
          ? rbHist.map((tx) => {
              const ch = Array.isArray(tx?.changes) ? tx.changes : [];
              const desc = ch.map((c) => esc((c.label || c.meter || c.meter_id || c.kind || "Değişim") + ": " + String(c.before ?? "—") + " → " + String(c.after ?? "—"))).join(" · ") || esc(tx.reason || "Güncelleme");
              const tLbl = tx?.ts ? new Date(tx.ts).toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" }) : "";
              return `<div class="mc-rb-tx"><strong>${esc(tLbl || tx.id || "")}</strong> <span class="mc-v2-muted">${esc(tx.reason || "")}</span><div>${desc}</div></div>`;
            }).join("")
          : '<p class="mc-v2-muted">Henüz kaydedilmiş Rulebook değişimi yok.</p>';
        return `<div class="mc-v2-card"><h4>🕒 Son Değişimler (Rulebook Günlüğü)</h4><div class="mc-rb-timeline">${rows}</div></div>`;
      })() +
      '</div>';
    bindAppBar(screen);

    screen.querySelector("#mc-v2-w-weather").oninput = () => { screen.querySelector("#mc-fixed").checked = true; };
    const initialLocation = screen.querySelector("#mc-v2-w-loc").value;
    screen.querySelector("#mc-v2-w-save").addEventListener("click", async () => {
      if (!selectedConvId) return;
      const date = screen.querySelector("#mc-date").value;
      const time = screen.querySelector("#mc-time").value;
      if (!screen.querySelector("#mc-v2-w-weather").value.trim() || (date && !time)) return toast("Hava ve saati kontrol et.");
      const res = await postJson("/__local_lms/v2/world/" + encodeURIComponent(selectedConvId), {
        ...(screen.querySelector("#mc-v2-w-loc").value !== initialLocation
          ? { location: screen.querySelector("#mc-v2-w-loc").value } : {}),
        ...(date && (date !== liveDate || time !== liveTime) ? {date, time} : {}),
        manual_weather: screen.querySelector("#mc-fixed").checked,
        weather: screen.querySelector("#mc-v2-w-weather").value,
      });
      if (!res || !res.ok) {
        toast((res && res.error) || "Dünya durumu kaydedilemedi.");
        return;
      }
      if (res.rulebook_snapshot) pushRulebookSnapshotToHud(res.target_message_id, res.rulebook_snapshot);
      toast("Dünya durumu güncellendi!");
      loadAllData(false);
    });
  }

  /* ==================== APP 6: İLİŞKİLER / PSİKOLOJİ (INTERACTIVE SLIDERS) ==================== */
  function renderPsychApp(screen) {
    const chars = (v2State && v2State.psych && v2State.psych.characters) || {};
    const names = Object.keys(chars);
    const describe = choices => choices?.length
      ? "Günlük davranış · " + choices.join(", ") + "."
      : "Günlük kararlarında kişiliği ve sahnenin koşulları öne çıkar.";
    const cardsHtml = names.length
      ? names.map((nm, cIdx) => {
          const c = chars[nm] || {};
          const ax = c.axes || {};
          const bars = Object.keys(AXIS_LABELS).map((k) => {
            const val = Math.max(0, Math.min(100, Math.round(Number(ax[k] != null ? ax[k] : 0))));
            const [lbl, col] = AXIS_LABELS[k];
            const trackBg = "linear-gradient(to right," + col + " 0%," + col + " " + val + "%,rgba(255,255,255,0.12) " + val + "%,rgba(255,255,255,0.12) 100%)";
            return '<div class="mc-v2-bar-wrap mc-psych-slider-wrap">' +
              '<div class="mc-v2-bar-head"><span>' + lbl + '</span><span class="mc-psych-val-lbl" data-vfor="' + cIdx + '-' + k + '">' + val + '/100</span></div>' +
              '<input type="range" min="0" max="100" step="1" value="' + val + '" ' +
              'class="mc-psych-range" data-npc="' + esc(nm) + '" data-axis="' + k + '" data-col="' + col + '" data-cidx="' + cIdx + '" ' +
              'aria-label="' + esc(nm + " " + lbl) + '" ' +
              'style="--ax-col:' + col + ';background:' + trackBg + '">' +
              '</div>';
          }).join("");
          const histArr = Array.isArray(c.history) ? c.history : [];
          let sparkHtml = "";
          if (histArr.length >= 2) {
            const firstAx = "trust";
            const ptsFor = (axisKey) => {
              const vals = histArr.map((h) => Math.max(0, Math.min(100, Number(h?.axes?.[axisKey] ?? 0))));
              const stepX = vals.length > 1 ? 232 / (vals.length - 1) : 0;
              return { vals, d: vals.map((v, i) => (i ? "L" : "M") + (4 + i * stepX).toFixed(1) + " " + (44 - v * 0.4).toFixed(1)).join(" ") };
            };
            const p0 = ptsFor(firstAx);
            const delta0 = p0.vals[p0.vals.length - 1] - p0.vals[0];
            const dStr = (delta0 > 0 ? "+" : "") + delta0;
            sparkHtml = `<details class="mc-spark-box"><summary>📈 Değişim Trendi (${histArr.length} nokta)</summary>
              <div class="mc-v2-row" style="margin-top:6px"><select class="mc-v2-select mc-spark-axis" data-sidx="${cIdx}" style="margin:0;padding:4px 6px;font-size:11px">
                ${Object.keys(AXIS_LABELS).map((k) => `<option value="${k}"${k === firstAx ? " selected" : ""}>${esc(AXIS_LABELS[k][0])}</option>`).join("")}
              </select><span class="mc-v2-badge" data-sdelta="${cIdx}">${esc(dStr)}</span></div>
              <svg class="mc-spark-svg" viewBox="0 0 240 48" preserveAspectRatio="none"><path data-spath="${cIdx}" d="${p0.d}" fill="none" stroke="${AXIS_LABELS[firstAx][1]}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>
            </details>`;
          }
          return '<div class="mc-v2-card" data-psych-card="' + cIdx + '">' +
            '<h4>👤 ' + esc(nm) + ' <span class="mc-v2-badge mc-psych-mood-badge" data-mood-for="' + cIdx + '">' + esc(c.mood || "dengeli") + '</span></h4>' +
            '<p class="mc-v2-muted" aria-live="polite" data-choices-for="' + cIdx + '" style="font-size:13px;line-height:1.45;margin:6px 0 12px">' +
              esc(describe(v2State?.daily_choices?.[nm])) + '</p>' +
            bars +
            sparkHtml +
            '<div class="mc-v2-btn-row" style="margin-top:10px">' +
            '  <button type="button" class="mc-v2-btn secondary mc-v2-psych-reset" data-npc="' + esc(nm) + '">↺ Sıfırla</button>' +
            '</div></div>';
        }).join("")
      : '<div class="mc-v2-card"><h4>❤️ Karakter Psikolojisi & Libido</h4><p class="mc-v2-muted">Sohbetteki tüm karakterler (ve yeni eklenenler) burada otomatik eşleşir; 13 eksenli psikoloji ve libido değerleri sohbete göre canlı değişir ve istediğin zaman sürükleyerek ayarlayabilirsin.</p></div>';

    const addCharCard =
      '<div class="mc-v2-card">' +
      '  <h4>➕ Karakter Psikolojisi Ekle</h4>' +
      '  <div style="display:flex;gap:6px">' +
      '    <input class="mc-v2-input" id="mc-psych-add-name" style="margin:0;flex:1" placeholder="Karakter adı (ör. Valeria)">' +
      '    <button type="button" class="mc-v2-btn good" id="mc-psych-add-btn">Ekle</button>' +
      '  </div>' +
      '</div>';

    screen.innerHTML = appBarHtml("İlişkiler & Psikoloji") + '<div class="mc-v2-body">' + cardsHtml + addCharCard + '</div>';
    bindAppBar(screen);

    // Live 60fps drag feedback + instant save on release (works seamlessly on desktop mouse & iPhone touch!)
    screen.querySelectorAll(".mc-psych-range").forEach((inp) => {
      const updateVisual = () => {
        const v = Math.max(0, Math.min(100, Math.round(Number(inp.value || 0))));
        const col = inp.getAttribute("data-col") || "#10b981";
        const cIdx = inp.getAttribute("data-cidx");
        const axis = inp.getAttribute("data-axis");
        inp.style.background = "linear-gradient(to right," + col + " 0%," + col + " " + v + "%,rgba(255,255,255,0.12) " + v + "%,rgba(255,255,255,0.12) 100%)";
        const lbl = screen.querySelector('[data-vfor="' + cIdx + '-' + axis + '"]');
        if (lbl) lbl.textContent = v + "/100";
      };
      inp.addEventListener("pointerdown", () => { isDraggingPsych = true; });
      inp.addEventListener("touchstart", () => { isDraggingPsych = true; }, { passive: true });
      inp.addEventListener("pointerup", () => { setTimeout(() => { isDraggingPsych = false; }, 120); });
      inp.addEventListener("touchend", () => { setTimeout(() => { isDraggingPsych = false; }, 120); });
      inp.addEventListener("input", updateVisual);
      inp.addEventListener("change", async () => {
        isDraggingPsych = false;
        updateVisual();
        const npc = inp.getAttribute("data-npc");
        const axis = inp.getAttribute("data-axis");
        const cIdx = inp.getAttribute("data-cidx");
        const v = Math.max(0, Math.min(100, Math.round(Number(inp.value || 0))));
        if (!selectedConvId || !npc || !axis) return;
        const payload = { name: npc, axes: {} };
        payload.axes[axis] = v;
        try {
          const res = await postJson("/__local_lms/v2/psych/" + encodeURIComponent(selectedConvId), payload);
          if (res && res.ok && res.psych) {
            if (Number(v2State?.psych?.manual_updated_at || 0) > Number(res.psych.manual_updated_at || 0)) return;
            const canonNm = res.name || npc;
            if (v2State) {
              v2State.psych = res.psych;
              v2State.daily_choices = {...v2State.daily_choices, [canonNm]:res.choices};
            }
            const preview = screen.querySelector('[data-choices-for="' + cIdx + '"]');
            if (preview) preview.textContent = describe(res.choices);
            const ent = (res.psych.characters || {})[canonNm] || (res.psych.characters || {})[npc];
            const mb = screen.querySelector('[data-mood-for="' + cIdx + '"]');
            if (mb && ent && ent.mood) mb.textContent = ent.mood;
            const axLbl = (AXIS_LABELS[axis] && AXIS_LABELS[axis][0]) || axis;
            toast(canonNm + " · " + axLbl + ": " + v + "/100");
          } else {
            toast((res && res.error) || "Kaydedilemedi.");
            await loadAllData(false);
          }
        } catch (e) {
          toast("Kaydetme hatası: " + e.message);
          await loadAllData(false);
        }
      });
    });

    screen.querySelectorAll(".mc-v2-psych-reset").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const npc = btn.getAttribute("data-npc");
        try {
          const res = await postJson("/__local_lms/v2/psych/" + encodeURIComponent(selectedConvId), { name: npc, reset: true });
          toast(res?.ok ? npc + " psikolojisi sıfırlandı." : res?.error || "Sıfırlanamadı.");
        } catch (e) {
          toast("Sıfırlama hatası: " + e.message);
        }
        await loadAllData(false);
      });
    });

    screen.querySelectorAll(".mc-spark-axis").forEach((sel) => {
      sel.addEventListener("change", () => {
        const cIdx = sel.getAttribute("data-sidx");
        const axisKey = sel.value;
        const nm = names[Number(cIdx)];
        const histArr = Array.isArray(chars[nm]?.history) ? chars[nm].history : [];
        if (histArr.length < 2) return;
        const vals = histArr.map((h) => Math.max(0, Math.min(100, Number(h?.axes?.[axisKey] ?? 0))));
        const stepX = 232 / (vals.length - 1);
        const d = vals.map((v, i) => (i ? "L" : "M") + (4 + i * stepX).toFixed(1) + " " + (44 - v * 0.4).toFixed(1)).join(" ");
        const pathEl = screen.querySelector('[data-spath="' + cIdx + '"]');
        if (pathEl) {
          pathEl.setAttribute("d", d);
          pathEl.setAttribute("stroke", (AXIS_LABELS[axisKey] && AXIS_LABELS[axisKey][1]) || "#10b981");
        }
        const deltaEl = screen.querySelector('[data-sdelta="' + cIdx + '"]');
        if (deltaEl) {
          const dv = vals[vals.length - 1] - vals[0];
          deltaEl.textContent = (dv > 0 ? "+" : "") + dv;
        }
      });
    });

    const addBtn = screen.querySelector("#mc-psych-add-btn");
    if (addBtn) {
      addBtn.addEventListener("click", async () => {
        const nm = (screen.querySelector("#mc-psych-add-name").value || "").trim();
        if (!nm || !selectedConvId) { toast("Karakter adı girin."); return; }
        const res = await postJson("/__local_lms/v2/psych/" + encodeURIComponent(selectedConvId), { name: nm, axes: {} });
        if (res && res.ok) {
          toast((res.name || nm) + " eklendi!");
          loadAllData(false);
        } else toast((res && res.error) || "Eklenemedi.");
      });
    }
  }

  /* ==================== APP 7: NOTLAR / TAM HAFIZA YÖNETİCİSİ ==================== */
  function renderNotesApp(screen) {
    const allMems = (v2State && v2State.memories) || [];
    const qLower = memQuery.trim().toLocaleLowerCase("tr-TR");
    const filtered = allMems.filter((m) => {
      if (!m || typeof m !== "object") return false;
      if (memFilter === "pinned" && !m.is_pinned) return false;
      if (memFilter === "secret" && m.category !== "secret") return false;
      if (memFilter === "user" && m.memory_type !== "user") return false;
      if (memFilter === "auto" && m.memory_type === "user") return false;
      if (qLower) {
        const hay = (String(m.content || "") + " " + (m.known_by || m.owners || []).join(" ")).toLocaleLowerCase("tr-TR");
        if (!hay.includes(qLower)) return false;
      }
      return true;
    });
    const autoCount = allMems.filter((m) => m && m.memory_type !== "user" && !m.is_pinned).length;
    const listHtml = filtered.length
      ? filtered.map((m) => {
          const mid = String(m.id || "");
          const catLbl = CAT_TR[m.category] || "📌 Olay";
          const pinBadge = m.is_pinned ? '<span class="mc-v2-badge good">📌 Sabit</span>' : '';
          const typeBadge = m.memory_type === "user" ? '<span class="mc-v2-badge">👤 Manuel</span>' : '<span class="mc-v2-badge warn">🤖 Oto</span>';
          const know = (m.owners || m.known_by || []).join(", ");
          if (editingMemId && editingMemId === mid) {
            return '<div class="mc-v2-mem-item' + (m.is_pinned ? ' pinned' : '') + '">' +
              '<textarea class="mc-v2-textarea mc-v2-mem-edit-txt" data-mid="' + esc(mid) + '">' + esc(m.content || "") + '</textarea>' +
              '<input class="mc-v2-input mc-v2-mem-edit-owners" data-mid="' + esc(mid) + '" placeholder="Bilenler (virgülle ayır)" value="' + esc(know) + '">' +
              '<div class="mc-v2-mem-actions">' +
              '  <button type="button" class="mc-v2-btn good mc-v2-mem-save" data-mid="' + esc(mid) + '" style="padding:5px 10px;font-size:11.5px">💾 Kaydet</button>' +
              '  <button type="button" class="mc-v2-btn secondary mc-v2-mem-cancel" style="padding:5px 10px;font-size:11.5px">Vazgeç</button>' +
              '</div></div>';
          }
          return '<div class="mc-v2-mem-item' + (m.is_pinned ? ' pinned' : '') + '">' +
            '<div class="mc-v2-mem-meta">' + pinBadge + typeBadge + '<span class="mc-v2-badge">' + catLbl + '</span>' +
            (know ? '<span class="mc-v2-muted">Bilenler: ' + esc(know) + '</span>' : '') + '</div>' +
            '<div style="white-space:pre-wrap">' + esc(m.content || "") + '</div>' +
            '<div class="mc-v2-mem-actions">' +
            '  <button type="button" class="mc-v2-mem-act mc-v2-mem-pin' + (m.is_pinned ? ' active' : '') + '" data-mid="' + esc(mid) + '" data-pinned="' + (m.is_pinned ? '1' : '0') + '">' + (m.is_pinned ? '📌 Sabitli' : '📍 Sabitle') + '</button>' +
            '  <button type="button" class="mc-v2-mem-act mc-v2-mem-edit" data-mid="' + esc(mid) + '">✏️ Düzenle</button>' +
            '  <button type="button" class="mc-v2-mem-act danger mc-v2-mem-del" data-mid="' + esc(mid) + '">🗑️ Sil</button>' +
            '</div></div>';
        }).join("")
      : '<p class="mc-v2-muted">' + (allMems.length ? 'Filtreye uyan hafıza yok.' : 'Bu sohbette kayıtlı hafıza yok.') + '</p>';

    const chipBtn = (id, lbl) => '<button type="button" class="mc-v2-chip' + (memFilter === id ? ' active' : '') + '" data-mfilter="' + id + '">' + lbl + '</button>';

    screen.innerHTML = appBarHtml("Notlar & Hafıza") +
      '<div class="mc-v2-body">' +
      '<div class="mc-v2-card">' +
      '  <h4>📝 Yeni Hafıza Ekle</h4>' +
      '  <textarea class="mc-v2-textarea" id="mc-v2-note-txt" placeholder="Hatırlanmasını istediğin olayı, sözü veya sırrı yaz..."></textarea>' +
      '  <input class="mc-v2-input" id="mc-v2-note-owners" placeholder="Bilenler / Sahipler (isteğe bağlı)">' +
      '  <label class="mc-v2-row" style="cursor:pointer;align-items:center;margin-bottom:8px"><span>📌 Sabitle</span><input type="checkbox" id="mc-v2-note-pin" checked></label>' +
      '  <button type="button" class="mc-v2-btn" id="mc-v2-note-add" style="width:100%">➕ Kaydet</button>' +
      '</div>' +
      '<div class="mc-v2-card">' +
      '  <h4>📓 Hafızalar (' + filtered.length + '/' + allMems.length + ') ' +
      (autoCount ? '<button type="button" class="mc-v2-btn secondary" id="mc-v2-mem-clear-auto" style="padding:3px 8px;font-size:11px">🧹 Oto Sil (' + autoCount + ')</button>' : '') + '</h4>' +
      '  <input class="mc-v2-input" id="mc-v2-mem-search" placeholder="🔍 Hafızalarda ara..." value="' + esc(memQuery) + '">' +
      '  <div class="mc-v2-chips">' +
      chipBtn("all", "Tümü") + chipBtn("pinned", "📌 Sabit") + chipBtn("user", "👤 Manuel") + chipBtn("auto", "🤖 Oto") + chipBtn("secret", "🔒 Gizli") +
      '  </div>' + listHtml +
      '</div></div>';
    bindAppBar(screen);

    const sInp = screen.querySelector("#mc-v2-mem-search");
    if (sInp) {
      sInp.addEventListener("input", () => {
        const pos = sInp.selectionStart || 0;
        memQuery = sInp.value;
        renderNotesApp(screen);
        const ag = screen.querySelector("#mc-v2-mem-search");
        if (ag) { ag.focus(); try { ag.setSelectionRange(pos, pos); } catch (e) {} }
      });
    }
    screen.querySelectorAll(".mc-v2-chip").forEach((c) => c.addEventListener("click", () => { memFilter = c.getAttribute("data-mfilter") || "all"; renderNotesApp(screen); }));
    screen.querySelector("#mc-v2-note-add").addEventListener("click", async () => {
      const txt = (screen.querySelector("#mc-v2-note-txt").value || "").trim();
      const rawOw = (screen.querySelector("#mc-v2-note-owners").value || "").trim();
      const isPin = screen.querySelector("#mc-v2-note-pin").checked;
      if (!txt || !selectedConvId) { toast("Hafıza metni girin."); return; }
      const pl = { content: txt, is_pinned: isPin };
      if (rawOw) { const ow = rawOw.split(",").map((s) => s.trim()).filter(Boolean); if (ow.length) pl.owners = ow; }
      await postJson("/__local_api/v2/conversations/" + encodeURIComponent(selectedConvId) + "/memories", pl);
      toast("Hafıza kaydedildi!");
      loadAllData(false);
    });
    const ca = screen.querySelector("#mc-v2-mem-clear-auto");
    if (ca) ca.addEventListener("click", async () => {
      await apiJson("/__local_api/v2/conversations/" + encodeURIComponent(selectedConvId) + "/memories?keep_pinned_memories=1&keep_user_memories=1", { method: "DELETE" });
      toast("Otomatik hafızalar temizlendi!");
      loadAllData(false);
    });
    screen.querySelectorAll(".mc-v2-mem-pin").forEach((b) => b.addEventListener("click", async () => {
      const mid = b.getAttribute("data-mid");
      const np = b.getAttribute("data-pinned") !== "1";
      await apiJson("/__local_api/v2/memories/" + encodeURIComponent(mid), { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ is_pinned: np }) });
      toast(np ? "Sabitlendi!" : "Sabitleme kaldırıldı.");
      loadAllData(false);
    }));
    screen.querySelectorAll(".mc-v2-mem-edit").forEach((b) => b.addEventListener("click", () => { editingMemId = b.getAttribute("data-mid") || ""; renderNotesApp(screen); }));
    screen.querySelectorAll(".mc-v2-mem-cancel").forEach((b) => b.addEventListener("click", () => { editingMemId = ""; renderNotesApp(screen); }));
    screen.querySelectorAll(".mc-v2-mem-save").forEach((b) => b.addEventListener("click", async () => {
      const mid = b.getAttribute("data-mid");
      const tEl = screen.querySelector('.mc-v2-mem-edit-txt[data-mid="' + CSS.escape(mid) + '"]');
      const oEl = screen.querySelector('.mc-v2-mem-edit-owners[data-mid="' + CSS.escape(mid) + '"]');
      const nt = (tEl ? tEl.value : "").trim();
      if (!nt) { toast("Metin boş olamaz."); return; }
      const patch = { content: nt };
      const ro = (oEl ? oEl.value : "").trim();
      if (ro) patch.owners = ro.split(",").map((s) => s.trim()).filter(Boolean);
      await apiJson("/__local_api/v2/memories/" + encodeURIComponent(mid), { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(patch) });
      editingMemId = "";
      toast("Hafıza güncellendi!");
      loadAllData(false);
    }));
    screen.querySelectorAll(".mc-v2-mem-del").forEach((b) => b.addEventListener("click", async () => {
      await apiJson("/__local_api/v2/memories/" + encodeURIComponent(b.getAttribute("data-mid")), { method: "DELETE" });
      toast("Hafıza silindi.");
      loadAllData(false);
    }));
  }

  /* ==================== APP 8: AYARLAR (Sohbet Seç, Yerel API, Lorebook, Çöp) ==================== */
  function renderSettingsApp(screen) {
    const cl = localApiStatus || {};
    const st = cl.settings || {};
    const convs = (v2State && v2State.conversations) || [];
    const lore = v2State?.lorebook_report || {};
    const convOpts = convs.length
      ? convs.map((c) => '<option value="' + esc(c.conversation_id) + '"' + (c.conversation_id === selectedConvId ? ' selected' : '') + '>' + esc(c.label) + ' (' + c.message_count + ' msj)</option>').join("")
      : '<option value="">Aktif sohbet yok</option>';
    const trashHtml = trashItems.length
      ? trashItems.map((t) =>
          '<div class="mc-v2-row"><span><strong>' + esc(t.character_name) + '</strong> <span class="mc-v2-muted">(' + esc(t.message_count) + ')</span></span>' +
          '<button type="button" class="mc-v2-btn secondary mc-v2-restore-btn" data-cid="' + esc(t.conversation_id) + '" style="padding:4px 8px;font-size:11px">♻️ Geri Al</button></div>'
        ).join("")
      : '<p class="mc-v2-muted">Çöp kutusu boş.</p>';
    const groups = [["full","Tam metin"],["summary","Özet"],["names","Yalnızca ad"],["omitted","Aktarılmadı"]];
    const items = Array.isArray(lore.items) ? lore.items : [];
    const loreHtml = lore.enabled === false ? "Bu yanıt üretilirken Lorebook kapalıydı."
      : !lore.enabled ? "Bu yanıt için rapor yok."
      : !items.length && !lore.omitted ? "Bu yanıtta kullanılabilir Lorebook kaydı yok."
      : groups.map(([key,label]) => {
          const count = Number(lore[key]) || 0;
          const names = items.filter(x => x?.coverage === (key === "names" ? "name" : key));
          return `<div class="mc-v2-row"><strong>${label}</strong><b>${count}</b></div>` +
            (names.length ? `<p class="mc-v2-muted" style="overflow-wrap:anywhere">${names.map(x=>esc(x.name)).join(" · ")}${count>names.length?" …":""}</p>` : "");
        }).join("") + '<p class="mc-v2-muted">Seçili yanıt için hazırlanan Lorebook bölümüdür. En fazla 25 başlık gösterilir. Kapalı ve erişilemeyen kayıtlar sayılmaz.</p>';

    screen.innerHTML = appBarHtml("Ayarlar") +
      '<div class="mc-v2-body">' +
      '<div class="mc-v2-card">' +
      '  <button type="button" class="mc-v2-btn secondary" id="mc-wall">Duvar Kâğıdı</button>' +
      '</div><div class="mc-v2-card">' +
      '  <h4>💬 Aktif Sohbet & Dışa Aktarım</h4>' +
      '  <select class="mc-v2-select" id="mc-v2-conv-sel">' + convOpts + '</select>' +
      '  <button type="button" class="mc-v2-btn secondary" id="mc-v2-export-chat" style="width:100%">📥 Bu Sohbeti Taşınabilir Dosya İndir</button>' +
      '</div>' +
      (() => {
        const curChar = v2State?.character_id || "";
        const relConvs = convs.filter((c) => !curChar || c.character_id === curChar || c.conversation_id === selectedConvId);
        const rows = relConvs.length
          ? relConvs.map((c) => {
              const isChild = Boolean(c.branch_from_conv_id);
              const isCur = c.conversation_id === selectedConvId;
              return `<div class="mc-branch-row${isChild ? " is-child" : ""}">
                <span>${isChild ? "↳ " : "🌿 "}<strong>${esc(c.label)}</strong> <span class="mc-v2-muted">(${esc(c.message_count)})</span></span>
                ${isCur ? '<span class="mc-v2-badge good">Aktif</span>' : `<button type="button" class="mc-v2-btn secondary mc-v2-branch-go" data-cid="${esc(c.conversation_id)}" style="padding:3px 8px;font-size:11px">Aç</button>`}
              </div>`;
            }).join("")
          : '<p class="mc-v2-muted">Dal kaydı yok.</p>';
        return `<div class="mc-v2-card"><h4>🌿 Hikâye Dalları & Kontrol Noktası</h4>
          <button type="button" class="mc-v2-btn good" id="mc-v2-branch-checkpoint" style="width:100%;margin-bottom:6px">📸 Kontrol Noktası (Checkpoint) Oluştur</button>
          ${rows}</div>`;
      })() +
      '<div class="mc-v2-card">' +
      '  <h4>🖥️ Doğrudan Yerel / Özel API <span class="mc-v2-badge ' + (cl.connected ? 'good' : 'warn') + '">' + (cl.connected ? 'Bağlı' : 'Hazır') + '</span></h4>' +
      '  <div class="mc-v2-btn-row" style="margin-bottom:7px">' +
      '    <button type="button" class="mc-v2-btn secondary mc-v2-preset" data-url="http://127.0.0.1:1234/v1">LM Studio</button>' +
      '    <button type="button" class="mc-v2-btn secondary mc-v2-preset" data-url="http://127.0.0.1:11434/v1">Ollama</button>' +
      '    <button type="button" class="mc-v2-btn secondary mc-v2-preset" data-url="http://127.0.0.1:8080/v1">llama.cpp</button>' +
      '  </div>' +
      '  <input class="mc-v2-input" id="mc-v2-cl-url" placeholder="http://127.0.0.1:1234/v1" value="' + esc(cl.base_url || st.base_url || "") + '">' +
      '  <input class="mc-v2-input" id="mc-v2-cl-model" placeholder="Model ID (boşsa ilk model)" value="' + esc(cl.selected_model || "") + '">' +
      '  <label class="mc-v2-row" style="cursor:pointer;align-items:center"><span>🔒 Yerel Gizlilik Modu</span><input type="checkbox" id="mc-v2-cl-priv"' + (cl.local_privacy_mode ? ' checked' : '') + '></label>' +
      '  <button type="button" class="mc-v2-btn" id="mc-v2-cl-save" style="width:100%;margin-top:8px">🚀 Kaydet & Aktifleştir</button>' +
      '</div>' +
      '<div class="mc-v2-card"><h4>📚 Lorebook · Seçili yanıt</h4><div>' + loreHtml + '</div></div>' +
      '<div class="mc-v2-card"><h4>🗑️ Sohbet Çöp Kutusu (' + trashItems.length + ')</h4>' + trashHtml + '</div>' +
      '</div>';
    bindAppBar(screen);

    screen.querySelector("#mc-wall").onclick = () => openApp("wallpaper");
    screen.querySelector("#mc-v2-conv-sel").addEventListener("change", (ev) => {
      selectedConvId = ev.target.value;
      activeSmsContact = "";
      chromeStoryEntry = null;
      loadAllData(false);
    });
    const cpBtn = screen.querySelector("#mc-v2-branch-checkpoint");
    if (cpBtn) {
      cpBtn.addEventListener("click", async () => {
        if (!selectedConvId) return;
        const lbl = window.prompt("Kontrol noktası (dal) etiketi:", "Kontrol Noktası");
        if (lbl === null) return;
        try {
          const res = await postJson("/__local_api/v2/conversations/" + encodeURIComponent(selectedConvId) + "/clone", { label: lbl.trim() || "Kontrol Noktası" });
          const newId = res && (res.conversation_id || res.id);
          if (newId) {
            toast("Yeni hikâye dalı oluşturuldu!");
            selectedConvId = newId;
            await loadAllData(false);
          } else {
            toast((res && res.error) || "Dal oluşturulamadı.");
          }
        } catch (e) {
          toast("Dal hatası: " + e.message);
        }
      });
    }
    screen.querySelectorAll(".mc-v2-branch-go").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cid = btn.getAttribute("data-cid");
        if (cid) {
          selectedConvId = cid;
          toast("Telefon bu dala geçti (ana sohbeti değiştirmek için soldaki listeden seç).");
          loadAllData(false);
        }
      });
    });

    screen.querySelector("#mc-v2-export-chat").addEventListener("click", async () => {
      if (!selectedConvId) return;
      try {
        const reply = await fetch("/__local_lms/backup/chat?id=" + encodeURIComponent(selectedConvId));
        if (!reply.ok) throw new Error("İndirilemedi.");
        const url = URL.createObjectURL(await reply.blob());
        const a = document.createElement("a");
        a.href = url;
        a.download = "Meirchat-sohbet-" + selectedConvId.slice(-8) + ".json";
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        setTimeout(() => URL.revokeObjectURL(url), 60000);
        toast("Taşınabilir sohbet indirildi!");
      } catch (e) { toast(e.message); }
    });
    screen.querySelectorAll(".mc-v2-preset").forEach((b) => b.addEventListener("click", () => { screen.querySelector("#mc-v2-cl-url").value = b.getAttribute("data-url"); }));
    screen.querySelector("#mc-v2-cl-save").addEventListener("click", async () => {
      const res = await postJson("/__local_custom_local/settings", {
        base_url: screen.querySelector("#mc-v2-cl-url").value,
        selected_model: screen.querySelector("#mc-v2-cl-model").value,
        local_privacy_mode: screen.querySelector("#mc-v2-cl-priv").checked,
        activate_provider: true,
      });
      toast(res && res.ok ? "Yerel/Özel API etkinleştirildi!" : "Bağlantı hatası.");
      loadAllData(false);
    });
    screen.querySelectorAll(".mc-v2-restore-btn").forEach((b) => b.addEventListener("click", async () => {
      const cid = b.getAttribute("data-cid");
      const res = await postJson("/__local_lms/trash/restore", { conversation_id: cid });
      if (res && res.ok) { toast("Sohbet geri yüklendi!"); selectedConvId = cid; loadAllData(false); }
    }));
  }

  /* ==================== UBER EATS ==================== */
  const newUberEatsView = () => ({tab:"restaurants", restId:"", category:"Tümü", query:"", cart:[], address:"", note:"", busy:false});
  let uberEatsView = newUberEatsView();

  function renderUberEats(screen) {
    const u = phoneState?.uber;
    const view = uberEatsView;
    const cid = selectedConvId;
    if (!cid || !u) {
      screen.innerHTML = appBarHtml("Uber Eats") + '<div class="mc-v2-body">Önce bir sohbet aç.</div>';
      bindAppBar(screen);
      return;
    }
    const cur = u.currency || "₺";
    const fmt = v => esc(fmtMoney(v, cur));
    const rests = u.restaurants || [];
    const orders = u.eats_orders || [];
    const cartCount = view.cart.reduce((s, it) => s + it.qty, 0);
    const activeRest = rests.find(r => r.id === view.restId);
    const defAddr = view.address || phoneState.story_location || u.default_pickup || "Ev";

    const cats = ["Tümü", ...Array.from(new Set(rests.map(r => r.category)))];
    const tabs = [
      ["restaurants", "Restoranlar"],
      ["cart", cartCount ? `Sepet · ${cartCount}` : "Sepet"],
      ["orders", orders.length ? `Sipariş · ${orders.length}` : "Sipariş"],
    ];

    const renderRestCards = () => {
      const q = ofFoldTr(view.query.trim());
      const filtered = rests.filter(r => {
        if (view.category !== "Tümü" && r.category !== view.category) return false;
        if (!q) return true;
        if (ofFoldTr(r.name + " " + r.category).includes(q)) return true;
        return r.menu.some(m => ofFoldTr(m.name + " " + m.desc).includes(q));
      });
      if (!filtered.length) return '<div class="ue-empty">Aramana uygun restoran bulunamadı.</div>';
      return filtered.map(r => `<button type="button" class="ue-rest-card" data-ue-rest="${esc(r.id)}">
        <span class="ue-rest-ico" style="background:${esc(r.accent || "#06c167")}22;border-color:${esc(r.accent || "#06c167")}55">${esc(r.emoji)}</span>
        <span class="ue-rest-info"><b>${esc(r.name)}</b>
          <small>⭐ ${r.rating} · ${esc(r.eta)} · Teslimat ${fmt(r.delivery_fee)}</small>
          <small class="ue-cat-lbl">${esc(r.category)} · ${r.menu.length} ürün</small>
        </span><i>›</i></button>`).join("");
    };

    let body = "";
    if (view.tab === "restaurants" && activeRest) {
      const cartMap = new Map(view.cart.filter(x => x.restId === activeRest.id).map(x => [x.id, x.qty]));
      const restTotal = view.cart.filter(x => x.restId === activeRest.id).reduce((s, x) => s + x.price * x.qty, 0);
      body = `<button type="button" class="ue-back-rest" data-ue-back>‹ Tüm restoranlar</button>
        <div class="ue-rest-hero" style="border-color:${esc(activeRest.accent || "#06c167")}66">
          <div class="ue-rest-hero-top"><span>${esc(activeRest.emoji)}</span>
            <div><h3>${esc(activeRest.name)}</h3><small>⭐ ${activeRest.rating} · ${esc(activeRest.eta)} · Teslimat ${fmt(activeRest.delivery_fee)}</small></div>
          </div>
        </div>
        <div class="ue-menu-list">${activeRest.menu.map(m => {
          const qty = cartMap.get(m.id) || 0;
          return `<div class="ue-menu-item">
            <div class="ue-menu-txt"><b>${esc(m.emoji)} ${esc(m.name)}</b><small>${esc(m.desc)}</small><span>${fmt(m.price)}</span></div>
            <div class="ue-qty-ctrl">${qty ? `<button type="button" data-ue-dec="${esc(m.id)}">−</button><b>${qty}</b>` : ""}
              <button type="button" class="add" data-ue-inc="${esc(m.id)}">+</button></div>
          </div>`;
        }).join("")}</div>
        ${cartCount && restTotal > 0 ? `<button type="button" class="ue-go-cart" data-ue-tab="cart">Sepete git (${cartCount}) · ${fmt(restTotal + activeRest.delivery_fee)}</button>` : ""}`;
    } else if (view.tab === "restaurants") {
      body = `<div class="ue-addr-bar"><span>📍</span><input id="ue-addr-quick" maxlength="120" value="${esc(defAddr)}" placeholder="Teslimat adresi…"></div>
        <input class="ue-search" id="ue-search" maxlength="80" value="${esc(view.query)}" placeholder="🔍 Restoran veya yemek ara…">
        <div class="ue-cats">${cats.map(c => `<button type="button" data-ue-cat="${esc(c)}" aria-pressed="${view.category===c}">${esc(c)}</button>`).join("")}</div>
        <div id="ue-rest-list" class="ue-rest-list">${renderRestCards()}</div>`;
    } else if (view.tab === "cart") {
      const cartRest = view.cart.length ? rests.find(r => r.id === view.cart[0].restId) : null;
      if (!cartRest || !view.cart.length) {
        body = '<div class="ue-empty">Sepetin şu an boş. Restoranlardan dilediğin yemekleri ekleyebilirsin.</div>' +
          '<button type="button" class="ue-go-cart" data-ue-tab="restaurants">Restoranlara göz at</button>';
      } else {
        const sub = view.cart.reduce((s, x) => s + x.price * x.qty, 0);
        const total = sub + cartRest.delivery_fee;
        body = `<div class="ue-card"><div class="ue-row"><b>${esc(cartRest.emoji)} ${esc(cartRest.name)}</b><small>${esc(cartRest.eta)}</small></div>
          ${view.cart.map(it => `<div class="ue-cart-row">
            <span><b>${esc(it.name)}</b><small>${fmt(it.price)} × ${it.qty}</small></span>
            <div class="ue-qty-ctrl"><button type="button" data-ue-dec="${esc(it.id)}">−</button><b>${it.qty}</b>
              <button type="button" class="add" data-ue-inc="${esc(it.id)}">+</button></div>
          </div>`).join("")}
          <div class="ue-totals">
            <div class="ue-row"><small>Ara toplam</small><small>${fmt(sub)}</small></div>
            <div class="ue-row"><small>Teslimat ücreti</small><small>${fmt(cartRest.delivery_fee)}</small></div>
            <div class="ue-row"><b>Toplam</b><b>${fmt(total)}</b></div>
          </div></div>
          <form class="ue-card ue-checkout" data-ue-checkout>
            <label>Teslimat adresi<input name="address" maxlength="120" required value="${esc(defAddr)}"></label>
            <label>Kurye notu (isteğe bağlı)<input name="note" maxlength="160" placeholder="Zili çalma, kapıya bırak…" value="${esc(view.note)}"></label>
            ${paymentOptions()}
            <button type="submit" class="ue-go-cart"${view.busy ? " disabled" : ""}>${view.busy ? "Sipariş veriliyor…" : `Siparişi Onayla · ${fmt(total)}`}</button>
          </form>`;
      }
    } else {
      body = orders.length ? orders.map(o => {
        const isLive = o.status === "Yolda";
        const itemsLine = (o.items || []).map(i => `${i.qty}× ${i.name}`).join(", ");
        return `<article class="ue-card">
          <div class="ue-row"><b>${esc(o.emoji || "🛍️")} ${esc(o.restaurant)}</b>
            <span class="ue-status ${isLive ? "live" : "done"}">${isLive ? "🛵 Yolda" : "✅ Teslim edildi"}</span></div>
          <p class="ue-ord-items">${esc(itemsLine)}</p>
          <small>📍 ${esc(o.address)} · ${esc(o.at || "")} · <b>${fmt(o.total)}</b></small>
          ${o.note ? `<small>📝 ${esc(o.note)}</small>` : ""}
          <div class="ue-ord-acts">
            ${isLive ? `<button type="button" class="ue-btn-sm good" data-ue-deliver="${esc(o.id)}">✅ Teslim aldım</button>` : ""}
            <button type="button" class="ue-btn-sm" data-ue-story="${esc(o.id)}">↩ Hikâyeye aktar</button>
          </div></article>`;
      }).join("") : '<div class="ue-empty">Henüz Uber Eats siparişin yok.</div>';
    }

    screen.innerHTML = appBarHtml("Uber Eats") + `<div class="mc-ue">
      <nav>${tabs.map(([k, lbl]) => `<button type="button" data-ue-tab="${k}" aria-pressed="${view.tab===k}">${lbl}</button>`).join("")}</nav>
      <div class="ue-body">${body}</div></div>`;
    bindAppBar(screen);
    const root = screen.querySelector(".mc-ue");
    const bindRestCards = () => root.querySelectorAll("[data-ue-rest]").forEach(b => b.onclick = () => {
      view.restId = b.dataset.ueRest; render();
    });
    bindRestCards();
    root.querySelectorAll("[data-ue-tab]").forEach(b => b.onclick = () => {
      view.tab = b.dataset.ueTab; if (view.tab !== "restaurants") view.restId = ""; render();
    });
    const backR = root.querySelector("[data-ue-back]");
    if (backR) backR.onclick = () => { view.restId = ""; render(); };
    const addrQ = root.querySelector("#ue-addr-quick");
    if (addrQ) addrQ.oninput = () => { view.address = addrQ.value; };
    const srch = root.querySelector("#ue-search");
    if (srch) srch.oninput = () => {
      view.query = srch.value;
      const box = root.querySelector("#ue-rest-list");
      if (box) { box.innerHTML = renderRestCards(); bindRestCards(); }
    };
    root.querySelectorAll("[data-ue-cat]").forEach(b => b.onclick = () => {
      view.category = b.dataset.ueCat; render();
    });

    const adjustCart = (itemId, delta) => {
      const targetRest = activeRest || (view.cart.length ? rests.find(r => r.id === view.cart[0].restId) : null);
      if (!targetRest) return;
      const m = targetRest.menu.find(x => x.id === itemId);
      if (!m) return;
      if (view.cart.length && view.cart[0].restId !== targetRest.id) {
        view.cart = [];
        toast("Sepet yeni restoran için sıfırlandı.");
      }
      const ex = view.cart.find(x => x.id === itemId);
      if (ex) {
        ex.qty += delta;
        if (ex.qty <= 0) view.cart = view.cart.filter(x => x.id !== itemId);
      } else if (delta > 0) {
        view.cart.push({restId: targetRest.id, id: m.id, name: m.name, emoji: m.emoji, price: m.price, qty: 1});
      }
      render();
    };
    root.querySelectorAll("[data-ue-inc]").forEach(b => b.onclick = () => adjustCart(b.dataset.ueInc, 1));
    root.querySelectorAll("[data-ue-dec]").forEach(b => b.onclick = () => adjustCart(b.dataset.ueDec, -1));

    const coForm = root.querySelector("[data-ue-checkout]");
    if (coForm) {
      coForm.oninput = () => {
        const fd = new FormData(coForm);
        view.address = String(fd.get("address") || "");
        view.note = String(fd.get("note") || "");
      };
      coForm.onsubmit = async ev => {
        ev.preventDefault();
        if (view.busy || !view.cart.length) return;
        const payment = paymentData(screen);
        view.busy = true;
        render();
        try {
          const res = await postJson("/__local_phone/uber/eats/order", {
            ...payment,
            conv_id: cid,
            restaurant_id: view.cart[0].restId,
            items: view.cart.map(x => ({id: x.id, qty: x.qty})),
            address: view.address || defAddr,
            note: view.note,
          });
          if (!res?.ok) toast(res?.error || "Sipariş verilemedi.");
          else {
            if (res.rulebook_snapshot) pushRulebookSnapshotToHud(res.target_message_id, res.rulebook_snapshot);
            view.cart = []; view.note = ""; view.restId = ""; view.tab = "orders";
            toast("🛵 Uber Eats siparişin alındı!");
            await loadAllData(false);
          }
        } catch { toast("Bağlantı kesildi."); }
        finally { view.busy = false; render(); }
      };
    }
    root.querySelectorAll("[data-ue-deliver]").forEach(b => b.onclick = async () => {
      const res = await postJson("/__local_phone/uber/eats/deliver", {conv_id: cid, order_id: b.dataset.ueDeliver});
      if (res?.ok) { toast("Afiyet olsun! Sipariş teslim edildi."); await loadAllData(false); }
      else toast(res?.error || "Güncellenemedi.");
    });
    root.querySelectorAll("[data-ue-story]").forEach(b => b.onclick = () => {
      const ord = orders.find(o => o.id === b.dataset.ueStory);
      if (!ord) return;
      const itemsLine = (ord.items || []).map(i => `${i.qty}x ${i.name}`).join(", ");
      const txt = ord.status === "Teslim edildi"
        ? `*Uber Eats'ten ${ord.restaurant} siparişi (${itemsLine}) kapıya ulaştı ve poşeti aldı.*`
        : `*Telefonundan Uber Eats üzerinden ${ord.restaurant} restoranından ${itemsLine} sipariş etti.*`;
      injectChatText(txt);
    });
  }

  /* ==================== UBER RIDE ==================== */
  const newUberRideView = () => ({tab:"book", pickup:"", destination:"", classId:"uberx", estimate:null, busy:false});
  let uberRideView = newUberRideView();

  function renderUberRide(screen) {
    const u = phoneState?.uber;
    const view = uberRideView;
    const cid = selectedConvId;
    if (!cid || !u) {
      screen.innerHTML = appBarHtml("Uber") + '<div class="mc-v2-body">Önce bir sohbet aç.</div>';
      bindAppBar(screen);
      return;
    }
    const cur = u.currency || "₺";
    const fmt = v => esc(fmtMoney(v, cur));
    const active = u.active_ride;
    const rides = u.rides || [];
    const defPickup = view.pickup || phoneState.story_location || u.default_pickup || "Ev";
    const rbLocs = (phoneState.location_options || []).map(x => x.label).filter(Boolean);
    const presets = Array.from(new Set([...rbLocs, ...(u.presets || [])])).filter(p => p.toLowerCase() !== defPickup.toLowerCase()).slice(0, 10);

    let body = "";
    if (active) {
      body = `<div class="ub-live-map">
          <div class="ub-route-line">
            <div><span class="ub-dot green"></span><b>${esc(active.pickup)}</b></div>
            <div><span class="ub-dot white"></span><b>${esc(active.destination)}</b></div>
          </div>
          <div class="ub-eta-pill">⏱ ${active.eta_min} dk · ${active.distance_km} km</div>
        </div>
        <div class="ub-card">
          <div class="ub-row">
            <div><b>${esc(active.emoji)} ${esc(active.class_name)} · ${esc(active.driver)}</b>
              <small>⭐ ${active.rating} · ${esc(active.car)}</small></div>
            <span class="ub-plate">${esc(active.plate)}</span>
          </div>
          <div class="ub-row ub-meta-row"><small>Tahmini süre: ~${active.trip_min} dk</small><b>${fmt(active.fare)} (Ödendi)</b></div>
          <div class="ub-live-acts">
            <button type="button" class="ub-primary" data-ub-complete${view.busy ? " disabled" : ""}>✅ Varışa ulaştım (Konumu güncelle)</button>
            <button type="button" class="ub-sec" data-ub-story-live>↩ Hikâyeye aktar</button>
            <button type="button" class="ub-danger" data-ub-cancel${view.busy ? " disabled" : ""}>✕ İptal et (Ücret iadesi)</button>
          </div>
        </div>`;
    } else {
      const tabs = [["book", "Araç Çağır"], ["history", rides.length ? `Geçmiş · ${rides.length}` : "Geçmiş"]];
      let inner = "";
      if (view.tab === "book") {
        const est = view.estimate;
        const opts = est?.options || [];
        const chosen = opts.find(o => o.id === view.classId) || opts[0];
        inner = `<form class="ub-card ub-route-form" data-ub-route>
            <label><span class="ub-dot green"></span>Alış konumu
              <input name="pickup" maxlength="100" required value="${esc(defPickup)}" placeholder="Nereden?"></label>
            <label><span class="ub-dot white"></span>Nereye gidiyorsun?
              <input name="destination" maxlength="100" required value="${esc(view.destination)}" placeholder="Varış yeri yaz veya aşağıdan seç…"></label>
            <div class="ub-presets">${presets.map(p => `<button type="button" data-ub-preset="${esc(p)}">${esc(p)}</button>`).join("")}</div>
            <button type="submit" class="ub-sec"${view.busy ? " disabled" : ""}>🔎 Ücret & Araç Seçeneklerini Hesapla</button>
          </form>
          ${est ? `<div class="ub-card">
            <div class="ub-row"><b>Araç seç</b><small>${est.distance_km} km · ~${est.trip_min} dk</small></div>
            <div class="ub-classes">${opts.map(o => `<button type="button" class="ub-cls" data-ub-cls="${esc(o.id)}" aria-pressed="${(chosen?.id)===o.id}">
              <span class="ub-cls-ico">${esc(o.emoji)}</span>
              <span class="ub-cls-info"><b>${esc(o.name)} · 👤${o.seats}</b><small>${esc(o.desc)} · ${o.eta_min} dk</small></span>
              <strong>${fmt(o.fare)}</strong></button>`).join("")}</div>
            ${paymentOptions()}
            <button type="button" class="ub-primary" data-ub-request${view.busy ? " disabled" : ""}>${view.busy ? "Araç aranıyor…" : `${esc(chosen?.name || "Uber")} Çağır · ${fmt(chosen?.fare || 0)}`}</button>
          </div>` : `<div class="ub-hint">Varış noktası seçip araç ücretlerini gör; yolculuk bitince hikâyedeki konumun otomatik güncellenir.</div>`}`;
      } else {
        inner = rides.length ? rides.map(r => `<article class="ub-card">
          <div class="ub-row"><b>${esc(r.emoji || "🚗")} ${esc(r.class_name)}</b><small>${esc(r.status)}</small></div>
          <p class="ub-hist-route">${esc(r.pickup)} → ${esc(r.destination)}</p>
          <small>${esc(r.driver)} · ${esc(r.car)} (${esc(r.plate)}) · <b>${fmt(r.fare)}</b></small>
          <button type="button" class="ub-sec ub-again" data-ub-again="${esc(r.destination)}">↻ Tekrar çağır</button>
        </article>`).join("") : '<div class="ue-empty">Henüz Uber yolculuk geçmişin yok.</div>';
      }
      body = `<nav class="ub-nav">${tabs.map(([k, l]) => `<button type="button" data-ub-tab="${k}" aria-pressed="${view.tab===k}">${l}</button>`).join("")}</nav>
        <div class="ub-inner">${inner}</div>`;
    }

    screen.innerHTML = appBarHtml("Uber") + `<div class="mc-ub"><div class="ub-body">${body}</div></div>`;
    bindAppBar(screen);
    const root = screen.querySelector(".mc-ub");
    root.querySelectorAll("[data-ub-tab]").forEach(b => b.onclick = () => { view.tab = b.dataset.ubTab; render(); });

    const doEstimate = async (pickup, dest) => {
      if (!dest.trim() || view.busy) return;
      view.pickup = pickup.trim() || defPickup;
      view.destination = dest.trim();
      view.busy = true;
      try {
        const res = await postJson("/__local_phone/uber/ride/estimate", {conv_id: cid, pickup: view.pickup, destination: view.destination});
        if (res?.ok) view.estimate = res.estimate;
        else toast(res?.error || "Ücret hesaplanamadı.");
      } catch { toast("Bağlantı kesildi."); }
      finally { view.busy = false; render(); }
    };

    const rForm = root.querySelector("[data-ub-route]");
    if (rForm) {
      rForm.oninput = () => {
        const fd = new FormData(rForm);
        view.pickup = String(fd.get("pickup") || "");
        view.destination = String(fd.get("destination") || "");
      };
      rForm.onsubmit = ev => { ev.preventDefault(); doEstimate(view.pickup || defPickup, view.destination); };
    }
    root.querySelectorAll("[data-ub-preset]").forEach(b => b.onclick = () => doEstimate(view.pickup || defPickup, b.dataset.ubPreset));
    root.querySelectorAll("[data-ub-cls]").forEach(b => b.onclick = () => { view.classId = b.dataset.ubCls; render(); });
    root.querySelectorAll("[data-ub-again]").forEach(b => b.onclick = () => { view.tab = "book"; doEstimate(defPickup, b.dataset.ubAgain); });

    const reqBtn = root.querySelector("[data-ub-request]");
    if (reqBtn) reqBtn.onclick = async () => {
      if (view.busy || !view.destination) return;
      const payment = paymentData(screen);
      view.busy = true; render();
      try {
        const res = await postJson("/__local_phone/uber/ride/request", {
          ...payment,
          conv_id: cid, pickup: view.pickup || defPickup, destination: view.destination, class_id: view.classId,
        });
        if (!res?.ok) toast(res?.error || "Araç çağrılamadı.");
        else {
          if (res.rulebook_snapshot) pushRulebookSnapshotToHud(res.target_message_id, res.rulebook_snapshot);
          view.estimate = null;
          toast(`🚗 ${res.ride.driver} (${res.ride.plate}) yola çıktı!`);
          await loadAllData(false);
        }
      } catch { toast("Bağlantı kesildi."); }
      finally { view.busy = false; render(); }
    };
    const compBtn = root.querySelector("[data-ub-complete]");
    if (compBtn) compBtn.onclick = async () => {
      if (view.busy) return;
      view.busy = true; render();
      try {
        const res = await postJson("/__local_phone/uber/ride/complete", {conv_id: cid});
        if (!res?.ok) toast(res?.error || "Tamamlanamadı.");
        else {
          if (res.rulebook_snapshot) pushRulebookSnapshotToHud(res.target_message_id, res.rulebook_snapshot);
          view.pickup = res.location || ""; view.destination = "";
          toast(`📍 ${res.location} konumuna ulaştın!`);
          await loadAllData(false);
        }
      } catch { toast("Bağlantı kesildi."); }
      finally { view.busy = false; render(); }
    };
    const cancBtn = root.querySelector("[data-ub-cancel]");
    if (cancBtn) cancBtn.onclick = async () => {
      if (view.busy) return;
      view.busy = true; render();
      try {
        const res = await postJson("/__local_phone/uber/ride/cancel", {conv_id: cid});
        if (!res?.ok) toast(res?.error || "İptal edilemedi.");
        else {
          if (res.rulebook_snapshot) pushRulebookSnapshotToHud(res.target_message_id, res.rulebook_snapshot);
          toast(res.transaction?.kind === "credit_refund"
            ? "Yolculuk iptal edildi, ücret kart borcundan düşüldü."
            : "Yolculuk iptal edildi, ücret ana hesaba iade edildi.");
          await loadAllData(false);
        }
      } catch { toast("Bağlantı kesildi."); }
      finally { view.busy = false; render(); }
    };
    const storyBtn = root.querySelector("[data-ub-story-live]");
    if (storyBtn && active) storyBtn.onclick = () => {
      injectChatText(`*${active.pickup} konumundan ${active.destination} yönüne çağırdığı ${active.class_name} (${active.car} · ${active.plate}) aracına bindi.*`);
    };
  }

  /* ==================== HOTSECRET (18+ BUTİK) ==================== */
  const newHotSecretView = () => ({
    tab: "shop",
    category: "Tümü",
    gender: "Tümü",
    sub: "Tümü",
    query: "",
    sort: "featured",
    page: 1,
    selectedId: "",
    catalog: null,
    fetchKey: "",
    fetchSeq: 0,
    loading: false,
    cart: [],
    address: "",
    note: "",
    busy: false,
  });
  let hotSecretView = newHotSecretView();
  let hotSecretSearchTimer = null;

  function hsCatalogKey(view, cid, cur) {
    return [cid || "", cur || "₺", view.category, view.gender, view.sub, view.query.trim(), view.sort, view.page].join("|");
  }

  async function fetchHotSecretCatalog(opts) {
    const view = hotSecretView;
    const cid = selectedConvId || "";
    const cur = phoneState?.hotsecret?.currency || phoneState?.bank?.currency || "₺";
    const key = hsCatalogKey(view, cid, cur);
    const seq = ++view.fetchSeq;
    view.fetchKey = key;
    view.loading = true;
    const inPlace = Boolean(opts && opts.inPlace);
    if (!inPlace && activeApp === "hotsecret") render();
    try {
      const params = new URLSearchParams();
      if (cid) params.set("conv_id", cid);
      if (view.category && view.category !== "Tümü") params.set("category", view.category);
      if (view.gender && view.gender !== "Tümü") params.set("gender", view.gender);
      if (view.sub && view.sub !== "Tümü") params.set("sub", view.sub);
      if (view.query.trim()) params.set("q", view.query.trim());
      if (view.sort && view.sort !== "featured") params.set("sort", view.sort);
      params.set("page", String(view.page || 1));
      params.set("page_size", "24");
      const res = await apiJson("/__local_phone/hotsecret/catalog?" + params.toString());
      if (seq !== view.fetchSeq) return;
      if (res && res.ok) {
        view.catalog = res;
        view.page = res.page || 1;
      }
    } catch {
      if (seq === view.fetchSeq) toast("HotSecret kataloğu yüklenemedi.");
    } finally {
      if (seq === view.fetchSeq) {
        view.loading = false;
        if (activeApp === "hotsecret") {
          const dr = document.getElementById("mc-v2-phone-drawer");
          const screen = dr && dr.querySelector("#mc-ios-screen");
          if (inPlace && screen && view.tab === "shop" && screen.querySelector("#hs-results-slot")) {
            updateHotSecretResultsSlot(screen);
          } else {
            render();
            if (opts && opts.scrollTop && screen) {
              const b = screen.querySelector(".hs-body");
              if (b) b.scrollTop = 0;
            }
          }
        }
      }
    }
  }

  function hsRenderResultsHtml(view, cur) {
    const fmt = v => esc(fmtMoney(v, cur));
    const catData = view.catalog;
    if (view.loading && !catData) {
      return '<div class="hs-empty">🔥 900+ ürünlü katalog yükleniyor…</div>';
    }
    const items = (catData && catData.items) || [];
    const total = catData ? (catData.total || 0) : 0;
    const page = catData ? (catData.page || 1) : 1;
    const pages = catData ? (catData.pages || 1) : 1;
    const hasFilter = view.category !== "Tümü" || view.gender !== "Tümü" || view.sub !== "Tümü" || Boolean(view.query.trim());
    const cartMap = new Map(view.cart.map(x => [x.id, x.qty]));

    const countBar = `<div class="hs-count-bar">
      <span>${view.loading ? "Güncelleniyor…" : `<b>${total}</b> ürün · Sayfa ${page}/${pages}`}</span>
      ${hasFilter ? '<button type="button" class="hs-reset" data-hs-reset>Filtreyi Sıfırla</button>' : ""}
    </div>`;

    if (!items.length) {
      return countBar + '<div class="hs-empty">Bu filtreye uygun ürün bulunamadı. Farklı bir kategori veya arama dene.</div>';
    }

    const cards = `<div class="hs-grid">${items.map(it => {
      const qty = cartMap.get(it.id) || 0;
      const expanded = view.selectedId === it.id;
      const gTag = it.gender === "Kadın" ? "♀ Kadın" : (it.gender === "Erkek" ? "♂ Erkek" : "⚤ Çift");
      return `<article class="hs-prod${expanded ? " is-open" : ""}" data-hs-card="${esc(it.id)}">
        <div class="hs-prod-top">
          ${productPhoto(it)}
          <div class="hs-prod-head">
            <div class="hs-badges">
              <span class="hs-brand">${esc(it.brand)}</span>
              <span class="hs-g-tag g-${it.gender === "Kadın" ? "f" : (it.gender === "Erkek" ? "m" : "c")}">${gTag}</span>
              ${it.is_new ? '<span class="hs-new-tag">YENİ</span>' : ""}
              ${it.is_outfit ? '<span class="hs-wear-tag">👗 Giyilebilir</span>' : ""}
            </div>
            <h4 class="hs-prod-title">${esc(it.name)}</h4>
          </div>
        </div>
        <div class="hs-prod-meta">
          <span class="hs-spec">📏 ${esc(it.spec)}</span>
          <span class="hs-sub-lbl">${esc(it.category)} · ${esc(it.sub)}</span>
          ${it.rating ? `<span class="hs-rate">⭐ ${it.rating} (${it.reviews})</span>` : ""}
        </div>
        <p class="hs-desc${expanded ? " full" : ""}">${esc(it.desc)}</p>
        <div class="hs-prod-foot">
          <strong class="hs-price">${fmt(it.price)}</strong>
          <div class="hs-prod-acts">
            <button type="button" class="hs-det-btn" data-hs-det="${esc(it.id)}">${expanded ? "Gizle" : "Detay"}</button>
            ${qty ? `<div class="hs-qty">
              <button type="button" data-hs-dec="${esc(it.id)}">−</button>
              <b>${qty}</b>
              <button type="button" class="add" data-hs-inc="${esc(it.id)}">+</button>
            </div>` : `<button type="button" class="hs-add-btn" data-hs-inc="${esc(it.id)}">+ Sepete Ekle</button>`}
          </div>
        </div>
      </article>`;
    }).join("")}</div>`;

    const pager = pages > 1 ? `<div class="hs-pager">
      <button type="button" data-hs-page="${page - 1}"${page <= 1 ? " disabled" : ""}>‹ Önceki</button>
      <span>Sayfa ${page} / ${pages}</span>
      <button type="button" data-hs-page="${page + 1}"${page >= pages ? " disabled" : ""}>Sonraki ›</button>
    </div>` : "";

    const cartCount = view.cart.reduce((s, x) => s + x.qty, 0);
    const cartSub = view.cart.reduce((s, x) => s + x.price * x.qty, 0);
    const stickyCta = cartCount ? `<button type="button" class="hs-primary hs-go-cart" data-hs-tab="cart">🔒 Sepete Git (${cartCount} ürün) · ${fmt(cartSub)}</button>` : "";

    return countBar + cards + pager + stickyCta;
  }

  function bindHotSecretResultsSlot(root, screen) {
    const view = hotSecretView;
    const slot = root.querySelector("#hs-results-slot");
    if (!slot) return;
    const keepScrollRender = () => {
      const b = root.querySelector(".hs-body");
      const y = b ? b.scrollTop : 0;
      render();
      const b2 = screen.querySelector(".hs-body");
      if (b2) b2.scrollTop = y;
    };
    const adjustCart = (pid, delta) => {
      const items = (view.catalog && view.catalog.items) || [];
      const found = items.find(x => x.id === pid);
      const ex = view.cart.find(x => x.id === pid);
      if (ex) {
        ex.qty = Math.min(10, ex.qty + delta);
        if (ex.qty <= 0) view.cart = view.cart.filter(x => x.id !== pid);
      } else if (delta > 0 && found) {
        view.cart.push({
          id: found.id,
          name: found.short_name || found.name,
          full_name: found.name,
          emoji: found.emoji,
          spec: found.spec,
          category: found.category,
          price: found.price,
          qty: 1,
        });
      }
      keepScrollRender();
    };
    bindProductPhotos(slot);
    slot.querySelectorAll("[data-hs-det]").forEach(b => b.onclick = () => {
      view.selectedId = view.selectedId === b.dataset.hsDet ? "" : b.dataset.hsDet;
      keepScrollRender();
    });
    slot.querySelectorAll("[data-hs-inc]").forEach(b => b.onclick = () => adjustCart(b.dataset.hsInc, 1));
    slot.querySelectorAll("[data-hs-dec]").forEach(b => b.onclick = () => adjustCart(b.dataset.hsDec, -1));
    slot.querySelectorAll("[data-hs-page]").forEach(b => b.onclick = () => {
      const p = parseInt(b.dataset.hsPage, 10) || 1;
      if (p < 1 || (view.catalog && p > view.catalog.pages)) return;
      view.page = p;
      fetchHotSecretCatalog({ scrollTop: true });
    });
    slot.querySelectorAll("[data-hs-tab]").forEach(b => b.onclick = () => {
      view.tab = b.dataset.hsTab;
      render();
    });
    const resetBtn = slot.querySelector("[data-hs-reset]");
    if (resetBtn) resetBtn.onclick = () => {
      view.category = "Tümü"; view.gender = "Tümü"; view.sub = "Tümü"; view.query = ""; view.sort = "featured"; view.page = 1;
      fetchHotSecretCatalog({ scrollTop: true });
    };
  }

  function updateHotSecretResultsSlot(screen) {
    const root = screen.querySelector(".mc-hs");
    if (!root) return;
    const view = hotSecretView;
    const cur = phoneState?.hotsecret?.currency || phoneState?.bank?.currency || "₺";
    const slot = root.querySelector("#hs-results-slot");
    if (slot) {
      slot.innerHTML = hsRenderResultsHtml(view, cur);
      bindHotSecretResultsSlot(root, screen);
    }
    const subSel = root.querySelector("#hs-sub-select");
    if (subSel && view.catalog && Array.isArray(view.catalog.subcategories)) {
      const opts = ["Tümü", ...view.catalog.subcategories];
      subSel.innerHTML = opts.map(s => `<option value="${esc(s)}"${view.sub === s ? " selected" : ""}>${s === "Tümü" ? "Alt kategori: Tümü" : esc(s)}</option>`).join("");
    }
  }

  function renderHotSecret(screen) {
    const hs = phoneState?.hotsecret;
    const view = hotSecretView;
    const cid = selectedConvId;
    if (!cid || !hs) {
      screen.innerHTML = appBarHtml("HotSecret") + '<div class="mc-v2-body">Önce bir sohbet aç.</div>';
      bindAppBar(screen);
      return;
    }
    const cur = hs.currency || phoneState?.bank?.currency || "₺";
    const fmt = v => esc(fmtMoney(v, cur));
    const orders = hs.orders || [];
    const inventory = hs.inventory || [];
    const cartCount = view.cart.reduce((s, x) => s + x.qty, 0);
    const defAddr = view.address || phoneState.story_location || "Ev";
    const freeLimit = Number(hs.free_shipping_limit || 1500);
    const shipFee = Number(hs.shipping_fee || 70);

    const expectedKey = hsCatalogKey(view, cid, cur);
    if (view.tab === "shop" && view.fetchKey !== expectedKey && !view.loading) {
      fetchHotSecretCatalog();
    }

    const tabs = [
      ["shop", "Mağaza"],
      ["cart", cartCount ? `Sepet · ${cartCount}` : "Sepet"],
      ["orders", orders.length ? `Sipariş · ${orders.length}` : "Sipariş"],
      ["closet", inventory.length ? `Dolabım · ${inventory.length}` : "Dolabım"],
    ];

    let body = "";
    if (view.tab === "shop") {
      const cats = [{ name: "Tümü", count: hs.total_products || 900 }, ...(hs.categories || [])];
      const genders = [
        ["Tümü", "Tümü"],
        ["Kadın", "♀ Kadın"],
        ["Erkek", "♂ Erkek"],
        ["Çift", "⚤ Çift"],
      ];
      const subs = ["Tümü", ...((view.catalog && view.catalog.subcategories) || [])];
      body = `<div class="hs-hero">
          <div><b>🔥 HotSecret 18+</b><small>${hs.total_products || 900} ürün · %100 Gizli Kargo</small></div>
          <span class="hs-disc-pill">🔒 Gizli Paket</span>
        </div>
        <div class="hs-cats">${cats.map(c => `<button type="button" data-hs-cat="${esc(c.name)}" aria-pressed="${view.category === c.name}">${c.name === "Yeni" ? "✨ " : ""}${esc(c.name)} <small>${c.count}</small></button>`).join("")}</div>
        <div class="hs-genders">${genders.map(([k, lbl]) => `<button type="button" data-hs-gen="${k}" aria-pressed="${view.gender === k}">${lbl}</button>`).join("")}</div>
        <div class="hs-controls">
          <input class="hs-search" id="hs-search" maxlength="80" value="${esc(view.query)}" placeholder="🔍 Ürün, boyut (cm/ml), marka ara…">
          <div class="hs-selects">
            <select id="hs-sub-select">${subs.map(s => `<option value="${esc(s)}"${view.sub === s ? " selected" : ""}>${s === "Tümü" ? "Alt kategori: Tümü" : esc(s)}</option>`).join("")}</select>
            <select id="hs-sort-select">
              <option value="featured"${view.sort === "featured" ? " selected" : ""}>Önerilen</option>
              <option value="price_asc"${view.sort === "price_asc" ? " selected" : ""}>En Ucuz</option>
              <option value="price_desc"${view.sort === "price_desc" ? " selected" : ""}>En Pahalı</option>
              <option value="rating"${view.sort === "rating" ? " selected" : ""}>En Yüksek Puan</option>
            </select>
          </div>
        </div>
        <div id="hs-results-slot">${hsRenderResultsHtml(view, cur)}</div>`;
    } else if (view.tab === "cart") {
      if (!view.cart.length) {
        body = '<div class="hs-empty">Sepetin boş. 900 ürünlük koleksiyondan dilediğini gizli kargoyla sipariş verebilirsin.</div>' +
          '<button type="button" class="hs-primary" data-hs-tab="shop">Mağazaya Dön</button>';
      } else {
        const sub = view.cart.reduce((s, x) => s + x.price * x.qty, 0);
        const ship = sub >= freeLimit ? 0 : shipFee;
        const total = sub + ship;
        const remain = Math.max(0, freeLimit - sub);
        body = `<div class="hs-ship-bar ${ship === 0 ? "free" : ""}">
            ${ship === 0 ? "✓ Ücretsiz %100 Gizli Kargo kazandın!" : `📦 Ücretsiz gizli kargo için ${fmt(remain)} daha ekle`}
          </div>
          <div class="hs-card">
            ${view.cart.map(it => `<div class="hs-cart-row">
              <span class="hs-cart-info"><b>${esc(it.emoji || "🔥")} ${esc(it.name)}</b><small>${esc(it.spec)} · ${fmt(it.price)} × ${it.qty}</small></span>
              <div class="hs-qty">
                <button type="button" data-hs-cdec="${esc(it.id)}">−</button>
                <b>${it.qty}</b>
                <button type="button" class="add" data-hs-cinc="${esc(it.id)}">+</button>
              </div>
            </div>`).join("")}
            <div class="hs-totals">
              <div class="hs-row"><small>Ara toplam</small><small>${fmt(sub)}</small></div>
              <div class="hs-row"><small>Gizli kargo</small><small>${ship === 0 ? "Ücretsiz" : fmt(ship)}</small></div>
              <div class="hs-row"><b>Toplam</b><b class="hs-price">${fmt(total)}</b></div>
            </div>
          </div>
          <form class="hs-card hs-checkout" data-hs-checkout>
            <div class="hs-discreet-note">🔒 Dış pakette HotSecret logosu veya ürün bilgisi bulunmaz. Hikâyedeki diğer karakterler sen göstermedikçe bilmez.</div>
            <label>Teslimat adresi<input name="address" maxlength="120" required value="${esc(defAddr)}"></label>
            <label>Gizli kargo notu<input name="note" maxlength="160" placeholder="Gizli paket, zili çalma, kapıya bırak…" value="${esc(view.note)}"></label>
            ${paymentOptions()}
            <button type="submit" class="hs-primary"${view.busy ? " disabled" : ""}>${view.busy ? "Sipariş hazırlanıyor…" : `🔒 Gizli Siparişi Onayla · ${fmt(total)}`}</button>
          </form>`;
      }
    } else if (view.tab === "orders") {
      body = orders.length ? orders.map(o => {
        const isLive = o.status !== "Teslim edildi";
        const itemsLine = (o.items || []).map(i => `${i.qty}× ${i.name} (${i.spec})`).join(", ");
        return `<article class="hs-card">
          <div class="hs-row"><b>🔒 Gizli Paket #${esc(String(o.id || "").slice(-4))}</b>
            <span class="hs-status ${isLive ? "live" : "done"}">${isLive ? "📦 Gizli Kargoda" : "✅ Teslim edildi"}</span></div>
          <p class="hs-ord-items">${esc(itemsLine)}</p>
          <small>📍 ${esc(o.address)} · ${esc(o.at || "")} · <b>${fmt(o.total)}</b></small>
          ${o.note ? `<small>📝 ${esc(o.note)}</small>` : ""}
          <div class="hs-ord-acts">
            ${isLive ? `<button type="button" class="hs-btn-sm good" data-hs-deliver="${esc(o.id)}">✅ Teslim aldım</button>` : ""}
            <button type="button" class="hs-btn-sm" data-hs-story-ord="${esc(o.id)}">↩ Hikâyeye aktar</button>
          </div></article>`;
      }).join("") : '<div class="hs-empty">Henüz HotSecret siparişin yok.</div>';
    } else {
      body = inventory.length ? inventory.map(it => `<article class="hs-card hs-inv-card${it.equipped ? " is-eq" : ""}">
        <div class="hs-row">
          <span class="hs-cart-info"><b>${esc(it.emoji || "🔥")} ${esc(it.name)}</b>
            <small>${esc(it.category)} · ${esc(it.spec)}${it.qty > 1 ? ` · ${it.qty} adet` : ""}</small></span>
          ${it.equipped ? '<span class="hs-status live">👗 Üzerinde</span>' : ""}
        </div>
        <div class="hs-ord-acts">
          ${it.is_outfit ? `<button type="button" class="hs-btn-sm${it.equipped ? "" : " good"}" data-hs-equip="${esc(it.inv_id)}">${it.equipped ? "Çıkar" : "👗 Üzerine Giy"}</button>` : ""}
          <button type="button" class="hs-btn-sm" data-hs-story-inv="${esc(it.inv_id)}">↩ Hikâyeye aktar</button>
        </div>
      </article>`).join("") : '<div class="hs-empty">Dolabın henüz boş. Sipariş verdiğin ürünler buraya gizlice eklenir.</div>';
    }

    screen.innerHTML = appBarHtml("HotSecret") + `<div class="mc-hs">
      <nav>${tabs.map(([k, lbl]) => `<button type="button" data-hs-tab="${k}" aria-pressed="${view.tab === k}">${lbl}</button>`).join("")}</nav>
      <div class="hs-body">${body}</div></div>`;
    bindAppBar(screen);

    const root = screen.querySelector(".mc-hs");
    root.querySelectorAll("[data-hs-tab]").forEach(b => b.onclick = () => {
      view.tab = b.dataset.hsTab;
      render();
    });
    root.querySelectorAll("[data-hs-cat]").forEach(b => b.onclick = () => {
      view.category = b.dataset.hsCat;
      view.sub = "Tümü";
      view.page = 1;
      view.selectedId = "";
      fetchHotSecretCatalog({ scrollTop: true });
    });
    root.querySelectorAll("[data-hs-gen]").forEach(b => b.onclick = () => {
      view.gender = b.dataset.hsGen;
      view.sub = "Tümü";
      view.page = 1;
      view.selectedId = "";
      fetchHotSecretCatalog({ scrollTop: true });
    });
    const subSel = root.querySelector("#hs-sub-select");
    if (subSel) subSel.onchange = () => {
      view.sub = subSel.value;
      view.page = 1;
      fetchHotSecretCatalog({ scrollTop: true });
    };
    const sortSel = root.querySelector("#hs-sort-select");
    if (sortSel) sortSel.onchange = () => {
      view.sort = sortSel.value;
      view.page = 1;
      fetchHotSecretCatalog({ scrollTop: true });
    };
    const srch = root.querySelector("#hs-search");
    if (srch) srch.oninput = () => {
      view.query = srch.value;
      view.page = 1;
      clearTimeout(hotSecretSearchTimer);
      hotSecretSearchTimer = setTimeout(() => fetchHotSecretCatalog({ inPlace: true }), 240);
    };

    bindHotSecretResultsSlot(root, screen);

    root.querySelectorAll("[data-hs-cinc]").forEach(b => b.onclick = () => {
      const ex = view.cart.find(x => x.id === b.dataset.hsCinc);
      if (ex && ex.qty < 10) ex.qty += 1;
      render();
    });
    root.querySelectorAll("[data-hs-cdec]").forEach(b => b.onclick = () => {
      const ex = view.cart.find(x => x.id === b.dataset.hsCdec);
      if (!ex) return;
      ex.qty -= 1;
      if (ex.qty <= 0) view.cart = view.cart.filter(x => x.id !== ex.id);
      render();
    });

    const coForm = root.querySelector("[data-hs-checkout]");
    if (coForm) {
      coForm.oninput = () => {
        const fd = new FormData(coForm);
        view.address = String(fd.get("address") || "");
        view.note = String(fd.get("note") || "");
      };
      coForm.onsubmit = async ev => {
        ev.preventDefault();
        if (view.busy || !view.cart.length) return;
        const payment = paymentData(screen);
        view.busy = true;
        render();
        try {
          const res = await postJson("/__local_phone/hotsecret/order", {
            ...payment,
            conv_id: cid,
            items: view.cart.map(x => ({ id: x.id, qty: x.qty })),
            address: view.address || defAddr,
            note: view.note,
          });
          if (!res?.ok) toast(res?.error || "Sipariş oluşturulamadı.");
          else {
            if (res.rulebook_snapshot) pushRulebookSnapshotToHud(res.target_message_id, res.rulebook_snapshot);
            view.cart = []; view.note = ""; view.tab = "orders";
            toast("🔒 HotSecret gizli kargo siparişin onaylandı!");
            await loadAllData(false);
          }
        } catch { toast("Bağlantı kesildi."); }
        finally { view.busy = false; render(); }
      };
    }

    root.querySelectorAll("[data-hs-deliver]").forEach(b => b.onclick = async () => {
      const res = await postJson("/__local_phone/hotsecret/deliver", { conv_id: cid, order_id: b.dataset.hsDeliver });
      if (res?.ok) { toast("📦 Gizli paket teslim alındı ve dolabına eklendi."); await loadAllData(false); }
      else toast(res?.error || "Güncellenemedi.");
    });
    root.querySelectorAll("[data-hs-story-ord]").forEach(b => b.onclick = () => {
      const ord = orders.find(o => o.id === b.dataset.hsStoryOrd);
      if (!ord) return;
      const itemsLine = (ord.items || []).map(i => `${i.qty}x ${i.name}`).join(", ");
      const txt = ord.status === "Teslim edildi"
        ? `*HotSecret'tan gelen sade, etiketsiz gizli kargo paketini açıp içindeki ${itemsLine} ürünlerini çıkardı.*`
        : `*Telefonundan gizlice HotSecret sitesine girip ${itemsLine} sipariş etti ve gizli kargoyu seçti.*`;
      injectChatText(txt);
    });
    root.querySelectorAll("[data-hs-equip]").forEach(b => b.onclick = async () => {
      const res = await postJson("/__local_phone/hotsecret/equip", { conv_id: cid, inv_id: b.dataset.hsEquip });
      if (res?.ok) {
        if (res.rulebook_snapshot) pushRulebookSnapshotToHud(res.target_message_id, res.rulebook_snapshot);
        toast(res.outfit ? `👗 Üzerine giyildi: ${res.outfit}` : "Üzerinden çıkarıldı.");
        await loadAllData(false);
      } else toast(res?.error || "Güncellenemedi.");
    });
    root.querySelectorAll("[data-hs-story-inv]").forEach(b => b.onclick = () => {
      const it = inventory.find(x => x.inv_id === b.dataset.hsStoryInv);
      if (!it) return;
      const txt = it.is_outfit
        ? `*Dolabından HotSecret'tan aldığı ${it.name} (${it.spec}) parçasını çıkarıp giydi.*`
        : `*Özel çekmecesinden HotSecret'tan aldığı ${it.name} (${it.spec}) ürününü çıkardı.*`;
      injectChatText(txt);
    });
  }

  // MeirAir uses the same simulated date/time as the world and Rulebook.
  let airDraft = {}, flightTimer, flightRoute = "";
  const shownFlights = new Set();
  const airTime = iso => iso.slice(0, 10).split("-").reverse().join(".") + " · " + iso.slice(11, 16);
  const airRemaining = t => [Math.floor(t.minutes / 60) ? Math.floor(t.minutes / 60) + " sa" : "",
    t.minutes % 60 ? (t.minutes % 60) + " dk" : ""].filter(Boolean).join(" ");
  const airMessage = t => `✈ MeirAir · ${t.origin} → ${t.destination} uçuşuna ${airRemaining(t)} kaldı.`;

  function checkFlights(cid, flights, mid) {
    if (!cid || !Array.isArray(flights)) return;
    const upcoming = flights.find(t => t.notify && !shownFlights.has(cid + t.id));
    if (!upcoming) return;
    const key = cid + upcoming.id;
    shownFlights.add(key);
    if (!isOpen || activeApp !== "home") toast(airMessage(upcoming));
    apiJson("/__local_phone/air/seen", {
      method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({conv_id:cid, active_msg_id:mid || "", id:upcoming.id})
    }).then(r => { if (!r.ok) shownFlights.delete(key); }).catch(() => shownFlights.delete(key));
  }

  function scheduleFlights(delay = 500) {
    clearTimeout(flightTimer);
    flightTimer = setTimeout(async () => {
      if (!isChatRoute() || document.hidden) return;
      const {convId, charId} = detectChatContextFromUrl();
      if (!convId && !charId) return;
      const route = location.href;
      const mid = getActiveBotMessageFromReact()?.id || "";
      const params = new URLSearchParams({conv_id:convId, char_id:charId, active_msg_id:mid});
      try {
        const data = await apiJson("/__local_phone/air/status?" + params);
        if (location.href !== route || document.hidden || !data.flights) return;
        if (mid && getActiveBotMessageFromReact()?.id !== mid) return;
        checkFlights(data.conversation_id, data.flights, mid);
        if (isOpen && phoneState?.conversation_id === data.conversation_id &&
            JSON.stringify(phoneState.flights) !== JSON.stringify(data.flights)) {
          phoneState.flights = data.flights;
          if (activeApp === "home" || activeApp === "air") render();
        }
        if (data.flights.some(t => t.minutes > 0)) scheduleFlights(15000);
      } catch { scheduleFlights(30000); }
    }, delay);
  }

  function renderAir(screen) {
    const ph = phoneState || {};
    const tickets = ph.flights || [], v = airDraft;
    const past = tickets.filter(t => t.status === "Tamamlandı");
    const cur = ph.bank?.currency || "₺";
    const airport = (key,label) => `<label>${label}
      <input id="air-${key}" type="search" autocomplete="off" maxlength="90" placeholder="Şehir, ülke veya IATA" value="${esc(v[key]?.label || v[key+'Text'] || "")}">
      <span class="mc-air-options" id="air-${key}-options"></span></label>`;
    const card = t => `<article class="mc-flight">
      <div><b>${esc(t.origin)}</b><i>······ ✈ ······</i><b>${esc(t.destination)}</b></div>
      <strong>${esc(t.route)}</strong>
      <div><span>Kalkış</span><b>${esc(airTime(t.departure))}</b></div>
      <div><span>Varış</span><b>${esc(airTime(t.arrival))}</b></div>
      <div><span>${t.km} km · ${Math.floor(t.duration/60)} sa ${t.duration%60} dk</span><b>${esc(fmtMoney(t.price,t.currency))}</b></div>
      ${t.id ? `<footer><div><b>${esc(t.passenger)}</b><code>${esc(t.id)}</code></div>
        ${t.account ? `<small>Ödeme · ${esc(t.account)}</small>` : ""}
        <strong>${t.due ? "Kalkışa " + esc(airRemaining(t)) + " kaldı" : esc(t.status)}</strong></footer>` : ""}
    </article>`;
    screen.innerHTML = appBarHtml("MeirAir") + `<div class="mc-v2-body mc-air">
      <section class="mc-air-head"><b>✈ MeirAir</b><span>Ana hesap · ${esc(fmtMoney(ph.bank?.balance,cur))}</span>
        <small>Hikâye saati · ${esc(ph.story_date || "")} · ${esc(ph.story_time || "")}</small></section>
      ${tickets.length ? `<h3>Biletlerim</h3>${tickets.filter(t => t.status !== "Tamamlandı").map(card).join("")}` : ""}
      ${past.length ? `<details><summary>Geçmiş uçuşlar (${past.length})</summary>${past.reverse().map(card).join("")}</details>` : ""}
      <h3>Yeni uçuş</h3>
      ${airport("origin","Nereden") }${airport("destination","Nereye")}
      <div class="mc-air-dates"><label>Tarih<input id="air-date" type="date" min="${esc(ph.story_date)}" value="${esc(v.date || ph.story_date)}"></label>
        <label>Saat<input id="air-time" type="time" value="${esc(v.time || "")}"></label></div>
      <small>Uçuşlar hikâye saatine göre planlanır. Kalkışa 6 saat kaldığında telefonun haber verir.</small>
      <div id="air-offer">${v.offer ? card(v.offer) : ""}</div>
      ${paymentOptions()}
      <button class="mc-v2-btn" id="air-submit" type="button">${v.offer ? "Bileti satın al" : "Uçuşu göster"}</button>
    </div>`;
    bindAppBar(screen);
    const find = id => screen.querySelector("#air-" + id);
    const submit = find("submit");
    const reset = () => {
      v.offer = null;
      find("offer").innerHTML = "";
      submit.textContent = "Uçuşu göster";
    };
    for (const field of ["origin","destination"]) {
      const input = find(field), options = find(field+"-options");
      let timer;
      const suggest = () => {
        const q = input.value.trim();
        clearTimeout(timer);
        options.replaceChildren();
        timer = setTimeout(async () => {
          try {
            const data = await apiJson("/__local_phone/air/airports?q=" + encodeURIComponent(q));
            if (!input.isConnected || q !== input.value.trim() || document.activeElement !== input) return;
            options.textContent = data.airports.length ? "" : "Havalimanı bulunamadı.";
            for (const a of data.airports) {
              const btn = document.createElement("button");
              btn.type = "button"; btn.dataset.airport = a.code;
              const label = a.city + " (" + a.code + ")";
              btn.innerHTML = `<b>${esc(label)} · ${esc(a.country)}</b><small>${esc(a.name)}</small>`;
              btn.onmousedown = e => e.preventDefault();
              btn.onclick = () => {
                reset(); v[field] = {code:a.code, label}; input.value = label;
                options.replaceChildren(); input.blur();
              };
              options.appendChild(btn);
            }
          } catch { options.textContent = "Arama başarısız. Tekrar dene."; }
        }, 160);
      };
      input.onfocus = () => { input.select(); suggest(); };
      input.oninput = () => { reset(); v[field] = null; v[field+"Text"] = input.value; suggest(); };
      input.onblur = () => setTimeout(() => {
        if (!options.contains(document.activeElement)) options.replaceChildren();
      }, 200);
    }
    for (const k of ["date","time"]) find(k).oninput = () => { reset(); v[k] = find(k).value; };
    submit.onclick = async () => {
      const cid = selectedConvId;
      if (!v.origin || !v.destination) return toast("İki havalimanını da listeden seç.");
      if (!find("date").value || !find("time").value) return toast("Tarih ve saat seç.");
      const body = {conv_id:cid, origin:v.origin.code, destination:v.destination.code,
        departure:find("date").value+"T"+find("time").value};
      if (v.offer) {
        if (body.origin !== v.offer.origin || body.destination !== v.offer.destination ||
            body.departure !== v.offer.departure) return reset();
        const offer = v.offer;
        await phoneAction(submit,"air/book",{...body, ...paymentData(screen), price:offer.price, currency:offer.currency},"MeirAir biletin hazır.");
        if (v === airDraft && phoneState?.flights?.some(t => t.departure === body.departure)) {
          airDraft = {}; scheduleFlights();
          if (activeApp === "air") render();
        }
        return;
      }
      submit.disabled = true;
      try {
        const res = await postJson("/__local_phone/air/quote",body);
        if (!submit.isConnected || body.origin !== v.origin?.code || body.destination !== v.destination?.code ||
            body.departure !== find("date").value+"T"+find("time").value) return;
        if (!res.ok) return toast(res.error);
        v.offer = res.ticket;
        find("offer").innerHTML = card(v.offer);
        submit.textContent = "Bileti satın al";
        submit.scrollIntoView({block:"nearest"});
      } catch { toast("Uçuş sorgulanamadı."); }
      finally { submit.disabled = false; }
    };
  }

  const velvetView = { tab: "browse", gender: "all", city: "all", query: "", selectedId: "", pkgId: "dinner", discreet: true };
  const afterDarkView = { tab: "venues", city: "all", selectedId: "", tierId: "bar_table", guests: 2 };
  const vaultView = { unlocked: false, pin: "", items: [], convId: "", category: "Sır / Özel Not" };

  function _nlInitials(name) {
    return String(name || "?").trim().split(/\s+/).slice(0, 2).map((w) => (w[0] || "").toLocaleUpperCase("tr-TR")).join("") || "?";
  }

  function renderVelvetApp(screen) {
    const ph = phoneState || {};
    const vlv = ph.velvet || { profiles: [], packages: [], cities: [], bookings: [], currency: ph.bank?.currency || "₺" };
    const cur = vlv.currency || ph.bank?.currency || "₺";
    const defDate = ph.story_date || v2State?.world?.date || "2026-12-29";
    const defTime = ph.story_time || "21:00";
    const selected = velvetView.selectedId ? (vlv.profiles || []).find((p) => p.id === velvetView.selectedId) : null;

    let bodyHtml = "";
    if (selected && velvetView.tab === "browse") {
      const pkg = (vlv.packages || []).find((x) => x.id === velvetView.pkgId) || vlv.packages[0] || { id: "dinner", label: "Akşam Yemeği Eşliği", hours: 2, mult: 1 };
      const est = Math.round(selected.hourly_price * (pkg.mult || 1));
      bodyHtml = `
        <button type="button" class="mc-v2-btn secondary" id="mc-vlv-back" style="margin-bottom:8px">← Profillere Dön</button>
        <div class="mc-v2-card">
          <div style="display:flex;gap:12px;align-items:center">
            <div class="mc-vlv-avatar" style="width:54px;height:54px;background:linear-gradient(145deg,${esc(selected.palette[0])},${esc(selected.palette[1])})">${esc(_nlInitials(selected.name))}</div>
            <div style="min-width:0;flex:1">
              <div style="font-size:15px;font-weight:800">${esc(selected.name)} · ${esc(selected.age)}</div>
              <div class="mc-v2-muted" style="font-size:12px">${selected.gender === "female" ? "Kadın" : "Erkek"} · ${esc(selected.city)} (${esc(selected.district)}) · ★ ${esc(selected.rating)}</div>
              <div class="mc-vlv-tags">${(selected.languages || []).map((l) => `<span>${esc(l)}</span>`).join("")}<span>${esc(selected.style)}</span></div>
            </div>
          </div>
          <p style="font-size:12.5px;line-height:1.45;margin:10px 0 6px;color:#e2e8f0">${esc(selected.bio)}</p>
          <small class="mc-v2-muted">Kurgusal 18+ VIP refakat & sosyal eşlikçi servisi · Ajanda, Rehber, SMS, MeirBank & Gizli Hafıza senkronlu.</small>
        </div>
        <div class="mc-v2-card">
          <h4>📅 Randevu Oluştur</h4>
          <label class="mc-v2-muted" style="font-size:11px">Paket</label>
          <select class="mc-v2-select" id="mc-vlv-pkg">
            ${(vlv.packages || []).map((pk) => `<option value="${esc(pk.id)}"${pk.id === pkg.id ? " selected" : ""}>${esc(pk.emoji || "")} ${esc(pk.label)} (${pk.hours} sa) — ${money(selected.hourly_price * pk.mult, cur)}</option>`).join("")}
          </select>
          <div style="display:flex;gap:6px">
            <input class="mc-v2-input" type="date" id="mc-vlv-date" value="${esc(defDate)}" style="flex:1">
            <input class="mc-v2-input" type="time" id="mc-vlv-time" value="${esc(defTime)}" style="width:105px">
          </div>
          <input class="mc-v2-input" id="mc-vlv-loc" maxlength="100" value="${esc(ph.story_location || (selected.city + " · " + selected.district))}" placeholder="Buluşma yeri / otel / restoran">
          <input class="mc-v2-input" id="mc-vlv-note" maxlength="200" placeholder="Kısa not (kıyafet kodu, tercihler...)">
          <label class="mc-v2-row" style="font-size:12px"><span>Gizli banka açıklaması ("Velvet Danışmanlık")</span><input type="checkbox" id="mc-vlv-discreet"${velvetView.discreet ? " checked" : ""}></label>
          ${paymentOptions(ph.bank || {})}
          <button type="button" class="mc-v2-btn good" id="mc-vlv-book" style="width:100%;margin-top:6px">✨ Onayla (${money(est, cur)})</button>
        </div>`;
    } else if (velvetView.tab === "bookings") {
      const bList = vlv.bookings || [];
      bodyHtml = `<div class="mc-v2-card"><h4>🖤 Randevularım (${bList.length})</h4>` +
        (bList.length ? bList.map((b) => `
          <div class="mc-agenda-item${b.status !== "Onaylandı" ? " is-done" : ""}">
            <div style="min-width:0;flex:1">
              <div style="font-size:11px;color:#fb7185;font-weight:700">${esc(b.status)} · ${esc(b.date)} ${esc(b.time)}</div>
              <div style="font-size:13px;font-weight:700">${esc(b.name)} (${b.gender === "female" ? "Kadın" : "Erkek"}, ${esc(b.age)})</div>
              <div class="mc-v2-muted" style="font-size:11px">${esc(b.package_label)} · ${esc(b.location)} · ${money(b.price, b.currency || cur)}</div>
              <div style="display:flex;gap:6px;margin-top:6px;flex-wrap:wrap">
                <button type="button" class="mc-v2-btn secondary mc-vlv-sms" data-name="${esc(b.name)}" style="padding:4px 8px;font-size:11px">💬 Mesaj</button>
                ${b.status === "Onaylandı" ? `
                  <button type="button" class="mc-v2-btn good mc-vlv-st" data-id="${esc(b.id)}" data-st="Tamamlandı" style="padding:4px 8px;font-size:11px">✓ Tamamlandı</button>
                  <button type="button" class="mc-v2-btn danger mc-vlv-st" data-id="${esc(b.id)}" data-st="İptal Edildi" style="padding:4px 8px;font-size:11px">✕ İptal & İade</button>
                ` : ""}
              </div>
            </div>
          </div>`).join("") : '<p class="mc-v2-muted">Henüz Velvet randevun yok.</p>') + `</div>`;
    } else {
      const q = velvetView.query.trim().toLocaleLowerCase("tr-TR");
      const list = (vlv.profiles || []).filter((p) => {
        if (velvetView.gender !== "all" && p.gender !== velvetView.gender) return false;
        if (velvetView.city !== "all" && p.city !== velvetView.city) return false;
        if (q && !(`${p.name} ${p.city} ${p.style} ${p.bio}`.toLocaleLowerCase("tr-TR").includes(q))) return false;
        return true;
      });
      bodyHtml = `
        <div class="mc-nl-pills">
          ${[["all", "Tümü"], ["female", "Kadın"], ["male", "Erkek"]].map(([k, lbl]) =>
            `<button type="button" class="mc-nl-pill${velvetView.gender === k ? " active" : ""}" data-vg="${k}">${lbl}</button>`).join("")}
          <select class="mc-v2-select" id="mc-vlv-city" style="width:auto;min-height:30px;padding:3px 8px;font-size:12px;margin:0">
            <option value="all"${velvetView.city === "all" ? " selected" : ""}>Tüm Şehirler</option>
            ${(vlv.cities || []).map((c) => `<option value="${esc(c)}"${velvetView.city === c ? " selected" : ""}>${esc(c)}</option>`).join("")}
          </select>
        </div>
        <input class="mc-v2-input" id="mc-vlv-q" value="${esc(velvetView.query)}" placeholder="İsim, şehir veya tarz ara...">
        <small class="mc-v2-muted">${list.length} VIP profil (21+ · Kurgusal RP · Gizli Ödeme)</small>
        ${list.map((p) => `
          <div class="mc-vlv-card">
            <div class="mc-vlv-avatar" style="background:linear-gradient(145deg,${esc(p.palette[0])},${esc(p.palette[1])})">${esc(_nlInitials(p.name))}</div>
            <div class="mc-vlv-meta">
              <div style="display:flex;justify-content:space-between;gap:6px">
                <strong>${esc(p.name)}, ${esc(p.age)}</strong>
                <span style="color:#fda4af;font-weight:700">${money(p.hourly_price, cur)}</span>
              </div>
              <div class="mc-v2-muted">${p.gender === "female" ? "Kadın" : "Erkek"} · ${esc(p.city)} · ★ ${esc(p.rating)}</div>
              <div class="mc-vlv-tags">${(p.languages || []).map((l) => `<span>${esc(l)}</span>`).join("")}<span>${esc(p.style)}</span></div>
              <button type="button" class="mc-v2-btn mc-vlv-pick" data-id="${esc(p.id)}" style="margin-top:6px;padding:5px 10px;font-size:11.5px;width:100%">Profili & Randevu Paketlerini Gör</button>
            </div>
          </div>`).join("")}`;
    }

    screen.innerHTML = appBarHtml("Velvet · VIP +18") +
      `<div class="mc-v2-body">
        <div class="mc-nl-pills" style="margin-bottom:10px">
          <button type="button" class="mc-nl-pill${velvetView.tab === "browse" ? " active" : ""}" data-vt="browse">Profiller</button>
          <button type="button" class="mc-nl-pill${velvetView.tab === "bookings" ? " active" : ""}" data-vt="bookings">Randevularım (${vlv.active_count || 0})</button>
        </div>
        ${bodyHtml}
      </div>`;
    bindAppBar(screen);

    screen.querySelectorAll("[data-vt]").forEach((b) => b.addEventListener("click", () => { velvetView.tab = b.dataset.vt; velvetView.selectedId = ""; render(); }));
    screen.querySelectorAll("[data-vg]").forEach((b) => b.addEventListener("click", () => { velvetView.gender = b.dataset.vg; render(); }));
    const cityEl = screen.querySelector("#mc-vlv-city");
    if (cityEl) cityEl.addEventListener("change", () => { velvetView.city = cityEl.value; render(); });
    const qEl = screen.querySelector("#mc-vlv-q");
    if (qEl) qEl.addEventListener("change", () => { velvetView.query = qEl.value; render(); });
    screen.querySelectorAll(".mc-vlv-pick").forEach((b) => b.addEventListener("click", () => { velvetView.selectedId = b.dataset.id; render(); }));
    const backBtn = screen.querySelector("#mc-vlv-back");
    if (backBtn) backBtn.addEventListener("click", () => { velvetView.selectedId = ""; render(); });
    const pkgEl = screen.querySelector("#mc-vlv-pkg");
    if (pkgEl) pkgEl.addEventListener("change", () => { velvetView.pkgId = pkgEl.value; render(); });
    const discEl = screen.querySelector("#mc-vlv-discreet");
    if (discEl) discEl.addEventListener("change", () => { velvetView.discreet = Boolean(discEl.checked); });
    const bookBtn = screen.querySelector("#mc-vlv-book");
    if (bookBtn && selected) {
      bookBtn.addEventListener("click", async () => {
        if (!selectedConvId) return toast("Önce bir sohbet seç.");
        const res = await postJson("/__local_phone/velvet/book", {
          conv_id: selectedConvId,
          profile_id: selected.id,
          package_id: screen.querySelector("#mc-vlv-pkg")?.value || velvetView.pkgId,
          date: screen.querySelector("#mc-vlv-date")?.value || defDate,
          time: screen.querySelector("#mc-vlv-time")?.value || defTime,
          location: screen.querySelector("#mc-vlv-loc")?.value || "",
          note: screen.querySelector("#mc-vlv-note")?.value || "",
          discreet: Boolean(screen.querySelector("#mc-vlv-discreet")?.checked),
          ...paymentData(screen),
        });
        if (res && res.ok) {
          toast("Velvet randevun Ajanda, Rehber & MeirBank ile senkronize edildi!");
          velvetView.tab = "bookings"; velvetView.selectedId = "";
          await loadAllData(false);
        } else toast((res && res.error) || "Randevu oluşturulamadı.");
      });
    }
    screen.querySelectorAll(".mc-vlv-sms").forEach((b) => b.addEventListener("click", () => {
      activeSmsContact = b.dataset.name || "";
      openApp("sms");
    }));
    screen.querySelectorAll(".mc-vlv-st").forEach((b) => b.addEventListener("click", async () => {
      const res = await postJson("/__local_phone/velvet/status", {
        conv_id: selectedConvId, booking_id: b.dataset.id, status: b.dataset.st,
      });
      if (res && res.ok) { toast("Randevu güncellendi."); await loadAllData(false); }
      else toast((res && res.error) || "Güncellenemedi.");
    }));
  }

  function renderAfterDarkApp(screen) {
    const ph = phoneState || {};
    const ad = ph.afterdark || { venues: [], tiers: [], cities: [], reservations: [], currency: ph.bank?.currency || "₺" };
    const cur = ad.currency || ph.bank?.currency || "₺";
    const defDate = ph.story_date || v2State?.world?.date || "2026-12-29";
    const selected = afterDarkView.selectedId ? (ad.venues || []).find((v) => v.id === afterDarkView.selectedId) : null;

    let bodyHtml = "";
    if (selected && afterDarkView.tab === "venues") {
      const tier = (ad.tiers || []).find((t) => t.id === afterDarkView.tierId) || ad.tiers[0] || { id: "bar_table", label: "Kokteyl Bar Masası", mult: 1, per_guest: false };
      const guests = Math.max(1, Math.min(8, Number(afterDarkView.guests || 2)));
      const est = Math.round(selected.base_price * (tier.mult || 1) * (tier.per_guest ? guests : 1));
      bodyHtml = `
        <button type="button" class="mc-v2-btn secondary" id="mc-ad-back" style="margin-bottom:8px">← Mekânlara Dön</button>
        <div class="mc-v2-card">
          <h4>${esc(selected.emoji)} ${esc(selected.name)}</h4>
          <div class="mc-v2-muted" style="font-size:12px">${esc(selected.type)} · ${esc(selected.city)} (${esc(selected.district)}) · ★ ${esc(selected.rating)}</div>
          <div class="mc-vlv-tags" style="margin-top:6px"><span>Dress code: ${esc(selected.dress_code)}</span><span>${esc(selected.hours)}</span></div>
        </div>
        <div class="mc-v2-card">
          <h4>🍾 Rezervasyon</h4>
          <select class="mc-v2-select" id="mc-ad-tier">
            ${(ad.tiers || []).map((t) => `<option value="${esc(t.id)}"${t.id === tier.id ? " selected" : ""}>${esc(t.label)} — ${money(selected.base_price * t.mult * (t.per_guest ? guests : 1), cur)}</option>`).join("")}
          </select>
          <div style="display:flex;gap:6px">
            <input class="mc-v2-input" type="date" id="mc-ad-date" value="${esc(defDate)}" style="flex:1">
            <input class="mc-v2-input" type="time" id="mc-ad-time" value="22:30" style="width:100px">
          </div>
          <div style="display:flex;gap:6px">
            <input class="mc-v2-input" type="number" min="1" max="8" id="mc-ad-guests" value="${guests}" style="width:80px" title="Kişi sayısı">
            <input class="mc-v2-input" id="mc-ad-people" maxlength="60" placeholder="Kiminle? (opsiyonel)" style="flex:1">
          </div>
          ${paymentOptions(ph.bank || {})}
          <button type="button" class="mc-v2-btn good" id="mc-ad-book" style="width:100%;margin-top:6px">✨ Rezerve Et (${money(est, cur)})</button>
          <button type="button" class="mc-v2-btn secondary mc-ad-uber" data-dest="${esc(selected.name + ", " + selected.district)}" style="width:100%;margin-top:6px">🚗 Mekâna Uber Çağır</button>
        </div>`;
    } else if (afterDarkView.tab === "res") {
      const rList = ad.reservations || [];
      bodyHtml = `<div class="mc-v2-card"><h4>🌙 Rezervasyonlarım (${rList.length})</h4>` +
        (rList.length ? rList.map((r) => `
          <div class="mc-agenda-item${r.status !== "Rezerve Edildi" ? " is-done" : ""}">
            <div style="min-width:0;flex:1">
              <div style="font-size:11px;color:#818cf8;font-weight:700">${esc(r.status)} · ${esc(r.date)} ${esc(r.time)}</div>
              <div style="font-size:13px;font-weight:700">${esc(r.venue_name)} (${esc(r.city)})</div>
              <div class="mc-v2-muted" style="font-size:11px">${esc(r.tier_label)} · ${esc(r.guests)} kişi · ${money(r.price, r.currency || cur)}</div>
              <div style="display:flex;gap:6px;margin-top:6px;flex-wrap:wrap">
                <button type="button" class="mc-v2-btn secondary mc-ad-uber" data-dest="${esc(r.venue_name + ", " + r.district)}" style="padding:4px 8px;font-size:11px">🚗 Uber</button>
                ${r.status === "Rezerve Edildi" ? `<button type="button" class="mc-v2-btn danger mc-ad-cancel" data-id="${esc(r.id)}" style="padding:4px 8px;font-size:11px">✕ İptal</button>` : ""}
              </div>
            </div>
          </div>`).join("") : '<p class="mc-v2-muted">Aktif gece rezervasyonu yok.</p>') + `</div>`;
    } else {
      const vList = (ad.venues || []).filter((v) => afterDarkView.city === "all" || v.city === afterDarkView.city);
      bodyHtml = `
        <div class="mc-nl-pills">
          <select class="mc-v2-select" id="mc-ad-city" style="width:auto;min-height:30px;padding:3px 8px;font-size:12px;margin:0">
            <option value="all"${afterDarkView.city === "all" ? " selected" : ""}>Tüm Şehirler</option>
            ${(ad.cities || []).map((c) => `<option value="${esc(c)}"${afterDarkView.city === c ? " selected" : ""}>${esc(c)}</option>`).join("")}
          </select>
        </div>
        ${vList.map((v) => `
          <div class="mc-vlv-card">
            <div class="mc-vlv-avatar" style="background:linear-gradient(145deg,#4f46e5,#1e1b4b);font-size:20px">${esc(v.emoji)}</div>
            <div class="mc-vlv-meta">
              <div style="display:flex;justify-content:space-between;gap:6px"><strong>${esc(v.name)}</strong><span style="color:#a5b4fc;font-weight:700">${money(v.base_price, cur)}</span></div>
              <div class="mc-v2-muted">${esc(v.type)} · ${esc(v.city)} · ★ ${esc(v.rating)}</div>
              <div class="mc-vlv-tags"><span>${esc(v.dress_code)}</span><span>${esc(v.hours)}</span></div>
              <button type="button" class="mc-v2-btn mc-ad-pick" data-id="${esc(v.id)}" style="margin-top:6px;padding:5px 10px;font-size:11.5px;width:100%">Masa / VIP Loca Rezerve Et</button>
            </div>
          </div>`).join("")}`;
    }

    screen.innerHTML = appBarHtml("AfterDark · VIP") +
      `<div class="mc-v2-body">
        <div class="mc-nl-pills" style="margin-bottom:10px">
          <button type="button" class="mc-nl-pill is-ad${afterDarkView.tab === "venues" ? " active" : ""}" data-at="venues">Mekânlar</button>
          <button type="button" class="mc-nl-pill is-ad${afterDarkView.tab === "res" ? " active" : ""}" data-at="res">Rezervasyonlarım (${ad.active_count || 0})</button>
        </div>
        ${bodyHtml}
      </div>`;
    bindAppBar(screen);

    screen.querySelectorAll("[data-at]").forEach((b) => b.addEventListener("click", () => { afterDarkView.tab = b.dataset.at; afterDarkView.selectedId = ""; render(); }));
    const cityEl = screen.querySelector("#mc-ad-city");
    if (cityEl) cityEl.addEventListener("change", () => { afterDarkView.city = cityEl.value; render(); });
    screen.querySelectorAll(".mc-ad-pick").forEach((b) => b.addEventListener("click", () => { afterDarkView.selectedId = b.dataset.id; render(); }));
    const backBtn = screen.querySelector("#mc-ad-back");
    if (backBtn) backBtn.addEventListener("click", () => { afterDarkView.selectedId = ""; render(); });
    const tierEl = screen.querySelector("#mc-ad-tier");
    if (tierEl) tierEl.addEventListener("change", () => { afterDarkView.tierId = tierEl.value; render(); });
    const gEl = screen.querySelector("#mc-ad-guests");
    if (gEl) gEl.addEventListener("change", () => { afterDarkView.guests = Number(gEl.value || 2); render(); });
    screen.querySelectorAll(".mc-ad-uber").forEach((b) => b.addEventListener("click", () => {
      if (typeof uberRideView === "object" && uberRideView) {
        uberRideView.tab = "book";
        uberRideView.destination = b.dataset.dest || "";
        uberRideView.estimate = null;
      }
      openApp("uber");
    }));
    const bookBtn = screen.querySelector("#mc-ad-book");
    if (bookBtn && selected) {
      bookBtn.addEventListener("click", async () => {
        if (!selectedConvId) return toast("Önce bir sohbet seç.");
        const res = await postJson("/__local_phone/afterdark/book", {
          conv_id: selectedConvId,
          venue_id: selected.id,
          tier_id: screen.querySelector("#mc-ad-tier")?.value || afterDarkView.tierId,
          guests: Number(screen.querySelector("#mc-ad-guests")?.value || 2),
          date: screen.querySelector("#mc-ad-date")?.value || defDate,
          time: screen.querySelector("#mc-ad-time")?.value || "22:30",
          people: screen.querySelector("#mc-ad-people")?.value || "",
          ...paymentData(screen),
        });
        if (res && res.ok) {
          toast("AfterDark rezervasyonu Ajanda & MeirBank ile senkronize edildi!");
          afterDarkView.tab = "res"; afterDarkView.selectedId = "";
          await loadAllData(false);
        } else toast((res && res.error) || "Rezervasyon yapılamadı.");
      });
    }
    screen.querySelectorAll(".mc-ad-cancel").forEach((b) => b.addEventListener("click", async () => {
      const res = await postJson("/__local_phone/afterdark/cancel", { conv_id: selectedConvId, reservation_id: b.dataset.id });
      if (res && res.ok) { toast("Rezervasyon iptal edildi."); await loadAllData(false); }
      else toast((res && res.error) || "İptal edilemedi.");
    }));
  }

  function renderVaultApp(screen) {
    const ph = phoneState || {};
    const vInfo = ph.vault || { has_pin: false, count: 0, categories: ["Sır / Özel Not", "Alibi / Mazeret", "Gizli Harcama", "Günlük / Anı"] };
    if (vaultView.convId !== selectedConvId) {
      vaultView.unlocked = false; vaultView.pin = ""; vaultView.items = []; vaultView.convId = selectedConvId;
    }
    const isOpenVault = !vInfo.has_pin || vaultView.unlocked;

    let bodyHtml = "";
    if (!isOpenVault) {
      bodyHtml = `<div class="mc-v2-card" style="text-align:center">
        <div style="font-size:32px;margin-bottom:6px">🔒</div>
        <h4>Gizli Kasa Kilitli</h4>
        <p class="mc-v2-muted" style="font-size:12px">${vInfo.count} gizli kayıt var. Hiçbir NPC'ye otomatik sızmaz.</p>
        <input class="mc-v2-input" type="password" inputmode="numeric" maxlength="4" id="mc-vlt-pin" placeholder="4 haneli PIN" style="text-align:center;letter-spacing:6px;font-size:18px">
        <button type="button" class="mc-v2-btn good" id="mc-vlt-unlock" style="width:100%">Kilidi Aç</button>
        <button type="button" class="mc-v2-btn secondary" id="mc-vlt-reset" style="width:100%;margin-top:8px;font-size:11px">PIN'i Sıfırla</button>
      </div>`;
    } else {
      bodyHtml = `
        <div class="mc-v2-card">
          <h4>➕ Gizli Kayıt Ekle</h4>
          <small class="mc-v2-muted">Kasa notları NPC'lerden %100 gizlidir; istersen sadece senin görebileceğin özel hafızaya ekleyebilirsin.</small>
          <select class="mc-v2-select" id="mc-vlt-cat">${(vInfo.categories || []).map((c) => `<option value="${esc(c)}"${c === vaultView.category ? " selected" : ""}>${esc(c)}</option>`).join("")}</select>
          <input class="mc-v2-input" id="mc-vlt-title" maxlength="80" placeholder="Başlık (ör. Otel faturası / Mazeret)">
          <textarea class="mc-v2-textarea" id="mc-vlt-text" rows="3" maxlength="1000" placeholder="Özel not, sır veya alibi..."></textarea>
          <label class="mc-v2-row" style="font-size:12px"><span>Özel hafızama ekle (yalnızca ben bilirim)</span><input type="checkbox" id="mc-vlt-mem"></label>
          <button type="button" class="mc-v2-btn good" id="mc-vlt-save" style="width:100%">Kasaya Kaydet</button>
        </div>
        <div class="mc-v2-card">
          <h4>🗂️ Kayıtlar (${(vaultView.items || []).length || vInfo.count})</h4>
          ${(vaultView.items || []).length ? vaultView.items.map((it) => `
            <div class="mc-agenda-item">
              <div style="min-width:0;flex:1">
                <div style="font-size:11px;color:#94a3b8;font-weight:700">${esc(it.category)} ${it.story_date ? "· " + esc(it.story_date) : ""}</div>
                <div style="font-size:13px;font-weight:700">${esc(it.title)}</div>
                <div style="font-size:12px;color:#cbd5e1;white-space:pre-wrap;margin-top:2px">${esc(it.text)}</div>
              </div>
              <button type="button" class="mc-v2-btn danger mc-vlt-del" data-id="${esc(it.id)}" style="padding:4px 7px;font-size:11px">✕</button>
            </div>`).join("") : (vInfo.count ? '<button type="button" class="mc-v2-btn secondary" id="mc-vlt-load" style="width:100%">Kayıtları Göster</button>' : '<p class="mc-v2-muted">Kasa boş.</p>')}
        </div>
        <div class="mc-v2-card">
          <h4>🛡️ Kasa Güvenliği</h4>
          <div style="display:flex;gap:6px">
            <input class="mc-v2-input" type="password" inputmode="numeric" maxlength="4" id="mc-vlt-newpin" placeholder="Yeni 4 haneli PIN" style="flex:1;margin:0">
            <button type="button" class="mc-v2-btn secondary" id="mc-vlt-setpin">${vInfo.has_pin ? "PIN Değiştir" : "PIN Koy"}</button>
          </div>
          ${vInfo.has_pin ? `<button type="button" class="mc-v2-btn secondary" id="mc-vlt-lock" style="width:100%;margin-top:8px">🔒 Şimdi Kilitle</button>` : ""}
        </div>`;
    }

    screen.innerHTML = appBarHtml("Gizli Kasa") + `<div class="mc-v2-body">${bodyHtml}</div>`;
    bindAppBar(screen);

    const ulBtn = screen.querySelector("#mc-vlt-unlock");
    if (ulBtn) ulBtn.addEventListener("click", async () => {
      const pin = (screen.querySelector("#mc-vlt-pin")?.value || "").trim();
      const res = await postJson("/__local_phone/vault/unlock", { conv_id: selectedConvId, pin });
      if (res && res.ok) { vaultView.unlocked = true; vaultView.pin = pin; vaultView.items = res.items || []; render(); }
      else toast((res && res.error) || "Hatalı PIN.");
    });
    const rstBtn = screen.querySelector("#mc-vlt-reset");
    if (rstBtn) rstBtn.addEventListener("click", async () => {
      if (!window.confirm("Kasa PIN'i sıfırlansın mı?")) return;
      const res = await postJson("/__local_phone/vault/reset", { conv_id: selectedConvId });
      if (res && res.ok) { vaultView.pin = ""; vaultView.unlocked = true; await loadAllData(false); }
    });
    const ldBtn = screen.querySelector("#mc-vlt-load");
    if (ldBtn) ldBtn.addEventListener("click", async () => {
      const res = await postJson("/__local_phone/vault/unlock", { conv_id: selectedConvId, pin: vaultView.pin });
      if (res && res.ok) { vaultView.items = res.items || []; render(); }
    });
    const svBtn = screen.querySelector("#mc-vlt-save");
    if (svBtn) svBtn.addEventListener("click", async () => {
      const res = await postJson("/__local_phone/vault/add", {
        conv_id: selectedConvId, pin: vaultView.pin,
        category: screen.querySelector("#mc-vlt-cat")?.value,
        title: screen.querySelector("#mc-vlt-title")?.value,
        text: screen.querySelector("#mc-vlt-text")?.value,
        story_date: ph.story_date || "",
        pin_to_memory: Boolean(screen.querySelector("#mc-vlt-mem")?.checked),
      });
      if (res && res.ok) { vaultView.items = res.items || []; toast("Kasaya kaydedildi."); await loadAllData(false); }
      else toast((res && res.error) || "Kaydedilemedi.");
    });
    screen.querySelectorAll(".mc-vlt-del").forEach((b) => b.addEventListener("click", async () => {
      const res = await postJson("/__local_phone/vault/delete", { conv_id: selectedConvId, pin: vaultView.pin, id: b.dataset.id });
      if (res && res.ok) { vaultView.items = res.items || []; await loadAllData(false); }
    }));
    const spBtn = screen.querySelector("#mc-vlt-setpin");
    if (spBtn) spBtn.addEventListener("click", async () => {
      const np = (screen.querySelector("#mc-vlt-newpin")?.value || "").trim();
      const res = await postJson("/__local_phone/vault/pin", { conv_id: selectedConvId, pin: np, old_pin: vaultView.pin });
      if (res && res.ok) { vaultView.pin = np; vaultView.unlocked = true; toast("Kasa PIN'i güncellendi."); await loadAllData(false); }
      else toast((res && res.error) || "PIN güncellenemedi.");
    });
    const lkBtn = screen.querySelector("#mc-vlt-lock");
    if (lkBtn) lkBtn.addEventListener("click", () => { vaultView.unlocked = false; vaultView.pin = ""; vaultView.items = []; render(); });
  }

  function renderAgendaApp(screen) {
    const ph = phoneState || {};
    const items = Array.isArray(ph.agenda) ? ph.agenda : [];
    const defDate = ph.story_date || v2State?.world?.date || "2026-12-29";
    const defTime = ph.story_time || v2State?.world?.time || "19:30";
    const badgeMap = { flight: "✈️ Uçuş", card: "💳 Kart", plan: "📅 Plan" };
    const rowsHtml = items.length
      ? items.map((it) => {
          const canEdit = it.source === "plan";
          return `<div class="mc-agenda-item${it.done ? " is-done" : ""}${it.due ? " is-due" : ""}">
            <div style="min-width:0;flex:1">
              <div style="font-size:11px;color:#fb923c;font-weight:700">${esc(badgeMap[it.source] || "📅 Plan")} · ${esc((it.date || "") + (it.time ? " " + it.time : ""))}</div>
              <div style="font-size:13px;font-weight:600;margin-top:2px;overflow-wrap:anywhere">${esc(it.title || "")}</div>
              ${it.people ? `<div class="mc-v2-muted" style="font-size:11px">Kişiler: ${esc(it.people)}</div>` : ""}
              ${it.note ? `<div class="mc-v2-muted" style="font-size:11px">${esc(it.note)}</div>` : ""}
            </div>
            ${canEdit ? `<div style="display:flex;gap:4px;flex-shrink:0">
              <button type="button" class="mc-v2-btn secondary mc-ag-tog" data-id="${esc(it.id)}" style="padding:4px 7px;font-size:11px">${it.done ? "↩" : "✓"}</button>
              <button type="button" class="mc-v2-btn danger mc-ag-del" data-id="${esc(it.id)}" style="padding:4px 7px;font-size:11px">✕</button>
            </div>` : ""}
          </div>`;
        }).join("")
      : '<p class="mc-v2-muted">Yaklaşan plan, uçuş veya kredi kartı vadesi yok.</p>';

    screen.innerHTML = appBarHtml("Ajanda") +
      `<div class="mc-v2-body">
        <div class="mc-v2-card">
          <h4>➕ Yeni Plan / Söz Ekle</h4>
          <input class="mc-v2-input" id="mc-ag-title" maxlength="80" placeholder="Ör. Valeria ile akşam yemeği">
          <div style="display:flex;gap:6px">
            <input class="mc-v2-input" type="date" id="mc-ag-date" value="${esc(defDate)}" style="flex:1">
            <input class="mc-v2-input" type="time" id="mc-ag-time" value="${esc(defTime)}" style="width:110px">
          </div>
          <input class="mc-v2-input" id="mc-ag-people" maxlength="60" placeholder="Kişiler (opsiyonel)">
          <button type="button" class="mc-v2-btn good" id="mc-ag-add" style="width:100%">Kaydet</button>
        </div>
        <div class="mc-v2-card">
          <h4>📅 Takvim & Vadeler (${items.length})</h4>
          ${rowsHtml}
        </div>
      </div>`;
    bindAppBar(screen);

    const addBtn = screen.querySelector("#mc-ag-add");
    if (addBtn) {
      addBtn.addEventListener("click", async () => {
        if (!selectedConvId) return;
        const title = (screen.querySelector("#mc-ag-title")?.value || "").trim();
        const date = (screen.querySelector("#mc-ag-date")?.value || "").trim();
        const time = (screen.querySelector("#mc-ag-time")?.value || "").trim();
        const people = (screen.querySelector("#mc-ag-people")?.value || "").trim();
        const res = await postJson("/__local_phone/agenda/add", { conv_id: selectedConvId, title, date, time, people });
        if (res && res.ok) { toast("Ajandaya eklendi!"); await loadAllData(false); }
        else toast((res && res.error) || "Eklenemedi.");
      });
    }
    screen.querySelectorAll(".mc-ag-tog").forEach((b) => {
      b.addEventListener("click", async () => {
        const res = await postJson("/__local_phone/agenda/toggle", { conv_id: selectedConvId, id: b.getAttribute("data-id") });
        if (res && res.ok) await loadAllData(false);
        else toast((res && res.error) || "Güncellenemedi.");
      });
    });
    screen.querySelectorAll(".mc-ag-del").forEach((b) => {
      b.addEventListener("click", async () => {
        const res = await postJson("/__local_phone/agenda/delete", { conv_id: selectedConvId, id: b.getAttribute("data-id") });
        if (res && res.ok) await loadAllData(false);
        else toast((res && res.error) || "Silinemedi.");
      });
    });
  }

  /* ==================== MASTER RENDER ==================== */
  function render() {
    if (!isOpen) return;
    const dr = document.getElementById("mc-v2-phone-drawer");
    if (!dr) return;
    const w = (v2State && v2State.world) || {};
    const clk = (v2State && v2State.rulebook_clock) || {};
    const tStr = (phoneState && phoneState.story_time) || (clk.at ? String(clk.at).slice(11, 16) : (w.time || "19:30"));
    dr.querySelector("#mc-v2-clock-lbl").textContent = tStr;

    const appTitles = { velvet: "Velvet", afterdark: "AfterDark", vault: "Kasa", onlyfans: "OnlyFans", dating: "Tinder", ubereats: "Uber Eats", uber: "Uber", hotsecret: "HotSecret", home: "iPhone", assets: "Rota", wallpaper: "Duvar Kâğıdı", call: "Telefon", sms: "Mesajlar", bank: "MeirBank", air: "MeirAir", chrome: "Safari", world: "Dünya", psych: "İlişkiler", notes: "Notlar", agenda: "Ajanda", settings: "Ayarlar" };
    const hasLiveCall = Boolean(phoneState && phoneState.calls && phoneState.calls.active);
    const islandEl = dr.querySelector("#mc-ios-island");
    if (islandEl) islandEl.classList.toggle("is-on-call", hasLiveCall);
    dr.querySelector("#mc-ios-island-lbl").textContent = hasLiveCall ? "📞 Görüşmede" :
      (stores[activeApp] && shopTab === "inventory" ? "Envanter" : stores[activeApp]?.[0] || appTitles[activeApp] || "MeirOS");

    const screen = dr.querySelector("#mc-ios-screen");
    dr.classList.toggle("mc-on-home", activeApp === "home");
    screen.classList.toggle("is-home", activeApp === "home");
    if (activeApp === "home") renderHomeScreen(screen);
    else if (activeApp === "assets") renderAssets(screen);
    else if (activeApp === "wallpaper") renderWallpaper(screen);
    else if (activeApp === "call") renderCallApp(screen);
    else if (activeApp === "onlyfans") renderOnlyFans(screen);
    else if (activeApp === "dating") renderDating(screen);
    else if (activeApp === "ubereats") renderUberEats(screen);
    else if (activeApp === "uber") renderUberRide(screen);
    else if (activeApp === "hotsecret") renderHotSecret(screen);
    else if (activeApp === "velvet") renderVelvetApp(screen);
    else if (activeApp === "afterdark") renderAfterDarkApp(screen);
    else if (activeApp === "vault") renderVaultApp(screen);
    else if (activeApp === "sms") renderSmsApp(screen);
    else if (activeApp === "bank") renderBankApp(screen);
    else if (stores[activeApp]) renderShopApp(screen);
    else if (activeApp === "air") renderAir(screen);
    else if (activeApp === "chrome") renderChromeApp(screen);
    else if (activeApp === "world") renderWorldApp(screen);
    else if (activeApp === "psych") renderPsychApp(screen);
    else if (activeApp === "notes") renderNotesApp(screen);
    else if (activeApp === "agenda") renderAgendaApp(screen);
    else renderSettingsApp(screen);
  }

  /* ==================== MOUNTING & AUTO-OPEN IN STORY ==================== */
  function dismissMenus() {
    try { document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", code: "Escape", keyCode: 27, bubbles: true })); } catch (e) {}
  }

  function mountChatMenuItem() {
    const genItem = document.querySelector('[data-testid="chat-gen-settings-menu-item"]');
    if (!genItem || !genItem.isConnected || !genItem.parentElement) return;
    const oldPhone = document.getElementById("mc-v2-chat-menu-item");
    if (!oldPhone || !oldPhone.isConnected || oldPhone.parentElement !== genItem.parentElement) {
      if (oldPhone) oldPhone.remove();
      const item = document.createElement("button");
      item.id = "mc-v2-chat-menu-item";
      item.type = "button";
      item.setAttribute("role", "menuitem");
      item.innerHTML = '<span>📱</span><span>Meirchat iPhone</span>';
      item.addEventListener("click", (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
        dismissMenus();
        setTimeout(() => { userClosedInSession = false; openDrawer(); }, 20);
      });
      genItem.parentElement.insertBefore(item, genItem);
    }
  }

  function findChatActionRow(moreBtn) {
    let node = moreBtn;
    let parent = moreBtn.parentElement;
    for (let depth = 0; depth < 5 && parent; depth++) {
      try {
        const cs = window.getComputedStyle(parent);
        if (cs && cs.display && cs.display.indexOf("flex") !== -1 && cs.flexDirection === "row") {
          return { row: parent, beforeNode: node };
        }
      } catch (e) {}
      node = parent;
      parent = parent.parentElement;
    }
    return { row: moreBtn.parentElement, beforeNode: moreBtn };
  }

  function mountPhoneTriggers() {
    const curLoc = window.location.pathname + window.location.search;
    if (curLoc !== lastPathSnapshot) {
      lastPathSnapshot = curLoc;
      activeSmsContact = "";
      chromeReaderPage = null;
      if (!isChatRoute() && isOpen) {
        closeDrawer(false);
      } else if (isChatRoute()) {
        if (isOpen) {
          loadAllData(true);
        } else if (window.innerWidth >= 1180 && !userClosedInSession) {
          // Auto-open iPhone gracefully beside the story on wide desktop screens!
          openDrawer("home");
        }
      }
    }

    mountChatMenuItem();

    const moreBtn = document.querySelector('[data-testid="ChatTopMenu-MoreButton"]');
    const lmsPill = document.getElementById("mc-lms-header-pill");
    const existingPill = document.getElementById("mc-v2-phone-pill");
    const existingChatBtn = document.getElementById("mc-v2-chat-phone-btn");

    if (moreBtn && moreBtn.isConnected && moreBtn.parentElement) {
      if (existingPill && existingPill.classList.contains("mc-v2-floating")) existingPill.remove();
      const target = findChatActionRow(moreBtn);
      if (!existingChatBtn || !existingChatBtn.isConnected || existingChatBtn.parentElement !== target.row) {
        if (existingChatBtn) existingChatBtn.remove();
        const cbtn = document.createElement("button");
        cbtn.id = "mc-v2-chat-phone-btn";
        cbtn.type = "button";
        cbtn.title = "Meirchat iPhone · Mesajlar, Banka, Mağazalar, MeirAir";
        cbtn.setAttribute("aria-label", "Meirchat iPhone");
        cbtn.innerHTML = '<span>📱</span><span class="mc-v2-chat-lbl">iPhone</span>';
        cbtn.addEventListener("click", (ev) => {
          ev.preventDefault();
          ev.stopPropagation();
          toggleDrawer();
        });
        target.row.insertBefore(cbtn, target.beforeNode);
      }
      // First load directly on a chat URL on wide desktop -> auto-open iPhone cleanly!
      if (!isOpen && !userClosedInSession && window.innerWidth >= 1180) {
        openDrawer("home");
      }
      return;
    }

    if (existingChatBtn && !existingChatBtn.isConnected) existingChatBtn.remove();

    let pill = existingPill;
    if (!pill) {
      pill = document.createElement("button");
      pill.id = "mc-v2-phone-pill";
      pill.type = "button";
      pill.title = "Meirchat iPhone";
      pill.innerHTML = "<span>📱</span><span>iPhone</span>";
      pill.addEventListener("click", (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
        toggleDrawer();
      });
    }

    if (lmsPill && lmsPill.isConnected && lmsPill.parentElement) {
      if (pill.parentElement !== lmsPill.parentElement) {
        pill.classList.remove("mc-v2-floating");
        lmsPill.parentElement.insertBefore(pill, lmsPill);
      }
      return;
    }

    if (!pill.isConnected) {
      pill.classList.add("mc-v2-floating");
      document.body.appendChild(pill);
    }
  }

  function scheduleMount() {
    if (mountScheduled) return;
    mountScheduled = true;
    requestAnimationFrame(() => {
      mountScheduled = false;
      mountPhoneTriggers();
    });
  }

  function boot() {
    installFetchSyncObserver();
    document.addEventListener("visibilitychange", () => { if (!document.hidden) scheduleFlights(); });
    mountPhoneTriggers();
    setInterval(() => {
      mountPhoneTriggers();
      checkActiveSwipeOrHudChanged();
      if (flightRoute !== location.href) {
        flightRoute = location.href;
        scheduleFlights();
      }
    }, 1500);
    window.addEventListener("popstate", () => {
      if (isOpen && window.innerWidth < 1180) closeDrawer(false);
      scheduleMount();
    });
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape" && isOpen && !document.querySelector(".mc-photo-viewer[open]")) closeDrawer(true);
    });
    if (typeof MutationObserver === "function" && document.documentElement) {
      const mo = new MutationObserver(() => {
        mountChatMenuItem();
        scheduleMount();
      });
      mo.observe(document.documentElement, { childList: true, subtree: true });
    }
    window.__MEIRCHAT_V2_PHONE = { open: openDrawer, close: () => closeDrawer(true), toggle: toggleDrawer, openApp };
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
