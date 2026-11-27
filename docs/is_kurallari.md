
# Halı Saha Yönetim Sistemi - İş Kuralları

## 1. Kullanıcı Yönetimi

- IK-01: Her kullanıcı yönetici, çalışan veya müşteri rollerinden birine sahip olmalıdır. Bir rol birden fazla kullanıcıya atanabilir. Rol kodları admin, employee ve customer olup rol adları değiştirilemez.
- IK-02: Kullanıcıların ad, soyad, e-posta ve parola hash bilgileri zorunludur. E-posta adresleri benzersiz olmalıdır.
- IK-03: Kullanıcı parolaları açık metin olarak saklanmamalı ve kayıt tarihleri otomatik oluşturulmalıdır.
- IK-04: Müşteri ve çalışan varlıkları, kullanıcı üst varlığından türetilmelidir.
- IK-05: Her kullanıcı yalnızca bir alt varlığa ait olmalıdır. Müşteri rolündeki kullanıcılar customers, yönetici ve çalışan rolündeki kullanıcılar employees tablosunda bulunmalıdır. Kullanıcı kimliği üst ve alt tablolarda değiştirilemez.
- IK-06: Müşterilerin telefon numarası zorunludur.
- IK-07: Çalışanların maaş ve işe giriş tarihi zorunludur. Maaş negatif olamaz.

## 2. Saha Yönetimi

- IK-08: Her saha bir saha türüne ait olmalıdır. Bir saha türüne birden fazla saha bağlanabilir.
- IK-09: Sahanın adı, kapasitesi ve saatlik ücreti zorunludur. Kapasite ve saatlik ücret sıfırdan büyük olmalıdır.
- IK-10: Yeni sahalar varsayılan olarak aktif olmalıdır. Aktif olmayan sahalara yeni rezervasyon yapılamaz.
- IK-11: Rezervasyon saat dilimleri tam saatlerde başlamalı, bir saat sürmeli ve tekrarlanmamalıdır. Rezervasyonlarda kullanılmış saat dilimlerinin başlangıç ve bitiş saatleri değiştirilemez.
- IK-12: Her bakım kaydı bir sahaya ait olmalıdır. Bakım açıklaması, başlangıç ve bitiş zamanı zorunludur. Bitiş zamanı başlangıçtan sonra olmalıdır.
- IK-13: Bakım durumu scheduled, in_progress, completed veya cancelled değerlerinden biri olmalıdır. Bakım birden fazla saat veya gün sürebilir.
- IK-14: Planlanan veya devam eden bakımlarla rezervasyonlar çakışmamalıdır. Mevcut rezervasyonlarla çakışacak şekilde bakım oluşturulamaz veya güncellenemez.

## 3. Rezervasyon ve Kampanya Yönetimi

- IK-15: Her rezervasyon bir müşteriye, bir sahaya ve bir saat dilimine ait olmalıdır. Rezervasyon sahibi sonradan değiştirilemez.
- IK-16: Aynı saha, tarih ve saat diliminde birden fazla iptal edilmemiş rezervasyon bulunamaz.
- IK-17: İptal edilen rezervasyonlar ilgili saat diliminin yeniden kiralanmasını engellemez.
- IK-18: Rezervasyon durumu pending, confirmed, completed veya cancelled olmalıdır. Yeni rezervasyonlar varsayılan olarak pending durumunda oluşturulmalıdır.
- IK-19: Rezervasyon tarihi zorunludur, oluşturulma tarihi otomatik kaydedilmelidir. Geçmiş tarih ve saate yeni rezervasyon yapılamaz.
- IK-20: Her rezervasyona en fazla bir kampanya uygulanabilir. Kampanya kullanımı isteğe bağlıdır.
- IK-21: Kampanya indirim oranı sıfırdan büyük ve en fazla yüzde 100 olmalıdır. Kampanya tarihleri geçerli olmalı ve rezervasyon tarihi kampanya aralığında bulunmalıdır.
- IK-22: Rezervasyon tutarı saha ücreti ve varsa kampanya indirimi üzerinden hesaplanmalıdır. Sonraki fiyat değişiklikleri mevcut rezervasyonların tutarını otomatik olarak değiştirmemelidir.
- IK-23: Rezervasyon durumları geçerli sırayla değiştirilmelidir. Saat dilimi sona ermeden rezervasyon tamamlanamaz. Tamamlanan veya iptal edilen rezervasyonlar yeniden aktif hale getirilemez. İptal öncesinde bağlı maç kaydı kaldırılmalı, bekleyen ödemeler sonlandırılmalı ve tamamlanmış ödemeler iade edilmiş duruma getirilmelidir.
- IK-24: Yalnızca tamamlanan rezervasyonlara, rezervasyon sahibi tarafından en fazla bir değerlendirme yapılabilir. Puan 1 ile 5 arasında olmalı, yorum isteğe bağlı ve değerlendirme tarihi otomatik olmalıdır.

## 4. Ödeme Yönetimi

- IK-25: Her ödeme bir rezervasyona ve bir ödeme yöntemine ait olmalıdır. Ödeme tutarı sıfırdan büyük olmalıdır.
- IK-26: Bir rezervasyon için kapora dahil birden fazla ödeme yapılabilir.
- IK-27: Tamamlanan ödemelerin toplamı rezervasyon tutarını aşamaz. Rezervasyon tutarı da tahsil edilmiş ödeme toplamının altına düşürülemez.
- IK-28: Ödeme durumu pending, completed, failed veya refunded olmalıdır. Yeni ödeme kayıtlarının varsayılan durumu pending, ödeme tarihi otomatik olmalıdır.
- IK-29: İptal edilen rezervasyonlara yeni tahsilat yapılamaz. Kalan borç hesabında yalnızca tamamlanmış ödemeler dikkate alınmalıdır.
- IK-30: Ödeme durum geçişleri geçerli sırayla yapılmalı, yalnızca tamamlanmış ödemeler tam tutar üzerinden iade edilebilmelidir. İptal edilen rezervasyonların iade işlemleri yönetilmelidir. İptal işleminden önce bu durum geçişleri tamamlanmalıdır; gerçek para iadesi uygulama sorumluluğundadır.

## 5. Takım ve Lig Yönetimi

- IK-31: Her takımın bir adı ve sistemde müşteri olarak kayıtlı bir kaptanı bulunmalıdır.
- IK-32: Takım kaptanı kendi takımının üyesi olmalıdır. Yeni kaptan belirlenmeden mevcut kaptanın üyeliği kaldırılamaz.
- IK-33: Bir müşteri birden fazla takıma, bir takım birden fazla müşteriye sahip olabilir. Aynı müşteri aynı takıma tekrar eklenemez. Katılım tarihi otomatik oluşturulmalıdır.
- IK-34: Bir takımın lige katılması zorunlu değildir. Bir takım en fazla bir lige, bir lig birden fazla takıma sahip olabilir. Mevcut lig maçlarıyla tutarsızlık oluşturacak lig değişikliği yapılamaz.
- IK-35: Lig adı, başlangıç ve bitiş tarihleri zorunludur. Bitiş tarihi başlangıç tarihinden önce olamaz. Lig tarihleri mevcut maçları tarih aralığı dışında bırakamaz.
- IK-36: Her maç bir rezervasyona bağlı olmalıdır. Bir rezervasyon için en fazla bir maç oluşturulabilir. İptal edilmiş rezervasyona yeni maç bağlanamaz.
- IK-37: Her maçın ev sahibi ve deplasman takımları farklı olmalıdır.
- IK-38: Bir maçın lige bağlı olması zorunlu değildir. Lig maçlarında her iki takım da ilgili lige ait olmalı ve maç tarihi lig tarihleri arasında bulunmalıdır. Bağlı rezervasyonun tarih değişikliği de lig tarihleriyle uyumlu olmalıdır.
- IK-39: Maçın saha, tarih ve saat bilgileri bağlı olduğu rezervasyon üzerinden alınmalıdır.
- IK-40: Maç skorları negatif olamaz. İki skor birlikte girilmeli veya ikisi de boş bırakılmalıdır. Yalnızca tamamlanan rezervasyonlara ait maçlara skor girilebilir.

## 6. Genel Veri Bütünlüğü ve Güvenlik

- IK-41: Her tablo bir birincil anahtara sahip olmalı ve tablolar arasındaki ilişkiler yabancı anahtarlarla korunmalıdır.
- IK-42: Zorunlu alanlar boş bırakılamaz. Rol, saha türü ve ödeme yöntemi isimleri benzersiz olmalıdır. Silme işlemleri ilişkili kayıtların bütünlüğünü bozmamalıdır.
- IK-43: Birden fazla tabloyu etkileyen işlemlerde gerektiğinde transaction kullanılmalı ve eş zamanlı işlemler veri bütünlüğünü bozmamalıdır.
- IK-44: Kullanıcılar yalnızca rollerine uygun işlemleri gerçekleştirebilmelidir. Veritabanı bağlantı bilgileri ve parolalar GitHub üzerinde açık şekilde paylaşılmamalıdır.
- IK-45: Geçmiş rezervasyon ve ödeme kayıtlarının korunması esas alınmalıdır. Yalnızca bekleyen rezervasyonlar ve bekleyen/başarısız ödemeler, yabancı anahtar kısıtları izin verdiğinde silinebilir; tamamlanmış veya iade edilmiş ödemeler silinemez.

## Uygulama ve doğrulama notu

- Veri tabanı kuralları SQL kısıtları, fonksiyonlar ve triggerlar ile uygulanır. Parola hashleme, oturum/rol yetkilendirmesi ve değerlendirme sahibinin doğrulanması backend sorumluluğundadır.
- 12–28 numaralı otomatik testler kullanıcı tarafından PostgreSQL üzerinde başarılı olarak raporlanmıştır. Eş zamanlı bağlantı testleri ve uygulama entegrasyonu henüz doğrulanmamıştır.
