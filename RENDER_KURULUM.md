# Meirchat — Render (Ücretsiz Plan / Ayrı Dağıtım) Kurulum Rehberi

> **Not (Birincil Canlı Ortam):** Meirchat'in **birincil** canlı dağıtımı **Railway** üzerindedir (`railway.toml` + `Dockerfile.railway`, `/data` kalıcı disk, `https://meirchat-production.up.railway.app/tr`). **Render** (`render.yaml`, `https://meirchat-hsbp.onrender.com/tr`) **ayrı bir dağıtımdır**.
> İki sunucunun aynı `meirchat-data` dalına eşzamanlı yazmasını önlemek için paralel kurulumda `MEIRCHAT_SYNC_GITHUB_TOKEN` ve `MEIRCHAT_SYNC_GITHUB_REPO` değişkenlerini yalnızca tek bir aktif dağıtımda tanımlayın. Herhangi bir push'un sunucuya ulaştığını varsaymadan önce `/__local_health` (`ok` ve `auth_enabled`) yanıtını kontrol edin.

Bu rehber **PC kapalıyken**, **iPhone Safari** üzerinden hem **Wi-Fi** hem **Mobil Veri (4G/5G)** ile ayrı bir Render kurulumu çalıştırmak içindir.

## Özellikler
- **Şifre Koruması (`MEIRCHAT_PASSWORD`):** Yalnızca sizin belirlediğiniz şifre ile giriş yapılır (30 gün hatırlar).
- **Otomatik Kalıcı Bulut Yedekleme:** Render ücretsiz planı uyuduğunda/yeniden başladığında sohbetlerinizin, hafızalarınızın ve görsellerinizin kaybolmaması için verileriniz aynı gizli GitHub reponuzun `meirchat-data` dalına otomatik yedeklenir ve açılışta otomatik geri yüklenir.
- **Sıfır API Anahtarı Sızıntısı:** API anahtarları GitHub'a asla yazılmaz; yalnızca Render'ın şifreli **Environment Variables** alanında saklanır.

## Kurulum Adımları
1. GitHub'da **Private (Gizli)** bir repo açın (ör. `meirchat`) veya mevcut `meir9/meirchat` reposunun **`main`** dalını kullanın.
2. *(Not: Bu repoda ayrı bir `render-deploy/` klasörü yoktur; `render.yaml`, `requirements.txt` ve `server.py` doğrudan repo kök dizinindedir.)*
3. [render.com](https://render.com) → **New +** → **Blueprint** (veya **Web Service**) → Gizli GitHub reponuzu seçin (`render.yaml` ayarları otomatik tanır, **Free** plan ve `python -u server.py` başlangıç komutu seçili gelir; sağlık kontrolü: `/__local_health`).
4. Render'da **Environment** sekmesine şu değişkenleri ekleyin:
   - `MEIRCHAT_PASSWORD` → iPhone'dan girişte sorulacak şifreniz
   - `AIHORDE_API_KEY` → AI Horde anahtarınız
   - `GROQ_API_KEY` → Console Groq anahtarınız
   - `OPENROUTER_API_KEY` → OpenRouter anahtarınız
   - `NVIDIA_API_KEY` → NVIDIA NIM anahtarınız (`nvapi-...`)
   - `ONEAI_API_KEY` → *(İsteğe bağlı)* One AI API Key anahtarınız (ücretsiz erişim `HTTP 403` döner; ücretli Verified Go gerektirir)
   - `COLAB_LLM_URL` → *(İsteğe bağlı)* Sabit Colab / Cloudflare Tünel adresiniz (`https://...`)
   - `COLAB_LLM_API_KEY` → *(İsteğe bağlı)* Özel sunucu şifreniz varsa
   - `MEIRCHAT_SYNC_GITHUB_REPO` → *(Yalnızca tek aktif sunucuda)* `kullaniciadiniz/meirchat`
   - `MEIRCHAT_SYNC_GITHUB_TOKEN` → *(Yalnızca tek aktif sunucuda)* GitHub Fine-Grained Token (yalnızca bu repoda `Contents: Read and write` yetkili)
   - *(Not: `render.yaml` içinde `MEIRCHAT_SYNC_BRANCH` varsayılan olarak `meirchat-data` ayarlıdır.)*
5. **Deploy** tamamlanınca önce `https://<render-adresiniz>/__local_health` çıktısında `ok: true` ve `auth_enabled: true` olduğunu doğrulayın. Ardından `https://<render-adresiniz>/tr` adresini iPhone Safari'de açın *(not: `/studio` rotası `213ae5a` ile kaldırılmıştır, `404` döner)*, şifrenizle giriş yapın ve **Paylaş → Ana Ekrana Ekle** ile ana ekrana kısayol ekleyin!
6. Google Colab (`Meirchat_Colab_LLM.ipynb`) kullanıyorsanız `MEIRCHAT_URL` alanına doğrulanan HTTPS kök adresini sonuna yol (`/tr`) eklemeden yazın.
