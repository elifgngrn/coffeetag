# CoffeeTag proje durumu ve devam planı

Bu dosya, depodaki mevcut kaynak kodu ile dersin proje isterlerini karşılaştırır. PDF'deki maddeler teslim ölçütleridir; tamamlanmış iş sayılmaları için kod, dağıtım veya rapor kanıtı gerekir.

## Proje özeti

CoffeeTag, müşterinin kahve siparişi oluşturduğu ve baristanın siparişleri durumlarına göre yönettiği web uygulamasıdır. Mevcut tasarım üç Docker servisi kullanır: Nginx ile sunulan web arayüzü, FastAPI servisi ve PostgreSQL veritabanı. Compose dosyasında servisler özel bir bridge ağıyla bağlanır; veritabanı kalıcı volume kullanır.

## Mevcut durum

| Alan | Depoda görülen durum | İster karşılığı |
|---|---|---|
| Proje konusu ve çalışan prototip | Kahve sipariş ve barista takip web uygulaması kodlanmış | Uygulama/proje konusu var; problem tanımı ve teorik gerekçe raporda yazılmalı |
| Web arayüzü | Menü, sepet, sipariş oluşturma ve barista kuyruğu mevcut | Önerilen web arayüzü karşılanıyor |
| API | Ürün listeleme, sipariş oluşturma/listeleme ve durum güncelleme uçları mevcut | Uygulama mantığının önemli bölümü mevcut |
| Veritabanı | Kategori, ürün, sipariş ve sipariş kalemi tabloları; başlangıç menüsü var | Veri saklama mevcut; ERD ve tasarım açıklaması hazırlanmalı |
| Sanallaştırma | Dockerfile'lar ve Docker Compose ile konteyner mimarisi var | Docker ile uygulama sanallaştırması tasarım düzeyinde karşılanıyor |
| Bulut VM üzerinde çalıştırma | Depoda dağıtım betiği, ortam tanımı veya çalışır VM kanıtı yok | Henüz doğrulanmadı; VM bulut üzerinde kurulup uygulama ve DB orada çalıştırılmalı |
| Mimari ve modelleme | `docs/ARCHITECTURE.md` içinde mimari/ağ, akış, sözde kod, durum diyagramı ve ERD taslağı var | Depoda taslak hazır; proje raporuna aktarılıp son biçimi verilmeli |
| Deneysel sonuçlar | Ölçüm/sonuç dosyası yok | Eksik; performans, hata ve kaynak kullanımı ölçülüp raporlanmalı |
| Literatür ve kaynakça | Akademik kaynak ve kaynakça dosyası yok | Eksik |
| Sonuç, tartışma ve kişisel katkı | Rapor içeriği yok | Eksik |
| Sunum ve teslim paketi | Video, rapor şablonu çıktısı ve paylaşım paketi yok | Eksik |

## Öncelikli devam sırası

1. **Bulut dağıtımını doğrula:** Hedef bulut VM'ini, hypervisor/VM türünü, işletim sistemini, ağ erişimini ve Docker kurulumunu belirle. Compose yığınını VM'de ayağa kaldırıp sağlık uçları ve tarayıcı erişimiyle kanıtla. Gerçek ortam doğrulanmadan arayüzdeki “AWS EC2 & Docker Online” yazısı dağıtım kanıtı kabul edilmemeli.
2. **Güvenli dağıtım yapılandırması:** Parolaları Compose dosyasındaki varsayılan değerlerden ayır; dışarıya yalnızca gereken portları aç; veritabanını internetten erişilebilir yapma. Dağıtım anahtarı/kimlik bilgileri kaynak kod ve Git geçmişinde tutulmamalı; depoda izlenen özel anahtar dosyası bulunduğu için bulut sağlayıcısında anahtarın geçerliliği ve rotasyonu ayrıca ele alınmalı.
3. **Mimari ve modelleme:** `docs/ARCHITECTURE.md` taslaklarını rapor şablonuna aktar; ders raporu formatına göre son düzenlemeyi yap.
4. **Deney tasarımı:** VM boyutu ve yazılım sürümlerini kaydet; tekrar edilebilir istek yükü altında yanıt süresi, istek başarısı/hata oranı ve VM/konteyner kaynak tüketimini ölç. Ham ölçümleri sakla ve raporla.
5. **Akademik rapor:** Proje tanıtımı, problem ve literatür, materyal/metot/mimari, modelleme, sanallaştırma ortamı, deney ve değerlendirme, sonuç/tartışma/katkılar ve APA veya IEEE kaynakçayı proje şablonuna göre tamamla.
6. **Sunum ve teslim:** 5–10 dakikalık video, kaynak kod ve ek materyalleri içeren arşiv, indirilebilir paylaşım bağlantısı hazırla. Rapor dosyasını öğrenci numarasıyla adlandır; kimlik bilgilerini yalnızca raporun gerekli giriş bölümünde belirt.

## Doğrulanmamış noktalar

- Compose yığınının şu anda çalışan bir bulut VM'inde bulunduğu doğrulanmadı.
- Başlıkta gösterilen AWS/online ibaresi statik HTML metnidir; gerçek sağlık durumu kontrolü yapmıyor.
- Deneysel metrikler, akademik literatür taraması ve teslim materyalleri depoda bulunmuyor.
- Öğrenci numarası, rapor şablonu, seçilmiş kaynaklar ve bulut VM erişim bilgileri henüz bu depodan belirlenemiyor.

