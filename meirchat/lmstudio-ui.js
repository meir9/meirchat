(function () {
  "use strict";

  var PROVIDERS = [
    {
      id: "aihorde",
      name: "AI Horde",
      short: "AI Horde",
      dot: "horde",
      btnClass: "horde-btn",
      activeBtnClass: "active-horde",
      bannerClass: "running-horde",
      cardClass: "horde-active-card",
      rowClass: "is-selected-horde",
      tagClass: "purple",
      statusKey: "horde",
      apiPrefix: "/__local_horde",
      defaultModel: "Qwen/Qwen3.8-27B",
      keyLabel: "AI Horde API Anahtar\u0131",
      keyPlaceholder: "AI Horde API anahtar\u0131...",
      searchPlaceholder: "AI Horde modellerinde ara (Qwen, Gemma, Skyfall, Stheno)...",
      hasFallback: true,
      fallbackLabel: "Hedef model bak\u0131mdaysa otomatik h\u0131zl\u0131 Qwen yede\u011fine ge\u00e7",
      hasOtherToggle: false
    },
    {
      id: "groq",
      name: "Console Groq",
      short: "Groq",
      dot: "groq",
      btnClass: "groq-btn",
      activeBtnClass: "active-groq",
      bannerClass: "running-groq",
      cardClass: "groq-active-card",
      rowClass: "is-selected-groq",
      tagClass: "orange",
      statusKey: "groq",
      apiPrefix: "/__local_groq",
      defaultModel: "qwen/qwen3.8-27b",
      keyLabel: "Groq API Anahtar\u0131 (console.groq.com)",
      keyPlaceholder: "gsk_...",
      searchPlaceholder: "Groq modellerinde ara (qwen, gpt-oss, llama, guard)...",
      hasFallback: false,
      hasOtherToggle: true,
      otherLabel: "Guard & Ses"
    },
    {
      id: "openrouter",
      name: "OpenRouter",
      short: "OpenRouter",
      dot: "openrouter",
      btnClass: "or-btn",
      activeBtnClass: "active-or",
      bannerClass: "running-or",
      cardClass: "or-active-card",
      rowClass: "is-selected-or",
      tagClass: "cyan",
      statusKey: "openrouter",
      apiPrefix: "/__local_openrouter",
      defaultModel: "nvidia/nemotron-3-ultra-550b-a55b:free",
      keyLabel: "OpenRouter API Anahtar\u0131 (openrouter.ai)",
      keyPlaceholder: "sk-or-v1-...",
      searchPlaceholder: "OpenRouter modellerinde ara (nemotron, gemma, claude, deepseek, qwen)...",
      hasFallback: true,
      fallbackLabel: "Se\u00e7ilen \u00fccretsiz model yo\u011funsa (429) otomatik yedek modele ge\u00e7",
      hasFreeFilter: false,
      hasOtherToggle: false
    },
    {
      id: "nvidia",
      name: "NVIDIA",
      short: "NVIDIA",
      dot: "nvidia",
      btnClass: "nvidia-btn",
      activeBtnClass: "active-nvidia",
      bannerClass: "running-nvidia",
      cardClass: "nvidia-active-card",
      rowClass: "is-selected-nvidia",
      tagClass: "nvidia",
      statusKey: "nvidia",
      apiPrefix: "/__local_nvidia",
      defaultModel: "nvidia/nemotron-3.5-super-vl-120b-a12b",
      keyLabel: "NVIDIA API Anahtar\u0131 (build.nvidia.com)",
      keyPlaceholder: "nvapi-...",
      searchPlaceholder: "NVIDIA \u00fccretsiz modellerinde ara (nemotron, mistral, kimi, minimax, step, laguna, inkling, ising, glm)...",
      hasFallback: true,
      fallbackLabel: "Model me\u015fgul veya yan\u0131ts\u0131zsa otomatik h\u0131zl\u0131 Nemotron yede\u011fine ge\u00e7",
      hasOtherToggle: false
    },
    {
      id: "oneai",
      name: "One AI",
      short: "One AI",
      dot: "oneai",
      btnClass: "oneai-btn",
      activeBtnClass: "active-oneai",
      bannerClass: "running-oneai",
      cardClass: "oneai-active-card",
      rowClass: "is-selected-oneai",
      tagClass: "oneai",
      statusKey: "oneai",
      apiPrefix: "/__local_oneai",
      defaultModel: "qwen4-35b-abliterated:free",
      keyLabel: "One AI API Anahtar\u0131 (oneaiapikey.com)",
      keyPlaceholder: "sk-...",
      searchPlaceholder: "One AI modellerinde ara (qwen4, uncensored, abliterated, nemotron, deepseek)...",
      hasFallback: true,
      fallbackLabel: "Model me\u015fgul veya yan\u0131ts\u0131zsa otomatik yedek \u00fccretsiz modele ge\u00e7",
      hasOtherToggle: true,
      otherLabel: "Ara\u00e7 & TTS"
    },
    {
      id: "colab",
      name: "Colab LLM",
      short: "Colab",
      dot: "colab",
      btnClass: "colab-btn",
      activeBtnClass: "active-colab",
      bannerClass: "running-colab",
      cardClass: "colab-active-card",
      rowClass: "is-selected-colab",
      tagClass: "colab",
      statusKey: "colab",
      apiPrefix: "/__local_colab",
      defaultModel: "",
      isTunnel: true,
      keyLabel: "G\u00fcvenlik \u015eifresi / API Anahtar\u0131 (Opsiyonel \u2014 Colab notebook\u0027ta belirlediysen)",
      keyPlaceholder: "Bo\u015f b\u0131rak\u0131labilir",
      searchPlaceholder: "Y\u00fckl\u00fc Colab / \u00d6zel modellerde ara...",
      hasFallback: false,
      hasOtherToggle: false
    }
  ];

  var PROVIDER_MAP = {};
  PROVIDERS.forEach(function (p) { PROVIDER_MAP[p.id] = p; });

  var state = {
    open: false,
    tab: "connection",
    status: null,
    searchByProv: {},
    showOtherByProv: {},
    favOnlyByProv: {},
    showKeyByProv: {},
    keyBoxOpen: {},
    testResultByProv: {},
    busy: false,
    toast: null,
    fetchedCatalogs: {},
    rulesOpen: false,
    advOpen: false,
    addingRule: false,
    editingRuleId: null
  };

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  async function api(path, method, body) {
    var opts = { method: method || "GET", headers: {} };
    if (body !== undefined) {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(body);
    }
    var r = await fetch(path, opts);
    var data = {};
    try { data = await r.json(); } catch (e) { data = {}; }
    if (!r.ok) {
      throw new Error((data && (data.error || data.message)) || ("HTTP " + r.status));
    }
    return data;
  }

  function lmsApi(sub, method, body) {
    return api("/__local_lms" + sub, method, body);
  }

  function provApi(provId, sub, method, body) {
    var cfg = PROVIDER_MAP[provId] || PROVIDER_MAP.openrouter;
    return api(cfg.apiPrefix + sub, method, body);
  }

  function showToast(msg, kind) {
    state.toast = { message: msg, kind: kind || "info" };
    renderDrawerBody();
  }

  function clearToast() {
    state.toast = null;
  }

  function fmtCtx(val) {
    var n = Number(val || 0);
    if (!n) return "";
    if (n >= 1000000) return Math.round(n / 1000000) + "M";
    if (n >= 1024) {
      return (n % 1024 === 0 ? Math.round(n / 1024) : Math.round(n / 1000)) + "K";
    }
    return String(n);
  }

  function getActiveProvCfg(st) {
    var pid = (st && st.active_provider) || "openrouter";
    return PROVIDER_MAP[pid] || PROVIDER_MAP.openrouter;
  }

  function getProvData(st, provId) {
    var cfg = PROVIDER_MAP[provId] || PROVIDER_MAP.openrouter;
    return (st && st[cfg.statusKey]) || {};
  }

  function getActiveModelIdentifier(st) {
    if (!st) return "";
    var cfg = getActiveProvCfg(st);
    var pd = getProvData(st, cfg.id);
    return pd.selected_model || (pd.settings && pd.settings.selected_model) || cfg.defaultModel;
  }

  function shortModelName(mid) {
    var s = String(mid || "");
    return s.indexOf("/") !== -1 ? s.split("/").slice(-1)[0] : s;
  }

  function getStatusSummary() {
    var st = state.status;
    if (!st) return { dot: "offline", text: "Ba\u011flant\u0131 & \u00dcretim", short: "..." };
    var cfg = getActiveProvCfg(st);
    var pd = getProvData(st, cfg.id);
    var sel = getActiveModelIdentifier(st);
    var hasCred = cfg.isTunnel
      ? Boolean(pd.settings && pd.settings.base_url)
      : Boolean(pd.settings && pd.settings.api_key);
    var dot = (pd.connected || hasCred) ? cfg.dot : "idle";
    var cleanSel = sel ? shortModelName(sel) : (cfg.isTunnel ? "URL gir" : "");
    return {
      dot: dot,
      text: cfg.short + (cleanSel ? (" \u00b7 " + cleanSel) : ""),
      short: cfg.short
    };
  }

  function syncLocalInferenceStorage(settings, modelKey) {
    try {
      if (modelKey) localStorage.setItem("inference_model", modelKey);
      if (settings) {
        if (settings.temperature != null) localStorage.setItem("inference_temperature", String(settings.temperature));
        if (settings.top_p != null) localStorage.setItem("inference_top-p", String(settings.top_p));
        if (settings.top_k != null) localStorage.setItem("inference_top-k", String(settings.top_k));
        if (settings.max_tokens != null) localStorage.setItem("inference_max_new_tokens", String(Math.max(64, Math.min(4096, Number(settings.max_tokens) || 700))));
      }
    } catch (e) {}
  }

  function updateIndicators() {
    var sum = getStatusSummary();
    var pill = document.getElementById("mc-lms-header-pill");
    if (pill) {
      var dot = pill.querySelector(".mc-lms-dot");
      var txt = pill.querySelector(".mc-lms-pill-text");
      if (dot) dot.className = "mc-lms-dot " + sum.dot;
      if (txt) txt.textContent = sum.text;
    }
    var sb = document.getElementById("mc-lms-sidebar-btn");
    if (sb) {
      var sdot = sb.querySelector(".mc-lms-dot");
      var slbl = sb.querySelector(".mc-lms-sb-state");
      if (sdot) sdot.className = "mc-lms-dot " + sum.dot;
      if (slbl) slbl.textContent = sum.short;
      var sbTitle = "Ba\u011flant\u0131 & \u00dcretim Ayarlar\u0131 (" + sum.text + ")";
      sb.title = sbTitle;
      sb.setAttribute("aria-label", sbTitle);
    }
    var subEl = document.getElementById("mc-lms-live-sub");
    if (subEl && state.status) {
      var cfg = getActiveProvCfg(state.status);
      var s = state.status.settings || {};
      subEl.textContent =
        cfg.short + " \u00b7 " + shortModelName(getActiveModelIdentifier(state.status)) +
        " \u00b7 " + (s.max_tokens || 650) + " tok \u00b7 Temp " + (s.temperature != null ? s.temperature : 0.78);
    }
  }

  function syncSidebarBtnCompact() {
    var btn = document.getElementById("mc-lms-sidebar-btn");
    if (!btn) return;
    var navArea = btn.closest("[data-testid=\"NavigationScrollArea\"]") || document.querySelector("[data-testid=\"NavigationScrollArea\"]");
    if (!navArea) return;
    var w = navArea.getBoundingClientRect().width;
    var isCompact = (w > 0 && w < 120) || (navArea.classList.contains("scrollbar-hide") && w > 0 && w < 150);
    btn.classList.toggle("mc-sb-compact", Boolean(isCompact));
  }

  function injectChromeButtons() {
    var navArea = document.querySelector("[data-testid=\"NavigationScrollArea\"]");
    if (navArea && !document.getElementById("mc-lms-sidebar-btn")) {
      var btn = document.createElement("button");
      btn.id = "mc-lms-sidebar-btn";
      btn.type = "button";
      btn.title = "Ba\u011flant\u0131 & \u00dcretim Ayarlar\u0131";
      btn.innerHTML =
        "<svg width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\">" +
        "<path d=\"M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z\"/>" +
        "<circle cx=\"12\" cy=\"12\" r=\"3\"/></svg>" +
        "<span class=\"mc-lms-sb-label\">Ba\u011flant\u0131 &amp; \u00dcretim</span>" +
        "<span class=\"mc-lms-sb-meta\"><span class=\"mc-lms-dot offline\"></span><span class=\"mc-lms-sb-state\">...</span></span>";
      btn.addEventListener("click", function () {
        openDrawer("connection");
      });
      var firstChild = navArea.firstElementChild;
      if (firstChild) {
        firstChild.insertBefore(btn, firstChild.firstChild);
      } else {
        navArea.appendChild(btn);
      }
      updateIndicators();
    }
    if (navArea && typeof ResizeObserver === "function" && !navArea.__mcSbObserved) {
      navArea.__mcSbObserved = true;
      try {
        var ro = new ResizeObserver(function () { syncSidebarBtnCompact(); });
        ro.observe(navArea);
      } catch (e) {}
    }
    syncSidebarBtnCompact();

    if (!document.getElementById("mc-lms-header-pill")) {
      var userLink = document.querySelector("[data-testid=\"UserAccountLink\"]");
      if (userLink && userLink.parentElement) {
        var pill = document.createElement("button");
        pill.id = "mc-lms-header-pill";
        pill.type = "button";
        pill.title = "Ba\u011flant\u0131 & \u00dcretim Ayarlar\u0131";
        pill.innerHTML =
          "<span class=\"mc-lms-dot offline\"></span>" +
          "<span class=\"mc-lms-pill-text\">Ba\u011flant\u0131</span>";
        pill.addEventListener("click", function (e) {
          e.preventDefault();
          e.stopPropagation();
          openDrawer("connection");
        });
        userLink.parentElement.insertBefore(pill, userLink.parentElement.firstChild);
        updateIndicators();
      }
    }
  }

  /* ==================== SEAMLESS LINK TO SPICYCHAT GENERATION SETTINGS ==================== */
  function enhanceSpicyChatGenMenuLabels() {
    var genItem = document.querySelector("[data-testid=\"chat-gen-settings-menu-item\"]");
    if (genItem && !genItem.getAttribute("data-mc-linked")) {
      genItem.setAttribute("data-mc-linked", "1");
      var walker = document.createTreeWalker(genItem, NodeFilter.SHOW_TEXT, null);
      var node;
      while ((node = walker.nextNode())) {
        var t = (node.nodeValue || "").trim();
        if (t && /generation\s*settings|\u00fcretim\s*ayarlar\u0131/i.test(t)) {
          node.nodeValue = "Ba\u011flant\u0131 & \u00dcretim Ayarlar\u0131";
          break;
        }
      }
    }
    // If SpicyChat's legacy Generation Settings modal ever appears directly, swap it cleanly to our unified hub
    var legacyGate = document.querySelector("[data-testid=\"ChatGenerationSettingsCapabilityGate\"]");
    if (legacyGate && !state.open) {
      dismissLegacyMenus();
      openDrawer("generation");
    }
  }

  function dismissLegacyMenus() {
    try {
      document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", code: "Escape", keyCode: 27, bubbles: true }));
    } catch (e) {}
  }

  function installGenerationSettingsHook() {
    if (window.__mcGenSettingsHooked) return;
    window.__mcGenSettingsHooked = true;

    function handleIntercept(e, targetTab) {
      e.preventDefault();
      e.stopPropagation();
      if (typeof e.stopImmediatePropagation === "function") e.stopImmediatePropagation();
      dismissLegacyMenus();
      setTimeout(function () {
        openDrawer(targetTab);
      }, 15);
    }

    document.addEventListener("click", function (e) {
      var t = e.target;
      if (!t || !t.closest) return;
      if (t.closest("#mc-lms-backdrop")) return;

      // 1. Chat top-right (...) menu -> Generation Settings
      var genMenuItem = t.closest("[data-testid=\"chat-gen-settings-menu-item\"]");
      if (genMenuItem) {
        handleIntercept(e, "generation");
        return;
      }

      // 2. Account / Profile Settings -> Default Model row -> jump straight to Connection & Model tab
      var row = t.closest("button, [role=\"button\"], [role=\"menuitem\"]");
      if (row && !row.closest("#mc-lms-header-pill") && !row.closest("#mc-lms-sidebar-btn")) {
        var txt = (row.textContent || "").trim();
        if (/^(generation\s*settings|\u00fcretim\s*ayarlar\u0131|ba\u011flant\u0131\s*&\s*\u00fcretim\s*ayarlar\u0131)$/i.test(txt)) {
          handleIntercept(e, "generation");
          return;
        }
        if (/^(default\s*model|varsay\u0131lan\s*model)\b/i.test(txt) && txt.length < 90 && /settings|account|profile/i.test(window.location.pathname)) {
          handleIntercept(e, "connection");
          return;
        }
      }
    }, true);
  }

  /* ==================== UNIFIED 3-TAB DRAWER DOM ==================== */
  function ensureDrawerDom() {
    if (document.getElementById("mc-lms-backdrop")) return;
    var backdrop = document.createElement("div");
    backdrop.id = "mc-lms-backdrop";
    backdrop.innerHTML =
      "<div id=\"mc-lms-drawer\" role=\"dialog\" aria-label=\"Ba\u011flant\u0131 & \u00dcretim Ayarlar\u0131\">" +
      "  <div class=\"mc-lms-head\">" +
      "    <div class=\"mc-lms-title-wrap\">" +
      "      <div class=\"mc-lms-badge-logo\">AI</div>" +
      "      <div>" +
      "        <h2 class=\"mc-lms-title\">Ba\u011flant\u0131 &amp; \u00dcretim Ayarlar\u0131</h2>" +
      "        <div class=\"mc-lms-sub\" id=\"mc-lms-live-sub\">Tek merkez: 6 AI Motoru \u00b7 Model \u00b7 \u00dcretim &amp; RP</div>" +
      "      </div>" +
      "    </div>" +
      "    <button type=\"button\" class=\"mc-lms-close\" id=\"mc-lms-close-btn\" aria-label=\"Kapat\">&times;</button>" +
      "  </div>" +
      "  <div class=\"mc-lms-prov-wrap\">" +
      "    <div class=\"mc-lms-prov-bar\" id=\"mc-lms-prov-bar\"></div>" +
      "  </div>" +
      "  <div class=\"mc-lms-tabs mc-unified-tabs\" id=\"mc-lms-tabs\">" +
      "    <button type=\"button\" class=\"mc-lms-tab\" data-tab=\"connection\">Ba\u011flant\u0131 &amp; Model</button>" +
      "    <button type=\"button\" class=\"mc-lms-tab\" data-tab=\"generation\">\u00dcretim &amp; RP</button>" +
      "    <button type=\"button\" class=\"mc-lms-tab\" data-tab=\"system\">Sistem &amp; Yedek</button>" +
      "  </div>" +
      "  <div class=\"mc-lms-body\" id=\"mc-lms-body\"></div>" +
      "</div>";
    document.body.appendChild(backdrop);

    backdrop.addEventListener("click", function (e) {
      if (e.target === backdrop) closeDrawer();
    });
    document.getElementById("mc-lms-close-btn").addEventListener("click", closeDrawer);
    backdrop.querySelectorAll(".mc-lms-tab").forEach(function (tabBtn) {
      tabBtn.addEventListener("click", function () {
        setActiveTab(tabBtn.getAttribute("data-tab"));
      });
    });
  }

  function normalizeTab(tabName) {
    if (tabName === "generation" || tabName === "settings") return "generation";
    if (tabName === "system" || tabName === "logs") return "system";
    return "connection";
  }

  function maybeLazyLoadActiveCatalog() {
    if (!state.status || state.busy) return;
    var cfg = getActiveProvCfg(state.status);
    var pd = getProvData(state.status, cfg.id);
    var models = (pd && pd.models) || [];
    if (models.length === 0 && !state.fetchedCatalogs[cfg.id]) {
      state.fetchedCatalogs[cfg.id] = true;
      refreshTargetCatalog(cfg.id);
    }
  }

  async function refreshTargetCatalog(target) {
    try {
      var data = await lmsApi("/models/refresh", "POST", { target: target });
      state.status = data;
      updateIndicators();
      if (state.open) renderAll();
    } catch (e) {}
  }

  function setActiveTab(tabName) {
    if (state.tab === "system" && tabName !== "system" && !transfer.busy) resetTransfer();
    state.tab = normalizeTab(tabName);
    var bd = document.getElementById("mc-lms-backdrop");
    if (bd) {
      bd.querySelectorAll(".mc-lms-tab").forEach(function (b) {
        b.classList.toggle("active", b.getAttribute("data-tab") === state.tab);
      });
    }
    renderDrawerBody();
    if (state.tab === "connection") maybeLazyLoadActiveCatalog();
  }

  function openDrawer(forcedTab) {
    ensureDrawerDom();
    state.open = true;
    clearToast();
    state.tab = normalizeTab(forcedTab || "connection");
    document.getElementById("mc-lms-backdrop").classList.add("open");
    renderProviderBar();
    setActiveTab(state.tab);
    updateIndicators();
    refreshStatus(false);
  }

  function closeDrawer() {
    if (!transfer.busy) resetTransfer();
    state.open = false;
    var bd = document.getElementById("mc-lms-backdrop");
    if (bd) bd.classList.remove("open");
  }

  function isDrawerInputFocused() {
    var drawer = document.getElementById("mc-lms-drawer");
    var ae = document.activeElement;
    if (!drawer || !ae || !drawer.contains(ae)) return false;
    var tag = (ae.tagName || "").toUpperCase();
    return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
  }

  async function refreshStatus(force, silent) {
    try {
      var data = await lmsApi(force ? "/models/refresh" : "/status", force ? "POST" : "GET");
      state.status = data;
      if (data && data.settings) {
        syncLocalInferenceStorage(data.settings, "default");
      }
      updateIndicators();
      if (state.open) {
        if (silent) {
          renderProviderBar();
          if (state.tab === "system" && !transfer.pending && !isDrawerInputFocused()) {
            renderDrawerBody();
          }
        } else {
          renderAll();
          if (state.tab === "connection") maybeLazyLoadActiveCatalog();
        }
      }
    } catch (e) {
      if (state.open && !silent) showToast("Durum al\u0131namad\u0131: " + e.message, "err");
    }
  }

  async function activateExclusiveProvider(provider) {
    var cfg = PROVIDER_MAP[provider];
    var label = (cfg && cfg.name) || provider;
    state.busy = true;
    showToast(label + " etkinle\u015ftiriliyor...", "info");
    renderProviderBar();
    try {
      var res = await lmsApi("/provider", "POST", { provider: provider });
      syncLocalInferenceStorage(null, "default");
      showToast(res.message || (label + " etkinle\u015ftirildi."), "ok");
    } catch (e) {
      showToast("Motor de\u011fi\u015ftirme hatas\u0131: " + e.message, "err");
    } finally {
      state.busy = false;
      await refreshStatus(false);
    }
  }

  function renderProviderBar() {
    var bar = document.getElementById("mc-lms-prov-bar");
    if (!bar) return;
    var st = state.status || {};
    var activeId = st.active_provider || "openrouter";
    var dis = state.busy ? " disabled" : "";

    bar.innerHTML = PROVIDERS.map(function (p) {
      var isAct = activeId === p.id;
      return (
        "<button type=\"button\" class=\"mc-lms-prov-btn" + (isAct ? " " + p.activeBtnClass : "") + "\" data-prov=\"" + p.id + "\"" + dis + ">" +
        "  <span class=\"mc-lms-prov-top\"><span class=\"mc-lms-dot " + (isAct ? p.dot : "offline") + "\"></span><span>" + esc(p.name) + "</span></span>" +
        "  <span class=\"mc-lms-prov-state\">" + (isAct ? "Aktif" : "Pasif") + "</span>" +
        "</button>"
      );
    }).join("");

    bar.querySelectorAll(".mc-lms-prov-btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        activateExclusiveProvider(btn.getAttribute("data-prov"));
      });
    });
  }

  function renderDrawerBody() {
    var body = document.getElementById("mc-lms-body");
    if (!body) return;
    var st = state.status;
    var toastHtml = state.toast
      ? "<div class=\"mc-lms-toast show " + esc(state.toast.kind) + "\">" + esc(state.toast.message) + "</div>"
      : "";

    if (!st) {
      body.innerHTML = toastHtml + "<div class=\"mc-lms-card\">Durum y\u00fckleniyor...</div>";
      return;
    }

    if (state.tab === "connection") {
      renderConnectionTab(body, st, toastHtml);
    } else if (state.tab === "generation") {
      renderGenerationTab(body, st, toastHtml);
    } else {
      renderSystemTab(body, st, toastHtml);
    }
  }

  /* ==================== TAB 1: UNIFIED CONNECTION & MODEL PICKER ==================== */
  function buildProviderStatusBadge(cfg, pd) {
    if (cfg.id === "aihorde") {
      var u = pd.user || {};
      return u.valid
        ? "<span class=\"mc-lms-tag green\">" + esc(u.username) + " \u00b7 Kudos: " + esc(Math.round(u.kudos || 0)) + "</span>"
        : "<span class=\"mc-lms-tag amber\">" + esc(u.error || "Yenile ile do\u011frula") + "</span>";
    }
    if (cfg.id === "openrouter") {
      var ki = pd.key_info || {};
      var rem = Number(ki.remaining_credits || 0);
      if (ki.valid) {
        return rem > 0
          ? "<span class=\"mc-lms-tag green\">Kredi: $" + esc(rem.toFixed(2)) + "</span>"
          : "<span class=\"mc-lms-tag cyan\">\u00dccretsiz \u00b7 " + esc(ki.daily_free_remaining != null ? ki.daily_free_remaining : 50) + "/" + esc(ki.daily_free_limit || 50) + "</span>";
      }
      return "<span class=\"mc-lms-tag amber\">" + esc(ki.error || pd.last_error || "Anahtar kontrol et") + "</span>";
    }
    if (cfg.id === "oneai") {
      var oki = pd.key_info || {};
      if (oki.valid) {
        return "<span class=\"mc-lms-tag oneai\">Ba\u011fl\u0131 \u00b7 " + esc(pd.free_models_count || 0) + " \u00dccretsiz</span>";
      }
      if (cfg.id === "colab") {
      var hasUrl = Boolean(pd.settings && pd.settings.base_url);
      if (pd.connected) {
        return "<span class=\"mc-lms-tag colab\">Ba\u011fl\u0131 \u00b7 Colab GPU</span>";
      }
      return hasUrl
        ? "<span class=\"mc-lms-tag amber\">Ba\u011flant\u0131 bekleniyor</span>"
        : "<span class=\"mc-lms-tag amber\">T\u00fcnel URL girin</span>";
    }
    return pd.connected
        ? "<span class=\"mc-lms-tag oneai\">Ba\u011fl\u0131 \u00b7 " + esc(pd.free_models_count || pd.chat_models_count || 0) + " \u00dccretsiz</span>"
        : "<span class=\"mc-lms-tag amber\">" + esc(oki.error || pd.last_error || "Anahtar kontrol et") + "</span>";
    }
    if (cfg.id === "colab") {
      var hasUrl = Boolean(pd.settings && pd.settings.base_url);
      if (pd.connected) {
        return "<span class=\"mc-lms-tag colab\">Ba\u011fl\u0131 \u00b7 Colab GPU</span>";
      }
      return hasUrl
        ? "<span class=\"mc-lms-tag amber\">Ba\u011flant\u0131 bekleniyor</span>"
        : "<span class=\"mc-lms-tag amber\">T\u00fcnel URL girin</span>";
    }
    return pd.connected
      ? "<span class=\"mc-lms-tag " + cfg.tagClass + "\">Ba\u011fl\u0131 \u00b7 " + esc(pd.chat_models_count || 0) + " LLM</span>"
      : "<span class=\"mc-lms-tag amber\">" + esc(pd.last_error || "Yenile ile do\u011frula") + "</span>";
  }

  function renderModelTags(cfg, m) {
    var tags = [];
    if (cfg.id === "aihorde") {
      if (m.online) {
        tags.push("<span class=\"mc-lms-tag green\">" + esc(m.workers) + " worker \u00b7 " + esc(m.eta || 0) + "s</span>");
      } else if (m.maintenance_only) {
        tags.push("<span class=\"mc-lms-tag amber\">Bak\u0131mda</span>");
      } else {
        tags.push("<span class=\"mc-lms-tag red\">\u00c7evrimd\u0131\u015f\u0131</span>");
      }
      if (m.max_context_length) tags.push("<span class=\"mc-lms-tag blue\">" + esc(fmtCtx(m.max_context_length)) + " ctx</span>");
      return tags.join("");
    }
    if (m.uncensored) tags.push("<span class=\"mc-lms-tag oneai\">Sans\u00fcrs\u00fcz</span>");
    if (cfg.id === "openrouter" || cfg.id === "oneai") {
      if (m.is_free) tags.push("<span class=\"mc-lms-tag green\">\u00dccretsiz</span>");
    } else if (cfg.id === "nvidia") {
      tags.push("<span class=\"mc-lms-tag green\">\u00dccretsiz</span>");
      if (m.recommended) tags.push("<span class=\"mc-lms-tag nvidia\">\u00d6nerilen</span>");
    } else if (cfg.id === "colab") {
      tags.push("<span class=\"mc-lms-tag colab\">Colab GPU</span>");
    } else if (m.recommended) {
      tags.push("<span class=\"mc-lms-tag green\">\u00d6nerilen</span>");
    }
    if (!m.is_chat) {
      tags.push("<span class=\"mc-lms-tag\">" + esc(m.category || "Di\u011fer") + "</span>");
    }
    if (m.vision) tags.push("<span class=\"mc-lms-tag purple\">Vision</span>");
    if (m.context_window) tags.push("<span class=\"mc-lms-tag blue\">" + esc(fmtCtx(m.context_window)) + " ctx</span>");
    return tags.join("");
  }

  function renderConnectionTab(body, st, toastHtml) {
    var cfg = getActiveProvCfg(st);
    var pd = getProvData(st, cfg.id);
    var ps = pd.settings || {};
    var sel = pd.selected_model || ps.selected_model || cfg.defaultModel;
    var hasKey = Boolean(ps.api_key && String(ps.api_key).trim());
    var hasColabUrl = Boolean(ps.base_url && String(ps.base_url).trim());
    var keyOpen = state.keyBoxOpen[cfg.id] !== undefined
      ? state.keyBoxOpen[cfg.id]
      : (cfg.isTunnel ? false : (!hasKey || (!pd.connected && Boolean(pd.last_error))));
    var showKey = Boolean(state.showKeyByProv[cfg.id]);
    var searchVal = state.searchByProv[cfg.id] || "";
    var showOther = Boolean(state.showOtherByProv[cfg.id]);
    var favOnly = Boolean(state.favOnlyByProv[cfg.id]);
    var favList = (st.favorite_models && st.favorite_models[cfg.id]) || [];
    var favMap = {};
    favList.forEach(function (fid) { favMap[String(fid || "").toLowerCase()] = true; });

    var testRes = state.testResultByProv[cfg.id];
    var testHtml = "";
    if (testRes) {
      testHtml =
        "<div class=\"mc-lms-toast show " + (testRes.ok ? "ok" : "err") + "\" style=\"margin-top:8px;margin-bottom:0;\">" +
        (testRes.ok
          ? "<strong>Ba\u011flant\u0131 Ba\u015far\u0131l\u0131!</strong> (" +
            esc(testRes.model) + " \u00b7 " + esc(testRes.latency_ms) + " ms" +
            (testRes.tokens_per_sec ? " \u00b7 " + esc(testRes.tokens_per_sec) + " tok/s" : "") +
            ")<br><em>" + esc(testRes.reply) + "</em>"
          : "<strong>Test Hatas\u0131:</strong> " + esc(testRes.error)) +
        "</div>";
    }

    var allModels = pd.models || [];
    var q = searchVal.trim().toLowerCase();
    var baseEligible = allModels.filter(function (m) {
      if (cfg.id === "openrouter") {
        if (!m.is_chat || !m.is_free) return false;
      } else if (cfg.id === "oneai") {
        if (!m.is_free) return false;
        if (!showOther && !m.is_chat) return false;
      } else if (cfg.hasOtherToggle && !showOther && !m.is_chat) {
        return false;
      }
      return true;
    });
    var favCount = baseEligible.reduce(function (acc, m) {
      var idStr = (cfg.id === "aihorde" ? m.name : m.id) || "";
      return acc + (favMap[idStr.toLowerCase()] ? 1 : 0);
    }, 0);
    var filtered = baseEligible.filter(function (m) {
      var idStr = (cfg.id === "aihorde" ? m.name : m.id) || "";
      if (favOnly && !favMap[idStr.toLowerCase()]) return false;
      if (!q) return true;
      return (
        idStr.toLowerCase().indexOf(q) !== -1 ||
        String(m.name || "").toLowerCase().indexOf(q) !== -1 ||
        String(m.owned_by || "").toLowerCase().indexOf(q) !== -1
      );
    });
    // Pin active model first, then favorited models, preserving original relative order
    filtered = filtered
      .map(function (m, idx) {
        var idStr = (cfg.id === "aihorde" ? m.name : m.id) || "";
        var low = idStr.toLowerCase();
        var rank = low === sel.toLowerCase() ? 0 : (favMap[low] ? 1 : 2);
        return { m: m, idx: idx, rank: rank };
      })
      .sort(function (a, b) { return a.rank !== b.rank ? a.rank - b.rank : a.idx - b.idx; })
      .map(function (x) { return x.m; });

    var maxRender = cfg.id === "openrouter" ? 75 : 120;
    var visible = filtered.slice(0, maxRender);
    var rowsHtml = visible.map(function (m) {
      var mid = (cfg.id === "aihorde" ? m.name : m.id) || "";
      var isSel = mid.toLowerCase() === sel.toLowerCase();
      var isFav = Boolean(favMap[mid.toLowerCase()]);
      var canPick = cfg.id === "aihorde" ? true : Boolean(m.is_chat);
      var displayTitle = ((cfg.id === "openrouter" || cfg.id === "colab") && m.name && m.name !== mid) ? m.name : mid;
      var subIdHtml = ((cfg.id === "openrouter" || cfg.id === "colab") && m.name && m.name !== mid)
        ? "<div class=\"mc-lms-model-key\" title=\"" + esc(mid) + "\">" + esc(mid) + "</div>"
        : "";
      var starSvg = isFav
        ? "<svg width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"currentColor\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><polygon points=\"12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2\"/></svg>"
        : "<svg width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.9\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><polygon points=\"12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2\"/></svg>";
      var favBtnHtml = canPick
        ? "<button type=\"button\" class=\"mc-fav-btn" + (isFav ? " is-fav" : "") + "\" data-model=\"" + esc(mid) + "\" title=\"" + (isFav ? "Favorilerden \u00e7\u0131kar" : "Favorilere ekle") + "\" aria-label=\"" + (isFav ? "Favorilerden \u00e7\u0131kar" : "Favorilere ekle") + "\" aria-pressed=\"" + (isFav ? "true" : "false") + "\">" + starSvg + "</button>"
        : "";
      return (
        "<div class=\"mc-lms-model-row" + (isSel ? " " + cfg.rowClass : "") + (isFav ? " is-fav-row" : "") + "\">" +
        "  <div class=\"mc-lms-model-info\">" +
        "    <div class=\"mc-lms-model-name\">" + esc(displayTitle) + "</div>" +
        subIdHtml +
        "    <div class=\"mc-lms-tags\">" + renderModelTags(cfg, m) + "</div>" +
        "  </div>" +
        "  <div class=\"mc-lms-row-actions\">" +
        favBtnHtml +
        (canPick
          ? "<button type=\"button\" class=\"" + (isSel ? "mc-lms-btn success" : "mc-lms-btn " + cfg.btnClass) + " mc-pick-model\" data-model=\"" + esc(mid) + "\"" + (state.busy ? " disabled" : "") + ">" + (isSel ? "Aktif" : "Se\u00e7") + "</button>"
          : "<span class=\"mc-lms-tag\">Sohbet D\u0131\u015f\u0131</span>") +
        "  </div>" +
        "</div>"
      );
    }).join("");

    if (filtered.length > maxRender) {
      rowsHtml += "<div class=\"mc-lms-card\" style=\"color:#9ca3af;font-size:11.5px;text-align:center;\">" + esc(filtered.length) + " modelden ilk " + maxRender + " tanesi g\u00f6steriliyor. Di\u011ferleri i\u00e7in yukar\u0131dan aray\u0131n.</div>";
    }
    if (!rowsHtml) {
      rowsHtml = favOnly
        ? "<div class=\"mc-lms-card\" style=\"color:#9ca3af;font-size:12px;\">Bu sa\u011flay\u0131c\u0131da hen\u00fcz favori model yok. Modellerin yan\u0131ndaki y\u0131ld\u0131z simgesine basarak favori ekleyebilirsiniz.</div>"
        : (cfg.isTunnel
            ? "<div class=\"mc-lms-card\" style=\"color:#a1a1aa;font-size:12px;line-height:1.5;\"><strong>Colab GPU ba\u011fl\u0131 de\u011fil.</strong><br>1. Yukar\u0131dan <strong>Colab Notebook \u0130ndir (.ipynb)</strong> butonuna bas\u0131p <a href=\"https://colab.research.google.com\" target=\"_blank\" rel=\"noopener\" style=\"color:#fbbf24;text-decoration:underline;\">colab.research.google.com</a> \u00fczerine y\u00fckleyin.<br>2. GPU (T4 / L4 / A100) se\u00e7ip h\u00fccreyi ba\u015flat\u0131n \u2014 <strong>Otomatik Ba\u011flan</strong> a\u00e7\u0131ksa yeni t\u00fcnel linki Meirchat&apos;a kendili\u011finden aktar\u0131l\u0131r!<br>3. \u0130sterseniz sabit Cloudflare domain t\u00fcneli veya manuel URL girip <strong>Ba\u011flan</strong>&apos;a basabilirsiniz.</div>"
            : "<div class=\"mc-lms-card\" style=\"color:#9ca3af;font-size:12px;\">Model listesi y\u00fckleniyor veya e\u015fle\u015fme yok. Yenile butonuna bas\u0131n.</div>");
    }

    var filterBarHtml = "";
    var colabQuickHtml = cfg.isTunnel
      ? ("<div class=\"mc-colab-url-box\">" +
         "  <label style=\"display:block;font-size:11px;font-weight:700;color:#fde68a;margin-bottom:5px;\">Colab / T\u00fcnel Sunucu URL&apos;si (Cloudflare, ngrok, Tailscale veya KoboldCpp/Ollama)</label>" +
         "  <div class=\"mc-lms-key-row\">" +
         "    <input type=\"text\" class=\"mc-lms-input\" id=\"conn-colab-url\" value=\"" + esc(ps.base_url || "") + "\" placeholder=\"https://xxxx-yyyy.trycloudflare.com\">" +
         "    <button type=\"button\" class=\"mc-lms-btn colab-btn\" id=\"conn-colab-connect\"" + (state.busy ? " disabled" : "") + ">Ba\u011flan</button>" +
         "  </div>" +
         "  <div class=\"mc-colab-quick-row\">" +
         "    <button type=\"button\" class=\"mc-lms-btn\" id=\"conn-colab-download-nb\">&#128211; Colab Notebook \u0130ndir (.ipynb)</button>" +
         "    <a class=\"mc-lms-btn\" href=\"https://colab.research.google.com/\" target=\"_blank\" rel=\"noopener\" style=\"text-decoration:none;\">Google Colab&apos;\u0131 A\u00e7 &#8599;</a>" +
         "  </div>" +
         (pd.last_error && !pd.connected ? "<div style=\"margin-top:7px;font-size:11px;color:#fca5a5;\">" + esc(pd.last_error) + "</div>" : "") +
         "</div>")
      : "";

    body.innerHTML =
      toastHtml +
      "<div class=\"mc-lms-card " + cfg.cardClass + "\">" +
      "  <div class=\"mc-conn-top\">" +
      "    <div style=\"min-width:0;\">" +
      "      <div class=\"mc-engine-banner-title\"><span class=\"mc-lms-dot " + cfg.dot + "\"></span>" + esc(cfg.name) + " " + buildProviderStatusBadge(cfg, pd) + "</div>" +
      "      <div class=\"mc-conn-active-model\" title=\"" + esc(sel) + "\">Model: <strong>" + esc(sel || (cfg.isTunnel ? "Ba\u011flan\u0131nca otomatik y\u00fcklenir" : "-")) + "</strong></div>" +
      "    </div>" +
      "    <div class=\"mc-conn-actions\">" +
      "      <button type=\"button\" class=\"mc-lms-btn success\" id=\"conn-test-btn\"" + (state.busy ? " disabled" : "") + ">Test</button>" +
      "      <button type=\"button\" class=\"mc-lms-btn\" id=\"conn-refresh-btn\"" + (state.busy ? " disabled" : "") + ">Yenile</button>" +
      "    </div>" +
      "  </div>" +
      colabQuickHtml +
      "  <div class=\"mc-conn-gen-link\">" +
      "    <span>Yan\u0131t uzunlu\u011fu (" + esc((st.settings && st.settings.max_tokens) || 650) + " tok), ba\u011flam (" + esc(fmtCtx((st.settings && st.settings.context_length) || 32768)) + ") ve s\u0131cakl\u0131k tek merkezden y\u00f6netilir.</span>" +
      "    <button type=\"button\" class=\"mc-link-btn\" id=\"conn-goto-gen\">\u00dcretim &amp; RP &rarr;</button>" +
      "  </div>" +
      testHtml +
      "  <details class=\"mc-inline-details\" id=\"conn-key-details\"" + (keyOpen ? " open" : "") + ">" +
      "    <summary><span>" + (cfg.isTunnel ? "G\u00fcvenlik \u015eifresi &amp; \u00d6zel Model Ayar\u0131 (Opsiyonel)" : "API Anahtar\u0131 &amp; Geli\u015fmi\u015f Ba\u011flant\u0131") + "</span><span class=\"mc-lms-tag " + (cfg.isTunnel ? (hasColabUrl ? "green" : "amber") : (hasKey ? "green" : "amber")) + "\">" + (cfg.isTunnel ? (hasKey ? "\u015eifreli" : "Opsiyonel") : (hasKey ? "Kay\u0131tl\u0131" : "Eksik")) + "</span></summary>" +
      "    <div style=\"margin-top:10px;\">" +
      "      <div class=\"mc-lms-field\">" +
      "        <label>" + esc(cfg.keyLabel) + "</label>" +
      "        <div class=\"mc-lms-key-row\">" +
      "          <input type=\"" + (showKey ? "text" : "password") + "\" class=\"mc-lms-input\" id=\"conn-apikey\" value=\"" + esc(ps.api_key || "") + "\" placeholder=\"" + esc(cfg.keyPlaceholder) + "\">" +
      "          <button type=\"button\" class=\"mc-lms-btn\" id=\"conn-toggle-key\">" + (showKey ? "Gizle" : "G\u00f6ster") + "</button>" +
      "        </div>" +
      "      </div>" +
      "      <div class=\"mc-lms-field\">" +
      "        <label>\u00d6zel Model ID</label>" +
      "        <input type=\"text\" class=\"mc-lms-input\" id=\"conn-model\" value=\"" + esc(sel) + "\" placeholder=\"" + esc(cfg.defaultModel) + "\">" +
      "      </div>" +
      (cfg.hasFallback
        ? "<label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"conn-fallback\"" + (ps.auto_fallback !== false ? " checked" : "") + "> <span>" + esc(cfg.fallbackLabel) + "</span></label>"
        : "") +
      "      <button type=\"button\" class=\"mc-lms-btn " + cfg.btnClass + "\" id=\"conn-save-btn\" style=\"width:100%;\"" + (state.busy ? " disabled" : "") + ">Anahtar\u0131 &amp; Modeli Kaydet</button>" +
      "    </div>" +
      "  </details>" +
      "</div>" +
      filterBarHtml +
      "<input type=\"text\" class=\"mc-lms-search\" id=\"conn-search\" placeholder=\"" + esc(cfg.searchPlaceholder) + "\" value=\"" + esc(searchVal) + "\">" +
      "<div class=\"mc-list-meta\">" +
      "  <span>" + esc(filtered.length) + " model g\u00f6steriliyor</span>" +
      "  <div class=\"mc-list-meta-right\">" +
      "    <button type=\"button\" class=\"mc-fav-filter-btn" + (favOnly ? " active" : "") + "\" id=\"conn-fav-only\" aria-pressed=\"" + (favOnly ? "true" : "false") + "\">&#9733; Favoriler (" + esc(favCount) + ")</button>" +
      (cfg.hasOtherToggle
        ? "<label class=\"mc-inline-cb\"><input type=\"checkbox\" id=\"conn-show-other\"" + (showOther ? " checked" : "") + "> " + esc(cfg.otherLabel || "Di\u011fer") + "</label>"
        : "") +
      "  </div>" +
      "</div>" +
      "<div class=\"mc-lms-model-list\">" + rowsHtml + "</div>";

    var gotoGen = document.getElementById("conn-goto-gen");
    if (gotoGen) gotoGen.addEventListener("click", function () { setActiveTab("generation"); });

    var keyDet = document.getElementById("conn-key-details");
    if (keyDet) {
      keyDet.addEventListener("toggle", function () {
        state.keyBoxOpen[cfg.id] = keyDet.open;
      });
    }

    var toggleKey = document.getElementById("conn-toggle-key");
    if (toggleKey) {
      toggleKey.addEventListener("click", function () {
        state.showKeyByProv[cfg.id] = !state.showKeyByProv[cfg.id];
        state.keyBoxOpen[cfg.id] = true;
        renderDrawerBody();
      });
    }

    var searchEl = document.getElementById("conn-search");
    if (searchEl) {
      searchEl.addEventListener("input", function () {
        state.searchByProv[cfg.id] = searchEl.value;
        var pos = searchEl.selectionStart;
        renderDrawerBody();
        var ns = document.getElementById("conn-search");
        if (ns) {
          ns.focus();
          try { ns.setSelectionRange(pos, pos); } catch (e) {}
        }
      });
    }

    var favOnlyBtn = document.getElementById("conn-fav-only");
    if (favOnlyBtn) {
      favOnlyBtn.addEventListener("click", function () {
        state.favOnlyByProv[cfg.id] = !state.favOnlyByProv[cfg.id];
        renderDrawerBody();
      });
    }

    var otherCb = document.getElementById("conn-show-other");
    if (otherCb) {
      otherCb.addEventListener("change", function () {
        state.showOtherByProv[cfg.id] = otherCb.checked;
        renderDrawerBody();
      });
    }

    var colabConnectBtn = document.getElementById("conn-colab-connect");
    if (colabConnectBtn) {
      colabConnectBtn.addEventListener("click", async function () {
        var urlInp = document.getElementById("conn-colab-url");
        var rawUrl = urlInp ? urlInp.value.trim() : "";
        if (!rawUrl) { showToast("L\u00fctfen Colab t\u00fcnel URL'sini yap\u0131\u015ft\u0131r\u0131n.", "err"); return; }
        var keyInp = document.getElementById("conn-apikey");
        state.busy = true;
        showToast("Colab GPU sunucusuna ba\u011flan\u0131l\u0131yor...", "info");
        try {
          var res = await provApi("colab", "/settings", "POST", {
            base_url: rawUrl,
            api_key: keyInp ? keyInp.value.trim() : undefined,
            activate_provider: true
          });
          syncLocalInferenceStorage(null, "default");
          var stRes = (res && res.status) || {};
          if (stRes.connected) {
            showToast("Colab GPU ba\u011fland\u0131! Model: " + (stRes.selected_model || "Haz\u0131r"), "ok");
          } else {
            showToast("URL kaydedildi ama hen\u00fcz yan\u0131t yok: " + (stRes.last_error || "Colab h\u00fccresinin a\u00e7\u0131k oldu\u011fundan emin olun."), "err");
          }
        } catch (e) {
          showToast("Ba\u011flant\u0131 hatas\u0131: " + e.message, "err");
        } finally {
          state.busy = false;
          await refreshStatus(false);
        }
      });
    }

    var colabNbBtn = document.getElementById("conn-colab-download-nb");
    if (colabNbBtn) {
      colabNbBtn.addEventListener("click", function () {
        window.location.href = "/__local_colab/notebook";
      });
    }

    document.getElementById("conn-save-btn").addEventListener("click", async function () {
      var patch = {
        api_key: document.getElementById("conn-apikey").value.trim(),
        selected_model: document.getElementById("conn-model").value.trim() || cfg.defaultModel,
        activate_provider: true
      };
      if (cfg.isTunnel) {
        var cUrlEl = document.getElementById("conn-colab-url");
        if (cUrlEl) patch.base_url = cUrlEl.value.trim();
      }
      var fbEl = document.getElementById("conn-fallback");
      if (fbEl) patch.auto_fallback = fbEl.checked;
      state.busy = true;
      showToast(cfg.name + " kaydediliyor...", "info");
      try {
        await provApi(cfg.id, "/settings", "POST", patch);
        syncLocalInferenceStorage(null, "default");
        state.keyBoxOpen[cfg.id] = false;
        showToast(cfg.name + " kaydedildi (" + patch.selected_model + ").", "ok");
      } catch (e) {
        showToast("Kaydetme hatas\u0131: " + e.message, "err");
      } finally {
        state.busy = false;
        await refreshStatus(false);
      }
    });

    document.getElementById("conn-test-btn").addEventListener("click", async function () {
      state.busy = true;
      state.testResultByProv[cfg.id] = null;
      showToast(cfg.name + " canl\u0131 test g\u00f6nderiliyor...", "info");
      try {
        state.testResultByProv[cfg.id] = await provApi(cfg.id, "/test", "POST", {});
        clearToast();
      } catch (e) {
        state.testResultByProv[cfg.id] = { ok: false, error: e.message };
      } finally {
        state.busy = false;
        await refreshStatus(false);
      }
    });

    document.getElementById("conn-refresh-btn").addEventListener("click", async function () {
      state.busy = true;
      showToast(cfg.name + " modelleri yenileniyor...", "info");
      try {
        await refreshTargetCatalog(cfg.id);
        showToast(cfg.name + " listesi g\u00fcncellendi.", "ok");
      } catch (e) {
        showToast(e.message, "err");
      } finally {
        state.busy = false;
        renderAll();
      }
    });

    body.querySelectorAll(".mc-fav-btn").forEach(function (btn) {
      btn.addEventListener("click", async function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        var mid = btn.getAttribute("data-model");
        if (!mid || !state.status) return;
        var prevFavs = JSON.parse(JSON.stringify(state.status.favorite_models || {}));
        var nextMap = JSON.parse(JSON.stringify(state.status.favorite_models || {}));
        var arr = Array.isArray(nextMap[cfg.id]) ? nextMap[cfg.id].slice() : [];
        var idx = arr.findIndex(function (x) { return String(x || "").toLowerCase() === mid.toLowerCase(); });
        var willFav = idx === -1;
        if (willFav) arr.unshift(mid);
        else arr.splice(idx, 1);
        if (arr.length) nextMap[cfg.id] = arr;
        else delete nextMap[cfg.id];
        state.status.favorite_models = nextMap;
        renderDrawerBody();
        try {
          var res = await lmsApi("/favorite-model", "POST", { provider: cfg.id, model: mid, favorite: willFav });
          if (res && res.favorite_models && state.status) {
            state.status.favorite_models = res.favorite_models;
            renderDrawerBody();
          }
        } catch (e) {
          if (state.status) state.status.favorite_models = prevFavs;
          showToast("Favori kaydedilemedi: " + e.message, "err");
        }
      });
    });

    body.querySelectorAll(".mc-pick-model").forEach(function (btn) {
      btn.addEventListener("click", async function () {
        var mid = btn.getAttribute("data-model");
        state.busy = true;
        showToast(mid + " se\u00e7iliyor...", "info");
        try {
          await provApi(cfg.id, "/settings", "POST", { selected_model: mid, activate_provider: true });
          syncLocalInferenceStorage(null, "default");
          showToast("Aktif model: " + mid, "ok");
        } catch (e) {
          showToast(e.message, "err");
        } finally {
          state.busy = false;
          await refreshStatus(false);
        }
      });
    });
  }

  /* ==================== TAB 2: UNIFIED GENERATION SETTINGS & RP ==================== */
  function formatRuleScopeBadge(scope) {
    var sc = String(scope || "all").trim();
    var scl = sc.toLowerCase();
    if (!sc || scl === "all") return "<span class=\"mc-lms-tag blue\">T\u00fcm Motorlar</span>";
    if (PROVIDER_MAP[scl]) return "<span class=\"mc-lms-tag " + PROVIDER_MAP[scl].tagClass + "\">" + esc(PROVIDER_MAP[scl].short) + "</span>";
    if (scl === "or") return "<span class=\"mc-lms-tag cyan\">OpenRouter</span>";
    if (scl === "horde") return "<span class=\"mc-lms-tag purple\">AI Horde</span>";
    if (scl === "nim") return "<span class=\"mc-lms-tag nvidia\">NVIDIA</span>";
    if (scl === "1ai") return "<span class=\"mc-lms-tag oneai\">One AI</span>";
    if (scl === "colab" || scl === "custom" || scl === "tunnel") return "<span class=\"mc-lms-tag colab\">Colab</span>";
    return "<span class=\"mc-lms-tag amber\">Model: " + esc(sc) + "</span>";
  }

  function renderScopeOptions(selectedVal, curModel) {
    var opts = [
      ["all", "T\u00fcm Motorlar (6 Sa\u011flay\u0131c\u0131)"],
      ["aihorde", "Yaln\u0131zca AI Horde"],
      ["groq", "Yaln\u0131zca Console Groq"],
      ["openrouter", "Yaln\u0131zca OpenRouter"],
      ["nvidia", "Yaln\u0131zca NVIDIA"],
      ["oneai", "Yaln\u0131zca One AI"],
      ["colab", "Yaln\u0131zca Colab LLM"]
    ];
    var known = opts.map(function (x) { return x[0]; });
    if (curModel) {
      opts.push([curModel, "Aktif Model (" + curModel + ")"]);
      known.push(curModel);
    }
    var isCustom = known.indexOf(selectedVal || "all") === -1;
    var html = opts.map(function (o) {
      return "<option value=\"" + esc(o[0]) + "\"" + ((selectedVal || "all") === o[0] ? " selected" : "") + ">" + esc(o[1]) + "</option>";
    }).join("");
    html += "<option value=\"__custom__\"" + (isCustom ? " selected" : "") + ">\u00d6zel Model Ad\u0131...</option>";
    return { html: html, isCustom: isCustom };
  }

  function renderGenerationTab(body, st, toastHtml) {
    var s = st.settings || {};
    var cfg = getActiveProvCfg(st);
    var curModel = getActiveModelIdentifier(st);
    var rules = Array.isArray(s.rp_rules) ? s.rp_rules : [];
    var activeRuleCount = rules.filter(function (x) { return x.enabled !== false; }).length;
    var rulesOpen = Boolean(state.rulesOpen || state.addingRule || state.editingRuleId);

    var rulesHtml = rules.map(function (r) {
      if (state.editingRuleId === r.id) {
        var scInfo = renderScopeOptions(r.scope || "all", curModel);
        return (
          "<div class=\"mc-rule-editor\">" +
          "  <div class=\"mc-lms-field\" style=\"margin-bottom:8px;\">" +
          "    <label>Kural Ba\u015fl\u0131\u011f\u0131</label>" +
          "    <input type=\"text\" class=\"mc-lms-input\" id=\"ed-rule-title\" value=\"" + esc(r.title || "") + "\">" +
          "  </div>" +
          "  <div class=\"mc-lms-field\" style=\"margin-bottom:8px;\">" +
          "    <label>Kapsam</label>" +
          "    <select class=\"mc-lms-select\" id=\"ed-rule-scope\">" + scInfo.html + "</select>" +
          "    <input type=\"text\" class=\"mc-lms-input\" id=\"ed-rule-custom-scope\" style=\"margin-top:6px;display:" + (scInfo.isCustom ? "block" : "none") + ";\" placeholder=\"\u00d6rn: qwen4, deepseek\" value=\"" + esc(scInfo.isCustom ? r.scope : "") + "\">" +
          "  </div>" +
          "  <div class=\"mc-lms-field\" style=\"margin-bottom:8px;\">" +
          "    <label>Kural Metni</label>" +
          "    <textarea class=\"mc-lms-textarea\" id=\"ed-rule-text\" style=\"min-height:60px;\">" + esc(r.text || "") + "</textarea>" +
          "  </div>" +
          "  <div style=\"display:flex;gap:6px;\">" +
          "    <button type=\"button\" class=\"mc-lms-btn primary\" id=\"ed-rule-save\" data-id=\"" + esc(r.id) + "\" style=\"flex:1;\">G\u00fcncelle</button>" +
          "    <button type=\"button\" class=\"mc-lms-btn\" id=\"ed-rule-cancel\">\u0130ptal</button>" +
          "  </div>" +
          "</div>"
        );
      }
      return (
        "<div class=\"mc-rule-item" + (r.enabled === false ? " disabled" : "") + "\">" +
        "  <div class=\"mc-rule-head\">" +
        "    <label class=\"mc-rule-title-wrap\" style=\"cursor:pointer;\">" +
        "      <input type=\"checkbox\" class=\"mc-rule-toggle\" data-id=\"" + esc(r.id) + "\"" + (r.enabled !== false ? " checked" : "") + " style=\"accent-color:#6366f1;width:15px;height:15px;\">" +
        "      <span class=\"mc-rule-title\">" + esc(r.title || "Kural") + "</span>" +
        "      " + formatRuleScopeBadge(r.scope) +
        "    </label>" +
        "    <div class=\"mc-rule-actions\">" +
        "      <button type=\"button\" class=\"mc-rule-mini-btn mc-rule-edit\" data-id=\"" + esc(r.id) + "\">D\u00fczenle</button>" +
        "      <button type=\"button\" class=\"mc-rule-mini-btn del mc-rule-del\" data-id=\"" + esc(r.id) + "\">Sil</button>" +
        "    </div>" +
        "  </div>" +
        "  <div class=\"mc-rule-text\">" + esc(r.text || "") + "</div>" +
        "</div>"
      );
    }).join("");

    var newScInfo = renderScopeOptions("all", curModel);
    var addRuleHtml = state.addingRule
      ? "<div class=\"mc-rule-editor\">" +
        "  <div class=\"mc-lms-field\" style=\"margin-bottom:8px;\"><label>Kural Ba\u015fl\u0131\u011f\u0131</label><input type=\"text\" class=\"mc-lms-input\" id=\"new-rule-title\" placeholder=\"\u00d6rn: Diyalog Ger\u00e7ek\u00e7ili\u011fi\"></div>" +
        "  <div class=\"mc-lms-field\" style=\"margin-bottom:8px;\"><label>Kapsam</label><select class=\"mc-lms-select\" id=\"new-rule-scope\">" + newScInfo.html + "</select>" +
        "    <input type=\"text\" class=\"mc-lms-input\" id=\"new-rule-custom-scope\" style=\"margin-top:6px;display:none;\" placeholder=\"\u00d6rn: qwen4, nemotron\"></div>" +
        "  <div class=\"mc-lms-field\" style=\"margin-bottom:8px;\"><label>Kural Metni ({{user}} / {{char}})</label><textarea class=\"mc-lms-textarea\" id=\"new-rule-text\" style=\"min-height:60px;\" placeholder=\"LLM\u0027e verilecek talimat...\"></textarea></div>" +
        "  <div style=\"display:flex;gap:6px;\"><button type=\"button\" class=\"mc-lms-btn primary\" id=\"new-rule-save\" style=\"flex:1;\">Ekle &amp; Kaydet</button><button type=\"button\" class=\"mc-lms-btn\" id=\"new-rule-cancel\">\u0130ptal</button></div>" +
        "</div>"
      : "<button type=\"button\" class=\"mc-lms-btn primary\" id=\"mc-add-rule-open\" style=\"width:100%;\">+ Yeni LLM Kural\u0131 Ekle</button>";

    var curCtx = Number(s.context_length || 32768);
    var ctxOpts = [8192, 16384, 32768, 65536, 131072, 262144];
    if (ctxOpts.indexOf(curCtx) === -1) ctxOpts.push(curCtx);
    ctxOpts.sort(function (a, b) { return a - b; });

    body.innerHTML =
      toastHtml +
      "<div class=\"mc-gen-active-strip\">" +
      "  <div class=\"mc-gen-active-left\">" +
      "    <span class=\"mc-lms-dot " + cfg.dot + "\"></span>" +
      "    <span class=\"mc-gen-active-name\">" + esc(cfg.name) + "</span>" +
      "    <span class=\"mc-gen-active-model\" title=\"" + esc(curModel) + "\">" + esc(curModel) + "</span>" +
      "  </div>" +
      "  <button type=\"button\" class=\"mc-link-btn\" id=\"gen-goto-conn\">Model De\u011fi\u015ftir &rarr;</button>" +
      "</div>" +

      "<div class=\"mc-lms-card\">" +
      "  <div style=\"display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px;\">" +
      "    <div class=\"mc-lms-card-label\" style=\"margin:0;\">\u00dcretim &amp; Y\u00f6netmen Ayarlar\u0131 (T\u00fcm Motorlar)</div>" +
      "    <span class=\"mc-lms-tag red\">Kesin Zorunluluk</span>" +
      "  </div>" +
      "  <div class=\"mc-rp-presets\">" +
      "    <button type=\"button\" class=\"mc-rp-preset-btn\" id=\"rp-pre-default\">Mutlak Sans\u00fcrs\u00fcz TR</button>" +
      "    <button type=\"button\" class=\"mc-rp-preset-btn\" id=\"rp-pre-dark\">Karanl\u0131k &amp; Gerilim</button>" +
      "    <button type=\"button\" class=\"mc-rp-preset-btn\" id=\"rp-pre-novel\">Edebi Roman</button>" +
      "    <button type=\"button\" class=\"mc-rp-preset-btn\" id=\"rp-pre-fast\">H\u0131zl\u0131 &amp; Keskin</button>" +
      "  </div>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\">" +
      "      <label><span>Max Yan\u0131t (Token)</span><span id=\"v-maxtok\">" + esc(s.max_tokens || 700) + "</span></label>" +
      "      <input type=\"range\" class=\"mc-lms-range\" id=\"f-maxtok\" min=\"100\" max=\"4090\" step=\"10\" value=\"" + esc(s.max_tokens || 700) + "\">" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Ba\u011flam / Haf\u0131za (Context)</label>" +
      "      <select class=\"mc-lms-select\" id=\"f-ctx\">" +
      ctxOpts.map(function (c) {
        return "<option value=\"" + c + "\"" + (curCtx === c ? " selected" : "") + ">" + esc(fmtCtx(c)) + " (" + c + " token)</option>";
      }).join("") +
      "      </select>" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\">" +
      "      <label><span>Yarat\u0131c\u0131l\u0131k (Temp)</span><span id=\"v-temp\">" + esc(s.temperature != null ? s.temperature : 0.8) + "</span></label>" +
      "      <input type=\"range\" class=\"mc-lms-range\" id=\"f-temp\" min=\"0.1\" max=\"1.5\" step=\"0.02\" value=\"" + esc(s.temperature != null ? s.temperature : 0.8) + "\">" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label><span>Top-P</span><span id=\"v-topp\">" + esc(s.top_p != null ? s.top_p : 0.9) + "</span></label>" +
      "      <input type=\"range\" class=\"mc-lms-range\" id=\"f-topp\" min=\"0.1\" max=\"1.0\" step=\"0.05\" value=\"" + esc(s.top_p != null ? s.top_p : 0.9) + "\">" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-sec-divider\"><span>Y\u00f6netmen, Yarat\u0131c\u0131l\u0131k &amp; Kesin Kuralc\u0131l\u0131k</span></div>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Emir Kesinli\u011fi</label>" +
      "      <select class=\"mc-lms-select\" id=\"f-strictness\">" +
      "        <option value=\"ironclad\"" + ((s.rp_strictness || "ironclad") === "ironclad" ? " selected" : "") + ">Mutlak Zorunluluk (S\u0131f\u0131r Esneklik)</option>" +
      "        <option value=\"strict\"" + (s.rp_strictness === "strict" ? " selected" : "") + ">S\u0131k\u0131 Kuralc\u0131</option>" +
      "        <option value=\"balanced\"" + (s.rp_strictness === "balanced" ? " selected" : "") + ">Standart</option>" +
      "      </select>" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>\u0130\u00e7erik Modu</label>" +
      "      <select class=\"mc-lms-select\" id=\"f-content\">" +
      "        <option value=\"uncensored_nsfw\"" + ((s.rp_content_mode || "uncensored_nsfw") === "uncensored_nsfw" ? " selected" : "") + ">Mutlak Sans\u00fcrs\u00fcz / NSFW (+18)</option>" +
      "        <option value=\"mature_drama\"" + (s.rp_content_mode === "mature_drama" ? " selected" : "") + ">Yeti\u015fkin &amp; Sert Drama</option>" +
      "        <option value=\"sfw\"" + (s.rp_content_mode === "sfw" ? " selected" : "") + ">Standart (SFW)</option>" +
      "      </select>" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Bak\u0131\u015f A\u00e7\u0131s\u0131</label>" +
      "      <select class=\"mc-lms-select\" id=\"f-pov\">" +
      "        <option value=\"3rd_person\"" + ((s.rp_pov || "3rd_person") === "3rd_person" ? " selected" : "") + ">3. Ki\u015fi Roman (Zorunlu)</option>" +
      "        <option value=\"1st_person\"" + (s.rp_pov === "1st_person" ? " selected" : "") + ">1. Ki\u015fi Ben Dili (Zorunlu)</option>" +
      "        <option value=\"script\"" + (s.rp_pov === "script" ? " selected" : "") + ">Senaryo / Tiyatro</option>" +
      "      </select>" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Bi\u00e7im (* ve \")</label>" +
      "      <select class=\"mc-lms-select\" id=\"f-fmt\">" +
      "        <option value=\"spicychat_strict\"" + ((s.rp_formatting_mode || "spicychat_strict") === "spicychat_strict" ? " selected" : "") + ">Meirchat Kesin (* ve \")</option>" +
      "        <option value=\"free\"" + (s.rp_formatting_mode === "free" ? " selected" : "") + ">Serbest Bi\u00e7im</option>" +
      "      </select>" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Anlat\u0131m \u00dcslubu</label>" +
      "      <select class=\"mc-lms-select\" id=\"f-style\">" +
      "        <option value=\"cinematic_raw\"" + ((s.rp_narrative_style || "cinematic_raw") === "cinematic_raw" ? " selected" : "") + ">Sinematik &amp; Ham Ger\u00e7ek\u00e7i</option>" +
      "        <option value=\"literary_deep\"" + (s.rp_narrative_style === "literary_deep" ? " selected" : "") + ">Edebi &amp; Psikolojik Derinlik</option>" +
      "        <option value=\"dark_intense\"" + (s.rp_narrative_style === "dark_intense" ? " selected" : "") + ">Karanl\u0131k, Gerilimli &amp; Tutkulu</option>" +
      "        <option value=\"natural_vivid\"" + (s.rp_narrative_style === "natural_vivid" ? " selected" : "") + ">Do\u011fal &amp; Canl\u0131 Ak\u0131\u015f</option>" +
      "      </select>" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Duygu &amp; Duyu Yo\u011funlu\u011fu</label>" +
      "      <select class=\"mc-lms-select\" id=\"f-emotion\">" +
      "        <option value=\"visceral\"" + ((s.rp_emotion_depth || "visceral") === "visceral" ? " selected" : "") + ">\u00c7arp\u0131c\u0131 &amp; Ham Duyu</option>" +
      "        <option value=\"high\"" + (s.rp_emotion_depth === "high" ? " selected" : "") + ">Yo\u011fun Duygu &amp; Beden Dili</option>" +
      "        <option value=\"balanced\"" + (s.rp_emotion_depth === "balanced" ? " selected" : "") + ">Dengeli &amp; Ger\u00e7ek\u00e7i</option>" +
      "        <option value=\"concise\"" + (s.rp_emotion_depth === "concise" ? " selected" : "") + ">Keskin &amp; \u00d6z</option>" +
      "      </select>" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Sahne Temposu</label>" +
      "      <select class=\"mc-lms-select\" id=\"f-pacing\">" +
      "        <option value=\"proactive\"" + ((s.rp_pacing || "proactive") === "proactive" ? " selected" : "") + ">Proaktif (Hamle Yap &amp; \u0130lerlet)</option>" +
      "        <option value=\"slow_burn\"" + (s.rp_pacing === "slow_burn" ? " selected" : "") + ">Derin T\u0131rman\u0131\u015f (Slow-Burn)</option>" +
      "        <option value=\"dynamic_fast\"" + (s.rp_pacing === "dynamic_fast" ? " selected" : "") + ">H\u0131zl\u0131 &amp; \u00c7arp\u0131c\u0131 Tempo</option>" +
      "      </select>" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Diyalog Keskinli\u011fi</label>" +
      "      <select class=\"mc-lms-select\" id=\"f-dialogue\">" +
      "        <option value=\"sharp_authentic\"" + ((s.rp_dialogue_style || "sharp_authentic") === "sharp_authentic" ? " selected" : "") + ">Keskin, \u00d6zg\u00fcn &amp; Ger\u00e7ek\u00e7i</option>" +
      "        <option value=\"subtext_heavy\"" + (s.rp_dialogue_style === "subtext_heavy" ? " selected" : "") + ">Alt Metinli &amp; \u0130mal\u0131</option>" +
      "        <option value=\"bold_direct\"" + (s.rp_dialogue_style === "bold_direct" ? " selected" : "") + ">Cesur, A\u00e7\u0131k &amp; Filtresiz</option>" +
      "      </select>" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-field\" style=\"margin-top:2px;\">" +
      "    <label><span>Diyalog / Anlat\u0131m Dengesi</span><span class=\"mc-lms-tag green\">Konu\u015fma Oran\u0131</span></label>" +
      "    <select class=\"mc-lms-select\" id=\"f-dialratio\">" +
      "      <option value=\"dialogue_pure\"" + (s.rp_dialogue_ratio === "dialogue_pure" ? " selected" : "") + ">Saf Diyalog / Mesajla\u015fma (%90 Konu\u015fma / %10 Mini Jest)</option>" +
      "      <option value=\"dialogue_max\"" + (s.rp_dialogue_ratio === "dialogue_max" ? " selected" : "") + ">\u00c7ok Y\u00fcksek Diyalog (%80 Konu\u015fma / %20 K\u0131sa Anlat\u0131m)</option>" +
      "      <option value=\"cinematic_script\"" + (s.rp_dialogue_ratio === "cinematic_script" ? " selected" : "") + ">Sinematik Senaryo Ritmi (%75 H\u0131zl\u0131 Diyalog / %25 Keskin Aksiyon)</option>" +
      "      <option value=\"dialogue_heavy\"" + ((s.rp_dialogue_ratio || "dialogue_heavy") === "dialogue_heavy" ? " selected" : "") + ">Diyalog A\u011f\u0131rl\u0131kl\u0131 (%65 Konu\u015fma / %35 K\u0131sa Anlat\u0131m) \u2014 \u00d6nerilen</option>" +
      "      <option value=\"dialogue_slight\"" + (s.rp_dialogue_ratio === "dialogue_slight" ? " selected" : "") + ">Hafif Diyalog A\u011f\u0131rl\u0131kl\u0131 (%60 Konu\u015fma / %40 Anlat\u0131m)</option>" +
      "      <option value=\"balanced\"" + (s.rp_dialogue_ratio === "balanced" ? " selected" : "") + ">Tam Dengeli (%50 Konu\u015fma / %50 Anlat\u0131m)</option>" +
      "      <option value=\"adaptive\"" + (s.rp_dialogue_ratio === "adaptive" ? " selected" : "") + ">Sahneye G\u00f6re Dinamik (Sohbet %70 / Aksiyon &amp; Tutku %50-%50)</option>" +
      "      <option value=\"narration_slight\"" + (s.rp_dialogue_ratio === "narration_slight" ? " selected" : "") + ">Hafif Anlat\u0131m A\u011f\u0131rl\u0131kl\u0131 (%40 Konu\u015fma / %60 Anlat\u0131m)</option>" +
      "      <option value=\"narration_heavy\"" + (s.rp_dialogue_ratio === "narration_heavy" ? " selected" : "") + ">Anlat\u0131m / Roman A\u011f\u0131rl\u0131kl\u0131 (%30 Konu\u015fma / %70 Anlat\u0131m)</option>" +
      "      <option value=\"narration_deep\"" + (s.rp_dialogue_ratio === "narration_deep" ? " selected" : "") + ">Derin Roman / Edebi Anlat\u0131m (%20 Konu\u015fma / %80 Anlat\u0131m)</option>" +
      "    </select>" +
      "  </div>" +
      "  <div style=\"display:flex;gap:8px;margin-top:4px;\">" +
      "    <button type=\"button\" class=\"mc-lms-btn primary\" id=\"mc-lms-save-settings\" style=\"flex:1;padding:9px;\">Kesin Emirleri Kaydet</button>" +
      "    <button type=\"button\" class=\"mc-lms-btn\" id=\"mc-rp-reset-btn\">S\u0131f\u0131rla</button>" +
      "  </div>" +
      "</div>" +

      "<details class=\"mc-rp-details\" id=\"mc-rules-details\"" + (rulesOpen ? " open" : "") + ">" +
      "  <summary><span>Zorunlu LLM Kurallar\u0131 &amp; \u015eartlar</span><span class=\"mc-lms-tag blue\">" + esc(activeRuleCount) + "/" + esc(rules.length) + " Zorunlu</span></summary>" +
      "  <div class=\"mc-rule-list\" style=\"margin-top:8px;\">" + (rulesHtml || "<div style=\"font-size:12px;color:#9ca3af;\">Hen\u00fcz kural yok.</div>") + "</div>" +
      "  " + addRuleHtml +
      "</details>" +

      "<details class=\"mc-rp-details\" id=\"mc-adv-details\"" + (state.advOpen ? " open" : "") + ">" +
      "  <summary><span>Geli\u015fmi\u015f Kuralc\u0131l\u0131k, Haf\u0131za &amp; Kesin Emirler</span><span style=\"font-size:11px;color:#9ca3af;\">A\u00e7 / Kapat</span></summary>" +
      "  <div class=\"mc-sec-divider\" style=\"margin-top:10px;\"><span>\u00d6rnekleme &amp; Haf\u0131za Penceresi</span></div>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\">" +
      "      <label><span>Top-K (Colab / OR / Horde)</span><span id=\"v-topk\">" + esc(s.top_k != null ? s.top_k : 40) + "</span></label>" +
      "      <input type=\"range\" class=\"mc-lms-range\" id=\"f-topk\" min=\"0\" max=\"150\" step=\"5\" value=\"" + esc(s.top_k != null ? s.top_k : 40) + "\">" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label><span>Tekrar Cezas\u0131</span><span id=\"v-rep\">" + esc(s.repeat_penalty != null ? s.repeat_penalty : 1.12) + "</span></label>" +
      "      <input type=\"range\" class=\"mc-lms-range\" id=\"f-rep\" min=\"1.0\" max=\"1.5\" step=\"0.02\" value=\"" + esc(s.repeat_penalty != null ? s.repeat_penalty : 1.12) + "\">" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label><span>Aktif Sohbet Haf\u0131zas\u0131 (Son Mesaj)</span><span id=\"v-histwin\">" + esc(s.history_window_messages || 32) + "</span></label>" +
      "    <input type=\"range\" class=\"mc-lms-range\" id=\"f-histwin\" min=\"8\" max=\"64\" step=\"2\" value=\"" + esc(s.history_window_messages || 32) + "\">" +
      "  </div>" +
      "  <div class=\"mc-sec-divider\"><span>Kesin Kuralc\u0131l\u0131k &amp; \u0130taat Kilitleri (Opsiyonsuz)</span></div>" +
      "  <div class=\"mc-strict-box\">" +
      "    <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-depth0\"" + (s.rp_depth0_lock !== false ? " checked" : "") + "> <span><strong>Her turda Depth-0 emir kilidi:</strong> Kesin kurallar\u0131 her mesaj\u0131n sonuna tekrar kilitler (sapmay\u0131 engeller)</span></label>" +
      "    <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-anticliche\"" + (s.rp_anti_cliche !== false ? " checked" : "") + "> <span><strong>Kli\u015fe &amp; tekrar yasa\u011f\u0131:</strong> Bayat LLM kal\u0131plar\u0131n\u0131, papa\u011fan tekrar\u0131n\u0131 ve zorlama soru sonlar\u0131n\u0131 yasaklar</span></label>" +
      "    <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-showdont\"" + (s.rp_show_dont_tell !== false ? " checked" : "") + "> <span><strong>G\u00f6ster, s\u00f6yleme (Show Don\u0027t Tell):</strong> Kuru duygu etiketi yerine somut bak\u0131\u015f, nefes ve beden dili zorunlulu\u011fu</span></label>" +
      "    <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-agency\"" + (s.rp_enforce_character_agency !== false ? " checked" : "") + "> <span><strong>Karakter ki\u015fili\u011fi, g\u00f6r\u00fcn\u00fc\u015f &amp; /cmd kilidi:</strong> Kart ve Lorebook\u0027taki g\u00f6r\u00fcn\u00fc\u015f/tav\u0131rlara %100 sad\u0131k kal\u0131r; /cmd komutu verilmedik\u00e7e durduk yere asile\u015fme veya inatla\u015fma yapmaz</span></label>" +
      "    <label class=\"mc-lms-check\" style=\"margin-bottom:0;\"><input type=\"checkbox\" id=\"f-norush\"" + (s.rp_no_rushing !== false ? " checked" : "") + "> <span><strong>Sahne atlamama:</strong> \u0130zinsiz zaman s\u0131\u00e7ramas\u0131 ve sahne \u00f6zetlemeyi kesinlikle yasaklar</span></label>" +
      "  </div>" +
      "  <div class=\"mc-sec-divider\"><span>Dil, Haf\u0131za &amp; D\u00fcnya Sistemleri</span></div>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-tr-strict\"" + (s.rp_turkish_strict !== false ? " checked" : "") + "> <span>Kusursuz ve saf T\u00fcrk\u00e7e zorunlulu\u011fu</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-norm-fmt\"" + (s.rp_normalize_formatting !== false ? " checked" : "") + "> <span>Otomatik * ve \" bi\u00e7im d\u00fczenleyici</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-hidethink\"" + (s.hide_thinking !== false ? " checked" : "") + "> <span>Model d\u00fc\u015f\u00fcnme bloklar\u0131n\u0131 (&lt;think&gt;) gizle</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-ltmem\"" + (s.enable_long_term_memory !== false ? " checked" : "") + "> <span>Uzun vadeli haf\u0131za (Memory Manager)</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-automem\"" + (s.auto_memory_extract !== false ? " checked" : "") + "> <span>Otomatik haf\u0131za (Auto-Memory) \u00e7\u0131kar</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-autosum\"" + (s.auto_rolling_summary !== false ? " checked" : "") + "> <span>Eski mesajlar\u0131 otomatik \u00f6zetle</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-lore\"" + (s.enable_lorebook !== false ? " checked" : "") + "> <span>Lorebook kay\u0131tlar\u0131n\u0131 otomatik enjekte et</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-rb\"" + (s.enable_rulebook !== false ? " checked" : "") + "> <span>Rulebook kurallar\u0131n\u0131 ve saya\u00e7lar\u0131n\u0131 aktar</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-rbupd\"" + (s.rulebook_auto_update !== false ? " checked" : "") + "> <span>Her turda Rulebook saya\u00e7lar\u0131n\u0131 canl\u0131 g\u00fcncelle</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-fewshot-en\"" + (s.rp_enable_few_shot !== false ? " checked" : "") + "> <span>Zorunlu \u00fcslup &amp; bi\u00e7im referans\u0131n\u0131 (Few-Shot) uygula</span></label>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label>Zorunlu \u00dcslup Referans\u0131 (Few-Shot)</label>" +
      "    <textarea class=\"mc-lms-textarea\" id=\"f-fewshot-txt\" style=\"min-height:86px;font-size:12px;\">" + esc(s.rp_few_shot_example || "") + "</textarea>" +
      "  </div>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label><span>Kesin Zorunlu \u00d6zel Emirler</span><span class=\"mc-lms-tag red\">Opsiyonsuz</span></label>" +
      "    <textarea class=\"mc-lms-textarea\" id=\"f-sysprompt\" style=\"min-height:68px;\" placeholder=\"Buraya yazd\u0131\u011f\u0131n\u0131z her emir LLM\u0027e mutlak zorunluluk olarak iletilir...\"></textarea>" +
      "  </div>" +
      "  <button type=\"button\" class=\"mc-lms-btn primary\" id=\"mc-lms-save-adv\" style=\"width:100%;padding:8px;\">Geli\u015fmi\u015f Emirleri Kaydet</button>" +
      "</details>";

    var sysPromptEl = document.getElementById("f-sysprompt");
    if (sysPromptEl) sysPromptEl.value = s.custom_system_prompt || "";

    document.getElementById("gen-goto-conn").addEventListener("click", function () { setActiveTab("connection"); });

    var rulesDet = document.getElementById("mc-rules-details");
    if (rulesDet) rulesDet.addEventListener("toggle", function () { state.rulesOpen = rulesDet.open; });
    var advDet = document.getElementById("mc-adv-details");
    if (advDet) advDet.addEventListener("toggle", function () { state.advOpen = advDet.open; });

    [
      ["f-maxtok", "v-maxtok"],
      ["f-temp", "v-temp"],
      ["f-topp", "v-topp"],
      ["f-topk", "v-topk"],
      ["f-histwin", "v-histwin"],
      ["f-rep", "v-rep"]
    ].forEach(function (pair) {
      var inp = document.getElementById(pair[0]);
      var out = document.getElementById(pair[1]);
      if (inp && out) inp.addEventListener("input", function () { out.textContent = inp.value; });
    });

    function collectSettingsPatch() {
      return {
        context_length: parseInt(document.getElementById("f-ctx").value, 10) || 32768,
        max_tokens: parseInt(document.getElementById("f-maxtok").value, 10) || 700,
        use_custom_max_tokens: true,
        temperature: parseFloat(document.getElementById("f-temp").value),
        top_p: parseFloat(document.getElementById("f-topp").value),
        top_k: parseInt(document.getElementById("f-topk").value, 10),
        repeat_penalty: parseFloat(document.getElementById("f-rep").value),
        history_window_messages: parseInt(document.getElementById("f-histwin").value, 10) || 32,
        rp_strictness: document.getElementById("f-strictness").value,
        rp_narrative_style: document.getElementById("f-style").value,
        rp_pacing: document.getElementById("f-pacing").value,
        rp_dialogue_style: document.getElementById("f-dialogue").value,
        rp_dialogue_ratio: document.getElementById("f-dialratio").value,
        rp_pov: document.getElementById("f-pov").value,
        rp_content_mode: document.getElementById("f-content").value,
        rp_emotion_depth: document.getElementById("f-emotion").value,
        rp_formatting_mode: document.getElementById("f-fmt").value,
        rp_depth0_lock: document.getElementById("f-depth0").checked,
        rp_anti_cliche: document.getElementById("f-anticliche").checked,
        rp_show_dont_tell: document.getElementById("f-showdont").checked,
        rp_enforce_character_agency: document.getElementById("f-agency").checked,
        rp_no_rushing: document.getElementById("f-norush").checked,
        rp_turkish_strict: document.getElementById("f-tr-strict").checked,
        rp_normalize_formatting: document.getElementById("f-norm-fmt").checked,
        rp_enable_few_shot: document.getElementById("f-fewshot-en").checked,
        rp_few_shot_example: document.getElementById("f-fewshot-txt").value,
        hide_thinking: document.getElementById("f-hidethink").checked,
        enable_long_term_memory: document.getElementById("f-ltmem").checked,
        auto_memory_extract: document.getElementById("f-automem").checked,
        auto_rolling_summary: document.getElementById("f-autosum").checked,
        enable_lorebook: document.getElementById("f-lore").checked,
        enable_rulebook: document.getElementById("f-rb").checked,
        rulebook_auto_update: document.getElementById("f-rbupd").checked,
        custom_system_prompt: document.getElementById("f-sysprompt").value
      };
    }

    async function saveGenPatch(patch, okMsg) {
      try {
        var saved = await lmsApi("/settings", "POST", patch);
        syncLocalInferenceStorage(saved);
        showToast(okMsg || "Kesin emirler t\u00fcm motorlar i\u00e7in kaydedildi!", "ok");
        await refreshStatus(false);
      } catch (e) {
        showToast("Kaydetme hatas\u0131: " + e.message, "err");
      }
    }

    document.getElementById("mc-lms-save-settings").addEventListener("click", function () {
      var patch = collectSettingsPatch();
      saveGenPatch(patch, "Kesin emirler & RP ayarlar\u0131 t\u00fcm 6 motor i\u00e7in kaydedildi!");
    });

    document.getElementById("mc-lms-save-adv").addEventListener("click", function () {
      var patch = collectSettingsPatch();
      saveGenPatch(patch, "Geli\u015fmi\u015f kuralc\u0131l\u0131k ve kesin emirler kaydedildi!");
    });

    document.getElementById("mc-rp-reset-btn").addEventListener("click", async function () {
      try {
        var saved = await lmsApi("/rp-reset", "POST", {});
        syncLocalInferenceStorage(saved);
        showToast("Varsay\u0131lan mutlak zorunlu RP ayarlar\u0131na d\u00f6n\u00fcld\u00fc.", "ok");
        await refreshStatus(false);
      } catch (e) {
        showToast("S\u0131f\u0131rlama hatas\u0131: " + e.message, "err");
      }
    });

    document.getElementById("rp-pre-default").addEventListener("click", function () {
      saveGenPatch({
        rp_strictness: "ironclad", rp_narrative_style: "cinematic_raw", rp_pacing: "proactive", rp_dialogue_style: "sharp_authentic", rp_dialogue_ratio: "dialogue_heavy",
        rp_pov: "3rd_person", rp_content_mode: "uncensored_nsfw", rp_emotion_depth: "visceral",
        rp_formatting_mode: "spicychat_strict", rp_anti_cliche: true, rp_show_dont_tell: true,
        rp_enforce_character_agency: true, rp_no_rushing: true, rp_depth0_lock: true,
        rp_turkish_strict: true, rp_normalize_formatting: true, rp_enable_few_shot: true,
        temperature: 0.8, top_p: 0.9, repeat_penalty: 1.12, max_tokens: 700, context_length: 32768
      }, "Profil uyguland\u0131: Mutlak Sans\u00fcrs\u00fcz TR!");
    });

    document.getElementById("rp-pre-dark").addEventListener("click", function () {
      saveGenPatch({
        rp_strictness: "ironclad", rp_narrative_style: "dark_intense", rp_pacing: "slow_burn", rp_dialogue_style: "subtext_heavy", rp_dialogue_ratio: "balanced",
        rp_pov: "3rd_person", rp_content_mode: "uncensored_nsfw", rp_emotion_depth: "visceral",
        rp_formatting_mode: "spicychat_strict", rp_anti_cliche: true, rp_show_dont_tell: true,
        rp_enforce_character_agency: true, rp_no_rushing: true, rp_depth0_lock: true,
        rp_turkish_strict: true, rp_normalize_formatting: true, rp_enable_few_shot: true,
        temperature: 0.86, top_p: 0.92, repeat_penalty: 1.14, max_tokens: 900, context_length: 65536
      }, "Profil uyguland\u0131: Karanl\u0131k & Gerilim!");
    });

    document.getElementById("rp-pre-novel").addEventListener("click", function () {
      saveGenPatch({
        rp_strictness: "ironclad", rp_narrative_style: "literary_deep", rp_pacing: "slow_burn", rp_dialogue_style: "sharp_authentic", rp_dialogue_ratio: "narration_heavy",
        rp_pov: "3rd_person", rp_content_mode: "uncensored_nsfw", rp_emotion_depth: "visceral",
        rp_formatting_mode: "spicychat_strict", rp_anti_cliche: true, rp_show_dont_tell: true,
        rp_enforce_character_agency: true, rp_no_rushing: true, rp_depth0_lock: true,
        rp_turkish_strict: true, rp_normalize_formatting: true, rp_enable_few_shot: true,
        temperature: 0.85, top_p: 0.92, repeat_penalty: 1.12, max_tokens: 1200, context_length: 65536
      }, "Profil uyguland\u0131: Edebi Roman (Derin)!");
    });

    document.getElementById("rp-pre-fast").addEventListener("click", function () {
      saveGenPatch({
        rp_strictness: "ironclad", rp_narrative_style: "natural_vivid", rp_pacing: "dynamic_fast", rp_dialogue_style: "bold_direct", rp_dialogue_ratio: "dialogue_max",
        rp_pov: "3rd_person", rp_content_mode: "uncensored_nsfw", rp_emotion_depth: "concise",
        rp_formatting_mode: "spicychat_strict", rp_anti_cliche: true, rp_show_dont_tell: true,
        rp_enforce_character_agency: true, rp_no_rushing: true, rp_depth0_lock: true,
        rp_turkish_strict: true, rp_normalize_formatting: true, rp_enable_few_shot: false,
        temperature: 0.74, top_p: 0.88, repeat_penalty: 1.1, max_tokens: 420, context_length: 32768
      }, "Profil uyguland\u0131: H\u0131zl\u0131 & Keskin!");
    });

    async function saveRulesArray(nextRules, msg) {
      try {
        var saved = await lmsApi("/settings", "POST", { rp_rules: nextRules });
        if (state.status) state.status.settings = saved;
        showToast(msg || "Kurallar g\u00fcncellendi.", "ok");
        await refreshStatus(false);
      } catch (e) {
        showToast("Kural hatas\u0131: " + e.message, "err");
      }
    }

    body.querySelectorAll(".mc-rule-toggle").forEach(function (cb) {
      cb.addEventListener("change", function () {
        var rid = cb.getAttribute("data-id");
        var next = rules.map(function (item) {
          return item.id === rid ? Object.assign({}, item, { enabled: cb.checked }) : item;
        });
        saveRulesArray(next, cb.checked ? "Kural etkinle\u015ftirildi." : "Kural devre d\u0131\u015f\u0131.");
      });
    });

    body.querySelectorAll(".mc-rule-edit").forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.addingRule = false;
        state.rulesOpen = true;
        state.editingRuleId = btn.getAttribute("data-id");
        renderDrawerBody();
      });
    });

    body.querySelectorAll(".mc-rule-del").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var rid = btn.getAttribute("data-id");
        saveRulesArray(rules.filter(function (item) { return item.id !== rid; }), "Kural silindi.");
      });
    });

    var edScope = document.getElementById("ed-rule-scope");
    var edCustom = document.getElementById("ed-rule-custom-scope");
    if (edScope && edCustom) {
      edScope.addEventListener("change", function () {
        edCustom.style.display = edScope.value === "__custom__" ? "block" : "none";
      });
    }
    var edCancel = document.getElementById("ed-rule-cancel");
    if (edCancel) edCancel.addEventListener("click", function () { state.editingRuleId = null; renderDrawerBody(); });
    var edSave = document.getElementById("ed-rule-save");
    if (edSave) {
      edSave.addEventListener("click", function () {
        var rid = edSave.getAttribute("data-id");
        var ttl = document.getElementById("ed-rule-title").value.trim();
        var txt = document.getElementById("ed-rule-text").value.trim();
        var sc = edScope.value === "__custom__" ? (edCustom.value.trim() || "all") : edScope.value;
        if (!txt) { showToast("Kural metni bo\u015f olamaz.", "err"); return; }
        var next = rules.map(function (item) {
          return item.id === rid ? Object.assign({}, item, { title: ttl || txt.slice(0, 40), text: txt, scope: sc }) : item;
        });
        state.editingRuleId = null;
        saveRulesArray(next, "Kural g\u00fcncellendi!");
      });
    }

    var openAddBtn = document.getElementById("mc-add-rule-open");
    if (openAddBtn) {
      openAddBtn.addEventListener("click", function () {
        state.editingRuleId = null;
        state.rulesOpen = true;
        state.addingRule = true;
        renderDrawerBody();
      });
    }
    var newScope = document.getElementById("new-rule-scope");
    var newCustom = document.getElementById("new-rule-custom-scope");
    if (newScope && newCustom) {
      newScope.addEventListener("change", function () {
        newCustom.style.display = newScope.value === "__custom__" ? "block" : "none";
      });
    }
    var newCancel = document.getElementById("new-rule-cancel");
    if (newCancel) newCancel.addEventListener("click", function () { state.addingRule = false; renderDrawerBody(); });
    var newSave = document.getElementById("new-rule-save");
    if (newSave) {
      newSave.addEventListener("click", function () {
        var ttl = document.getElementById("new-rule-title").value.trim();
        var txt = document.getElementById("new-rule-text").value.trim();
        var sc = newScope.value === "__custom__" ? (newCustom.value.trim() || "all") : newScope.value;
        if (!txt) { showToast("L\u00fctfen kural metni girin.", "err"); return; }
        var next = rules.concat([{ id: "rule-" + Date.now(), title: ttl || txt.slice(0, 40), text: txt, enabled: true, scope: sc }]);
        state.addingRule = false;
        saveRulesArray(next, "Yeni kural eklendi!");
      });
    }
  }

  /* ==================== TAB 3: SYSTEM, CLOUD BACKUP & LIVE LOGS ==================== */
  // Keep the pending file in memory only. Never save a backup in browser storage.
  var transfer = { selected: "", pending: null, busy: false, sequence: 0 };

  function resetTransfer() {
    transfer.sequence++;
    transfer.pending = null;
    transfer.busy = false;
  }

  function transferCard() {
    return `<section class="mc-lms-card mc-transfer" aria-labelledby="mc-transfer-title">
      <div class="mc-transfer-heading">
        <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
          <path d="M3 7h17l-4-4m4 4-4 4M21 17H4l4 4m-4-4 4-4"/>
        </svg>
        <h3 id="mc-transfer-title">Sohbet aktarımı</h3>
      </div>
      <p>Tek bir sohbeti hafızası, psikolojisi, dünya durumu, bağlı kitapları ve görselleriyle taşı. Diğer sohbetler korunur.</p>
      <select class="mc-lms-select" id="mc-chat-select" aria-label="Aktarılacak sohbet" disabled>
        <option>Sohbetler yükleniyor…</option>
      </select>
      <div class="mc-transfer-actions">
        <button type="button" class="mc-lms-btn primary" id="mc-chat-download" disabled>Sohbeti indir</button>
        <button type="button" class="mc-lms-btn" id="mc-chat-import">Sohbet ekle</button>
        <input type="file" id="mc-chat-file" accept=".json,application/json" hidden>
      </div>
      <div class="mc-transfer-preview" id="mc-chat-preview" aria-live="polite"></div>
    </section>`;
  }

  function chatLabel(row) {
    var title = row.character;
    if (row.label && row.label !== title) title += " · " + row.label;
    var when = row.updated ? new Date(row.updated).toLocaleString("tr-TR", {
      day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit"
    }) : "";
    return [title, when, row.messages + " mesaj"].filter(Boolean).join(" · ");
  }

  function previewHtml(job) {
    var p = job.preview;
    if (!p) return '<p role="status">' + esc(job.status) + '</p>';
    var confirm = job.single ? "Sohbeti ekle" : "Tüm verileri değiştir";
    var html;
    if (job.single) {
      html = "<strong>" + esc(chatLabel(p)) + "</strong><p>" + p.memories + " hafıza · " +
        p.rulebooks + " kural kitabı · " + p.lorebooks + " bilgi kitabı · " + p.images + " görsel</p>";
      if (p.mode === "duplicate") {
        html += "<p>Bu sohbet zaten kayıtlı. İkinci bir kopya eklenmeyecek.</p>";
        confirm = "";
      } else {
        if (p.mode === "copy") {
          html += "<p>Aynı sohbet bu cihazda farklı ilerlemiş. Gelen sürüm ayrı bir kayıt olarak eklenecek.</p>";
          confirm = "Ayrı kayıt ekle";
        }
        if (p.reused) html += "<p>Farklı olan " + p.reused + " karakter, persona veya kitap kaydında bu cihazdaki sürüm kullanılacak.</p>";
        if (p.missing) html += '<p class="mc-transfer-warning">' + p.missing + " görsel bulunamadı.</p>";
      }
    } else {
      html = "<strong>" + esc(job.name) + "</strong>" +
        '<table><thead><tr><th>Kayıt</th><th>Cihazda</th><th>Yedekte</th></tr></thead><tbody>' +
        [["conversations", "Sohbet"], ["custom_characters", "Karakter"], ["personas", "Persona"],
         ["rulebooks", "Kural kitabı"], ["lorebooks", "Bilgi kitabı"]].map(function (pair) {
          return "<tr><th>" + pair[1] + "</th><td>" + p.current[pair[0]] + "</td><td>" + p.incoming[pair[0]] + "</td></tr>";
        }).join("") + "</tbody></table>" +
        '<p class="mc-transfer-warning">Mevcut sohbetler, karakterler ve ayarlar yedekle değiştirilecek. Yedekte olmayan kayıtlar silinecek. API anahtarların ve bağlantı adreslerin korunacak.</p>';
    }
    var lock = transfer.busy ? " disabled" : "";
    return html + '<div class="mc-transfer-actions">' +
      '<button type="button" class="mc-lms-btn" data-action="cancel"' + lock + '>' + (confirm ? "Vazgeç" : "Kapat") + '</button>' +
      (confirm ? '<button type="button" class="mc-lms-btn ' + (job.single ? 'primary' : 'danger') +
        '" data-action="accept"' + lock + '>' + (transfer.busy ? "Kaydediliyor…" : confirm) + '</button>' : "") + "</div>";
  }

  function updatePreview() {
    var job = transfer.pending;
    var chat = document.getElementById("mc-chat-preview");
    var full = document.getElementById("mc-backup-preview");
    if (!chat || !full) return;
    chat.innerHTML = full.innerHTML = "";
    var box = job && (job.single ? chat : full);
    if (!box) return;
    box.innerHTML = previewHtml(job);
    var cancel = box.querySelector('[data-action="cancel"]');
    var accept = box.querySelector('[data-action="accept"]');
    if (cancel) cancel.onclick = function () { resetTransfer(); updatePreview(); };
    if (accept) accept.onclick = function () { saveTransfer(job); };
  }

  async function sendTransfer(job, commit) {
    var path = "/__local_lms/backup/" + (job.single ? "chat/" : "") + (commit ? "import" : "preview");
    var headers = { "Content-Type": "application/json" };
    if (commit) headers["X-Meirchat-Confirm"] = job.token;
    var reply = await fetch(path, {method: "POST", headers: headers, body: job.file});
    var result = await reply.json();
    if (!reply.ok || !result.ok) throw new Error(result.error || "İşlem tamamlanamadı.");
    return result;
  }

  function bindFilePicker(button, input, single) {
    button.onclick = function () { if (!transfer.busy) input.click(); };
    input.onchange = async function () {
      var file = input.files && input.files[0];
      input.value = "";
      if (!file || transfer.busy) return;
      resetTransfer();
      var seq = transfer.sequence;
      var job = {file: file, name: file.name, single: single, status: "Dosya kontrol ediliyor…"};
      transfer.pending = job;
      updatePreview();
      try {
        if (single && file.size > 32 * 1024 * 1024) throw new Error("Sohbet dosyası 32 MB sınırını aşıyor.");
        var result = await sendTransfer(job, false);
        if (seq !== transfer.sequence) return;
        job.preview = result.preview;
        job.token = result.confirmation;
      } catch (e) {
        if (seq !== transfer.sequence) return;
        job.file = null;
        job.status = e.message;
      }
      updatePreview();
      var el = document.getElementById(single ? "mc-chat-preview" : "mc-backup-preview");
      if (el) el.scrollIntoView({block: "nearest"});
    };
  }

  async function saveTransfer(job) {
    if (transfer.busy || job !== transfer.pending) return;
    transfer.busy = true;
    updatePreview();
    try {
      await sendTransfer(job, true);
      resetTransfer();
      showToast(job.single ? "Sohbet eklendi. Karakterin kayıtlı sohbetlerinden açabilirsin." : "Tam yedek geri yüklendi.", "ok");
      document.getElementById("mc-lms-body").scrollTop = 0;
      setTimeout(function () { window.location.reload(); }, 1600);
    } catch (e) {
      resetTransfer();
      transfer.pending = {single: job.single, status: e.message};
      updatePreview();
    }
  }

  function bindTransfer() {
    var select = document.getElementById("mc-chat-select");
    var download = document.getElementById("mc-chat-download");
    bindFilePicker(document.getElementById("mc-chat-import"), document.getElementById("mc-chat-file"), true);
    bindFilePicker(document.getElementById("mc-backup-import-btn"), document.getElementById("mc-backup-file-inp"), false);
    updatePreview();
    select.onchange = function () { transfer.selected = select.value; };
    lmsApi("/backup/chats").then(function (result) {
      if (!select.isConnected) return;
      var rows = result.chats;
      select.options.length = 0;
      if (!rows.length) { select.add(new Option("Henüz sohbet yok", "")); return; }
      rows.forEach(function (row) { select.add(new Option(chatLabel(row), row.id)); });
      if (rows.some(function (row) { return row.id === transfer.selected; })) select.value = transfer.selected;
      select.disabled = download.disabled = false;
    }).catch(function () { select.options[0].text = "Sohbet listesi alınamadı"; });
    download.onclick = async function () {
      if (!select.value || transfer.busy) return;
      download.disabled = true;
      download.textContent = "Hazırlanıyor…";
      try {
        var id = select.value;
        var reply = await fetch("/__local_lms/backup/chat?id=" + encodeURIComponent(id));
        if (!reply.ok) throw new Error((await reply.json()).error || "Sohbet indirilemedi.");
        var url = URL.createObjectURL(await reply.blob());
        var a = document.createElement("a");
        a.href = url;
        a.download = "Meirchat-sohbet-" + id.slice(-8) + ".json";
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        setTimeout(function () { URL.revokeObjectURL(url); }, 60000);
      } catch (e) {
        showToast(e.message, "err");
      } finally {
        download.disabled = false;
        download.textContent = "Sohbeti indir";
      }
    };
  }

  function renderSystemTab(body, st, toastHtml) {
    var cfg = getActiveProvCfg(st);
    var curModel = getActiveModelIdentifier(st);
    var logs = (st.logs || []).slice().reverse();
    var logsHtml = logs.length
      ? logs.map(function (l) {
          return "<div class=\"mc-lms-log-line " + esc(l.level) + "\"><span class=\"mc-lms-log-time\">[" + esc(l.time) + "]</span>" + esc(l.message) + "</div>";
        }).join("")
      : "<div class=\"mc-lms-log-line\">Hen\u00fcz kay\u0131t yok.</div>";

    var cs = st.cloud_sync || {};
    var csWarnOnRender = Boolean(cs.is_render && (!cs.enabled || cs.last_error));
    var csBadge = cs.enabled
      ? (cs.last_error
          ? "<span class=\"mc-lms-tag red\">Hata \u00b7 " + esc(cs.repo + "@" + (cs.branch || "meirchat-data")) + "</span>"
          : "<span class=\"mc-lms-tag green\">Aktif \u00b7 " + esc(cs.repo + "@" + (cs.branch || "meirchat-data")) + "</span>")
      : (cs.is_render
          ? "<span class=\"mc-lms-tag red\">KAPALI (Render verileri silinebilir!)</span>"
          : "<span class=\"mc-lms-tag\">Yerel Mod</span>");
    var csLast = cs.last_sync_at
      ? ("Son yedek: " + new Date(cs.last_sync_at * 1000).toLocaleTimeString("tr-TR"))
      : (cs.enabled ? "Her sohbet/de\u011fi\u015fiklikte 2 sn i\u00e7inde otomatik yedeklenir" : (cs.is_render ? "Render \u00fccretsiz disk 15 dk uykuda veya g\u00fcncellemede s\u0131f\u0131rlan\u0131r." : "Manuel JSON yedekleme haz\u0131r"));
    var csWarnBox = csWarnOnRender
      ? ("<div class=\"mc-lms-toast show err\" style=\"margin:0 0 9px;font-size:11.5px;line-height:1.45;\">" +
          (!cs.enabled
            ? ("<strong>Sohbetlerin kal\u0131c\u0131 olmas\u0131 i\u00e7in Render Environment ayar\u0131 eksik:</strong><br>" +
               (!cs.token_configured ? "&bull; <code>MEIRCHAT_SYNC_GITHUB_TOKEN</code> (GitHub Personal Access Token &mdash; <em>Contents: Read and write</em>)<br>" : "") +
               (!cs.repo_configured ? "&bull; <code>MEIRCHAT_SYNC_GITHUB_REPO</code> = <code>meir9/meirchat</code><br>" : "") +
               "Ekleyip kaydetti\u011finizde t\u00fcm telefon &amp; PC sohbetleri otomatik <code>meirchat-data</code> dal\u0131na kaydedilir.")
            : ("<strong>Bulut yedekleme hatas\u0131:</strong> " + esc(cs.last_error))) +
         "</div>")
      : "";

    body.innerHTML =
      toastHtml + transferCard() +
      "<div class=\"mc-lms-card\">" +
      "  <div style=\"display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;\">" +
      "    <div style=\"font-size:12.5px;font-weight:700;color:#f4f4f5;\"><span class=\"mc-lms-dot " + cfg.dot + "\" style=\"margin-right:6px;\"></span>" + esc(cfg.name) + " \u00b7 <span style=\"color:#a5b4fc;\">" + esc(curModel || "-") + "</span></div>" +
      "    <button type=\"button\" class=\"mc-lms-btn\" id=\"mc-logs-refresh\">Yenile</button>" +
      "  </div>" +
      "</div>" +
      "<div class=\"mc-lms-card\">" +
      "  <div class=\"mc-lms-card-label\" style=\"display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;\"><span>Tam yedek</span>" + csBadge + "</div>" +
      "  <div style=\"font-size:11.5px;color:#a1a1aa;margin-bottom:9px;\">" + esc(csLast) + (cs.last_error && !csWarnOnRender ? (" \u00b7 <span style=\"color:#fca5a5;\">" + esc(cs.last_error) + "</span>") : "") + "</div>" +
      csWarnBox +
      '<p class="mc-backup-hint">Tüm sohbetleri, karakterleri ve ayarları tek JSON dosyasına kaydet. Görsel dosyaları ve API anahtarları dahil edilmez.</p>' +
      "  <div style=\"display:flex;gap:7px;flex-wrap:wrap;\">" +
      (cs.enabled ? "<button type=\"button\" class=\"mc-lms-btn primary\" id=\"mc-cloud-sync-btn\">\u015eimdi Yedekle</button>" : "") +
      "    <button type=\"button\" class=\"mc-lms-btn\" id=\"mc-backup-export-btn\">Yedek indir</button>" +
      "    <button type=\"button\" class=\"mc-lms-btn\" id=\"mc-backup-import-btn\">Tam yedek seç</button>" +
      "    <input type=\"file\" id=\"mc-backup-file-inp\" accept=\".json,application/json\" style=\"display:none;\">" +
      (st.auth_enabled ? "<button type=\"button\" class=\"mc-lms-btn danger\" id=\"mc-logout-btn\" style=\"margin-left:auto;\">\u00c7\u0131k\u0131\u015f Yap</button>" : "") +
      "  </div>" +
      '<div class="mc-transfer-preview" id="mc-backup-preview" aria-live="polite"></div>' +
      "</div>" +
      "<div class=\"mc-lms-card\">" +
      "  <div class=\"mc-lms-card-label\">Canl\u0131 Sistem G\u00fcnl\u00fc\u011f\u00fc</div>" +
      "  <div class=\"mc-lms-logs\" style=\"max-height:360px;\">" + logsHtml + "</div>" +
      "</div>";

    var refBtn = document.getElementById("mc-logs-refresh");
    if (refBtn) refBtn.addEventListener("click", async function () { await refreshStatus(false); showToast("Yenilendi.", "ok"); });

    var syncBtn = document.getElementById("mc-cloud-sync-btn");
    if (syncBtn) {
      syncBtn.addEventListener("click", async function () {
        state.busy = true;
        showToast("Buluta yedekleniyor...", "info");
        try {
          var res = await lmsApi("/backup/sync", "POST", {});
          showToast((res && res.ok) ? (res.message || "Buluta yedeklendi!") : ((res && res.error) || "Hata"), (res && res.ok) ? "ok" : "err");
        } catch (e) {
          showToast("Yedekleme hatas\u0131: " + e.message, "err");
        } finally {
          state.busy = false;
          await refreshStatus(false);
        }
      });
    }

    var expBtn = document.getElementById("mc-backup-export-btn");
    if (expBtn) expBtn.addEventListener("click", function () { window.location.href = "/__local_lms/backup/export"; });

    bindTransfer();

    var logoutBtn = document.getElementById("mc-logout-btn");
    if (logoutBtn) logoutBtn.addEventListener("click", function () { window.location.href = "/__local_logout"; });
  }

  /* ==================== CHARACTER CREATE / EDIT: TEK vs COK KARAKTERLI ==================== */
  var charModeUi = { loadedFor: "", mode: "single", saving: false };

  function getEditCharIdFromUrl() {
    var m = window.location.pathname.match(/\/(?:chatbot\/edit|edit-character|characters\/edit)\/([0-9a-f-]{36})/i);
    if (m) return m[1];
    var m2 = window.location.pathname.match(/\/characters\/([0-9a-f-]{36})\/edit/i);
    return m2 ? m2[1] : "";
  }

  function setSelectedCharMode(mode, editCharId, badgeEl, persistNow) {
    var norm = mode === "multi" ? "multi" : "single";
    charModeUi.mode = norm;
    window.__meirchatCharMode = norm;
    var card = document.getElementById("mc-char-mode-card");
    if (card) {
      card.querySelectorAll(".mc-cmode-opt").forEach(function (btn) {
        var isAct = btn.getAttribute("data-mode") === norm;
        btn.classList.toggle("active", isAct);
        btn.setAttribute("aria-pressed", isAct ? "true" : "false");
      });
    }
    if (persistNow && editCharId && !charModeUi.saving) {
      charModeUi.saving = true;
      if (badgeEl) { badgeEl.textContent = "Kaydediliyor..."; badgeEl.className = "mc-cmode-badge saving"; }
      fetch("/__local_api/v2/characters/" + encodeURIComponent(editCharId), {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rp_character_mode: norm })
      })
        .then(function (r) {
          if (!r.ok) throw new Error("HTTP " + r.status);
          if (badgeEl) { badgeEl.textContent = "Kaydedildi \u2713"; badgeEl.className = "mc-cmode-badge saved"; }
        })
        .catch(function () {
          if (badgeEl) { badgeEl.textContent = "Kaydetme hatas\u0131"; badgeEl.className = "mc-cmode-badge err"; }
        })
        .finally(function () { charModeUi.saving = false; });
    } else if (badgeEl && !editCharId) {
      badgeEl.textContent = norm === "multi" ? "Se\u00e7ili: \u00c7ok karakterli" : "Se\u00e7ili: Tek karakter";
      badgeEl.className = "mc-cmode-badge";
    }
  }

  function injectCharacterModeSelector() {
    var form = document.querySelector("[data-testid=\"CharacterForm\"]");
    if (!form) {
      if (charModeUi.loadedFor) { charModeUi.loadedFor = ""; window.__meirchatCharMode = ""; }
      return;
    }
    var editCharId = getEditCharIdFromUrl();
    var targetKey = editCharId ? ("edit:" + editCharId) : "create";
    var existing = document.getElementById("mc-char-mode-card");
    if (!existing) {
      var box = document.createElement("div");
      box.id = "mc-char-mode-card";
      box.className = "mc-cmode-card";
      box.innerHTML =
        "<div class=\"mc-cmode-head\">" +
        "  <div>" +
        "    <div class=\"mc-cmode-title\">Karakter Yap\u0131s\u0131 (LLM Davran\u0131\u015f Modu)</div>" +
        "    <div class=\"mc-cmode-sub\">Se\u00e7ti\u011finiz moda g\u00f6re yapay zekan\u0131n hikaye anlat\u0131m\u0131 ve karakter y\u00f6netimi de\u011fi\u015fir.</div>" +
        "  </div>" +
        "  <span class=\"mc-cmode-badge\" id=\"mc-cmode-badge\">Se\u00e7ili: Tek karakter</span>" +
        "</div>" +
        "<div class=\"mc-cmode-grid\">" +
        "  <button type=\"button\" class=\"mc-cmode-opt\" data-mode=\"single\" aria-pressed=\"true\">" +
        "    <div class=\"mc-cmode-opt-top\"><span class=\"mc-cmode-ico\">&#128100;</span><span class=\"mc-cmode-name\">Tek karakter</span><span class=\"mc-cmode-check\">\u2713</span></div>" +
        "    <div class=\"mc-cmode-desc\">1\u0027e 1 odak: LLM yaln\u0131zca bu karakteri canland\u0131r\u0131r; siz istemedik\u00e7e yeni yan karakter eklemez.</div>" +
        "  </button>" +
        "  <button type=\"button\" class=\"mc-cmode-opt\" data-mode=\"multi\" aria-pressed=\"false\">" +
        "    <div class=\"mc-cmode-opt-top\"><span class=\"mc-cmode-ico\">&#128101;</span><span class=\"mc-cmode-name\">\u00c7ok karakterli</span><span class=\"mc-cmode-check\">\u2713</span></div>" +
        "    <div class=\"mc-cmode-desc\">Ya\u015fayan d\u00fcnya: Hikayedeki karakterler ve Lorebook d\u0131\u015f\u0131nda da LLM ak\u0131\u015fa g\u00f6re yeni karakterler ekler.</div>" +
        "  </button>" +
        "</div>";
      var persEl = form.querySelector("[data-testid=\"CharacterForm-PersonalityInput\"]");
      var titleEl = form.querySelector("[data-testid=\"CharacterForm-TitleInput\"]");
      var nameEl = form.querySelector("[data-testid=\"CharacterForm-NameInput\"]");
      var inserted = false;
      if (persEl) {
        var persField = persEl.closest("[data-field-name]") || persEl.parentElement;
        if (persField && persField.parentNode) { persField.parentNode.insertBefore(box, persField); inserted = true; }
      }
      if (!inserted && (titleEl || nameEl)) {
        var refEl = titleEl || nameEl;
        var refField = refEl.closest("[data-field-name]") || refEl.parentElement;
        if (refField && refField.parentNode) { refField.parentNode.insertBefore(box, refField.nextSibling); inserted = true; }
      }
      if (!inserted) form.insertBefore(box, form.firstChild);
      var badgeEl = box.querySelector("#mc-cmode-badge");
      box.querySelectorAll(".mc-cmode-opt").forEach(function (btn) {
        btn.addEventListener("click", function () {
          setSelectedCharMode(btn.getAttribute("data-mode") || "single", getEditCharIdFromUrl(), badgeEl, true);
        });
      });
    }
    if (charModeUi.loadedFor !== targetKey) {
      charModeUi.loadedFor = targetKey;
      var badge = document.getElementById("mc-cmode-badge");
      if (editCharId) {
        setSelectedCharMode(charModeUi.mode, editCharId, badge, false);
        fetch("/__local_api/v2/characters/" + encodeURIComponent(editCharId))
          .then(function (r) { return r.ok ? r.json() : null; })
          .then(function (ch) {
            if (ch && charModeUi.loadedFor === targetKey) {
              var m = ch.rp_character_mode === "multi" ? "multi" : "single";
              setSelectedCharMode(m, editCharId, document.getElementById("mc-cmode-badge"), false);
              var b2 = document.getElementById("mc-cmode-badge");
              if (b2) { b2.textContent = m === "multi" ? "Aktif: \u00c7ok karakterli" : "Aktif: Tek karakter"; b2.className = "mc-cmode-badge"; }
            }
          })
          .catch(function () {});
      } else {
        setSelectedCharMode("single", "", badge, false);
      }
    }
  }

  function hideLegalFooters() {
    try {
      var anchors = document.querySelectorAll(
        "[data-testid=\"Footer-ComplianceLink\"], [data-testid=\"Footer-ComplaintsLink\"], [data-testid=\"Footer-TermsLink\"], [data-testid=\"Footer-PrivacyLink\"]"
      );
      for (var i = 0; i < anchors.length; i++) {
        var el = anchors[i];
        var p = el.parentElement;
        var depth = 0;
        while (p && depth < 6) {
          if (
            p.tagName === "DIV" &&
            p.classList &&
            p.classList.contains("py-6") &&
            p.classList.contains("gap-1.5") &&
            !p.querySelector("main, form, textarea, [data-testid=\"CharacterForm\"]")
          ) {
            if (p.style.display !== "none") {
              p.style.setProperty("display", "none", "important");
            }
            break;
          }
          p = p.parentElement;
          depth++;
        }
      }
      var direct = document.querySelectorAll("[data-testid=\"MinimalFooter\"], [data-testid=\"NavigationListFooter\"]");
      for (var j = 0; j < direct.length; j++) {
        if (direct[j].style.display !== "none") {
          direct[j].style.setProperty("display", "none", "important");
        }
      }
    } catch (e) {}
  }

  function renderAll() {
    renderProviderBar();
    updateIndicators();
    renderDrawerBody();
  }

  function boot() {
    installGenerationSettingsHook();
    injectChromeButtons();
    injectCharacterModeSelector();
    enhanceSpicyChatGenMenuLabels();
    hideLegalFooters();
    refreshStatus(false);
    var obs = new MutationObserver(function () {
      injectChromeButtons();
      injectCharacterModeSelector();
      enhanceSpicyChatGenMenuLabels();
      hideLegalFooters();
    });
    obs.observe(document.documentElement, { childList: true, subtree: true });
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && state.open) closeDrawer();
    });
    setInterval(function () {
      if (!state.busy) refreshStatus(false, true);
    }, 20000);
    window.MeirchatLMStudio = {
      open: openDrawer,
      close: closeDrawer,
      refresh: function () { return refreshStatus(true); }
    };
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
