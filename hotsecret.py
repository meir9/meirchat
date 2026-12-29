"""HotSecret — 18+ in-story adult boutique synced with MeirBank, Rulebook & private story context.

Contains 900+ distinct products across 9 core categories (100+ items each) + 'Yeni' showcase,
gender filters (Kadın / Erkek / Çift), realistic specifications/sizes, real market TRY pricing
(auto-scaled to story currency), discreet checkout, and wearable lingerie outfit sync.
"""
import copy
import hashlib
import json
import time
import uuid
from itertools import zip_longest
from pathlib import Path

import phone_os
import phone_credit
from meirchat_v2_engine import tr_ascii_fold

CATEGORIES = [
    "Seks Oyuncakları",
    "Vibratörler",
    "Erkek Mastürbatörleri",
    "Dildolar",
    "Anal Oyuncaklar",
    "Bağlama",
    "İç Çamaşırı",
    "Yağlayıcı",
    "Cinsel Sağlık",
]

GENDERS = ["Kadın", "Erkek", "Çift"]

# Each category defines rich real-world product lines (10+ lines × 10+ distinct spec/size variants = 100+ unique items/category).
_CATALOG_BLUEPRINTS = {
    "Seks Oyuncakları": {
        "emoji": "🔥",
        "lines": [
            ("Lovense", "Uygulama Kontrollü Çift Oyuncağı", "Çift", "Uygulama Kontrollü", 4690,
             "Bluetooth ve uzaktan internet kontrolüyle partnerin mesafeden titreşim şiddetini yönetebildiği medikal silikon çift oyuncağı.",
             [("Lush Mini", "7.5 cm · Ultra sessiz", 0.90), ("Lush 3", "9.5 cm · Uzun menzil anten", 1.05),
              ("Lush 4 Pro", "10 cm · Çift motorlu", 1.22), ("Ferri Klitoral", "8 cm · Manyetik iç çamaşırı klipsli", 0.95),
              ("Hush 2 Küçük", "9.6 cm · 2.5 cm çap", 0.98), ("Domi 2 Mini Wand", "23 cm · Yüksek tork", 1.15),
              ("Nora Rabbit", "21 cm · Dönen başlık", 1.28), ("Edge 2 Prostat", "11 cm · Ayarlanabilir açı", 1.18),
              ("Vulse Nabız", "9 cm · İtme + titreşim", 1.32), ("Dolce Çift", "11 cm · Çift bölge uyarım", 1.25)]),
            ("We-Vibe", "Giyilebilir Çift Vibratörü", "Çift", "Çift Oyuncakları", 5290,
             "Birliktelik sırasında her iki partneri aynı anda uyaran ergonomik C-formlu su geçirmez silikon oyuncak.",
             [("Sync O", "Standart esnek gövde", 1.00), ("Sync Go", "Kompakt seyahat boy", 0.86),
              ("Chorus", "Sıkma duyarlı kumandalı", 1.24), ("Match", "Klasik 10 modlu", 0.92),
              ("Pivot Halka", "Titreşimli çift halkası", 0.84), ("Melt", "Hava dalgalı çift uyarım", 1.12),
              ("Jive", "İç çamaşırı içi giyilebilir", 0.98), ("Moxie+", "Manyetik klipsli 10 mod", 1.04),
              ("Bond", "Ayarlanabilir uygulama halkası", 1.10), ("Nova 2", "Esnek çift temaslı", 1.18)]),
            ("LELO", "Lüks Masaj & Uyarım Serisi", "Kadın", "Lüks Koleksiyon", 6890,
             "İsveç tasarımı kadifemsi medikal silikon, 8–12 sessiz ritim programı ve USB manyetik şarjlı premium seri.",
             [("Sona 2", "Sonik dalga · 10 cm", 0.95), ("Sona 2 Cruise", "Basınca duyarlı Cruise Control", 1.15),
              ("Ora 3", "Dönen oral simülatör", 1.20), ("Sila", "Geniş ağızlı yumuşak sonik", 1.05),
              ("Enigma", "Çift sonik + G-noktası", 1.38), ("Gigi 2", "Düzleştirilmiş G-noktası ucu", 0.96),
              ("Mona 2", "Kavisli 20 cm gövde", 1.08), ("Hugo 2", "Çift motorlu prostat masajı", 1.26),
              ("Tor 3", "Uygulama kontrollü titreşimli halka", 0.88), ("Dot", "Noktasal hassas eliptik uç", 1.02)]),
            ("HotSecret Privé", "Klitoral Vakum & Hava Dalgalı", "Kadın", "Vakumlu Uyarıcılar", 1690,
             "Doğrudan temas etmeden ritmik hava basıncı dalgalarıyla yoğun klitoral uyarım sağlayan su geçirmez cihaz.",
             [("Mini Cep Boy", "9 cm · 7 seviye", 0.72), ("Klasik Rose", "11 cm · Gül tasarımlı", 0.85),
              ("Pro 11 Mod", "13 cm · Isıtmalı başlık", 1.08), ("Duo Çift Başlık", "16 cm · Vakum + G-noktası", 1.28),
              ("Lüks Altın Detay", "12 cm · 12 yoğunluk", 1.15), ("Suya Dayanıklı Banyo", "11.5 cm · IPX7", 0.94),
              ("Sessiz Fısıltı", "10.5 cm · <38 dB", 0.98), ("Kumandalı Vakum", "12 cm · 10 m kumanda", 1.18),
              ("Dil Simülasyonlu", "14 cm · 9 dil darbesi", 1.12), ("Şarjlı Seyahat Kılıflı", "9.5 cm · Gizli kapaklı", 0.88)]),
            ("Fun Factory", "Alman Silikon Ergonomik Seri", "Kadın", "Ergonomik Oyuncaklar", 3490,
             "Almanya üretimi hipoalerjenik medikal silikon, kilitlenebilir seyahat tuşu ve yüksek torklu motor.",
             [("Stronic Eins", "20 cm · İleri-geri darbeli", 1.25), ("Stronic Drei", "21 cm · Güçlü darbeli", 1.35),
              ("Bi Stronic Fusion", "21 cm · İtme + klitoral", 1.48), ("Tiger G5", "22 cm · Kavisli G-noktası", 1.05),
              ("Manta Erkek", "15 cm · Titreşimli stroker", 0.95), ("Vim Wand", "30 cm · Güçlü masaj başlığı", 1.28),
              ("Volta", "18 cm · Çift kanatlı uç", 1.00), ("Miss Bi", "19 cm · Esnek rabbit", 1.12),
              ("Big Boss G5", "24 cm · XL 4.5 cm çap", 1.22), ("Ocean", "17 cm · Dalgalı doku", 0.92)]),
            ("Svakom", "Akıllı Isıtmalı Oyuncak Serisi", "Kadın", "Isıtmalı Oyuncaklar", 3290,
             "38°C vücut ısısına ulaşan ısıtma fonksiyonlu, akıllı modlu ve yumuşak silikon kaplamalı modern oyuncaklar.",
             [("Siime Kamera", "20 cm · Akıllı tasarım", 1.22), ("Vicky Parmak", "10 cm · Parmak klitoral", 0.68),
              ("Elva Yumurta", "8 cm · Kumandalı titreşimli yumurta", 0.84), ("Cici Esnek", "18 cm · Bükülebilir boyun", 0.88),
              ("Iris", "19 cm · Isıtmalı G-noktası", 0.98), ("Pulse Lite", "11 cm · Hava dalgalı", 0.92),
              ("Vick Neo", "20 cm · Uygulama kontrollü", 1.16), ("Connexion Alex Neo", "22 cm · Otomatik itmeli", 1.42),
              ("Sam Neo", "24 cm · Emişli mastürbatör", 1.36), ("Phoenix Neo 2", "11 cm · Giyilebilir", 1.08)]),
            ("HotSecret Studio", "Prostat & Erkek Uyarıcı Seri", "Erkek", "Erkek Oyuncakları", 1890,
             "Erkek anatomisine göre kavisli, perine ve P-noktası uyarımını birleştiren silikon prostat masaj cihazları.",
             [("Başlangıç Mini", "9.5 cm × 2.6 cm · 7 mod", 0.76), ("Kavisli Klasik", "11 cm × 3.0 cm · 10 mod", 0.92),
              ("Çift Motorlu Perine", "12 cm × 3.2 cm · 12 mod", 1.14), ("Kumandalı Prostat", "11.5 cm · Kablosuz kumanda", 1.18),
              ("Isıtmalı Pro", "12 cm · 40°C ısıtmalı", 1.26), ("Dönen Başlıklı", "12.5 cm · 360° hareket", 1.32),
              ("İtme Hareketli", "13 cm · 5 itme hızı", 1.38), ("Uygulama Kontrollü", "11.5 cm · Bluetooth", 1.28),
              ("Silikon Halka Setli", "Prostat + penis halkası", 1.10), ("XL Derin Uyarım", "14 cm × 3.8 cm", 1.22)]),
            ("HotSecret Studio", "Titreşimli Penis Halkası & Çift Seti", "Erkek", "Penis Halkaları", 690,
             "Daha uzun süreli sertlik ve birliktelik sırasında partnerin klitoral uyarımını artıran esnek silikon halkalar.",
             [("Tekli Klasik", "Esnek silikon · 7 titreşim", 0.72), ("Çift Halkalı", "Penis + testis destekli", 0.88),
              ("Tavşan Kulaklı", "Geniş klitoral temaslı", 0.95), ("Şarjlı 10 Mod", "USB manyetik şarjlı", 1.35),
              ("Kumandalı Halka", "10 m uzaktan kumandalı", 1.55), ("3'lü Boy Seti", "32/36/40 mm çaplar", 0.85),
              ("Çift Motorlu Pro", "Ön + arka titreşim", 1.65), ("Tırtıklı Dokulu", "Ekstra kabartmalı yüzey", 0.92),
              ("Metal Ağırlıklı", "Paslanmaz çelik 45 mm", 1.40), ("Uygulama Kontrollü", "Bluetooth ritim senkron", 1.95)]),
            ("HotSecret Studio", "Göğüs & Meme Ucu Uyarıcı", "Kadın", "Ön Sevişme", 890,
             "Ön sevişmede hassasiyeti artıran vakumlu göğüs pompaları, titreşimli kıskaçlar ve emiş cihazları.",
             [("Vakum Çiftli S", "3.5 cm ağız · Manuel pompa", 0.78), ("Vakum Çiftli M", "4.8 cm ağız · Basınç göstergeli", 0.92),
              ("Vakum Çiftli L", "6.0 cm ağız · Geniş silindir", 1.02), ("Titreşimli Kıskaç", "Ayarlanabilir vidalı · 7 mod", 1.15),
              ("Otomatik Emişli", "Şarjlı 5 ritmik emiş", 1.48), ("Silikon Vantuzlu", "2'li şeffaf silikon", 0.65),
              ("Kumandalı Çift", "Kablosuz 10 titreşim modu", 1.58), ("Isıtmalı Masaj", "Ilık titreşimli göğüs masajı", 1.35),
              ("Zincirli Kıskaç", "Ayarlanabilir parlak zincirli", 0.84), ("Ön Sevişme Tüy & Titreşim", "Gıdıklayıcı + bullet set", 1.05)]),
            ("HotSecret Privé", "Fantezi Mobilya & Pozisyon Yastıkları", "Çift", "Pozisyon & Aksesuar", 2890,
             "Farklı açıları zahmetsizce yakalamayı sağlayan yüksek yoğunluklu sünger pozisyon rampaları ve kapı salıncakları.",
             [("Pozisyon Rampası S", "48×35×18 cm · Kadife kılıf", 0.78), ("Pozisyon Rampası L", "65×45×26 cm · Çıkarılabilir kılıf", 1.08),
              ("Çok Açılı Üçgen", "55×40×24 cm · Ergonomik", 0.96), ("Bağlama Halkalı Yastık", "4 D-halkalı kelepçe uyumlu", 1.24),
              ("Kapı Askı Salıncağı", "150 kg taşıma · Dolgulu", 1.18), ("Tavan Aşk Salıncağı", "180 kg çelik zincirli", 1.65),
              ("Şişme Pozisyon Koltuğu", "Kolay saklanır · Pompalı", 0.88), ("Deri Destek Silindiri", "50×20 cm · Suya dayanıklı", 0.82),
              ("Koltuk Altı Kemer Seti", "Bacak destekli fantezi askı", 1.12), ("Deluxe Çift Seti", "Rampa + silindir + göz bandı", 1.55)]),
        ],
    },
    "Vibratörler": {
        "emoji": "💜",
        "lines": [
            ("Womanizer", "Pleasure Air Hava Dalgalı Seri", "Kadın", "Hava Dalgalı", 4890,
             "Orijinal Pleasure Air teknolojisiyle 10–14 kademeli temassız klitoral uyarım sunan su geçirmez premium vibratör.",
             [("Starlet 3", "Mini boy · 6 seviye", 0.62), ("Liberty 2", "Seyahat kapaklı · 8 seviye", 0.84),
              ("Classic 2", "Klasik gövde · 10 seviye", 0.96), ("Premium 2", "Autopilot + Smart Silence · 14 seviye", 1.34),
              ("Duo 2", "Çift uyarım · Hava dalgası + G-noktası", 1.48), ("Next", "3D Pleasure Air · Ultra sessiz", 1.52),
              ("Enhance", "Afterglow + 12 seviye", 1.24), ("Marilyn Monroe", "Özel tasarım · 10 seviye", 1.12),
              ("Blend", "Esnek çift motorlu", 1.18), ("OG G-Noktası", "İçten Pleasure Air teknolojisi", 1.36)]),
            ("Satisfyer", "Alman Vakum & Çift Motor Seri", "Kadın", "Vakum & Rabbit", 1890,
             "Fiyat/performans lideri, IPX7 tam su geçirmez ve uygulama/manuel kontrollü Alman silikon vibratör serisi.",
             [("Pro 2 Gen 3", "11 basınç + 12 titreşim", 1.00), ("Pro 2 Next Gen", "11 kademe klasik pembe altın", 0.82),
              ("Curvy 1+", "Bluetooth uygulama kontrollü", 1.12), ("Pro Penguin", "Sevimli penguen · 11 mod", 0.88),
              ("Pro Traveler", "Manyetik kapaklı cep boy", 0.92), ("Sweet Treat", "Kavisli mini vakum", 0.78),
              ("Double Plus", "Çiftler için giyilebilir", 1.08), ("Endless Fun", "3'ü 1 arada 33 fonksiyon", 1.24),
              ("Love Breeze", "Kompakt 11 yoğunluk", 0.74), ("Twirling Fun", "Noktasal titreşimli uç", 0.84)]),
            ("HotSecret Privé", "Tavşan (Rabbit) Çift Uyarım", "Kadın", "Rabbit Vibratör", 1990,
             "Aynı anda hem iç G-noktası hem dış klitoral uyarım sağlayan çift motorlu, su geçirmez silikon rabbit serisi.",
             [("Klasik 18 cm", "18×3.4 cm · 10 titreşim", 0.82), ("Dönen İncili 21 cm", "21×3.6 cm · Dönen gövde", 1.08),
              ("Isıtmalı Rabbit 20 cm", "20×3.5 cm · 40°C ısıtma", 1.16), ("İleri-Geri İtmeli 22 cm", "22×3.8 cm · 5 itme hızı", 1.34),
              ("Vakumlu Rabbit 21 cm", "21×3.6 cm · Emici kulak", 1.38), ("İnce Başlangıç 16 cm", "16×2.8 cm · Yumuşak silikon", 0.76),
              ("XL Dolgun 23 cm", "23×4.3 cm · Güçlü çift motor", 1.24), ("Kumandalı Rabbit 19 cm", "19×3.4 cm · 10 m kumanda", 1.18),
              ("Uygulama Kontrollü 20 cm", "20×3.5 cm · Bluetooth", 1.28), ("Çift Kulaklı 19 cm", "19×3.3 cm · 12 mod", 1.02)]),
            ("Magic Wand", "Yüksek Güçlü Masaj Wand Serisi", "Kadın", "Wand Masaj", 2490,
             "Derin ve yoğun düşük frekanslı titreşim üreten esnek boyunlu, tüm vücut ve klitoral masaj başlıkları.",
             [("Mini Kablosuz 19 cm", "19 cm · 10 mod · USB şarjlı", 0.68), ("Klasik 26 cm", "26 cm · 20 titreşim + 8 hız", 0.88),
              ("Pro 32 cm", "32 cm · Yüksek tork · Kablosuz", 1.24), ("Kablolu Ultra Güç 31 cm", "31 cm · Kesintisiz priz gücü", 1.32),
              ("Isıtmalı Wand 25 cm", "25 cm · Sıcak başlık", 1.08), ("Başlık Setli 28 cm", "28 cm · 3 silikon başlık ekli", 1.18),
              ("Sessiz Silikon 22 cm", "22 cm · Kadife doku · IPX7", 0.92), ("Uygulama Kontrollü 24 cm", "24 cm · Bluetooth ritim", 1.15),
              ("Çift Uçlu Wand 27 cm", "27 cm · Wand + G-noktası sapı", 1.22), ("Deluxe Lüks 30 cm", "30 cm · Altın halka detaylı", 1.36)]),
            ("HotSecret Studio", "G-Noktası Kavisli Vibratörler", "Kadın", "G-Noktası", 1490,
             "G-noktasına tam açı verecek şekilde kavisli uçla tasarlanmış, ipeksi medikal silikon vibratör serisi.",
             [("İnce Kavis 15 cm", "15×2.7 cm · 10 mod", 0.76), ("Klasik Kavis 18 cm", "18×3.3 cm · 12 mod", 0.92),
              ("Isıtmalı G-Spot 19 cm", "19×3.5 cm · 40°C ısıtmalı", 1.14), ("Vuruşlu (Tapping) 20 cm", "20×3.6 cm · Darbeli uç", 1.28),
              ("Esnek Boyunlu 18.5 cm", "18.5×3.4 cm · Bükülebilir", 0.98), ("Dönen Başlıklı 21 cm", "21×3.7 cm · 360° uç", 1.22),
              ("XL Kavisli 22 cm", "22×4.2 cm · Dolgun uç", 1.18), ("Kristal Uçlu 17 cm", "17×3.2 cm · 10 mod", 0.88),
              ("Kumandalı G-Spot 19 cm", "19×3.4 cm · Kablosuz", 1.12), ("Çift Motorlu G+C 20 cm", "20×3.5 cm · 14 mod", 1.26)]),
            ("HotSecret Studio", "Bullet & Mini Cep Vibratörleri", "Kadın", "Bullet & Mini", 690,
             "Çantada fark edilmeyen gizli tasarımlı, güçlü noktasal titreşim sunan şarjlı bullet ve ruj vibratörler.",
             [("Ruj Tasarımlı 9.5 cm", "9.5×2.0 cm · 10 mod", 0.85), ("Klasik Bullet 8 cm", "8×1.9 cm · IPX7", 0.72),
              ("Parmak Geçirmeli 8.5 cm", "8.5×2.4 cm · Ön sevişme", 0.88), ("Kumandalı Yumurta 7.5 cm", "7.5×3.2 cm · 12 m menzil", 1.32),
              ("Metal Lüks Bullet 9 cm", "9×1.8 cm · Şampanya altın", 1.18), ("Çift Uçlu Mini 11 cm", "11×2.2 cm · Esnek kulak", 1.04),
              ("Uygulama Kontrollü Yumurta", "8×3.3 cm · Bluetooth", 1.65), ("Ultra Güçlü 10 cm", "10×2.2 cm · 12 titreşim", 1.08),
              ("Dil Uçlu Mini 10.5 cm", "10.5×2.5 cm · 9 ritim", 1.22), ("İkili Bullet Seti", "2 ayrı mini bullet · Şarjlı", 1.42)]),
            ("HotSecret Privé", "İleri-Geri İtmeli (Thrusting)", "Kadın", "Otomatik İtmeli", 3190,
             "Gerçekçi ritmik ileri-geri hareket ve titreşimi birleştiren, vantuzlu veya elde kullanıma uygun otomatik vibratörler.",
             [("Kompakt İtmeli 19 cm", "19×3.5 cm · 5 hız + 7 titreşim", 0.84), ("Klasik İtmeli 22 cm", "22×3.8 cm · 7 hız + ısıtma", 1.00),
              ("Gerçekçi Ten Dokulu 23 cm", "23×4.1 cm · Vantuz tabanlı", 1.16), ("Tavşan İtmeli 22 cm", "22×3.7 cm · Çift uyarım", 1.22),
              ("XL Güçlü İtmeli 25 cm", "25×4.5 cm · Yüksek tork", 1.32), ("Dönen & İtmeli 23 cm", "23×3.9 cm · 360° + itme", 1.28),
              ("Uygulama Kontrollü 21 cm", "21×3.6 cm · Bluetooth", 1.24), ("Isıtmalı Pro 22 cm", "22×3.8 cm · 42°C ısıtmalı", 1.18),
              ("İnce İtmeli 18 cm", "18×3.0 cm · Hassas başlangıç", 0.88), ("Çift Başlıklı 24 cm", "24×4.0 cm · Değişebilir uç", 1.35)]),
            ("HotSecret Studio", "İç Çamaşırı İçi (Panty) Vibratör", "Çift", "Giyilebilir & Kumandalı", 1590,
             "Manyetik klipsle iç çamaşırına sabitlenen, dışarıda veya evde gizlice kullanılabilen ultra sessiz giyilebilir vibratörler.",
             [("Klasik Manyetik", "8.5 cm · 10 m kumanda", 0.86), ("Uygulama Kontrollü", "9 cm · Sınırsız mesafe", 1.28),
              ("Çift Motorlu Panty", "9.5 cm · İç + dış uyarım", 1.18), ("Ultra İnce Sessiz", "8 cm · <35 dB fısıltı", 0.94),
              ("Tırtıklı Dokulu", "9 cm · 12 ritim", 0.92), ("Ses Duyarlı Modlu", "9 cm · Müzik/ses ritmi", 1.16),
              ("Isıtmalı Panty", "9 cm · 39°C ılık temas", 1.22), ("Dil Hareketli Panty", "9.5 cm · 9 yalama modu", 1.26),
              ("Çift Kumandalı Set", "2 kumanda + 1 vibratör", 1.14), ("Dantel Külot Hediyeli", "Özel cepli tanga + vibratör", 1.32)]),
            ("HotSecret Privé", "Gerçekçi Dokulu Vibratörler", "Kadın", "Gerçekçi Vibratör", 1790,
             "Damar dokulu, çift katmanlı yumuşak yüzeyli ve çok kademeli titreşimli gerçekçi silikon vibratörler.",
             [("15 cm İnce", "15×3.1 cm · 7 titreşim", 0.78), ("17.5 cm Orta", "17.5×3.5 cm · 10 titreşim", 0.90),
              ("19.5 cm Damarlı", "19.5×3.8 cm · Isıtmalı", 1.08), ("21 cm Vantuzlu", "21×4.0 cm · Kablosuz kumanda", 1.16),
              ("23 cm XL Dolgun", "23×4.5 cm · 12 mod", 1.26), ("18 cm Çift Katman", "18×3.6 cm · Ultra yumuşak ten", 1.04),
              ("20 cm Ebony", "20×4.1 cm · Koyu ten rengi", 1.12), ("19 cm Kavisli", "19×3.6 cm · G-noktası açılı", 1.02),
              ("22 cm Esnek", "22×4.2 cm · Çift yoğunluk", 1.18), ("16.5 cm Başlangıç", "16.5×3.2 cm · Sessiz motor", 0.84)]),
            ("HotSecret Studio", "Cam & Metal Titreşimli Koleksiyon", "Kadın", "Isı Duyarlı", 2190,
             "Sıcak veya soğuk suyla sıcaklık oyunu sunan, pürüzsüz borosilikat cam ve çelik gövdeli titreşimli oyuncaklar.",
             [("Çelik G-Spot 18 cm", "18×3.2 cm · Ağırlıklı", 1.08), ("Altın Kaplama 19 cm", "19×3.4 cm · 10 mod", 1.26),
              ("Rose Gold İnce 16 cm", "16×2.6 cm · 8 mod", 0.96), ("Sıcak-Soğuk Wand 21 cm", "21×3.6 cm · Çift uçlu", 1.18),
              ("Cam + Bullet Set 17 cm", "17×3.3 cm · Çıkarılabilir motor", 0.92), ("Ağırlıklı Kavis 20 cm", "20×3.8 cm · Derin baskı", 1.22),
              ("Çelik Mini Bullet 10 cm", "10×2.0 cm · Şarjlı", 0.74), ("Titanyum Seri 18.5 cm", "18.5×3.3 cm · Ultra sessiz", 1.38),
              ("Çift Toplu Çelik 17 cm", "17×3.1 cm · 12 ritim", 1.04), ("Lüks Kutu Seti 19 cm", "19×3.5 cm · Kadife kutu", 1.32)]),
        ],
    },
    "Erkek Mastürbatörleri": {
        "emoji": "⚡",
        "lines": [
            ("Tenga", "Japon Tasarımı Mastürbatör Serisi", "Erkek", "Japon Koleksiyonu", 1190,
             "Japonya'nın en ünlü erkek kişisel bakım markasından vakum kontrollü, hijyenik ve farklı iç kanallı mastürbatörler.",
             [("Flip Zero Beyaz", "Açılıp yıkanabilir · Ultra sıkı", 2.95), ("Flip Zero Siyah", "Sert doku · Güçlü vakum", 3.10),
              ("Flip Zero EV", "Çift titreşim motorlu · Şarjlı", 5.80), ("Flip Orb Orange", "İç toplu yuvarlanma hissi", 2.45),
              ("Flip Orb Blue", "Sıkı tırtıklı iç kanal", 2.45), ("Spinner 01 Tetra", "Kendiliğinden dönen spiral", 0.92),
              ("Spinner 04 Pixel", "Küp dokulu dönen kanal", 0.92), ("Spinner 06 Brick", "Yoğun blok dokulu", 0.92),
              ("Deep Throat Cup", "Vakum delikli klasik kupa", 0.42), ("Egg 6'lı Çeşit Paketi", "6 farklı dokulu esnek yumurta", 1.65)]),
            ("Fleshlight", "Orijinal RealFeel Tünel Serisi", "Erkek", "Gerçekçi Tünel", 3490,
             "Patentli SuperSkin materyali, ayarlanabilir vakum kapağı ve gizli fener kasasıyla dünyaca ünlü erkek mastürbatörü.",
             [("Pink Lady Klasik", "23 cm · Klasik vajinal doku", 1.00), ("Stamina Training Unit", "23 cm · Dayanıklılık eğitimi", 1.08),
              ("Flight Pilot", "19 cm · Kompakt seyahat boy", 0.84), ("Ice Şeffaf", "23 cm · Şeffaf kanal", 1.04),
              ("Lotus Kanal", "23 cm · Dalgalı yoğun doku", 1.06), ("Destroya Anal", "23 cm · Sıkı anal kanal", 1.06),
              ("Quickshot Vantage", "11 cm · Çift taraflı hızlı kullanım", 0.62), ("Turbo Ignition", "23 cm · Oral simülasyon", 1.12),
              ("Go Surge", "18 cm · Hafif taşınabilir", 0.82), ("Launch Uyumlu Pro", "24 cm · Ekstra derin kanal", 1.18)]),
            ("HotSecret Pro", "Otomatik Emişli & İtmeli Seri", "Erkek", "Otomatik & Şarjlı", 3690,
             "Eller serbest ileri-geri piston, güçlü vakum emişi, ısıtma ve ses efektli tam otomatik akıllı mastürbatörler.",
             [("Auto Thrust 7 Mod", "24 cm · 7 piston + 7 titreşim", 0.88), ("Vakum & Isıtma Pro", "25 cm · 42°C ısıtma + emiş", 1.12),
              ("360° Dönen & İtmeli", "26 cm · Çift eksenli hareket", 1.24), ("Eller Serbest Vantuzlu", "25 cm · Masa/duvar sabitleme", 1.18),
              ("İnteraktif Bluetooth", "25 cm · Video/uygulama senkron", 1.48), ("Sessiz Fısıltı Auto", "23 cm · 45 dB düşük ses", 1.04),
              ("Oral Emiş Simülatörü", "22 cm · Ritmik dil + vakum", 1.15), ("Hızlı Şarjlı LED Ekran", "24 cm · Dijital hız göstergeli", 1.10),
              ("Kompakt Auto Mini", "18 cm · 5 hız · Taşınabilir", 0.78), ("Ultra Güçlü Dual Piston", "27 cm · 10 hız · 2 iç kılıf", 1.42)]),
            ("HotSecret Studio", "Gerçekçi Vajinal & Anal Tünel", "Erkek", "Gerçekçi Dokulu", 1490,
             "Vücut güvenli ultra yumuşak TPE dokusu, çıkarılıp kolay temizlenen iç kılıfı ile gerçekçi anatomik tüneller.",
             [("Çift Girişli 2'si 1 Arada", "19 cm · Vajinal + anal uç", 0.92), ("Sıkı Kabartmalı 17 cm", "17 cm · Yoğun kaburgalı kanal", 0.78),
              ("Yumuşak İpek 18 cm", "18 cm · Ultra esnek TPE", 0.82), ("Şeffaf Görünür 20 cm", "20 cm · Spiral iç yapı", 0.88),
              ("Kalın Duvarlı 21 cm", "21 cm · 750 g dolgun his", 1.14), ("Oral & Dudak 18 cm", "18 cm · Dil çıkıntılı tünel", 0.96),
              ("Isıtma Çubuklu Set", "20 cm · USB ısıtıcı dahil", 1.18), ("Titreşim Mermili 19 cm", "19 cm · 10 modlu bullet ekli", 1.06),
              ("Vakum Valf Kasa 22 cm", "22 cm · Hava ayar kapaklı", 1.12), ("XL Uzun Kanal 24 cm", "24 cm · Büyük boy uyumlu", 1.24)]),
            ("HotSecret Privé", "Gerçekçi Gövde & Kalça (Torso)", "Erkek", "Gerçekçi Torso", 4990,
             "Ağırlıklı ve yüksek gerçekçilikli çift kanallı TPE/silikon kalça ve gövde modelleri; gizli kolide teslimat.",
             [("Mini Kalça 1.8 kg", "22×18 cm · Çift girişli", 0.62), ("Klasik Kalça 3.2 kg", "28×22 cm · Vajinal + anal", 0.86),
              ("Dolgun Kalça 5.0 kg", "34×26 cm · Gerçekçi doku", 1.18), ("Büyük Boy 7.5 kg", "40×30 cm · Çift yoğunluk TPE", 1.55),
              ("Üst Gövde + Kalça 9 kg", "52 cm · Göğüs + çift kanal", 1.88), ("Titreşimli Torso 3.8 kg", "30×23 cm · 10 modlu", 1.12),
              ("Isıtmalı Torso 4.2 kg", "32×24 cm · Dahili ısıtma", 1.28), ("Ebony Kalça 3.5 kg", "29×22 cm · Koyu ten rengi", 0.94),
              ("Atletik Form 4.5 kg", "33×25 cm · Sıkı iç kanallar", 1.16), ("Lüks Silikon 6.0 kg", "36×28 cm · Medikal silikon", 1.95)]),
            ("Lovense & Akıllı", "Uzaktan Kontrollü Erkek Cihazları", "Erkek", "Akıllı & Bluetooth", 4490,
             "Partnerle mesafeden eşleşebilen, uygulama kontrollü ve gerçek zamanlı senkron çalışan akıllı erkek cihazları.",
             [("Max 2 Akıllı", "Hava yastıklı kasılma + titreşim", 1.15), ("Gush 2 Glans", "Eller serbest glans masajı", 0.92),
              ("Calor Isıtmalı", "Derin titreşim + akıllı ısıtma", 1.08), ("Solace Pro", "Masa bağlantılı otomatik itme", 1.55),
              ("Sync Çift Seti", "Max 2 + Nora eşli set", 2.15), ("Pulse Akıllı", "10 hız + müzik senkron", 0.96),
              ("Glans Pro", "Baş bölgesine odaklı çift motor", 0.88), ("Air Squeeze", "3 kademe sıkıştırma", 1.12),
              ("Travel Smart", "Gizli kılıflı Bluetooth", 0.84), ("Dual Sync", "İtme + vakum + uygulama", 1.48)]),
            ("HotSecret Studio", "Oral & Dil Simülasyonlu", "Erkek", "Oral Simülatör", 2290,
             "Frenulum ve uç bölgeye özel 9–12 ritmik dil hareketi ve ıslak kayganlık hissi veren kompakt oral cihazlar.",
             [("Klasik Oral 16 cm", "16 cm · 7 titreşim + 5 emiş", 0.86), ("Isıtmalı Oral 18 cm", "18 cm · 40°C ıslak his", 1.08),
              ("Çift Motorlu Glans 13 cm", "13 cm · 10 yoğunluk", 0.92), ("Derin Boğaz 22 cm", "22 cm · İleri-geri darbeli", 1.28),
              ("Şeffaf Oral Kupa 17 cm", "17 cm · Yumuşak dil kanadı", 0.94), ("Sessiz Oral Mini 14 cm", "14 cm · Tek el kullanım", 0.82),
              ("Su Geçirmez Duş Oral", "16.5 cm · IPX7 banyo uyumlu", 1.02), ("Kumandalı Oral 19 cm", "19 cm · Partner kontrollü", 1.18),
              ("Güçlü Vakum Oral 20 cm", "20 cm · 6 vakum basıncı", 1.24), ("Pro 3'lü Başlık Oral", "19 cm · 3 farklı dil dokusu", 1.32)]),
            ("HotSecret Studio", "Cep Boy & Seyahat Mastürbatörleri", "Erkek", "Cep Boy & Gizli", 790,
             "Şık mat kasa, kilitli kapak ve tek elle kolay yıkama sunan seyahat dostu gizli erkek oyuncakları.",
             [("Mat Siyah Kapsül", "13 cm · Gizli silindir", 0.88), ("Esnek Yumurta Sıkı", "8 cm · Tek kullanımlık 3'lü", 0.65),
              ("Silikon Kılıf Spiral", "12 cm · Açık uçlu çift kullanım", 0.78), ("Mini Su Geçirmez", "14 cm · 7 titreşim modu", 1.24),
              ("Kupa Serisi Klasik", "15 cm · Yumuşak boncuklu", 0.72), ("Kupa Serisi Ultra Sıkı", "15 cm · Dalgalı kaburga", 0.76),
              ("Şarjlı Mini Stroker", "13.5 cm · USB-C şarjlı", 1.38), ("Çift Taraflı Mini", "11.5 cm · İnce/kalın giriş", 0.84),
              ("Kurutma Standlı Set", "16 cm · Hijyen standı dahil", 1.12), ("3'lü Keşif Kutusu", "3 farklı doku + 50 ml jel", 1.55)]),
            ("HotSecret Pro", "Penis Pompası & Geliştirici Setler", "Erkek", "Vakum & Pompa", 1390,
             "Basınç göstergeli manuel veya dijital otomatik vakum pompaları; kan akışını artırmaya yönelik güvenli tasarım.",
             [("Manuel Klasik 20 cm", "20×6 cm · Hızlı tahliye valfli", 0.72), ("Basınç Göstergeli 22 cm", "22×6.5 cm · Barometreli", 0.94),
              ("Otomatik Dijital 23 cm", "23×6.5 cm · 4 vakum seviyesi", 1.48), ("Su Pompası (Hydro)", "22×6.8 cm · Duşta kullanım", 1.65),
              ("XL Geniş Silindir 25 cm", "25×7.5 cm · 3 silikon conta", 1.16), ("Titreşimli Pompa 22 cm", "22×6.2 cm · 10 titreşim", 1.36),
              ("Kılıflı Combo Set", "Pompa + gerçekçi giriş kılıfı", 1.24), ("LED Göstergeli Pro", "23×6.8 cm · Akıllı basınç kilidi", 1.72),
              ("Başlangıç Seti", "Pompa + 3 penis halkası + jel", 1.08), ("Lüks Çantalı Set", "Dijital pompa + temizleyici", 1.85)]),
            ("HotSecret Studio", "Dayanıklılık & Eğitim Setleri", "Erkek", "Performans & Eğitim", 1590,
             "Kontrol ve süre geliştirmeye odaklanan sıkı dokulu eğitim tünelleri, ağırlıklı halkalar ve bakım setleri.",
             [("Süre Eğitim Tüneli", "20 cm · Orta-yoğun doku", 0.92), ("Isıtmalı Eğitim Pro", "21 cm · Sıcaklık adaptasyonu", 1.18),
              ("Titreşimli Eğitim", "20 cm · Duyarlılık kademeli", 1.24), ("Sıkılık Ayarlı Kasa", "22 cm · 3 kademe baskı", 1.28),
              ("Açık Uçlu Partnerli", "15 cm · Çift kullanım uyumlu", 0.86), ("Temizlik & Bakım Kiti", "Tünel + kurutma çubuğu + pudra", 1.14),
              ("Silikon Kılıf 14 cm", "14 cm · 2 cm uzatma + doku", 0.78), ("Silikon Kılıf 17 cm", "17 cm · Kalınlaştırıcı dokulu", 0.88),
              ("Penis Masaj Aleti", "16 cm · Çift kanatlı titreşim", 1.35), ("Tam Bakım Kutusu", "Mastürbatör + geciktirici + jel", 1.52)]),
        ],
    },
    "Dildolar": {
        "emoji": "🩷",
        "lines": [
            ("HotSecret Studio", "Vantuzlu Gerçekçi Silikon Dildo", "Kadın", "Vantuzlu Gerçekçi", 1190,
             "Güçlü vakum tabanıyla düz yüzeylere ve strap-on kemerlere uyumlu, çift yoğunluklu gerçekçi medikal silikon dildo.",
             [("13 cm × 3.0 cm (XS)", "Başlangıç ve hassas boy", 0.72), ("15 cm × 3.4 cm (S)", "Günlük ergonomik boy", 0.84),
              ("17 cm × 3.7 cm (M)", "Klasik doğal oran", 0.96), ("19 cm × 4.0 cm (M+)", "Belirgin damar dokulu", 1.08),
              ("21 cm × 4.3 cm (L)", "Dolgun derin uyarım", 1.22), ("23 cm × 4.7 cm (XL)", "Büyük boy vantuzlu", 1.38),
              ("25 cm × 5.1 cm (XXL)", "Ekstra uzun ve kalın", 1.56), ("28 cm × 5.6 cm (King)", "Dev boy çift katman", 1.84),
              ("18 cm × 3.8 cm (Kavisli)", "G-noktası kavisli form", 1.04), ("20 cm × 4.2 cm (Ebony)", "Koyu ten rengi · Çift katman", 1.18)]),
            ("Doc Johnson", "UltraSkin Çift Katmanlı Seri", "Kadın", "Çift Katmanlı (Dual)", 2290,
             "İç çekirdeği dik, dış katmanı gerçek ten yumuşaklığında patentli çift yoğunluklu premium gerçekçi dildolar.",
             [("15 cm × 3.5 cm Vanilla", "Yumuşak ten dokusu", 0.84), ("17.5 cm × 3.8 cm Natural", "Doğal kavisli gövde", 0.96),
              ("20 cm × 4.2 cm Classic", "Güçlü vantuz tabanlı", 1.12), ("22.5 cm × 4.6 cm Thick", "Dolgun kalın profil", 1.28),
              ("25 cm × 5.0 cm XL", "Profesyonel büyük boy", 1.46), ("16 cm × 3.3 cm Slim", "İnce ve esnek", 0.88),
              ("19 cm × 4.1 cm Caramel", "Bronz ten tonu", 1.06), ("21 cm × 4.5 cm Chocolate", "Koyu ten tonu · Vantuzlu", 1.20),
              ("18 cm × 3.9 cm Uncut", "Doğal sünnetsiz tasarım", 1.02), ("24 cm × 5.2 cm Monster", "Ekstra dolgun XL", 1.54)]),
            ("HotSecret Privé", "Borosilikat Cam Dildo Koleksiyonu", "Kadın", "Cam Dildolar", 1390,
             "Kırılmaya dayanıklı el yapımı borosilikat cam; sıcak/soğuk suyla ısı oyunu sunan hipoalerjenik pürüzsüz dildolar.",
             [("15 cm İnce Kavis", "15×2.8 cm · Şeffaf kristal", 0.78), ("18 cm Spiral Dokulu", "18×3.4 cm · Kabartmalı", 0.96),
              ("19 cm G-Spot Boğumlu", "19×3.5 cm · Küre uçlu", 1.04), ("20 cm Pembe Damarlı", "20×3.6 cm · Sanatsal cam", 1.12),
              ("22 cm Çift Taraflı S-Form", "22×3.5 cm · İki uç farklı çap", 1.24), ("17 cm Kalp Tabanlı", "17×3.2 cm · Dekoratif taban", 0.92),
              ("21 cm XL Pürüzsüz", "21×4.2 cm · Ağırlıklı cam", 1.28), ("16 cm Mavi Spiral", "16×3.0 cm · Soğuk oyun ideal", 0.88),
              ("24 cm Uzun Dalgalı", "24×3.8 cm · Çift uçlu", 1.36), ("18.5 cm Siyah Obsidyen", "18.5×3.5 cm · Mat parlak", 1.16)]),
            ("HotSecret Studio", "Strap-On (Beldan Bağlamalı) Setler", "Çift", "Strap-On & Kemer", 2190,
             "Ayarlanabilir deri/neopren kemer ve uyumlu silikon dildosuyla tam takım belden bağlamalı fantezi setleri.",
             [("Başlangıç Seti 15 cm", "15×3.2 cm · Ayarlanabilir kemer", 0.82), ("Klasik Set 18 cm", "18×3.7 cm · 3 O-halkalı", 0.98),
              ("Büyük Boy Set 21 cm", "21×4.2 cm · Deri görünümlü kemer", 1.18), ("Külot Tipi Strap-On 17 cm", "17×3.5 cm · Dantel boxer kemer", 1.12),
              ("Kemersiz (Feeldoe) 18 cm", "18×3.6 cm · Çift yönlü silikon", 1.32), ("Kemersiz Titreşimli 19 cm", "19×3.7 cm · 10 modlu şarjlı", 1.56),
              ("Çift Penetrasyon Seti", "18 cm + 14 cm çift dildo", 1.38), ("İçi Boş (Hollow) 19 cm", "19×4.5 cm · Erkek uyumlu uzatma", 1.14),
              ("BDSM Deri Kemer 20 cm", "20×4.0 cm · Metal tokalı", 1.44), ("Sadece Profesyonel Kemer", "XS–XXL · 4 farklı O-halka", 0.74)]),
            ("HotSecret Studio", "Çift Taraflı (Double-Ended) Dildo", "Çift", "Çift Taraflı", 1490,
             "Çiftlerin paylaşımı veya çift yönlü kullanım için ultra esnek medikal silikondan üretilmiş iki uçlu dildolar.",
             [("30 cm × 3.2 cm Esnek", "İnce ve yumuşak silikon", 0.82), ("36 cm × 3.6 cm Klasik", "Gerçekçi çift uçlu", 0.98),
              ("42 cm × 4.0 cm Uzun", "Çiftler arası ideal uzunluk", 1.16), ("45 cm × 4.4 cm XL", "Ekstra uzun ve dolgun", 1.32),
              ("34 cm Çift Yoğunluk", "34×3.7 cm · Ultra yumuşak ten", 1.12), ("38 cm Jel Şeffaf", "38×3.5 cm · Mor kristal", 0.94),
              ("32 cm İnce-Kalın Uç", "32 cm · 2.8 cm / 3.8 cm uçlar", 0.96), ("40 cm Titreşimli Çift", "40×3.8 cm · Çift motorlu", 1.48),
              ("28 cm U-Form Paylaşım", "28×3.4 cm · Ergonomik kıvrım", 1.06), ("46 cm Ebony Çift", "46×4.3 cm · Koyu ten rengi", 1.36)]),
            ("HotSecret Privé", "Fantezi & Renkli Silikon Dildolar", "Kadın", "Fantezi & Neon", 1690,
             "Sıra dışı kabartmalı dokular, çok renkli ombre geçişler ve güçlü vantuz tabanlı fantezi koleksiyonu.",
             [("Ejderha Dokulu 18 cm", "18×4.0 cm · Kabartmalı", 1.04), ("Dalgalı Spiral 19 cm", "19×3.8 cm · Neon mor", 0.96),
              ("Ombre Galaksi 21 cm", "21×4.3 cm · Simli silikon", 1.14), ("Boğumlu Fantazi 22 cm", "22×4.6 cm · Kademeli çap", 1.22),
              ("Buz Mavisi 17 cm", "17×3.5 cm · Vantuzlu", 0.88), ("Kızıl Alev 20 cm", "20×4.1 cm · Çift katman", 1.12),
              ("Siyah Mat 23 cm", "23×4.8 cm · XL fantezi", 1.32), ("İnci Kabartmalı 16 cm", "16×3.2 cm · Başlangıç", 0.84),
              ("Kıvrımlı Tentacle 20 cm", "20×4.2 cm · Vantuz dokulu", 1.18), ("Dev Fantezi 26 cm", "26×5.5 cm · Koleksiyon boy", 1.62)]),
            ("HotSecret Studio", "Bükülebilir (Bendable) Dildolar", "Kadın", "Esnek & Şekil Alan", 1290,
             "İçindeki hafızalı esnek çekirdek sayesinde istediğin açıda sabit kalan vantuzlu medikal silikon dildolar.",
             [("16 cm Şekil Alan", "16×3.2 cm · G-noktası açılı", 0.84), ("18.5 cm Klasik", "18.5×3.6 cm · Vantuzlu", 0.98),
              ("21 cm Uzun Esnek", "21×4.0 cm · Çift katman", 1.14), ("17 cm Pembe Silikon", "17×3.3 cm · Kadife yüzey", 0.90),
              ("20 cm Siyah Mat", "20×3.8 cm · Strap-on uyumlu", 1.08), ("23 cm XL Esnek", "23×4.4 cm · Güçlü gövde", 1.28),
              ("15 cm İnce Esnek", "15×2.8 cm · Hassas boy", 0.78), ("19 cm Damarlı Esnek", "19×3.9 cm · Doğal ten", 1.06),
              ("22 cm Koyu Ten", "22×4.2 cm · Vantuz tabanlı", 1.22), ("18 cm İki Renkli", "18×3.5 cm · Şeffaf katman", 0.96)]),
            ("HotSecret Pro", "Fışkırtmalı (Squirting) Dildolar", "Kadın", "Fışkırtmalı", 1890,
             "Sıvı haznesi ve el pompasıyla sıcak su veya kayganlaştırıcı püskürterek gerçekçi deneyim sunan dildo serisi.",
             [("18 cm × 3.8 cm Klasik", "Şırınga + vantuz tabanlı", 0.92), ("20 cm × 4.1 cm Damarlı", "Pompalı gerçekçi doku", 1.06),
              ("22 cm × 4.5 cm XL", "Büyük boy pompalı", 1.22), ("19 cm × 3.9 cm Çift Katman", "Ultra yumuşak yüzey", 1.14),
              ("21 cm × 4.2 cm Ebony", "Koyu ten · Pompalı", 1.16), ("17 cm × 3.5 cm Başlangıç", "Kompakt hazneli", 0.86),
              ("24 cm × 4.8 cm XXL", "Ekstra büyük fışkırtmalı", 1.38), ("19.5 cm Titreşimli", "10 mod + fışkırtma", 1.34),
              ("20 cm Strap-On Uyumlu", "Kemer + pompalı dildo", 1.46), ("18.5 cm Şeffaf", "Şeffaf kanal görünümlü", 0.98)]),
            ("HotSecret Studio", "Paslanmaz Çelik & Metal Dildolar", "Kadın", "Metal Dildolar", 2390,
             "Ağırlığıyla derin basınç hissi veren, ömür boyu dayanıklı medikal sınıf 316L paslanmaz çelik dildolar.",
             [("16 cm Kavisli", "16×3.0 cm · 340 g", 0.88), ("18.5 cm G-Noktası", "18.5×3.4 cm · 450 g", 1.02),
              ("20 cm Çift Uçlu S", "20×3.5 cm · 520 g", 1.14), ("22 cm Ağırlıklı XL", "22×4.0 cm · 680 g", 1.32),
              ("17 cm Boğumlu", "17×3.2 cm · 390 g", 0.96), ("19 cm Rose Gold", "19×3.4 cm · Ayna parlak", 1.18),
              ("18 cm Altın Seri", "18×3.3 cm · 430 g", 1.22), ("15 cm İnce Başlangıç", "15×2.5 cm · 260 g", 0.78),
              ("21 cm Pürüzsüz Düz", "21×3.7 cm · 580 g", 1.16), ("23 cm Pro Koleksiyon", "23×4.2 cm · Kadife çantalı", 1.44)]),
            ("HotSecret Studio", "Erkek & Unisex Anal Uyumlu Dildolar", "Erkek", "Unisex & Anal Dildo", 1390,
             "Geniş güvenli tabanlı, konik uçlu ve pürüzsüz silikon yapısıyla hem erkek hem kadın kullanıma uygun dildolar.",
             [("14 cm × 2.8 cm İnce", "Konik giriş · Güvenli taban", 0.76), ("16 cm × 3.2 cm Kavisli", "Prostat & G-noktası uyumlu", 0.88),
              ("18 cm × 3.6 cm Orta", "Vantuzlu pürüzsüz siyah", 0.98), ("20 cm × 4.0 cm Dolgun", "Kademeli kalınlaşan", 1.12),
              ("22 cm × 4.4 cm XL", "Geniş güvenlik halkalı", 1.26), ("17 cm × 3.4 cm Boğumlu", "7 boğumlu derin uyarım", 0.96),
              ("19 cm × 3.8 cm Esnek", "Yumuşak bükülebilir", 1.06), ("24 cm × 4.8 cm İleri Seviye", "Ultra esnek çift katman", 1.38),
              ("15 cm × 3.0 cm Başlangıç", "İpeksi mat siyah", 0.82), ("21 cm × 4.2 cm Vantuz Pro", "Duş ve zemin sabitli", 1.18)]),
        ],
    },
    "Anal Oyuncaklar": {
        "emoji": "💎",
        "lines": [
            ("HotSecret Studio", "Silikon Anal Tıkaç (Butt Plug) Boy Boy", "Çift", "Silikon Butt Plug", 590,
             "Güvenli geniş T-tabanlı, konik uçlu ve vücut güvenli %100 medikal silikondan her seviyeye uygun anal tıkaçlar.",
             [("XS Mini 6.5 cm × 2.4 cm", "İlk deneyim için ultra ince", 0.72), ("S Küçük 8 cm × 2.8 cm", "Konforlu günlük boy", 0.84),
              ("M Orta 9.5 cm × 3.4 cm", "Standart dengeli dolgunluk", 0.98), ("L Büyük 11.5 cm × 4.1 cm", "Deneyimli dolgun boy", 1.18),
              ("XL Ekstra 13 cm × 4.9 cm", "Geniş ileri seviye", 1.42), ("XXL Dev 15 cm × 5.8 cm", "Profesyonel ekstra büyük", 1.75),
              ("3'lü Eğitim Seti (S+M+L)", "Kademeli alışma seti", 1.65), ("5'li Tam Boy Set (XS–XL)", "5 boy komple silikon set", 2.45),
              ("Vantuz Tabanlı M", "10×3.5 cm · Sabitlenebilir", 1.12), ("Boğumlu Siyah L", "12×4.0 cm · Dalgalı form", 1.24)]),
            ("HotSecret Privé", "Kristal Taşlı Metal Butt Plug", "Çift", "Taşlı & Metal Plug", 790,
             "Ağırlıklı pürüzsüz metal gövde ve parlak kristal taş detaylı şık fantezi anal tıkaç koleksiyonu.",
             [("S Küçük · Pembe Kristal", "7.0×2.8 cm · 55 g", 0.82), ("S Küçük · Kırmızı Yakut", "7.0×2.8 cm · 55 g", 0.82),
              ("M Orta · Mor Ametist", "8.2×3.4 cm · 95 g", 1.00), ("M Orta · Siyah Oniks", "8.2×3.4 cm · 95 g", 1.00),
              ("L Büyük · Şeffaf Elmas", "9.5×4.1 cm · 155 g", 1.24), ("L Büyük · Zümrüt Yeşil", "9.5×4.1 cm · 155 g", 1.24),
              ("Kalp Taşlı Rose Gold M", "8.0×3.3 cm · Kalp kesim", 1.14), ("3'lü Kristal Set (S+M+L)", "Altın kaplama 3'lü kutu", 2.25),
              ("3'lü Siyah Metal Set", "Mat siyah + kırmızı taş", 2.35), ("XL Ağır Metal", "10.5×4.6 cm · 240 g", 1.52)]),
            ("HotSecret Privé", "Kuyruklu Fantezi Anal Plug", "Kadın", "Kuyruklu Fantezi", 990,
             "Yumuşak peluş tilki, tavşan veya kedi kuyruğu detaylı metal/silikon fantezi rol yapma anal tıkaçları.",
             [("Tilki Kuyruğu Beyaz S", "35 cm peluş · Metal S", 0.94), ("Tilki Kuyruğu Siyah M", "38 cm peluş · Metal M", 1.04),
              ("Tilki Kuyruğu Kızıl M", "38 cm peluş · Metal M", 1.04), ("Tavşan Ponpon Beyaz S", "Yumuşak ponpon · Silikon S", 0.86),
              ("Tavşan Ponpon Siyah M", "Yumuşak ponpon · Metal M", 0.92), ("Kedi Kuyruğu Uzun Siyah", "45 cm esnek tel kuyruk", 1.18),
              ("Kedi Kulak + Kuyruk Set", "Taç + tasma + kuyruklu plug", 1.48), ("Tavşan Kostüm Seti", "Kulak + papyon + ponpon plug", 1.42),
              ("Gökkuşağı Tilki Kuyruğu", "40 cm peluş · Metal M", 1.12), ("Şeytan Kuyruğu Kırmızı", "36 cm kıvrık silikon kuyruk", 1.16)]),
            ("HotSecret Pro", "Titreşimli & Kumandalı Anal Plug", "Çift", "Titreşimli Anal", 1490,
             "Uzaktan kumanda veya uygulama ile yönetilen, güvenli tabanlı ve güçlü motorlu şarjlı anal vibratörler.",
             [("Mini Titreşimli S", "9×2.8 cm · 10 mod", 0.82), ("Klasik Kumandalı M", "10.5×3.3 cm · 10 m kumanda", 1.04),
              ("Büyük Kumandalı L", "12×4.0 cm · 12 mod", 1.24), ("Uygulama Kontrollü M", "10.5×3.4 cm · Bluetooth", 1.38),
              ("Isıtmalı Anal Plug", "11×3.5 cm · 40°C ısıtmalı", 1.28), ("İtme Hareketli Anal", "12×3.7 cm · 5 itme hızı", 1.42),
              ("Çift Motorlu Pro", "11.5×3.6 cm · Gövde + taban", 1.32), ("Halka Çekmeli S", "9.5×2.9 cm · Kolay tutuş", 0.92),
              ("Çiftler İçin 2'li Set", "2 kumandalı plug (S + M)", 1.92), ("Sessiz Giyilebilir", "10×3.2 cm · <38 dB", 1.12)]),
            ("HotSecret Studio", "Anal Boncuklar & Zincirler", "Çift", "Anal Boncuklar", 590,
             "Kademeli büyüyen esnek silikon boncuklar ve kolay çekiş halkasıyla ritmik uyarım sağlayan anal zincirler.",
             [("Başlangıç 5 Boncuk İnce", "16 cm · 1.6–2.4 cm çap", 0.74), ("Klasik 6 Boncuk Orta", "20 cm · 1.8–3.0 cm çap", 0.88),
              ("Büyük 7 Boncuk XL", "26 cm · 2.2–4.2 cm çap", 1.16), ("Titreşimli Boncuk", "21 cm · 10 modlu şarjlı", 1.68),
              ("Esnek Halka Saplı", "19 cm · Tek parça silikon", 0.92), ("Cam Anal Boncuk", "18 cm · Borosilikat cam", 1.54),
              ("Metal Ağırlıklı Boncuk", "20 cm · Paslanmaz çelik", 1.78), ("Kademeli Dalgalı", "22 cm · 1.5–3.5 cm kademe", 0.98),
              ("Çift Yönlü Boncuk", "24 cm · Orta tutma halkalı", 1.04), ("Lüks Kadife Set", "Boncuk + 100 ml anal jel", 1.32)]),
            ("HotSecret Pro", "Şişirilebilir (Inflatable) Anal Plug", "Çift", "Şişirilebilir Plug", 1290,
             "El pompasıyla içeride istenilen çapa kadar yavaşça şişirilebilen, hızlı hava tahliye valfli silikon tıkaçlar.",
             [("Standart Şişme M", "11 cm · 3.2 → 5.5 cm çap", 0.88), ("Büyük Şişme L", "13 cm · 3.8 → 7.0 cm çap", 1.08),
              ("XL Ekstra Şişme", "15 cm · 4.2 → 8.5 cm çap", 1.28), ("Titreşimli Şişme M", "12 cm · 10 mod + şişme", 1.46),
              ("Kumandalı Şişme Pro", "12.5 cm · Kablosuz + şişme", 1.58), ("Vantuzlu Şişme", "13 cm · Sabit tabanlı", 1.18),
              ("Uzun Dildo Şişme", "19 cm · 3.6 → 6.5 cm", 1.34), ("Konik Başlangıç Şişme", "10 cm · 2.6 → 4.5 cm", 0.84),
              ("Çift Balonlu Şişme", "14 cm · İki kademeli", 1.38), ("Prostat Açılı Şişme", "11.5 cm · Kavisli uç", 1.22)]),
            ("HotSecret Pro", "Erkek Prostat (P-Spot) Anal Seri", "Erkek", "Prostat Masaj", 1690,
             "Erkek prostat noktasına anatomik açıyla oturan, eller serbest veya titreşimli kavisli medikal silikon masaj aletleri.",
             [("Aneros Tarzı Klasik", "10.5 cm · Titreşimsiz doğal", 0.78), ("Aneros Tarzı Pro", "11.5 cm · Çift kollu kavis", 0.92),
              ("Titreşimli Kavis M", "11 cm · 10 mod şarjlı", 1.08), ("Kumandalı P-Spot", "11.5 cm · 10 m kumanda", 1.22),
              ("Isıtmalı Prostat", "12 cm · 40°C ısıtmalı", 1.28), ("Perine Destekli Çift", "12 cm · 2 bağımsız motor", 1.34),
              ("Metal P-Spot Kavis", "11 cm · Ağırlıklı çelik", 1.16), ("Cam P-Spot Kavis", "12 cm · Borosilikat cam", 1.04),
              ("Uygulama Kontrollü", "11.5 cm · Bluetooth", 1.42), ("XL Derin Prostat", "13.5 cm · 3.8 cm çap", 1.26)]),
            ("HotSecret Studio", "Tünel (Hollow) & Açık Anal Plug", "Çift", "Tünel Plug", 990,
             "İçi delikli tasarımıyla farklı fantezi deneyimleri sunan yumuşak ve esnek medikal silikon tünel tıkaçlar.",
             [("Tünel Plug S", "8 cm · 3.6 cm dış / 1.8 cm iç", 0.84), ("Tünel Plug M", "9.5 cm · 4.4 cm dış / 2.4 cm iç", 0.98),
              ("Tünel Plug L", "11 cm · 5.2 cm dış / 3.0 cm iç", 1.16), ("Tünel Plug XL", "12 cm · 6.2 cm dış / 3.8 cm iç", 1.38),
              ("Şeffaf Tünel M", "9.5 cm · 4.2 cm çap", 1.02), ("Çıkarılabilir Tapalı", "10 cm · Kapaklı tünel", 1.18),
              ("Spekulum Tarzı Metal", "Ayarlanabilir çelik · Medikal", 1.65), ("Esnek Siyah L", "10.5 cm · 5.0 cm çap", 1.12),
              ("2'li Tünel Seti (S+M)", "İki boy set", 1.68), ("Vantuzlu Tünel M", "10 cm · Sabit tabanlı", 1.14)]),
            ("HotSecret Studio", "Borosilikat Cam Anal Seri", "Çift", "Cam Anal", 1090,
             "Sıfır gözenekli, kayganlaştırıcıyla zahmetsiz kayan ve sıcaklık oyununa uygun el yapımı cam anal tıkaçlar.",
             [("Cam Plug S", "8.5×2.8 cm · Şeffaf", 0.78), ("Cam Plug M", "10×3.4 cm · Spiral", 0.96),
              ("Cam Plug L", "12×4.1 cm · Dolgun", 1.18), ("Cam Halka Saplı M", "9.5×3.3 cm · Kolay çekiş", 1.02),
              ("Cam Kalp Tabanlı S", "8×2.9 cm · Pembe cam", 0.92), ("Cam Boğumlu Anal", "13×3.2 cm · 4 boğum", 1.08),
              ("Cam Siyah Oniks M", "10×3.5 cm · Siyah cam", 1.12), ("Cam Kavisli Prostat", "11.5×3.2 cm · Ağırlıklı", 1.14),
              ("Cam 3'lü Set (S+M+L)", "3 boy özel kutu", 2.35), ("Cam XL Geniş", "13.5×4.8 cm · İleri seviye", 1.42)]),
            ("HotSecret Care", "Anal Hijyen & Duş Sistemleri", "Çift", "Anal Hijyen", 490,
             "Öncesi hazırlık için hijyenik, yumuşak silikon uçlu manuel ve duş başlığına bağlanan anal temizlik aparatları.",
             [("Klasik Pompa 150 ml", "Yumuşak silikon uç · Siyah", 0.72), ("Büyük Hazne 225 ml", "Tek yönlü valfli", 0.88),
              ("XL Hazne 310 ml", "Derin temizlik · 2 uçlu", 1.04), ("Duş Hortumu Adaptörü", "Standart duş bağlantılı metal", 1.48),
              ("3 Uçlu Metal Duş Seti", "Paslanmaz çelik · 3 başlık", 1.85), ("Otomatik Şarjlı Duş", "3 basınç seviyesi · 350 ml", 2.65),
              ("Seyahat Katlanır 180 ml", "Gizli fermuarlı kılıf", 0.96), ("Sıvı Ölçekli Şeffaf", "250 ml · Dereceli hazne", 0.92),
              ("Silikon İnce Uç Seti", "3 yedek yumuşak uç", 0.65), ("Tam Anal Hazırlık Kiti", "Duş + 150 ml anal jel + plug S", 2.15)]),
        ],
    },
    "Bağlama": {
        "emoji": "⛓️",
        "lines": [
            ("HotSecret Noir", "Deri & Peluş Bilek/Ayak Kelepçeleri", "Çift", "Kelepçe & Sabitleme", 890,
             "Bilekleri tahriş etmeyen yumuşak astarlı, sağlam D-halkalı ve hızlı çözülebilir kilitli BDSM kelepçe serisi.",
             [("Siyah Peluş Bilek", "Yumuşak astar · Çıkarılabilir zincir", 0.72), ("Kırmızı Peluş Bilek", "Ayarlanabilir cırtlı", 0.72),
              ("Hakiki Deri Bilek", "Çift tokalı · Ağır D-halka", 1.28), ("Hakiki Deri Ayak Bileği", "Geniş dolgulu · Çelik halka", 1.36),
              ("Bilek + Ayak 4'lü Set", "Neopren dolgulu tam takım", 1.78), ("Çelik Polis Kelepçesi", "2 anahtarlı + güvenlik mandalı", 0.86),
              ("Kilitli Deri Kelepçe", "Asma kilitli siyah deri", 1.48), ("Saten Bağlama Kurdelesi", "2 metre yumuşak saten · 2'li", 0.58),
              ("Peluş Çapraz Bağlama", "Bilekleri bele sabitleme kayışı", 1.32), ("Lüks Rose Gold Deri", "Siyah deri + rose gold metal", 1.54)]),
            ("HotSecret Noir", "Yatak & Kapı Bağlama Sistemleri", "Çift", "Yatak & Kapı Askıları", 1690,
             "Yatağın altına saniyeler içinde serilen X-tipi sabitleme kayışları ve kapı üstü kelepçeli bağlama sistemleri.",
             [("Yatak Altı X-Kemer", "4 bilek/ayak kelepçeli · Ayarlanabilir", 0.88), ("Deluxe Deri Yatak Seti", "Dolgulu deri · 4 nokta kilidi", 1.28),
              ("Kapı Üstü Çift Askı", "Kapıya zarar vermez · 4 kelepçe", 0.94), ("Hogtie (El-Ayak) Bağlama", "Merkez halkalı 4'lü kayış", 0.82),
              ("Ayırıcı Çubuk (Spreader) 60 cm", "Çelik çubuk + 2 kelepçe", 1.16), ("Ayarlanabilir Spreader 50–80 cm", "Teleskopik metal + 4 kelepçe", 1.44),
              ("Bacak Açma Askısı", "Boyun destekli kadife askı", 0.78), ("Tam Vücut Kemer Kafesi", "Göğüs + bel + bilek bağlantılı", 1.38),
              ("Yatak Başlığı Askısı", "Hızlı kurulum · 2 bileklik", 0.74), ("Pro 12 Parça Yatak Seti", "X-kemer + göz bandı + gag + kırbaç", 1.92)]),
            ("HotSecret Noir", "Shibari & Bondage İpleri", "Çift", "Shibari İp", 490,
             "Düğümü kolay çözülen, cildi yakmayan doğal pamuk ve jüt Shibari bağlama ipleri (farklı uzunluk ve renkler).",
             [("Pamuk İp 5 m · Siyah", "8 mm kalınlık · Başlangıç", 0.74), ("Pamuk İp 10 m · Siyah", "8 mm · Yumuşak bükümlü", 0.98),
              ("Pamuk İp 10 m · Kırmızı", "8 mm · Geleneksel Shibari rengi", 0.98), ("Pamuk İp 10 m · Mor", "8 mm · İpeksi pamuk", 0.98),
              ("Doğal Jüt İp 10 m", "6 mm · Otantik Shibari dokusu", 1.12), ("3'lü Shibari Set (3×10 m)", "30 metre · Siyah/Kırmızı", 2.45),
              ("İpek Dokulu İp 10 m", "10 mm · Ultra yumuşak", 1.18), ("Düğüm Kılavuzlu Set", "2×10 m ip + güvenli makas", 2.15),
              ("Kalın Pamuk 15 m", "10 mm · Tam gövde bağlama", 1.42), ("Parlak Saten İp 8 m", "8 mm · Bordo saten", 0.92)]),
            ("HotSecret Noir", "Kırbaç, Flogger & Paddle (Spanking)", "Çift", "Kırbaç & Paddle", 1090,
             "Hafif gıdıklamadan sert vuruşlara kadar farklı yoğunluklar sunan deri kırbaç, çok püsküllü flogger ve şaplak raketleri.",
             [("Süet Flogger 45 cm", "Yumuşak 30 püskül · Başlangıç", 0.88), ("Hakiki Deri Flogger 55 cm", "Ağır saplı · Dengeli vuruş", 1.32),
              ("Binici Kamçısı (Crop) 60 cm", "Kalp uçlu siyah deri", 0.78), ("Deri Paddle (Raket) 32 cm", "Bir yüz düz, bir yüz peluş", 0.94),
              ("Delikli Sert Paddle 34 cm", "Hava kanallı sert şaplak", 1.06), ("Silikon Esnek Paddle", "30 cm · Kırmızı/Siyah", 0.86),
              ("Örgülü Deri Kamçı 75 cm", "Geleneksel tek kuyruk", 1.24), ("Tüy + Deri Çift Uç", "48 cm · Nazik & sert oyun", 0.98),
              ("Ahşap Lüks Paddle", "35 cm · Cilalı masif ahşap", 1.28), ("3'lü Spanking Seti", "Flogger + paddle + crop", 2.18)]),
            ("HotSecret Noir", "Ağız Topu (Gag) & Yüz Aksesuarları", "Çift", "Ağız Topu & Maske", 790,
             "Nefes almayı engellemeyen hava delikli medikal silikon ağız topları, yüzük gaglar ve kedi/deri maskeler.",
             [("Klasik Silikon Gag 4.2 cm", "Kırmızı top · Siyah deri kayış", 0.82), ("Nefes Delikli Gag 4.5 cm", "Hava kanallı siyah silikon", 0.94),
              ("Yüzük (O-Ring) Gag", "4.0 cm çelik halka · Deri kayış", 1.08), ("Açık Ağız (Spider) Gag", "Ayarlanabilir ağız tutucu", 1.34),
              ("Şişirilebilir Gag", "El pompalı yumuşak silikon", 1.48), ("Dildo Gag (Kısa)", "7 cm yumuşak silikon uçlu", 1.36),
              ("Kedi Deri Maske", "Kulaklı siyah yarım maske", 0.96), ("Tam Yüz Deri Maske", "Fermuarlı göz ve ağız açıklığı", 1.65),
              ("Dantel Göz Maskesi", "Venedik tarzı siyah dantel", 0.58), ("Peluş Göz Bandı", "Işık geçirmez tam karartma", 0.62)]),
            ("HotSecret Noir", "Tasma (Collar) & Kayış Koleksiyonu", "Çift", "Tasma & Kayış", 890,
             "Sahiplenme ve itaat oyunları için paslanmaz zincirli, kilitlenebilir deri ve kadife boyun tasmaları.",
             [("Klasik Deri Tasma + Zincir", "Ayarlanabilir · 110 cm zincir", 0.94), ("Kırmızı Kadife Tasma", "Yumuşak astar + ince zincir", 0.86),
              ("Kilitli Deri Tasma", "Asma kilit + 2 anahtar dahil", 1.24), ("O-Halkalı Choker", "Şık günlük/fantezi siyah deri", 0.74),
              ("Çivili Punk Tasma", "Metal zımbalı + 100 cm kayış", 1.12), ("Dantel & Kurdele Tasma", "Zarif siyah dantel + zil", 0.68),
              ("Rose Gold Zincirli Tasma", "Siyah hakiki deri + rose metal", 1.32), ("Erkek Geniş Deri Tasma", "4 cm en · Kalın zincirli", 1.28),
              ("Tasma + Bilek Bağlantılı", "Boyun ve bilekleri birleştiren", 1.54), ("Çift Tasma Seti (2'li)", "Eşleşen siyah/kırmızı set", 1.62)]),
            ("HotSecret Noir", "Meme Ucu Kıskacı & Duyusal Oyunlar", "Çift", "Duyusal & Kıskaç", 690,
             "Ayarlanabilir baskı vidalı meme ucu kıskaçları, Wartenberg çarkı, soğuk/sıcak oyun ve düşük ısılı fantezi mumları.",
             [("Vidalı Kıskaç + Zincir", "Silikon uçlu ayarlanabilir baskı", 0.78), ("Çanlı & Püsküllü Kıskaç", "Hareketle ses çıkaran zarif set", 0.88),
              ("Ağırlıklı Kıskaç", "Ekstra çekişli metal ağırlık", 1.06), ("Manyetik Kıskaç Seti", "Güçlü neodyum mıknatıslı", 0.96),
              ("Wartenberg Duyusal Çark", "Paslanmaz çelik 18 cm", 0.82), ("Düşük Isılı Masaj Mumu", "45°C cildi yakmayan vanilya", 0.74),
              ("3'lü Fantezi Mum Seti", "Siyah/Kırmızı/Mor · 46°C", 1.35), ("Devekuşu Tüyü Gıdıklayıcı", "32 cm · Duyusal ön sevişme", 0.68),
              ("Buz & Sıcak Metal Çubuk", "22 cm · Sıcaklık kontrastı", 1.24), ("Duyusal Keşif Kutusu", "Göz bandı + tüy + çark + mum", 1.65)]),
            ("HotSecret Noir", "Deri Vücut Harness (Kemer) — Kadın", "Kadın", "Kadın Harness", 1290,
             "İç çamaşırı üstüne veya çıplak tene giyilen, tüm vücut hatlarını vurgulayan ayarlanabilir deri harness tasarımları.",
             [("Göğüs Pentagram Harness", "Ayarlanabilir siyah deri", 0.82), ("Tam Vücut Kafes Harness", "Göğüs + bel + bacak", 1.24),
              ("Bacak Jartiyer Harness", "Çift bacak halkalı deri", 0.78), ("Kalp Halkalı Göğüs", "Kırmızı/Siyah deri detay", 0.88),
              ("Zincirli Omuz Harness", "Metal zincir + deri kayış", 1.16), ("Korse Bel Harness", "Geniş tokalı bel vurgulu", 1.08),
              ("Elastik Bant Kafes", "XS–XL esnek vücut bandı", 0.74), ("D-Halkalı Bağlama Harness", "Kelepçe takılabilir omuz/bel", 1.32),
              ("Kırmızı Rugan Harness", "Parlak kırmızı gövde seti", 1.18), ("Lüks Hakiki Deri Set", "Göğüs + tasma + bacak", 1.72)]),
            ("HotSecret Noir", "Erkek BDSM Harness & Kemer", "Erkek", "Erkek BDSM", 1390,
             "Erkek gövde yapısına özel omuz/göğüs harnessları, deri bileklikler, penis/testis bağlama kemerleri.",
             [("Klasik Bulldog Harness", "Siyah deri göğüs + omuz", 1.04), ("H-Form Geniş Harness", "Kalın 3.5 cm deri şeritler", 1.18),
              ("Elastik Spor Harness", "Esnek siyah/kırmızı şerit", 0.78), ("Tam Gövde + Jock Harness", "Omuzdan bele tam set", 1.46),
              ("Deri Testis Kemeri (Ball Stretcher)", "3 çıtçıtlı ayarlanabilir", 0.68), ("Ağırlıklı Çelik Halka", "320 g manyetik kilitli", 1.38),
              ("Silikon Kafes (Chastity) S", "Kilitli · 4 farklı taban halkası", 0.96), ("Çelik Kafes (Chastity) M", "Paslanmaz çelik · 5 halka", 1.54),
              ("Deri Penis Bağlama", "Ayarlanabilir kemerli", 0.82), ("Erkek Dominasyon Seti", "Harness + bileklik + tasma", 1.82)]),
            ("HotSecret Noir", "Komple BDSM Fantezi Setleri", "Çift", "BDSM Setleri", 2190,
             "Tek kutuda uyumlu kelepçe, göz bandı, kırbaç, tasma ve fantezi aksesuarlarını sunan hediyelik BDSM setleri.",
             [("Başlangıç 5 Parça Set", "Kelepçe + göz bandı + tüy + ip + kırbaç", 0.68), ("Klasik 10 Parça Siyah", "Bilek/ayak kelepçe + gag + tasma + kırbaç", 1.00),
              ("Tutkulu Kırmızı 10 Parça", "Kırmızı deri detaylı tam set", 1.04), ("Yatak Bağlamalı 12 Parça", "X-kemer + 4 kelepçe + aksesuarlar", 1.34),
              ("Deluxe 18 Parça Valiz", "Kilitli taşıma çantasında komple set", 1.88), ("Fifty Shades Tarzı Set", "Saten bağ + maske + paddle + mum", 1.16),
              ("Dominatrix Pro 15 Parça", "Korse harness + flogger + gag + tasma", 1.72), ("Çift Rol Yapma 8 Parça", "İki kişilik görev kartlı set", 0.94),
              ("Lüks Hakiki Deri 7 Parça", "El işçiliği siyah hakiki deri", 2.25), ("Seyahat Gizli 6 Parça", "Fermuarlı mat çantada", 0.82)]),
        ],
    },
    "İç Çamaşırı": {
        "emoji": "🖤",
        "lines": [
            ("Obsessive", "Lüks Dantel Babydoll & Gecelik", "Kadın", "Babydoll & Gecelik", 1290,
             "İnce Fransız danteli, tül etek kesimi ve uyumlu tangasıyla zarif ve çekici gecelik koleksiyonu.",
             [("Siyah Tül Babydoll (S/M)", "Sırt dekolteli + tanga dahil", 0.94), ("Siyah Tül Babydoll (L/XL)", "Sırt dekolteli + tanga dahil", 0.94),
              ("Kırmızı Dantel Babydoll (S/M)", "Derin V yaka + kurdele", 0.98), ("Bordo Saten Gecelik (S/M)", "Yırtmaçlı ipek dokulu", 1.12),
              ("Bordo Saten Gecelik (L/XL)", "Yırtmaçlı ipek dokulu", 1.12), ("Beyaz Gelin Babydoll (S/M)", "İnci askılı transparan tül", 1.08),
              ("Zümrüt Dantel Gecelik (S/M)", "Göğüs altı bağcıklı", 1.04), ("Açık Göğüslü Babydoll (S/M)", "Balenli cesur kesim", 1.16),
              ("Saten Sabahlık + Gecelik Set", "2 parça dantel manşetli", 1.48), ("Büyük Beden Dantel (2XL/3XL)", "Esnek toparlayıcı kesim", 1.10)]),
            ("HotSecret Privé", "Jartiyer & Çorap Takımları", "Kadın", "Jartiyer Takımı", 1390,
             "Balenli dantel sütyen, 4 klipsli jartiyer kemeri ve tangadan oluşan tam takım iç çamaşırı setleri.",
             [("Klasik Siyah 3'lü (S/M)", "Sütyen + jartiyer + tanga", 0.96), ("Klasik Siyah 3'lü (L/XL)", "Sütyen + jartiyer + tanga", 0.96),
              ("Kırmızı Dantel 4'lü (S/M)", "Jartiyer çorabı dahil 4 parça", 1.12), ("Bordo Kadife & Dantel (S/M)", "Kışkırtıcı yüksek bel jartiyer", 1.18),
              ("Beyaz Dantel 3'lü (S/M)", "İnce çiçek işlemeli", 0.98), ("Zincir Detaylı Siyah (S/M)", "Altın zincir askılı", 1.24),
              ("Açık Ağlı Jartiyer Set (S/M)", "Crotchless tanga + jartiyer", 1.14), ("Dantel Dikişli Jartiyer Çorabı", "Siyah silikon bantlı (Tek)", 0.34),
              ("File Jartiyer Çorabı Kırmızı", "Geniş gözenekli silikonlu", 0.36), ("Lüks 5 Parça Kutu Seti", "Takım + çorap + göz bandı", 1.44)]),
            ("HotSecret Privé", "Vücut Çorabı (Bodystocking)", "Kadın", "Vücut Çorabı", 690,
             "Tek beden (XS–XL) süper esnek yapısıyla tüm vücudu saran, açık ağ detaylı file ve dantel vücut çorapları.",
             [("Klasik Siyah File (Açık Ağ)", "Tam vücut · Omuzdan ayağa", 0.88), ("Kırmızı Çiçek Dantelli", "Açık ağ · Uzun kollu", 0.96),
              ("Sırtı Bağcıklı Siyah", "Yüksek esneklik · Jartiyer görünümlü", 1.04), ("Taşlı Parıltılı File", "Kristal taş işlemeli siyah", 1.28),
              ("Mor Transparan Dantel", "Derin dekolteli kesim", 0.94), ("Beyaz File Bodystocking", "Çift askılı açık ağ", 0.90),
              ("Büyük Beden File (XL–3XL)", "Ekstra esnek örgü", 1.06), ("Eldivenli Tam Vücut", "Parmaksız eldiven + vücut", 1.12),
              ("Neon Pembe File", "Cesur kesim · Tek beden", 0.96), ("2'li Sürpriz File Paketi", "Siyah + kırmızı 2 model", 1.54)]),
            ("HotSecret Noir", "Korse & Büstiyer Koleksiyonu", "Kadın", "Korse & Büstiyer", 1690,
             "Sırtı bağcıklı, esnek balenli ve beli incelten dantel, saten ve rugan korse büstiyer tasarımları.",
             [("Siyah Dantel Büstiyer (S/M)", "Balenli + jartiyer askılı", 0.96), ("Siyah Dantel Büstiyer (L/XL)", "Balenli + jartiyer askılı", 0.96),
              ("Kırmızı Saten Korse (S/M)", "Sırtı kurdele bağcıklı", 1.08), ("Siyah Deri/Rugan Korse (S/M)", "Önden metal kancalı", 1.24),
              ("Siyah Deri/Rugan Korse (L/XL)", "Önden metal kancalı", 1.24), ("Transparan Tül Korse (S/M)", "İnce dikey balenli", 1.02),
              ("Underbust (Göğüs Altı) Korse", "Bel şekillendirici siyah deri", 1.16), ("Bordo Brokar Korse (S/M)", "Gotik desenli bağcıklı", 1.22),
              ("Beyaz Dantel Büstiyer (S/M)", "Çıkarılabilir askılı", 0.98), ("BDSM Tokalı Deri Korse", "Ön kemer tokalı + tanga", 1.38)]),
            ("HotSecret Studio", "Açık Ağ (Crotchless) & Tanga", "Kadın", "Tanga & Külot", 490,
             "Çıkarmaya gerek bırakmayan açık ağlı, incili veya fermuarlı cesur tanga ve dantel külot modelleri.",
             [("Siyah Dantel Açık Tanga (S/M)", "Kurdele detaylı", 0.78), ("Kırmızı İncili Tanga (S/M)", "Masaj etkili inci şeritli", 0.92),
              ("Fermuarlı Siyah Tanga (S/M)", "Önden arkaya tam fermuar", 1.04), ("Bantlı Kafes Tanga (S/M)", "Çoklu elastik şeritli", 0.84),
              ("Siyah Tül G-String (L/XL)", "Ultra ince kenarlı", 0.72), ("3'lü Dantel Tanga Paketi", "Siyah/Kırmızı/Beyaz", 1.58),
              ("Açık Arkalı Şort Külot", "Dantel kalça kesimli", 0.96), ("Vibratör Cepli Tanga", "Mini bullet uyumlu iç cep", 1.12),
              ("Rugan Parlak Tanga", "Islak görünümlü siyah", 0.98), ("Taşlı Zincir Tanga", "Ayarlanabilir metal yan şerit", 1.18)]),
            ("HotSecret Privé", "Fantezi Rol Yapma Kostümleri", "Kadın", "Fantezi Kostüm", 1490,
             "Özel gecelere renk katan tam aksesuarlı rol yapma kostümleri (S/M ve L/XL esnek beden seçenekleriyle).",
             [("Fransız Hizmetçi Kostümü (S/M)", "Önlük + dantel taç + tanga", 1.02), ("Fransız Hizmetçi Kostümü (L/XL)", "Önlük + dantel taç + tanga", 1.02),
              ("Hemşire Fantezi Kostümü (S/M)", "Mini elbise + kep + tanga", 0.96), ("Sekreter & Ofis Seti (S/M)", "Crop gömlek + mini etek + kravat", 1.08),
              ("Polis Memuru Kostümü (S/M)", "Fermuarlı tulum + şapka + kemer", 1.24), ("Tavşan Kız Kostümü (S/M)", "Kadife body + kulak + kuyruk", 1.14),
              ("Okul / Ekose Etek Seti (S/M)", "Bağlamalı bluz + pileli etek", 0.94), ("Kedi Kız Lateks Tulum (S/M)", "Parlak siyah + kedi kulak", 1.32),
              ("Hostes Kostümü (S/M)", "Lacivert mini elbise + fular + şapka", 1.12), ("Şeytan / Melek Çift Seçenek", "Kırmızı tül body + boynuz taç", 1.06)]),
            ("HotSecret Noir", "Lateks & Islak Görünümlü (Wetlook)", "Kadın", "Lateks & Deri", 1790,
             "Vücuda ikinci ten gibi oturan parlak wetlook ve esnek suni deri body, mini elbise ve tulum tasarımları.",
             [("Fermuarlı Wetlook Body (S/M)", "Önden tam fermuarlı siyah", 0.96), ("Fermuarlı Wetlook Body (L/XL)", "Önden tam fermuarlı siyah", 0.96),
              ("Mini Deri Elbise (S/M)", "Sırtı çapraz bağcıklı", 1.14), ("Açık Göğüslü Lateks Body", "Parlak siyah · Balenli", 1.08),
              ("Kırmızı Rugan Mini Elbise", "Derin dekolteli parlak", 1.18), ("Tam Boy Catsuit Tulum (S/M)", "Çift yönlü fermuarlı", 1.48),
              ("Deri Mini Etek + Crop Set", "Zımba detaylı 2 parça", 1.12), ("Islak Görünümlü Tayt", "Yüksek bel parlak siyah", 0.88),
              ("Deri Eldiven + Çorap Seti", "Dirsek üstü parlak eldiven", 0.72), ("Omuz Açık Deri Büstiyer", "Kemer tokalı siyah", 1.04)]),
            ("HotSecret Studio", "Bralet & Transparan Teddy Body", "Kadın", "Teddy & Body", 1090,
             "Dantel kesimli, göğüs ve bel dekolteli şık tek parça teddy ve bralet takımları.",
             [("Siyah Dantel Teddy (S/M)", "Derin V yaka · Çıtçıtlı", 0.94), ("Siyah Dantel Teddy (L/XL)", "Derin V yaka · Çıtçıtlı", 0.94),
              ("Kırmızı Tül Teddy (S/M)", "Çapraz sırt askılı", 0.98), ("Zümrüt Dantel Bralet Takım", "Üçgen bralet + yüksek bel tanga", 0.92),
              ("Şampanya Saten Teddy", "İnce askılı yumuşak parlak", 1.06), ("Açık Sırtlı Tül Body", "İnce file + çiçek nakış", 1.02),
              ("Mor Kadife Bralet Set", "Yumuşak kadife 2 parça", 0.96), ("Siyah Kafes Bralet Takım", "Çoklu şeritli bralet + tanga", 1.04),
              ("Beyaz Dantel Teddy", "Şeffaf tül + dantel", 0.94), ("Altın Detaylı Siyah Body", "Metal halkalı bel kesimi", 1.16)]),
            ("HotSecret Men", "Erkek Jockstrap & Fantezi Boxer", "Erkek", "Erkek İç Çamaşırı", 690,
             "Nefes alan transparan file, parlak wetlook ve sportif jockstrap kesimli modern erkek fantezi iç çamaşırları.",
             [("Siyah File Jockstrap (M/L)", "Geniş elastik bel bantlı", 0.84), ("Siyah File Jockstrap (XL)", "Geniş elastik bel bantlı", 0.84),
              ("Kırmızı Spor Jockstrap (M/L)", "Pamuk-elastan destekli", 0.88), ("Transparan Tül Boxer (M/L)", "Ultra ince siyah file", 0.92),
              ("Transparan Tül Boxer (XL)", "Ultra ince siyah file", 0.92), ("Wetlook Parlak Slip (M/L)", "Islak görünümlü siyah", 0.96),
              ("Önü Fermuarlı Boxer (M/L)", "Pratik açılır fermuarlı", 1.12), ("Deri Görünümlü Jockstrap", "Metal halkalı siyah", 1.18),
              ("Erkek Tanga (G-String) 2'li", "Siyah + lacivert modal", 0.94), ("3'lü Erkek Fantezi Paketi", "Boxer + jockstrap + file slip", 1.85)]),
            ("HotSecret Men", "Erkek Body, File Atlet & Kostüm", "Erkek", "Erkek Fantezi", 1190,
             "Atletik hatları vurgulayan erkek file üstler, tek parça singlet bodyler ve çift gecelerine özel erkek kostümleri.",
             [("Siyah File Atlet (M/L)", "Esnek transparan örgü", 0.72), ("Siyah File Atlet (XL)", "Esnek transparan örgü", 0.72),
              ("Erkek Güreşçi Singlet Body", "Derin kesimli siyah elastan", 0.96), ("Wetlook Erkek Body", "Önden fermuarlı parlak", 1.18),
              ("Saten Erkek Sabahlık", "Kuşaklı şık siyah saten", 1.38), ("İpek Dokulu Erkek Şort", "Rahat kesim bordo saten", 0.78),
              ("Erkek Kaptan / Polis Seti", "Şapka + kemer + fantezi slip", 1.14), ("Açık Arkalı Erkek Boxer", "Cesur kesim siyah", 0.84),
              ("Dantel Erkek Boxer (M/L)", "Esnek siyah çiçek dantel", 0.88), ("Çift Uyumlu Saten Takım", "Kadın + erkek siyah saten", 1.92)]),
        ],
    },
    "Yağlayıcı": {
        "emoji": "💧",
        "lines": [
            ("pjur", "Alman Medikal Silikon Bazlı Seri", "Çift", "Silikon Bazlı", 990,
             "Kurumayan, su altında bile etkisini koruyan, tek damlasıyla uzun süreli ipeksi kayganlık sunan Alman silikon jelleri.",
             [("Original 30 ml (Cep)", "30 ml · Seyahat boy", 0.54), ("Original 100 ml", "100 ml · Klasik çok amaçlı", 1.00),
              ("Original 250 ml", "250 ml · Ekonomik boy", 1.85), ("Original 500 ml (Pompalı)", "500 ml · Büyük şişe", 2.95),
              ("Woman 100 ml", "100 ml · Hassas ciltlere özel", 1.04), ("Back Door Anal 100 ml", "100 ml · Yoğun anal formül", 1.12),
              ("Back Door Anal 250 ml", "250 ml · Yoğun anal büyük", 1.98), ("Analyse Me 100 ml", "100 ml · Jojoba özlü", 1.14),
              ("Light 100 ml", "100 ml · Hafif doku", 0.98), ("Superhero 100 ml", "100 ml · Erkek geciktirici etkili", 1.18)]),
            ("Durex", "Play Su Bazlı Kayganlaştırıcılar", "Çift", "Su Bazlı", 390,
             "Prezervatif ve tüm silikon oyuncaklarla %100 uyumlu, kolay yıkanan, yapışkanlık bırakmayan su bazlı jeller.",
             [("Feel Klasik 50 ml", "50 ml · Hafif ve doğal", 0.84), ("Feel Klasik 100 ml", "100 ml · Standart şişe", 1.12),
              ("Aloe Vera 200 ml", "200 ml · Masaj + kayganlaştırıcı", 1.58), ("Ylang Ylang 200 ml", "200 ml · Afrodizyak masaj", 1.62),
              ("Çilek Aromalı 50 ml", "50 ml · Şekersiz yenilebilir", 0.92), ("Kiraz Aromalı 50 ml", "50 ml · Tatlı aroma", 0.92),
              ("Isıtıcı (Warming) 50 ml", "50 ml · Sıcaklık hissi", 0.98), ("Serinletici (Tingle) 50 ml", "50 ml · Ferahlatıcı", 0.98),
              ("Naturals %100 Doğal 100 ml", "100 ml · Prebiyotik pH dengeli", 1.38), ("Intense Orgazm Jeli 10 ml", "10 ml · Klitoral uyarıcı", 1.48)]),
            ("System JO", "H2O & Hibrit Profesyonel Seri", "Çift", "Hibrit & Su Bazlı", 790,
             "ABD üretimi medikal sınıf, silikon yumuşaklığını su bazlı temizlikle birleştiren hibrit ve H2O jeller.",
             [("H2O Original 60 ml", "60 ml · Uzun ömürlü su bazlı", 0.72), ("H2O Original 120 ml", "120 ml · Oyuncak uyumlu", 1.00),
              ("H2O Original 240 ml", "240 ml · Aile/ekonomik boy", 1.62), ("H2O Cooling 120 ml", "120 ml · Mentolsüz serinlik", 1.08),
              ("H2O Warming 120 ml", "120 ml · Nazik ısıtma", 1.08), ("Gelato Tiramisu 30 ml", "30 ml · Yenilebilir tatlı", 0.68),
              ("Gelato Tuzlu Karamel 30 ml", "30 ml · Oral zevk jeli", 0.68), ("Hibrit Classic 120 ml", "120 ml · Su + silikon karışım", 1.24),
              ("Agape Hassas 120 ml", "120 ml · Gliserinsiz pH dengeli", 1.16), ("H2O Anal 120 ml", "120 ml · Ekstra yoğun kıvam", 1.14)]),
            ("HotSecret Care", "Anal Özel Yoğun & Rahatlatıcı", "Çift", "Anal Kayganlaştırıcı", 690,
             "Anal ilişki ve büyük boy oyuncaklar için ekstra kıvamlı, akmayan ve uzun süre kuruma yapmayan özel jeller.",
             [("Anal Su Bazlı 100 ml", "100 ml · Tüm oyuncaklara uygun", 0.86), ("Anal Su Bazlı 250 ml", "250 ml · Pompalı şişe", 1.48),
              ("Anal Rahatlatıcı 100 ml", "100 ml · Papatya & karanfil özlü", 1.04), ("Anal Silikon 100 ml", "100 ml · Ultra uzun kayganlık", 1.24),
              ("Anal Hibrit 150 ml", "150 ml · Kremsi yoğun doku", 1.28), ("Anal Jel 500 ml (XL)", "500 ml · Büyük boy pompalı", 2.15),
              ("Anal Isıtıcı 100 ml", "100 ml · Ilık gevşetici etki", 1.06), ("Anal Şırınga Aplikatörlü", "100 ml + 2 hijyenik aplikatör", 1.18),
              ("Anal Doğal Organik 100 ml", "100 ml · Paraben/gliserin yok", 1.14), ("Anal Başlangıç Seti", "100 ml jel + 50 ml temizleyici", 1.38)]),
            ("HotSecret Care", "Yenilebilir Oral & Aromalı Jeller", "Çift", "Oral & Aromalı", 450,
             "Şekersiz, yapışkanlık bırakmayan ve oral zevki artıran yoğun meyve/tatlı aromalı su bazlı jeller.",
             [("Çilek & Şampanya 100 ml", "100 ml · Tatlı köpüklü aroma", 0.96), ("Belçika Çikolatası 100 ml", "100 ml · Yoğun kakao", 1.02),
              ("Vanilya & Karamel 100 ml", "100 ml · Sıcak tatlı nota", 0.98), ("Tropikal Mango 100 ml", "100 ml · Ferah egzotik", 0.94),
              ("Karpuz Ferahlığı 100 ml", "100 ml · Hafif serinletici", 0.94), ("Böğürtlen 100 ml", "100 ml · Meyvemsi", 0.96),
              ("Şeftali 100 ml", "100 ml · İpeksi tat", 0.94), ("Nane & Çikolata 100 ml", "100 ml · Hafif karıncalanma", 1.06),
              ("3'lü Oral Keşif Seti", "3×50 ml Çilek/Çikolata/Vanilya", 1.54), ("Oral Boğaz Rahatlatıcı", "50 ml · Nane-meyve sprey", 1.18)]),
            ("HotSecret Care", "Isıtıcı & Uyarıcı Etkili Jeller", "Kadın", "Uyarıcı & Isıtıcı", 590,
             "Kan dolaşımını hızlandırarak dokunma hassasiyetini ve hazzı artıran ısıtıcı, karıncalandırıcı ve klitoral damlalar.",
             [("Klitoral Uyarıcı Serum 30 ml", "30 ml · Hızlı etki", 1.04), ("Yoğun Isıtıcı Jel 100 ml", "100 ml · Nefesle artan sıcaklık", 0.92),
              ("Buz & Ateş Çift Etki 100 ml", "100 ml · Sıcak + serin dalga", 1.08), ("G-Noktası Hassasiyet Kremi", "30 ml · Yoğunlaştırıcı", 1.16),
              ("Orgazm Damlası 15 ml", "15 ml · Doğal bitki özlü", 1.12), ("Karıncalandırıcı Jel 50 ml", "50 ml · Hafif titreşim hissi", 0.96),
              ("Çiftler İçin 2'li Set", "Kadın uyarıcı + erkek geciktirici", 1.65), ("Zencefil & Tarçın Isıtıcı", "100 ml · Doğal sıcaklık", 0.98),
              ("Pompalı Isıtıcı 200 ml", "200 ml · Uzun süreli", 1.44), ("Hassas Cilt Uyarıcı 50 ml", "50 ml · Alkol/paraben içermez", 1.02)]),
            ("HotSecret Spa", "Erotik & Afrodizyak Masaj Yağları", "Çift", "Masaj Yağları", 650,
             "Cildi besleyen, yağlı kalıntı bırakmayan doğal badem/jojoba bazlı sıcak masaj ve Nuru jelleri.",
             [("Ylang Ylang & Yasemin 200 ml", "200 ml · Egzotik çiçek kokulu", 0.96), ("Sandal Ağacı & Misk 200 ml", "200 ml · Sıcak odunsu", 1.02),
              ("Yenilebilir Çilek Masaj 150 ml", "150 ml · Öpülebilir masaj yağı", 0.92), ("Isıtıcı Vanilya Masaj 150 ml", "150 ml · Üfleyince ısınır", 0.98),
              ("Orijinal Nuru Jeli 250 ml", "250 ml · Deniz yosunu özlü", 1.38), ("Orijinal Nuru Jeli 500 ml", "500 ml · Tam vücut kayganlık", 2.15),
              ("Nuru Tozu (10 Litre)", "Suyla karışan konsantre", 1.65), ("Masaj Mumu 120 g · Amber", "Erince sıcak masaj yağı olur", 1.14),
              ("Masaj Mumu 120 g · Gül", "Shea yağı + E vitamini", 1.14), ("Spa Çift Masaj Kutusu", "200 ml yağ + mum + tüy", 1.78)]),
            ("Okey & Klasik", "Günlük Ekonomik Su Bazlı Seri", "Çift", "Günlük Su Bazlı", 320,
             "Her zaman el altında bulundurmak için pratik, kokusuz ve hassas cilt dostu günlük kayganlaştırıcılar.",
             [("Nirvana Klasik 100 ml", "100 ml · Kokusuz su bazlı", 0.92), ("Nirvana Çilek 100 ml", "100 ml · Meyveli", 0.96),
              ("Nirvana Masaj 200 ml", "200 ml · 2'si 1 arada", 1.48), ("Pure Doğal 100 ml", "100 ml · Şeffaf ve hafif", 0.98),
              ("Büyük Boy Ekonomik 250 ml", "250 ml · Pompalı su bazlı", 1.54), ("Dev Boy 500 ml", "500 ml · Uzun ömürlü", 2.25),
              ("Tek Kullanımlık 10'lu Saşe", "10×5 ml · Çanta/seyahat", 0.88), ("Aloe Hassas 150 ml", "150 ml · Yatıştırıcı", 1.18),
              ("Krem Dokulu 150 ml", "150 ml · Beyaz ipeksi", 1.24), ("Ikili Avantaj 2×100 ml", "2 adet 100 ml su bazlı", 1.64)]),
            ("HotSecret Care", "Organik & pH Dengeli Medikal Seri", "Kadın", "Organik & Doğal", 750,
             "Jinekolojik testli, gliserinsiz, parabensiz ve hassas flora ile uyumlu organik sertifikalı kayganlaştırıcılar.",
             [("Organik Aloe 100 ml", "100 ml · %99 doğal içerik", 0.96), ("Organik Aloe 200 ml", "200 ml · Pompalı şişe", 1.54),
              ("Hyaluronik Nemlendirici 75 ml", "75 ml · Ekstra nem desteği", 1.12), ("Vegan Su Bazlı 100 ml", "100 ml · Parfümsüz", 0.92),
              ("Laktik Asit pH 4.2 100 ml", "100 ml · Flora dostu", 1.06), ("Hamilelik & Hassas Dönem", "100 ml · Ultra saf", 1.08),
              ("Doğurganlık Dostu Jel 75 ml", "75 ml · İzotonik formül", 1.38), ("Papatya Özlü 150 ml", "150 ml · Tahriş önleyici", 1.18),
              ("Hindistan Cevizi Özlü 100 ml", "100 ml · Doğal ipeksi", 1.04), ("Biyo-Jel Seyahat 50 ml", "50 ml · Kabin boy", 0.68)]),
            ("HotSecret Care", "Oyuncak Temizleyici & Bakım", "Çift", "Temizlik & Bakım", 420,
             "Silikon, TPE, cam ve metal oyuncakların ömrünü uzatan alkolsüz antibakteriyel sprey ve yenileme pudraları.",
             [("Antibakteriyel Sprey 100 ml", "Alkolsüz · Silikon dostu", 0.86), ("Antibakteriyel Sprey 200 ml", "200 ml · Ekonomik boy", 1.32),
              ("Köpük Temizleyici 150 ml", "Durulaması kolay köpük", 1.14), ("TPE Yenileme Pudrası 100 g", "Mısır nişastası · Yapışmayı önler", 0.78),
              ("Hijyenik Mendil 20'li", "Seyahat tipi tekli mendiller", 0.72), ("UV Sterilizasyon Çantası", "USB LED sterilize edici", 3.45),
              ("Kurutma Çubuğu (2'li)", "Mastürbatör içi nem emici", 0.84), ("Saten Saklama Kesesi (3'lü)", "S/M/L gizli torbalar", 0.76),
              ("Lüks Bakım Seti", "200 ml sprey + pudra + kese", 1.92), ("Mastürbatör Özel Jel 200 ml", "TPE dostu ekstra kaygan", 1.28)]),
        ],
    },
    "Cinsel Sağlık": {
        "emoji": "🛡️",
        "lines": [
            ("Durex", "Prezervatif Koleksiyonu", "Erkek", "Prezervatif", 340,
             "Elektronik testli, doğal lateks veya lateksiz, farklı incelik ve dokularda güvenilir prezervatif paketleri.",
             [("Invisible Ultra İnce (10'lu)", "Ultra ince his · 52 mm", 1.04), ("Invisible Ultra İnce (20'li)", "Ekonomik 20'li paket", 1.85),
              ("Yok Ötesi (12'li)", "Ekstra kayganlaştırıcılı", 1.08), ("Maraton Geciktiricili (12'li)", "%5 benzokainli", 1.14),
              ("Maraton Geciktiricili (20'li)", "Büyük 20'li paket", 1.92), ("Tırtıklı & Kabartmalı (12'li)", "Partner uyarım dokulu", 1.06),
              ("XL Büyük Boy (12'li)", "56 mm geniş konfor", 1.12), ("Real Feel Lateksiz (10'lu)", "Poliizopren · Alerji dostu", 1.34),
              ("Intense Uyarıcı (10'lu)", "Tırtıklı + ısıtıcı/serinletici jel", 1.18), ("Klasik Ekonomik (30'lu)", "30 adet standart paket", 2.35)]),
            ("Okey", "Prezervatif Çeşitleri", "Erkek", "Prezervatif", 280,
             "Türkiye'nin klasik tercihi; sıfır, rüya, rötar, tırtıklı ve büyük boy seçenekleriyle hijyenik paketler.",
             [("Zero Ultra İnce (10'lu)", "Ekstra ince doku", 0.96), ("Zero Ultra İnce (20'li)", "Ekonomik 20'li", 1.72),
              ("Rötar Geciktirici (10'lu)", "Geciktirici kremli", 1.02), ("Rötar Geciktirici (20'li)", "20'li avantaj paketi", 1.82),
              ("Tırtıklı (10'lu)", "Kabartmalı uyarım", 0.96), ("His/Nirvana (10'lu)", "Afrodizyak etkili jel", 1.10),
              ("XL Büyük Boy (10'lu)", "56 mm geniş boy", 1.04), ("Çilek Aromalı (10'lu)", "Oral uyumlu aroma", 0.98),
              ("Klasik (20'li)", "Standart güvenli koruma", 1.54), ("45'li Karışık Dev Kutu", "Zero + Rötar + Tırtıklı", 3.15)]),
            ("My.Size PRO", "Kişiye Özel Ölçülü Prezervatif", "Erkek", "Ölçülü Prezervatif", 460,
             "Tam uyum ve maksimum konfor için 45 mm'den 72 mm'ye kadar milimetrik genişlikte Alman prezervatif serisi.",
             [("47 mm Dar Boy (10'lu)", "Sıkı oturuş · 10 adet", 0.96), ("49 mm Slim (10'lu)", "İnce yapı · 10 adet", 0.96),
              ("53 mm Standart (10'lu)", "Klasik ölçü · 10 adet", 0.96), ("57 mm Geniş (10'lu)", "Rahat kesim · 10 adet", 1.00),
              ("60 mm XL (10'lu)", "Büyük boy · 10 adet", 1.04), ("64 mm XXL (10'lu)", "Ekstra geniş · 10 adet", 1.08),
              ("69 mm XXXL (10'lu)", "Ultra geniş · 10 adet", 1.14), ("72 mm King (10'lu)", "En geniş seri · 10 adet", 1.22),
              ("57 mm (36'lı Kutu)", "Ekonomik büyük kutu", 2.65), ("64 mm (36'lı Kutu)", "Ekonomik büyük kutu", 2.75)]),
            ("HotSecret Men", "Erkek Geciktirici Sprey & Kremler", "Erkek", "Geciktirici & Performans", 590,
             "İlişki öncesi uygulanan, dermatolojik testli ve hissi tamamen kaybetmeden süreyi uzatan sprey, krem ve mendiller.",
             [("Klasik Sprey 15 ml", "E vitaminli hızlı etki", 0.84), ("Pro Sprey 45 ml", "Uzun ömürlü büyük şişe", 1.28),
              ("Bitkisel Geciktirici Krem", "50 ml · Karanfil & nane özlü", 0.96), ("Geciktirici Mendil (12'li)", "Tek kullanımlık gizli paket", 0.92),
              ("Geciktirici Jel 100 ml", "Kayganlaştırıcı + geciktirici", 1.12), ("Stud 100 Tarzı 12 g", "Klasik dozajlı sprey", 1.18),
              ("Oral Uyumlu Sprey 20 ml", "Tatsız ve kokusuz formül", 1.24), ("Hassas Cilt Kremi 30 ml", "Alkolsüz yatıştırıcı", 1.04),
              ("Çift Etki Jel 75 ml", "Sertlik + süre desteği", 1.22), ("Performans Paketi", "Sprey + 10'lu ultra ince prezervatif", 1.48)]),
            ("LELO & Intimina", "Kegel & Pelvik Taban Topları", "Kadın", "Pelvik & Kegel", 1290,
             "Pelvik kasları güçlendirmeye ve hassasiyeti artırmaya yardımcı medikal silikon ağırlıklı Kegel eğitim topları.",
             [("Tekli Başlangıç 28 g", "3.4 cm · Hafif giriş", 0.72), ("Tekli Orta 38 g", "3.6 cm · Günlük egzersiz", 0.78),
              ("Tekli İleri 48 g", "3.6 cm · Yüksek ağırlık", 0.84), ("Çiftli Klasik 60 g", "2×30 g · İp çekmeli silikon", 0.96),
              ("Çiftli Ağır 85 g", "2×42 g · İleri seviye", 1.08), ("3'lü Aşamalı Kegel Seti", "28 g + 38 g + 48 g tam program", 1.54),
              ("6'lı Değişebilir Ağırlık", "25 g–115 g kombine set", 1.88), ("Akıllı Bluetooth Kegel", "Uygulama ile egzersiz takibi", 2.95),
              ("Titreşimli Kegel Topu", "7 modlu şarjlı pelvik top", 1.48), ("Altın Ağırlıklı Lüks", "75 g · Kadife keseli", 1.32)]),
            ("HotSecret Parfüm", "Feromon Parfüm & Afrodizyak", "Çift", "Feromon & Koku", 990,
             "Çekiciliği vurgulayan modern odunsu, çiçeksi ve amber notalı kadın/erkek feromon parfüm ve roll-on serisi.",
             [("Kadın · Yasemin & Vanilya 50 ml", "Sıcak feminen EDP", 1.00), ("Kadın · Kırmızı Meyve 50 ml", "Tatlı çekici EDP", 1.00),
              ("Kadın · Gece Orkidesi 50 ml", "Yoğun baharatlı EDP", 1.08), ("Kadın · Roll-On 15 ml", "Çanta boy konsantre", 0.62),
              ("Erkek · Sedir & Amber 50 ml", "Maskülen odunsu EDP", 1.00), ("Erkek · Deri & Karabiber 50 ml", "Yoğun gece parfümü", 1.08),
              ("Erkek · Ferah Bergamot 50 ml", "Günlük dinamik EDP", 0.96), ("Erkek · Roll-On 15 ml", "Cep boy konsantre", 0.62),
              ("Kokusuz Saf Feromon 30 ml", "Kendi parfümünle karıştır", 1.18), ("Çift Feromon Seti (2×50 ml)", "Kadın + erkek özel kutu", 1.78)]),
            ("HotSecret Care", "Kadın İntim Bakım & Hijyen", "Kadın", "Kadın Bakım", 450,
             "Doğal laktik asitli, parfümsüz ve pH 4.2 dengeli günlük intim temizleme jelleri, köpükleri ve bakım ürünleri.",
             [("pH 4.2 Yıkama Jeli 200 ml", "Papatya & laktik asit", 0.88), ("Hassas Yıkama Köpüğü 150 ml", "Aloe vera köpük", 0.96),
              ("İntim Nemlendirici Serum 50 ml", "Hyaluronik asitli", 1.32), ("İntim Mendil (20'li)", "Tekli hijyen mendili", 0.58),
              ("Tıraş Sonrası Yatıştırıcı", "100 ml · Batık önleyici", 1.08), ("Aydınlatıcı Bakım Kremi 75 ml", "Niacinamide hassas bölge", 1.38),
              ("Menstrüel Kap (S/M)", "%100 medikal silikon", 1.44), ("Menstrüel Kap (L)", "%100 medikal silikon", 1.44),
              ("İntim Deodorant Sprey 75 ml", "Alkolsüz ferahlatıcı", 0.92), ("Komple Kadın Bakım Seti", "Jel + serum + mendil", 2.15)]),
            ("HotSecret Men", "Erkek İntim Bakım & Destek", "Erkek", "Erkek Bakım", 490,
             "Erkeklere özel ferahlatıcı intim yıkama jelleri, bakım kremleri, masaj serumları ve tıraş sonrası losyonlar.",
             [("Erkek İntim Jel 200 ml", "Ferahlatıcı nane & aloe", 0.86), ("Pudrasız Kuruluk Losyonu 100 ml", "Terleme & sürtünme önleyici", 1.04),
              ("Erkek Bakım Serumu 50 ml", "Ginseng & E vitaminli masaj", 1.36), ("Tıraş Sonrası Balsam 100 ml", "Kızarıklık karşıtı", 0.98),
              ("İntim Ferahlatıcı Sprey 75 ml", "Koku nötralize edici", 0.92), ("Isıtıcı Masaj Kremi 75 ml", "Kan akışı destekleyici", 1.24),
              ("Seyahat İntim Mendil 15'li", "Cep boy ferahlık", 0.58), ("Doğal Bitkisel Macun 240 g", "Bal & ginseng karışımı", 1.48),
              ("Çinko & Maca Destek (60 Kapsül)", "Günlük enerji takviyesi", 1.54), ("Erkek Tam Bakım Kutusu", "Jel + losyon + sprey", 2.18)]),
            ("HotSecret Studio", "Çift Oyunları & İletişim Kartları", "Çift", "Çift Oyunları", 490,
             "Çiftler arasında iletişimi, fantezi paylaşımını ve ön sevişmeyi eğlenceli hale getiren kart oyunları ve zarlar.",
             [("Kamasutra 52 Kart Destesi", "52 pozisyon & görev kartı", 0.78), ("Doğruluk mu Cesaret mi +18", "100 cesur çift kartı", 0.86),
              ("Fantezi Zar Seti (3'lü)", "Eylem + bölge + süre zarları", 0.62), ("Karanlıkta Parlayan Zar", "Gece ışıklı fantezi zarı", 0.68),
              ("Aşk Çarkı Masa Oyunu", "Dönen çark + 60 görev", 1.12), ("365 Gece Çift Kitabı", "Her güne yeni fikir", 1.24),
              ("BDSM Keşif Kartları", "Yumuşaktan serte 80 kart", 0.98), ("Romantik Masaj Kartları", "40 masaj tekniği kartı", 0.84),
              ("Kazı Kazan Aşk Posteri", "100 gizli çift görevi", 1.08), ("Çift Romantik Akşam Kutusu", "Kart + zar + mum + 50 ml jel", 1.88)]),
            ("HotSecret Health", "Oral Bariyer & Güvenli Korunma", "Çift", "Korunma & Test", 390,
             "Oral ilişki için aromalı dental dam bariyerler, parmak kılıfları ve güvenli korunma aksesuarları.",
             [("Dental Dam Çilek (6'lı)", "Ultra ince oral bariyer", 0.96), ("Dental Dam Vanilya (6'lı)", "Aromalı hijyenik bariyer", 0.96),
              ("Dental Dam Nane (6'lı)", "Ferahlatıcı bariyer", 0.96), ("Dental Dam Kokusuz (12'li)", "Lateksiz 12'li paket", 1.68),
              ("Silikon Parmak Kılıfı (20'li)", "Ultra ince hijyenik koruma", 0.68), ("Kadın Prezervatifi (3'lü)", "Nitril iç prezervatif", 1.24),
              ("Kadın Prezervatifi (10'lu)", "Nitril 10'lu ekonomik", 3.15), ("Gizli Prezervatif Kutusu", "Metal cep taşıma kabı", 0.62),
              ("Güvenli Seyahat Kiti", "6 prezervatif + 30 ml jel + mendil", 1.28), ("Lateksiz Karışık Paket (18'li)", "Hassas ciltler için tam set", 2.45)]),
        ],
    },
}


# Prefer a matching product type when the old story-only line has no exact photo.
_PHOTO_TYPES = {
    "Penis Halkaları": "cock ring", "Pozisyon & Aksesuar": "sex furniture",
    "Erkek Oyuncakları": "male masturbator", "Kadın Harness": "harness",
    "Vakumlu Uyarıcılar": "suction vibrator", "Hava Dalgalı": "suction vibrator",
    "Rabbit Vibratör": "rabbit vibrator", "Wand Masaj": "wand massager",
    "G-Noktası": "g-spot vibrator", "Bullet & Mini": "bullet vibrator",
    "Otomatik İtmeli": "thrusters & pulsators", "Vakum & Pompa": "penis pump",
    "Anal Boncuklar": "anal beads", "Prostat Masaj": "prostate massager",
    "Titreşimli Anal": "vibrating anal plug", "Kırbaç & Paddle": "paddle",
    "Ağız Topu & Maske": "ball gag", "Silikon Bazlı": "silicone lubricant",
    "Prezervatif": "condoms", "Ölçülü Prezervatif": "condoms",
    "Temizlik & Bakım": "toy cleaner", "Silikon Butt Plug": "anal plug",
}


def _build_catalog():
    items = []
    by_id = {}
    cat_counts = {c: 0 for c in CATEGORIES}
    idx = 0
    for cat_idx, cat in enumerate(CATEGORIES):
        spec = _CATALOG_BLUEPRINTS[cat]
        emoji = spec["emoji"]
        for line_idx, (brand, series, gender, sub, base_try, base_desc, variants) in enumerate(spec["lines"]):
            for var_idx, (v_name, v_spec, mult) in enumerate(variants):
                idx += 1
                pid = f"hs-{cat_idx + 1:02d}{line_idx + 1:02d}{var_idx + 1:02d}"
                price_try = float(max(90, int(round((base_try * mult) / 10.0) * 10)))
                digest = hashlib.sha256(pid.encode("utf-8")).digest()
                rating = round(4.5 + (digest[0] % 5) * 0.1, 1)
                reviews = 18 + (digest[1] * 2) % 340
                # Mark ~15% across all categories as 'Yeni'
                is_new = (var_idx in (0, 9) and (line_idx + cat_idx) % 2 == 0) or (var_idx == 8 and line_idx % 3 == 0)
                is_outfit = cat == "İç Çamaşırı" or (cat == "Bağlama" and sub in ("Kadın Harness", "Erkek BDSM"))
                full_name = f"{brand} {v_name} — {series}"
                desc = f"{v_spec}. {base_desc}"
                item = {
                    "id": pid,
                    "name": full_name,
                    "short_name": f"{brand} {v_name}",
                    "brand": brand,
                    "category": cat,
                    "sub": sub,
                    "gender": gender,
                    "spec": v_spec,
                    "desc": desc,
                    "price_try": price_try,
                    "emoji": emoji,
                    "rating": rating,
                    "reviews": reviews,
                    "is_new": is_new,
                    "is_outfit": is_outfit,
                    "_search": tr_ascii_fold(f"{full_name} {cat} {sub} {gender} {v_spec} {base_desc}"),
                }
                items.append(item)
                by_id[pid] = item
                cat_counts[cat] += 1
    # Keep the original ids and descriptions so older orders and outfits remain usable.
    actual = json.loads(Path(__file__).with_name("hotsecret_products.json").read_text(encoding="utf-8"))
    groups = {cat: [] for cat in CATEGORIES}
    for product in actual:
        cat = product["category"]
        brand = product["brand"]
        name = product["name"]
        full_name = name if brand.lower() in name.lower() else f"{brand} · {name}"
        gender = "Erkek" if cat == "Erkek Mastürbatörleri" else "Çift"
        product.update(name=full_name, short_name=full_name[:70], sub="Marka koleksiyonu",
                       gender=gender, spec=product["product_type"] or cat,
                       desc=f"{brand} · {cat}. Gizli paket ve takipli teslimat.",
                       emoji=_CATALOG_BLUEPRINTS[cat]["emoji"], rating=None, reviews=0,
                       is_new=True, is_outfit=False,
                       _search=tr_ascii_fold(f"{full_name} {cat} {gender} {product['product_type']}"))
        groups[cat].append(product)
        by_id[product["id"]] = product
        cat_counts[cat] += 1
    lingerie = [p for p in phone_os.PRODUCTS.values() if p["category"] in ("Boxer", "Sütyen", "Külot", "Atlet")]
    for n, item in enumerate(items):
        group = groups[item["category"]]
        if item["category"] == "İç Çamaşırı":
            group = [p for p in lingerie if p["gender"] == item["gender"]] or lingerie
        kind = _PHOTO_TYPES.get(item["sub"])
        if kind:
            group = [p for p in actual if p["product_type"].lower() == kind] or group
        elif item["category"] == "Erkek Mastürbatörleri":
            group = [p for p in group if p["product_type"] == "Male Masturbator"] or group
        similar = [p for p in group if p["brand"].lower() == item["brand"].lower()] or group
        item.update(image=similar[n % len(similar)]["image"], representative=True)
    # Mix the actual collections on the first page.
    featured = [p for batch in zip_longest(*groups.values()) for p in batch if p]
    return featured + items, by_id, cat_counts


CATALOG, CATALOG_BY_ID, CATEGORY_COUNTS = _build_catalog()
NEW_COUNT = sum(1 for it in CATALOG if it["is_new"])


def _scale_price(try_amount: float, currency: str) -> float:
    scale = phone_os._currency_scale_from_try(currency)
    val = float(try_amount) * scale
    if currency == "₺":
        return float(max(20, int(round(val / 10.0) * 10)))
    return round(max(2.0, val), 2)


def _public_item(it: dict, currency: str) -> dict:
    return {
        "id": it["id"],
        "name": it["name"],
        "short_name": it["short_name"],
        "image": it["image"],
        "representative": it.get("representative", False),
        "brand": it["brand"],
        "category": it["category"],
        "sub": it["sub"],
        "gender": it["gender"],
        "spec": it["spec"],
        "desc": it["desc"],
        "price": _scale_price(it["price_try"], currency),
        "currency": currency,
        "emoji": it["emoji"],
        "rating": it["rating"],
        "reviews": it["reviews"],
        "is_new": it["is_new"],
        "is_outfit": it["is_outfit"],
    }


def query_catalog(currency: str, category: str = "", gender: str = "", sub: str = "",
                  q: str = "", sort: str = "featured", page: int = 1, page_size: int = 24) -> dict:
    cat = str(category or "").strip()
    gen = str(gender or "").strip()
    sub_f = str(sub or "").strip()
    q_fold = tr_ascii_fold(str(q or "").strip())
    sort_mode = str(sort or "featured").strip().lower()
    page = max(1, int(page or 1))
    page_size = max(10, min(60, int(page_size or 24)))

    base_pool = CATALOG
    if cat == "Yeni":
        base_pool = [it for it in base_pool if it["is_new"]]
    elif cat and cat != "Tümü":
        base_pool = [it for it in base_pool if it["category"] == cat]

    if gen and gen != "Tümü":
        if gen in ("Kadın", "Erkek"):
            base_pool = [it for it in base_pool if it["gender"] in (gen, "Çift")]
        elif gen == "Çift":
            base_pool = [it for it in base_pool if it["gender"] == "Çift"]

    subcategories = sorted({it["sub"] for it in base_pool})
    filtered = base_pool
    if sub_f and sub_f != "Tümü":
        filtered = [it for it in filtered if it["sub"] == sub_f]
    if q_fold:
        tokens = [t for t in q_fold.split() if t]
        filtered = [it for it in filtered if all(tok in it["_search"] for tok in tokens)]

    if sort_mode == "price_asc":
        filtered = sorted(filtered, key=lambda x: (x["price_try"], x["id"]))
    elif sort_mode == "price_desc":
        filtered = sorted(filtered, key=lambda x: (-x["price_try"], x["id"]))
    elif sort_mode == "rating":
        filtered = sorted(filtered, key=lambda x: (x["rating"] is None, -(x["rating"] or 0.0), -(x["reviews"] or 0), x["id"]))

    total = len(filtered)
    pages = max(1, (total + page_size - 1) // page_size)
    page = min(page, pages)
    start = (page - 1) * page_size
    page_items = [_public_item(it, currency) for it in filtered[start:start + page_size]]
    return {
        "ok": True,
        "currency": currency,
        "total": total,
        "page": page,
        "pages": pages,
        "categories": [{"name": "Yeni", "count": NEW_COUNT}] + [
            {"name": c, "count": CATEGORY_COUNTS[c]} for c in CATEGORIES
        ],
        "subcategories": subcategories,
        "items": page_items,
    }


def _ensure(phone: dict) -> dict:
    hs = phone.setdefault("hotsecret", {})
    hs.setdefault("orders", [])
    hs.setdefault("inventory", [])
    return hs


def state(phone: dict, currency: str) -> dict:
    hs = (phone or {}).get("hotsecret") or {}
    orders = list(hs.get("orders") or [])[::-1][:25]
    inventory = list(hs.get("inventory") or [])[::-1][:60]
    return {
        "currency": currency,
        "total_products": len(CATALOG),
        "new_count": NEW_COUNT,
        "free_shipping_limit": _scale_price(1500.0, currency),
        "shipping_fee": _scale_price(70.0, currency),
        "categories": [{"name": "Yeni", "count": NEW_COUNT}] + [
            {"name": c, "count": CATEGORY_COUNTS[c]} for c in CATEGORIES
        ],
        "orders": orders,
        "inventory": inventory,
        "pending_orders": sum(1 for o in orders if o.get("status") != "Teslim edildi"),
    }


def place_order(store, conv, phone, norm, snap, world, mid, user_name: str, body: dict) -> dict:
    currency = phone_os.resolve_bank_state(phone, norm, snap)["currency"]
    raw_items = body.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        raise ValueError("Sepetin boş. Önce ürün ekle.")

    items = []
    subtotal = 0.0
    for row in raw_items[:25]:
        if not isinstance(row, dict):
            continue
        pid = str(row.get("id") or "").strip()
        prod = CATALOG_BY_ID.get(pid)
        if not prod:
            raise ValueError("Geçersiz ürün seçildi.")
        try:
            raw_qty = row.get("qty", 1)
            qty = int(1 if raw_qty in (None, "") else raw_qty)
        except (TypeError, ValueError):
            raise ValueError("Geçersiz ürün adedi.")
        if not 1 <= qty <= 10:
            raise ValueError("Ürün adedi 1 ile 10 arasında olmalı.")
        unit = _scale_price(prod["price_try"], currency)
        line_total = round(unit * qty, 2)
        subtotal = round(subtotal + line_total, 2)
        items.append({
            "id": prod["id"],
            "name": prod["short_name"],
            "full_name": prod["name"],
            "category": prod["category"],
            "spec": prod["spec"],
            "emoji": prod["emoji"],
            "is_outfit": prod["is_outfit"],
            "qty": qty,
            "price": unit,
            "line_total": line_total,
        })
    if not items:
        raise ValueError("Sepetin boş.")

    # Free discreet shipping above 1500 TRY equivalent
    free_limit = _scale_price(1500.0, currency)
    shipping = 0.0 if subtotal >= free_limit else _scale_price(70.0, currency)
    total = round(subtotal + shipping, 2)
    address = " ".join(str(body.get("address") or world.get("location") or "Ev").split())[:120] or "Ev"
    note = " ".join(str(body.get("note") or "Gizli paket, içerik belirtilmesin").split())[:160]
    now = f"{world.get('date', '')} {world.get('time', '')}".strip()

    ok, tx, bank = phone_credit.purchase(
        store, conv, phone, norm, snap, body, total,
        "HotSecret Gizli Kargo",
        party="HotSecret",
        date=phone_os.extract_rulebook_live_context(norm, snap, world)["story_date"],
        story_time=now, mid=mid,
    )
    if not ok:
        raise ValueError(tx)

    order = {
        "payment": body.get("payment", "cash"), "account": tx["account"], "purchase_id": tx["id"],
        "id": f"hso-{uuid.uuid4().hex[:8]}",
        "items": items,
        "subtotal": subtotal,
        "shipping": shipping,
        "total": total,
        "currency": currency,
        "address": address,
        "note": note,
        "discreet": True,
        "status": "Gizli Kargoda",
        "at": now,
    }
    hs = _ensure(phone)
    hs["orders"].append(order)
    del hs["orders"][:-40]

    for it in items:
        hs["inventory"].append({
            "inv_id": f"hsi-{uuid.uuid4().hex[:8]}",
            "product_id": it["id"],
            "name": it["name"],
            "full_name": it["full_name"],
            "category": it["category"],
            "spec": it["spec"],
            "emoji": it["emoji"],
            "is_outfit": it["is_outfit"],
            "qty": it["qty"],
            "equipped": False,
            "bought_at": now,
            "order_id": order["id"],
            "purchase_id": tx["id"],
        })
    del hs["inventory"][:-80]

    summary = ", ".join(f"{it['qty']}x {it['name']} ({it['spec']})" for it in items[:4])
    if len(items) > 4:
        summary += f" (+{len(items) - 4} ürün)"
    phone_os.append_story_memory(
        store,
        conv["conversation_id"],
        f"{now} · {user_name}, HotSecret üzerinden gizli kargo ile {summary} sipariş etti ({total} {currency}).",
        owners=[user_name],
        private=True,
    )
    return {
        "ok": True,
        "order": order,
        "bank": bank,
        "transaction": tx,
        "target_message_id": bank.get("synced_message_id") or mid,
        "rulebook_snapshot": snap if bank.get("linked_rulebook") else None,
    }


def mark_delivered(phone: dict, order_id: str) -> dict:
    hs = _ensure(phone)
    oid = str(order_id or "").strip()
    target = next((o for o in hs["orders"] if o.get("id") == oid), None)
    if not target:
        raise ValueError("Sipariş bulunamadı.")
    target["status"] = "Teslim edildi"
    return {"ok": True, "order": dict(target)}


def equip_item(store, conv, phone, norm, snap, mid, inv_id: str) -> dict:
    hs = _ensure(phone)
    iid = str(inv_id or "").strip()
    target = next((x for x in hs["inventory"] if x.get("inv_id") == iid), None)
    if not target:
        raise ValueError("Ürün dolabında bulunamadı.")
    if not target.get("is_outfit"):
        raise ValueError("Bu ürün giyilebilir iç çamaşırı veya harness değil.")
    now_eq = not bool(target.get("equipped"))
    for x in hs["inventory"]:
        if x.get("is_outfit"):
            x["equipped"] = False
    target["equipped"] = now_eq

    item_outfit = f"{target['name']} ({target['spec']})"
    outfit_txt = item_outfit if now_eq else ""
    cid = conv["conversation_id"]
    world_entry = store.setdefault("conversation_world", {}).setdefault(cid, {})
    if outfit_txt:
        world_entry["user_outfit"] = outfit_txt
    elif world_entry.get("user_outfit") == item_outfit:
        world_entry["user_outfit"] = ""
    rb_updated = False
    if norm and isinstance(snap, dict):
        import phone_os
        meters_map = snap.get("meters") or {}
        # Sync to user outfit text meter if present in Rulebook
        for m in norm.get("meters") or []:
            if m.get("type") == "text":
                lbl = tr_ascii_fold(f"{m.get('id', '')} {m.get('label', '')}")
                if any(k in lbl for k in ("kiyafet", "outfit", "giyim", "ustunde")):
                    slot = meters_map.get(m["id"])
                    if isinstance(slot, dict):
                        cur_txt = str(slot.get("text") if slot.get("text") is not None else slot.get("value") or "")
                        new_txt = None
                        if outfit_txt:
                            new_txt = outfit_txt
                        elif cur_txt == item_outfit:
                            new_txt = ""
                        if new_txt is not None:
                            prev_snap = copy.deepcopy(snap)
                            slot["text"] = new_txt
                            if "value" in slot:
                                slot.pop("value", None)
                            slot["_user_modified"] = True
                            rb_updated = True
                            phone_os._mirror_snapshot_to_conv(store, conv, snap, mid)
                            hist = store.setdefault("conversation_rb_history", {}).setdefault(cid, [])
                            hist.append({
                                "id": f"hs-{uuid.uuid4().hex[:8]}",
                                "ts": int(time.time() * 1000),
                                "msg_id": str(mid or ""),
                                "reason": "HotSecret kıyafet seçimi",
                                "changes": [{"meter": m.get("label") or m["id"], "meter_id": m["id"], "before": cur_txt, "after": new_txt}],
                                "prev_snapshot": prev_snap,
                            })
                            if len(hist) > 40:
                                del hist[:-40]
                        break
    return {
        "ok": True,
        "item": dict(target),
        "outfit": outfit_txt,
        "target_message_id": mid,
        "rulebook_snapshot": snap if rb_updated else None,
    }


def context(phone: dict) -> str:
    hs = (phone or {}).get("hotsecret")
    if not isinstance(hs, dict):
        return ""
    lines = []
    if hs.get("orders"):
        last = hs["orders"][-1]
        items_txt = ", ".join(f"{it['qty']}x {it['name']} ({it['spec']})" for it in last.get("items", [])[:4])
        lines.append(
            f"Recent HotSecret discreet order ({last['status']}, {last['total']} {last['currency']} already paid): {items_txt}."
        )
    equipped = [x for x in (hs.get("inventory") or []) if x.get("equipped")]
    if equipped:
        lines.append(f"Currently wearing HotSecret lingerie/harness: {equipped[-1]['name']} ({equipped[-1]['spec']}).")
    elif hs.get("inventory"):
        owned = ", ".join(x["name"] for x in hs["inventory"][-4:])
        lines.append(f"Private HotSecret items owned: {owned}.")
    if not lines:
        return ""
    return (
        "PRIVATE HOTSECRET (narrator only — discreet packaging; other NPCs NEVER know about these orders "
        "or items unless the player explicitly reveals, uses, or wears them in front of them; never charge again):\n"
        + "\n".join(lines)
    )
