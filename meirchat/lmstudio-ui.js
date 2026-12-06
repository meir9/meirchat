(function () {
  "use strict";

  var state = {
    open: false,
    tab: "openrouter",
    status: null,
    search: "",
    hordeSearch: "",
    groqSearch: "",
    orSearch: "",
    nvidiaSearch: "",
    oneaiSearch: "",
    inferwaySearch: "",
    orFilter: "free",
    showOtherModels: false,
    showGroqOther: true,
    showNvidiaOther: false,
    showOneaiOther: false,
    showInferwayOther: false,
    showHordeKey: false,
    showGroqKey: false,
    showOrKey: false,
    showNvidiaKey: false,
    showOneaiKey: false,
    showInferwayKey: false,
    busy: false,
    toast: null,
    testResult: null,
    hordeTestResult: null,
    groqTestResult: null,
    orTestResult: null,
    nvidiaTestResult: null,
    oneaiTestResult: null,
    inferwayTestResult: null,
    fetchedCatalogs: {},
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
    try {
      data = await r.json();
    } catch (e) {
      data = {};
    }
    if (!r.ok) {
      throw new Error((data && (data.error || data.message)) || ("HTTP " + r.status));
    }
    return data;
  }

  function lmsApi(sub, method, body) {
    return api("/__local_lms" + sub, method, body);
  }

  function hordeApi(sub, method, body) {
    return api("/__local_horde" + sub, method, body);
  }

  function groqApi(sub, method, body) {
    return api("/__local_groq" + sub, method, body);
  }

  function openrouterApi(sub, method, body) {
    return api("/__local_openrouter" + sub, method, body);
  }

  function nvidiaApi(sub, method, body) {
    return api("/__local_nvidia" + sub, method, body);
  }

  function oneaiApi(sub, method, body) {
    return api("/__local_oneai" + sub, method, body);
  }

  function inferwayApi(sub, method, body) {
    return api("/__local_inferway" + sub, method, body);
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
    if (n >= 1024) {
      return (n % 1024 === 0 ? Math.round(n / 1024) : Math.round(n / 1000)) + "K";
    }
    return String(n);
  }

  function getStatusSummary() {
    var st = state.status;
    if (!st) return { dot: "offline", text: "Ba\u011flant\u0131", short: "..." };
    var prov = st.active_provider || "openrouter";
    if (prov === "inferway") {
      var iw = st.inferway || {};
      var iwsel = iw.selected_model || "qwen/qwen4-35b-a3b-uncensored";
      var iwshort = iwsel.indexOf("/") !== -1 ? iwsel.split("/").slice(-1)[0] : iwsel;
      return {
        dot: iw.connected ? "inferway" : "idle",
        text: "Inferway \u00b7 " + iwshort,
        short: "Inferway"
      };
    }
    if (prov === "oneai") {
      var oa = st.oneai || {};
      var oasel = oa.selected_model || "qwen4-35b-abliterated:free";
      var oashort = oasel.indexOf("/") !== -1 ? oasel.split("/").slice(-1)[0] : oasel;
      return {
        dot: oa.connected ? "oneai" : "idle",
        text: "One AI \u00b7 " + oashort,
        short: "One AI"
      };
    }
    if (prov === "nvidia") {
      var nv = st.nvidia || {};
      var nvsel = nv.selected_model || "nvidia/nemotron-3.5-super-vl-120b-a12b";
      var nvshort = nvsel.indexOf("/") !== -1 ? nvsel.split("/").slice(-1)[0] : nvsel;
      return {
        dot: nv.connected ? "nvidia" : "idle",
        text: "NVIDIA \u00b7 " + nvshort,
        short: "NVIDIA"
      };
    }
    if (prov === "openrouter") {
      var o = st.openrouter || {};
      var osel = o.selected_model || "nvidia/nemotron-3-ultra-550b-a55b:free";
      var oshort = osel.indexOf("/") !== -1 ? osel.split("/").slice(-1)[0] : osel;
      return {
        dot: o.connected ? "openrouter" : "idle",
        text: "OpenRouter \u00b7 " + oshort,
        short: "OpenRouter"
      };
    }
    if (prov === "groq") {
      var g = st.groq || {};
      var gsel = g.selected_model || "qwen/qwen3.8-27b";
      var gshort = gsel.indexOf("/") !== -1 ? gsel.split("/").slice(-1)[0] : gsel;
      return {
        dot: g.connected ? "groq" : "idle",
        text: "Groq \u00b7 " + gshort,
        short: "Groq"
      };
    }
    if (prov === "aihorde") {
      var h = st.horde || {};
      var hsel = h.selected_model || "Qwen/Qwen3.8-27B";
      var hshort = hsel.indexOf("/") !== -1 ? hsel.split("/").slice(-1)[0] : hsel;
      return {
        dot: h.connected ? "horde" : "idle",
        text: "AI Horde \u00b7 " + hshort,
        short: "AI Horde"
      };
    }
    return { dot: "idle", text: "Ba\u011flant\u0131", short: "Ba\u011flant\u0131" };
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
    }
    updateTabDots();
  }

  function updateTabDots() {
    var bd = document.getElementById("mc-lms-backdrop");
    if (!bd || !state.status) return;
    var prov = state.status.active_provider || "openrouter";
    var map = {
      horde: prov === "aihorde" ? "horde" : "offline",
      groq: prov === "groq" ? "groq" : "offline",
      openrouter: prov === "openrouter" ? "openrouter" : "offline",
      nvidia: prov === "nvidia" ? "nvidia" : "offline",
      oneai: prov === "oneai" ? "oneai" : "offline",
      inferway: prov === "inferway" ? "inferway" : "offline"
    };
    Object.keys(map).forEach(function (k) {
      var el = bd.querySelector(".mc-lms-tab[data-tab=\"" + k + "\"] .mc-lms-dot");
      if (el) el.className = "mc-lms-dot " + map[k];
    });
  }

  function injectChromeButtons() {
    if (!document.getElementById("mc-lms-sidebar-btn")) {
      var navArea = document.querySelector("[data-testid=\"NavigationScrollArea\"]");
      if (navArea) {
        var btn = document.createElement("button");
        btn.id = "mc-lms-sidebar-btn";
        btn.type = "button";
        btn.innerHTML =
          "<svg width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\">" +
          "<path d=\"M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71\"/>" +
          "<path d=\"M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71\"/></svg>" +
          "<span>Ba\u011flant\u0131</span>" +
          "<span class=\"mc-lms-sb-meta\"><span class=\"mc-lms-dot offline\"></span><span class=\"mc-lms-sb-state\">...</span></span>";
        btn.addEventListener("click", function () {
          openDrawer();
        });
        var firstChild = navArea.firstElementChild;
        if (firstChild) {
          firstChild.insertBefore(btn, firstChild.firstChild);
        } else {
          navArea.appendChild(btn);
        }
        updateIndicators();
      }
    }

    if (!document.getElementById("mc-lms-header-pill")) {
      var userLink = document.querySelector("[data-testid=\"UserAccountLink\"]");
      if (userLink && userLink.parentElement) {
        var pill = document.createElement("button");
        pill.id = "mc-lms-header-pill";
        pill.type = "button";
        pill.title = "Ba\u011flant\u0131 Men\u00fcs\u00fc (AI Horde \u00b7 Console Groq \u00b7 OpenRouter \u00b7 NVIDIA \u00b7 One AI \u00b7 Inferway)";
        pill.innerHTML =
          "<span class=\"mc-lms-dot offline\"></span>" +
          "<span class=\"mc-lms-pill-text\">Ba\u011flant\u0131</span>";
        pill.addEventListener("click", function (e) {
          e.preventDefault();
          e.stopPropagation();
          openDrawer();
        });
        userLink.parentElement.insertBefore(pill, userLink.parentElement.firstChild);
        updateIndicators();
      }
    }
  }

  function ensureDrawerDom() {
    if (document.getElementById("mc-lms-backdrop")) return;
    var backdrop = document.createElement("div");
    backdrop.id = "mc-lms-backdrop";
    backdrop.innerHTML =
      "<div id=\"mc-lms-drawer\" role=\"dialog\" aria-label=\"Ba\u011flant\u0131 Merkezi\">" +
      "  <div class=\"mc-lms-head\">" +
      "    <div class=\"mc-lms-title-wrap\">" +
      "      <div class=\"mc-lms-badge-logo\">AI</div>" +
      "      <div>" +
      "        <h2 class=\"mc-lms-title\">Ba\u011flant\u0131 Merkezi</h2>" +
      "        <div class=\"mc-lms-sub\">AI Horde \u00b7 Console Groq \u00b7 OpenRouter \u00b7 NVIDIA \u00b7 One AI \u00b7 Inferway (Tek Aktif Motor)</div>" +
      "      </div>" +
      "    </div>" +
      "    <button type=\"button\" class=\"mc-lms-close\" id=\"mc-lms-close-btn\" aria-label=\"Kapat\">&times;</button>" +
      "  </div>" +
      "  <div class=\"mc-lms-prov-wrap\">" +
      "    <div class=\"mc-lms-prov-bar\" id=\"mc-lms-prov-bar\"></div>" +
      "    <div class=\"mc-lms-prov-note\">Ayn\u0131 anda yaln\u0131zca 1 ba\u011flant\u0131 \u00e7al\u0131\u015f\u0131r; birini etkinle\u015ftirdi\u011finizde di\u011fer be\u015fi durdurulur.</div>" +
      "  </div>" +
      "  <div class=\"mc-lms-tabs\" id=\"mc-lms-tabs\">" +
      "    <button type=\"button\" class=\"mc-lms-tab\" data-tab=\"horde\"><span class=\"mc-lms-dot offline\"></span>AI Horde</button>" +
      "    <button type=\"button\" class=\"mc-lms-tab\" data-tab=\"groq\"><span class=\"mc-lms-dot offline\"></span>Console Groq</button>" +
      "    <button type=\"button\" class=\"mc-lms-tab\" data-tab=\"openrouter\"><span class=\"mc-lms-dot offline\"></span>OpenRouter</button>" +
      "    <button type=\"button\" class=\"mc-lms-tab\" data-tab=\"nvidia\"><span class=\"mc-lms-dot offline\"></span>NVIDIA</button>" +
      "    <button type=\"button\" class=\"mc-lms-tab\" data-tab=\"oneai\"><span class=\"mc-lms-dot offline\"></span>One AI</button>" +
      "    <button type=\"button\" class=\"mc-lms-tab\" data-tab=\"inferway\"><span class=\"mc-lms-dot offline\"></span>Inferway</button>" +
      "    <button type=\"button\" class=\"mc-lms-tab\" data-tab=\"settings\">\u00dcretim &amp; RP</button>" +
      "    <button type=\"button\" class=\"mc-lms-tab\" data-tab=\"logs\">G\u00fcnl\u00fck</button>" +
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

  function maybeLazyLoadCatalog(tabName) {
    if (!state.status || state.busy) return;
    if (tabName === "horde") {
      var hm = (state.status.horde && state.status.horde.models) || [];
      if (hm.length === 0 && !state.fetchedCatalogs.aihorde) {
        state.fetchedCatalogs.aihorde = true;
        refreshTargetCatalog("aihorde");
      }
    } else if (tabName === "groq") {
      var gm = (state.status.groq && state.status.groq.models) || [];
      if (gm.length === 0 && !state.fetchedCatalogs.groq) {
        state.fetchedCatalogs.groq = true;
        refreshTargetCatalog("groq");
      }
    } else if (tabName === "openrouter") {
      var om = (state.status.openrouter && state.status.openrouter.models) || [];
      if (om.length === 0 && !state.fetchedCatalogs.openrouter) {
        state.fetchedCatalogs.openrouter = true;
        refreshTargetCatalog("openrouter");
      }
    } else if (tabName === "nvidia") {
      var nvm = (state.status.nvidia && state.status.nvidia.models) || [];
      if (nvm.length === 0 && !state.fetchedCatalogs.nvidia) {
        state.fetchedCatalogs.nvidia = true;
        refreshTargetCatalog("nvidia");
      }
    } else if (tabName === "oneai") {
      var oam = (state.status.oneai && state.status.oneai.models) || [];
      if (oam.length === 0 && !state.fetchedCatalogs.oneai) {
        state.fetchedCatalogs.oneai = true;
        refreshTargetCatalog("oneai");
      }
    } else if (tabName === "inferway") {
      var iwm = (state.status.inferway && state.status.inferway.models) || [];
      if (iwm.length === 0 && !state.fetchedCatalogs.inferway) {
        state.fetchedCatalogs.inferway = true;
        refreshTargetCatalog("inferway");
      }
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
    state.tab = tabName;
    var bd = document.getElementById("mc-lms-backdrop");
    if (bd) {
      bd.querySelectorAll(".mc-lms-tab").forEach(function (b) {
        b.classList.toggle("active", b.getAttribute("data-tab") === tabName);
      });
    }
    renderDrawerBody();
    maybeLazyLoadCatalog(tabName);
  }

  function providerToTab(prov) {
    if (prov === "aihorde") return "horde";
    if (prov === "groq") return "groq";
    if (prov === "nvidia") return "nvidia";
    if (prov === "oneai") return "oneai";
    if (prov === "inferway") return "inferway";
    return "openrouter";
  }

  function openDrawer(forcedTab) {
    ensureDrawerDom();
    state.open = true;
    clearToast();
    if (forcedTab) {
      state.tab = forcedTab;
    } else if (state.status && state.status.active_provider) {
      state.tab = providerToTab(state.status.active_provider);
    } else {
      state.tab = "openrouter";
    }
    document.getElementById("mc-lms-backdrop").classList.add("open");
    setActiveTab(state.tab);
    renderProviderBar();
    updateTabDots();
    refreshStatus(false);
  }

  function closeDrawer() {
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
      updateIndicators();
      if (state.open) {
        if (silent) {
          renderProviderBar();
          updateTabDots();
          if (state.tab === "logs" && !isDrawerInputFocused()) {
            renderDrawerBody();
          }
        } else {
          renderAll();
          maybeLazyLoadCatalog(state.tab);
        }
      }
    } catch (e) {
      if (state.open && !silent) showToast("Durum al\u0131namad\u0131: " + e.message, "err");
    }
  }

  function syncLocalInferenceStorage(settings, modelKey) {
    try {
      if (modelKey) localStorage.setItem("inference_model", modelKey);
      if (settings) {
        if (settings.temperature != null) localStorage.setItem("inference_temperature", String(settings.temperature));
        if (settings.top_p != null) localStorage.setItem("inference_top-p", String(settings.top_p));
        if (settings.top_k != null) localStorage.setItem("inference_top-k", String(settings.top_k));
      }
    } catch (e) {}
  }

  async function activateExclusiveProvider(provider, switchTab) {
    var names = { aihorde: "AI Horde", groq: "Console Groq", openrouter: "OpenRouter", nvidia: "NVIDIA", oneai: "One AI", inferway: "Inferway" };
    state.busy = true;
    showToast((names[provider] || provider) + " etkinle\u015ftiriliyor ve di\u011fer ba\u011flant\u0131lar durduruluyor...", "info");
    renderProviderBar();
    try {
      var res = await lmsApi("/provider", "POST", { provider: provider });
      syncLocalInferenceStorage(null, "default");
      if (switchTab !== false) {
        state.tab = providerToTab(provider);
      }
      showToast(res.message || ((names[provider] || provider) + " etkinle\u015ftirildi."), "ok");
    } catch (e) {
      showToast("Motor de\u011fi\u015ftirme hatas\u0131: " + e.message, "err");
    } finally {
      state.busy = false;
      await refreshStatus(false);
      setActiveTab(state.tab);
    }
  }

  function renderProviderBar() {
    var bar = document.getElementById("mc-lms-prov-bar");
    if (!bar) return;
    var st = state.status || {};
    var prov = st.active_provider || "openrouter";
    var dis = state.busy ? " disabled" : "";

    bar.innerHTML =
      "<button type=\"button\" class=\"mc-lms-prov-btn" + (prov === "aihorde" ? " active-horde" : "") + "\" id=\"mc-prov-horde\"" + dis + ">" +
      "  <span class=\"mc-lms-prov-top\"><span class=\"mc-lms-dot " + (prov === "aihorde" ? "horde" : "offline") + "\"></span><span>AI Horde</span></span>" +
      "  <span class=\"mc-lms-prov-state\">" + (prov === "aihorde" ? "\u00c7al\u0131\u015f\u0131yor" : "Durduruldu") + "</span>" +
      "</button>" +
      "<button type=\"button\" class=\"mc-lms-prov-btn" + (prov === "groq" ? " active-groq" : "") + "\" id=\"mc-prov-groq\"" + dis + ">" +
      "  <span class=\"mc-lms-prov-top\"><span class=\"mc-lms-dot " + (prov === "groq" ? "groq" : "offline") + "\"></span><span>Console Groq</span></span>" +
      "  <span class=\"mc-lms-prov-state\">" + (prov === "groq" ? "\u00c7al\u0131\u015f\u0131yor" : "Durduruldu") + "</span>" +
      "</button>" +
      "<button type=\"button\" class=\"mc-lms-prov-btn" + (prov === "openrouter" ? " active-or" : "") + "\" id=\"mc-prov-or\"" + dis + ">" +
      "  <span class=\"mc-lms-prov-top\"><span class=\"mc-lms-dot " + (prov === "openrouter" ? "openrouter" : "offline") + "\"></span><span>OpenRouter</span></span>" +
      "  <span class=\"mc-lms-prov-state\">" + (prov === "openrouter" ? "\u00c7al\u0131\u015f\u0131yor" : "Durduruldu") + "</span>" +
      "</button>" +
      "<button type=\"button\" class=\"mc-lms-prov-btn" + (prov === "nvidia" ? " active-nvidia" : "") + "\" id=\"mc-prov-nvidia\"" + dis + ">" +
      "  <span class=\"mc-lms-prov-top\"><span class=\"mc-lms-dot " + (prov === "nvidia" ? "nvidia" : "offline") + "\"></span><span>NVIDIA</span></span>" +
      "  <span class=\"mc-lms-prov-state\">" + (prov === "nvidia" ? "\u00c7al\u0131\u015f\u0131yor" : "Durduruldu") + "</span>" +
      "</button>" +
      "<button type=\"button\" class=\"mc-lms-prov-btn" + (prov === "oneai" ? " active-oneai" : "") + "\" id=\"mc-prov-oneai\"" + dis + ">" +
      "  <span class=\"mc-lms-prov-top\"><span class=\"mc-lms-dot " + (prov === "oneai" ? "oneai" : "offline") + "\"></span><span>One AI</span></span>" +
      "  <span class=\"mc-lms-prov-state\">" + (prov === "oneai" ? "\u00c7al\u0131\u015f\u0131yor" : "Durduruldu") + "</span>" +
      "</button>" +
      "<button type=\"button\" class=\"mc-lms-prov-btn" + (prov === "inferway" ? " active-inferway" : "") + "\" id=\"mc-prov-inferway\"" + dis + ">" +
      "  <span class=\"mc-lms-prov-top\"><span class=\"mc-lms-dot " + (prov === "inferway" ? "inferway" : "offline") + "\"></span><span>Inferway</span></span>" +
      "  <span class=\"mc-lms-prov-state\">" + (prov === "inferway" ? "\u00c7al\u0131\u015f\u0131yor" : "Durduruldu") + "</span>" +
      "</button>";

    document.getElementById("mc-prov-horde").addEventListener("click", function () {
      activateExclusiveProvider("aihorde", true);
    });
    document.getElementById("mc-prov-groq").addEventListener("click", function () {
      activateExclusiveProvider("groq", true);
    });
    document.getElementById("mc-prov-or").addEventListener("click", function () {
      activateExclusiveProvider("openrouter", true);
    });
    document.getElementById("mc-prov-nvidia").addEventListener("click", function () {
      activateExclusiveProvider("nvidia", true);
    });
    document.getElementById("mc-prov-oneai").addEventListener("click", function () {
      activateExclusiveProvider("oneai", true);
    });
    document.getElementById("mc-prov-inferway").addEventListener("click", function () {
      activateExclusiveProvider("inferway", true);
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
      body.innerHTML = toastHtml + "<div class=\"mc-lms-card\">Ba\u011flant\u0131 durumu y\u00fckleniyor...</div>";
      return;
    }

    if (state.tab === "horde") {
      renderHordeTab(body, st, toastHtml);
    } else if (state.tab === "groq") {
      renderGroqTab(body, st, toastHtml);
    } else if (state.tab === "openrouter") {
      renderOpenRouterTab(body, st, toastHtml);
    } else if (state.tab === "nvidia") {
      renderNvidiaTab(body, st, toastHtml);
    } else if (state.tab === "oneai") {
      renderOneAITab(body, st, toastHtml);
    } else if (state.tab === "inferway") {
      renderInferwayTab(body, st, toastHtml);
    } else if (state.tab === "settings") {
      renderSettingsTab(body, st, toastHtml);
    } else {
      renderLogsTab(body, st, toastHtml);
    }
  }

  /* ==================== MENU 1: AI HORDE ==================== */
  function renderHordeTab(body, st, toastHtml) {
    var h = st.horde || {};
    var hs = h.settings || {};
    var u = h.user || {};
    var sel = h.selected_model || hs.selected_model || "Qwen/Qwen3.8-27B";
    var selSt = h.selected_model_status || {};
    var isActive = st.active_provider === "aihorde";

    var banner =
      "<div class=\"mc-engine-banner " + (isActive ? "running-horde" : "stopped") + "\">" +
      "  <div>" +
      "    <div class=\"mc-engine-banner-title\"><span class=\"mc-lms-dot " + (isActive ? "horde" : "offline") + "\"></span>" +
      (isActive ? "AI Horde \u00c7al\u0131\u015f\u0131yor (Aktif Motor)" : "AI Horde Durduruldu (Pasif)") + "</div>" +
      "    <div class=\"mc-engine-banner-sub\">" +
      (isActive ? "Di\u011fer t\u00fcm motorlar durduruldu." : "Etkinle\u015ftirildi\u011finde di\u011fer t\u00fcm ba\u011flant\u0131lar otomatik durdurulur.") +
      "    </div>" +
      "  </div>" +
      (isActive
        ? "<span class=\"mc-lms-tag purple\">Aktif</span>"
        : "<button type=\"button\" class=\"mc-lms-btn horde-btn\" id=\"h-activate-only\"" + (state.busy ? " disabled" : "") + ">Etkinle\u015ftir</button>") +
      "</div>";

    var userBadge = u.valid
      ? "<span class=\"mc-lms-tag green\">" + esc(u.username) + " \u00b7 Kudos: " + esc(Math.round(u.kudos || 0)) + "</span>"
      : "<span class=\"mc-lms-tag amber\">" + esc(u.error || "Yenile ile do\u011frula") + "</span>";

    var selStatusBadge = selSt.online
      ? "<span class=\"mc-lms-tag green\">\u00c7evrimi\u00e7i (" + esc(selSt.workers) + " worker \u00b7 ETA " + esc(selSt.eta || 0) + "s)</span>"
      : selSt.maintenance_only
        ? "<span class=\"mc-lms-tag amber\">Bak\u0131mda (" + esc(selSt.maint_workers || 1) + " worker) \u2014 Yedek haz\u0131r</span>"
        : "<span class=\"mc-lms-tag\">Durum i\u00e7in Yenile</span>";

    var testHtml = "";
    if (state.hordeTestResult) {
      var tr = state.hordeTestResult;
      testHtml =
        "<div class=\"mc-lms-toast show " + (tr.ok ? "ok" : "err") + "\" style=\"margin-top:10px;\">" +
        (tr.ok
          ? "<strong>AI Horde Testi Ba\u015far\u0131l\u0131!</strong> (" +
            esc(tr.model) + (tr.worker_name ? " \u00b7 " + esc(tr.worker_name) : "") + " \u00b7 " + esc(tr.latency_ms) + " ms)<br><em>" +
            esc(tr.reply) + "</em>"
          : "<strong>AI Horde Hatas\u0131:</strong> " + esc(tr.error)) +
        "</div>";
    }

    var q = (state.hordeSearch || "").trim().toLowerCase();
    var allHModels = h.models || [];
    var hModels = allHModels.filter(function (m) {
      if (!q) return true;
      return (m.name || "").toLowerCase().indexOf(q) !== -1;
    });

    var rowsHtml = hModels
      .map(function (m) {
        var isSel = (m.name || "").toLowerCase() === sel.toLowerCase();
        var tags = [];
        if (m.online) {
          tags.push("<span class=\"mc-lms-tag green\">" + esc(m.workers) + " worker</span>");
          tags.push("<span class=\"mc-lms-tag\">ETA " + esc(m.eta || 0) + "s</span>");
        } else if (m.maintenance_only) {
          tags.push("<span class=\"mc-lms-tag amber\">Bak\u0131mda (Maint)</span>");
        } else {
          tags.push("<span class=\"mc-lms-tag red\">\u00c7evrimd\u0131\u015f\u0131</span>");
        }
        if (m.max_context_length) {
          tags.push("<span class=\"mc-lms-tag blue\">" + esc(fmtCtx(m.max_context_length)) + " ctx</span>");
        }
        return (
          "<div class=\"mc-lms-model-row" + (isSel ? " is-selected-horde" : "") + "\">" +
          "  <div class=\"mc-lms-model-info\">" +
          "    <div class=\"mc-lms-model-name\">" + esc(m.name) + "</div>" +
          "    <div class=\"mc-lms-tags\">" + tags.join("") + "</div>" +
          "  </div>" +
          "  <button type=\"button\" class=\"" + (isSel && isActive ? "mc-lms-btn success" : "mc-lms-btn horde-btn") + " mc-horde-pick\" data-model=\"" + esc(m.name) + "\"" +
          (state.busy ? " disabled" : "") + ">" + (isSel && isActive ? "Aktif" : "Se\u00e7 & Etkinle\u015ftir") + "</button>" +
          "</div>"
        );
      })
      .join("");

    if (!rowsHtml) {
      rowsHtml = "<div class=\"mc-lms-card\" style=\"color:#9ca3af;font-size:12.5px;\">AI Horde model listesi y\u00fckleniyor veya bo\u015f. Yenile butonuna bas\u0131n.</div>";
    }

    body.innerHTML =
      toastHtml +
      banner +
      "<div class=\"mc-lms-card" + (isActive ? " horde-active-card" : "") + "\">" +
      "  <div style=\"display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px;\">" +
      "    <div class=\"mc-lms-card-label\" style=\"margin:0;\">AI Horde API Yap\u0131land\u0131rmas\u0131</div>" +
      "    " + userBadge +
      "  </div>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label>API Anahtar\u0131 (API Key)</label>" +
      "    <div class=\"mc-lms-key-row\">" +
      "      <input type=\"" + (state.showHordeKey ? "text" : "password") + "\" class=\"mc-lms-input\" id=\"h-apikey\" value=\"" + esc(hs.api_key || "") + "\" placeholder=\"AI Horde API anahtar\u0131...\">" +
      "      <button type=\"button\" class=\"mc-lms-btn\" id=\"h-toggle-key\">" + (state.showHordeKey ? "Gizle" : "G\u00f6ster") + "</button>" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label><span>Hedef Model</span>" + selStatusBadge + "</label>" +
      "    <input type=\"text\" class=\"mc-lms-input\" id=\"h-model\" value=\"" + esc(sel) + "\" placeholder=\"\u00d6rn: Qwen/Qwen3.8-27B\">" +
      "    <div class=\"mc-lms-hint\">" +
      (h.last_used_model ? "Son yan\u0131t veren model: <strong>" + esc(h.last_used_model) + "</strong>" : "A\u015fa\u011f\u0131daki t\u00fcm LLM modellerinden birini se\u00e7ebilirsiniz.") +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Ba\u011flam (Context)</label>" +
      "      <select class=\"mc-lms-select\" id=\"h-ctx\">" +
      [4096, 8192, 16384, 32768]
        .map(function (c) {
          return "<option value=\"" + c + "\"" + (Number(hs.max_context_length || 8192) === c ? " selected" : "") + ">" + c + " token</option>";
        })
        .join("") +
      "      </select>" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Max Yan\u0131t (Token)</label>" +
      "      <input type=\"number\" class=\"mc-lms-input\" id=\"h-maxlen\" min=\"64\" max=\"1024\" value=\"" + esc(hs.max_length || 480) + "\">" +
      "    </div>" +
      "  </div>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"h-fallback\"" + (hs.auto_fallback !== false ? " checked" : "") + "> <span>Hedef model bak\u0131mdaysa otomatik en h\u0131zl\u0131 Qwen yede\u011fine ge\u00e7</span></label>" +
      "  <div style=\"display:flex;gap:8px;margin-top:8px;\">" +
      "    <button type=\"button\" class=\"mc-lms-btn horde-btn\" id=\"h-save-btn\" style=\"flex:1;\"" + (state.busy ? " disabled" : "") + ">Kaydet &amp; Etkinle\u015ftir</button>" +
      "    <button type=\"button\" class=\"mc-lms-btn success\" id=\"h-test-btn\"" + (state.busy ? " disabled" : "") + ">Canl\u0131 Test</button>" +
      "    <button type=\"button\" class=\"mc-lms-btn\" id=\"h-refresh-btn\"" + (state.busy ? " disabled" : "") + ">Yenile</button>" +
      "  </div>" +
      testHtml +
      "</div>" +
      "<input type=\"text\" class=\"mc-lms-search\" id=\"h-search\" placeholder=\"AI Horde modellerinde ara (Qwen, Gemma, Skyfall, Rocinante, Stheno)...\" value=\"" + esc(state.hordeSearch) + "\">" +
      "<div style=\"font-size:12px;color:#a1a1aa;margin-bottom:8px;\">" +
      esc(h.online_models_count || 0) + " \u00e7evrimi\u00e7i \u00b7 Toplam " + esc(allHModels.length) + " AI Horde LLM modeli (" + esc(hModels.length) + " g\u00f6steriliyor)</div>" +
      "<div class=\"mc-lms-model-list\">" + rowsHtml + "</div>";

    var actBtn = document.getElementById("h-activate-only");
    if (actBtn) {
      actBtn.addEventListener("click", function () {
        activateExclusiveProvider("aihorde", true);
      });
    }

    document.getElementById("h-toggle-key").addEventListener("click", function () {
      state.showHordeKey = !state.showHordeKey;
      renderDrawerBody();
    });

    var hsEl = document.getElementById("h-search");
    if (hsEl) {
      hsEl.addEventListener("input", function () {
        state.hordeSearch = hsEl.value;
        var pos = hsEl.selectionStart;
        renderDrawerBody();
        var nhs = document.getElementById("h-search");
        if (nhs) {
          nhs.focus();
          try { nhs.setSelectionRange(pos, pos); } catch (e) {}
        }
      });
    }

    document.getElementById("h-save-btn").addEventListener("click", async function () {
      var patch = {
        api_key: document.getElementById("h-apikey").value.trim(),
        selected_model: document.getElementById("h-model").value.trim() || "Qwen/Qwen3.8-27B",
        max_context_length: parseInt(document.getElementById("h-ctx").value, 10) || 8192,
        max_length: parseInt(document.getElementById("h-maxlen").value, 10) || 480,
        auto_fallback: document.getElementById("h-fallback").checked,
        activate_provider: true
      };
      state.busy = true;
      showToast("AI Horde kaydediliyor ve etkinle\u015ftiriliyor (di\u011ferleri durduruluyor)...", "info");
      try {
        var res = await hordeApi("/settings", "POST", patch);
        syncLocalInferenceStorage(null, "default");
        var uInfo = (res.status && res.status.user) || {};
        showToast(
          "AI Horde etkinle\u015ftirildi (Console Groq & OpenRouter durduruldu). Model: " +
            patch.selected_model + (uInfo.valid ? " \u00b7 " + uInfo.username : ""),
          "ok"
        );
      } catch (e) {
        showToast("Kaydetme hatas\u0131: " + e.message, "err");
      } finally {
        state.busy = false;
        await refreshStatus(false);
      }
    });

    document.getElementById("h-test-btn").addEventListener("click", async function () {
      state.busy = true;
      state.hordeTestResult = null;
      showToast("AI Horde canl\u0131 yan\u0131t testi g\u00f6nderiliyor...", "info");
      renderDrawerBody();
      try {
        state.hordeTestResult = await hordeApi("/test", "POST", {});
        clearToast();
      } catch (e) {
        state.hordeTestResult = { ok: false, error: e.message };
      } finally {
        state.busy = false;
        await refreshStatus(false);
      }
    });

    document.getElementById("h-refresh-btn").addEventListener("click", async function () {
      state.busy = true;
      showToast("AI Horde t\u00fcm modeller yenileniyor...", "info");
      try {
        await refreshTargetCatalog("aihorde");
        showToast("AI Horde model listesi g\u00fcncellendi.", "ok");
      } catch (e) {
        showToast(e.message, "err");
      } finally {
        state.busy = false;
        renderAll();
      }
    });

    body.querySelectorAll(".mc-horde-pick").forEach(function (btn) {
      btn.addEventListener("click", async function () {
        var mname = btn.getAttribute("data-model");
        state.busy = true;
        showToast("AI Horde se\u00e7iliyor (" + mname + ") ve di\u011fer ba\u011flant\u0131lar durduruluyor...", "info");
        try {
          await hordeApi("/settings", "POST", { selected_model: mname, activate_provider: true });
          syncLocalInferenceStorage(null, "default");
          showToast(mname + " aktif! Di\u011fer ba\u011flant\u0131lar durduruldu.", "ok");
        } catch (e) {
          showToast(e.message, "err");
        } finally {
          state.busy = false;
          await refreshStatus(false);
        }
      });
    });
  }

  /* ==================== MENU 2: CONSOLE GROQ ==================== */
  function renderGroqTab(body, st, toastHtml) {
    var g = st.groq || {};
    var gs = g.settings || {};
    var sel = g.selected_model || gs.selected_model || "qwen/qwen3.8-27b";
    var selSt = g.selected_model_status || {};
    var isActive = st.active_provider === "groq";

    var banner =
      "<div class=\"mc-engine-banner " + (isActive ? "running-groq" : "stopped") + "\">" +
      "  <div>" +
      "    <div class=\"mc-engine-banner-title\"><span class=\"mc-lms-dot " + (isActive ? "groq" : "offline") + "\"></span>" +
      (isActive ? "Console Groq \u00c7al\u0131\u015f\u0131yor (Aktif Motor)" : "Console Groq Durduruldu (Pasif)") + "</div>" +
      "    <div class=\"mc-engine-banner-sub\">" +
      (isActive ? "Di\u011fer t\u00fcm motorlar durduruldu." : "Etkinle\u015ftirildi\u011finde di\u011fer t\u00fcm ba\u011flant\u0131lar otomatik durdurulur.") +
      "    </div>" +
      "  </div>" +
      (isActive
        ? "<span class=\"mc-lms-tag orange\">Aktif</span>"
        : "<button type=\"button\" class=\"mc-lms-btn groq-btn\" id=\"g-activate-only\"" + (state.busy ? " disabled" : "") + ">Etkinle\u015ftir</button>") +
      "</div>";

    var connBadge = g.connected
      ? "<span class=\"mc-lms-tag green\">Ba\u011fl\u0131 \u00b7 " + esc(g.chat_models_count || 0) + " LLM / " + esc(g.total_models_count || 0) + " Toplam</span>"
      : "<span class=\"mc-lms-tag amber\">" + esc(g.last_error || "Yenile ile do\u011frula") + "</span>";

    var selBadge = selSt && selSt.id
      ? "<span class=\"mc-lms-tag orange\">" + esc(selSt.owned_by || "Groq") + " \u00b7 " + esc(fmtCtx(selSt.context_window)) + " ctx</span>"
      : "<span class=\"mc-lms-tag\">Model ID</span>";

    var testHtml = "";
    if (state.groqTestResult) {
      var tr = state.groqTestResult;
      testHtml =
        "<div class=\"mc-lms-toast show " + (tr.ok ? "ok" : "err") + "\" style=\"margin-top:10px;\">" +
        (tr.ok
          ? "<strong>Console Groq Testi Ba\u015far\u0131l\u0131!</strong> (" +
            esc(tr.model) + " \u00b7 " + esc(tr.latency_ms) + " ms" +
            (tr.tokens_per_sec ? " \u00b7 " + esc(tr.tokens_per_sec) + " tok/s" : "") +
            ")<br><em>" + esc(tr.reply) + "</em>"
          : "<strong>Console Groq Hatas\u0131:</strong> " + esc(tr.error)) +
        "</div>";
    }

    var q = (state.groqSearch || "").trim().toLowerCase();
    var allGModels = g.models || [];
    var gModels = allGModels.filter(function (m) {
      if (!state.showGroqOther && !m.is_chat) return false;
      if (!q) return true;
      return (
        (m.id || "").toLowerCase().indexOf(q) !== -1 ||
        (m.owned_by || "").toLowerCase().indexOf(q) !== -1 ||
        (m.category || "").toLowerCase().indexOf(q) !== -1
      );
    });

    var rowsHtml = gModels
      .map(function (m) {
        var isSel = (m.id || "").toLowerCase() === sel.toLowerCase();
        var tags = [];
        if (m.category === "llm") {
          tags.push("<span class=\"mc-lms-tag green\">Sohbet LLM</span>");
        } else if (m.category === "guard") {
          tags.push("<span class=\"mc-lms-tag amber\">Guard / G\u00fcvenlik</span>");
        } else if (m.category === "tts") {
          tags.push("<span class=\"mc-lms-tag purple\">Ses / TTS</span>");
        } else if (m.category === "stt") {
          tags.push("<span class=\"mc-lms-tag purple\">Ses / STT</span>");
        }
        if (m.owned_by) tags.push("<span class=\"mc-lms-tag\">" + esc(m.owned_by) + "</span>");
        if (m.context_window) tags.push("<span class=\"mc-lms-tag blue\">" + esc(fmtCtx(m.context_window)) + " ctx</span>");
        if (m.max_completion_tokens) tags.push("<span class=\"mc-lms-tag\">Max " + esc(fmtCtx(m.max_completion_tokens)) + " out</span>");

        var actionBtn = m.is_chat
          ? "<button type=\"button\" class=\"" + (isSel && isActive ? "mc-lms-btn success" : "mc-lms-btn groq-btn") + " mc-groq-pick\" data-model=\"" + esc(m.id) + "\"" +
            (state.busy ? " disabled" : "") + ">" + (isSel && isActive ? "Aktif" : "Se\u00e7 & Etkinle\u015ftir") + "</button>"
          : "<span class=\"mc-lms-tag\">Sohbet D\u0131\u015f\u0131</span>";

        return (
          "<div class=\"mc-lms-model-row" + (isSel ? " is-selected-groq" : "") + "\">" +
          "  <div class=\"mc-lms-model-info\">" +
          "    <div class=\"mc-lms-model-name\">" + esc(m.id) + "</div>" +
          "    <div class=\"mc-lms-tags\">" + tags.join("") + "</div>" +
          "  </div>" +
          "  " + actionBtn +
          "</div>"
        );
      })
      .join("");

    if (!rowsHtml) {
      rowsHtml = "<div class=\"mc-lms-card\" style=\"color:#9ca3af;font-size:12.5px;\">Groq model listesi y\u00fckleniyor veya bo\u015f. Yenile butonuna bas\u0131n.</div>";
    }

    body.innerHTML =
      toastHtml +
      banner +
      "<div class=\"mc-lms-card" + (isActive ? " groq-active-card" : "") + "\">" +
      "  <div style=\"display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px;\">" +
      "    <div class=\"mc-lms-card-label\" style=\"margin:0;\">Console Groq API Yap\u0131land\u0131rmas\u0131</div>" +
      "    " + connBadge +
      "  </div>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label>Groq API Anahtar\u0131 (console.groq.com)</label>" +
      "    <div class=\"mc-lms-key-row\">" +
      "      <input type=\"" + (state.showGroqKey ? "text" : "password") + "\" class=\"mc-lms-input\" id=\"g-apikey\" value=\"" + esc(gs.api_key || "") + "\" placeholder=\"gsk_...\">" +
      "      <button type=\"button\" class=\"mc-lms-btn\" id=\"g-toggle-key\">" + (state.showGroqKey ? "Gizle" : "G\u00f6ster") + "</button>" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label><span>Se\u00e7ili Model</span>" + selBadge + "</label>" +
      "    <input type=\"text\" class=\"mc-lms-input\" id=\"g-model\" value=\"" + esc(sel) + "\" placeholder=\"\u00d6rn: qwen/qwen3.8-27b\">" +
      "    <div class=\"mc-lms-hint\">" +
      (g.last_used_model ? "Son yan\u0131t veren model: <strong>" + esc(g.last_used_model) + "</strong>" : "A\u015fa\u011f\u0131daki listeden t\u00fcm Groq LLM modellerini se\u00e7ebilirsiniz.") +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Ba\u011flam (Context)</label>" +
      "      <select class=\"mc-lms-select\" id=\"g-ctx\">" +
      [4096, 8192, 16384, 32768, 65536, 131072]
        .map(function (c) {
          return "<option value=\"" + c + "\"" + (Number(gs.max_context_length || 16384) === c ? " selected" : "") + ">" + c + " token</option>";
        })
        .join("") +
      "      </select>" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Max Yan\u0131t (Token)</label>" +
      "      <input type=\"number\" class=\"mc-lms-input\" id=\"g-maxtok\" min=\"64\" max=\"8192\" value=\"" + esc(gs.max_tokens || 600) + "\">" +
      "    </div>" +
      "  </div>" +
      "  <div style=\"display:flex;gap:8px;margin-top:8px;\">" +
      "    <button type=\"button\" class=\"mc-lms-btn groq-btn\" id=\"g-save-btn\" style=\"flex:1;\"" + (state.busy ? " disabled" : "") + ">Kaydet &amp; Etkinle\u015ftir</button>" +
      "    <button type=\"button\" class=\"mc-lms-btn success\" id=\"g-test-btn\"" + (state.busy ? " disabled" : "") + ">Canl\u0131 Test</button>" +
      "    <button type=\"button\" class=\"mc-lms-btn\" id=\"g-refresh-btn\"" + (state.busy ? " disabled" : "") + ">Yenile</button>" +
      "  </div>" +
      testHtml +
      "</div>" +
      "<input type=\"text\" class=\"mc-lms-search\" id=\"g-search\" placeholder=\"Groq modellerinde ara (qwen, gpt-oss, allam, whisper, guard)...\" value=\"" + esc(state.groqSearch) + "\">" +
      "<div style=\"display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;font-size:12px;color:#a1a1aa;\">" +
      "  <span>" + esc(g.chat_models_count || 0) + " sohbet LLM \u00b7 Toplam " + esc(allGModels.length) + " Groq modeli</span>" +
      "  <label style=\"display:flex;align-items:center;gap:5px;cursor:pointer;\">" +
      "    <input type=\"checkbox\" id=\"g-show-other\"" + (state.showGroqOther ? " checked" : "") + "> Guard &amp; Ses modelleri" +
      "  </label>" +
      "</div>" +
      "<div class=\"mc-lms-model-list\">" + rowsHtml + "</div>";

    var actBtn = document.getElementById("g-activate-only");
    if (actBtn) {
      actBtn.addEventListener("click", function () {
        activateExclusiveProvider("groq", true);
      });
    }

    document.getElementById("g-toggle-key").addEventListener("click", function () {
      state.showGroqKey = !state.showGroqKey;
      renderDrawerBody();
    });

    var gsEl = document.getElementById("g-search");
    if (gsEl) {
      gsEl.addEventListener("input", function () {
        state.groqSearch = gsEl.value;
        var pos = gsEl.selectionStart;
        renderDrawerBody();
        var ngs = document.getElementById("g-search");
        if (ngs) {
          ngs.focus();
          try { ngs.setSelectionRange(pos, pos); } catch (e) {}
        }
      });
    }

    var gOtherCb = document.getElementById("g-show-other");
    if (gOtherCb) {
      gOtherCb.addEventListener("change", function () {
        state.showGroqOther = gOtherCb.checked;
        renderDrawerBody();
      });
    }

    document.getElementById("g-save-btn").addEventListener("click", async function () {
      var patch = {
        api_key: document.getElementById("g-apikey").value.trim(),
        selected_model: document.getElementById("g-model").value.trim() || "qwen/qwen3.8-27b",
        max_context_length: parseInt(document.getElementById("g-ctx").value, 10) || 16384,
        max_tokens: parseInt(document.getElementById("g-maxtok").value, 10) || 600,
        activate_provider: true
      };
      state.busy = true;
      showToast("Console Groq kaydediliyor ve etkinle\u015ftiriliyor (di\u011ferleri durduruluyor)...", "info");
      try {
        await groqApi("/settings", "POST", patch);
        syncLocalInferenceStorage(null, "default");
        showToast("Console Groq etkinle\u015ftirildi (AI Horde & OpenRouter durduruldu). Model: " + patch.selected_model, "ok");
      } catch (e) {
        showToast("Kaydetme hatas\u0131: " + e.message, "err");
      } finally {
        state.busy = false;
        await refreshStatus(false);
      }
    });

    document.getElementById("g-test-btn").addEventListener("click", async function () {
      state.busy = true;
      state.groqTestResult = null;
      showToast("Console Groq canl\u0131 yan\u0131t testi g\u00f6nderiliyor...", "info");
      renderDrawerBody();
      try {
        state.groqTestResult = await groqApi("/test", "POST", {});
        clearToast();
      } catch (e) {
        state.groqTestResult = { ok: false, error: e.message };
      } finally {
        state.busy = false;
        await refreshStatus(false);
      }
    });

    document.getElementById("g-refresh-btn").addEventListener("click", async function () {
      state.busy = true;
      showToast("Console Groq model listesi yenileniyor...", "info");
      try {
        await refreshTargetCatalog("groq");
        showToast("Console Groq modelleri g\u00fcncellendi.", "ok");
      } catch (e) {
        showToast(e.message, "err");
      } finally {
        state.busy = false;
        renderAll();
      }
    });

    body.querySelectorAll(".mc-groq-pick").forEach(function (btn) {
      btn.addEventListener("click", async function () {
        var mid = btn.getAttribute("data-model");
        state.busy = true;
        showToast("Console Groq se\u00e7iliyor (" + mid + ") ve di\u011fer ba\u011flant\u0131lar durduruluyor...", "info");
        try {
          await groqApi("/settings", "POST", { selected_model: mid, activate_provider: true });
          syncLocalInferenceStorage(null, "default");
          showToast(mid + " aktif! Di\u011fer ba\u011flant\u0131lar durduruldu.", "ok");
        } catch (e) {
          showToast(e.message, "err");
        } finally {
          state.busy = false;
          await refreshStatus(false);
        }
      });
    });
  }

  /* ==================== MENU 2B: OPENROUTER ==================== */
  function renderOpenRouterTab(body, st, toastHtml) {
    var o = st.openrouter || {};
    var os = o.settings || {};
    var ki = o.key_info || {};
    var sel = o.selected_model || os.selected_model || "nvidia/nemotron-3-ultra-550b-a55b:free";
    var selSt = o.selected_model_status || {};
    var isActive = st.active_provider === "openrouter";

    var banner =
      "<div class=\"mc-engine-banner " + (isActive ? "running-or" : "stopped") + "\">" +
      "  <div>" +
      "    <div class=\"mc-engine-banner-title\"><span class=\"mc-lms-dot " + (isActive ? "openrouter" : "offline") + "\"></span>" +
      (isActive ? "OpenRouter \u00c7al\u0131\u015f\u0131yor (Aktif Motor)" : "OpenRouter Durduruldu (Pasif)") + "</div>" +
      "    <div class=\"mc-engine-banner-sub\">" +
      (isActive ? "Di\u011fer t\u00fcm motorlar durduruldu." : "Etkinle\u015ftirildi\u011finde di\u011fer t\u00fcm ba\u011flant\u0131lar otomatik durdurulur.") +
      "    </div>" +
      "  </div>" +
      (isActive
        ? "<span class=\"mc-lms-tag cyan\">Aktif</span>"
        : "<button type=\"button\" class=\"mc-lms-btn or-btn\" id=\"or-activate-only\"" + (state.busy ? " disabled" : "") + ">Etkinle\u015ftir</button>") +
      "</div>";

    var remCr = Number(ki.remaining_credits || 0);
    var keyBadge = ki.valid
      ? (remCr > 0
          ? "<span class=\"mc-lms-tag green\">Kredi: $" + esc(remCr.toFixed(2)) + " \u00b7 " + esc(o.chat_models_count || 0) + " LLM</span>"
          : "<span class=\"mc-lms-tag cyan\">\u00dccretsiz Plan \u00b7 G\u00fcnl\u00fck " + esc(ki.daily_free_remaining != null ? ki.daily_free_remaining : 50) + "/" + esc(ki.daily_free_limit || 50) + "</span>")
      : "<span class=\"mc-lms-tag amber\">" + esc(ki.error || o.last_error || "Yenile ile do\u011frula") + "</span>";

    var selBadge = selSt && selSt.id
      ? "<span class=\"mc-lms-tag " + (selSt.is_free ? "green" : "amber") + "\">" + esc(selSt.price_label || "") + " \u00b7 " + esc(fmtCtx(selSt.context_window)) + " ctx</span>"
      : "<span class=\"mc-lms-tag\">Model ID</span>";

    var testHtml = "";
    if (state.orTestResult) {
      var tr = state.orTestResult;
      testHtml =
        "<div class=\"mc-lms-toast show " + (tr.ok ? "ok" : "err") + "\" style=\"margin-top:10px;\">" +
        (tr.ok
          ? "<strong>OpenRouter Testi Ba\u015far\u0131l\u0131!</strong> (" +
            esc(tr.model) + " \u00b7 " + esc(tr.latency_ms) + " ms" +
            (tr.tokens_per_sec ? " \u00b7 " + esc(tr.tokens_per_sec) + " tok/s" : "") +
            ")<br><em>" + esc(tr.reply) + "</em>"
          : "<strong>OpenRouter Hatas\u0131:</strong> " + esc(tr.error)) +
        "</div>";
    }

    var q = (state.orSearch || "").trim().toLowerCase();
    var allModels = (o.models || []).filter(function (m) { return m.is_chat; });
    var filtered = allModels.filter(function (m) {
      if (state.orFilter === "free" && !m.is_free) return false;
      if (!q) return true;
      return (
        (m.id || "").toLowerCase().indexOf(q) !== -1 ||
        (m.name || "").toLowerCase().indexOf(q) !== -1 ||
        (m.owned_by || "").toLowerCase().indexOf(q) !== -1
      );
    });

    var maxRender = 90;
    var visible = filtered.slice(0, maxRender);
    var rowsHtml = visible
      .map(function (m) {
        var isSel = (m.id || "").toLowerCase() === sel.toLowerCase();
        var tags = [];
        if (m.is_free) {
          tags.push("<span class=\"mc-lms-tag green\">\u00dccretsiz (Free)</span>");
        } else {
          tags.push("<span class=\"mc-lms-tag amber\">" + esc(m.price_label) + "</span>");
        }
        if (m.context_window) tags.push("<span class=\"mc-lms-tag blue\">" + esc(fmtCtx(m.context_window)) + " ctx</span>");
        if (m.vision) tags.push("<span class=\"mc-lms-tag purple\">Vision</span>");

        return (
          "<div class=\"mc-lms-model-row" + (isSel ? " is-selected-or" : "") + "\">" +
          "  <div class=\"mc-lms-model-info\">" +
          "    <div class=\"mc-lms-model-name\">" + esc(m.name || m.id) + "</div>" +
          "    <div class=\"mc-lms-model-key\" title=\"" + esc(m.id) + "\">" + esc(m.id) + "</div>" +
          "    <div class=\"mc-lms-tags\">" + tags.join("") + "</div>" +
          "  </div>" +
          "  <button type=\"button\" class=\"" + (isSel && isActive ? "mc-lms-btn success" : "mc-lms-btn or-btn") + " mc-or-pick\" data-model=\"" + esc(m.id) + "\"" +
          (state.busy ? " disabled" : "") + ">" + (isSel && isActive ? "Aktif" : "Se\u00e7 & Etkinle\u015ftir") + "</button>" +
          "</div>"
        );
      })
      .join("");

    if (filtered.length > maxRender) {
      rowsHtml += "<div class=\"mc-lms-card\" style=\"color:#a1a1aa;font-size:12px;text-align:center;\">Toplam " + esc(filtered.length) + " modelden ilk " + maxRender + " tanesi g\u00f6steriliyor. Di\u011ferlerini bulmak i\u00e7in yukar\u0131dan aray\u0131n (Claude, GPT, DeepSeek, Qwen, Gemma, Llama...).</div>";
    }
    if (!rowsHtml) {
      rowsHtml = "<div class=\"mc-lms-card\" style=\"color:#9ca3af;font-size:12.5px;\">OpenRouter model listesi y\u00fckleniyor veya e\u015fle\u015fme yok. Yenile butonuna bas\u0131n.</div>";
    }

    body.innerHTML =
      toastHtml +
      banner +
      "<div class=\"mc-lms-card" + (isActive ? " or-active-card" : "") + "\">" +
      "  <div style=\"display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px;\">" +
      "    <div class=\"mc-lms-card-label\" style=\"margin:0;\">OpenRouter API Yap\u0131land\u0131rmas\u0131</div>" +
      "    " + keyBadge +
      "  </div>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label>OpenRouter API Anahtar\u0131 (openrouter.ai)</label>" +
      "    <div class=\"mc-lms-key-row\">" +
      "      <input type=\"" + (state.showOrKey ? "text" : "password") + "\" class=\"mc-lms-input\" id=\"or-apikey\" value=\"" + esc(os.api_key || "") + "\" placeholder=\"sk-or-v1-...\">" +
      "      <button type=\"button\" class=\"mc-lms-btn\" id=\"or-toggle-key\">" + (state.showOrKey ? "Gizle" : "G\u00f6ster") + "</button>" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label><span>Se\u00e7ili Model</span>" + selBadge + "</label>" +
      "    <input type=\"text\" class=\"mc-lms-input\" id=\"or-model\" value=\"" + esc(sel) + "\" placeholder=\"\u00d6rn: nvidia/nemotron-3-ultra-550b-a55b:free\">" +
      "    <div class=\"mc-lms-hint\">" +
      (o.last_used_model ? "Son yan\u0131t veren model: <strong>" + esc(o.last_used_model) + "</strong>" : "A\u015fa\u011f\u0131daki listeden \u00fccretsiz veya t\u00fcm OpenRouter modellerini se\u00e7ebilirsiniz.") +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Ba\u011flam (Context)</label>" +
      "      <select class=\"mc-lms-select\" id=\"or-ctx\">" +
      [8192, 16384, 32768, 65536, 131072, 262144]
        .map(function (c) {
          return "<option value=\"" + c + "\"" + (Number(os.max_context_length || 32768) === c ? " selected" : "") + ">" + c + " token</option>";
        })
        .join("") +
      "      </select>" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Max Yan\u0131t (Token)</label>" +
      "      <input type=\"number\" class=\"mc-lms-input\" id=\"or-maxtok\" min=\"64\" max=\"8192\" value=\"" + esc(os.max_tokens || 650) + "\">" +
      "    </div>" +
      "  </div>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"or-fallback\"" + (os.auto_fallback !== false ? " checked" : "") + "> <span>Se\u00e7ilen \u00fccretsiz model yo\u011funsa (HTTP 429) otomatik yedek \u00fccretsiz modele ge\u00e7</span></label>" +
      "  <div style=\"display:flex;gap:8px;margin-top:8px;\">" +
      "    <button type=\"button\" class=\"mc-lms-btn or-btn\" id=\"or-save-btn\" style=\"flex:1;\"" + (state.busy ? " disabled" : "") + ">Kaydet &amp; Etkinle\u015ftir</button>" +
      "    <button type=\"button\" class=\"mc-lms-btn success\" id=\"or-test-btn\"" + (state.busy ? " disabled" : "") + ">Canl\u0131 Test</button>" +
      "    <button type=\"button\" class=\"mc-lms-btn\" id=\"or-refresh-btn\"" + (state.busy ? " disabled" : "") + ">Yenile</button>" +
      "  </div>" +
      testHtml +
      "</div>" +
      "<div class=\"mc-or-filter-row\">" +
      "  <button type=\"button\" class=\"mc-or-filter-btn" + (state.orFilter === "free" ? " active" : "") + "\" id=\"or-flt-free\">\u00dccretsiz / Hemen Ula\u015f\u0131labilir (" + esc(o.free_models_count || 0) + ")</button>" +
      "  <button type=\"button\" class=\"mc-or-filter-btn" + (state.orFilter === "all" ? " active" : "") + "\" id=\"or-flt-all\">T\u00fcm OpenRouter Modelleri (" + esc(o.chat_models_count || allModels.length) + ")</button>" +
      "</div>" +
      "<input type=\"text\" class=\"mc-lms-search\" id=\"or-search\" placeholder=\"OpenRouter modellerinde ara (nemotron, gemma, ernie, claude, deepseek, qwen)...\" value=\"" + esc(state.orSearch) + "\">" +
      "<div style=\"font-size:12px;color:#a1a1aa;margin-bottom:8px;\">" +
      esc(filtered.length) + " sohbet LLM e\u015fle\u015fti \u00b7 " + esc(o.free_models_count || 0) + " \u00fccretsiz / " + esc(o.chat_models_count || allModels.length) + " toplam</div>" +
      "<div class=\"mc-lms-model-list\">" + rowsHtml + "</div>";

    var actBtn = document.getElementById("or-activate-only");
    if (actBtn) {
      actBtn.addEventListener("click", function () {
        activateExclusiveProvider("openrouter", true);
      });
    }

    document.getElementById("or-toggle-key").addEventListener("click", function () {
      state.showOrKey = !state.showOrKey;
      renderDrawerBody();
    });

    document.getElementById("or-flt-free").addEventListener("click", function () {
      state.orFilter = "free";
      renderDrawerBody();
    });

    document.getElementById("or-flt-all").addEventListener("click", function () {
      state.orFilter = "all";
      renderDrawerBody();
    });

    var osEl = document.getElementById("or-search");
    if (osEl) {
      osEl.addEventListener("input", function () {
        state.orSearch = osEl.value;
        var pos = osEl.selectionStart;
        renderDrawerBody();
        var nos = document.getElementById("or-search");
        if (nos) {
          nos.focus();
          try { nos.setSelectionRange(pos, pos); } catch (e) {}
        }
      });
    }

    document.getElementById("or-save-btn").addEventListener("click", async function () {
      var patch = {
        api_key: document.getElementById("or-apikey").value.trim(),
        selected_model: document.getElementById("or-model").value.trim() || "nvidia/nemotron-3-ultra-550b-a55b:free",
        max_context_length: parseInt(document.getElementById("or-ctx").value, 10) || 32768,
        max_tokens: parseInt(document.getElementById("or-maxtok").value, 10) || 650,
        auto_fallback: document.getElementById("or-fallback").checked,
        activate_provider: true
      };
      state.busy = true;
      showToast("OpenRouter kaydediliyor ve etkinle\u015ftiriliyor (di\u011ferleri durduruluyor)...", "info");
      try {
        await openrouterApi("/settings", "POST", patch);
        syncLocalInferenceStorage(null, "default");
        showToast("OpenRouter etkinle\u015ftirildi (AI Horde & Console Groq durduruldu). Model: " + patch.selected_model, "ok");
      } catch (e) {
        showToast("Kaydetme hatas\u0131: " + e.message, "err");
      } finally {
        state.busy = false;
        await refreshStatus(false);
      }
    });

    document.getElementById("or-test-btn").addEventListener("click", async function () {
      state.busy = true;
      state.orTestResult = null;
      showToast("OpenRouter canl\u0131 yan\u0131t testi g\u00f6nderiliyor...", "info");
      renderDrawerBody();
      try {
        state.orTestResult = await openrouterApi("/test", "POST", {});
        clearToast();
      } catch (e) {
        state.orTestResult = { ok: false, error: e.message };
      } finally {
        state.busy = false;
        await refreshStatus(false);
      }
    });

    document.getElementById("or-refresh-btn").addEventListener("click", async function () {
      state.busy = true;
      showToast("OpenRouter model listesi yenileniyor...", "info");
      try {
        await refreshTargetCatalog("openrouter");
        showToast("OpenRouter modelleri g\u00fcncellendi.", "ok");
      } catch (e) {
        showToast(e.message, "err");
      } finally {
        state.busy = false;
        renderAll();
      }
    });

    body.querySelectorAll(".mc-or-pick").forEach(function (btn) {
      btn.addEventListener("click", async function () {
        var mid = btn.getAttribute("data-model");
        state.busy = true;
        showToast("OpenRouter se\u00e7iliyor (" + mid + ") ve di\u011fer ba\u011flant\u0131lar durduruluyor...", "info");
        try {
          await openrouterApi("/settings", "POST", { selected_model: mid, activate_provider: true });
          syncLocalInferenceStorage(null, "default");
          showToast(mid + " aktif! Di\u011fer motorlar durduruldu.", "ok");
        } catch (e) {
          showToast(e.message, "err");
        } finally {
          state.busy = false;
          await refreshStatus(false);
        }
      });
    });
  }

  /* ==================== MENU 2C: NVIDIA NIM ==================== */
  function renderNvidiaTab(body, st, toastHtml) {
    var nv = st.nvidia || {};
    var nvs = nv.settings || {};
    var sel = nv.selected_model || nvs.selected_model || "nvidia/nemotron-3.5-super-vl-120b-a12b";
    var selSt = nv.selected_model_status || {};
    var isActive = st.active_provider === "nvidia";

    var banner =
      "<div class=\"mc-engine-banner " + (isActive ? "running-nvidia" : "stopped") + "\">" +
      "  <div>" +
      "    <div class=\"mc-engine-banner-title\"><span class=\"mc-lms-dot " + (isActive ? "nvidia" : "offline") + "\"></span>" +
      (isActive ? "NVIDIA \u00c7al\u0131\u015f\u0131yor (Aktif Motor)" : "NVIDIA Durduruldu (Pasif)") + "</div>" +
      "    <div class=\"mc-engine-banner-sub\">" +
      (isActive ? "Di\u011fer t\u00fcm motorlar durduruldu." : "Etkinle\u015ftirildi\u011finde di\u011fer t\u00fcm ba\u011flant\u0131lar otomatik durdurulur.") +
      "    </div>" +
      "  </div>" +
      (isActive
        ? "<span class=\"mc-lms-tag nvidia\">Aktif</span>"
        : "<button type=\"button\" class=\"mc-lms-btn nvidia-btn\" id=\"nv-activate-only\"" + (state.busy ? " disabled" : "") + ">Etkinle\u015ftir</button>") +
      "</div>";

    var connBadge = nv.connected
      ? "<span class=\"mc-lms-tag nvidia\">Ba\u011fl\u0131 \u00b7 " + esc(nv.chat_models_count || 0) + " LLM / " + esc(nv.total_models_count || 0) + " Toplam</span>"
      : "<span class=\"mc-lms-tag amber\">" + esc(nv.last_error || "Yenile ile do\u011frula") + "</span>";

    var selBadge = selSt && selSt.id
      ? "<span class=\"mc-lms-tag " + (selSt.vision ? "purple" : "nvidia") + "\">" + esc(selSt.owned_by || "NVIDIA") + " \u00b7 " + esc(fmtCtx(selSt.context_window)) + " ctx" + (selSt.vision ? " \u00b7 Vision" : "") + "</span>"
      : "<span class=\"mc-lms-tag\">Model ID</span>";

    var testHtml = "";
    if (state.nvidiaTestResult) {
      var tr = state.nvidiaTestResult;
      testHtml =
        "<div class=\"mc-lms-toast show " + (tr.ok ? "ok" : "err") + "\" style=\"margin-top:10px;\">" +
        (tr.ok
          ? "<strong>NVIDIA Testi Ba\u015far\u0131l\u0131!</strong> (" +
            esc(tr.model) + " \u00b7 " + esc(tr.latency_ms) + " ms" +
            (tr.tokens_per_sec ? " \u00b7 " + esc(tr.tokens_per_sec) + " tok/s" : "") +
            ")<br><em>" + esc(tr.reply) + "</em>"
          : "<strong>NVIDIA Hatas\u0131:</strong> " + esc(tr.error)) +
        "</div>";
    }

    var q = (state.nvidiaSearch || "").trim().toLowerCase();
    var allNvModels = nv.models || [];
    var nvModels = allNvModels.filter(function (m) {
      if (!state.showNvidiaOther && !m.is_chat) return false;
      if (!q) return true;
      return (
        (m.id || "").toLowerCase().indexOf(q) !== -1 ||
        (m.name || "").toLowerCase().indexOf(q) !== -1 ||
        (m.owned_by || "").toLowerCase().indexOf(q) !== -1 ||
        (m.category || "").toLowerCase().indexOf(q) !== -1
      );
    });

    var rowsHtml = nvModels
      .map(function (m) {
        var isSel = (m.id || "").toLowerCase() === sel.toLowerCase();
        var tags = [];
        if (m.is_chat) {
          tags.push("<span class=\"mc-lms-tag nvidia\">Sohbet LLM</span>");
        } else if (m.category === "embed") {
          tags.push("<span class=\"mc-lms-tag\">Embed / Retrieval</span>");
        } else if (m.category === "guard") {
          tags.push("<span class=\"mc-lms-tag amber\">Guard / G\u00fcvenlik</span>");
        } else {
          tags.push("<span class=\"mc-lms-tag\">\u00d6zel</span>");
        }
        if (m.recommended) tags.push("<span class=\"mc-lms-tag green\">H\u0131zl\u0131 / \u00d6nerilen</span>");
        if (m.vision) tags.push("<span class=\"mc-lms-tag purple\">Vision</span>");
        if (m.owned_by) tags.push("<span class=\"mc-lms-tag\">" + esc(m.owned_by) + "</span>");
        if (m.context_window) tags.push("<span class=\"mc-lms-tag blue\">" + esc(fmtCtx(m.context_window)) + " ctx</span>");

        var actionBtn = m.is_chat
          ? "<button type=\"button\" class=\"" + (isSel && isActive ? "mc-lms-btn success" : "mc-lms-btn nvidia-btn") + " mc-nv-pick\" data-model=\"" + esc(m.id) + "\"" +
            (state.busy ? " disabled" : "") + ">" + (isSel && isActive ? "Aktif" : "Se\u00e7 & Etkinle\u015ftir") + "</button>"
          : "<span class=\"mc-lms-tag\">Sohbet D\u0131\u015f\u0131</span>";

        return (
          "<div class=\"mc-lms-model-row" + (isSel ? " is-selected-nvidia" : "") + "\">" +
          "  <div class=\"mc-lms-model-info\">" +
          "    <div class=\"mc-lms-model-name\">" + esc(m.id) + "</div>" +
          "    <div class=\"mc-lms-tags\">" + tags.join("") + "</div>" +
          "  </div>" +
          "  " + actionBtn +
          "</div>"
        );
      })
      .join("");

    if (!rowsHtml) {
      rowsHtml = "<div class=\"mc-lms-card\" style=\"color:#9ca3af;font-size:12.5px;\">NVIDIA model listesi y\u00fckleniyor veya e\u015fle\u015fme yok. Yenile butonuna bas\u0131n.</div>";
    }

    body.innerHTML =
      toastHtml +
      banner +
      "<div class=\"mc-lms-card" + (isActive ? " nvidia-active-card" : "") + "\">" +
      "  <div style=\"display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px;\">" +
      "    <div class=\"mc-lms-card-label\" style=\"margin:0;\">NVIDIA NIM API Yap\u0131land\u0131rmas\u0131</div>" +
      "    " + connBadge +
      "  </div>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label>NVIDIA API Anahtar\u0131 (build.nvidia.com)</label>" +
      "    <div class=\"mc-lms-key-row\">" +
      "      <input type=\"" + (state.showNvidiaKey ? "text" : "password") + "\" class=\"mc-lms-input\" id=\"nv-apikey\" value=\"" + esc(nvs.api_key || "") + "\" placeholder=\"nvapi-...\">" +
      "      <button type=\"button\" class=\"mc-lms-btn\" id=\"nv-toggle-key\">" + (state.showNvidiaKey ? "Gizle" : "G\u00f6ster") + "</button>" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label><span>Se\u00e7ili Model</span>" + selBadge + "</label>" +
      "    <input type=\"text\" class=\"mc-lms-input\" id=\"nv-model\" value=\"" + esc(sel) + "\" placeholder=\"\u00d6rn: nvidia/nemotron-3.5-super-vl-120b-a12b\">" +
      "    <div class=\"mc-lms-hint\">" +
      (nv.last_used_model ? "Son yan\u0131t veren model: <strong>" + esc(nv.last_used_model) + "</strong>" : "Nemotron 3.5 Super VL 120B (Vision), Ultra 550B veya Lightning 30B se\u00e7ebilirsiniz.") +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Ba\u011flam (Context)</label>" +
      "      <select class=\"mc-lms-select\" id=\"nv-ctx\">" +
      [8192, 16384, 32768, 65536, 131072, 262144]
        .map(function (c) {
          return "<option value=\"" + c + "\"" + (Number(nvs.max_context_length || 32768) === c ? " selected" : "") + ">" + c + " token</option>";
        })
        .join("") +
      "      </select>" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Max Yan\u0131t (Token)</label>" +
      "      <input type=\"number\" class=\"mc-lms-input\" id=\"nv-maxtok\" min=\"64\" max=\"8192\" value=\"" + esc(nvs.max_tokens || 650) + "\">" +
      "    </div>" +
      "  </div>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"nv-fallback\"" + (nvs.auto_fallback !== false ? " checked" : "") + "> <span>Se\u00e7ilen model me\u015fgul veya yan\u0131t vermiyorsa otomatik h\u0131zl\u0131 Nemotron yede\u011fine ge\u00e7</span></label>" +
      "  <div style=\"display:flex;gap:8px;margin-top:8px;\">" +
      "    <button type=\"button\" class=\"mc-lms-btn nvidia-btn\" id=\"nv-save-btn\" style=\"flex:1;\"" + (state.busy ? " disabled" : "") + ">Kaydet &amp; Etkinle\u015ftir</button>" +
      "    <button type=\"button\" class=\"mc-lms-btn success\" id=\"nv-test-btn\"" + (state.busy ? " disabled" : "") + ">Canl\u0131 Test</button>" +
      "    <button type=\"button\" class=\"mc-lms-btn\" id=\"nv-refresh-btn\"" + (state.busy ? " disabled" : "") + ">Yenile</button>" +
      "  </div>" +
      testHtml +
      "</div>" +
      "<input type=\"text\" class=\"mc-lms-search\" id=\"nv-search\" placeholder=\"NVIDIA modellerinde ara (nemotron, ultra, lightning, vision, laguna, mistral)...\" value=\"" + esc(state.nvidiaSearch) + "\">" +
      "<div style=\"display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;font-size:12px;color:#a1a1aa;\">" +
      "  <span>" + esc(nv.chat_models_count || 0) + " sohbet LLM \u00b7 Toplam " + esc(allNvModels.length) + " NVIDIA modeli</span>" +
      "  <label style=\"display:flex;align-items:center;gap:5px;cursor:pointer;\">" +
      "    <input type=\"checkbox\" id=\"nv-show-other\"" + (state.showNvidiaOther ? " checked" : "") + "> Embed / Guard / Di\u011fer" +
      "  </label>" +
      "</div>" +
      "<div class=\"mc-lms-model-list\">" + rowsHtml + "</div>";

    var actBtn = document.getElementById("nv-activate-only");
    if (actBtn) {
      actBtn.addEventListener("click", function () {
        activateExclusiveProvider("nvidia", true);
      });
    }

    document.getElementById("nv-toggle-key").addEventListener("click", function () {
      state.showNvidiaKey = !state.showNvidiaKey;
      renderDrawerBody();
    });

    var nvsEl = document.getElementById("nv-search");
    if (nvsEl) {
      nvsEl.addEventListener("input", function () {
        state.nvidiaSearch = nvsEl.value;
        var pos = nvsEl.selectionStart;
        renderDrawerBody();
        var nnvs = document.getElementById("nv-search");
        if (nnvs) {
          nnvs.focus();
          try { nnvs.setSelectionRange(pos, pos); } catch (e) {}
        }
      });
    }

    var nvOtherCb = document.getElementById("nv-show-other");
    if (nvOtherCb) {
      nvOtherCb.addEventListener("change", function () {
        state.showNvidiaOther = nvOtherCb.checked;
        renderDrawerBody();
      });
    }

    document.getElementById("nv-save-btn").addEventListener("click", async function () {
      var patch = {
        api_key: document.getElementById("nv-apikey").value.trim(),
        selected_model: document.getElementById("nv-model").value.trim() || "nvidia/nemotron-3.5-super-vl-120b-a12b",
        max_context_length: parseInt(document.getElementById("nv-ctx").value, 10) || 32768,
        max_tokens: parseInt(document.getElementById("nv-maxtok").value, 10) || 650,
        auto_fallback: document.getElementById("nv-fallback").checked,
        activate_provider: true
      };
      state.busy = true;
      showToast("NVIDIA kaydediliyor ve etkinle\u015ftiriliyor (di\u011ferleri durduruluyor)...", "info");
      try {
        await nvidiaApi("/settings", "POST", patch);
        syncLocalInferenceStorage(null, "default");
        showToast("NVIDIA etkinle\u015ftirildi (AI Horde, Groq & OpenRouter durduruldu). Model: " + patch.selected_model, "ok");
      } catch (e) {
        showToast("Kaydetme hatas\u0131: " + e.message, "err");
      } finally {
        state.busy = false;
        await refreshStatus(false);
      }
    });

    document.getElementById("nv-test-btn").addEventListener("click", async function () {
      state.busy = true;
      state.nvidiaTestResult = null;
      showToast("NVIDIA canl\u0131 yan\u0131t testi g\u00f6nderiliyor...", "info");
      renderDrawerBody();
      try {
        state.nvidiaTestResult = await nvidiaApi("/test", "POST", {});
        clearToast();
      } catch (e) {
        state.nvidiaTestResult = { ok: false, error: e.message };
      } finally {
        state.busy = false;
        await refreshStatus(false);
      }
    });

    document.getElementById("nv-refresh-btn").addEventListener("click", async function () {
      state.busy = true;
      showToast("NVIDIA model listesi yenileniyor...", "info");
      try {
        await refreshTargetCatalog("nvidia");
        showToast("NVIDIA modelleri g\u00fcncellendi.", "ok");
      } catch (e) {
        showToast(e.message, "err");
      } finally {
        state.busy = false;
        renderAll();
      }
    });

    body.querySelectorAll(".mc-nv-pick").forEach(function (btn) {
      btn.addEventListener("click", async function () {
        var mid = btn.getAttribute("data-model");
        state.busy = true;
        showToast("NVIDIA se\u00e7iliyor (" + mid + ") ve di\u011fer ba\u011flant\u0131lar durduruluyor...", "info");
        try {
          await nvidiaApi("/settings", "POST", { selected_model: mid, activate_provider: true });
          syncLocalInferenceStorage(null, "default");
          showToast(mid + " aktif! Di\u011fer motorlar durduruldu.", "ok");
        } catch (e) {
          showToast(e.message, "err");
        } finally {
          state.busy = false;
          await refreshStatus(false);
        }
      });
    });
  }

  /* ==================== MENU 2D: ONE AI API KEY ==================== */
  function renderOneAITab(body, st, toastHtml) {
    var oa = st.oneai || {};
    var oas = oa.settings || {};
    var ki = oa.key_info || {};
    var sel = oa.selected_model || oas.selected_model || "qwen4-35b-abliterated:free";
    var selSt = oa.selected_model_status || {};
    var isActive = st.active_provider === "oneai";

    var banner =
      "<div class=\"mc-engine-banner " + (isActive ? "running-oneai" : "stopped") + "\">" +
      "  <div>" +
      "    <div class=\"mc-engine-banner-title\"><span class=\"mc-lms-dot " + (isActive ? "oneai" : "offline") + "\"></span>" +
      (isActive ? "One AI \u00c7al\u0131\u015f\u0131yor (Aktif Motor)" : "One AI Durduruldu (Pasif)") + "</div>" +
      "    <div class=\"mc-engine-banner-sub\">" +
      (isActive ? "Di\u011fer t\u00fcm motorlar durduruldu." : "Etkinle\u015ftirildi\u011finde di\u011fer t\u00fcm ba\u011flant\u0131lar otomatik durdurulur.") +
      "    </div>" +
      "  </div>" +
      (isActive
        ? "<span class=\"mc-lms-tag oneai\">Aktif</span>"
        : "<button type=\"button\" class=\"mc-lms-btn oneai-btn\" id=\"oa-activate-only\"" + (state.busy ? " disabled" : "") + ">Etkinle\u015ftir</button>") +
      "</div>";

    var bal = Number(ki.balance || 0);
    var keyBadge = ki.valid
      ? "<span class=\"mc-lms-tag oneai\">Ba\u011fl\u0131 \u00b7 Bakiye: $" + esc(bal.toFixed(2)) + " \u00b7 " + esc(oa.free_models_count || 0) + " \u00dccretsiz</span>"
      : oa.connected
        ? "<span class=\"mc-lms-tag oneai\">Ba\u011fl\u0131 \u00b7 " + esc(oa.chat_models_count || 0) + " LLM</span>"
        : "<span class=\"mc-lms-tag amber\">" + esc(ki.error || oa.last_error || "Yenile ile do\u011frula") + "</span>";

    var selBadge = selSt && selSt.id
      ? "<span class=\"mc-lms-tag " + (selSt.uncensored ? "oneai" : (selSt.is_free ? "green" : "amber")) + "\">" +
        (selSt.uncensored ? "Sans\u00fcrs\u00fcz \u00b7 " : "") +
        (selSt.is_free ? "\u00dccretsiz" : "Kredili") +
        " \u00b7 " + esc(fmtCtx(selSt.context_window)) + " ctx" +
        (selSt.vision ? " \u00b7 Vision" : "") + "</span>"
      : "<span class=\"mc-lms-tag\">Model ID</span>";

    var testHtml = "";
    if (state.oneaiTestResult) {
      var tr = state.oneaiTestResult;
      testHtml =
        "<div class=\"mc-lms-toast show " + (tr.ok ? "ok" : "err") + "\" style=\"margin-top:10px;\">" +
        (tr.ok
          ? "<strong>One AI Testi Ba\u015far\u0131l\u0131!</strong> (" +
            esc(tr.model) + " \u00b7 " + esc(tr.latency_ms) + " ms" +
            (tr.tokens_per_sec ? " \u00b7 " + esc(tr.tokens_per_sec) + " tok/s" : "") +
            ")<br><em>" + esc(tr.reply) + "</em>"
          : "<strong>One AI Hatas\u0131:</strong> " + esc(tr.error)) +
        "</div>";
    }

    var q = (state.oneaiSearch || "").trim().toLowerCase();
    var allOaModels = oa.models || [];
    var oaModels = allOaModels.filter(function (m) {
      if (!state.showOneaiOther && !m.is_chat) return false;
      if (!q) return true;
      return (
        (m.id || "").toLowerCase().indexOf(q) !== -1 ||
        (m.name || "").toLowerCase().indexOf(q) !== -1 ||
        (m.owned_by || "").toLowerCase().indexOf(q) !== -1 ||
        (m.category || "").toLowerCase().indexOf(q) !== -1
      );
    });

    var rowsHtml = oaModels
      .map(function (m) {
        var isSel = (m.id || "").toLowerCase() === sel.toLowerCase();
        var tags = [];
        if (m.uncensored) tags.push("<span class=\"mc-lms-tag oneai\">Sans\u00fcrs\u00fcz</span>");
        if (m.is_chat) {
          if (m.is_free) {
            tags.push("<span class=\"mc-lms-tag green\">\u00dccretsiz (Free)</span>");
          } else {
            tags.push("<span class=\"mc-lms-tag amber\">Kredili / Auto</span>");
          }
        } else if (m.category === "tool") {
          tags.push("<span class=\"mc-lms-tag\">Ara\u00e7 / Tool</span>");
        } else if (m.category === "media") {
          tags.push("<span class=\"mc-lms-tag purple\">Ses / TTS</span>");
        } else {
          tags.push("<span class=\"mc-lms-tag\">\u00d6zel</span>");
        }
        if (m.recommended) tags.push("<span class=\"mc-lms-tag cyan\">\u00d6nerilen</span>");
        if (m.vision) tags.push("<span class=\"mc-lms-tag purple\">Vision</span>");
        if (m.context_window) tags.push("<span class=\"mc-lms-tag blue\">" + esc(fmtCtx(m.context_window)) + " ctx</span>");

        var actionBtn = m.is_chat
          ? "<button type=\"button\" class=\"" + (isSel && isActive ? "mc-lms-btn success" : "mc-lms-btn oneai-btn") + " mc-oa-pick\" data-model=\"" + esc(m.id) + "\"" +
            (state.busy ? " disabled" : "") + ">" + (isSel && isActive ? "Aktif" : "Se\u00e7 & Etkinle\u015ftir") + "</button>"
          : "<span class=\"mc-lms-tag\">Sohbet D\u0131\u015f\u0131</span>";

        return (
          "<div class=\"mc-lms-model-row" + (isSel ? " is-selected-oneai" : "") + "\">" +
          "  <div class=\"mc-lms-model-info\">" +
          "    <div class=\"mc-lms-model-name\">" + esc(m.id) + "</div>" +
          "    <div class=\"mc-lms-tags\">" + tags.join("") + "</div>" +
          "  </div>" +
          "  " + actionBtn +
          "</div>"
        );
      })
      .join("");

    if (!rowsHtml) {
      rowsHtml = "<div class=\"mc-lms-card\" style=\"color:#9ca3af;font-size:12.5px;\">One AI model listesi y\u00fckleniyor veya e\u015fle\u015fme yok. Yenile butonuna bas\u0131n.</div>";
    }

    body.innerHTML =
      toastHtml +
      banner +
      "<div class=\"mc-lms-card" + (isActive ? " oneai-active-card" : "") + "\">" +
      "  <div style=\"display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px;\">" +
      "    <div class=\"mc-lms-card-label\" style=\"margin:0;\">One AI API Key Yap\u0131land\u0131rmas\u0131</div>" +
      "    " + keyBadge +
      "  </div>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label>One AI API Anahtar\u0131 (oneaiapikey.com)</label>" +
      "    <div class=\"mc-lms-key-row\">" +
      "      <input type=\"" + (state.showOneaiKey ? "text" : "password") + "\" class=\"mc-lms-input\" id=\"oa-apikey\" value=\"" + esc(oas.api_key || "") + "\" placeholder=\"sk-...\">" +
      "      <button type=\"button\" class=\"mc-lms-btn\" id=\"oa-toggle-key\">" + (state.showOneaiKey ? "Gizle" : "G\u00f6ster") + "</button>" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label><span>Se\u00e7ili Model</span>" + selBadge + "</label>" +
      "    <input type=\"text\" class=\"mc-lms-input\" id=\"oa-model\" value=\"" + esc(sel) + "\" placeholder=\"\u00d6rn: qwen4-35b-abliterated:free\">" +
      "    <div class=\"mc-lms-hint\">" +
      (oa.last_used_model ? "Son yan\u0131t veren model: <strong>" + esc(oa.last_used_model) + "</strong>" : "Sans\u00fcrs\u00fcz Qwen4 35B Abliterated, Qwen3.8 Uncensored veya Nemotron Super VL se\u00e7ebilirsiniz.") +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Ba\u011flam (Context)</label>" +
      "      <select class=\"mc-lms-select\" id=\"oa-ctx\">" +
      [8192, 16384, 32768, 65536, 131072, 262144]
        .map(function (c) {
          return "<option value=\"" + c + "\"" + (Number(oas.max_context_length || 32768) === c ? " selected" : "") + ">" + c + " token</option>";
        })
        .join("") +
      "      </select>" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Max Yan\u0131t (Token)</label>" +
      "      <input type=\"number\" class=\"mc-lms-input\" id=\"oa-maxtok\" min=\"64\" max=\"8192\" value=\"" + esc(oas.max_tokens || 650) + "\">" +
      "    </div>" +
      "  </div>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"oa-fallback\"" + (oas.auto_fallback !== false ? " checked" : "") + "> <span>Se\u00e7ilen model me\u015fgul veya yan\u0131t vermiyorsa otomatik yedek \u00fccretsiz modele ge\u00e7</span></label>" +
      "  <div style=\"display:flex;gap:8px;margin-top:8px;\">" +
      "    <button type=\"button\" class=\"mc-lms-btn oneai-btn\" id=\"oa-save-btn\" style=\"flex:1;\"" + (state.busy ? " disabled" : "") + ">Kaydet &amp; Etkinle\u015ftir</button>" +
      "    <button type=\"button\" class=\"mc-lms-btn success\" id=\"oa-test-btn\"" + (state.busy ? " disabled" : "") + ">Canl\u0131 Test</button>" +
      "    <button type=\"button\" class=\"mc-lms-btn\" id=\"oa-refresh-btn\"" + (state.busy ? " disabled" : "") + ">Yenile</button>" +
      "  </div>" +
      testHtml +
      "</div>" +
      "<input type=\"text\" class=\"mc-lms-search\" id=\"oa-search\" placeholder=\"One AI modellerinde ara (qwen4, uncensored, abliterated, nemotron, deepseek, kimi, glm)...\" value=\"" + esc(state.oneaiSearch) + "\">" +
      "<div style=\"display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;font-size:12px;color:#a1a1aa;\">" +
      "  <span>" + esc(oa.free_models_count || 0) + " \u00fccretsiz / " + esc(oa.chat_models_count || 0) + " sohbet LLM \u00b7 Toplam " + esc(allOaModels.length) + "</span>" +
      "  <label style=\"display:flex;align-items:center;gap:5px;cursor:pointer;\">" +
      "    <input type=\"checkbox\" id=\"oa-show-other\"" + (state.showOneaiOther ? " checked" : "") + "> Ara\u00e7 &amp; TTS" +
      "  </label>" +
      "</div>" +
      "<div class=\"mc-lms-model-list\">" + rowsHtml + "</div>";

    var actBtn = document.getElementById("oa-activate-only");
    if (actBtn) {
      actBtn.addEventListener("click", function () {
        activateExclusiveProvider("oneai", true);
      });
    }

    document.getElementById("oa-toggle-key").addEventListener("click", function () {
      state.showOneaiKey = !state.showOneaiKey;
      renderDrawerBody();
    });

    var oasEl = document.getElementById("oa-search");
    if (oasEl) {
      oasEl.addEventListener("input", function () {
        state.oneaiSearch = oasEl.value;
        var pos = oasEl.selectionStart;
        renderDrawerBody();
        var noas = document.getElementById("oa-search");
        if (noas) {
          noas.focus();
          try { noas.setSelectionRange(pos, pos); } catch (e) {}
        }
      });
    }

    var oaOtherCb = document.getElementById("oa-show-other");
    if (oaOtherCb) {
      oaOtherCb.addEventListener("change", function () {
        state.showOneaiOther = oaOtherCb.checked;
        renderDrawerBody();
      });
    }

    document.getElementById("oa-save-btn").addEventListener("click", async function () {
      var patch = {
        api_key: document.getElementById("oa-apikey").value.trim(),
        selected_model: document.getElementById("oa-model").value.trim() || "qwen4-35b-abliterated:free",
        max_context_length: parseInt(document.getElementById("oa-ctx").value, 10) || 32768,
        max_tokens: parseInt(document.getElementById("oa-maxtok").value, 10) || 650,
        auto_fallback: document.getElementById("oa-fallback").checked,
        activate_provider: true
      };
      state.busy = true;
      showToast("One AI kaydediliyor ve etkinle\u015ftiriliyor (di\u011ferleri durduruluyor)...", "info");
      try {
        await oneaiApi("/settings", "POST", patch);
        syncLocalInferenceStorage(null, "default");
        showToast("One AI etkinle\u015ftirildi (di\u011fer t\u00fcm motorlar durduruldu). Model: " + patch.selected_model, "ok");
      } catch (e) {
        showToast("Kaydetme hatas\u0131: " + e.message, "err");
      } finally {
        state.busy = false;
        await refreshStatus(false);
      }
    });

    document.getElementById("oa-test-btn").addEventListener("click", async function () {
      state.busy = true;
      state.oneaiTestResult = null;
      showToast("One AI canl\u0131 yan\u0131t testi g\u00f6nderiliyor...", "info");
      renderDrawerBody();
      try {
        state.oneaiTestResult = await oneaiApi("/test", "POST", {});
        clearToast();
      } catch (e) {
        state.oneaiTestResult = { ok: false, error: e.message };
      } finally {
        state.busy = false;
        await refreshStatus(false);
      }
    });

    document.getElementById("oa-refresh-btn").addEventListener("click", async function () {
      state.busy = true;
      showToast("One AI model listesi yenileniyor...", "info");
      try {
        await refreshTargetCatalog("oneai");
        showToast("One AI modelleri g\u00fcncellendi.", "ok");
      } catch (e) {
        showToast(e.message, "err");
      } finally {
        state.busy = false;
        renderAll();
      }
    });

    body.querySelectorAll(".mc-oa-pick").forEach(function (btn) {
      btn.addEventListener("click", async function () {
        var mid = btn.getAttribute("data-model");
        state.busy = true;
        showToast("One AI se\u00e7iliyor (" + mid + ") ve di\u011fer ba\u011flant\u0131lar durduruluyor...", "info");
        try {
          await oneaiApi("/settings", "POST", { selected_model: mid, activate_provider: true });
          syncLocalInferenceStorage(null, "default");
          showToast(mid + " aktif! Di\u011fer motorlar durduruldu.", "ok");
        } catch (e) {
          showToast(e.message, "err");
        } finally {
          state.busy = false;
          await refreshStatus(false);
        }
      });
    });
  }

  /* ==================== MENU 2E: INFERWAY ==================== */
  function renderInferwayTab(body, st, toastHtml) {
    var iw = st.inferway || {};
    var iws = iw.settings || {};
    var sel = iw.selected_model || iws.selected_model || "qwen/qwen4-35b-a3b-uncensored";
    var selSt = iw.selected_model_status || {};
    var isActive = st.active_provider === "inferway";

    var banner =
      "<div class=\"mc-engine-banner " + (isActive ? "running-inferway" : "stopped") + "\">" +
      "  <div>" +
      "    <div class=\"mc-engine-banner-title\"><span class=\"mc-lms-dot " + (isActive ? "inferway" : "offline") + "\"></span>" +
      (isActive ? "Inferway \u00c7al\u0131\u015f\u0131yor (Aktif Motor)" : "Inferway Durduruldu (Pasif)") + "</div>" +
      "    <div class=\"mc-engine-banner-sub\">" +
      (isActive ? "Di\u011fer t\u00fcm motorlar durduruldu." : "Etkinle\u015ftirildi\u011finde di\u011fer t\u00fcm ba\u011flant\u0131lar otomatik durdurulur.") +
      "    </div>" +
      "  </div>" +
      (isActive
        ? "<span class=\"mc-lms-tag inferway\">Aktif</span>"
        : "<button type=\"button\" class=\"mc-lms-btn inferway-btn\" id=\"iw-activate-only\"" + (state.busy ? " disabled" : "") + ">Etkinle\u015ftir</button>") +
      "</div>";

    var connBadge = iw.connected
      ? "<span class=\"mc-lms-tag inferway\">Ba\u011fl\u0131 \u00b7 " + esc(iw.chat_models_count || 0) + " LLM (" + esc(iw.uncensored_models_count || 0) + " Sans\u00fcrs\u00fcz)</span>"
      : "<span class=\"mc-lms-tag amber\">" + esc(iw.last_error || "Yenile ile do\u011frula") + "</span>";

    var selBadge = selSt && selSt.id
      ? "<span class=\"mc-lms-tag " + (selSt.uncensored ? "inferway" : "blue") + "\">" +
        (selSt.uncensored ? "Sans\u00fcrs\u00fcz \u00b7 " : "") +
        esc(selSt.price_label || "") + " \u00b7 " + esc(fmtCtx(selSt.context_window)) + " ctx" +
        (selSt.vision ? " \u00b7 Vision" : "") + "</span>"
      : "<span class=\"mc-lms-tag\">Model ID</span>";

    var testHtml = "";
    if (state.inferwayTestResult) {
      var tr = state.inferwayTestResult;
      testHtml =
        "<div class=\"mc-lms-toast show " + (tr.ok ? "ok" : "err") + "\" style=\"margin-top:10px;\">" +
        (tr.ok
          ? "<strong>Inferway Testi Ba\u015far\u0131l\u0131!</strong> (" +
            esc(tr.model) + " \u00b7 " + esc(tr.latency_ms) + " ms" +
            (tr.tokens_per_sec ? " \u00b7 " + esc(tr.tokens_per_sec) + " tok/s" : "") +
            ")<br><em>" + esc(tr.reply) + "</em>"
          : "<strong>Inferway Hatas\u0131:</strong> " + esc(tr.error)) +
        "</div>";
    }

    var q = (state.inferwaySearch || "").trim().toLowerCase();
    var allIwModels = iw.models || [];
    var iwModels = allIwModels.filter(function (m) {
      if (!state.showInferwayOther && !m.is_chat) return false;
      if (!q) return true;
      return (
        (m.id || "").toLowerCase().indexOf(q) !== -1 ||
        (m.name || "").toLowerCase().indexOf(q) !== -1 ||
        (m.owned_by || "").toLowerCase().indexOf(q) !== -1
      );
    });

    var rowsHtml = iwModels
      .map(function (m) {
        var isSel = (m.id || "").toLowerCase() === sel.toLowerCase();
        var tags = [];
        if (m.uncensored) tags.push("<span class=\"mc-lms-tag oneai\">Sans\u00fcrs\u00fcz</span>");
        if (m.self_hosted) tags.push("<span class=\"mc-lms-tag inferway\">Self-Hosted</span>");
        if (m.price_label) tags.push("<span class=\"mc-lms-tag green\">" + esc(m.price_label) + "</span>");
        if (m.vision) tags.push("<span class=\"mc-lms-tag purple\">Vision</span>");
        if (m.context_window) tags.push("<span class=\"mc-lms-tag blue\">" + esc(fmtCtx(m.context_window)) + " ctx</span>");

        var actionBtn = m.is_chat
          ? "<button type=\"button\" class=\"" + (isSel && isActive ? "mc-lms-btn success" : "mc-lms-btn inferway-btn") + " mc-iw-pick\" data-model=\"" + esc(m.id) + "\"" +
            (state.busy ? " disabled" : "") + ">" + (isSel && isActive ? "Aktif" : "Se\u00e7 & Etkinle\u015ftir") + "</button>"
          : "<span class=\"mc-lms-tag\">Sohbet D\u0131\u015f\u0131</span>";

        return (
          "<div class=\"mc-lms-model-row" + (isSel ? " is-selected-inferway" : "") + "\">" +
          "  <div class=\"mc-lms-model-info\">" +
          "    <div class=\"mc-lms-model-name\">" + esc(m.id) + "</div>" +
          "    <div class=\"mc-lms-tags\">" + tags.join("") + "</div>" +
          "  </div>" +
          "  " + actionBtn +
          "</div>"
        );
      })
      .join("");

    if (!rowsHtml) {
      rowsHtml = "<div class=\"mc-lms-card\" style=\"color:#9ca3af;font-size:12.5px;\">Inferway model listesi y\u00fckleniyor veya e\u015fle\u015fme yok. Yenile butonuna bas\u0131n.</div>";
    }

    body.innerHTML =
      toastHtml +
      banner +
      "<div class=\"mc-lms-card" + (isActive ? " inferway-active-card" : "") + "\">" +
      "  <div style=\"display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px;\">" +
      "    <div class=\"mc-lms-card-label\" style=\"margin:0;\">Inferway API Yap\u0131land\u0131rmas\u0131</div>" +
      "    " + connBadge +
      "  </div>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label>Inferway API Anahtar\u0131 (inferway.ai)</label>" +
      "    <div class=\"mc-lms-key-row\">" +
      "      <input type=\"" + (state.showInferwayKey ? "text" : "password") + "\" class=\"mc-lms-input\" id=\"iw-apikey\" value=\"" + esc(iws.api_key || "") + "\" placeholder=\"inferway_live_...\">" +
      "      <button type=\"button\" class=\"mc-lms-btn\" id=\"iw-toggle-key\">" + (state.showInferwayKey ? "Gizle" : "G\u00f6ster") + "</button>" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-field\">" +
      "    <label><span>Se\u00e7ili Model</span>" + selBadge + "</label>" +
      "    <input type=\"text\" class=\"mc-lms-input\" id=\"iw-model\" value=\"" + esc(sel) + "\" placeholder=\"\u00d6rn: qwen/qwen4-35b-a3b-uncensored\">" +
      "    <div class=\"mc-lms-hint\">" +
      (iw.last_used_model ? "Son yan\u0131t veren model: <strong>" + esc(iw.last_used_model) + "</strong>" : "Qwen4 35B Uncensored, Qwen3.8 27B Uncensored, DeepSeek V4.1 Uncensored, GLM-5.3 veya Claude Fable se\u00e7ebilirsiniz.") +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Ba\u011flam (Context)</label>" +
      "      <select class=\"mc-lms-select\" id=\"iw-ctx\">" +
      [8192, 16384, 32768, 65536, 131072, 262144, 1048576]
        .map(function (c) {
          return "<option value=\"" + c + "\"" + (Number(iws.max_context_length || 32768) === c ? " selected" : "") + ">" + c + " token</option>";
        })
        .join("") +
      "      </select>" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Max Yan\u0131t (Token)</label>" +
      "      <input type=\"number\" class=\"mc-lms-input\" id=\"iw-maxtok\" min=\"64\" max=\"8192\" value=\"" + esc(iws.max_tokens || 650) + "\">" +
      "    </div>" +
      "  </div>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"iw-fallback\"" + (iws.auto_fallback !== false ? " checked" : "") + "> <span>Se\u00e7ilen model me\u015fgul veya yan\u0131t vermiyorsa otomatik yedek sans\u00fcrs\u00fcz modele ge\u00e7</span></label>" +
      "  <div style=\"display:flex;gap:8px;margin-top:8px;\">" +
      "    <button type=\"button\" class=\"mc-lms-btn inferway-btn\" id=\"iw-save-btn\" style=\"flex:1;\"" + (state.busy ? " disabled" : "") + ">Kaydet &amp; Etkinle\u015ftir</button>" +
      "    <button type=\"button\" class=\"mc-lms-btn success\" id=\"iw-test-btn\"" + (state.busy ? " disabled" : "") + ">Canl\u0131 Test</button>" +
      "    <button type=\"button\" class=\"mc-lms-btn\" id=\"iw-refresh-btn\"" + (state.busy ? " disabled" : "") + ">Yenile</button>" +
      "  </div>" +
      testHtml +
      "</div>" +
      "<input type=\"text\" class=\"mc-lms-search\" id=\"iw-search\" placeholder=\"Inferway modellerinde ara (uncensored, qwen4, deepseek, claude, fable, glm, gpt-6, kimi)...\" value=\"" + esc(state.inferwaySearch) + "\">" +
      "<div style=\"display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;font-size:12px;color:#a1a1aa;\">" +
      "  <span>" + esc(iw.chat_models_count || 0) + " sohbet LLM \u00b7 Toplam " + esc(allIwModels.length) + " Inferway modeli</span>" +
      "  <label style=\"display:flex;align-items:center;gap:5px;cursor:pointer;\">" +
      "    <input type=\"checkbox\" id=\"iw-show-other\"" + (state.showInferwayOther ? " checked" : "") + "> Sistem modelleri" +
      "  </label>" +
      "</div>" +
      "<div class=\"mc-lms-model-list\">" + rowsHtml + "</div>";

    var actBtn = document.getElementById("iw-activate-only");
    if (actBtn) {
      actBtn.addEventListener("click", function () {
        activateExclusiveProvider("inferway", true);
      });
    }

    document.getElementById("iw-toggle-key").addEventListener("click", function () {
      state.showInferwayKey = !state.showInferwayKey;
      renderDrawerBody();
    });

    var iwsEl = document.getElementById("iw-search");
    if (iwsEl) {
      iwsEl.addEventListener("input", function () {
        state.inferwaySearch = iwsEl.value;
        var pos = iwsEl.selectionStart;
        renderDrawerBody();
        var niws = document.getElementById("iw-search");
        if (niws) {
          niws.focus();
          try { niws.setSelectionRange(pos, pos); } catch (e) {}
        }
      });
    }

    var iwOtherCb = document.getElementById("iw-show-other");
    if (iwOtherCb) {
      iwOtherCb.addEventListener("change", function () {
        state.showInferwayOther = iwOtherCb.checked;
        renderDrawerBody();
      });
    }

    document.getElementById("iw-save-btn").addEventListener("click", async function () {
      var patch = {
        api_key: document.getElementById("iw-apikey").value.trim(),
        selected_model: document.getElementById("iw-model").value.trim() || "qwen/qwen4-35b-a3b-uncensored",
        max_context_length: parseInt(document.getElementById("iw-ctx").value, 10) || 32768,
        max_tokens: parseInt(document.getElementById("iw-maxtok").value, 10) || 650,
        auto_fallback: document.getElementById("iw-fallback").checked,
        activate_provider: true
      };
      state.busy = true;
      showToast("Inferway kaydediliyor ve etkinle\u015ftiriliyor (di\u011ferleri durduruluyor)...", "info");
      try {
        await inferwayApi("/settings", "POST", patch);
        syncLocalInferenceStorage(null, "default");
        showToast("Inferway etkinle\u015ftirildi (di\u011fer t\u00fcm motorlar durduruldu). Model: " + patch.selected_model, "ok");
      } catch (e) {
        showToast("Kaydetme hatas\u0131: " + e.message, "err");
      } finally {
        state.busy = false;
        await refreshStatus(false);
      }
    });

    document.getElementById("iw-test-btn").addEventListener("click", async function () {
      state.busy = true;
      state.inferwayTestResult = null;
      showToast("Inferway canl\u0131 yan\u0131t testi g\u00f6nderiliyor...", "info");
      renderDrawerBody();
      try {
        state.inferwayTestResult = await inferwayApi("/test", "POST", {});
        clearToast();
      } catch (e) {
        state.inferwayTestResult = { ok: false, error: e.message };
      } finally {
        state.busy = false;
        await refreshStatus(false);
      }
    });

    document.getElementById("iw-refresh-btn").addEventListener("click", async function () {
      state.busy = true;
      showToast("Inferway model listesi yenileniyor...", "info");
      try {
        await refreshTargetCatalog("inferway");
        showToast("Inferway modelleri g\u00fcncellendi.", "ok");
      } catch (e) {
        showToast(e.message, "err");
      } finally {
        state.busy = false;
        renderAll();
      }
    });

    body.querySelectorAll(".mc-iw-pick").forEach(function (btn) {
      btn.addEventListener("click", async function () {
        var mid = btn.getAttribute("data-model");
        state.busy = true;
        showToast("Inferway se\u00e7iliyor (" + mid + ") ve di\u011fer ba\u011flant\u0131lar durduruluyor...", "info");
        try {
          await inferwayApi("/settings", "POST", { selected_model: mid, activate_provider: true });
          syncLocalInferenceStorage(null, "default");
          showToast(mid + " aktif! Di\u011fer motorlar durduruldu.", "ok");
        } catch (e) {
          showToast(e.message, "err");
        } finally {
          state.busy = false;
          await refreshStatus(false);
        }
      });
    });
  }

  /* ==================== MENU 4: SIMPLIFIED PRODUCTION & RP + UNIVERSAL LLM RULES ==================== */
  function getActiveModelIdentifier(st) {
    if (!st) return "";
    var p = st.active_provider || "openrouter";
    if (p === "inferway") return (st.inferway && st.inferway.selected_model) || "qwen/qwen4-35b-a3b-uncensored";
    if (p === "oneai") return (st.oneai && st.oneai.selected_model) || "qwen4-35b-abliterated:free";
    if (p === "nvidia") return (st.nvidia && st.nvidia.selected_model) || "nvidia/nemotron-3.5-super-vl-120b-a12b";
    if (p === "openrouter") return (st.openrouter && st.openrouter.selected_model) || "nvidia/nemotron-3-ultra-550b-a55b:free";
    if (p === "groq") return (st.groq && st.groq.selected_model) || "qwen/qwen3.8-27b";
    if (p === "aihorde") return (st.horde && st.horde.selected_model) || "Qwen/Qwen3.8-27B";
    return "";
  }

  function formatRuleScopeBadge(scope) {
    var sc = String(scope || "all").trim();
    var scl = sc.toLowerCase();
    if (!sc || scl === "all") return "<span class=\"mc-lms-tag blue\">T\u00fcm LLM\u0027ler</span>";
    if (scl === "groq") return "<span class=\"mc-lms-tag orange\">Console Groq</span>";
    if (scl === "openrouter" || scl === "or") return "<span class=\"mc-lms-tag cyan\">OpenRouter</span>";
    if (scl === "nvidia" || scl === "nim") return "<span class=\"mc-lms-tag nvidia\">NVIDIA</span>";
    if (scl === "oneai" || scl === "1ai") return "<span class=\"mc-lms-tag oneai\">One AI</span>";
    if (scl === "inferway" || scl === "iw") return "<span class=\"mc-lms-tag inferway\">Inferway</span>";
    if (scl === "aihorde" || scl === "horde") return "<span class=\"mc-lms-tag purple\">AI Horde</span>";
    return "<span class=\"mc-lms-tag amber\">Model: " + esc(sc) + "</span>";
  }

  function renderSettingsTab(body, st, toastHtml) {
    var s = st.settings || {};
    var rules = Array.isArray(s.rp_rules) ? s.rp_rules : [];
    var curModel = getActiveModelIdentifier(st);

    var rulesHtml = rules
      .map(function (r) {
        var isEd = state.editingRuleId === r.id;
        if (isEd) {
          var knownScopes = ["all", "groq", "openrouter", "nvidia", "oneai", "inferway", "aihorde"];
          if (curModel) knownScopes.push(curModel);
          var isCustomScope = knownScopes.indexOf(r.scope || "all") === -1;
          return (
            "<div class=\"mc-rule-editor\">" +
            "  <div class=\"mc-lms-field\" style=\"margin-bottom:8px;\">" +
            "    <label>Kural Ba\u015fl\u0131\u011f\u0131</label>" +
            "    <input type=\"text\" class=\"mc-lms-input\" id=\"ed-rule-title\" value=\"" + esc(r.title || "") + "\">" +
            "  </div>" +
            "  <div class=\"mc-lms-field\" style=\"margin-bottom:8px;\">" +
            "    <label>Hedef Motor / Model (Kapsam)</label>" +
            "    <select class=\"mc-lms-select\" id=\"ed-rule-scope\">" +
            "      <option value=\"all\"" + ((r.scope || "all") === "all" ? " selected" : "") + ">T\u00fcm LLM\u0027ler (T\u00fcm 6 Motor)</option>" +
            "      <option value=\"aihorde\"" + (r.scope === "aihorde" ? " selected" : "") + ">Yaln\u0131zca AI Horde</option>" +
            "      <option value=\"groq\"" + (r.scope === "groq" ? " selected" : "") + ">Yaln\u0131zca Console Groq</option>" +
            "      <option value=\"openrouter\"" + (r.scope === "openrouter" ? " selected" : "") + ">Yaln\u0131zca OpenRouter</option>" +
            "      <option value=\"nvidia\"" + (r.scope === "nvidia" ? " selected" : "") + ">Yaln\u0131zca NVIDIA</option>" +
            "      <option value=\"oneai\"" + (r.scope === "oneai" ? " selected" : "") + ">Yaln\u0131zca One AI</option>" +
            "      <option value=\"inferway\"" + (r.scope === "inferway" ? " selected" : "") + ">Yaln\u0131zca Inferway</option>" +
            (curModel ? "      <option value=\"" + esc(curModel) + "\"" + (r.scope === curModel ? " selected" : "") + ">Aktif Model (" + esc(curModel) + ")</option>" : "") +
            "      <option value=\"__custom__\"" + (isCustomScope ? " selected" : "") + ">\u00d6zel Model Ad\u0131...</option>" +
            "    </select>" +
            "    <input type=\"text\" class=\"mc-lms-input\" id=\"ed-rule-custom-scope\" style=\"margin-top:6px;display:" + (isCustomScope ? "block" : "none") + ";\" placeholder=\"\u00d6rn: qwen3.8-27b, gpt-oss, gemma\" value=\"" + esc(isCustomScope ? r.scope : "") + "\">" +
            "  </div>" +
            "  <div class=\"mc-lms-field\" style=\"margin-bottom:8px;\">" +
            "    <label>Kural / \u015eart Metni (LLM\u0027e Verilecek Emir)</label>" +
            "    <textarea class=\"mc-lms-textarea\" id=\"ed-rule-text\" style=\"min-height:66px;\">" + esc(r.text || "") + "</textarea>" +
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
      })
      .join("");

    var addRuleFormHtml = state.addingRule
      ? "<div class=\"mc-rule-editor\">" +
        "  <div class=\"mc-lms-card-label\" style=\"margin-bottom:8px;color:#c7d2fe;\">Yeni LLM Kural\u0131 / \u015eart\u0131 Ekle</div>" +
        "  <div class=\"mc-lms-field\" style=\"margin-bottom:8px;\">" +
        "    <label>Kural Ba\u015fl\u0131\u011f\u0131</label>" +
        "    <input type=\"text\" class=\"mc-lms-input\" id=\"new-rule-title\" placeholder=\"\u00d6rn: Diyalog Ger\u00e7ek\u00e7ili\u011fi, Atmosfer, Model \u00d6zel Kural\u0131\">" +
        "  </div>" +
        "  <div class=\"mc-lms-field\" style=\"margin-bottom:8px;\">" +
        "    <label>Hangi LLM\u0027lerde Ge\u00e7erli Olsun?</label>" +
        "    <select class=\"mc-lms-select\" id=\"new-rule-scope\">" +
        "      <option value=\"all\">T\u00fcm LLM\u0027ler (T\u00fcm 6 Motor)</option>" +
        "      <option value=\"aihorde\">Yaln\u0131zca AI Horde</option>" +
        "      <option value=\"groq\">Yaln\u0131zca Console Groq</option>" +
        "      <option value=\"openrouter\">Yaln\u0131zca OpenRouter</option>" +
        "      <option value=\"nvidia\">Yaln\u0131zca NVIDIA</option>" +
        "      <option value=\"oneai\">Yaln\u0131zca One AI</option>" +
        "      <option value=\"inferway\">Yaln\u0131zca Inferway</option>" +
        (curModel ? "      <option value=\"" + esc(curModel) + "\">Aktif Model (" + esc(curModel) + ")</option>" : "") +
        "      <option value=\"__custom__\">\u00d6zel Model Ad\u0131...</option>" +
        "    </select>" +
        "    <input type=\"text\" class=\"mc-lms-input\" id=\"new-rule-custom-scope\" style=\"margin-top:6px;display:none;\" placeholder=\"\u00d6rn: qwen3.8-27b, gpt-oss-120b, gemma-4\">" +
        "  </div>" +
        "  <div class=\"mc-lms-field\" style=\"margin-bottom:8px;\">" +
        "    <label>Kural / \u015eart Metni ({{user}} ve {{char}} kullan\u0131labilir)</label>" +
        "    <textarea class=\"mc-lms-textarea\" id=\"new-rule-text\" style=\"min-height:66px;\" placeholder=\"\u00d6rn: Sahnedeki duygusal gerilimi yava\u015f\u00e7a t\u0131rmand\u0131r, k\u0131sa kal\u0131p yan\u0131tlardan ka\u00e7\u0131n...\"></textarea>" +
        "  </div>" +
        "  <div style=\"display:flex;gap:6px;\">" +
        "    <button type=\"button\" class=\"mc-lms-btn primary\" id=\"new-rule-save\" style=\"flex:1;\">Kural\u0131 Ekle &amp; Kaydet</button>" +
        "    <button type=\"button\" class=\"mc-lms-btn\" id=\"new-rule-cancel\">\u0130ptal</button>" +
        "  </div>" +
        "</div>"
      : "<button type=\"button\" class=\"mc-lms-btn primary\" id=\"mc-add-rule-open\" style=\"width:100%;\">+ Yeni Kural / \u015eart Ekle</button>";

    body.innerHTML =
      toastHtml +
      /* CARD 1: SIMPLIFIED RP & STORYTELLING PROFILE */
      "<div class=\"mc-lms-card\">" +
      "  <div style=\"display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px;\">" +
      "    <div class=\"mc-lms-card-label\" style=\"margin:0;\">RP &amp; Hikaye Anlat\u0131m Profili (T\u00fcm LLM\u0027ler)</div>" +
      "    <span class=\"mc-lms-tag green\">NSFW \u00b7 3. Ki\u015fi \u00b7 TR</span>" +
      "  </div>" +
      "  <div class=\"mc-rp-presets\">" +
      "    <button type=\"button\" class=\"mc-rp-preset-btn\" id=\"rp-pre-default\">3. Ki\u015fi Sans\u00fcrs\u00fcz TR RP</button>" +
      "    <button type=\"button\" class=\"mc-rp-preset-btn\" id=\"rp-pre-novel\">Edebi Roman (Uzun)</button>" +
      "    <button type=\"button\" class=\"mc-rp-preset-btn\" id=\"rp-pre-fast\">H\u0131zl\u0131 &amp; K\u0131sa Diyalog</button>" +
      "  </div>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Anlat\u0131m Bak\u0131\u015f A\u00e7\u0131s\u0131</label>" +
      "      <select class=\"mc-lms-select\" id=\"f-pov\">" +
      "        <option value=\"3rd_person\"" + ((s.rp_pov || "3rd_person") === "3rd_person" ? " selected" : "") + ">3. Ki\u015fi Hikaye (Roman)</option>" +
      "        <option value=\"1st_person\"" + (s.rp_pov === "1st_person" ? " selected" : "") + ">1. Ki\u015fi (Ben Dili)</option>" +
      "        <option value=\"script\"" + (s.rp_pov === "script" ? " selected" : "") + ">Senaryo / Tiyatro</option>" +
      "      </select>" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>\u0130\u00e7erik &amp; Sans\u00fcr Modu</label>" +
      "      <select class=\"mc-lms-select\" id=\"f-content\">" +
      "        <option value=\"uncensored_nsfw\"" + ((s.rp_content_mode || "uncensored_nsfw") === "uncensored_nsfw" ? " selected" : "") + ">Sans\u00fcrs\u00fcz / NSFW (+18)</option>" +
      "        <option value=\"mature_drama\"" + (s.rp_content_mode === "mature_drama" ? " selected" : "") + ">Yeti\u015fkin Drama</option>" +
      "        <option value=\"sfw\"" + (s.rp_content_mode === "sfw" ? " selected" : "") + ">Standart (SFW)</option>" +
      "      </select>" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Duygu &amp; Atmosfer</label>" +
      "      <select class=\"mc-lms-select\" id=\"f-emotion\">" +
      "        <option value=\"high\"" + ((s.rp_emotion_depth || "high") === "high" ? " selected" : "") + ">Yo\u011fun Duygu &amp; Betimleme</option>" +
      "        <option value=\"balanced\"" + (s.rp_emotion_depth === "balanced" ? " selected" : "") + ">Dengeli Anlat\u0131m</option>" +
      "        <option value=\"concise\"" + (s.rp_emotion_depth === "concise" ? " selected" : "") + ">K\u0131sa &amp; Net</option>" +
      "      </select>" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label>Bi\u00e7im (* ve \")</label>" +
      "      <select class=\"mc-lms-select\" id=\"f-fmt\">" +
      "        <option value=\"spicychat_strict\"" + ((s.rp_formatting_mode || "spicychat_strict") === "spicychat_strict" ? " selected" : "") + ">SpicyChat (*Anlat\u0131m* + \"Diyalog\")</option>" +
      "        <option value=\"free\"" + (s.rp_formatting_mode === "free" ? " selected" : "") + ">Serbest Bi\u00e7im</option>" +
      "      </select>" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\" style=\"margin-bottom:4px;\">" +
      "      <label><span>Yarat\u0131c\u0131l\u0131k (Temp)</span><span id=\"v-temp\">" + esc(s.temperature) + "</span></label>" +
      "      <input type=\"range\" class=\"mc-lms-range\" id=\"f-temp\" min=\"0.1\" max=\"1.4\" step=\"0.02\" value=\"" + esc(s.temperature) + "\">" +
      "    </div>" +
      "    <div class=\"mc-lms-field\" style=\"margin-bottom:4px;\">" +
      "      <label><span>Yan\u0131t Uzunlu\u011fu (Token)</span><span id=\"v-maxtok\">" + esc(s.max_tokens) + "</span></label>" +
      "      <input type=\"range\" class=\"mc-lms-range\" id=\"f-maxtok\" min=\"160\" max=\"2048\" step=\"32\" value=\"" + esc(s.max_tokens) + "\">" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-rp-guide-strip\">" +
      "    <span><code>*Anlat\u0131m &amp; Duygu*</code></span>" +
      "    <span><code>\"Diyalog\"</code></span>" +
      "    <span><code>\u0130sim: \"Renkli Konu\u015fmac\u0131\"</code></span>" +
      "    <span><code>/cmd Y\u00f6netmen emri</code></span>" +
      "  </div>" +
      "  <div style=\"display:flex;gap:8px;\">" +
      "    <button type=\"button\" class=\"mc-lms-btn primary\" id=\"mc-lms-save-settings\" style=\"flex:1;padding:9px;\">Profili &amp; Ayarlar\u0131 Kaydet</button>" +
      "    <button type=\"button\" class=\"mc-lms-btn\" id=\"mc-rp-reset-btn\">Varsay\u0131lana S\u0131f\u0131rla</button>" +
      "  </div>" +
      "</div>" +

      /* CARD 2: UNIVERSAL LLM RULES & CONDITIONS ENGINE */
      "<div class=\"mc-lms-card\">" +
      "  <div style=\"display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px;\">" +
      "    <div class=\"mc-lms-card-label\" style=\"margin:0;\">LLM Kural &amp; \u015eart D\u00fczeni (" + esc(rules.filter(function (x) { return x.enabled !== false; }).length) + "/" + esc(rules.length) + " Aktif)</div>" +
      "    <span class=\"mc-lms-tag\">Her LLM i\u00e7in kapsaml\u0131</span>" +
      "  </div>" +
      "  <div class=\"mc-rule-list\">" + (rulesHtml || "<div style=\"font-size:12px;color:#9ca3af;\">Hen\u00fcz kural yok.</div>") + "</div>" +
      "  " + addRuleFormHtml +
      "</div>" +

      /* CARD 3: FEW-SHOT STYLE TRAINING TEMPLATE */
      "<div class=\"mc-lms-card\">" +
      "  <div class=\"mc-lms-card-label\">LLM Stil &amp; Duygu E\u011fitim Kal\u0131b\u0131 (Few-Shot)</div>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-fewshot-en\"" + (s.rp_enable_few_shot !== false ? " checked" : "") + "> <span>Her LLM\u0027e a\u015fa\u011f\u0131daki \u00f6rnek T\u00fcrk\u00e7e anlat\u0131m ve * / \" kal\u0131b\u0131n\u0131 referans olarak \u00f6\u011fret</span></label>" +
      "  <textarea class=\"mc-lms-textarea\" id=\"f-fewshot-txt\" style=\"min-height:110px;font-size:12px;line-height:1.45;\">" + esc(s.rp_few_shot_example || "") + "</textarea>" +
      "  <div class=\"mc-lms-hint\" style=\"margin-top:5px;\">Bu \u00f6rnek metin kopyalanmaz; t\u00fcm ba\u011fl\u0131 motorlardaki modellerin hepsine ayn\u0131 3. ki\u015fi duygulu T\u00fcrk\u00e7e \u00fcslubu ve * / \" yerle\u015fimini \u00f6\u011fretir.</div>" +
      "</div>" +

      /* CARD 4: COLLAPSIBLE ADVANCED SETTINGS (MEMORY, LOREBOOK, RULEBOOK, SAMPLING) */
      "<details class=\"mc-rp-details\">" +
      "  <summary><span>Geli\u015fmi\u015f Ayarlar (Haf\u0131za, Lorebook, Rulebook, Top-P / Top-K)</span><span style=\"font-size:11px;color:#9ca3af;\">A\u00e7 / Kapat</span></summary>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\">" +
      "      <label><span>Top-P</span><span id=\"v-topp\">" + esc(s.top_p) + "</span></label>" +
      "      <input type=\"range\" class=\"mc-lms-range\" id=\"f-topp\" min=\"0.1\" max=\"1.0\" step=\"0.05\" value=\"" + esc(s.top_p) + "\">" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label><span>Tekrar Cezas\u0131</span><span id=\"v-rep\">" + esc(s.repeat_penalty) + "</span></label>" +
      "      <input type=\"range\" class=\"mc-lms-range\" id=\"f-rep\" min=\"1.0\" max=\"1.5\" step=\"0.02\" value=\"" + esc(s.repeat_penalty) + "\">" +
      "    </div>" +
      "  </div>" +
      "  <div class=\"mc-lms-grid2\">" +
      "    <div class=\"mc-lms-field\">" +
      "      <label><span>Top-K (AI Horde)</span><span id=\"v-topk\">" + esc(s.top_k) + "</span></label>" +
      "      <input type=\"range\" class=\"mc-lms-range\" id=\"f-topk\" min=\"0\" max=\"150\" step=\"5\" value=\"" + esc(s.top_k) + "\">" +
      "    </div>" +
      "    <div class=\"mc-lms-field\">" +
      "      <label><span>Aktif Haf\u0131za (Son Mesaj)</span><span id=\"v-histwin\">" + esc(s.history_window_messages || 32) + "</span></label>" +
      "      <input type=\"range\" class=\"mc-lms-range\" id=\"f-histwin\" min=\"8\" max=\"64\" step=\"2\" value=\"" + esc(s.history_window_messages || 32) + "\">" +
      "    </div>" +
      "  </div>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-tr-strict\"" + (s.rp_turkish_strict !== false ? " checked" : "") + "> <span>Kusursuz ve saf T\u00fcrk\u00e7e zorunlulu\u011fu</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-norm-fmt\"" + (s.rp_normalize_formatting !== false ? " checked" : "") + "> <span>Otomatik * ve \" bi\u00e7im d\u00fczenleyici (t\u0131rnak, konu\u015fmac\u0131 rengi, y\u0131ld\u0131z)</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-usemax\"" + (s.use_custom_max_tokens !== false ? " checked" : "") + "> <span>300 token aray\u00fcz s\u0131n\u0131r\u0131 yerine buradaki Max Token de\u011ferini kullan</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-hidethink\"" + (s.hide_thinking !== false ? " checked" : "") + "> <span>Model d\u00fc\u015f\u00fcnme bloklar\u0131n\u0131 (&lt;think&gt;) gizle</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-ltmem\"" + (s.enable_long_term_memory !== false ? " checked" : "") + "> <span>Uzun vadeli sohbet haf\u0131zas\u0131 ve ki\u015fi etiketleri (Memory Manager)</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-automem\"" + (s.auto_memory_extract !== false ? " checked" : "") + "> <span>Otomatik haf\u0131za (Auto-Memory) \u00e7\u0131kar</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-autosum\"" + (s.auto_rolling_summary !== false ? " checked" : "") + "> <span>Ba\u011flam\u0131 a\u015fan eski mesajlar\u0131 otomatik \u00f6zetle</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-lore\"" + (s.enable_lorebook !== false ? " checked" : "") + "> <span>Ba\u011fl\u0131 Lorebook kay\u0131tlar\u0131n\u0131 otomatik enjekte et</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-rb\"" + (s.enable_rulebook !== false ? " checked" : "") + "> <span>Ba\u011fl\u0131 Rulebook kurallar\u0131n\u0131 ve saya\u00e7lar\u0131n\u0131 aktar</span></label>" +
      "  <label class=\"mc-lms-check\"><input type=\"checkbox\" id=\"f-rbupd\"" + (s.rulebook_auto_update !== false ? " checked" : "") + "> <span>Her turda Rulebook saya\u00e7lar\u0131n\u0131 canl\u0131 g\u00fcncelle</span></label>" +
      "  <div class=\"mc-lms-field\" style=\"margin-top:8px;margin-bottom:0;\">" +
      "    <label>Ek Serbest Sistem Notu (Opsiyonel)</label>" +
      "    <textarea class=\"mc-lms-textarea\" id=\"f-sysprompt\" style=\"min-height:60px;\" placeholder=\"Ekstra \u00f6zel talimat...\">" + esc(s.custom_system_prompt || "") + "</textarea>" +
      "  </div>" +
      "</details>";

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
      if (inp && out) {
        inp.addEventListener("input", function () {
          out.textContent = inp.value;
        });
      }
    });

    function collectSettingsPatch() {
      return {
        rp_pov: document.getElementById("f-pov").value,
        rp_content_mode: document.getElementById("f-content").value,
        rp_emotion_depth: document.getElementById("f-emotion").value,
        rp_formatting_mode: document.getElementById("f-fmt").value,
        rp_turkish_strict: document.getElementById("f-tr-strict").checked,
        rp_normalize_formatting: document.getElementById("f-norm-fmt").checked,
        rp_enable_few_shot: document.getElementById("f-fewshot-en").checked,
        rp_few_shot_example: document.getElementById("f-fewshot-txt").value,
        max_tokens: parseInt(document.getElementById("f-maxtok").value, 10),
        temperature: parseFloat(document.getElementById("f-temp").value),
        top_p: parseFloat(document.getElementById("f-topp").value),
        top_k: parseInt(document.getElementById("f-topk").value, 10),
        history_window_messages: parseInt(document.getElementById("f-histwin").value, 10) || 32,
        repeat_penalty: parseFloat(document.getElementById("f-rep").value),
        use_custom_max_tokens: document.getElementById("f-usemax").checked,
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

    async function saveRulesArray(nextRules, msg) {
      try {
        var saved = await lmsApi("/settings", "POST", { rp_rules: nextRules });
        if (state.status) state.status.settings = saved;
        showToast(msg || "Kurallar g\u00fcncellendi.", "ok");
        await refreshStatus(false);
      } catch (e) {
        showToast("Kural kaydetme hatas\u0131: " + e.message, "err");
      }
    }

    // Presets
    document.getElementById("rp-pre-default").addEventListener("click", async function () {
      try {
        var saved = await lmsApi("/settings", "POST", {
          rp_pov: "3rd_person",
          rp_content_mode: "uncensored_nsfw",
          rp_emotion_depth: "high",
          rp_formatting_mode: "spicychat_strict",
          rp_turkish_strict: true,
          rp_normalize_formatting: true,
          rp_enable_few_shot: true,
          temperature: 0.78,
          max_tokens: 650
        });
        syncLocalInferenceStorage(saved);
        showToast("Haz\u0131r Profil: 3. Ki\u015fi Sans\u00fcrs\u00fcz T\u00fcrk\u00e7e RP uyguland\u0131!", "ok");
        await refreshStatus(false);
      } catch (e) {
        showToast("Profil uygulanamad\u0131: " + e.message, "err");
      }
    });

    document.getElementById("rp-pre-novel").addEventListener("click", async function () {
      try {
        var saved = await lmsApi("/settings", "POST", {
          rp_pov: "3rd_person",
          rp_content_mode: "uncensored_nsfw",
          rp_emotion_depth: "high",
          rp_formatting_mode: "spicychat_strict",
          rp_turkish_strict: true,
          rp_normalize_formatting: true,
          rp_enable_few_shot: true,
          temperature: 0.84,
          max_tokens: 960
        });
        syncLocalInferenceStorage(saved);
        showToast("Haz\u0131r Profil: Edebi Roman (Uzun & Duygulu) uyguland\u0131!", "ok");
        await refreshStatus(false);
      } catch (e) {
        showToast("Profil uygulanamad\u0131: " + e.message, "err");
      }
    });

    document.getElementById("rp-pre-fast").addEventListener("click", async function () {
      try {
        var saved = await lmsApi("/settings", "POST", {
          rp_pov: "3rd_person",
          rp_content_mode: "uncensored_nsfw",
          rp_emotion_depth: "concise",
          rp_formatting_mode: "spicychat_strict",
          rp_turkish_strict: true,
          rp_normalize_formatting: true,
          temperature: 0.72,
          max_tokens: 384
        });
        syncLocalInferenceStorage(saved);
        showToast("Haz\u0131r Profil: H\u0131zl\u0131 & K\u0131sa Diyalog uyguland\u0131!", "ok");
        await refreshStatus(false);
      } catch (e) {
        showToast("Profil uygulanamad\u0131: " + e.message, "err");
      }
    });

    // Save main settings
    document.getElementById("mc-lms-save-settings").addEventListener("click", async function () {
      try {
        var saved = await lmsApi("/settings", "POST", collectSettingsPatch());
        syncLocalInferenceStorage(saved);
        showToast("\u00dcretim & RP profili t\u00fcm LLM\u0027ler i\u00e7in kaydedildi!", "ok");
        await refreshStatus(false);
      } catch (e) {
        showToast("Kaydetme hatas\u0131: " + e.message, "err");
      }
    });

    // Reset to defaults
    document.getElementById("mc-rp-reset-btn").addEventListener("click", async function () {
      try {
        state.addingRule = false;
        state.editingRuleId = null;
        var saved = await lmsApi("/rp-reset", "POST", {});
        syncLocalInferenceStorage(saved);
        showToast("Varsay\u0131lan 3. ki\u015fi sans\u00fcrs\u00fcz T\u00fcrk\u00e7e RP kurallar\u0131 ve e\u011fitim kal\u0131b\u0131 geri y\u00fcklendi!", "ok");
        await refreshStatus(false);
      } catch (e) {
        showToast(e.message, "err");
      }
    });

    // Rule toggle, edit, delete
    body.querySelectorAll(".mc-rule-toggle").forEach(function (cb) {
      cb.addEventListener("change", function () {
        var rid = cb.getAttribute("data-id");
        var next = rules.map(function (item) {
          return item.id === rid ? Object.assign({}, item, { enabled: cb.checked }) : item;
        });
        saveRulesArray(next, cb.checked ? "Kural etkinle\u015ftirildi." : "Kural pasif yap\u0131ld\u0131.");
      });
    });

    body.querySelectorAll(".mc-rule-edit").forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.addingRule = false;
        state.editingRuleId = btn.getAttribute("data-id");
        renderDrawerBody();
      });
    });

    body.querySelectorAll(".mc-rule-del").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var rid = btn.getAttribute("data-id");
        var next = rules.filter(function (item) { return item.id !== rid; });
        saveRulesArray(next, "Kural silindi.");
      });
    });

    // Inline rule editor handlers
    var edScope = document.getElementById("ed-rule-scope");
    var edCustom = document.getElementById("ed-rule-custom-scope");
    if (edScope && edCustom) {
      edScope.addEventListener("change", function () {
        edCustom.style.display = edScope.value === "__custom__" ? "block" : "none";
      });
    }
    var edCancel = document.getElementById("ed-rule-cancel");
    if (edCancel) {
      edCancel.addEventListener("click", function () {
        state.editingRuleId = null;
        renderDrawerBody();
      });
    }
    var edSave = document.getElementById("ed-rule-save");
    if (edSave) {
      edSave.addEventListener("click", function () {
        var rid = edSave.getAttribute("data-id");
        var ttl = document.getElementById("ed-rule-title").value.trim();
        var txt = document.getElementById("ed-rule-text").value.trim();
        var sc = edScope.value === "__custom__" ? (edCustom.value.trim() || "all") : edScope.value;
        if (!txt) {
          showToast("Kural metni bo\u015f olamaz.", "err");
          return;
        }
        var next = rules.map(function (item) {
          return item.id === rid ? Object.assign({}, item, { title: ttl || txt.slice(0, 40), text: txt, scope: sc }) : item;
        });
        state.editingRuleId = null;
        saveRulesArray(next, "Kural g\u00fcncellendi!");
      });
    }

    // Add new rule handlers
    var openAddBtn = document.getElementById("mc-add-rule-open");
    if (openAddBtn) {
      openAddBtn.addEventListener("click", function () {
        state.editingRuleId = null;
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
    if (newCancel) {
      newCancel.addEventListener("click", function () {
        state.addingRule = false;
        renderDrawerBody();
      });
    }
    var newSave = document.getElementById("new-rule-save");
    if (newSave) {
      newSave.addEventListener("click", function () {
        var ttl = document.getElementById("new-rule-title").value.trim();
        var txt = document.getElementById("new-rule-text").value.trim();
        var sc = newScope.value === "__custom__" ? (newCustom.value.trim() || "all") : newScope.value;
        if (!txt) {
          showToast("L\u00fctfen bir kural / \u015fart metni girin.", "err");
          return;
        }
        var next = rules.concat([{
          id: "rule-" + Date.now(),
          title: ttl || txt.slice(0, 40),
          text: txt,
          enabled: true,
          scope: sc
        }]);
        state.addingRule = false;
        saveRulesArray(next, "Yeni LLM kural\u0131 eklendi!");
      });
    }
  }

  /* ==================== MENU 5: LIVE LOGS ==================== */
  function renderLogsTab(body, st, toastHtml) {
    var prov = st.active_provider || "openrouter";
    var provNames = { aihorde: "AI Horde", groq: "Console Groq", openrouter: "OpenRouter", nvidia: "NVIDIA", oneai: "One AI", inferway: "Inferway" };
    var curModel = getActiveModelIdentifier(st);
    var logs = (st.logs || []).slice().reverse();
    var logsHtml = logs.length
      ? logs
          .map(function (l) {
            return (
              "<div class=\"mc-lms-log-line " + esc(l.level) + "\">" +
              "<span class=\"mc-lms-log-time\">[" + esc(l.time) + "]</span>" +
              esc(l.message) +
              "</div>"
            );
          })
          .join("")
      : "<div class=\"mc-lms-log-line\">Hen\u00fcz kay\u0131t yok.</div>";

    var cs = st.cloud_sync || {};
    var csBadge = cs.enabled
      ? "<span class=\"mc-lms-tag\" style=\"background:rgba(16,185,129,0.2);color:#6ee7b7;\">Aktif \u00b7 " + esc(cs.repo + "@" + (cs.branch || "meirchat-data")) + "</span>"
      : "<span class=\"mc-lms-tag\">Yerel Mod</span>";
    var csLast = cs.last_sync_at ? ("Son bulut yede\u011fi: " + new Date(cs.last_sync_at * 1000).toLocaleTimeString("tr-TR")) : (cs.enabled ? "De\u011fi\u015fikliklerde otomatik yedeklenir" : "Manuel JSON yedekleme her zaman haz\u0131r");

    body.innerHTML =
      toastHtml +
      "<div class=\"mc-lms-card\">" +
      "  <div class=\"mc-lms-card-label\">Aktif Ba\u011flant\u0131 \u00d6zeti</div>" +
      "  <div style=\"display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;\">" +
      "    <div style=\"font-size:13px;font-weight:700;color:#f4f4f5;\">" + esc(provNames[prov] || prov) + " \u00b7 <span style=\"color:#a5b4fc;\">" + esc(curModel || "-") + "</span></div>" +
      "    <button type=\"button\" class=\"mc-lms-btn\" id=\"mc-logs-refresh\">Durumu Yenile</button>" +
      "  </div>" +
      "</div>" +
      "<div class=\"mc-lms-card\">" +
      "  <div class=\"mc-lms-card-label\" style=\"display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;\"><span>Bulut Yedekleme & Veri Y\u00f6netimi</span>" + csBadge + "</div>" +
      "  <div style=\"font-size:11.5px;color:#a1a1aa;margin-bottom:9px;\">" + esc(csLast) + (cs.last_error ? (" \u00b7 <span style=\"color:#fca5a5;\">" + esc(cs.last_error) + "</span>") : "") + "</div>" +
      "  <div style=\"display:flex;gap:7px;flex-wrap:wrap;\">" +
      (cs.enabled ? "<button type=\"button\" class=\"mc-lms-btn primary\" id=\"mc-cloud-sync-btn\">\u015eimdi Buluta Yedekle</button>" : "") +
      "    <button type=\"button\" class=\"mc-lms-btn\" id=\"mc-backup-export-btn\">Yedek \u0130ndir (.json)</button>" +
      "    <button type=\"button\" class=\"mc-lms-btn\" id=\"mc-backup-import-btn\">Yedek Y\u00fckle</button>" +
      "    <input type=\"file\" id=\"mc-backup-file-inp\" accept=\".json,application/json\" style=\"display:none;\">" +
      (st.auth_enabled ? "<button type=\"button\" class=\"mc-lms-btn\" id=\"mc-logout-btn\" style=\"margin-left:auto;border-color:rgba(239,68,68,0.45);color:#fca5a5;\">\u00c7\u0131k\u0131\u015f Yap</button>" : "") +
      "  </div>" +
      "</div>" +
      "<div class=\"mc-lms-card\">" +
      "  <div class=\"mc-lms-card-label\">Canl\u0131 Sistem G\u00fcnl\u00fc\u011f\u00fc (AI Horde \u00b7 Console Groq \u00b7 OpenRouter \u00b7 NVIDIA \u00b7 One AI \u00b7 Inferway)</div>" +
      "  <div class=\"mc-lms-logs\" style=\"max-height:360px;\">" + logsHtml + "</div>" +
      "</div>";

    var refBtn = document.getElementById("mc-logs-refresh");
    if (refBtn) {
      refBtn.addEventListener("click", async function () {
        await refreshStatus(false);
        showToast("Sistem g\u00fcnl\u00fc\u011f\u00fc yenilendi.", "ok");
      });
    }
    var syncBtn = document.getElementById("mc-cloud-sync-btn");
    if (syncBtn) {
      syncBtn.addEventListener("click", async function () {
        state.busy = true;
        showToast("Veriler GitHub yedek dal\u0131na aktar\u0131l\u0131yor...", "info");
        try {
          var res = await lmsApi("/backup/sync", "POST", {});
          if (res && res.ok) {
            showToast(res.message || "Buluta yedeklendi!", "ok");
          } else {
            showToast((res && res.error) || "Yedekleme hatas\u0131", "err");
          }
        } catch (e) {
          showToast("Yedekleme hatas\u0131: " + e.message, "err");
        } finally {
          state.busy = false;
          await refreshStatus(false);
        }
      });
    }
    var expBtn = document.getElementById("mc-backup-export-btn");
    if (expBtn) {
      expBtn.addEventListener("click", function () {
        window.location.href = "/__local_lms/backup/export";
      });
    }
    var impBtn = document.getElementById("mc-backup-import-btn");
    var impInp = document.getElementById("mc-backup-file-inp");
    if (impBtn && impInp) {
      impBtn.addEventListener("click", function () { impInp.click(); });
      impInp.addEventListener("change", function () {
        var file = impInp.files && impInp.files[0];
        if (!file) return;
        var reader = new FileReader();
        reader.onload = async function () {
          try {
            var parsed = JSON.parse(String(reader.result || "{}"));
            var res = await lmsApi("/backup/import", "POST", parsed);
            showToast((res && res.message) || "Yedek geri y\u00fcklendi! Sayfa yenileniyor...", "ok");
            setTimeout(function () { window.location.reload(); }, 900);
          } catch (e) {
            showToast("Yedek y\u00fcklenemedi: " + e.message, "err");
          }
        };
        reader.readAsText(file);
      });
    }
    var logoutBtn = document.getElementById("mc-logout-btn");
    if (logoutBtn) {
      logoutBtn.addEventListener("click", function () {
        window.location.href = "/__local_logout";
      });
    }
  }

  /* ==================== CHARACTER CREATE / EDIT: TEK vs COK KARAKTERLI ==================== */
  var charModeUi = {
    loadedFor: "",
    mode: "single",
    saving: false
  };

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
      if (badgeEl) {
        badgeEl.textContent = "Kaydediliyor...";
        badgeEl.className = "mc-cmode-badge saving";
      }
      fetch("/__local_api/v2/characters/" + encodeURIComponent(editCharId), {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rp_character_mode: norm })
      })
        .then(function (r) {
          if (!r.ok) throw new Error("HTTP " + r.status);
          if (badgeEl) {
            badgeEl.textContent = "Kaydedildi \u2713";
            badgeEl.className = "mc-cmode-badge saved";
          }
        })
        .catch(function () {
          if (badgeEl) {
            badgeEl.textContent = "Kaydetme hatas\u0131";
            badgeEl.className = "mc-cmode-badge err";
          }
        })
        .finally(function () {
          charModeUi.saving = false;
        });
    } else if (badgeEl && !editCharId) {
      badgeEl.textContent = norm === "multi" ? "Se\u00e7ili: \u00c7ok karakterli" : "Se\u00e7ili: Tek karakter";
      badgeEl.className = "mc-cmode-badge";
    }
  }

  function injectCharacterModeSelector() {
    var form = document.querySelector('[data-testid="CharacterForm"]');
    if (!form) {
      if (charModeUi.loadedFor) {
        charModeUi.loadedFor = "";
        window.__meirchatCharMode = "";
      }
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
        "    <div class=\"mc-cmode-opt-top\">" +
        "      <span class=\"mc-cmode-ico\">&#128100;</span>" +
        "      <span class=\"mc-cmode-name\">Tek karakter</span>" +
        "      <span class=\"mc-cmode-check\">\u2713</span>" +
        "    </div>" +
        "    <div class=\"mc-cmode-desc\">1\u0027e 1 odak: LLM yaln\u0131zca bu karakteri canland\u0131r\u0131r; siz istemedik\u00e7e yeni yan karakter eklemez.</div>" +
        "  </button>" +
        "  <button type=\"button\" class=\"mc-cmode-opt\" data-mode=\"multi\" aria-pressed=\"false\">" +
        "    <div class=\"mc-cmode-opt-top\">" +
        "      <span class=\"mc-cmode-ico\">&#128101;</span>" +
        "      <span class=\"mc-cmode-name\">\u00c7ok karakterli</span>" +
        "      <span class=\"mc-cmode-check\">\u2713</span>" +
        "    </div>" +
        "    <div class=\"mc-cmode-desc\">Ya\u015fayan d\u00fcnya: Hikayedeki karakterler ve Lorebook d\u0131\u015f\u0131nda da LLM ak\u0131\u015fa g\u00f6re yeni karakterler ekler.</div>" +
        "  </button>" +
        "</div>";

      // Mount prominently right above Personality/Persona (or right after Title/Name)
      var persEl = form.querySelector('[data-testid="CharacterForm-PersonalityInput"]');
      var titleEl = form.querySelector('[data-testid="CharacterForm-TitleInput"]');
      var nameEl = form.querySelector('[data-testid="CharacterForm-NameInput"]');
      var inserted = false;
      if (persEl) {
        var persField = persEl.closest("[data-field-name]") || persEl.parentElement;
        if (persField && persField.parentNode) {
          persField.parentNode.insertBefore(box, persField);
          inserted = true;
        }
      }
      if (!inserted && (titleEl || nameEl)) {
        var refEl = titleEl || nameEl;
        var refField = refEl.closest("[data-field-name]") || refEl.parentElement;
        if (refField && refField.parentNode) {
          refField.parentNode.insertBefore(box, refField.nextSibling);
          inserted = true;
        }
      }
      if (!inserted) {
        form.insertBefore(box, form.firstChild);
      }

      var badgeEl = box.querySelector("#mc-cmode-badge");
      box.querySelectorAll(".mc-cmode-opt").forEach(function (btn) {
        btn.addEventListener("click", function () {
          var picked = btn.getAttribute("data-mode") || "single";
          setSelectedCharMode(picked, getEditCharIdFromUrl(), badgeEl, true);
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
              if (b2) {
                b2.textContent = m === "multi" ? "Aktif: \u00c7ok karakterli" : "Aktif: Tek karakter";
                b2.className = "mc-cmode-badge";
              }
            }
          })
          .catch(function () {});
      } else {
        setSelectedCharMode("single", "", badge, false);
      }
    }
  }

  function renderAll() {
    renderProviderBar();
    updateTabDots();
    renderDrawerBody();
  }

  function boot() {
    injectChromeButtons();
    injectCharacterModeSelector();
    refreshStatus(false);
    var obs = new MutationObserver(function () {
      injectChromeButtons();
      injectCharacterModeSelector();
    });
    obs.observe(document.documentElement, { childList: true, subtree: true });
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && state.open) {
        closeDrawer();
      }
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
