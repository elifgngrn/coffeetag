# CoffeeTag mimari ve uygulama modeli

Bu belge mevcut kaynak kodu temel alır. Üretim/bulut ortamı dağıtımının kanıtı değildir; Docker Compose topolojisinin ve kodlanan sipariş akışının modelidir.

## Materyal ve bileşenler

| Bileşen | Teknoloji | Görev |
|---|---|---|
| Web arayüzü | HTML, CSS, JavaScript | Menü, sepet, sipariş ve barista kuyruğu |
| Web sunucusu ve ters vekil | Nginx | Statik arayüzü sunar, `/api/` isteklerini backend'e aktarır |
| Uygulama servisi | Python, FastAPI, Uvicorn | Ürün ve sipariş API uçları; sipariş tutarını sunucu tarafında hesaplar |
| Veritabanı | PostgreSQL 15 | Menü, sipariş ve sipariş kalemlerini saklar |
| Sanallaştırma/paketleme | Docker Compose | Web, API ve DB'yi ayrı konteynerlerde çalıştırır; bridge ağı ve kalıcı DB volume'u tanımlar |

## Mimari ve ağ topolojisi

```mermaid
flowchart LR
    U[Kullanıcı tarayıcısı] -->|HTTP :80| F[Nginx / frontend konteyneri]
    F -->|/api/*, Docker DNS: backend:8000| A[FastAPI / backend konteyneri]
    A -->|PostgreSQL protokolü, db:5432| D[(PostgreSQL / db konteyneri)]
    D --- V[(postgres_data kalıcı volume)]
    F --- N[coffee_bridge_network]
    A --- N
    D --- N
    U -. Compose ayrıca host :8000 portunu yayımlar .-> A
```

Compose yapılandırması Nginx için host'un 80 portunu ve API için 8000 portunu yayımlar. PostgreSQL portu host'a yayımlanmamıştır. Bulut dağıtımında güvenlik grubu/firewall bu gerçek topolojiye göre daraltılmalı; API portunun doğrudan dışarı açılması gerekip gerekmediği değerlendirilmelidir.

## Sipariş oluşturma akışı

```mermaid
flowchart TD
    S([Başla]) --> M[İstemci müşteri adını ve ürün/adet listesini gönderir]
    M --> I{Liste boş mu?}
    I -->|Evet| E[400: Sipariş en az bir ürün içermeli]
    I -->|Hayır| T[DB bağlantısı aç ve transaction başlat]
    T --> O[PENDING sipariş kaydı oluştur]
    O --> U{Her sipariş kalemi için ürünü bul}
    U -->|Bulunamadı| R[Transaction rollback; hata dön]
    U -->|Bulundu| H[DB ürün fiyatını al; kalem ve toplamı hesapla]
    H --> D{Başka kalem var mı?}
    D -->|Evet| U
    D -->|Hayır| G[Toplamı siparişe yaz ve commit et]
    G --> C[201 ve sipariş özeti dön]
    E --> F([Bitiş])
    R --> F
    C --> F
```

### Sipariş oluşturma sözde kodu

```text
siparis_olustur(musteri, kalemler):
    eğer kalemler boşsa 400 hatası dön
    transaction başlat
    siparişi PENDING ve toplam 0 ile ekle
    toplam = 0
    her kalem için:
        ürünü veritabanından bul
        ürün yoksa transaction'ı geri al ve 404 dön
        kalem tutarı = veritabanındaki fiyat * istenen adet
        sipariş kalemini birim fiyatla kaydet
        toplamı artır
    sipariş toplamını güncelle
    transaction'ı commit et
    sipariş kimliği, PENDING durumu ve toplamı dön
```

## Sipariş durum modeli

```mermaid
stateDiagram-v2
    [*] --> PENDING: Sipariş oluşturuldu
    PENDING --> PREPARING: Barista hazırlamaya başlar
    PREPARING --> READY: Barista hazır işaretler
    READY --> COMPLETED: Teslim edildi
    PENDING --> CANCELLED: API durum güncellemesi
    PREPARING --> CANCELLED: API durum güncellemesi
    READY --> CANCELLED: API durum güncellemesi
    COMPLETED --> CANCELLED: API durum güncellemesi
```

Arayüz `PENDING → PREPARING → READY → COMPLETED` adımlarını sunar. API ise izin verilen beş durumdan herhangi birine geçişi kabul ediyor; geçiş sırasını doğrulamıyor ve arayüzde iptal düğmesi yok. Diyagramdaki CANCELLED okları API'nin mevcut kabul ettiği genel güncelleme davranışını gösterir. Daha sıkı bir yaşam döngüsü istenirse geçiş matrisi API'de ayrıca uygulanmalıdır.

## Varlık-ilişki modeli (ERD)

```mermaid
erDiagram
    CATEGORIES ||--o{ PRODUCTS : siniflandirir
    ORDERS ||--|{ ORDER_ITEMS : icerir
    PRODUCTS ||--o{ ORDER_ITEMS : secilir

    CATEGORIES {
        int id PK
        varchar name
        text description
    }
    PRODUCTS {
        int id PK
        int category_id FK
        varchar name
        decimal price
        boolean is_available
    }
    ORDERS {
        int id PK
        varchar customer_name
        order_status status
        decimal total_amount
        timestamptz created_at
        timestamptz updated_at
    }
    ORDER_ITEMS {
        int id PK
        int order_id FK
        int product_id FK
        int quantity
        decimal unit_price
    }
```

Sipariş kalemindeki `unit_price`, sipariş anındaki fiyatı saklar. `products.price` sonradan değişse bile geçmiş sipariş kalemi bu fiyatı korur. Kategori silme ürünleri `ON DELETE CASCADE` ile siler; sipariş kalemlerinin ürün bağlantısında silme politikası ayrıca tanımlanmamıştır.

## Modelden çıkan uygulama notları

- API, boş sipariş listesini reddediyor; ancak adet değerinin pozitifliğini ve müşteri adının boş olmadığını backend tarafında doğrulamıyor. Negatif/sıfır adetler engellenmeli.
- Ürün sorgusunda `/api/products` yalnızca mevcut ürünleri listeliyor; sipariş oluşturma sorgusu ürünün `is_available` değerini denetlemiyor.
- `/api/orders` listeleme sorgusu `INNER JOIN` kullandığından kalemsiz siparişleri sonuçta göstermez.
- Sipariş durum güncellemesi geçerli durum adını doğruluyor; izin verilen durumlar arası geçişi doğrulamıyor.
- Bu notlar kod incelemesinden çıkarılmıştır; deney sonucu değildir.
