"""Hesap e-postaları: metinler (Türkçe / İngilizce) ve gönderim sürücüleri.

Sürücüler tek arayüzün arkasında: `await surucu.gonder(kime, konu, metin)`.
- DosyaSurucu: e-postayı klasöre JSON olarak yazar; ağ yok. Sınamada ve yerelde kullanılır.
- BrevoSurucu: Brevo'nun HTTP API'si (karar 4.5 b), aiohttp ile; yeni paket gerekmez. Anahtar ortam değişkeninden
  ya da `.env`'den DEĞİL, ayrı gizli klasördeki dosyadan okunur (`gonder.py --cal` `.env`'i baştan yazıyor).
  Gerçek gönderim Aşama 4'te denenecek; o güne dek yayında kullanılmaz (KIO Herkese Açılış Devri §4.2).

Bu e-postalar işlemseldir (doğrulama, sıfırlama, güvenlik bildirimi): ticari ileti değildir, onay gerekmez.
Kampanya e-postası bu modülden gönderilmez.
"""
from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

import aiohttp

METIN = {
    "dogrula": {
        "tr": ("KaraokeIO: e-postanı doğrula",
               "Merhaba,\n\nKaraokeIO hesabını açmak için bu bağlantıya tıkla:\n{bag}\n\nBağlantı 24 saat geçerlidir ve bir kez kullanılır. "
               "Bu hesabı sen açmadıysan bir şey yapman gerekmez; doğrulanmayan hesap 7 gün içinde silinir."),
        "en": ("KaraokeIO: verify your e-mail",
               "Hello,\n\nClick this link to open your KaraokeIO account:\n{bag}\n\nThe link is valid for 24 hours and works once. "
               "If you didn't create this account, you don't need to do anything; an unverified account is deleted within 7 days."),
    },
    "zaten": {
        "tr": ("KaraokeIO: bu adresle zaten bir hesap var",
               "Merhaba,\n\nBu e-posta adresiyle yeni bir hesap açılmak istendi, ama bu adresle zaten bir KaraokeIO hesabı var. "
               "Giriş yapabilir ya da parolanı sıfırlayabilirsin:\n{bag}\n\nBu isteği sen yapmadıysan bir şey yapman gerekmez."),
        "en": ("KaraokeIO: there's already an account with this address",
               "Hello,\n\nSomeone tried to create a new account with this e-mail address, but a KaraokeIO account already uses it. "
               "You can sign in or reset your password:\n{bag}\n\nIf this wasn't you, you don't need to do anything."),
    },
    "kapali": {
        "tr": ("KaraokeIO: bu adresteki hesap kapatıldı",
               "Merhaba,\n\nBu e-posta adresiyle yeni bir hesap açılmak istendi. Bu adresteki hesap kapatıldı ve verileri en geç {tarih} "
               "tarihinde silinecek. O güne dek aynı adresle yeni hesap açılamaz."),
        "en": ("KaraokeIO: the account with this address was closed",
               "Hello,\n\nSomeone tried to create a new account with this e-mail address. The account with this address was closed and "
               "its data will be deleted by {tarih} at the latest. Until then a new account can't be created with the same address."),
    },
    "sifirla": {
        "tr": ("KaraokeIO: parolanı sıfırla",
               "Merhaba,\n\nParolanı yenilemek için bu bağlantıya tıkla:\n{bag}\n\nBağlantı 1 saat geçerlidir ve bir kez kullanılır. "
               "Bu isteği sen yapmadıysan bir şey yapman gerekmez; parolan değişmez."),
        "en": ("KaraokeIO: reset your password",
               "Hello,\n\nClick this link to set a new password:\n{bag}\n\nThe link is valid for 1 hour and works once. "
               "If this wasn't you, you don't need to do anything; your password stays the same."),
    },
    "parola_degisti": {
        "tr": ("KaraokeIO: parolan değişti",
               "Merhaba,\n\nKaraokeIO hesabının parolası değişti ve öteki cihazlardaki oturumlar kapatıldı. "
               "Bunu sen yapmadıysan hemen parolanı sıfırla:\n{bag}"),
        "en": ("KaraokeIO: your password was changed",
               "Hello,\n\nThe password of your KaraokeIO account was changed and the sessions on other devices were closed. "
               "If this wasn't you, reset your password right away:\n{bag}"),
    },
    "eposta_yeni": {
        "tr": ("KaraokeIO: yeni e-posta adresini doğrula",
               "Merhaba,\n\nKaraokeIO hesabının e-posta adresini bu adresle değiştirmek için bağlantıya tıkla:\n{bag}\n\n"
               "Bağlantı 24 saat geçerlidir ve bir kez kullanılır. Bu isteği sen yapmadıysan bir şey yapman gerekmez."),
        "en": ("KaraokeIO: verify your new e-mail address",
               "Hello,\n\nClick this link to change your KaraokeIO account's e-mail address to this one:\n{bag}\n\n"
               "The link is valid for 24 hours and works once. If this wasn't you, you don't need to do anything."),
    },
    "eposta_eski": {
        "tr": ("KaraokeIO: e-posta adresin değiştirilmek isteniyor",
               "Merhaba,\n\nKaraokeIO hesabının e-posta adresi için değişiklik istendi. Yeni adres doğrulanınca giriş o adresle yapılır. "
               "Bunu sen yapmadıysan hemen parolanı değiştir:\n{bag}"),
        "en": ("KaraokeIO: a change of your e-mail address was requested",
               "Hello,\n\nA change of your KaraokeIO account's e-mail address was requested. Once the new address is verified, "
               "you sign in with that address. If this wasn't you, change your password right away:\n{bag}"),
    },
    "silindi": {
        "tr": ("KaraokeIO: hesabın kapatıldı",
               "Merhaba,\n\nKaraokeIO hesabın kapatıldı. Verilerin en geç {tarih} tarihinde silinecek. "
               "Hesabı yanlışlıkla sildiysen bu tarihten önce bize yaz."),
        "en": ("KaraokeIO: your account was closed",
               "Hello,\n\nYour KaraokeIO account was closed. Your data will be deleted by {tarih} at the latest. "
               "If you deleted the account by mistake, write to us before that date."),
    },
}


def hazirla(tur: str, dil: str, **alanlar) -> tuple[str, str]:
    """→ (konu, metin). Bilinmeyen dil Türkçe sayılır."""
    konu, metin = METIN[tur]["en" if dil == "en" else "tr"]
    return konu, metin.format(**alanlar)


class DosyaSurucu:
    """E-postayı <klasör>/<sıra>.json olarak yazar: {kime, konu, metin, zaman}."""

    def __init__(self, klasor: Path):
        self.klasor = Path(klasor)
        self.klasor.mkdir(parents=True, exist_ok=True)
        self.sira = len(list(self.klasor.glob("*.json")))

    async def gonder(self, kime: str, konu: str, metin: str) -> bool:
        self.sira += 1
        (self.klasor / f"{self.sira:06d}.json").write_text(
            json.dumps({"kime": kime, "konu": konu, "metin": metin, "zaman": time.time()}, ensure_ascii=False, indent=1), encoding="utf-8")
        return True


class BrevoSurucu:
    """Brevo işlemsel e-posta API'si: POST https://api.brevo.com/v3/smtp/email (başlık `api-key`).
    Hata olursa adres ve içerik günlüğe yazılmaz, yalnız durum kodu."""

    ADRES = "https://api.brevo.com/v3/smtp/email"

    def __init__(self, anahtar: str, gonderen: str, ad: str = "KaraokeIO"):
        self.anahtar, self.gonderen, self.ad = anahtar, gonderen, ad

    async def gonder(self, kime: str, konu: str, metin: str) -> bool:
        govde = {"sender": {"email": self.gonderen, "name": self.ad}, "to": [{"email": kime}], "subject": konu, "textContent": metin}
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as s:
                async with s.post(self.ADRES, json=govde, headers={"api-key": self.anahtar, "accept": "application/json"}) as r:
                    if r.status >= 300:
                        print(f"hesap e-postası gönderilemedi: sağlayıcı {r.status}", file=sys.stderr, flush=True)
                    return r.status < 300
        except (aiohttp.ClientError, asyncio.TimeoutError, TimeoutError) as e:
            print(f"hesap e-postası gönderilemedi: {type(e).__name__}", file=sys.stderr, flush=True)
            return False


def sec(klasor: Path, tur: str = "dosya", gizli: Path | None = None, gonderen: str = ""):
    """Sürücü: "dosya" (varsayılan; <klasör>/eposta/) ya da "brevo" (anahtar <gizli>/brevo_anahtar, gönderen adres şart)."""
    if tur == "brevo":
        f = Path(gizli or "") / "brevo_anahtar"
        if not gizli or not f.exists() or not gonderen:
            raise SystemExit("hesap e-postası: brevo için gizli klasörde brevo_anahtar ve gönderen adres gerekir")
        return BrevoSurucu(f.read_text(encoding="utf-8").strip(), gonderen)
    return DosyaSurucu(Path(klasor) / "eposta")
