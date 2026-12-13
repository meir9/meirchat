/* Meirchat 2.0 — In-Game Virtual Phone Drawer, Psychology Inspector, Local API & Trash Manager */
(function () {
  "use strict";
  if (window.__MEIRCHAT_V2_PHONE_LOADED) return;
  window.__MEIRCHAT_V2_PHONE_LOADED = true;

  const AXIS_LABELS = {
    trust: ["Güven", "#10b981"],
    love: ["Sevgi", "#ec4899"],
    attraction: ["Çekim", "#f43f5e"],
    loyalty: ["Sadakat", "#3b82f6"],
    jealousy: ["Kıskançlık", "#f59e0b"],
    anger: ["Öfke", "#ef4444"],
    hurt: ["Kırgınlık", "#fb7185"],
    longing: ["Özlem", "#a855f7"],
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

  let state = null;
  let trashItems = [];
  let localApiStatus = null;
  let activeTab = "world";
  let selectedConvId = "";
  let isOpen = false;
  let lastPathSnapshot = window.location.pathname + window.location.search;
  let mountScheduled = false;

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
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
      // Also check chatbot profile link inside the active chat header if URL lacks ID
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
    toast("Mesaj sohbet kutusuna aktarıldı — göndermek için Enter'a bas!");
    return true;
  }

  async function loadAllData(forceFromUrl) {
    try {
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
      const q = params.toString() ? ("?" + params.toString()) : "";
      const [v2, tr, cl] = await Promise.all([
        apiJson("/__local_lms/v2/state" + q),
        apiJson("/__local_lms/trash"),
        apiJson("/__local_custom_local/status"),
      ]);
      state = v2;
      if (v2 && v2.conversation_id) selectedConvId = v2.conversation_id;
      trashItems = (tr && tr.items) ? tr.items : [];
      localApiStatus = cl;
      render();
    } catch (e) {
      toast("Veri yüklenemedi: " + e.message);
    }
  }

  function ensureDom() {
    if (!document.getElementById("mc-v2-phone-backdrop")) {
      const bd = document.createElement("div");
      bd.id = "mc-v2-phone-backdrop";
      bd.addEventListener("click", closeDrawer);
      document.body.appendChild(bd);
    }
    if (!document.getElementById("mc-v2-phone-drawer")) {
      const dr = document.createElement("aside");
      dr.id = "mc-v2-phone-drawer";
      dr.setAttribute("role", "dialog");
      dr.setAttribute("aria-label", "Meirchat 2.0 Sanal Telefon");
      dr.innerHTML = [
        '<div class="mc-v2-notch-bar">',
        '  <span id="mc-v2-clock-lbl">19:30</span>',
        '  <span class="mc-v2-notch-pill">📱 Meirchat 2.0</span>',
        '  <button type="button" class="mc-v2-close-btn" id="mc-v2-close" title="Kapat" aria-label="Telefonu Kapat">✕ Kapat</button>',
        '</div>',
        '<div class="mc-v2-conv-bar">',
        '  <select id="mc-v2-conv-sel" aria-label="Sohbet seç"></select>',
        '  <button type="button" class="mc-v2-icon-btn" id="mc-v2-refresh" title="Yenile">🔄</button>',
        '  <button type="button" class="mc-v2-icon-btn" id="mc-v2-export-chat" title="Bu Sohbeti Taşınabilir Dosya Olarak İndir">📥</button>',
        '</div>',
        '<div class="mc-v2-tabs" id="mc-v2-tabs">',
        '  <button type="button" class="mc-v2-tab active" data-tab="world"><span class="ico">🌍</span>Dünya</button>',
        '  <button type="button" class="mc-v2-tab" data-tab="psych"><span class="ico">🧠</span>Psikoloji</button>',
        '  <button type="button" class="mc-v2-tab" data-tab="bank"><span class="ico">🏦</span>Banka/RB</button>',
        '  <button type="button" class="mc-v2-tab" data-tab="phone"><span class="ico">💬</span>Telefon</button>',
        '  <button type="button" class="mc-v2-tab" data-tab="journal"><span class="ico">📓</span>Hafıza</button>',
        '  <button type="button" class="mc-v2-tab" data-tab="system"><span class="ico">⚡</span>Sistem</button>',
        '</div>',
        '<div class="mc-v2-body" id="mc-v2-body"></div>',
      ].join("");
      document.body.appendChild(dr);

      dr.querySelector("#mc-v2-close").addEventListener("click", (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
        closeDrawer();
      });
      dr.querySelector("#mc-v2-refresh").addEventListener("click", () => loadAllData(false));
      dr.querySelector("#mc-v2-conv-sel").addEventListener("change", (ev) => {
        selectedConvId = ev.target.value;
        loadAllData(false);
      });
      dr.querySelector("#mc-v2-export-chat").addEventListener("click", async () => {
        if (!selectedConvId) { toast("Aktif sohbet seçili değil."); return; }
        try {
          const reply = await fetch("/__local_lms/backup/chat?id=" + encodeURIComponent(selectedConvId));
          if (!reply.ok) {
            const err = await reply.json().catch(() => ({}));
            throw new Error(err.error || "Sohbet indirilemedi.");
          }
          const url = URL.createObjectURL(await reply.blob());
          const a = document.createElement("a");
          a.href = url;
          a.download = "Meirchat-sohbet-" + selectedConvId.slice(-8) + ".json";
          document.body.appendChild(a);
          a.click();
          document.body.removeChild(a);
          setTimeout(() => URL.revokeObjectURL(url), 60000);
          toast("Taşınabilir sohbet dosyası indirildi!");
        } catch (e) {
          toast(e.message || "Sohbet indirilemedi.");
        }
      });
      dr.querySelectorAll(".mc-v2-tab").forEach((btn) => {
        btn.addEventListener("click", () => {
          activeTab = btn.getAttribute("data-tab") || "world";
          dr.querySelectorAll(".mc-v2-tab").forEach((b) => b.classList.toggle("active", b === btn));
          render();
        });
      });
    }
  }

  function dismissMenus() {
    try {
      document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", code: "Escape", keyCode: 27, bubbles: true }));
    } catch (e) {}
  }

  function mountChatMenuItem() {
    const genItem = document.querySelector('[data-testid="chat-gen-settings-menu-item"]');
    if (!genItem || !genItem.isConnected || !genItem.parentElement) return;
    if (!document.getElementById("mc-v2-chat-menu-item")) {
      const item = document.createElement("button");
      item.id = "mc-v2-chat-menu-item";
      item.type = "button";
      item.setAttribute("role", "menuitem");
      item.innerHTML = '<span>📱</span><span>Meirchat 2.0 Telefonu</span>';
      item.addEventListener("click", (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
        dismissMenus();
        setTimeout(() => openDrawer(), 20);
      });
      genItem.parentElement.insertBefore(item, genItem);
    }
    if (!document.getElementById("mc-v2-chat-studio-item")) {
      const stItem = document.createElement("button");
      stItem.id = "mc-v2-chat-studio-item";
      stItem.type = "button";
      stItem.setAttribute("role", "menuitem");
      stItem.style.cssText = "display:flex;align-items:center;gap:10px;width:100%;box-sizing:border-box;padding:9px 12px;border:none;border-radius:8px;background:transparent;color:#ffba90;font-size:13.5px;font-weight:600;text-align:left;cursor:pointer;font-family:inherit;";
      stItem.innerHTML = '<span>✨</span><span>Meirchat Stüdyo\'da Aç</span>';
      stItem.addEventListener("click", (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
        const ctx = detectChatContextFromUrl();
        const cid = ctx.convId || selectedConvId;
        window.location.href = cid ? ("/studio#" + encodeURIComponent(cid)) : "/studio";
      });
      genItem.parentElement.insertBefore(stItem, genItem);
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
      if (isOpen) closeDrawer();
    }

    mountChatMenuItem();

    const moreBtn = document.querySelector('[data-testid="ChatTopMenu-MoreButton"]');
    const lmsPill = document.getElementById("mc-lms-header-pill");
    const existingPill = document.getElementById("mc-v2-phone-pill");
    const existingChatBtn = document.getElementById("mc-v2-chat-phone-btn");

    // Case 1: Inside a Chat screen -> mount native button horizontally beside [✨] and [•••]
    if (moreBtn && moreBtn.isConnected && moreBtn.parentElement) {
      if (existingPill && existingPill.classList.contains("mc-v2-floating")) {
        existingPill.remove();
      }
      const target = findChatActionRow(moreBtn);
      if (!existingChatBtn || !existingChatBtn.isConnected || existingChatBtn.parentElement !== target.row) {
        if (existingChatBtn) existingChatBtn.remove();
        const cbtn = document.createElement("button");
        cbtn.id = "mc-v2-chat-phone-btn";
        cbtn.type = "button";
        cbtn.title = "Meirchat 2.0 Sanal Telefon (Dünya, Psikoloji, Banka, Hafıza)";
        cbtn.setAttribute("aria-label", "Meirchat 2.0 Sanal Telefon");
        cbtn.innerHTML = '<span>📱</span><span class="mc-v2-chat-lbl">2.0</span>';
        cbtn.addEventListener("click", (ev) => {
          ev.preventDefault();
          ev.stopPropagation();
          toggleDrawer();
        });
        target.row.insertBefore(cbtn, target.beforeNode);
      }
      return;
    }

    // Not in a chat -> remove any stale chat header button
    if (existingChatBtn && !existingChatBtn.isConnected) {
      existingChatBtn.remove();
    }

    // Case 2: Global Navbar (Home / Explore / Profile) -> mount pill right before #mc-lms-header-pill
    let pill = existingPill;
    if (!pill) {
      pill = document.createElement("button");
      pill.id = "mc-v2-phone-pill";
      pill.type = "button";
      pill.title = "Meirchat 2.0 Sanal Telefon, Psikoloji, Banka & Yerel API";
      pill.innerHTML = "<span>📱</span><span>2.0</span>";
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

    // Case 3: Fallback (neither Chat header nor Global navbar visible yet) -> safe-area floating pill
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

  function openDrawer(forcedTab) {
    ensureDom();
    if (forcedTab) {
      activeTab = forcedTab;
      const dr0 = document.getElementById("mc-v2-phone-drawer");
      if (dr0) {
        dr0.querySelectorAll(".mc-v2-tab").forEach((b) =>
          b.classList.toggle("active", b.getAttribute("data-tab") === activeTab)
        );
      }
    }
    isOpen = true;
    document.documentElement.classList.add("mc-v2-scroll-lock");
    document.body.classList.add("mc-v2-scroll-lock");
    document.getElementById("mc-v2-phone-backdrop").classList.add("open");
    document.getElementById("mc-v2-phone-drawer").classList.add("open");
    loadAllData(true);
  }

  function closeDrawer() {
    isOpen = false;
    document.documentElement.classList.remove("mc-v2-scroll-lock");
    document.body.classList.remove("mc-v2-scroll-lock");
    const bd = document.getElementById("mc-v2-phone-backdrop");
    const dr = document.getElementById("mc-v2-phone-drawer");
    if (bd) bd.classList.remove("open");
    if (dr) dr.classList.remove("open");
  }

  function toggleDrawer() {
    if (isOpen) closeDrawer(); else openDrawer();
  }

  function renderWorldTab(body) {
    const w = (state && state.world) || {};
    const clk = (state && state.rulebook_clock) || {};
    const tel = (state && state.telemetry) || {};
    const qScore = tel.quality && tel.quality.score != null ? tel.quality.score : null;
    const qCls = qScore == null ? "" : (qScore >= 85 ? "good" : (qScore >= 65 ? "warn" : "danger"));

    body.innerHTML = [
      '<div class="mc-v2-card">',
      '  <h4>🌍 Yaşayan Dünya Durumu <span class="mc-v2-badge">' + esc(w.season || "İlkbahar") + '</span></h4>',
      '  <div class="mc-v2-row"><span class="mc-v2-muted">Tarih & Gün</span><strong>' + esc((w.date || "—") + " · " + (w.weekday || "—")) + '</strong></div>',
      '  <div class="mc-v2-row"><span class="mc-v2-muted">Saat / Vakit</span><strong>' + esc((clk.at ? String(clk.at).slice(11, 16) : (w.time || "—")) + " (" + (w.time_of_day || "—") + ")") + '</strong></div>',
      '  <div class="mc-v2-row"><span class="mc-v2-muted">Hava Durumu</span><strong>' + esc(w.weather || "Açık") + '</strong></div>',
      '  <div class="mc-v2-row"><span class="mc-v2-muted">Aktif Konum</span><strong>' + esc(w.location || "Belirtilmedi") + '</strong></div>',
      '</div>',
      '<div class="mc-v2-card">',
      '  <h4>🗺️ Hızlı Dünya / Konum Güncelle</h4>',
      '  <input class="mc-v2-input" id="mc-v2-w-loc" placeholder="Konum (ör. Miami / Sahil Restoranı)" value="' + esc(w.location || "") + '">',
      '  <select class="mc-v2-select" id="mc-v2-w-weather">',
      ['Açık', 'Güneşli/Açık', 'Bulutlu', 'Yağmurlu', 'Rüzgarlı', 'Fırtınalı', 'Karlı'].map((opt) =>
        '<option value="' + esc(opt) + '"' + ((w.weather || 'Açık') === opt ? ' selected' : '') + '>' + esc(opt) + '</option>'
      ).join(""),
      '  </select>',
      '  <button type="button" class="mc-v2-btn" id="mc-v2-w-save">💾 Dünya Durumunu Kaydet</button>',
      '</div>',
      '<div class="mc-v2-card">',
      '  <h4>📊 Son Yanıt Özeti ' + (qScore != null ? '<span class="mc-v2-badge ' + qCls + '">Kalite ' + qScore + '/100</span>' : '') + '</h4>',
      '  <div class="mc-v2-row"><span class="mc-v2-muted">Model</span><span>' + esc(tel.model || "—") + '</span></div>',
      '  <div class="mc-v2-row"><span class="mc-v2-muted">Hız / Süre</span><span>' + esc((tel.tokens_per_sec || 0) + ' tok/s · ' + ((tel.latency_ms || 0) / 1000).toFixed(2) + ' sn') + '</span></div>',
      '  <div class="mc-v2-row"><span class="mc-v2-muted">Token (Girdi / Çıktı)</span><span>' + esc((tel.prompt_tokens || 0) + ' / ' + (tel.completion_tokens || 0)) + '</span></div>',
      '  <div class="mc-v2-row"><span class="mc-v2-muted">Gizlenen Sırlar (İzolasyon)</span><span class="mc-v2-badge good">' + esc(tel.withheld_secrets || 0) + '</span></div>',
      '</div>',
    ].join("");

    body.querySelector("#mc-v2-w-save").addEventListener("click", async () => {
      if (!selectedConvId) return;
      await apiJson("/__local_lms/v2/world/" + encodeURIComponent(selectedConvId), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          location: body.querySelector("#mc-v2-w-loc").value,
          weather: body.querySelector("#mc-v2-w-weather").value,
        }),
      });
      toast("Dünya durumu güncellendi!");
      loadAllData(false);
    });
  }

  function renderPsychTab(body) {
    const chars = (state && state.psych && state.psych.characters) || {};
    const names = Object.keys(chars);
    if (!names.length) {
      body.innerHTML = '<div class="mc-v2-card"><h4>🧠 Karakter Psikolojisi</h4><p class="mc-v2-muted">Bu sohbette yeni bir mesaj gönderdiğinde aktif NPC\'lerin 12 eksenli gizli psikoloji ve ilişki değerleri (Güven, Sevgi, Çekim, Öfke, Kırgınlık, Yorgunluk...) burada otomatik oluşur.</p></div>';
      return;
    }
    body.innerHTML = names.map((nm) => {
      const c = chars[nm] || {};
      const ax = c.axes || {};
      const bars = Object.keys(AXIS_LABELS).map((k) => {
        const val = ax[k] != null ? ax[k] : 0;
        const [lbl, col] = AXIS_LABELS[k];
        return '<div class="mc-v2-bar-wrap">' +
          '<div class="mc-v2-bar-head"><span>' + lbl + '</span><span>' + val + '/100</span></div>' +
          '<div class="mc-v2-bar-track"><div class="mc-v2-bar-fill" style="width:' + val + '%;background:' + col + '"></div></div>' +
          '</div>';
      }).join("");
      return '<div class="mc-v2-card">' +
        '<h4>👤 ' + esc(nm) + ' <span class="mc-v2-badge">' + esc(c.mood || "dengeli") + '</span></h4>' +
        bars +
        '<div class="mc-v2-btn-row" style="margin-top:8px">' +
        '  <button type="button" class="mc-v2-btn secondary mc-v2-psych-reset" data-npc="' + esc(nm) + '">↺ Varsayılana Sıfırla</button>' +
        '</div></div>';
    }).join("");

    body.querySelectorAll(".mc-v2-psych-reset").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const npc = btn.getAttribute("data-npc");
        await apiJson("/__local_lms/v2/psych/" + encodeURIComponent(selectedConvId), {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ name: npc, reset: true }),
        });
        toast(npc + " psikolojisi sıfırlandı.");
        loadAllData(false);
      });
    });
  }

  function renderBankTab(body) {
    const meters = (state && state.rulebook_meters) || [];
    const hist = (state && state.rb_history) || [];
    const meterHtml = meters.length
      ? meters.map((m) => {
          const st = m.state || {};
          const disp = st.text ? st.text : (st.selected ? st.selected : (st.value != null ? (st.value + (m.unit ? (" " + m.unit) : "")) : "—"));
          return '<div class="mc-v2-row"><span class="mc-v2-muted">' + esc(m.label) + '</span><strong>' + esc(disp) + '</strong></div>';
        }).join("")
      : '<p class="mc-v2-muted">Bu sohbete bağlı aktif Rulebook göstergesi yok.</p>';

    const histHtml = hist.length
      ? hist.slice().reverse().slice(0, 10).map((tx) => {
          const dt = new Date(tx.ts || Date.now()).toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
          const chs = (tx.changes || []).map((c) => esc(c.meter + ": " + (c.before != null ? c.before : "—") + " → " + c.after)).join(" · ");
          return '<div class="mc-v2-mem-item"><div class="mc-v2-muted">' + dt + ' · ' + esc(tx.reason || "tur") + '</div><div>' + chs + '</div></div>';
        }).join("")
      : '<p class="mc-v2-muted">Henüz kaydedilmiş Rulebook işlemi yok.</p>';

    body.innerHTML = [
      '<div class="mc-v2-card"><h4>🏦 Canlı Rulebook & Banka</h4>' + meterHtml + '</div>',
      '<div class="mc-v2-card">',
      '  <h4>📜 İşlem Geçmişi (' + hist.length + ') ' + (hist.length ? '<button type="button" class="mc-v2-btn secondary" id="mc-v2-rb-undo" style="padding:3px 8px;font-size:11px;min-height:28px">↩️ Geri Al</button>' : '') + '</h4>',
      histHtml,
      '</div>',
    ].join("");

    const undoBtn = body.querySelector("#mc-v2-rb-undo");
    if (undoBtn) {
      undoBtn.addEventListener("click", async () => {
        const res = await apiJson("/__local_lms/v2/rulebook/undo/" + encodeURIComponent(selectedConvId), { method: "POST" });
        if (res && res.ok) {
          toast("Son Rulebook değişikliği geri alındı!");
          loadAllData(false);
        } else {
          toast((res && res.error) || "Geri alınamadı.");
        }
      });
    }
  }

  function renderPhoneTab(body) {
    const chars = Object.keys((state && state.psych && state.psych.characters) || {});
    const defTarget = chars[0] || (state && state.character_name) || "Karakter";
    body.innerHTML = [
      '<div class="mc-v2-card">',
      '  <h4>💬 Oyun İçi SMS / Arama / Sosyal Paylaşım</h4>',
      '  <input class="mc-v2-input" id="mc-v2-sms-to" placeholder="Kime (ör. Valeria)" value="' + esc(defTarget) + '">',
      '  <select class="mc-v2-select" id="mc-v2-sms-kind">',
      '    <option value="sms">💬 SMS / WhatsApp Mesajı Gönder</option>',
      '    <option value="call">📞 Telefonla Ara</option>',
      '    <option value="social">📸 Instagram / Sosyal Medya Paylaşımı Yap</option>',
      '    <option value="bank">💸 Banka Havalesi Gönder</option>',
      '  </select>',
      '  <textarea class="mc-v2-textarea" id="mc-v2-sms-body" placeholder="Mesajını, konuşmanı veya paylaşımını yaz..."></textarea>',
      '  <button type="button" class="mc-v2-btn" id="mc-v2-sms-send">📲 Sohbete Aktar</button>',
      '</div>',
      '<div class="mc-v2-card">',
      '  <h4>📋 Hızlı Günlük Eylemler</h4>',
      '  <div class="mc-v2-btn-row">',
      '    <button type="button" class="mc-v2-btn secondary mc-v2-quick-act" data-act="*Telefonunu eline alıp saate ve yeni bildirimlere baktı.*">🔔 Bildirimlere Bak</button>',
      '    <button type="button" class="mc-v2-btn secondary mc-v2-quick-act" data-act="*Banka uygulamasını açıp güncel bakiyesini kontrol etti.*">🏦 Bakiye Kontrol</button>',
      '    <button type="button" class="mc-v2-btn secondary mc-v2-quick-act" data-act="*Haritalar uygulamasından trafik ve yol süresine baktı.*">🗺️ Harita/Trafik</button>',
      '  </div>',
      '</div>',
    ].join("");

    body.querySelector("#mc-v2-sms-send").addEventListener("click", () => {
      const to = (body.querySelector("#mc-v2-sms-to").value || defTarget).trim();
      const kind = body.querySelector("#mc-v2-sms-kind").value;
      const txt = (body.querySelector("#mc-v2-sms-body").value || "").trim();
      if (!txt) { toast("Önce içerik yaz."); return; }
      let formatted = "";
      if (kind === "sms") formatted = `*Telefonunu çıkarıp ${to}'ye mesaj gönderdi.* "${txt}"`;
      else if (kind === "call") formatted = `*Telefonundan ${to}'yi aradı, hat açılınca konuştu.* "${txt}"`;
      else if (kind === "social") formatted = `*Telefonundan sosyal medya hesabında yeni bir gönderi paylaştı.* "${txt}"`;
      else formatted = `*Banka uygulamasından ${to} adına işlem yaptı.* "${txt}"`;
      if (injectChatText(formatted)) closeDrawer();
    });
    body.querySelectorAll(".mc-v2-quick-act").forEach((b) => {
      b.addEventListener("click", () => {
        if (injectChatText(b.getAttribute("data-act"))) closeDrawer();
      });
    });
  }

  function renderJournalTab(body) {
    const mems = (state && state.memories) || [];
    const listHtml = mems.length
      ? mems.slice().reverse().map((m) => {
          const catLbl = CAT_TR[m.category] || "📌 Olay";
          const pin = m.is_pinned ? '<span class="mc-v2-badge good">📌 Sabit</span>' : '';
          const know = (m.known_by || m.owners || []).join(", ");
          return '<div class="mc-v2-mem-item">' +
            '<div class="mc-v2-mem-meta">' + pin + '<span class="mc-v2-badge">' + catLbl + '</span>' +
            (know ? '<span class="mc-v2-muted">Bilenler: ' + esc(know) + '</span>' : '') + '</div>' +
            '<div>' + esc(m.content) + '</div></div>';
        }).join("")
      : '<p class="mc-v2-muted">Bu sohbette kayıtlı hafıza yok.</p>';

    body.innerHTML = [
      '<div class="mc-v2-card">',
      '  <h4>📝 Hızlı Sabit Not / Söz Ekle</h4>',
      '  <textarea class="mc-v2-textarea" id="mc-v2-note-txt" placeholder="Örn: Cuma sabahı Valeria ile bahçede buluşup yedek anahtarı teslim edecek (Eric bilmiyor)."></textarea>',
      '  <button type="button" class="mc-v2-btn" id="mc-v2-note-add">📌 Sabit Hafıza Olarak Kaydet</button>',
      '</div>',
      '<div class="mc-v2-card"><h4>📓 Hafıza Günlüğü (' + mems.length + ')</h4>' + listHtml + '</div>',
    ].join("");

    body.querySelector("#mc-v2-note-add").addEventListener("click", async () => {
      const txt = (body.querySelector("#mc-v2-note-txt").value || "").trim();
      if (!txt || !selectedConvId) { toast("Not metni girin."); return; }
      await apiJson("/__local_api/v2/conversations/" + encodeURIComponent(selectedConvId) + "/memories", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content: txt, is_pinned: true }),
      });
      toast("Sabit hafıza kaydedildi!");
      loadAllData(false);
    });
  }

  function renderSystemTab(body) {
    const cl = localApiStatus || {};
    const st = cl.settings || {};
    const mods = cl.models || [];
    const ltrace = (state && state.lorebook_trace) || [];
    const trashHtml = trashItems.length
      ? trashItems.map((t) =>
          '<div class="mc-v2-row"><span><strong>' + esc(t.character_name) + '</strong> <span class="mc-v2-muted">(' + esc(t.message_count) + ' msj)</span></span>' +
          '<button type="button" class="mc-v2-btn secondary mc-v2-restore-btn" data-cid="' + esc(t.conversation_id) + '" style="padding:4px 8px;font-size:11px;min-height:30px">♻️ Geri Yükle</button></div>'
        ).join("")
      : '<p class="mc-v2-muted">Çöp kutusu boş.</p>';

    const loreHtml = ltrace.length
      ? ltrace.map((x) => '<span class="mc-v2-badge" style="margin:2px;display:inline-block">' + esc(x.name) + ' (' + esc(x.reason) + ')</span>').join("")
      : '<span class="mc-v2-muted">Son turda tetiklenen Lorebook kaydı yok.</span>';

    body.innerHTML = [
      '<div class="mc-v2-card">',
      '  <h4>🖥️ Doğrudan Yerel / Özel API <span class="mc-v2-badge ' + (cl.connected ? 'good' : 'warn') + '">' + (cl.connected ? 'Bağlı' : 'Hazır') + '</span></h4>',
      '  <div class="mc-v2-btn-row" style="margin-bottom:8px">',
      '    <button type="button" class="mc-v2-btn secondary mc-v2-preset" data-preset="lmstudio" data-url="http://127.0.0.1:1234/v1">LM Studio</button>',
      '    <button type="button" class="mc-v2-btn secondary mc-v2-preset" data-preset="ollama" data-url="http://127.0.0.1:11434/v1">Ollama</button>',
      '    <button type="button" class="mc-v2-btn secondary mc-v2-preset" data-preset="llamacpp" data-url="http://127.0.0.1:8080/v1">llama.cpp</button>',
      '  </div>',
      '  <input class="mc-v2-input" id="mc-v2-cl-url" placeholder="http://127.0.0.1:1234/v1" value="' + esc(cl.base_url || st.base_url || "") + '">',
      '  <input class="mc-v2-input" id="mc-v2-cl-model" placeholder="Model ID (boşsa ilk model seçilir)" value="' + esc(cl.selected_model || "") + '">',
      (mods.length ? '<div class="mc-v2-muted" style="margin-bottom:6px">Bulunan modeller: ' + esc(mods.slice(0, 5).map((m) => m.id).join(", ")) + '</div>' : ''),
      '  <label class="mc-v2-row" style="cursor:pointer;align-items:center"><span>🔒 Yerel Gizlilik Modu (Bulut API engelle)</span><input type="checkbox" id="mc-v2-cl-priv"' + (cl.local_privacy_mode ? ' checked' : '') + '></label>',
      '  <div class="mc-v2-btn-row" style="margin-top:8px">',
      '    <button type="button" class="mc-v2-btn" id="mc-v2-cl-save">🚀 Kaydet & Yerel API\'yi Aktifleştir</button>',
      '  </div>',
      '</div>',
      '<div class="mc-v2-card"><h4>📚 Son Tur Tetiklenen Lorebook (' + ltrace.length + ')</h4><div>' + loreHtml + '</div></div>',
      '<div class="mc-v2-card"><h4>🗑️ Sohbet Çöp Kutusu (' + trashItems.length + ')</h4>' + trashHtml + '</div>',
    ].join("");

    body.querySelectorAll(".mc-v2-preset").forEach((b) => {
      b.addEventListener("click", () => {
        body.querySelector("#mc-v2-cl-url").value = b.getAttribute("data-url");
      });
    });
    body.querySelector("#mc-v2-cl-save").addEventListener("click", async () => {
      const res = await apiJson("/__local_custom_local/settings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          base_url: body.querySelector("#mc-v2-cl-url").value,
          selected_model: body.querySelector("#mc-v2-cl-model").value,
          local_privacy_mode: body.querySelector("#mc-v2-cl-priv").checked,
          activate_provider: true,
        }),
      });
      toast(res && res.ok ? "Yerel/Özel API etkinleştirildi!" : "Bağlantı hatası.");
      loadAllData(false);
    });
    body.querySelectorAll(".mc-v2-restore-btn").forEach((b) => {
      b.addEventListener("click", async () => {
        const cid = b.getAttribute("data-cid");
        const res = await apiJson("/__local_lms/trash/restore", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ conversation_id: cid }),
        });
        if (res && res.ok) {
          toast("Sohbet tüm hafıza ve ayarlarıyla geri yüklendi!");
          selectedConvId = cid;
          loadAllData(false);
        }
      });
    });
  }

  function render() {
    if (!isOpen) return;
    const dr = document.getElementById("mc-v2-phone-drawer");
    if (!dr) return;
    const w = (state && state.world) || {};
    const clk = (state && state.rulebook_clock) || {};
    dr.querySelector("#mc-v2-clock-lbl").textContent = (clk.at ? String(clk.at).slice(11, 16) : (w.time || "—")) + (w.weekday ? (" · " + w.weekday.slice(0, 3)) : "");
    const sel = dr.querySelector("#mc-v2-conv-sel");
    const convs = (state && state.conversations) || [];
    sel.innerHTML = convs.length
      ? convs.map((c) => '<option value="' + esc(c.conversation_id) + '"' + (c.conversation_id === selectedConvId ? ' selected' : '') + '>' + esc(c.label) + ' (' + c.message_count + ')</option>').join("")
      : '<option value="">Aktif sohbet yok</option>';

    const body = dr.querySelector("#mc-v2-body");
    if (activeTab === "world") renderWorldTab(body);
    else if (activeTab === "psych") renderPsychTab(body);
    else if (activeTab === "bank") renderBankTab(body);
    else if (activeTab === "phone") renderPhoneTab(body);
    else if (activeTab === "journal") renderJournalTab(body);
    else renderSystemTab(body);
  }

  function boot() {
    mountPhoneTriggers();
    setInterval(mountPhoneTriggers, 1500);
    window.addEventListener("popstate", () => {
      if (isOpen) closeDrawer();
      scheduleMount();
    });
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape" && isOpen) closeDrawer();
    });
    if (typeof MutationObserver === "function" && document.body) {
      const mo = new MutationObserver(scheduleMount);
      mo.observe(document.body, { childList: true, subtree: true });
    }
    window.__MEIRCHAT_V2_PHONE = { open: openDrawer, close: closeDrawer, toggle: toggleDrawer };
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
