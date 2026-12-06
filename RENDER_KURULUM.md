# Meirchat — Render (Ücretsiz Plan) Kurulum Rehberi

Bu paket **PC kapalıyken**, **iPhone Safari** üzerinden hem **Wi-Fi** hem **Mobil Veri (4G/5G)** ile 7/24 kullanmanız için hazırlanmıştır.

## Özellikler
- **Şifre Koruması (`MEIRCHAT_PASSWORD`):** Yalnızca sizin belirlediğiniz şifre ile giriş yapılır (30 gün hatırlar).
- **Otomatik Kalıcı Bulut Yedekleme:** Render ücretsiz planı uyuduğunda/yeniden başladığında sohbetlerinizin, hafızalarınızın ve görsellerinizin kaybolmaması için verileriniz aynı gizli GitHub reponuzun `meirchat-data` dalına otomatik yedeklenir ve açılışta otomatik geri yüklenir.
- **Sıfır API Anahtarı Sızıntısı:** API anahtarları GitHub'a asla yazılmaz; yalnızca Render'ın şifreli **Environment Variables** alanında saklanır.

## Kurulum Adımları
1. GitHub'da **Private (Gizli)** bir repo açın (ör. `meirchat`).
2. `render-deploy/` klasörünün içindeki tüm dosyaları bu gizli repoya yükleyin (Git ile veya GitHub web arayüzünden).
3. [render.com](https://render.com) → **New +** → **Blueprint** (veya **Web Service**) → Gizli GitHub reponuzu seçin (`render.yaml` ayarları otomatik tanır, **Free** plan seçili gelir).
4. Render'da **Environment** sekmesine şu değişkenleri ekleyin:
   - `MEIRCHAT_PASSWORD` → iPhone'dan girişte sorulacak şifreniz
   - `AIHORDE_API_KEY` → AI Horde anahtarınız
   - `GROQ_API_KEY` → Console Groq anahtarınız
   - `OPENROUTER_API_KEY` → OpenRouter anahtarınız
   - `NVIDIA_API_KEY` → NVIDIA NIM anahtarınız (`nvapi-...`)
   - `ONEAI_API_KEY` → One AI API Key anahtarınız (`sk-...`)
   - `INFERWAY_API_KEY` → Inferway API anahtarınız (`inferway_live_...`)
   - `NEARAI_API_KEY` → NEAR AI Cloud API anahtarınız (`sk-...`)
   - `UNCENSOREDLLM_API_KEY` → Uncensored LLM API anahtarınız (`sk-...`)
   - `MEIRCHAT_SYNC_GITHUB_REPO` → `kullaniciadiniz/meirchat`
   - `MEIRCHAT_SYNC_GITHUB_TOKEN` → GitHub Fine-Grained Token (yalnızca bu repoda `Contents: Read and write` yetkili)
5. **Deploy** tamamlanınca Render'ın verdiği `https://meirchat-xxxx.onrender.com` adresini iPhone Safari'de açın, şifrenizle giriş yapın ve **Paylaş → Ana Ekrana Ekle** ile ana ekrana kısayol ekleyin!
