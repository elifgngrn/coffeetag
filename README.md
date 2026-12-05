# CoffeeTag

CoffeeTag, kahve siparişlerini ve barista hazırlık kuyruğunu yöneten web tabanlı POS uygulamasıdır. Müşteri arayüzü ürünleri ve siparişleri gösterir; barista sipariş durumlarını günceller. Finansal özetler ve müşteri sipariş geçmişi API üzerinden sunulur.

## Mimari

Uygulama Docker Compose ile üç serviste çalışır:

- **frontend:** Nginx, `frontend/index.html` dosyasını sunar ve `/api/` isteklerini backend'e aktarır.
- **backend:** Python 3.11, FastAPI ve psycopg2 ile REST API'yi çalıştırır.
- **db:** PostgreSQL 15, ürün ve sipariş verilerini saklar.

Servisler `coffee_bridge_network` adlı bridge ağı üzerinden servis adlarıyla haberleşir. PostgreSQL verisi `postgres_data` named volume'unda tutulur. Şema ve ilk menü verileri `database/init.sql` dosyasından, volume ilk oluşturulduğunda yüklenir.

## Gereksinimler

- Docker Engine
- Docker Compose v2

## Çalıştırma

Proje kök dizininde:

```bash
docker compose up -d --build
```

- Web arayüzü: <http://localhost>
- API dokümantasyonu: <http://localhost:8000/docs>
- Sağlık kontrolü: <http://localhost/api/health>

Servis durumlarını görmek ve günlükleri izlemek için:

```bash
docker compose ps
docker compose logs -f backend
```

İlk veritabanı kurulumunda `init.sql` uygulanır. Mevcut veriyi korumak için `docker compose down` kullanın. `docker compose down -v` PostgreSQL volume'unu ve içindeki verileri siler; yeniden başlatmada ilk kurulum verileri tekrar yüklenir.

## API uçları

| Metot | Uç | Açıklama |
|---|---|---|
| `GET` | `/api/health` | API'yi ve PostgreSQL bağlantısını kontrol eder. |
| `GET` | `/api/products` | Ürünleri kategori bilgileriyle listeler. |
| `POST` | `/api/orders` | Yeni sipariş ve ürün kalemlerini kaydeder. |
| `GET` | `/api/orders` | Siparişleri ve kalemlerini listeler; `status_filter` ile süzülebilir. |
| `PATCH` | `/api/orders/{id}/status` | Sipariş durumunu günceller. |
| `GET` | `/api/stats` | Hasılat, sipariş adetleri ve öne çıkan ürün istatistiklerini döndürür. |
| `GET` | `/api/customers/{customer_name}` | Müşteri özeti ve sipariş geçmişini döndürür. |

Sipariş durumları uygulamadaki akışa göre `Pending`, `Preparing`, `Ready` ve `Completed` değerlerini kullanır.

## Veritabanı

Veri modeli dört tablodan oluşur:

| Tablo | İçerik |
|---|---|
| `categories` | Menü kategorileri |
| `products` | Kategoriye bağlı ürünler, fiyat ve satış uygunluğu |
| `orders` | Müşteri, durum, toplam tutar ve zaman bilgileri |
| `order_items` | Sipariş kalemleri, adet ve sipariş anındaki birim fiyat |

## Ağ ve portlar

Compose, Nginx için `80:80` ve API için `8000:8000` port eşlemesi yapar. PostgreSQL'in `5432` portu host'a yayımlanmaz; yalnızca Compose ağı içindeki servisler erişir. EC2 dağıtımında dış erişim kuralları güvenlik grubu ve host firewall üzerinden yönetilir. API portu 8000'in internete açılması gerekmiyorsa bu erişimi bulut ağ kurallarında kapalı tutun.

Compose geliştirme parolaları içerir. Gerçek dağıtımda veritabanı parolasını güvenli secret veya ortam değişkeni olarak sağlayın.

## EC2 deney sonuçları

Proje deneyleri AWS EC2 `eu-north-1` bölgesindeki Ubuntu konteyner ortamında, `16.192.76.131` adresli makinede yürütüldü. Aşağıdaki Apache Bench sonuçları bu ortamda kaydedildi:

| Senaryo | Uç | İstek / eşzamanlılık | RPS | Ortalama (ms) | Medyan (ms) | P95 (ms) | Hata |
|---|---|---:|---:|---:|---:|---:|---:|
| Düşük | `GET /api/products` | 100 / 10 | 64.63 | 154.72 | 135 | 191 | %0 |
| Orta | `GET /api/products` | 1,000 / 50 | 72.55 | 689.15 | 682 | 815 | %0 |
| Yüksek | `GET /api/stats` | 5,000 / 200 | 59.25 | 3,375.76 | 3,371 | 3,506 | %0 |
| Yazma | `POST /api/orders` | 500 / 25 | 78.29 | 319.33 | 319 | 409 | Connect: 0; Exceptions: 0 |

Yazma denemesinde sipariş numarasının basamak sayısı arttıkça yanıt gövdesi 97 bayttan 98 bayta çıktı ve Apache Bench içerik uzunluğu uyarısı verdi. Bu ölçümler belirtilen EC2 yapılandırmasında kaydedilmiştir.

## Kaynak dosyaları

- `backend/main.py` — FastAPI uçları ve sipariş iş mantığı
- `frontend/index.html` — tek dosyalı arayüz, CSS ve JavaScript
- `database/init.sql` — tablo şeması ve başlangıç verileri
- `docker-compose.yml` — servisler, ağ, portlar ve kalıcı volume
- `img/` — sistem, veri modeli ve akış diyagramları

