# CoffeeTag: Docker Compose ile Bulut Tabanlı Sipariş ve Barista Yönetimi

## Özet (Abstract)

Bu çalışma, kahve siparişlerinin alınması, hazırlanma durumlarının izlenmesi ve satış özetlerinin sunulması amacıyla geliştirilen CoffeeTag uygulamasının konteyner tabanlı dağıtımını inceler. Sistem; statik web arayüzü ve ters vekil olarak Nginx, REST API için Python 3.11 ve FastAPI, kalıcı veri saklama için PostgreSQL 15 kullanır. Docker Compose bu bileşenleri ayrı konteynerlerde özel bir bridge ağına bağlar ve PostgreSQL verisini named volume üzerinde tutar. Veri modeli kategori, ürün, sipariş ve sipariş kalemi tablolarından oluşur. Sipariş oluşturma işleminde ürünün güncel fiyatı veritabanından okunur; sipariş ve kalem kayıtları tek işlem akışında tamamlanır veya hata halinde geri alınır. Nginx, tarayıcıdan gelen `/api/` isteklerini API servisine yönlendirir. Proje, yerel Docker ortamında çalıştırılmış; bu rapora aktarılan deney kayıtlarında AWS EC2 `eu-north-1` üzerinde Apache Bench ile okuma ve yazma yükleri ölçülmüştür. En yüksek bildirilen aktarım hızı 78.29 istek/s, 5.000 istekli istatistik sorgusunda ise 59.25 istek/s olmuştur. Ham test çıktıları depoda bulunmadığından bu değerler bağımsız olarak yeniden üretilememiştir. Kaynak kullanımı, kalıcılık ve erişim bulguları bu sınırlama gözetilerek değerlendirilmiştir.

**Anahtar kelimeler:** konteyner sanallaştırma, Docker Compose, mikroservis yaklaşımı, FastAPI, PostgreSQL, AWS EC2, ters vekil.

## 1. Giriş

Geleneksel tek parça POS uygulamalarında web sunucusu, iş kuralları ve veri saklama aynı kurulum birimine bağlanabilir. Bu yapı kurulumu basitleştirse de bağımlılık sürümlerinin farklı makinelerde eşleştirilmesini, bileşenlerin ayrı güncellenmesini ve kaynak tüketiminin izlenmesini zorlaştırabilir. Uygulama başka bir sunucuya taşınırken işletim sistemi paketleri ve servis yapılandırmaları da yeniden hazırlanır.

CoffeeTag web arayüzü, API ve veritabanını ayrı konteynerlerde çalıştırır. Böylece katmanlar kendi imajı ve çalışma komutuyla tanımlanır; Compose servisleri ortak ağda servis adları üzerinden buluşturur. Bu düzen dağıtımı tekrarlanabilir hale getirir; ancak otomatik ölçekleme, yüksek erişilebilirlik veya ayrı iş alanlarına sahip mikroservisler sağlamaz. Mevcut tasarım üç servisli katmanlı bir web uygulamasıdır ve mikroservis yaklaşımının bir bölümünü kullanır.

Çalışmanın amacı, depodaki uygulama yapısını ve sipariş akışını tanımlamak, Docker tabanlı paketlemeyi açıklamak ve proje için iletilen EC2 performans sonuçlarını teknik sınırlamalarıyla raporlamaktır. Rapor gerçek kod, Compose yapılandırması, proje görselleri ve sağlanan deney değerleriyle sınırlıdır.

## 2. Literatür Özeti

Hipervizör tabanlı sanallaştırmada sanal makine kendi konuk işletim sistemiyle çalışır; hipervizör sanal donanımı yönetir. Xen gibi sistemler birden fazla işletim sistemini aynı donanım üzerinde çalıştırmayı hedeflemiştir [1]. İşletim sistemi düzeyindeki konteynerleştirme ana işletim sistemi çekirdeğini paylaşırken süreçleri ve kaynak gruplarını izole eder. Merkel, Docker'ın Linux çekirdeğindeki namespace ve cgroups özelliklerini uygulama paketleme ve dağıtım akışıyla birleştirmesini ele alır [2]. Konteyner tam sanal makineyle aynı izolasyon sınırına sahip değildir; daha hafif dağıtım sağlar, fakat çekirdeği paylaşır.

Mikroservis literatürü, uygulama işlevlerinin bağımsız dağıtılabilir servisler halinde ayrılmasını; servis sahipliği, veri sınırları ve dağıtım özerkliğiyle birlikte değerlendirir [3]. CoffeeTag'de Nginx, FastAPI ve PostgreSQL ayrı konteynerlerdir; ancak tek uygulama API'si ve ortak ilişkisel veri modeli bulunur. Bu nedenle mimariyi bağımsız iş mikroservisleri olarak tanımlamak doğru değildir.

Ters vekil, istemci ile uygulama sunucusu arasında istek yönlendirme noktası oluşturur. Nginx'in `proxy_pass` yönergesi isteği bir upstream sunucuya aktarabilir; Nginx ayrıca ayrı yapılandırmayla birden çok upstream arasında yük dağıtabilir [4]. Bu projedeki yapılandırma tek `backend:8000` hedefini kullanır. Dolayısıyla Nginx burada ters vekildir; birden fazla API kopyası arasında yük dengelediğine dair yapılandırma yoktur.

Bulut bilişim tanımı, ağ, sunucu, depolama ve uygulama gibi kaynakların isteğe bağlı ve ağ üzerinden sağlanmasını esas alır [5]. EC2 sanal sunucusu IaaS katmanını, Compose içinde çalışan konteynerler ise sunucunun üzerinde kurulan uygulama dağıtım birimini oluşturur. Yerel Compose topolojisi tek başına bulut dağıtımının kanıtı sayılmaz.

## 3. Materyal ve Metot

### 3.1 Teknoloji yığını

| Katman | Depoda tanımlı teknoloji | Kullanım |
|---|---|---|
| Web sunucusu | `nginx:alpine` | HTML/CSS/JavaScript dosyasını sunar ve `/api/` yollarını aktarır. |
| API | Python 3.11, FastAPI 0.110.0, Uvicorn 0.28.0 | JSON tabanlı sipariş ve raporlama uçlarını çalıştırır. |
| Veri erişimi | psycopg2 2.9.9 | API ile PostgreSQL bağlantısını sağlar. |
| Veritabanı | PostgreSQL 15 Alpine | Menü ve sipariş verisini saklar. |
| Dağıtım | Docker Compose | Üç servisi, bridge ağı, port eşlemelerini ve volume'u tanımlar. |
| Bulut deney ortamı | AWS EC2, Ubuntu, `eu-north-1` | Rapor için iletilen deneylerin beyan edilen ortamı. |

`frontend/Dockerfile`, `nginx:alpine` kayan etiketini kullanır; Nginx sürümünü sabitlemez. Bu nedenle Nginx 1.31 ifadesi deney ortamı için iletilen bilgidir, kaynak Dockerfile'dan doğrulanabilen bir sürüm değildir. Tekrarlanabilir dağıtım için imaj sürümü veya digest'i sabitlenmelidir.

### 3.2 Veritabanı ve sistem modellemesi

Şema dört ilişkisel tablodan oluşur. `categories` menü sınıflarını, `products` kategoriye bağlı fiyat ve uygunluk bilgisini, `orders` müşteri ve sipariş durumunu, `order_items` ise siparişteki ürün, adet ve sipariş anındaki birim fiyatı tutar. `order_items.order_id` silinen siparişle birlikte silinir. `products.price` sonradan değişse bile sipariş kalemindeki `unit_price` geçmiş fiyatı korur.

![CoffeeTag veritabanı ER diyagramı](img/coffeetagER.png)

Şekil 1. Kategori, ürün, sipariş ve sipariş kalemleri arasındaki veri ilişkileri.

Tarayıcı Nginx'e HTTP/80 üzerinden ulaşır. Nginx statik arayüzü sunar; `/api/` yolunu Docker DNS'teki `backend:8000` hedefine aktarır. API PostgreSQL'e `db:5432` ile bağlanır. DB verisi `postgres_data` volume'una bağlanır.

![CoffeeTag sipariş akış şeması](img/coffeetagFlowchart.png)

Şekil 2. İstemci isteğinden API ve veritabanı işlemine uzanan sipariş ve okuma akışları.

![CoffeeTag sipariş durum diyagramı](img/coffeetagdiagram.png)

Şekil 3. Sipariş durumu ile barista ve müşteri adımlarının diyagramı.

![CoffeeTag bulut ve ağ mimarisi](img/coffeetagnetwork.png)

Şekil 4. EC2, güvenlik grubu, Compose ağı ve konteynerlerin kavramsal yerleşimi. Diyagram port/IP açıklamaları deney ortamı beyanıdır; güncel Compose eşlemesi ve güvenlik grubu durumu aşağıda ayrıca açıklanmıştır.

### 3.3 API uçları

| Metot ve uç | Kaynakta görülen davranış |
|---|---|
| `GET /api/health` | PostgreSQL'de `SELECT 1` çalıştırıp API ve DB durumunu döndürür. |
| `GET /api/products` | Satışa açık ürünleri kategori sırasıyla listeler. |
| `POST /api/orders` | Ürün fiyatını DB'den alır, sipariş ve kalemleri yazar, toplamı hesaplar. |
| `GET /api/orders` | Siparişleri ürün kalemleriyle listeler; `status_filter` parametresi desteklenir. |
| `PATCH /api/orders/{id}/status` | Sipariş durumunu bilinen değerlerden biriyle günceller. |
| `GET /api/stats` | Hasılat, sipariş adetleri, en çok satılan ürün ve tamamlanan siparişleri hesaplar. |
| `GET /api/customers/{customer_name}` | `ILIKE` ile müşteri özeti ve sipariş geçmişini döndürür. |

### 3.4 Algoritmalar ve sözde kodlar

**Algoritma 1 — `SiparisOlustur` (`POST /api/orders`)**

```text
siparis_olustur(musteri, kalemler):
    kalemler boşsa 400 hatası dön
    DB bağlantısı aç
    PENDING sipariş kaydı oluştur
    toplam = 0
    her kalem için:
        ürünü ID ve satışa açık olma koşuluyla DB'den bul
        ürün yoksa rollback yap ve 404 dön
        birim_fiyat = ürünün DB fiyatı
        kalem kaydını sipariş, ürün, adet ve birim fiyatla ekle
        toplam = toplam + birim_fiyat * adet
    sipariş toplamını güncelle
    commit yap ve sipariş özetini döndür
    beklenmeyen hata olursa rollback yap ve 500 dön
```

Kod başarılı akışta `commit`, hata akışında `rollback` çağırır. Bu, yazma grubunun atomikliğini destekler [6]. Pydantic şeması adet için yalnızca tamsayı türünü belirtir; pozitif adet kısıtı tanımlı değildir.

**Algoritma 2 — `SiparisDurumuGuncelle` (`PATCH /api/orders/{id}/status`)**

```text
siparis_durumunu_guncelle(id, yeni_durum):
    yeni_durum değerini büyük harfe çevir
    değer PENDING, PREPARING, READY, COMPLETED veya CANCELLED değilse 400 dön
    orders tablosunda ID eşleşmesini güncelle ve updated_at alanını yenile
    eşleşen kayıt yoksa 404 dön
    yeni sipariş durumunu döndür
```

Uygulama durum adını doğrular; `PENDING → PREPARING → READY → COMPLETED` geçiş sırasını doğrulamaz. Bu sıra arayüzdeki olağan akıştır ve diyagramda gösterilmiştir, ancak API seviyesinde geçiş matrisi uygulanmamıştır. `CANCELLED` da API tarafından kabul edilir.

**Algoritma 3 — `FinansalIstatistikHesapla` (`GET /api/stats`)**

```text
istatistik_hesapla():
    COMPLETED sipariş tutarlarını total_revenue olarak topla
    PENDING, PREPARING, READY tutarlarını pending_revenue olarak topla
    toplam ve COMPLETED sipariş adetlerini say
    order_items ile products tablolarını birleştir
    toplam quantity değeri en büyük ürünü seç
    son 10 tamamlanan siparişi kalemleriyle al
    sonuçları JSON olarak döndür
```

## 4. Uygulamanın Sanallaştırma ve Bulut Ortamında Geliştirilmesi

Compose `db`, `backend` ve `frontend` servislerini `coffeetag_coffee_bridge_network` adlı bridge ağına bağlar. Bu inceleme sırasında ağ `172.18.0.0/16` alt ağına sahipti; yerel konteyner adresleri DB için `172.18.0.2`, backend için `172.18.0.3`, frontend için `172.18.0.4` olarak gözlendi. Docker konteyner IP'leri yeniden oluşturmalarda değişebilir; kalıcı erişim yolu `db` ve `backend` servis adlarıdır [7]. Bu IP'ler anlık yerel Docker ortamı değerleridir, EC2 adresi değildir.

`postgres_data` named volume'u PostgreSQL'in `/var/lib/postgresql/data` dizinine bağlanır. Volume konteyner kaldırıldığında da korunur; `docker compose down -v` gibi volume silen bir işlem kalıcılığı kaldırır [8].

Compose host'ta `80:80` ve `8000:8000` eşlemelerini tanımlar. DB için `ports` eşlemesi yoktur; `5432` Compose ağı içindeki servis bağlantısıdır. EC2 Security Group kuralları depoda bulunmamaktadır. Deney notu port 80'in dış erişime açık ve 5432'nin kapalı olduğunu bildirir. Ancak Compose 8000'i host'a yayımladığı için 8000'in dış erişime kapalı olduğu güvenlik grubu veya host firewall kuralıyla ayrıca kanıtlanmalıdır.

EC2 deney ortamı Ubuntu ve `eu-north-1` olarak iletilmiştir. Bu çalışma alanında AWS makinesine veya ham Apache Bench, `docker stats` ve Security Group çıktısına erişim yoktur. Aşağıdaki sonuçlar bu nedenle kullanıcı tarafından sağlanan deney kayıtlarıdır; bağımsız tekrar ölçümü değildir.

## 5. Deneysel Sonuçlar ve Analiz

### 5.1 Apache Bench yük testleri

| Senaryo | Uç | İstek/eşzamanlılık | RPS | Ortalama istek süresi (ms) | Eşzamanlı istek başına ortalama (ms) | Medyan (ms) | P95 (ms) | Bildirilen sonuç |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Düşük | `GET /api/products` | 100 / 10 | 64.63 | 154.72 | 15.47 | 135 | 191 | Hata oranı %0 |
| Orta | `GET /api/products` | 1,000 / 50 | 72.55 | 689.15 | 13.78 | 682 | 815 | Hata oranı %0 |
| Yüksek | `GET /api/stats` | 5,000 / 200 | 59.25 | 3,375.76 | 16.88 | 3,371 | 3,506 | Hata oranı %0 |
| Yazma | `POST /api/orders` | 500 / 25 | 78.29 | 319.33 | 12.77 | 319 | 409 | Connect: 0, Exceptions: 0; içerik uzunluğu uyarısı |

Apache Bench'teki ilk `Time per request` değeri toplam süre/eşzamanlılık oranını, ikinci değer toplam süre/toplam istek oranını ifade eder. Yüksek yükte ilk ölçüm yaklaşık 3.38 saniye, eşzamanlı istek başına ölçüm 16.88 ms'dir. Bunlar farklı tanımlı değerlerdir. `GET /api/products` senaryosunda bildirilen RPS 64.63'ten 72.55'e çıkmış; 200 eşzamanlı `GET /api/stats` senaryosunda 59.25 olmuştur. Bu sayılar belirtilen test koşullarındaki sonuçlardır; tek başına başka sistemlerle kıyas üstünlüğü veya ölçeklenebilirlik kanıtlamaz.

Yazma testinde artan sipariş kimlikleri yanıt gövdesini 97 bayttan 98 bayta çıkardığı için Apache Bench `Length failed` uyarısı vermiştir. `Connect: 0` ve `Exceptions: 0` ağ bağlantısı veya sunucu istisnası olmadığını bildirir; içerik uzunluğu uyarısı, yanıt gövdesinin doğruluğunu tek başına doğrulamaz.

### 5.2 Konteyner kaynak tüketimi

Deney notunda EC2 toplam belleği 908.7 MiB olarak verilmiştir. Yüzdeler bu değere göredir.

| Durum | Konteyner | CPU | Bellek (MiB) | Toplam belleğe oran |
|---|---|---:|---:|---:|
| Boşta | `coffeetag_frontend` | %0.00 | 3.45 | %0.38 |
| Boşta | `coffeetag_backend` | %0.15 | 40.26 | %4.43 |
| Boşta | `coffeetag_db` | %4.40 | 26.88 | %2.96 |
| Boşta toplam | Üç servis | — | **70.59** | **%7.77** |
| Yük sonrası | `coffeetag_frontend` | %0.00 | 4.87 | %0.54 |
| Yük sonrası | `coffeetag_backend` | %0.15 | 53.83 | %5.92 |
| Yük sonrası | `coffeetag_db` | %0.03 | 34.33 | %3.78 |
| Yük sonrası toplam | Üç servis | — | **93.03** | **%10.24** |

Bildirilen konteyner belleği yük sonrası boşta ölçümden 22.44 MiB fazladır. Bu değerler kısa dönemli `docker stats` ölçümü olarak aktarılmıştır; örnekleme aralığı ve tepe bellek kullanımı verilmemiştir. İşletim sistemi ve Docker daemon tüketimini de kapsamadığından toplam VM bellek ihtiyacı olarak yorumlanmamalıdır.

### 5.3 Veri kalıcılığı ve ağ izolasyonu

Ölçüm notu, `docker compose restart` sonrasında dördüncü saniyede 10 sipariş, 840.0 TL tamamlanmış hasılat ve 725.0 TL bekleyen gelir görüldüğünü, veri kaybı olmadığını bildirir. Bu gözlem `postgres_data` volume kullanımıyla tutarlıdır; ham sorgu çıktısı olmadığı için bağımsız tekrar ölçümü olarak doğrulanamamıştır.

Notlarda `ss -tulpn` üzerinde host'un 80 ve 8000 portlarının dinlediği, 5432'nin host'a açılmadığı belirtilmiştir. Depodaki Compose dosyası da bu eşlemeleri içerir. EC2 dış erişimi ise Security Group ve host firewall kurallarına bağlıdır. Port 80'in erişilebilir ve 5432'nin kapalı olduğu bildirilmiş olsa da 8000'in dışarıdan engellendiği kural ayrıca belgelenmelidir.

## 6. Karşılaşılan Zorluklar ve Çözümler

1 GB RAM sınıfındaki `t3.micro` olarak bildirilen makinede hafif taban imajları bellek bütçesini sınırlamak için kullanılmıştır. Kaynakta API `python:3.11-slim`, PostgreSQL `postgres:15-alpine`, frontend `nginx:alpine` kullanır. Yük sonrası 93.03 MiB değeri yalnızca konteyner toplamıdır; işletim sistemi ve Docker daemon belleğini içermez. Makinenin toplam bellek gereksinimi olarak sunulmamalıdır.

Yazma testindeki `Length failed`, sipariş kimliğinin basamak sayısı arttıkça JSON yanıt uzunluğunun bir bayt değişmesiyle ilişkilendirilmiştir. Apache Bench yanıt uzunluğu farkını uyarı olarak işaretleyebilir. Bağlantı ve istisna sayaçlarının sıfır olması içerik doğruluğunu kanıtlamaz; testte durum kodu ve oluşturulan kayıt sayısı da kaydedilmelidir.

Docker konteyner IP'leri sabit değildir. Servislerin IP yerine Compose DNS adlarıyla çağrılması bu değişime karşı dayanıklılık sağlar. EC2 güvenlik grubu ve `ss` çıktılarının ham kayıtları teslim paketinde olmadığı için ağ doğrulaması yeniden üretilebilir kanıt düzeyinde değildir.

## 7. Sonuç ve Gelecek Çalışmalar

CoffeeTag; Nginx, FastAPI ve PostgreSQL'i Compose ile ayrı konteynerlerde dağıtan, dört tablo üzerinde sipariş akışını işleyen bir uygulamadır. Bridge ağı servisler arası erişimi, `postgres_data` ise veritabanı dosyalarının konteyner yaşam döngüsünden bağımsız saklanmasını sağlar. API ürün, sipariş, durum, istatistik ve müşteri geçmişi işlemlerini sunar. Kod incelemesi, durum API'sinin yalnızca durum adını doğruladığını; izin verilen geçiş sırasını uygulamadığını göstermiştir.

İletilen EC2 ölçüm notları 59.25–78.29 RPS aralığında test sonuçları ve yük sonrası 93.03 MiB konteyner belleği içerir. Ham çıktılar olmadan bu değerler bağımsız olarak doğrulanmış deney sonuçları sayılamaz. Gelecek çalışmada imaj sürümleri sabitlenmeli; `8000` portunun dış erişimi açıkça kısıtlanmalı; EC2 tipi, tarih, Docker/Compose sürümleri, veri hacmi ve ham test çıktıları saklanmalıdır. Farklı eşzamanlılık düzeylerinde tekrarlar alınmalı, p50/p95/p99 gecikmeleri ve hata sınıfları birlikte raporlanmalıdır. Sipariş durum geçişleri sunucu tarafında denetlenebilir, pozitif adet ve boş olmayan müşteri adı kısıtları şemaya eklenebilir. Bu adımlar performans sonuçlarını tekrarlanabilir, güvenlik iddialarını denetlenebilir hale getirir.

## Kaynakça

[1] P. Barham, B. Dragovic, K. Fraser, S. Hand, T. Harris, A. Ho, R. Neugebauer, I. Pratt ve A. Warfield, “Xen and the Art of Virtualization,” *Proceedings of the 19th ACM Symposium on Operating Systems Principles*, 2003, ss. 164–177, doi: [10.1145/945462.945462](https://doi.org/10.1145/945462.945462).

[2] D. Merkel, “Docker: Lightweight Linux Containers for Consistent Development and Deployment,” *Linux Journal*, cilt 2014, sayı 239, Mart 2014. [Çevrimiçi]. Erişim: [Linux Journal makalesi](https://www.linuxjournal.com/content/docker-lightweight-linux-containers-consistent-development-and-deployment).

[3] N. Dragoni, S. Giallorenzo, A. Lluch Lafuente, M. Mazzara, F. Montesi, R. Mustafin ve L. Safina, “Microservices: Yesterday, Today, and Tomorrow,” *Present and Ulterior Software Engineering*, ss. 195–216, 2017, doi: [10.1007/978-3-319-67425-4_12](https://doi.org/10.1007/978-3-319-67425-4_12).

[4] NGINX, “Using nginx as HTTP load balancer” ve “ngx_http_proxy_module,” çevrimiçi teknik dokümantasyon. Erişim: [Load balancing](https://nginx.org/en/docs/http/load_balancing.html), [proxy module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html).

[5] P. Mell ve T. Grance, *The NIST Definition of Cloud Computing*, NIST Special Publication 800-145, Eylül 2011, doi: [10.6028/NIST.SP.800-145](https://doi.org/10.6028/NIST.SP.800-145).

[6] PostgreSQL Global Development Group, “Transactions,” *PostgreSQL 15 Documentation*. Erişim: [PostgreSQL transaction tutorial](https://www.postgresql.org/docs/15/tutorial-transactions.html).

[7] Docker, “Networking in Compose,” *Docker Docs*. Erişim: [Compose networking](https://docs.docker.com/compose/how-tos/networking/).

[8] Docker, “Volumes,” *Docker Docs*. Erişim: [Docker volumes](https://docs.docker.com/engine/storage/volumes/).

[9] FastAPI, “First Steps,” *FastAPI Documentation*. Erişim: [FastAPI tutorial](https://fastapi.tiangolo.com/tutorial/first-steps/).
