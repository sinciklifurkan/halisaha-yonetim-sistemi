# GreenField — API entegrasyonu

Aleyna'nın orijinal yeşil CSS tasarımı ve giriş sayfası korunmuştur. Yönetim ve rezervasyon ekranları gerçek FastAPI JSON verilerine bağlanmıştır. Tarayıcıda rezervasyon saklayan localStorage ve örnek istatistikler kullanılmaz. JWT yalnızca oturum boyunca sessionStorage içinde tutulur.

## Windows çalıştırma (test kopyası)
Backend klasöründe etkin sanal ortam ve halisaha_test_db bağlantısı ile:

    python -m uvicorn app.main:app --port 8000 --loop asyncio:SelectorEventLoop

İkinci terminalde frontend klasöründe:

    python -m http.server 5500 --bind 127.0.0.1

Tarayıcı: http://127.0.0.1:5500/index.html

API adresi js/api.js içinde. Port 5500 backend'in varsayılan CORS izinlerinde bulunur. Gerçek parolaları dosyalara gömmeyin. Örnek hesaplar SQL seed dosyasında bulunur. Ödeme işlemleri banka entegrasyonu değil, kayıt yönetimidir.

## Kontroller
Yönetici olarak giriş, müşteri arama, müsait saha, fiyat, rezervasyon ekleme, bekleyen rezervasyonu onaylama ve ayrı bir bekleyen rezervasyonu gerçek DELETE ile silme; günlük gelir; müşteri rolü ve yetki kısıtları. Sahaları silme işlemi pasifleştirmedir. API hataları ekranda gösterilir.

Bu sürüm API sözleşmesi ve kaynak koda göre hazırlanmıştır. JS sözdizimi kontrolü yapılmıştır; gerçek Windows tarayıcı ve uçtan uca testleri henüz yapılmamıştır. Her API için ayrı arayüz testi tamamlanmış sayılmaz.
