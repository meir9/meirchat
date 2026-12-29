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
      defaultModel: "koboldcpp/gemma-4-31B-it-heretic",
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
    },
    {
      id: "custom_local", name: "Yerel / Özel API", short: "Yerel", statusKey: "custom_local",
      apiPrefix: "/__local_custom_local", defaultModel: "", isLocal: true,
      dot: "colab", btnClass: "colab-btn", activeBtnClass: "active-colab",
      cardClass: "colab-active-card", rowClass: "is-selected-colab", tagClass: "colab",
      keyLabel: "API anahtarı (isteğe bağlı)", keyPlaceholder: "Boşsa kayıtlı anahtar korunur",
      searchPlaceholder: "Yerel modellerde ara…"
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
    generationDraft: null,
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
    var hasCred = cfg.isTunnel || cfg.isLocal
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
        if (settings.max_tokens != null) localStorage.setItem("inference_max_new_tokens", String(Math.max(64, Math.min(8192, Number(settings.max_tokens) || 650))));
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
      "        <div class=\"mc-lms-sub\" id=\"mc-lms-live-sub\">7 AI motoru \u00b7 Model \u00b7 \u00dcretim &amp; RP</div>" +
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
      refreshTargetCatalog(cfg.id).catch(function (err) { showToast(err.message, "err"); });
    }
  }

  async function refreshTargetCatalog(target) {
    var data = await lmsApi("/models/refresh", "POST", { target: target });
    state.status = data;
    updateIndicators();
    if (state.open) renderAll();
    var provider = getProvData(data, target);
    if (!provider.connected && (provider.last_error || provider.error)) {
      throw new Error(provider.last_error || provider.error);
    }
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
      return pd.connected
        ? "<span class=\"mc-lms-tag oneai\">Ba\u011fl\u0131 \u00b7 " + esc(pd.free_models_count || pd.chat_models_count || 0) + " \u00dccretsiz</span>"
        : "<span class=\"mc-lms-tag amber\">" + esc(oki.error || pd.last_error || "Anahtar kontrol et") + "</span>";
    }
    if (cfg.isLocal) {
      return pd.connected ? "<span class=\"mc-lms-tag green\">Bağlı</span>" :
        "<span class=\"mc-lms-tag amber\">" + esc(pd.error || "Bağlantı bekleniyor") + "</span>";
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
    if (!m.is_chat && !cfg.isLocal) {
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
    var hasKey = pd.has_api_key || Boolean(ps.api_key && String(ps.api_key).trim());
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
      var canPick = cfg.isLocal || cfg.id === "aihorde" || Boolean(m.is_chat);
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
      "      <button type=\"button\" class=\"mc-lms-btn success\" id=\"conn-test-btn\"" + (state.busy ? " disabled" : "") + ">Kayıtlı modeli test et</button>" +
      "      <button type=\"button\" class=\"mc-lms-btn\" id=\"conn-refresh-btn\"" + (state.busy ? " disabled" : "") + ">Yenile</button>" +
      "    </div>" +
      "  </div>" +
      colabQuickHtml +
      (cfg.isLocal ? "<div class=\"mc-lms-field\"><label for=\"conn-local-url\">OpenAI uyumlu API adresi</label>" +
        "<input type=\"url\" class=\"mc-lms-input\" id=\"conn-local-url\" value=\"" + esc(ps.base_url || "") + "\" placeholder=\"http://127.0.0.1:1234/v1\">" +
        "<label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"conn-privacy\"" + (ps.local_privacy_mode ? " checked" : "") +
        ">Sohbeti yalnızca Yerel / Özel API üzerinden gönder</label>" +
        "<small>127.0.0.1, Meirchat sunucusunun çalıştığı cihazı gösterir. Bulut sunucu (Railway/Render) üzerinden evdeki PC’ye bağlanmaz.</small></div>" : "") +
      (st.custom_local && st.custom_local.local_privacy_mode && !cfg.isLocal ?
        "<div class=\"mc-lms-toast show err\">Yerel gizlilik açık. Bulut sohbeti engellendi.</div>" : "") +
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
      "  <details class=\"mc-inline-details\" id=\"conn-failover-details\"" + (state.failoverOpen ? " open" : "") + ">" +
      "    <summary><span>\u00c7apraz Sa\u011flay\u0131c\u0131 Yedek Zinciri</span><span class=\"mc-lms-tag " + ((st.settings && st.settings.provider_fallback_enabled) ? "green" : "amber") + "\">" + ((st.settings && st.settings.provider_fallback_enabled) ? "A\u00e7\u0131k" : "Kapal\u0131") + "</span></summary>" +
      "    <div style=\"margin-top:10px;\">" +
      "      <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"conn-fb-enabled\"" + ((st.settings && st.settings.provider_fallback_enabled) ? " checked" : "") + "> <span>Hata/kesinti durumunda sonraki sa\u011flay\u0131c\u0131ya otomatik ge\u00e7 (en fazla 2 yedek)</span></label>" +
      "      <div id=\"conn-fb-list\" class=\"mc-fb-list\"></div>" +
      "      <button type=\"button\" class=\"mc-lms-btn primary\" id=\"conn-fb-save\" style=\"width:100%;margin-top:8px;\">Yedek Zincirini Kaydet</button>" +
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

    (function bindFailoverCard() {
      var fbDet = document.getElementById("conn-failover-details");
      if (fbDet && fbDet.addEventListener) {
        fbDet.addEventListener("toggle", function () { state.failoverOpen = Boolean(fbDet.open); });
      }
      var listEl = document.getElementById("conn-fb-list");
      var enEl = document.getElementById("conn-fb-enabled");
      var svBtn = document.getElementById("conn-fb-save");
      if (!listEl || !svBtn) return;
      var labels = { colab: "Colab LLM", openrouter: "OpenRouter", nvidia: "NVIDIA NIM", groq: "Console Groq", aihorde: "AI Horde", custom_local: "Yerel / \u00d6zel API" };
      var allIds = ["colab", "openrouter", "nvidia", "groq", "aihorde", "custom_local"];
      var curChain = Array.isArray(st.settings && st.settings.provider_fallback_chain)
        ? st.settings.provider_fallback_chain.filter(function (x) { return labels[x]; })
        : [];
      var order = curChain.concat(allIds.filter(function (x) { return curChain.indexOf(x) === -1; }));
      var checkedMap = {};
      curChain.forEach(function (x) { checkedMap[x] = true; });
      function draw() {
        listEl.innerHTML = order.map(function (id, idx) {
          return '<div class="mc-fb-row">' +
            '<label class="mc-fb-lbl"><input type="checkbox" data-fb-id="' + esc(id) + '"' + (checkedMap[id] ? " checked" : "") + '> ' +
            '<span>' + esc((idx + 1) + ". " + labels[id]) + '</span></label>' +
            '<span class="mc-fb-arrows">' +
            '<button type="button" class="mc-lms-btn" data-fb-mv="up" data-fb-idx="' + idx + '"' + (idx === 0 ? " disabled" : "") + '>\u2191</button>' +
            '<button type="button" class="mc-lms-btn" data-fb-mv="dn" data-fb-idx="' + idx + '"' + (idx === order.length - 1 ? " disabled" : "") + '>\u2193</button>' +
            '</span></div>';
        }).join("");
      }
      draw();
      listEl.addEventListener("change", function (ev) {
        var t = ev && ev.target;
        var id = t && t.getAttribute && t.getAttribute("data-fb-id");
        if (id) checkedMap[id] = Boolean(t.checked);
      });
      listEl.addEventListener("click", function (ev) {
        var t = ev && ev.target;
        var mv = t && t.getAttribute && t.getAttribute("data-fb-mv");
        if (!mv) return;
        var i = Number(t.getAttribute("data-fb-idx"));
        var dir = mv === "up" ? -1 : 1;
        var j = i + dir;
        if (j < 0 || j >= order.length) return;
        var tmp = order[i]; order[i] = order[j]; order[j] = tmp;
        draw();
      });
      svBtn.addEventListener("click", async function () {
        var finalChain = order.filter(function (id) { return checkedMap[id]; }).slice(0, 2);
        try {
          state.failoverOpen = true;
          await lmsApi("/settings", "POST", {
            provider_fallback_enabled: !!(enEl && enEl.checked),
            provider_fallback_chain: finalChain,
          });
          showToast("Yedek zinciri kaydedildi.", "ok");
          await refreshStatus(false);
        } catch (e) {
          showToast("Kaydedilemedi: " + e.message, "err");
        }
      });
    })();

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
        var key = document.getElementById("conn-apikey");
        state.showKeyByProv[cfg.id] = !state.showKeyByProv[cfg.id];
        key.type = state.showKeyByProv[cfg.id] ? "text" : "password";
        toggleKey.textContent = state.showKeyByProv[cfg.id] ? "Gizle" : "Göster";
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
        delete state.testResultByProv[cfg.id];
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
      if (cfg.isLocal) {
        patch.base_url = document.getElementById("conn-local-url").value.trim();
        patch.local_privacy_mode = document.getElementById("conn-privacy").checked;
        if (!patch.api_key && patch.base_url === ps.base_url) delete patch.api_key;
        if (!patch.base_url) { showToast("Önce API adresini girin.", "err"); return; }
      }
      delete state.testResultByProv[cfg.id];
      if (cfg.isTunnel) {
        var cUrlEl = document.getElementById("conn-colab-url");
        if (cUrlEl) patch.base_url = cUrlEl.value.trim();
      }
      var fbEl = document.getElementById("conn-fallback");
      if (fbEl) patch.auto_fallback = fbEl.checked;
      state.busy = true;
      showToast(cfg.name + " kaydediliyor...", "info");
      try {
        var result = await provApi(cfg.id, "/settings", "POST", patch);
        syncLocalInferenceStorage(null, "default");
        state.keyBoxOpen[cfg.id] = false;
        var status = result.status || {};
        if (status.connected === false) {
          showToast("Ayarlar kaydedildi. " + (status.error || status.last_error || "Bağlantı doğrulanamadı."), "err");
        } else {
          showToast(cfg.name + " kaydedildi. " + (status.selected_model || patch.selected_model), "ok");
        }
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
        delete state.testResultByProv[cfg.id];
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
          delete state.testResultByProv[cfg.id];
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
      ["all", "T\u00fcm Motorlar (7 Sa\u011flay\u0131c\u0131)"],
      ["aihorde", "Yaln\u0131zca AI Horde"],
      ["groq", "Yaln\u0131zca Console Groq"],
      ["openrouter", "Yaln\u0131zca OpenRouter"],
      ["nvidia", "Yaln\u0131zca NVIDIA"],
      ["oneai", "Yaln\u0131zca One AI"],
      ["custom_local", "Yalnızca Yerel / Özel API"],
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
    var s = Object.assign({}, st.settings || {}, state.generationDraft || {});
    var cfg = getActiveProvCfg(st);
    var curModel = getActiveModelIdentifier(st);
    var supportsTopK = ["custom_local", "colab", "aihorde", "openrouter"].indexOf(cfg.id) !== -1;
    var limits = {
      colab: "Gemma 4’te sıcaklık en çok 0,84 (diğer Kobold modellerinde 0,90). Top-P 0,88–0,92, Top-K en az 50 (varsayılan 64), tekrar cezası Gemma 1,01–1,04 (diğerleri 1,00–1,03).",
      aihorde: "AI Horde sınırı 1.024 yanıt ve 32.768 bağlam tokenı. Çalışana göre sınır düşebilir.",
      openrouter: "Model desteklemediği ek parametreleri reddederse istek sadeleştirilir.",
      custom_local: "Sunucunun yüklü model sınırları geçerlidir. Desteklenmeyen ek parametreler çıkarılabilir."
    };
    var hint = limits[cfg.id] || "Top-K gönderilmez. Tekrar cezası, sağlayıcının sıklık ve gerekirse varlık cezasına çevrilir.";
    var last = st.telemetry || {};
    var labels = {temperature:"Sıcaklık",top_p:"Top-P",top_k:"Top-K",min_p:"Min-P",repeat_penalty:"Tekrar",
      rep_pen:"Tekrar",repetition_penalty:"Tekrar",frequency_penalty:"Sıklık",presence_penalty:"Varlık",
      dry_multiplier:"DRY",dry_allowed_length:"DRY uzunluğu",max_tokens:"Token sınırı",max_length:"Token sınırı",max_context_length:"Bağlam"};
    var details = Object.keys(labels).filter(function (k) {
      return last.provider === cfg.id && last.sampling && typeof last.sampling[k] === "number";
    }).map(function (k) { return labels[k] + " " + last.sampling[k]; });
    var diagnostics = "<div class=\"mc-lms-card\" style=\"font-size:12px;line-height:1.55;overflow-wrap:anywhere\">" +
      "<strong>" + esc(cfg.name) + "</strong> · " + esc(hint) +
      (details.length ? "<br><strong>Son yanıtta gönderilenler</strong> · " + esc(last.model) +
        " · " + esc(({normal:"Sohbet",continue:"Devam Et",regenerate:"Yenile",autopilot:"Otomatik"})[last.mode] || "") +
        "<br>" + esc(details.join(" · ")) + "<br>Hikâye hedefi " + esc(last.story_budget) + " · Bağlam bütçesi " + esc(last.context_budget)
        : "<br>İlk yanıttan sonra gönderilen değerler burada görünür.") + "</div>";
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
    var ctxOpts = [4096, 8192, 12288, 16384, 32768, 65536, 131072, 262144];
    if (ctxOpts.indexOf(curCtx) === -1) ctxOpts.push(curCtx);
    ctxOpts.sort(function (a, b) { return a - b; });

    var policy = st.director_policy || {};
    var example = policy.auto_example && s.rp_few_shot_example === (st.settings || {}).rp_few_shot_example ?
      "" : s.rp_few_shot_example || "";
    var targets = policy.targets || {};
    var levels = policy.tolerance || {};
    var profiles = {
      turbo: ["⚡ Turbo T4", "natural_vivid", "dynamic_fast", "bold_direct", "dialogue_heavy", "concise", 450, 8192, .74, .88],
      natural: ["Doğal RP", "natural_vivid", "proactive", "sharp_authentic", "narration_slight", "concise", 700, 16384, .80, .90],
      default: ["Açık dil TR", "cinematic_raw", "proactive", "sharp_authentic", "dialogue_heavy", "visceral", 700, 32768, .80, .90],
      dark: ["Gerilim", "dark_intense", "slow_burn", "subtext_heavy", "balanced", "visceral", 900, 65536, .86, .92],
      novel: ["Edebî roman", "literary_deep", "slow_burn", "sharp_authentic", "narration_heavy", "visceral", 1200, 65536, .85, .92],
      fast: ["Hızlı ve keskin", "natural_vivid", "dynamic_fast", "bold_direct", "dialogue_max", "concise", 420, 32768, .74, .88]
    };
    function field(id, label, value, choices) {
      return '<div class="mc-lms-field"><label for="f-' + id + '">' + esc(label) + '</label>' +
        '<select class="mc-lms-select" id="f-' + id + '">' + Object.keys(choices).map(function (key) {
          return '<option value="' + esc(key) + '"' + (String(value) === key ? ' selected' : '') + '>' +
            esc(choices[key]) + '</option>';
        }).join("") + '</select></div>';
    }
    function slider(id, label, value, min, max, step) {
      return '<div class="mc-lms-field"><label for="f-' + id + '">' + esc(label) +
        '<span id="v-' + id + '">' + esc(value) + '</span></label>' +
        '<input type="range" class="mc-lms-range" id="f-' + id + '" min="' + min + '" max="' + max +
        '" step="' + step + '" value="' + esc(value) + '"></div>';
    }
    var contexts = {};
    ctxOpts.forEach(function (c) { contexts[c] = fmtCtx(c) + " (" + c + " token)"; });
    var ratios = {dialogue_pure:"Saf diyalog", dialogue_max:"Yoğun diyalog", cinematic_script:"Sinematik ritim",
      dialogue_heavy:"Diyalog ağırlıklı", dialogue_slight:"Hafif diyalog", balanced:"Dengeli",
      adaptive:"Sahneye göre · %50–70 konuşma", narration_slight:"Hafif anlatım",
      narration_heavy:"Anlatım ağırlıklı", narration_deep:"Derin anlatım"};
    Object.keys(ratios).forEach(function (key) {
      if (targets[key] != null) ratios[key] += " · %" + targets[key] + " konuşma";
    });
    var report = last.provider === cfg.id && last.director;
    var lastCheck = "";
    if (report && report.target) {
      var goal = report.target === "silent" ? "Sessiz sahne" :
        (report.target === "adaptive" ? "Hedef %50–70" : "Hedef %" + targets[report.target]);
      lastCheck = "Son yanıt · " + (report.marked ? goal + " · Konuşma %" + report.percent : "Serbest biçim");
      if (report.marked && report.words < policy.min_words) lastCheck += " · Kısa yanıt, oran sınanmadı";
      if (report.repaired) lastCheck += " · Düzeltildi";
      if (report.violations) lastCheck += " · Sapma var (" + report.violations.join(", ") + ")";
    }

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

      '<section class="mc-lms-card mc-director">' +
      '<div class="mc-director-head"><strong>Üretim ve yönetmen</strong><span class="mc-lms-tag blue" id="mc-save-state"></span></div>' +
      '<div class="mc-rp-presets">' + Object.keys(profiles).map(function (key) {
        return '<button type="button" class="mc-rp-preset-btn" id="rp-pre-' + key + '">' + esc(profiles[key][0]) + '</button>';
      }).join("") + '</div>' +
      '<div class="mc-token-hub">' +
      '  <div class="mc-token-hub-head"><span>Bağlam &amp; Token Bütçesi</span><span class="mc-lms-tag green" id="mc-speed-badge">Dengeli</span></div>' +
      '  <div class="mc-lms-grid2">' +
      slider("maxtok", "Yanıt sınırı (token)", s.max_tokens || 700, 64, 8192, 1) +
      field("ctx", "Bağlam penceresi", curCtx, contexts) +
      '  </div>' +
      '  <div class="mc-chip-row"><span class="mc-chip-lbl">Yanıt</span>' +
      [200, 320, 500, 700, 1000].map(function (t) {
        return '<button type="button" class="mc-quick-chip' + (Number(s.max_tokens || 700) === t ? ' active' : '') + '" data-qtok="' + t + '">' + t + '</button>';
      }).join("") +
      '  </div>' +
      '  <div class="mc-chip-row"><span class="mc-chip-lbl">Bağlam</span>' +
      [8192, 12288, 16384, 32768, 65536].map(function (c) {
        return '<button type="button" class="mc-quick-chip' + (curCtx === c ? ' active' : '') + '" data-qctx="' + c + '">' + fmtCtx(c) + '</button>';
      }).join("") +
      '  </div>' +
      '  <div class="mc-token-summary" id="mc-token-summary" aria-live="polite"></div>' +
      '</div>' +
      '<div class="mc-lms-grid2">' +
      slider("temp", "Yaratıcılık", s.temperature == null ? .8 : s.temperature, 0, 2, .01) +
      slider("topp", "Top-P", s.top_p == null ? .9 : s.top_p, .05, 1, .01) +
      '</div><div class="mc-sec-divider"><span>Kurallar ve anlatıcı</span></div><div class="mc-lms-grid2">' +
      field("strictness", "Kural denetimi", s.rp_strictness || "ironclad",
        {ironclad:"Mutlak · Uymayanı durdur", strict:"Sıkı · Düzeltmeyi dene", balanced:"Esnek · Yalnızca yönlendir"}) +
      field("content", "İçerik modu", s.rp_content_mode || "uncensored_nsfw",
        {uncensored_nsfw:"Açık dil ve küfür serbest (+18)", mature_drama:"Yetişkin draması", sfw:"Genel izleyici (SFW)"}) +
      field("pov", "Bakış açısı", s.rp_pov || "3rd_person",
        {"3rd_person":"Üçüncü kişi", "1st_person":"Birinci kişi", script:"Senaryo"}) +
      field("fmt", "Biçim", s.rp_formatting_mode || "spicychat_strict",
        {spicychat_strict:'*Anlatım* ve "replik"', free:"Serbest biçim"}) +
      '</div><div class="mc-sec-divider"><span>Sahne ve diyalog</span></div><div class="mc-lms-grid2">' +
      field("style", "Anlatım üslubu", s.rp_narrative_style || "cinematic_raw",
        {cinematic_raw:"Sinematik ve gerçekçi", literary_deep:"Edebî ve psikolojik", dark_intense:"Karanlık ve gerilimli", natural_vivid:"Doğal ve canlı"}) +
      field("emotion", "Duygu ve duyular", s.rp_emotion_depth || "visceral",
        {visceral:"Fiziksel duyum odaklı", high:"Yoğun", balanced:"Dengeli", concise:"Kısa ve öz"}) +
      field("pacing", "Sahne temposu", s.rp_pacing || "proactive",
        {proactive:"Proaktif · NPC hamle yapar", slow_burn:"Yavaş · Adım adım", dynamic_fast:"Hızlı · Karar ve sonuç"}) +
      field("dialogue", "Diyalog tarzı", s.rp_dialogue_style || "sharp_authentic",
        {sharp_authentic:"Keskin ve gerçekçi", subtext_heavy:"İmalı ve alt metinli", bold_direct:"Açık ve doğrudan"}) +
      '</div>' + field("dialratio", "Konuşma ve anlatım dengesi", s.rp_dialogue_ratio || "dialogue_heavy", ratios) +
      '<div class="mc-director-preview" aria-live="polite"><strong id="mc-split-label"></strong>' +
      '<progress id="mc-split" max="100" aria-label="Konuşma yüzdesi"></progress>' +
      '<div id="mc-director-note"></div>' + (lastCheck ? '<div class="mc-director-last">' + esc(lastCheck) + '</div>' : '') +
      '</div><div class="mc-director-actions"><button type="button" class="mc-lms-btn primary" id="mc-lms-save-settings">Ayarları kaydet</button>' +
      '<button type="button" class="mc-lms-btn" id="mc-discard">Vazgeç</button>' +
      '<button type="button" class="mc-lms-btn" id="mc-rp-reset-btn">Sıfırla</button></div></section>' +
      diagnostics +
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
      "      <label><span>Top-K (0 = varsayılan)</span><span id=\"v-topk\">" + esc(s.top_k != null ? s.top_k : 40) + "</span></label>" +
      "      <input type=\"range\" class=\"mc-lms-range\" id=\"f-topk\" min=\"0\" max=\"200\" step=\"1\" value=\"" + esc(s.top_k != null ? s.top_k : 40) + "\">" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label><span>Tekrar Cezas\u0131</span><span id=\"v-rep\">" + esc(s.repeat_penalty != null ? s.repeat_penalty : 1.06) + "</span></label>" +
      "      <input type=\"range\" class=\"mc-lms-range\" id=\"f-rep\" min=\"1\" max=\"2\" step=\"0.01\" value=\"" + esc(s.repeat_penalty != null ? s.repeat_penalty : 1.06) + "\">" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label><span>Aktif Sohbet Haf\u0131zas\u0131 (Son Mesaj)</span><span id=\"v-histwin\">" + esc(s.history_window_messages || 32) + "</span></label>" +
      "    <input type=\"range\" class=\"mc-lms-range\" id=\"f-histwin\" min=\"8\" max=\"64\" step=\"1\" value=\"" + esc(s.history_window_messages || 32) + "\">" +
      "  </div>" +
      "  <div class=\"mc-sec-divider\"><span>Kesin Kuralc\u0131l\u0131k &amp; \u0130taat Kilitleri</span></div>" +
      "  <div class=\"mc-strict-box\">" +
      "    <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-depth0\"" + (s.rp_depth0_lock !== false ? " checked" : "") + "> <span><strong>Her turda Depth-0 emir kilidi:</strong> Tur sonunda biçim, dil ve oranı hatırlatır. Kapalıyken sahne ve psikoloji korunur.</span></label>" +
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
      '<button type="button" class="mc-lms-btn" id="ms-launch">Lorebook · Tanıdıklar şeması</button>' +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-rb\"" + (s.enable_rulebook !== false ? " checked" : "") + "> <span>Rulebook kurallar\u0131n\u0131 ve saya\u00e7lar\u0131n\u0131 aktar</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-rbupd\"" + (s.rulebook_auto_update !== false ? " checked" : "") + "> <span>Her turda Rulebook saya\u00e7lar\u0131n\u0131 canl\u0131 g\u00fcncelle</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-fewshot-en\"" + (s.rp_enable_few_shot !== false ? " checked" : "") + "> <span>Üslup örneğini kullan</span></label>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label for=\"f-fewshot-txt\">Özel üslup örneği (isteğe bağlı)</label>" +
      "    <textarea class=\"mc-lms-textarea\" id=\"f-fewshot-txt\" maxlength=\"2400\" placeholder=\"Otomatik · Seçilen konuşma oranı esas alınır.\" style=\"min-height:86px;font-size:12px;\">" + esc(example) + "</textarea>" +
      "  </div>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label><span>Kesin Zorunlu \u00d6zel Emirler</span><span class=\"mc-lms-tag red\">Özel</span></label>" +
      "    <textarea class=\"mc-lms-textarea\" id=\"f-sysprompt\" style=\"min-height:68px;\" placeholder=\"Buraya yazd\u0131\u011f\u0131n\u0131z her emir LLM\u0027e mutlak zorunluluk olarak iletilir...\"></textarea>" +
      "  </div>" +
      "  <button type=\"button\" class=\"mc-lms-btn primary\" id=\"mc-lms-save-adv\" style=\"width:100%;padding:8px;\">Geli\u015fmi\u015f Emirleri Kaydet</button>" +
      "</details>";

    document.getElementById("f-topk").disabled = !supportsTopK;
    var sysPromptEl = document.getElementById("f-sysprompt");
    if (sysPromptEl) sysPromptEl.value = s.custom_system_prompt || "";

    document.getElementById("gen-goto-conn").addEventListener("click", function () { setActiveTab("connection"); });

    document.getElementById("ms-launch").onclick = () => openSocialMap();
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
        rp_few_shot_example: document.getElementById("f-fewshot-txt").value ||
          (policy.auto_example ? st.settings.rp_few_shot_example : ""),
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

    function syncDependencies() {
      function on(id) { return document.getElementById(id).checked; }
      function disable(id, disabled) { document.getElementById(id).disabled = disabled; }
      disable("f-rbupd", !on("f-rb"));
      disable("f-automem", !on("f-ltmem"));
      disable("f-autosum", !on("f-ltmem"));
      disable("f-norm-fmt", document.getElementById("f-fmt").value === "free");
      disable("f-fewshot-txt", !on("f-fewshot-en"));
      function el(id) { return document.getElementById(id); }
      var level = el("f-strictness").value, key = el("f-dialratio").value, pct = targets[key];
      var marked = el("f-fmt").value !== "free" && policy.format_enabled !== false;
      var note = "Oran yalnızca modele iletilir.";
      if (marked && levels[level] != null) {
        note = policy.min_words + " kelimeden itibaren ±" + levels[level] + " puan. " +
          "Sapma olursa bir düzeltme istenir. " + (level === "ironclad" ?
          "Düzelmezse sahne korunur ve yanıt durdurulur." : "Düzelmezse ilk yanıt korunur.");
      }
      if (!marked) note = "Biçim kuralı kapalı. Konuşma oranı yalnızca modele iletilir.";
      if (on("f-fewshot-en") && el("f-fewshot-txt").value.trim()) note += " Özel örnekte üslup esas alınır.";
      if (!on("f-depth0")) note += " Tur sonu hatırlatması kapalı.";
      if (el("f-content").value === "uncensored_nsfw" && policy.adult_enabled === false)
        note += " Açık dil kuralı bu modelde kapalı.";
      el("mc-split-label").textContent = pct != null ? "%" + pct + " konuşma  ·  %" + (100-pct) + " anlatım" :
        (key === "adaptive" ? "Sohbette %70, aksiyonda %50 konuşma" : ratios[key]);
      el("mc-split").hidden = pct == null;
      if (pct != null) el("mc-split").value = pct;
      el("mc-director-note").textContent = note;
      el("mc-save-state").textContent = state.generationDraft ? "Kaydedilmedi" : "Tüm motorlar";
      el("mc-discard").disabled = !state.generationDraft;
      var tokVal = parseInt(el("f-maxtok").value, 10) || 700;
      var ctxVal = parseInt(el("f-ctx").value, 10) || 16384;
      var inBudget = Math.max(0, ctxVal - tokVal - 128);
      var estSec = Math.max(4, Math.round(tokVal / 24 + (ctxVal > 12288 ? 4 : 1.5)));
      var estText = el("f-strictness").value === "balanced" ? ("~" + estSec + " sn") : ("~" + estSec + "–" + (estSec * 2) + " sn");
      var badge = el("mc-speed-badge");
      if (badge) {
        var isFast = tokVal <= 350 && ctxVal <= 12288;
        var isHeavy = tokVal >= 600 || ctxVal >= 32768;
        badge.className = "mc-lms-tag " + (isFast ? "green" : (isHeavy ? "amber" : "blue"));
        badge.textContent = isFast ? "Hızlı · " + estText : (isHeavy ? "Ağır · " + estText : "Dengeli · " + estText);
      }
      var sumEl = el("mc-token-summary");
      if (sumEl) {
        sumEl.textContent = "Giriş bütçesi ~" + inBudget.toLocaleString("tr-TR") + " tok · Yanıt " + tokVal + " tok · " +
          (el("f-strictness").value === "balanced" ? "Tek geçiş (hızlı)" : "Denetimli yazım");
      }
      if (body.querySelectorAll) {
        body.querySelectorAll("[data-qtok]").forEach(function (b) {
          b.classList.toggle("active", parseInt(b.getAttribute("data-qtok"), 10) === tokVal);
        });
        body.querySelectorAll("[data-qctx]").forEach(function (b) {
          b.classList.toggle("active", parseInt(b.getAttribute("data-qctx"), 10) === ctxVal);
        });
      }
    }
    syncDependencies();
    if (body.querySelectorAll) {
      body.querySelectorAll("[data-qtok]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          var v = btn.getAttribute("data-qtok");
          var inp = document.getElementById("f-maxtok");
          var out = document.getElementById("v-maxtok");
          if (inp) { inp.value = v; if (out) out.textContent = v; state.generationDraft = collectSettingsPatch(); syncDependencies(); }
        });
      });
      body.querySelectorAll("[data-qctx]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          var v = btn.getAttribute("data-qctx");
          var inp = document.getElementById("f-ctx");
          if (inp) { inp.value = v; state.generationDraft = collectSettingsPatch(); syncDependencies(); }
        });
      });
    }
    body.querySelectorAll('[id^="f-"]').forEach(function (field) {
      function changed() {
        state.generationDraft = collectSettingsPatch();
        syncDependencies();
      }
      field.addEventListener("input", changed);
      field.addEventListener("change", changed);
    });

    async function saveGenPatch(patch, okMsg) {
      if (state.busy) return;
      state.busy = true;
      try {
        var snapshot = state.generationDraft;
        var saved = await lmsApi("/settings", "POST", Object.assign({}, snapshot, patch));
        if (state.generationDraft === snapshot) state.generationDraft = null;
        if (state.status) state.status.settings = saved;
        syncLocalInferenceStorage(saved);
        showToast(okMsg || "Kesin emirler t\u00fcm motorlar i\u00e7in kaydedildi!", "ok");
        await refreshStatus(false);
      } catch (e) {
        showToast("Kaydetme hatas\u0131: " + e.message, "err");
      } finally {
        state.busy = false;
        renderProviderBar();
      }
    }

    document.getElementById("mc-lms-save-settings").addEventListener("click", function () {
      var patch = collectSettingsPatch();
      saveGenPatch(patch, "Üretim ve RP ayarları kaydedildi.");
    });

    document.getElementById("mc-lms-save-adv").addEventListener("click", function () {
      var patch = collectSettingsPatch();
      saveGenPatch(patch, "Geli\u015fmi\u015f kuralc\u0131l\u0131k ve kesin emirler kaydedildi!");
    });

    document.getElementById("mc-rp-reset-btn").addEventListener("click", async function () {
      try {
        if (!window.confirm("RP profili ve kurallar varsayılana dönecek. Özel kurallar da sıfırlansın mı?")) return;
        var saved = await lmsApi("/rp-reset", "POST", {});
        state.generationDraft = null;
        if (state.status) state.status.settings = saved;
        syncLocalInferenceStorage(saved);
        showToast("Varsay\u0131lan mutlak zorunlu RP ayarlar\u0131na d\u00f6n\u00fcld\u00fc.", "ok");
        await refreshStatus(false);
      } catch (e) {
        showToast("S\u0131f\u0131rlama hatas\u0131: " + e.message, "err");
      }
    });

    document.getElementById("mc-discard").addEventListener("click", function () {
      state.generationDraft = null;
      renderDrawerBody();
    });
    Object.keys(profiles).forEach(function (key) {
      document.getElementById("rp-pre-" + key).addEventListener("click", function () {
        var p = profiles[key];
        // Profiles only affect this card. Keep custom prompts, rules and advanced preferences.
        var draft = Object.assign(collectSettingsPatch(), {
          rp_strictness: key === "turbo" ? "strict" : "ironclad", rp_pov: "3rd_person", rp_formatting_mode: "spicychat_strict",
          rp_narrative_style: p[1], rp_pacing: p[2], rp_dialogue_style: p[3], rp_dialogue_ratio: p[4],
          rp_emotion_depth: p[5], max_tokens: p[6], context_length: p[7], temperature: p[8], top_p: p[9]
        });
        if (key === "turbo") draft.history_window_messages = 16;
        if (key === "default" || key === "natural") draft.rp_content_mode = "uncensored_nsfw";
        state.generationDraft = draft;
        renderDrawerBody();
      });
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
      "  <div id=\"mc-local-snaps-wrap\" class=\"mc-snaps-wrap\"><button type=\"button\" class=\"mc-lms-btn\" id=\"mc-snaps-load-btn\">Son Yerel Anl\u0131klar\u0131 G\u00f6ster</button></div>" +
      "</div>" +
      "<div class=\"mc-lms-card\">" +
      "  <div class=\"mc-lms-card-label\">Canl\u0131 Sistem G\u00fcnl\u00fc\u011f\u00fc</div>" +
      "  <div class=\"mc-lms-logs\" style=\"max-height:360px;\">" + logsHtml + "</div>" +
      "</div>";

    var snapsBtn = document.getElementById("mc-snaps-load-btn");
    if (snapsBtn) {
      snapsBtn.addEventListener("click", async function () {
        var wrap = document.getElementById("mc-local-snaps-wrap");
        if (!wrap) return;
        try {
          var r = await lmsApi("/backup/snapshots", "GET");
          var list = (r && r.snapshots) || [];
          if (!list.length) {
            wrap.innerHTML = '<div class="mc-backup-hint" style="margin-top:8px;">Hen\u00fcz otomatik yerel anl\u0131k yedek yok.</div>';
            return;
          }
          wrap.innerHTML = '<div class="mc-fb-list" style="margin-top:8px;">' + list.map(function (s) {
            var dtStr = new Date((s.ts || 0) * 1000).toLocaleString("tr-TR");
            var kb = Math.max(1, Math.round((s.size_bytes || 0) / 1024));
            return '<div class="mc-fb-row"><span style="font-size:11.5px;color:#d4d4d8;">' +
              esc(dtStr + " · " + (s.conversations_count || 0) + " sohbet · " + kb + " KB") +
              '</span><button type="button" class="mc-lms-btn" data-snap-restore="' + esc(s.name) + '">Geri Y\u00fckle</button></div>';
          }).join("") + '</div>';
          wrap.querySelectorAll("button[data-snap-restore]").forEach(function (rb) {
            rb.addEventListener("click", async function () {
              var nm = rb.getAttribute("data-snap-restore");
              try {
                var pv = await lmsApi("/backup/snapshots/restore", "POST", { name: nm, preview: true });
                if (!pv || !pv.ok || !pv.confirmation) { showToast((pv && pv.error) || "\u00d6nizleme al\u0131namad\u0131.", "err"); return; }
                var msg = "Bu anl\u0131k yede\u011fe d\u00f6n\u00fcls\u00fcn m\u00fc?\n" + nm + "\nMevcut: " + pv.preview.current_conversations + " -> Anl\u0131k: " + pv.preview.incoming_conversations + " sohbet";
                if (!window.confirm(msg)) return;
                var rr = await fetch("/__local_lms/backup/snapshots/restore", {
                  method: "POST",
                  headers: { "Content-Type": "application/json", "X-Meirchat-Confirm": pv.confirmation },
                  body: JSON.stringify({ name: nm }),
                });
                var rj = await rr.json();
                showToast((rj && rj.ok) ? "Yerel yedek geri y\u00fcklendi!" : ((rj && rj.error) || "Hata"), (rj && rj.ok) ? "ok" : "err");
                if (rj && rj.ok) await refreshStatus(false);
              } catch (e) {
                showToast("Geri y\u00fckleme hatas\u0131: " + e.message, "err");
              }
            });
          });
        } catch (e) {
          showToast("Anl\u0131klar okunamad\u0131: " + e.message, "err");
        }
      });
    }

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

  async function openSocialMap(attached) {
    const base = "/__local_api/v2/lorebooks";
    const dialog = document.createElement("dialog");
    dialog.id = "mc-social";
    dialog.setAttribute("aria-label","Tanıdıklar şeması");
    dialog.innerHTML = `<header><div><small>LOREBOOK</small><h2>Tanıdıklar şeması</h2></div>
      <button type="button" aria-label="Kapat" id="ms-close">✕</button></header>
      <div id="ms-view">Kitaplar yükleniyor…</div><p role="status" id="ms-status"></p>`;
    document.body.appendChild(dialog);
    dialog.onclose = () => dialog.remove();
    dialog.showModal();
    const $ = id => dialog.querySelector("#ms-"+id);
    $("close").onclick = () => dialog.close();
    const status = text => { $("status").textContent = text; };
    const presets = [
      ["Anne","Çocuk"],["Baba","Çocuk"],["Kız evlat","Ebeveyn"],["Oğul","Ebeveyn"],
      ["Abla","Küçük kardeş"],["Ağabey","Küçük kardeş"],["Kardeş","Kardeş"],["Kuzen","Kuzen"],
      ["Teyze","Yeğen"],["Dayı","Yeğen"],["Hala","Yeğen"],["Amca","Yeğen"],
      ["Büyükanne","Torun"],["Büyükbaba","Torun"],["Üvey anne","Üvey çocuk"],["Üvey baba","Üvey çocuk"],
      ["Eş","Eş"],["Sevgili","Sevgili"],["Eski sevgili","Eski sevgili"],["Nişanlı","Nişanlı"],
      ["Arkadaş","Arkadaş"],["Yakın arkadaş","Yakın arkadaş"],["Tanıdık","Tanıdık"],
      ["Komşu","Komşu"],["İş arkadaşı","İş arkadaşı"],["Patron","Çalışan"],["Öğretmen","Öğrenci"],
      ["Birbirini tanımıyor","Birbirini tanımıyor"]
    ];
    let books, book, focus = "", busy = false;
    const option = (id,name,selected) => `<option value="${esc(id)}"${selected?" selected":""}>${esc(name)}</option>`;
    try {
      books = await api(base);
      if (!books.length) {
        $("view").textContent = "Önce bir Lorebook oluştur. Kişileri kitabın kayıtlarından seçebilir veya adlarını elle yazabilirsin.";
        return;
      }
      book = books.find(b => location.pathname.split("/").includes(b.id)) ||
        books.find(b => attached?.includes(b.id)) || books[0];
      draw();
    } catch (err) { $("view").textContent = err.message; }

    function draw(index = null) {
      const links = book.social_links || [];
      const names = new Map([["{{user}}","Aktif persona"],["{{char}}","Aktif karakter"]]);
      for (const entry of book.entries) {
        if (entry?.id && (entry.name || entry.title)) names.set("@"+entry.id, (entry.name || entry.title) +
          (entry.enabled === false ? " · kapalı" : entry.secret_for?.length ? " · gizli" : ""));
      }
      const nodes = new Set(links.flatMap(r => [r.a,r.b]));
      for (const n of nodes) if (n.startsWith("=")) names.set(n,n.slice(1));
      const label = n => names.get(n) || "Kayıt bulunamadı";
      if (!nodes.has(focus)) focus = nodes.has("{{user}}") ? "{{user}}" : (links[0]?.a || "");
      const neighbors = links.filter(r => r.a===focus || r.b===focus);
      const title = (n,role) => `<span><b>${esc(label(n))}</b><small>${esc(role)}</small></span>`;
      const row = links[index];
      const editor = index !== null;
      const person = (k, caption, value) => `<label>${caption}<select id="ms-${k}" required>
        ${option("","Kişi seç",!value)}${Array.from(names,([id,name])=>option(id,name,id===value)).join("")}
        ${option("+","＋ Başka bir kişi")}</select></label>
        <input id="ms-${k}-name" maxlength="64" placeholder="Ad ve soyad" aria-label="${caption} adı" hidden>`;
      $("view").innerHTML = `<div class="ms-line"><select id="ms-book" aria-label="Lorebook" ${editor?"disabled":""}>
        ${books.map(b=>option(b.id,b.name+(attached?.includes(b.id)?" · bağlı":""),b.id===book.id)).join("")}</select>
        <small>${nodes.size} kişi · ${links.length} bağ</small></div>
        <p>${attached && !attached.includes(book.id) ? "Bu kitap sahneye bağlı değil. Kitaplar → Bağla ile etkinleştir." :
          "Bu şema kitabı kullanan sohbetlerde geçerlidir. Model, görünür bağları sahnedeki kişilere öncelik vererek okur."}</p>
        ${editor ? `<form id="ms-form">
          <h3>${row?"Bağı düzenle":"Yeni bağ"}</h3>
          <div class="ms-pair"><div>${person("a","Birinci kişi",row?.a || focus || "{{user}}")}</div>
          <div>${person("b","İkinci kişi",row?.b)}</div></div>
          <label>İlişki türü<select id="ms-type">${option("","Özel roller")}
          ${presets.map(([a,b],i)=>option(i,a===b?a:a+" ↔ "+b,row?.left===a && row?.right===b)).join("")}</select></label>
          <div class="ms-pair"><label>Birinci kişinin rolü<input required maxlength="48" id="ms-left" value="${esc(row?.left)}" placeholder="Örn. anne"></label>
          <label>İkinci kişinin rolü<input required maxlength="48" id="ms-right" value="${esc(row?.right)}" placeholder="Örn. kız evlat"></label></div>
          <p id="ms-preview"></p><div class="ms-line"><button type="button" id="ms-cancel">Vazgeç</button>
          <button class="ms-primary" type="submit">Bağı kaydet</button></div></form>` :
        `${links.length ? `<section class="ms-tree">
          <label>Bağlarını göster<select id="ms-focus">${Array.from(nodes,n=>option(n,label(n),n===focus)).join("")}</select></label>
          <div class="ms-branches">${neighbors.map(r=>{
            const forward = r.a===focus, n=forward?r.b:r.a;
            return `<button data-person="${esc(n)}">${title(n,forward?r.right:r.left)}</button>`;
          }).join("")}</div><small>Bir kişiye dokunarak onun çevresine geç.</small></section>` : ""}
          <div class="ms-line"><h3>Tüm bağlar</h3><button class="ms-primary" id="ms-add">＋ Bağ ekle</button></div>
          ${links.map((r,i)=>`<div class="ms-edge">${title(r.a,r.left)}<i>↔</i>${title(r.b,r.right)}
            <div><button data-edit="${i}">Düzenle</button><button data-del="${i}">Sil</button></div></div>`).join("") ||
          "<p>İlk bağı ekleyerek başla. Örneğin Valeria’yı anne, aktif personayı çocuk olarak seçebilirsin.</p>"}`}`;
      $("book").onchange = e => {
        book=books.find(b=>b.id===e.target.value); focus=""; status(""); draw();
      };
      if (editor) {
        const ref = k => $(k).value==="+" ? "="+$(k+"-name").value.trim() : $(k).value;
        const display = k => ref(k).startsWith("=") ? ref(k).slice(1) : label(ref(k));
        const preview = () => {
          for (const k of ["a","b"]) {
            const extra=$(k+"-name");
            extra.hidden=$(k).value!=="+";
            extra.required=!extra.hidden;
          }
          $("preview").textContent = ref("a") && ref("b") ?
            `${display("a")} (${$("left").value||"…"}) ↔ ${display("b")} (${$("right").value||"…"})` :
            "İki kişi seç. Her rol kendi sütunundaki kişiye aittir.";
        };
        $("type").onchange = () => {
          const roles=presets[$("type").value] || ["",""];
          $("left").value=roles[0]; $("right").value=roles[1]; preview();
        };
        $("form").oninput = preview;
        $("form").onchange = preview;
        $("cancel").onclick = () => {status(""); draw();};
        $("form").onsubmit = e => {
          e.preventDefault();
          const next=links.slice();
          next[index]={a:ref("a"),b:ref("b"),left:$("left").value,right:$("right").value};
          save(next,index);
        };
        preview();
      } else {
        if ($("focus")) $("focus").onchange=e=>{focus=e.target.value;draw();};
        dialog.querySelectorAll("[data-person]").forEach(b=>b.onclick=()=>{focus=b.dataset.person;draw();});
        $("add").onclick=()=>{status("");draw(links.length);};
        dialog.querySelectorAll("[data-edit]").forEach(b=>b.onclick=()=>{status("");draw(+b.dataset.edit);});
        dialog.querySelectorAll("[data-del]").forEach(b=>b.onclick=()=>{
          const i=+b.dataset.del, r=links[i];
          if (confirm(label(r.a)+" ve "+label(r.b)+" arasındaki bağ silinsin mi?"))
            save(links.filter((_,j)=>i!==j));
        });
      }
      $("view").scrollTop=0;
    }

    async function save(links,index) {
      if (busy) return;
      busy=true; $("view").inert=true; status("Kaydediliyor…");
      try {
        const saved=await api(base+"/"+encodeURIComponent(book.id)+"/social-links","POST",{before:book.social_links,links});
        Object.assign(book,saved);
        focus=book.social_links[index]?.a || focus;
        draw();
        status(index==null?"Bağ silindi.":"Bağ kaydedildi.");
      } catch(err) {status(err.message);}
      finally {busy=false; $("view").inert=false;}
    }
  }

  function showFloatingChatError(msg) {
    if (!msg || typeof document === "undefined" || !document.body) return;
    var id = "mc-chat-err-banner";
    var old = document.getElementById(id);
    if (old) old.remove();
    var el = document.createElement("div");
    el.id = id;
    el.setAttribute("role", "alert");
    el.style.cssText = "position:fixed;top:14px;left:50%;transform:translateX(-50%);z-index:2147483000;max-width:min(92vw,540px);background:#2b0d14;color:#ffe4e6;border:1px solid #f43f5e;border-radius:12px;padding:10px 14px;font:600 13px/1.4 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;box-shadow:0 12px 32px rgba(0,0,0,.55);display:flex;align-items:center;gap:10px;";
    var txt = document.createElement("span");
    txt.style.cssText = "flex:1;min-width:0;word-break:break-word;";
    txt.textContent = "⚠️ " + String(msg).slice(0, 260);
    var openBtn = document.createElement("button");
    openBtn.type = "button";
    openBtn.textContent = "Ayarlar";
    openBtn.style.cssText = "flex:none;background:#e11d48;color:#fff;border:none;border-radius:8px;padding:5px 10px;font:700 12px inherit;cursor:pointer;";
    openBtn.onclick = function () { el.remove(); openDrawer("connection"); };
    var xBtn = document.createElement("button");
    xBtn.type = "button";
    xBtn.textContent = "×";
    xBtn.setAttribute("aria-label", "Kapat");
    xBtn.style.cssText = "flex:none;background:none;color:#fda4af;border:none;font:700 18px/1 inherit;cursor:pointer;padding:0 4px;";
    xBtn.onclick = function () { el.remove(); };
    el.appendChild(txt);
    el.appendChild(openBtn);
    el.appendChild(xBtn);
    document.body.appendChild(el);
    setTimeout(function () { if (el.parentNode) el.remove(); }, 10000);
  }

  function installChatErrorObserver() {
    if (typeof window === "undefined" || typeof window.fetch !== "function" || window.__mcChatErrHooked) return;
    window.__mcChatErrHooked = true;
    var origFetch = window.fetch.bind(window);
    window.fetch = function (input, init) {
      var url = typeof input === "string" ? input : (input && input.url) || "";
      var p = origFetch(input, init);
      if (url && /\/v2\/chat(?:[/?#]|$)/.test(url)) {
        p.then(function (resp) {
          if (resp && !resp.ok) {
            resp.clone().json().then(function (data) {
              var err = (data && (data.error || data.message)) || ("Sunucu hatası (HTTP " + resp.status + ")");
              showFloatingChatError(err);
            }).catch(function () {
              showFloatingChatError("Sohbet isteği başarısız oldu (HTTP " + resp.status + "). Bağlantıyı kontrol et.");
            });
          }
        }).catch(function () {
          showFloatingChatError("Sunucu bağlantısı zaman aşımına uğradı veya koptu. Colab tünelini kontrol et.");
        });
      }
      return p;
    };
  }

  function boot() {
    const mapBtn=document.createElement("button");
    mapBtn.type="button"; mapBtn.className="mx-launch ms-launch";
    mapBtn.textContent="Tanıdıklar şeması";
    mapBtn.onclick=()=>openSocialMap();
    function showMapButton() {
      mapBtn.hidden=!/lorebook/i.test(location.pathname);
    }
    showMapButton();
    document.body.appendChild(mapBtn);
    window.addEventListener("popstate", showMapButton);

    installChatErrorObserver();
    installGenerationSettingsHook();
    injectChromeButtons();
    injectCharacterModeSelector();
    enhanceSpicyChatGenMenuLabels();
    hideLegalFooters();
    refreshStatus(false);
    var obs = new MutationObserver(function () {
      showMapButton();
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
