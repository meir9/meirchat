# Meirchat — Master Agent & Developer Guide (`AGENTS.md`)

> Automatically read by **ChatGPT / Codex** (primary full-lifecycle developer & deployer) and any coding agent working on `meir9/meirchat`.
> **Current Baseline:** `Meirchat v2.5` | **User Language:** Always reply concisely in **Turkish**.

---

## 1. Project Overview & Live Deployment

**Railway migration** — For Railway, deploy `main` using `railway.toml` and `Dockerfile.railway`.
Attach a volume at `/data`, set `MEIRCHAT_PASSWORD` as a service variable and verify
`/__local_health` returns `ok` and `auth_enabled` before publishing the URL.
The app uses the Railway volume as its data directory and ignores repository seeds there.
Keep cloud sync credentials unset on a parallel instance to prevent competing writes.
Set the Colab notebook's `MEIRCHAT_URL` to the verified HTTPS origin without a path.
Render remains a separate deployment. Do not assume a push reached either host without checking.

**Meirchat** is a Turkish-first, uncensored, self-hosted & cloud-deployed AI roleplay platform wrapping the SpicyChat SPA frontend (`spicychat.ai/`) with a zero-dependency Python stdlib backend (`server.py`), 7 integrated LLM/Vision providers (including Google Colab KoboldCpp + Gemma 4), a 13-axis Dynamic Psychology & Libido engine, an interactive in-story **iPhone 16 Pro OS**, real-time two-way Rulebook HUD sync, interactive Lorebook Relationship/Kinship Map (`lore_links.py`), and GitHub CloudSync. (The former `/studio` UI/route was removed in `213ae5a` and now returns `404`; `studio.py` remains only for legacy `conv["studio"]` conversation compatibility.)

- **GitHub Repo:** `meir9/meirchat` (private, `main` branch → **Railway primary deploy** & separate Render service)
- **Live Railway URL:** `https://meirchat-production.up.railway.app/tr` (`railway.toml` + `Dockerfile.railway`, health: `/__local_health`)
- **Live Render URL (separate):** `https://meirchat-hsbp.onrender.com/tr` (`render.yaml`, start: `python -u server.py`, health: `/__local_health`)
- **Local URL:** `http://127.0.0.1:8090/tr` (`py -u server.py 8090` on Windows / `python3 -u server.py 8090` on Linux)
- **Persistent Cloud Data Branch:** `meirchat-data` (managed automatically by `cloud_sync.py` — **NEVER delete, overwrite, merge, or force-push**)
- **Google Colab Notebook:** `Meirchat_Colab_LLM.ipynb` (v5.1, 16 clean models, KoboldCpp v1.127.1 + cloudflared 2026.12.2 + Google Drive model cache)

---

## 2. Non-Negotiable Rules (NEVER Break These)
1. **NEVER modify any file inside `spicychat.ai/` on disk.** All UI/runtime customizations belong strictly in `meirchat/*.js`, `meirchat/*.css`, or `RUNTIME_SHIM` inside `server.py`.
2. **NEVER call `.remove()` on React-managed DOM nodes.** Hide SpicyChat elements ONLY via CSS `display: none !important` (or `el.style.setProperty("display", "none", "important")` in JS fallbacks) so React reconciliation never throws `NotFoundError`.
3. **Keep `RUNTIME_SHIM` in `server.py` pure ASCII** (`rb"""..."""`). Put UTF-8 / Turkish copy inside `meirchat/*.js` or `.css`.
4. **ZERO SECRETS in code, docs, commits, or `local_data.json`:**
   - Never hardcode, print, or commit any API key, token, or password (`gsk_`, `sk-or-v1-`, `nvapi-`, `ghp_`, `github_pat_`, `AIza`, `hf_`, `inferway_live_`).
   - On Railway (**Variables**) and Render (**Environment Variables**), secrets live strictly in platform environment settings (`MEIRCHAT_PASSWORD`, `AIHORDE_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `NVIDIA_API_KEY`, `ONEAI_API_KEY`, `MEIRCHAT_SYNC_GITHUB_TOKEN`, `MEIRCHAT_SYNC_GITHUB_REPO`).
   - NEVER commit personal `local_data.json` changes containing real user chats or API keys.
5. **ALWAYS bump `?v=` cache-bust query params in `server.py`** (and keep this doc & `MEIRCHAT_CHATGPT_TALIMAT.md` synced) whenever editing any `meirchat/*.js` or `meirchat/*.css` file so desktop & iPhone Safari load fresh assets immediately:
   - Current versions: `lmstudio-ui.css?v=45`, `lmstudio-ui.js?v=49`, `meirchat-v2-phone.css?v=28`, `meirchat-v2-phone.js?v=36`.
6. **Zero external pip dependencies & no frontend bundler:** Keep Python stdlib-only and frontend vanilla JS/CSS.
7. **Full End-to-End Delivery & Live Deployment Workflow (ChatGPT / Codex):**
   - You own the full lifecycle: design, implement, add/update tests, run `python3 verify_all.py` (must pass 100% with 0 secrets), and deploy live.
   - Pushing or merging to `main` on `meir9/meirchat` targets the primary **Railway** deployment (`https://meirchat-production.up.railway.app/tr`); Render (`https://meirchat-hsbp.onrender.com/tr`) remains a separate deployment. Always verify `/__local_health` (`ok` and `auth_enabled`) on the target host — do not assume a push reached either host without checking.
   - If your Codex environment only opens PRs and cannot directly push/merge `main`, open a clean conflict-free PR against `main` AND give the user the exact 1-click GitHub **"Merge pull request"** link so the target host (Railway / Render) can deploy after merge. If you DO have `main` push/merge access and the user asked to deploy/apply, merge to `main` directly after `python3 verify_all.py` passes 100%.
   - **NEVER touch branch `meirchat-data`**.
   - Never truncate code with placeholders (`// ... rest unchanged ...`); always deliver complete, runnable edits + unit tests.

---

## 3. Architecture & Core Invariants (v2.5)

### Backend Modules (25 Python Stdlib Modules)
- **`server.py`**:
  - Serves SPA, `meirchat/` assets, user `uploads/`, self-unregistering `/sw.js`, `/manifest.json`, and injects `RUNTIME_SHIM`.
  - Emulates SpicyChat `/__local_api/...` endpoints + exposes `/__local_lms/*` (including `/__local_lms/backup/*` chat transfer), `/__local_phone/*`, `/__local_health`, `/lorebooks/:id/social-links`, and all 7 provider endpoints (`/__local_horde/*`, `/__local_groq/*`, `/__local_openrouter/*`, `/__local_nvidia/*`, `/__local_oneai/*`, `/__local_colab/*`, `/__local_custom_local/*`). Former `/studio`, `/studio/`, and `/__local_studio` routes return HTTP `404` (removed in `213ae5a`).
  - Serializes short state/ledger mutations under `STORE_LOCK` (including `/__local_lms/v2/psych/`, `/__local_lms/v2/world/`, bank/store/uber/hotsecret/dating/air actions); never holds `STORE_LOCK` during LLM generation or network calls.
- **`lmstudio_bridge.py` & `generation_params.py`**:
  - Unified 7-provider orchestrator (`LMStudioBridge`) + outgoing sampling telemetry (`generation_params.py`) + Director policy (`Doğal RP` preset, live speech/narration split bar, observable `_director_check`).
  - **Speaker Name Prefix Rule (`İsim: "..."`):** Every spoken line is instructed to start with `İsim: "..."` in system prompt, Turkish recency lock, and Director rewrites; multi-character / 2+ NPC scenes enforce `"konuşmacı adı"` in `_director_check`; `_normalize_spicychat_formatting` cleans `Name : "..."`, `Name — "..."`, `**Name:** "..."`, `Name: *"..."*`.
  - **Never HTTP 500 on presentation warnings:** `_director_check` handles smart quotes, bold `**...**`, `***...***`, `Name: *...*`, and `"..."` with inner `*emphasis*`; `ironclad` keeps the best safe draft and logs violations instead of crashing chat.
  - **Pure Turkish Recency Lock (`[IMMEDIATE REACTION LOCK — BU TUR KİLİDİ]`):** Lean context sits ABOVE the user's live turn; pure native Istanbul Turkish lock sits IMMEDIATELY AFTER the user's message (no English-Turkish code-switching at Gemma 4's SWA generation head).
  - **13-axis Psychology + Libido & Daily Decisions:** Injected into `normal`, `regenerate`, `continue`, SMS, and phone calls (legacy `conv["studio"]` compatibility remains in `server.py`).
  - **High-Impact Event Reactivity & Anti-Loop:** `_detect_high_impact_user_event` (police/155/112, weapons, violence, escape, evidence) + `_did_reply_ignore_critical_event` + phrase blacklist + universal anti-repetition guard.
  - **Strict Player Location (`story_location.py`):** Player location changes ONLY on explicit player action (or manual edit / completed Uber ride), resolved before Lorebook matching and committed from the same turn.
  - **Director Mode (`/cmd`) & Scene Transitions (`***...***`)** + **100% Uncensored +18** + **Realism Engine V1.0** + **Active Persona & Kinship Lock**.
- **`colab_bridge.py`**:
  - Google Colab / KoboldCpp OpenAI-compatible bridge tuned specifically for **Gemma 4 Heretic** models (`26B-A4B MoE` / `12B`).
  - **CRITICAL TURKISH-MORPHOLOGY-SAFE GEMMA 4 INVARIANTS (NEVER REGRESS):**
    - `top_k`: NEVER leave unbounded (`0`) on Gemma 4's 262k vocab — enforce `top_k=64` whenever `top_k <= 0` or `None` (and `max(tk, 50)` for positive explicit values).
    - `temperature`: softly capped at `<= 0.84` on Gemma; `top_p=0.88–0.92`; `min_p=0.10`.
    - `dry_allowed_length=5` (protects 3–4 subword Turkish agglutinative words & speaker names), `dry_multiplier=0.30` normal / up to `0.75` on retry, `dry_penalty_last_n=1024`, `dry_sequence_breakers=["\n", ":", "\"", "*", ".", ",", "!", "?", "—", "…"]`.
    - `repeat_penalty=1.01–1.04`, `rep_pen_range=512`, and **ZERO `presence_penalty` or `frequency_penalty` stacked on top of DRY**.
- **`meirchat_v2_engine.py`**:
  - **`CharacterPsychEngine` (13 Axes + Libido):** `trust`, `love`, `attraction`, `libido`, `loyalty`, `jealousy`, `anger`, `hurt`, `longing`, `courage`, `shyness`, `stress`, `fatigue` + `daily_choices` preview + canonical name resolution (`Valeria` ↔ `Valeria Akdova`).
  - **`MemoryV2Engine`** (branch/swipe/delete-aware + epistemic isolation), **`SemanticLorebookEngine`**, **`WorldStateEngine`**, **`RulebookV2Engine`**, **`ReplyQualityAuditor`**, **`CloudSyncMerger`**.
- **`lore_links.py`**:
  - Bidirectional Lorebook relationship & kinship graph (family, social, custom roles, strangers) with optimistic concurrency (`409`), entry-delete cleanup, clone & transfer support, and strict epistemic isolation (shared ties never leak secrets or falsely add absent NPCs to the scene).
- **Phone OS & Virtual Apps:**
  - **`phone_os.py`**: iPhone 16 Pro OS core — `📞 Telefon` (written calls only, NO voice/TTS), `💬 Mesajlar (SMS)`, `🏦 MeirBank` (multi-account Rulebook sync, virman, transfers, Undo), `Veste / Mira / Filem / Volt / Luma` stores (`store_products.json`) & Inventory, `🌐 Safari` (`Hikâye Ağı` + SSRF-hardened `Gerçek Web`).
  - **`phone_credit.py`**: MeirBank credit cards (limit, due date, card checkout across MeirAir/HotSecret/Uber/stores, automatic settlement on story dates).
  - **`dating.py`**: Tinder — 197 countries, 59,100 profiles (ages 18–80), 516 individual WebP AI portraits (`meirchat/dating-v2/0.webp`–`515.webp`), tap-to-zoom lightbox, undo, in-app inbox, private memory pinning.
  - **`onlyfans.py`**: Creator profile, posts, subscriber reactions, deletable content.
  - **`uber.py`**: Uber Eats (`eats_menus.json`) & Uber Ride (updates story location on completion, card/bank checkout).
  - **`hotsecret.py`**: 18+ boutique (`hotsecret_products.json`, 1,265 categorized products, discreet checkout, wearable lingerie outfit sync).
  - **`rota.py` (`rota_data/`)**: Real estate & vehicles across 246 regions, 158,101 cities, 9,732 cars.
  - **`meirair.py` (`airports.csv`)**: 4,058 airports, flight quotes/bookings, story-clock notifications, card/bank checkout.
- **`world.py` & `studio.py` (legacy compatibility):** `world.py` handles world/scene simulation. The `/studio` UI and routes (`/studio`, `/studio/`, `/__local_studio`) were removed in `213ae5a` and return `404`; `studio.py` remains solely in the repo to keep existing `conv["studio"]` legacy conversations readable, branchable, and export/import-compatible via `server.py` and `chat_transfer.py` (covered by `verify_all.py` and `tests/verify_studio_removed.py`).
- **`chat_transfer.py`**: Single-chat `.meirchat.json` export/import preserving phone, psych, world, lorebook links, and rulebook state.
- **`cloud_sync.py`**: Automated 0-secret backup/restore to `meirchat-data` branch.
- **Provider Bridges:** `aihorde_bridge.py`, `groq_bridge.py`, `openrouter_bridge.py`, `nvidia_bridge.py`, `oneai_bridge.py`, `colab_bridge.py`, `custom_openai_bridge.py`.

### Frontend Assets (`meirchat/`)
- **`meirchat/lmstudio-ui.js` & `lmstudio-ui.css`**: Settings drawer (7 providers, Director & RP controls, live split bar, Lorebook interactive relationship map, rules, memories, cloud/backup, floating real-error banner).
- **`meirchat/meirchat-v2-phone.js` & `meirchat-v2-phone.css`**: iPhone 16 Pro 2-page Home Screen drawer, 2-way Redux ↔ iPhone Rulebook HUD sync, 13 draggable Psychology & Libido sliders with live daily-behavior preview, per-reply Lorebook coverage report (`Tam metin / Özet / Yalnızca ad / Aktarılmadı`), and all virtual apps.

---

## 4. Verification Before Merging / Pushing to `main`
Run the cross-platform all-in-one verification script from the repo root (works on Windows `py` and Linux `python3`):

```bash
python3 verify_all.py   # Linux / macOS / ChatGPT Codex
py verify_all.py        # Windows PowerShell
```

`verify_all.py` automatically verifies:
1. `py_compile` across all **25 Python modules**
2. `node --check` on `meirchat/lmstudio-ui.js` and `meirchat/meirchat-v2-phone.js`
3. Strict **0-secret scan** across all tracked source & config files
4. All **7 test suites** in `tests/`:
   - `tests/verify_psych_13axis_sync.py`
   - `tests/verify_anti_loop_and_events.py`
   - `tests/verify_phone_os.py`
   - `tests/verify_chat_transfer.py`
   - `tests/verify_studio_removed.py`
   - `tests/verify_deepseek_colab.py`
   - `tests/verify_transfer_ui.cjs`
