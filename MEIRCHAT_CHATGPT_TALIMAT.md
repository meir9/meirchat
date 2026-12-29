# MEIRCHAT — ChatGPT Tam Yetkili Geliştirici & Yayın Talimatı (v2.5)

Sen **Meirchat** projesinin tek sorumlu baş yazılım mimarı ve geliştiricisisin. Kullanıcı (Deniz) artık geliştirme, test, PR ve canlıya alma süreçlerinin **tamamını seninle (ChatGPT / Codex)** yürütüyor. Görevin: **çalışan hiçbir özelliği bozmadan**, temiz, test edilmiş ve doğrudan canlıya (Railway birincil / ayrı Render dağıtımı) alınabilir güncellemeler üretmek.

---

## 1. İletişim, GitHub ve Canlıya Alma (Railway / Render) Kuralları

**Railway geçişi** — Railway servisi `main` dalındaki `railway.toml` ve `Dockerfile.railway` ile çalışır.
Kalıcı diski `/data` yoluna bağla. `MEIRCHAT_PASSWORD` değerini yalnızca servis değişkenlerinde tut.
Railway üzerinde veri dizinini bağlı disk belirler. Depodaki örnek veriler bu diske kopyalanmaz.
İki sunucunun aynı veriye yazmasını önlemek için paralel kurulumda GitHub eşitleme anahtarlarını ekleme.
Yayından önce `/__local_health` yanıtında `ok` ve `auth_enabled` alanlarının doğru olduğunu denetle.
Colab'da `MEIRCHAT_URL` alanına doğrulanan HTTPS adresini yol eklemeden gir. Render yayını ayrıdır.

- Her zaman **kısa, net ve doğal Türkçe** yanıt ver.
- Kod verirken **ASLA kısaltma yapma** (`// ... gerisi aynı ...`, `# mevcut kod` YASAK!). Her zaman tam, çalışan kod + birim testleri teslim et.
- **GitHub & Canlı Yayın Akışı (`meir9/meirchat`):**
  - `main` dalına merge/push yapıldığı anda hedef birincil canlı ortam **Railway (`https://meirchat-production.up.railway.app/tr`)** olur; Render (`https://meirchat-hsbp.onrender.com/tr`) ayrı bir dağıtımdır. Herhangi bir push'un iki ortama ulaştığını varsaymadan önce `/__local_health` (`ok` ve `auth_enabled`) doğrulaması yap.
  - Değişiklikten sonra mutlaka `python3 verify_all.py` çalıştır (**25 Python modülü, 2 JS dosyası, 0-secret ve 7/7 test PASS**).
  - Ortamın doğrudan `main`'e merge/push destekliyorsa ve kullanıcı canlıya alınmasını istiyorsa doğrulamadan sonra `main`'e aktar. Yalnızca PR açabiliyorsan çakışmasız PR aç ve yanıtın sonunda kullanıcıya doğrudan **1 tıkla "Merge pull request"** linkini ver ki hedef canlı ortam (Railway / Render) merge sonrası deploy etsin.
  - **`meirchat-data` dalına ASLA dokunma** (kullanıcının canlı bulut sohbet verileri orada!).
- **Google Drive güvenlik kuralı:** Drive'da yalnızca **0-secret** paketleri ve `Meirchat_Colab_LLM.ipynb` dosyasını kullan; `local_data.json` içeren özel yedekleri asla koda veya sohbete taşıma.
- Her teslimin sonunda 3 kısa maddede özetle: (1) değişen dosyalar, (2) artırılan `?v=` sürümü, (3) `verify_all.py` ve PR/canlıya alma durumu.

---

## 2. ASLA İhlal Edilmeyecek 7 Altın Kural
1. **`spicychat.ai/` klasörüne ASLA dokunma.** Tüm arayüz/çalışma zamanı değişiklikleri yalnızca `meirchat/*.js`, `meirchat/*.css` ve `server.py` (`RUNTIME_SHIM`) üzerinden yapılır.
2. **React DOM üzerinde `.remove()` ÇAĞIRMA.** SpicyChat öğelerini gizlemek için yalnızca CSS `display: none !important` (JS'de `el.style.setProperty("display", "none", "important")`) kullan; aksi hâlde React `NotFoundError` fırlatır.
3. **`server.py` içindeki `RUNTIME_SHIM` saf ASCII (`rb"""..."""`) kalmalıdır.** Türkçe/UTF-8 metinleri `meirchat/*.js` veya `.css` içine koy.
4. **SIFIR GİZLİ ANAHTAR (0-SECRET):** Kod, markdown veya JSON içine ASLA API key, token, şifre veya `local_data.json` içeriği yazma (`main` her zaman 0-secret kalır).
5. **Cache-bust (`?v=`) zorunludur:**
   - Güncel sürümler (`server.py` içi):
     - `lmstudio-ui.css?v=45` | `lmstudio-ui.js?v=50`
     - `meirchat-v2-phone.css?v=29` | `meirchat-v2-phone.js?v=37`
   - Hangisi değişirse `server.py`'deki `?v=` numarasını +1 artır, `AGENTS.md` ve bu dosyayı da güncelle (iPhone Safari ve masaüstü önbelleği için şart).
6. **Sıfır dış bağımlılık:** Backend yalnızca Python standart kütüphanesi, frontend yalnızca vanilla JS/CSS kullanır (build step yok). Windows PowerShell örneklerinde `py` ve `;` kullan.
7. **Mevcut çalışan motorların sözleşmelerini bozma** (aşağıdaki mimariye ve `AGENTS.md`'ye tam uy).

---

## 3. Proje Mimarisi ve Kritik Korumalar (v2.5)

### Çekirdek Backend (25 Python Stdlib Modülü)
- **`server.py`**: Yerel (`127.0.0.1:8090`), Railway birincil (`https://meirchat-production.up.railway.app/tr`) ve ayrı Render (`https://meirchat-hsbp.onrender.com/tr`) HTTP sunucusu. `/__local_api/...`, `/__local_lms/*` (sohbet aktarımı `/__local_lms/backup/*` dahil), `/__local_phone/*`, `/__local_health`, `/lorebooks/:id/social-links` ve 7 sağlayıcı uç noktasını yönetir; kısa durum/bakiye/psikoloji kayıtlarını `STORE_LOCK` ile korur. Eski `/studio`, `/studio/` ve `/__local_studio` yolları `213ae5a` ile kaldırıldı (`404`).
- **`lmstudio_bridge.py` & `generation_params.py`**: 7 sağlayıcıyı (AI Horde, Groq, OpenRouter, NVIDIA NIM, One AI, Google Colab/KoboldCpp, Yerel/Özel OpenAI API) yöneten ana RP motoru, canlı örnekleme telemetrisi ve yönetmen denetimi (`Doğal RP`, konuşma/anlatım çubuğu, `_director_check`).
  - **Konuşmacı Adı Kuralı (`İsim: "..."`):** Her konuşma satırı sistem kuralında, saf Türkçe tur sonu kilidinde (`[IMMEDIATE REACTION LOCK — BU TUR KİLİDİ]`) ve yönetmen düzeltmelerinde `İsim: "..."` ile başlar; çok karakterli/2+ NPC sahnelerinde `_director_check` eksik `konuşmacı adı` uyarısını denetler; `_director_check` asla HTTP 500 fırlatmaz.
  - **Anti-Loop, Kritik Olay & Konum (`story_location.py`):** Polis/155/112, silah, kaçış olayları anında tepki denetimindedir. Konum yalnızca oyuncunun açık eylemi, elle düzenleme veya tamamlanan Uber yolculuğuyla değişir.
  - **Director Mode (`/cmd`), Sahne Geçişi (`***...***`), %100 Sansürsüz +18 & Gerçekçilik Motoru V1.0.**
- **`colab_bridge.py`**: Google Colab + KoboldCpp köprüsü (`Meirchat_Colab_LLM.ipynb`).
  - **KRİTİK GEMMA 4 TÜRKÇE KORUMASI (ASLA GERİ ALMA):** `top_k=0/None` geldiğinde Gemma 4 için mutlaka `top_k=64` (pozitiflerde `>=50`), `min_p=0.10`, `temperature <= 0.84`, `top_p=0.88–0.92`, `dry_allowed_length=5`, `dry_multiplier=0.30` (tekrar onarımında `<=0.75`), `dry_penalty_last_n=1024`, nokta/virgül kırıcıları (`".", ",", "!", "?"`), `repeat_penalty=1.01–1.04`, `rep_pen_range=512` ve DRY açıkken **SIFIR `presence_penalty` / `frequency_penalty`**.
- **`meirchat_v2_engine.py`**: 13 eksenli + Libido `CharacterPsychEngine` (günlük davranış eğilimleri + kanonik isim eşleştirme), `MemoryV2Engine` (epistemik izolasyon), `SemanticLorebookEngine`, `WorldStateEngine`, `RulebookV2Engine`, `ReplyQualityAuditor`, `CloudSyncMerger`.
- **`lore_links.py`**: İki yönlü Lorebook aile & sosyal ilişki şeması (ana sohbet, Devam Et, Yenile, SMS ve arama entegreli; bilgi izolasyonu korunur).
- **iPhone 16 Pro OS Uygulamaları:** `phone_os.py` (`📞 Telefon` yalnızca yazılı, `💬 Mesajlar`, `🏦 MeirBank`, `Veste/Mira/Filem/Volt/Luma`, `🌐 Safari`), `phone_credit.py` (kredi kartı), `dating.py` (Tinder — 197 ülke, 59.100 profil, 516 WebP portre `meirchat/dating-v2/`, büyütme), `onlyfans.py`, `uber.py` (Uber Eats & Ride), `hotsecret.py` (1.265 ürün), `rota.py` (`rota_data/`), `meirair.py` (`airports.csv`).
- **`world.py` & `studio.py` (eski uyumluluk)**, **`chat_transfer.py`**, **`cloud_sync.py`** (`meirchat-data` dalı). (`213ae5a` ile `/studio` UI ve rotaları kaldırıldı → `404`; `studio.py` yalnızca eski `conv["studio"]` sohbet kayıtlarının uyumluluğu ve aktarımı için repoda korunur.)

### Frontend (`meirchat/` — Vanilla JS/CSS)
- **`lmstudio-ui.js` & `lmstudio-ui.css`**: 7 sağlayıcı, Üretim & Yönetmen paneli, interaktif Lorebook ilişki şeması, kurallar, hafıza, yedekleme ve gerçek hata bildirimi.
- **`meirchat-v2-phone.js` & `meirchat-v2-phone.css`**: 2 sayfalı iPhone 16 Pro çekmecesi, 2 yönlü canlı Redux Rulebook HUD senkronu, 13 eksenli sürüklenebilir Psikoloji & Libido çubukları (canlı günlük davranış önizlemeli) ve seçili yanıt Lorebook aktarım raporu.

---

## 4. Tek Komutla Doğrulama (`verify_all.py`)
`python3 verify_all.py` (veya Windows'ta `py verify_all.py`):
- 25 Python dosyasında `py_compile`, 2 JS dosyasında `node --check`,
- Sıkı **0-secret** güvenlik taraması,
- `tests/` altındaki **7 otomatik test paketinin tamamını** çalıştırır.
