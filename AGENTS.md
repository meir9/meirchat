# Meirchat — Project Guide & Agent Handoff (`AGENTS.md`)

> Automatically loaded by Antigravity Remote Agents and local sessions working on `meir9/meirchat`.

## 1. Project Overview
**Meirchat** is a Turkish-first, self-hosted & cloud-deployed AI character roleplay web application that wraps the SpicyChat SPA frontend (`spicychat.ai/`) with a full Python backend (`server.py`), 8 integrated LLM/Vision providers, persistent memory/lorebook/rulebook systems, and a custom dark UI overlay (`meirchat/lmstudio-ui.js`, `meirchat/lmstudio-ui.css`).

- **GitHub Repository:** `meir9/meirchat` (private, `main` branch)
- **Live Render Deployment:** `https://meirchat-hsbp.onrender.com/tr` (auto-deploys from `main` via `render.yaml`, start command `python -u server.py`, health check `/__local_health`)
- **Persistent Cloud Data Branch:** `meirchat-data` (managed automatically by `cloud_sync.py` — **never delete or force-push**)
- **User Language & Style:** Always reply concisely in **Turkish**.

---

## 2. Non-Negotiable Rules
1. **NEVER modify files inside `spicychat.ai/` on disk.** All UI/runtime customizations must live in `meirchat/lmstudio-ui.js`, `meirchat/lmstudio-ui.css`, or `RUNTIME_SHIM` inside `server.py`.
2. **NEVER call `.remove()` on React-managed DOM elements.** To hide SpicyChat UI elements, always use CSS `display: none !important` (and `el.style.setProperty("display", "none", "important")` in JS fallbacks) so React reconciliation never throws `NotFoundError`.
3. **Keep `RUNTIME_SHIM` in `server.py` pure ASCII** (`rb"""..."""`).
4. **NEVER hardcode or commit ANY API key, token, or password** in `.py`, `.js`, `.css`, `.md`, or `local_data.json`.
   - On Render, secrets are supplied strictly via Environment Variables: `MEIRCHAT_PASSWORD`, `AIHORDE_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `NVIDIA_API_KEY`, `ONEAI_API_KEY`, `INFERWAY_API_KEY`, `NEARAI_API_KEY`, `UNCENSOREDLLM_API_KEY`, `MEIRCHAT_SYNC_GITHUB_TOKEN`, `MEIRCHAT_SYNC_GITHUB_REPO`.
   - Before pushing to GitHub, confirm zero secrets exist in tracked files (`local_data.json` must have blank `""` for every `api_key`).
5. **Always bump the asset cache-bust query parameter** (`?v=21` → `?v=22`, etc.) in `server.py` whenever editing `meirchat/lmstudio-ui.js` or `meirchat/lmstudio-ui.css` so desktop and iPhone Safari load fresh assets immediately.

---

## 3. Architecture & Key Files
- **`server.py`**:
  - Serves the SPA, `meirchat/` assets, user `uploads/`, self-unregistering `/sw.js`, Meirchat `/manifest.json`, and injects `RUNTIME_SHIM` (currently loading `lmstudio-ui.css?v=26` and `lmstudio-ui.js?v=26`).
  - Emulates SpicyChat endpoints under `/__local_api/...` (characters, conversations, messages, personas, lorebooks, rulebooks, memories, chat image uploads).
  - Exposes management endpoints: `/__local_lms/*` (status, settings, RP defaults reset, backup export/import/sync), plus per-provider endpoints `/__local_horde/*`, `/__local_groq/*`, `/__local_openrouter/*`, `/__local_nvidia/*`, `/__local_oneai/*`, `/__local_inferway/*`, `/__local_nearai/*`, `/__local_uncensored/*`.
  - Optional 30-day cookie password gate when `MEIRCHAT_PASSWORD` is set.
- **`lmstudio_bridge.py`**:
  - Unified 6-provider orchestrator (`LMStudioBridge`) and single source of truth for generation settings (`max_tokens`, `context_length` default `32768`, `temperature`, `top_p`, `top_k`, `repetition_penalty`, `history_window_messages`, etc.).
  - Compiles non-negotiable, numbered **`MUTLAK SİSTEM PROTOKOLÜ`** directives in `_build_rp_system_block()` and appends the per-turn **`[ZORUNLU EMİR KİLİDİ]`** (`rp_depth0_lock`) at Depth 0.
  - Handles active RP settings:
    - 8 directorial/strictness dropdowns: `rp_strictness` (`ironclad` | `strict` | `balanced`), `rp_content_mode`, `rp_pov`, `rp_formatting_mode`, `rp_narrative_style` (`cinematic_raw` | `literary_deep` | `dark_intense` | `natural_vivid`), `rp_emotion_depth` (`visceral` | `high` | `balanced` | `concise`), `rp_pacing` (`proactive` | `slow_burn` | `dynamic_fast`), `rp_dialogue_style` (`sharp_authentic` | `subtext_heavy` | `bold_direct`).
    - 5 mandatory lock toggles: `rp_depth0_lock`, `rp_anti_cliche`, `rp_show_dont_tell`, `rp_enforce_character_agency`, `rp_no_rushing`.
    - Mandatory custom directives (`custom_system_prompt`), few-shot style anchor, auto-memory, rolling summary, lorebook & rulebook live state updates, and chat image vision analysis.
- **8 Integrated AI Provider Bridges:**
  - `aihorde_bridge.py` — AI Horde (default: `Qwen/Qwen3.8-27B`)
  - `groq_bridge.py` — Console Groq (default: `qwen/qwen3.8-27b`)
  - `openrouter_bridge.py` — OpenRouter (default: `nvidia/nemotron-3-ultra-550b-a55b:free`)
  - `nvidia_bridge.py` — NVIDIA NIM (default: `nvidia/nemotron-3.5-super-vl-120b-a12b`)
  - `oneai_bridge.py` — One AI (`https://api.oneaiapikey.com/v1`, default: `qwen4-35b-abliterated:free`). **Important:** Free-tier `:free` models allow only 1 concurrent request per account (`self._req_lock` serializes calls) and require `reasoning_effort="none"` (do not send conflicting `chat_template_kwargs`).
  - `inferway_bridge.py` — Inferway (`https://api.inferway.ai/v1`, default: `qwen/qwen4-35b-a3b-uncensored`)
  - `nearai_bridge.py` — NEAR AI Cloud (`https://cloud-api.near.ai/v1`, default: `Qwen/Qwen3.8-27B-abliterated`)
  - `uncensoredllm_bridge.py` — Uncensored LLM API (`https://api.uncensoredllmapi.com/v1`, default: `uncensored`, 100K ctx)
- **`cloud_sync.py`**:
  - `GitHubCloudSync` + `sanitize_store_for_cloud()` — syncs `local_data.json` (with API keys stripped) and `uploads/` to the `meirchat-data` branch so Render free-tier restarts preserve all chats, characters, personas, memories, and uploads.
- **`meirchat/lmstudio-ui.js` & `meirchat/lmstudio-ui.css`**:
  - Unified 3-tab drawer (`Bağlantı & Model`, `Üretim & RP`, `Sistem & Yedek`) with a persistent 6-engine 1-click switcher bar.
  - Hooks SpicyChat's Chat `...` → `Generation Settings` (`[data-testid="chat-gen-settings-menu-item"]`, relabeled `Bağlantı & Üretim Ayarları`) directly into the `Üretim & RP` tab, and Account Settings `Default Model` into `Bağlantı & Model`.
  - Injects the Character Behavior Mode selector (`Tek karakter` / `Çok karakterli`) on Character Create/Edit pages.
  - Cleanly hides unused SpicyChat UI: AI image generation buttons, Create Image / Gallery nav links, and global/sidebar legal footers (`AppFooter`, `MinimalFooter`, `NavigationListFooter`).

---

## 4. Current Status (Latest Baseline)
- **Asset Version:** `?v=26`
- **Completed & Deployed on `main`:**
  1. All 6 AI providers live & verified (RP + Vision).
  2. Unified 3-tab Connection & Generation Settings hub hooked into SpicyChat menus.
  3. Sharp, non-negotiable mandatory LLM directive engine (`MUTLAK SİSTEM PROTOKOLÜ`, Depth-0 lock, 8 style/strictness dropdowns, 4 presets, 5 compliance locks, mandatory custom directives).
  4. Global & sidebar SpicyChat/NextDay AI legal footers removed cleanly via CSS + React-safe JS fallback.
  5. Fixed mobile black-screen-after-load bug (`[class*="announcekit"]` had matched `body.announcekit-booster-bar-...-body`; scoped to `:not(html):not(body)` + blocked `announcekit.app`/`announcekit.co`/`tapfiliate.com`/`trackjs.com` scripts) and neutralized stale SpicyChat Workbox `/sw.js` + served clean Meirchat `/manifest.json` on public auth paths.
  6. Mobile iPhone 14 Pro Max (`430x932`) & small-iPhone (`390x844`) responsive polish: 0px horizontal overflow in top header, collapsed ghost notification wrapper gap, Dynamic Island `env(safe-area-inset-top/bottom)` offsets on headers/drawers, and full-width 1-column mobile dropdowns.
  7. `Sohbetler` list (`GET /v2/conversations`) deduplicates strictly to 1 active/latest conversation per chatbot; starting a new chat moves older conversations out of the main `Sohbetler` list into `Kayıtlı Sohbetleri Gör` (`GET /v2/characters/:id/conversations`).
- **Note on Backup Import (`/__local_lms/backup/import`):** Currently performs a full store replace (preserving existing non-empty API keys). If the user asks to transfer a single chat without overwriting other cloud chats, add a merge-mode import or single-conversation export/import endpoint.

---

## 5. Verification Checklist Before Pushing to `main`
1. `python -m py_compile server.py lmstudio_bridge.py cloud_sync.py aihorde_bridge.py groq_bridge.py openrouter_bridge.py nvidia_bridge.py oneai_bridge.py inferway_bridge.py nearai_bridge.py uncensoredllm_bridge.py`
2. `node --check meirchat/lmstudio-ui.js` and verify every `getElementById("...")` matches an element `id` in the file.
3. Confirm `?v=NN` is bumped in `server.py` if JS/CSS changed.
4. Scan tracked files to confirm **0 API keys** (`gsk_`, `sk-or-v1-`, `nvapi-`, `inferway_live_`, `sk-...`) appear anywhere.
5. Smoke-test `python -u server.py 8090` (`GET /__local_health`, `GET /__local_lms/status`, `GET /`) and check for zero tracebacks before pushing to `origin main`.
