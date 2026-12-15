# Meirchat — Master Agent & Developer Guide (`AGENTS.md`)

> Automatically read by **Antigravity**, **ChatGPT Codex / GitHub**, and local coding agents working on `meir9/meirchat`.
> **Current Baseline:** `Meirchat v2.3.6` | **User Language:** Always reply concisely in **Turkish**.

---

## 1. Project Overview
**Meirchat** is a Turkish-first, uncensored, self-hosted & cloud-deployed AI roleplay platform wrapping the SpicyChat SPA frontend (`spicychat.ai/`) with a zero-dependency Python backend (`server.py`), 7 integrated LLM/Vision providers (including Google Colab KoboldCpp + Gemma 4), a 13-axis Dynamic Psychology & Libido engine, an interactive in-story **iPhone 16 Pro OS**, real-time two-way Rulebook HUD sync, Multi-Character Studio (`/studio`), and GitHub CloudSync.

- **GitHub Repo:** `meir9/meirchat` (private, `main` branch → Render auto-deploy)
- **Live Render URL:** `https://meirchat-hsbp.onrender.com/tr` and `/studio` (`render.yaml`, start: `python -u server.py`, health: `/__local_health`)
- **Local URL:** `http://127.0.0.1:8090/tr` (`py -u server.py 8090` on Windows / `python3 -u server.py 8090` on Linux)
- **Persistent Cloud Data Branch:** `meirchat-data` (managed automatically by `cloud_sync.py` — **NEVER delete, overwrite, or force-push**)
- **Google Colab Notebook:** `Meirchat_Colab_LLM.ipynb` (KoboldCpp + Cloudflare quick tunnel + Google Drive model cache)

---

## 2. Non-Negotiable Rules (NEVER Break These)
1. **NEVER modify any file inside `spicychat.ai/` on disk.** All UI/runtime customizations belong strictly in `meirchat/*.js`, `meirchat/*.css`, or `RUNTIME_SHIM` inside `server.py`.
2. **NEVER call `.remove()` on React-managed DOM nodes.** Hide SpicyChat elements ONLY via CSS `display: none !important` (or `el.style.setProperty("display", "none", "important")` in JS fallbacks) so React reconciliation never throws `NotFoundError`.
3. **Keep `RUNTIME_SHIM` in `server.py` pure ASCII** (`rb"""..."""`). Put UTF-8 / Turkish copy inside `meirchat/*.js` or `.css`.
4. **ZERO SECRETS in code, docs, commits, or `local_data.json`:**
   - Never hardcode, print, or commit any API key, token, or password (`gsk_`, `sk-or-v1-`, `nvapi-`, `ghp_`, `github_pat_`, `AIza`, `hf_`, `inferway_live_`).
   - On Render, secrets live strictly in Environment Variables (`MEIRCHAT_PASSWORD`, `AIHORDE_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `NVIDIA_API_KEY`, `ONEAI_API_KEY`, `MEIRCHAT_SYNC_GITHUB_TOKEN`, `MEIRCHAT_SYNC_GITHUB_REPO`).
   - NEVER commit personal `local_data.json` changes containing real user chats or API keys.
5. **ALWAYS bump `?v=` cache-bust query params in `server.py`** whenever editing any `meirchat/*.js` or `meirchat/*.css` file (so desktop & iPhone Safari load fresh assets immediately):
   - Current versions: `lmstudio-ui.css?v=42`, `lmstudio-ui.js?v=41`, `meirchat-v2-phone.css?v=25`, `dating-portraits.js?v=1`, `meirchat-v2-phone.js?v=30`.
6. **Zero external pip dependencies & no frontend bundler:** Keep Python stdlib-only and frontend vanilla JS/CSS.
7. **Git / PR Workflow for Multi-Agent Collaboration (ChatGPT Codex + Antigravity):**
   - When working via ChatGPT Codex, commit changes on a feature branch (`chatgpt/...` or `feature/...`) and open a Pull Request to `main`, OR ensure `python3 verify_all.py` passes 100% before merging to `main` (which triggers Render auto-deploy).
   - **NEVER touch branch `meirchat-data`**.
   - Never truncate code with placeholders (`// ... rest unchanged ...`); always deliver complete, runnable edits + unit tests.

---

## 3. Architecture & Core Invariants (v2.3.6)

### Backend Modules
- **`server.py`**:
  - Serves SPA, `meirchat/` assets, user `uploads/`, self-unregistering `/sw.js`, `/manifest.json`, and injects `RUNTIME_SHIM`.
  - Emulates SpicyChat `/__local_api/...` endpoints + exposes `/__local_lms/*`, `/__local_phone/*`, `/__local_studio`, `/__local_transfer/*`, `/__local_health`, and provider endpoints (`/__local_horde/*`, `/__local_groq/*`, `/__local_openrouter/*`, `/__local_nvidia/*`, `/__local_oneai/*`, `/__local_colab/*`, `/__local_custom_local/*`).
  - Syncs `conversation_psych` canonically on `GET /__local_lms/v2/state`, `GET /__local_phone/state`, `POST /__local_phone/contacts/add`, and `POST /__local_lms/v2/psych/<cid>` (supports all 13 `PSYCH_AXES` + `manual_updated_at` so Regenerate preserves fresh manual slider changes).
- **`lmstudio_bridge.py`**:
  - Unified 7-provider orchestrator (`LMStudioBridge`) and single source of truth for generation & RP settings (`context_length` default `32768`, `max_tokens`, `rp_dialogue_ratio`, `rp_content_mode`, `rp_depth0_lock`, `rp_turkish_strict`, etc.).
  - **Gemma 4 SWA Recency Layout:** Places lean scene context (`ACTIVE SCENE CONTEXT & CANON`) ABOVE the user's live turn, and places a crisp native-Turkish `[IMMEDIATE REACTION LOCK — BU TUR KİLİDİ]` IMMEDIATELY AFTER the user's message so the last 3–4 full turns stay inside Gemma 4's 2,176-token Sliding-Window Attention.
  - **Injects 13-axis Psychology + Libido** in `normal`, `regenerate`, `continue`, AND `depth0_lock=False` modes with explicit behavioral obedience directives.
  - **High-Impact Event Reactivity & Anti-Loop:** `_detect_high_impact_user_event` (police/155/112, weapons, violence, escape, evidence) + `_did_reply_ignore_critical_event` auto-repair guard + `_extract_overused_phrases` blacklist + universal anti-repetition guard across `normal`, `continue`, and `regenerate`.
  - **Player location** is resolved by `story_location.py` before Lorebook matching and committed from the same player action. Keep generated replies, model patches and NPC movement out of this decision. Preserve manual edits and completed rides.
  - **Director Mode (`/cmd`) & Scene Transitions (`***...***`):** `/cmd` is invisible to characters; `***...***` advances story time/location/flow.
  - **100% Uncensored +18, Realism Engine V1.0 & Kinship Lock:** Active persona is single source of truth for `{{user}}`; prevents false `anne/baba/kızım/oğlum` address errors.
- **`colab_bridge.py`**:
  - Google Colab / KoboldCpp OpenAI-compatible bridge tuned specifically for **Gemma 4 Heretic** models.
  - **CRITICAL TURKISH COHERENCE INVARIANT:** Keep `dry_allowed_length=4` (2 corrupts Turkish names/suffixes!), DO NOT send `frequency_penalty`, keep `repeat_penalty=1.04–1.08` when DRY is active, `dry_multiplier=0.65`, `presence_penalty=0.08`, `min_p=0.08`, `top_p=0.88–0.92`.
- **`meirchat_v2_engine.py`**:
  - **`CharacterPsychEngine` (13 Axes + Libido):** `trust`, `love`, `attraction`, `libido`, `loyalty`, `jealousy`, `anger`, `hurt`, `longing`, `courage`, `shyness`, `stress`, `fatigue`.
  - Canonical name resolution (`Valeria` ↔ `Valeria Akdova` merge cleanly; excludes active user persona & simulator hub titles like `"Aile"`), auto-discovers newly spoken & `/cmd`-introduced NPCs, evolves all 13 axes per-character across 18 Turkish agglutinative-safe semantic event patterns, and translates high/low/manual axes into vivid Turkish behavioral directives (`format_prompt_block`).
  - **`MemoryV2Engine`**: Branch/swipe/delete-aware filtering + code-level epistemic isolation (`apply_epistemic_isolation` returns `(visible_mems, withheld_secrets)`).
  - **`WorldStateEngine`**, **`RulebookV2Engine`**, **`ReplyQualityAuditor`**, **`CloudSyncMerger`**.
- **`phone_os.py`**:
  - Working in-story iPhone 16 Pro OS backend:
    - **📞 Telefon** (100% text-based written calls — NO voice/TTS; `155 Polis`, `112 Ambulans`, `Taksi`, `Güvenlik` + story contacts; injects full 13-axis psychology & epistemically isolated memories; evolves character psychology on each turn; injects call context into main chat).
    - **💬 Mesajlar (SMS)** (13-axis psychology & epistemic isolation + live psychology update + private memory).
    - **🏦 MeirBank** (priority-scored multi-account Rulebook sync, `Banka Hesabı` > `Yatırım Hesabı`, virman, transfers, Undo).
    - **Veste, Mira, Filem, Volt, Luma & Envanter** (per-store catalogues, shared cart and inventory, AI search, Rulebook outfits).
    - **Rota** (`rota.py`, `rota_data/`) generates home and vehicle listings. Validate prices on the server before checkout.
    - **MeirBank** uses `phone_credit.py` to settle card debt on story dates. Keep world, Rulebook and Studio clocks aligned.
    - **MeirAir** uses the story clock and bank. See [catalogue sources and flight rules](PHONE_CATALOGS.md).
    - **🌐 Safari** (dual tabs: `Hikâye Ağı` AI search + SSRF-hardened `Gerçek Web` reader).
- **`studio.py` & `world.py`**: Multi-character scene studio (`/studio`).
- **`chat_transfer.py`**: Single-chat `.meirchat.json` export/import preserving phone, psych, world, and rulebook state.
- **`cloud_sync.py`**: Automated 0-secret backup/restore to `meirchat-data` branch.
- **Provider Bridges:** `aihorde_bridge.py`, `groq_bridge.py`, `openrouter_bridge.py`, `nvidia_bridge.py`, `oneai_bridge.py` (`reasoning_effort="none"`, 1 concurrent request lock), `colab_bridge.py`, `custom_openai_bridge.py`.

### Frontend Assets (`meirchat/`)
- **`meirchat/lmstudio-ui.js` & `lmstudio-ui.css`**: Settings drawer (Connection & 7 providers, Generation & RP, Rules, Memories, Cloud/Backup).
- **`meirchat/meirchat-v2-phone.js` & `meirchat-v2-phone.css`**:
  - iPhone 16 Pro OS drawer (auto-opens side-by-side on desktop `>= 1180px`, full-screen drawer on mobile).
  - **Two-Way Live Redux ↔ iPhone Rulebook Sync:** Dispatches `rulebook/updateConversationRulebookMeter/fulfilled` with exact `replacedSnapshot` from React fiber; watches `store.subscribe`, `window.fetch`, and swipe `active_msg_id` for reverse sync.
  - **❤️ İlişkiler & Psikoloji:** 13 draggable 60fps range sliders (`Libido` included) synced live to chat characters and phone contacts.

---

## 4. Verification Before Merging / Pushing to `main`
Run the cross-platform all-in-one verification script from the repo root (works on Windows `py` and Linux `python3`):

```bash
python3 verify_all.py   # Linux / macOS / ChatGPT Codex
py verify_all.py        # Windows PowerShell
```

`verify_all.py` automatically verifies:
1. `py_compile` across all Python modules
2. `node --check` on `meirchat/lmstudio-ui.js` and `meirchat/meirchat-v2-phone.js`
3. Strict **0-secret scan** across all tracked source & config files
4. All **7 test suites** in `tests/`:
   - `tests/verify_psych_13axis_sync.py`
   - `tests/verify_anti_loop_and_events.py`
   - `tests/verify_phone_os.py`
   - `tests/verify_chat_transfer.py`
   - `tests/verify_studio.py`
   - `tests/verify_studio_ui.cjs`
   - `tests/verify_transfer_ui.cjs`
