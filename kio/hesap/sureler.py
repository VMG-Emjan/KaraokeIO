"""Üyelikte saklama ve geçerlilik süreleri: tek yerde.

Saklama süreleri `Verilecek Kararlar/Bekleyen Kararlar.md` 2.6'nın cevabıyla kesinleşir; o güne dek önerilen (a)
sütunu kullanılır. Değer değişirse aydınlatma tablosu da değişir (Değişmez #34).
"""
GUN = 86400.0

SILME_GUN = 30            # hesap silinince hemen kapanır, veri bu kadar gün içinde silinir (yanlışlıkla silmeye ve yedeklere pay)
OLAY_GUN = 90             # olay günlüğü (giriş, parola değişimi, silme)
OTURUM_GUN = 30           # kullanılmayan oturum bu kadar gün sonra düşer; çerezin ömrü de bu
DOGRULANMAMIS_GUN = 7     # doğrulanmayan hesap silinir
ONAY_YIL = 3              # koşul ve ticari ileti onay kaydı, onay bittikten sonra (ispat; süre hukukçuyla doğrulanır)
IYS_ISLENEN_GUN = 30      # İYS'ye işlenmiş kuyruk satırı bu kadar gün sonra silinir (işlenmemiş satır bekler)

DOGRULAMA_SAAT = 24       # e-posta doğrulama ve e-posta değiştirme bağlantısı
SIFIRLAMA_SAAT = 1        # parola sıfırlama bağlantısı (tek kullanımlık)
OTURUM_YENILE = 3600.0    # oturumun "son görülme"si en sık bu aralıkla yazılır (her istekte DB'ye yazılmasın)
