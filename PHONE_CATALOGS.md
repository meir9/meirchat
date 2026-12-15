# Meirchat mağazaları ve MeirAir

Tüm siparişler, fiyatlar, ödemeler, restoranlar ve uçuşlar hikâye simülasyonuna aittir. Uygulama satıcıya sipariş, yolcu bilgisi veya ödeme göndermez.

## Mağazalar

| Uygulama | Katalog | Ürün | Kategori |
| --- | --- | ---: | ---: |
| Veste | Kadın ve erkek giyim, plaj, ayakkabı | 710 | 33 |
| Mira | Takı, saat, çanta ve diğer aksesuarlar | 320 | 18 |
| Filem | Gıda, içecek, ev, bakım ve sağlık | 932 | 63 |
| Volt | Elektronik, bilgisayar parçaları ve ev aletleri | 304 | 19 |

`store_products.json` ürün kimliğini, marka, ad, kategori, mağaza, hedef kitle, örnek TL fiyatı ve fotoğraf bağlantısını tutar. Mağazayı açınca yalnızca o kataloğu indirir. Sepet ve envanter sohbet içinde ortaktır. Sunucu katalog kimliğine göre fiyatı ve giyilebilirliği tekrar belirler. Özel ürünler manuel veya model yardımıyla eklenebilir. Bunlar için katalog fotoğrafı bulunmaz.

HotSecret, `hotsecret_products.json` ile 365 markalı ürünü orijinal katalog kimliklerini koruyarak ekler. Önceden oluşturulan 900 varyantta aynı kategori veya benzer üründen alınan örnek fotoğraf “Temsili” etiketini taşır. Uber Eats, `eats_menus.json` ile 24 yeni işletmeden 144 seçenek ekler.

### Ürün ve görsel kaynakları

- [LC Waikiki kadın](https://www.lcw.com/kadin-giyim-t-1), [erkek](https://www.lcw.com/erkek-giyim-t-9), [aksesuar](https://www.lcw.com/kadin-canta-t-126), [SuperStep](https://www.superstep.com.tr/kadin-ayakkabi/), [Derimod](https://www.derimod.com.tr/collections/kadin-topuklu-ayakkabi), [ALDO](https://www.aldoshoes.com/collections/womens-heels) ve [Steve Madden](https://www.stevemadden.com/collections/mens-loafers)
- [Watch Republic](https://www.watchrepublic.co.za/), [WatchNation](https://www.watchnation.com/), [SunglassCurator](https://www.sunglasscurator.com/) ve [OTAA](https://www.otaa.com/collections/neckties)
- [CarrefourSA](https://www.carrefoursa.com/meyve/c/1015), [Turkish Plaza](https://www.turkishplaza.com/), [Harris Farm](https://www.harrisfarm.com.au/), [Turkish Mart](https://turkishmart.ca/), [Best Grocery](https://bestgrocery.co.uk/) ve [Wine Central](https://www.winecentral.co.nz/)
- [Vatan Bilgisayar](https://www.vatanbilgisayar.com/cep-telefonu-modelleri/) ve [Peepshow Toys](https://www.peepshowtoys.com/)

Fotoğrafların hakları ilgili sahiplerinde kalır. Tarayıcı yakındaki kartların görsellerini harici sunucudan doğrudan ister. Görsel sağlayıcısı IP adresini ve istenen dosyayı görebilir. İsteklerde sohbet içeriği ve yönlendiren sayfa gönderilmez. Bağlantılar değişebilir. Çevrimdışıyken ad, fiyat ve ürün simgesi kullanılabilir.

## MeirAir

`airports.csv` için [OurAirports açık verilerindeki](https://ourairports.com/data/) havalimanı kodu, şehir, ülke, ad ve koordinatlar kullanıldı. IATA kodlu 4.058 konum bulunur. Tarifeli servis işaretli noktalar, büyük havalimanları ve Türkiye ile Ukrayna’daki orta boy havalimanları dahildir. Gerçek sefer uygunluğu, bilet stoğu veya aktarma kontrolü yapılmaz.

1. Şehir, ülke veya IATA koduyla iki havalimanı seç. Tarih ve saat hikâyedeki ortak saate göredir. Saat dilimi dönüşümü yapılmaz.
2. Mesafe ve ücret önizlemesini kontrol et. Satın alma sırasında sunucu ücreti ve saat çakışmalarını yeniden kontrol eder. MeirBank bakiyesi, kişisel hikâye hafızası ve bilet listesi güncellenir. Bilet tek başına konumu değiştirmez.
3. Kalkışa en fazla altı saat kaldığında açık sohbet ekranı bir defalık uyarı gösterir. Zaman ileri atladığında kalkıştan önceki ilk kontrolde bildirim gelir. Telefon ana ekranındaki kısayol kalkışa kadar kalır. Tarayıcı kapalıyken işletim sistemi bildirimi gönderilmez.
