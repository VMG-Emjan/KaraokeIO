"""Yerel ağ için kendinden imzalı HTTPS sertifikası.

Telefon tarayıcıları mikrofona sadece güvenli bağlantıda (HTTPS) izin veriyor.
Ev ağında gerçek bir sertifika olamayacağı için kendinden imzalı bir sertifika
üretilir; her telefonda ilk açılışta bir kez "güvenli değil" uyarısı onaylanır.
Sertifika bilgisayarın yerel IP adreslerini kapsar; adres değişirse yenilenir.
"""
from __future__ import annotations

import datetime as dt
import ipaddress
import socket
from pathlib import Path

CERT_DIR = Path.home() / ".cache" / "karaokeio" / "party"


PHYSICAL = ("wi-fi", "wifi", "wlan", "wireless", "ethernet", "eth", "en")
VIRTUAL = ("vethernet", "virtual", "vpn", "wireguard", "wg", "tun", "tap", "tailscale",
           "zerotier", "docker", "vbox", "vmware", "hyper-v", "loopback")


def _rank(name: str) -> int:
    n = name.lower()
    if any(v in n for v in VIRTUAL):
        return 2
    return 0 if n.startswith(PHYSICAL) else 1


def lan_ips() -> list[str]:
    """Bilgisayarın IPv4 adresleri; asıl Wi-Fi/Ethernet ilk sırada.

    Varsayılan rota tek başına yetmez: VPN (ör. WireGuard) açıkken rota tünelden
    geçer ve telefonların ulaşamayacağı tünel adresi seçilirdi. Arayüz adları
    psutil ile okunur; tanınmayan adlar (ör. WireGuard tünelinin kendi adı)
    fiziksel adlardan sonra gelir."""
    try:
        import psutil
        stats = psutil.net_if_stats()
        found = [(_rank(name), ip.address) for name, addrs in psutil.net_if_addrs().items()
                 if stats.get(name) is None or stats[name].isup
                 for ip in addrs if ip.family == socket.AF_INET
                 and not ip.address.startswith(("127.", "169.254."))]
        if found:
            return [ip for _, ip in sorted(found, key=lambda f: f[0])]
    except ImportError:
        pass
    ips: list[str] = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))     # paket gönderilmez, sadece rota seçilir
            ips.append(s.getsockname()[0])
    except OSError:
        pass
    for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
        ip = info[4][0]
        if ip not in ips and not ip.startswith("127."):
            ips.append(ip)
    return ips


def ensure_cert(ips: list[str]) -> tuple[Path, Path]:
    """(sertifika, anahtar) yolları; IP'leri kapsamıyorsa yeniden üretir."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    CERT_DIR.mkdir(parents=True, exist_ok=True)
    cert_path, key_path = CERT_DIR / "cert.pem", CERT_DIR / "key.pem"
    wanted = {ipaddress.ip_address(ip) for ip in ips + ["127.0.0.1"]}
    if cert_path.exists() and key_path.exists():
        cert = x509.load_pem_x509_certificate(cert_path.read_bytes())
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        still_valid = cert.not_valid_after_utc > dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=7)
        if wanted <= set(san.get_values_for_type(x509.IPAddress)) and still_valid:
            return cert_path, key_path

    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "KaraokeIO parti")])
    now = dt.datetime.now(dt.timezone.utc)
    cert = (x509.CertificateBuilder()
            .subject_name(name).issuer_name(name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - dt.timedelta(days=1))
            .not_valid_after(now + dt.timedelta(days=825))
            .add_extension(x509.SubjectAlternativeName(
                [x509.DNSName("localhost")] + [x509.IPAddress(ip) for ip in sorted(wanted, key=str)]),
                critical=False)
            .sign(key, hashes.SHA256()))
    key_path.write_bytes(key.private_bytes(serialization.Encoding.PEM,
                                           serialization.PrivateFormat.PKCS8,
                                           serialization.NoEncryption()))
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return cert_path, key_path
