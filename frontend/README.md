# GreenField – Halı Saha Yönetim Arayüzü

## İçerik
- `index.html`: Yönetici giriş ekranı.
- `dashboard.html`: Yönetim paneli taslağı.
- `reservations.html`: Rezervasyon listeleme, filtreleme, ekleme, detay görüntüleme ve düzenleme.
- `css/style.css`: Mevcut GreenField tasarım dosyası.
- `js/login.js`: Giriş formu kontrolü.
- `js/reservations.js`: Tarayıcı `localStorage` alanında çalışan rezervasyon işlemleri.
- `archive/reservations_backup.js.txt`: Önceki bozuk yedek dosyanın yalnızca arşiv kopyası; sayfada kullanılmaz.

## Çalıştırma
1. Bu klasörü VS Code ile aç.
2. `index.html` dosyasını tarayıcıda aç veya VS Code Live Server ile çalıştır.
3. Rezervasyon ekranına geçmek için yönetim panelinden **Rezervasyonlar** bağlantısını kullan.

## Önemli entegrasyon notu
Bu teslimdeki giriş ve rezervasyon işlemleri gerçek API bağlantısı yapmaz. Giriş formu yalnızca alan kontrolü yapar. Rezervasyonlar tarayıcıdaki `localStorage` içinde saklanır; farklı cihazlar veya tarayıcılar arasında paylaşılmaz. Dashboard istatistikleri örnek veridir.

Gerçek backend entegrasyonu için Yavuz'un API adresleri ve istek/yanıt sözleşmesiyle bağlantı kurulmalıdır. Bu pakette backend, veritabanı veya API dosyaları değiştirilmemiştir.

## Teslim notları
- Yalnızca mevcut üç HTML ekranı korunup iyileştirildi.
- Henüz projede bulunmayan Sahalar, Müşteriler, Ödemeler, Takım Yönetimi, Bakım İşlemleri ve Ayarlar ekranları aktif bağlantı gibi gösterilmez.
- `archive/reservations_backup.js.txt` çalıştırılabilir JavaScript değildir; eski yedek kaybolmasın diye arşivlenmiştir.
