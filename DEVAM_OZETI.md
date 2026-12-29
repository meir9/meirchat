# Meirchat — Bulut Remote Agent Devam Özeti (`DEVAM_OZETI.md`)

> Son güncelleme: 2026-12-29 · Taban commit: `096a2a2` (`origin/main`)  
> **Güvenlik:** Bu dosya **0-secret** kuralına uygundur. Hiçbir API anahtarı, şifre veya kişisel sohbet içeriği içermez.

## 1. Hızlı Proje Bağlamı
- **Repo:** `https://github.com/meir9/meirchat` (dal: `main` — birincil canlı ortam **Railway**, Render ayrı bir dağıtımdır; push sonrası `/__local_health` kontrol edilmeden ulaştığı varsayılmaz)
- **Canlı Adresler:** Railway (birincil): `https://meirchat-production.up.railway.app/tr` · Render (ayrı): `https://meirchat-hsbp.onrender.com/tr` (sağlık: `/__local_health` → `ok`, `auth_enabled`)
- **Colab Defteri:** Repo dosyası **`Meirchat_Colab_LLM.ipynb`** (**v5.1**, 16 temiz model, `KoboldCpp v1.127.1`, `cloudflared 2026.12.2`) · Google Drive ID: `13pDNgN6h6IvXPIIwY4aSSWAV-sJNdmoW` (Drive'da eski dosya adıyla `Meirchat_Colab_DeepSeek.ipynb` olarak yer alabilir) · https://colab.research.google.com/drive/13pDNgN6h6IvXPIIwY4aSSWAV-sJNdmoW
- **Mimari:** Sıfır dış pip bağımlılığı (`server.py`, 25 Python modülü, stdlib-only), vanilla JS/CSS (`meirchat/`), bundler yok.
- **Güncel `?v=` Cache-Bust Sürümleri:**
  - `lmstudio-ui.css?v=45` | `lmstudio-ui.js?v=50`
  - `meirchat-v2-phone.css?v=29` | `meirchat-v2-phone.js?v=37`
- **Doğrulama Komutu:** `python3 verify_all.py` (Windows: `py verify_all.py`) — 7/7 test paketi + 0-secret taraması geçmelidir.
- **Detaylı Kurallar:** Önce `AGENTS.md` ve `MEIRCHAT_CHATGPT_TALIMAT.md` dosyalarını oku.

## 2. Son Tamamlanan & Canlıya Alınan İşler
- **`096a2a2`** — Bulut Remote Agent devir teslimi için 0-secret `DEVAM_OZETI.md` eklendi.
- **`bb4d463`** — Colab **v5.1**: Bozuk budanmış `Plato v1` MoE modelleri (Türkçede CJK/Korece/Japonca/Tayca bozulması yaptı) kaldırıldı (`18 → 16` temiz model). `lmstudio_bridge.py` içine `_NON_LATIN_LEAK_RE` eklendi.
- **`4fd176d`** — Colab **v5**: `KoboldCpp v1.127.1`, `cloudflared 2026.12.2`, `--nommap`, `Gemma 4 Turkish 26B-A4B Pruned (TR/EN)` ve Windows/Linux symlink temizliği (`15 → 18` model).
- **`b229400`** — Colab **v4**: katalog çöplerden arındırıldı (`39 → 15` seçkin model; sıfır `IQ4_XS`, sıfır eski Gemma 3/Llama-12B/CN/JP).
- **`06e92a7`** — `{{user}}` ilk ad taklit koruması (`Anya Petrova` → `Anya:` / `*Anya, ...*`, `stop_sequences[:4]` en başına ilk ad eklendi) ve `[IMMEDIATE REACTION LOCK]` içine canlı **`KONUM:`** kilidi.
- **`3d08ce5`** — Colab varsayılanı **`Gemma 4 12B Heretic QAT (6.26 GiB)`** + **`q8_0` KV cache** yapıldı; Gemma dışı KoboldCpp modellerinde normal turda `DRY = 0.0` ve `repeat_penalty <= 1.03`.
- **`795013d`** — `[IMMEDIATE REACTION LOCK]` içine canlı **`ZAMAN: HH:MM (gece/sabah/öğleden sonra/akşam)`** kilidi eklendi.
- **`b2adca8`** — Türkçe ekleri bozan sert tekrar cezaları yumuşatıldı (`OpenRouter <= 1.05`, `NVIDIA frequency_penalty <= 0.20`, `AI Horde 1.04`) ve `_TR_GARBLE_RE` (`delelelele`, `gururu**urum`, `Anya'nıninle`) eklendi.
- **`4f1718c`** — Ağır `[SAHNE DÜZENİ & BİÇİM:]` kuralları kullanıcı mesajının üstüne taşındı; kullanıcı mesajı sonrası kuyruk **`2.280 → 344` karaktere** indi (KV prefix cache %100 korundu).
- **`ad0bf47`** — Tüm 7 sağlayıcının canlı API modelleri yenilendi:
  - **OpenRouter:** `ernie-5.5` kaldırıldı; yedekler `nvidia/nemotron-3.5-super-vl:free`, `nvidia/nemotron-3.5-lightning:free`, `google/gemma-4-31b-it:free`, `google/gemma-4-26b-a4b-it:free`, `z-ai/glm-5.3:free`, `openrouter/free`.
  - **NVIDIA NIM:** `qwen/qwen4-35b-a3b` ve `thinkingmachines/inkling-2-mini` eklendi; `nvidia/nemotron-3.5-decision-8b` `guard` sınıfına alındı.
  - **AI Horde:** Varsayılan `koboldcpp/gemma-4-31B-it-heretic` ve canlı yedek listesi.
  - **One AI:** Ücretsiz API erişimi `HTTP 403` (Verified Go `$5/ay` istiyor) — hata mesajı net Türkçeye çevrildi.
  - **Cloud Sync:** `cloud_sync.py` içine `is_railway` ve `is_cloud` eklendi.
- **`a4efd5d` & `8f3ce58`** — `⚡ Turbo T4` profili `rp_strictness: "strict"` + `450` tok yapıldı; boş satırlı çoklu NPC paragraf düzeni (`\n\n`), meta-düşünce sızıntı engelleyici (`_META_LEAK_RE`) ve tek yanıt içi döngü tespiti (`_find_intra_reply_dupes`) eklendi.
- **`213ae5a`** — Meirchat Studio UI/route tamamen kaldırıldı (`/studio`, `/studio/`, `/__local_studio` → `404`), Token/Bağlam menüleri modernleştirildi. `studio.py` yalnızca eski `conv["studio"]` sohbet uyumluluğu için repoda tutulur.

## 3. Sağlayıcı Durum Özeti
| Sağlayıcı | Durum | Not |
|---|---|---|
| **Colab LLM (v5.1)** | Aktif / 16 model | Önerilen T4: **`Gemma 4 12B Heretic QAT (6.26 GiB)` + `q8_0`**. |
| **OpenRouter** | 200 OK | 15 ücretsiz sohbet modeli; yedek geçişi doğrulandı. |
| **NVIDIA NIM** | 200 OK | `qwen/qwen4-35b-a3b`, `nemotron-3.5-super-vl-120b-a12b` aktif. |
| **Console Groq** | 200 OK | `qwen/qwen3.8-27b` aktif. |
| **AI Horde** | 200 OK | Varsayılan `koboldcpp/gemma-4-31B-it-heretic`. |
| **One AI** | 403 Engelli | Ücretli Verified Go üyeliği gerektiriyor. |
| **Yerel/Özel API** | Hazır | LM Studio / Ollama / llama.cpp uyumlu. |

## 4. Kesin Değiştirilmemesi Gereken Kurallar
1. **0-SECRET:** Kök dizindeki `local_data.json` git'te takip edilir (repoda `render-deploy/` klasörü yoktur) — **ASLA** API anahtarı, token veya şifre yazma. Anahtarlar yalnızca Railway **Variables**, Render **Environment Variables** veya git dışı yerel ayarlarda tutulur.
2. **Branch yasağı:** `meirchat-data` dalına dokunma, merge etme, silme.
3. **DOM & ASCII:** React düğümlerinde `.remove()` çağırma; `server.py` içindeki `RUNTIME_SHIM` saf ASCII kalsın.
4. **Gemma 4 sampling sınırları:** `top_k=64`, `min_p=0.10`, `temperature<=0.84`, `top_p=0.88–0.92`, `dry_allowed_length=5`, `dry_multiplier=0.30..0.75`, `repeat_penalty=1.01..1.04` korunmalıdır.
5. **Cache-bust:** `meirchat/*.js` veya `.css` değişirse `server.py`, `AGENTS.md` ve `MEIRCHAT_CHATGPT_TALIMAT.md` içindeki `?v=` numarasını +1 artır (`tests/verify_chat_transfer.py` şu an `lmstudio-ui.js?v=` ve `lmstudio-ui.css?v=` sürümlerini de doğrular; `meirchat-v2-phone.*` henüz o testte asserted değildir).
6. **Bulunmayan/uyumsuz formatlar:** `.basalt` (STQ/Trellis) KoboldCpp'de açılmaz; `Plato` budanmış MoE modelleri Türkçede bozulduğu için yasaktır; `IQ4_XS` düşük quant Türkçeyi bozar.

## 5. Açık Takip Maddeleri (İsteğe Bağlı)
- Kullanıcı Railway → **Variables** kısmına `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `NVIDIA_API_KEY`, `AIHORDE_API_KEY` (ve yedekleme için `MEIRCHAT_SYNC_GITHUB_TOKEN`, `MEIRCHAT_SYNC_GITHUB_REPO`) ekleyebilir.
- Colab v5.1'de **`Gemma 4 12B Heretic QAT`** ve isteğe bağlı **`Gemma 4 Turkish 26B-A4B Pruned (TR/EN)`** canlı Türkçe kalitesinin gözlemlenmesi.
- Yeni bir sohbet/RP sorunu bildirildiğinde önce `verify_anti_loop_and_events.py` ile regresyon testi ekleyip `python3 verify_all.py` çalıştırarak `main`'e push et.

## 6. Yeni Bulut Remote Agent'a İlk Mesaj (Kopyala-Yapıştır)
> `DEVAM_OZETI.md` ve `AGENTS.md` dosyalarını oku, son durumumuzu kısaca özetle ve kaldığımız yerden devam edelim.
