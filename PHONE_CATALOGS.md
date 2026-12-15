# Meirchat mağazaları ve MeirAir

Tüm siparişler, fiyatlar, ödemeler, restoranlar ve uçuşlar hikâye simülasyonuna aittir. Uygulama satıcıya sipariş, yolcu bilgisi veya ödeme göndermez.

## Mağazalar

| Uygulama | Katalog | Ürün | Kategori |
| --- | --- | ---: | ---: |
| Veste | Kadın ve erkek giyim, spor, lüks, iç giyim, ayakkabı | 1.838 | 41 |
| Luma | Makyaj, parfüm, saç ve cilt bakımı | 608 | 13 |
| Mira | Takı, saat, çanta ve diğer aksesuarlar | 320 | 18 |
| Filem | Gıda, içecek, ev, bakım ve sağlık | 932 | 63 |
| Volt | Elektronik, bilgisayar parçaları ve ev aletleri | 304 | 19 |

`store_products.json` ürün kimliğini, marka, ad, kategori, mağaza, hedef kitle, örnek TL fiyatı ve fotoğraf bağlantısını tutar. Mağazayı açınca yalnızca o kataloğu indirir. Sepet ve envanter sohbet içinde ortaktır. Sunucu katalog kimliğine göre fiyatı ve giyilebilirliği tekrar belirler. Özel ürünler manuel veya model yardımıyla eklenebilir. Bunlar için katalog fotoğrafı bulunmaz.

HotSecret, `hotsecret_products.json` ile 365 markalı ürünü orijinal katalog kimliklerini koruyarak ekler. Önceden oluşturulan 900 varyantta aynı kategori veya benzer üründen alınan örnek fotoğraf “Temsili” etiketini taşır. Uber Eats, `eats_menus.json` ile 24 yeni işletmeden 144 seçenek ekler.

### Ürün ve görsel kaynakları

- [Victoria’s Secret](https://www.victoriassecret.com.tr/vs/ic-giyim), [Gucci](https://www.italist.com/collections/gucci), [Prada](https://www.italist.com/collections/prada), [Calvin Klein](https://www.italist.com/collections/calvin-klein), [Nike](https://www.nike.com/tr/w/kadin-giyim-5e1x6z6ymx6), [SuperStep spor giyim](https://www.superstep.com.tr/puma-giyim/) ve [Gratis](https://www.gratis.com/makyaj-c-501)
- [LC Waikiki kadın](https://www.lcw.com/kadin-giyim-t-1), [erkek](https://www.lcw.com/erkek-giyim-t-9), [aksesuar](https://www.lcw.com/kadin-canta-t-126), [SuperStep](https://www.superstep.com.tr/kadin-ayakkabi/), [Derimod](https://www.derimod.com.tr/collections/kadin-topuklu-ayakkabi), [ALDO](https://www.aldoshoes.com/collections/womens-heels) ve [Steve Madden](https://www.stevemadden.com/collections/mens-loafers)
- [Watch Republic](https://www.watchrepublic.co.za/), [WatchNation](https://www.watchnation.com/), [SunglassCurator](https://www.sunglasscurator.com/) ve [OTAA](https://www.otaa.com/collections/neckties)
- [CarrefourSA](https://www.carrefoursa.com/meyve/c/1015), [Turkish Plaza](https://www.turkishplaza.com/), [Harris Farm](https://www.harrisfarm.com.au/), [Turkish Mart](https://turkishmart.ca/), [Best Grocery](https://bestgrocery.co.uk/) ve [Wine Central](https://www.winecentral.co.nz/)
- [Vatan Bilgisayar](https://www.vatanbilgisayar.com/cep-telefonu-modelleri/) ve [Peepshow Toys](https://www.peepshowtoys.com/)

Fotoğrafların hakları ilgili sahiplerinde kalır. Tarayıcı yakındaki kartların görsellerini harici sunucudan doğrudan ister. Görsel sağlayıcısı IP adresini ve istenen dosyayı görebilir. İsteklerde sohbet içeriği ve yönlendiren sayfa gönderilmez. Bağlantılar değişebilir. Çevrimdışıyken ad, fiyat ve ürün simgesi kullanılabilir.

## Rota

Ülke veya bölgeyi seçip şehir adıyla ev, marka ve modelle araç arayabilirsin. Katalogda olmayan şehirleri veya araçları elle girebilirsin. Her şehirde on farklı konut türü var. Evin yaşı, katı, metrekaresi ve oda sayısı ilanda yer alır. Araçlar hikâye yılına göre süzülür. Sıfır aracın rengini seçebilirsin. İkinci el aracın yılı, rengi ve kilometresi ilanda sabittir.

İlan fiyatı yerel para biriminde, tahsil edilecek tutar MeirBank para biriminde gösterilir. Sunucu satın alırken ilanı yeniden hesaplar. Aynı ilan ikinci kez satın alınamaz. Özellikler envantere ve hikâye bağlamına taşınır. Fiyatlar kurgusaldır. [Döviz verilerinin](https://github.com/fawazahmed0/exchange-api) 14 Aralık 2026 tarihli kopyası kullanılır. Canlı piyasa veya gerçek satıcı bağlantısı yoktur.

- Araç listesi 702 marka ve 9.732 model kaydı içerir. [VehiclesDB](https://vehiclesdb.com) verileri [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) kapsamında sadeleştirildi ve [carsBase](https://github.com/blanzh/carsBase) ile [Auto-Data](https://www.auto-data.net/en/allbrands) kayıtlarıyla birleştirildi. [Kaynak bildirimleri](rota_data/ATTRIBUTION.md) korunmuştur. Tüm üretim yılları ve donanım paketleri kapsanmaz.
- Araç fotoğrafları Auto-Data üzerinden yüklenir. Model fotoğrafı bulunmayan ilanlarda temsili görsel gösterilir. Yıl ve renk değişebilir. Seçilen renk satın alma kaydında saklanır. [Unsplash](https://unsplash.com/) konut fotoğrafları da temsilidir.
- [GeoNames yerleşimleri](https://github.com/lutangar/cities.json) [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) kapsamında ülkelere göre gruplandı. 246 ülke ve bölge için toplam 158.101 yerleşim kaydı vardır. Ülke adları ve para birimleri için [country-list](https://github.com/umpirsky/country-list) ve [countries](https://github.com/mledoze/countries) kullanıldı.

## MeirBank ve fotoğraflar

- Kart açarken limit ve her ayın 1–28. günlerinden birini seç. Beş mağazada doğrudan alımda veya ortak sepette kredi kartını kullanabilirsin. Borç o güne gelindiğinde ya da gün atlandığında ana hesaptan bir kez tahsil edilir. Yetersiz bakiyede borç açık kalır. Para yatırınca yeniden tahsilat denenir. Erken ödeme de yapabilirsin. İptal için borcun tamamını kapat. Yalnızca kendin eklediğin sıfır bakiyeli hesapları silebilirsin.
- Ana ekranda sağa kaydırarak veya sayfa noktasına basarak Duvar Kâğıdı ve Luma’ya ulaşabilirsin. Duvar kâğıdı sunucuda ortaktır. Kişi, Tinder ve OnlyFans fotoğrafları sohbete bağlıdır. Aynı sunucudaki diğer cihazda telefonu yeniden aç. Önceki sürümde yerel kalan duvar kâğıdını ilk cihazdan “Bu cihazdaki eski fotoğrafı kaydet” ile aktar. Yerel profil fotoğraflarını yeniden seç. Rehberden kişi kaldırınca SMS geçmişi korunur.

## MeirAir

`airports.csv` için [OurAirports açık verilerindeki](https://ourairports.com/data/) havalimanı kodu, şehir, ülke, ad ve koordinatlar kullanıldı. IATA kodlu 4.058 konum bulunur. Tarifeli servis işaretli noktalar, büyük havalimanları ve Türkiye ile Ukrayna’daki orta boy havalimanları dahildir. Gerçek sefer uygunluğu, bilet stoğu veya aktarma kontrolü yapılmaz.

1. Şehir, ülke veya IATA koduyla iki havalimanı seç. Tarih ve saat hikâyedeki ortak saate göredir. Saat dilimi dönüşümü yapılmaz.
2. Mesafe ve ücret önizlemesini kontrol et. Satın alma sırasında sunucu ücreti ve saat çakışmalarını yeniden kontrol eder. MeirBank bakiyesi, kişisel hikâye hafızası ve bilet listesi güncellenir. Bilet tek başına konumu değiştirmez.
3. Kalkışa en fazla altı saat kaldığında açık sohbet ekranı bir defalık uyarı gösterir. Zaman ileri atladığında kalkıştan önceki ilk kontrolde bildirim gelir. Telefon ana ekranındaki kısayol kalkışa kadar kalır. Tarayıcı kapalıyken işletim sistemi bildirimi gönderilmez.
