# Code signing policy

Free code signing provided by [SignPath.io](https://about.signpath.io/), certificate by
[SignPath Foundation](https://signpath.org/).

> Status: application submitted to the SignPath Foundation (December 2026). Until it is approved, release
> installers are unsigned.

## What is signed

Only the Windows installer (`KaraokeIO-Kurulum-<version>.exe`) and the application executable built from this
repository by the GitHub Actions workflow [`.github/workflows/derle.yml`](.github/workflows/derle.yml). Every
signed file comes from a tagged commit (`v<version>`) of <https://github.com/VMG-Emjan/KaraokeIO>; nothing built
on a developer's own computer is signed.

Third-party components bundled in the installer (Python, PyTorch, FFmpeg, Electron and others, see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)) are not signed with our certificate unless they are part of
our own executable.

## Team roles

| Role | Members |
|---|---|
| Committers and reviewers | [Güven (MyNameStartsWithG)](https://github.com/MyNameStartsWithG), [Emircan (VMG-Emjan)](https://github.com/VMG-Emjan) |
| Approvers (approve each signing request) | [Emircan (VMG-Emjan)](https://github.com/VMG-Emjan) |

All team members use multi-factor authentication for GitHub and SignPath.

## Release process

1. Changes are committed to `main` on GitHub; no force pushes.
2. A maintainer pushes a tag `v<version>` that matches `app/package.json`.
3. GitHub Actions builds the installer from that commit, runs the packaged-app tests and submits the
   unsigned artifact to SignPath.
4. An approver reviews the signing request and approves it; the signed installer is published on the
   [Releases](https://github.com/VMG-Emjan/KaraokeIO/releases) page.

## Privacy policy

This program will not transfer any information to other networked systems unless specifically requested by
the user or the person installing or operating it. In particular:

- **Vocal separation runs on your own computer.** Your audio files are not uploaded anywhere.
- **Lyrics lookup:** when a song has no lyrics file, the app asks [LRCLIB](https://lrclib.net/) for synced
  lyrics using the artist, title and duration from the file's tags.
- **Online rooms (only when you join one):** the app connects to the KaraokeIO room server
  (`karaoke.vmnotebook.cloud`) for the room and for connection set-up. Songs you add are sent directly to the
  other players in the room (peer-to-peer, WebRTC), which lets them see your IP address. When a direct
  connection is not possible, the data is relayed through Cloudflare's TURN service. The room server's own
  privacy notice is shown on the site.

---

**Türkçe özet.** Ücretsiz kod imzalama SignPath.io'dan, sertifika SignPath Foundation'dan. Yalnız bu depodaki
etiketli commit'ten GitHub Actions'ın derlediği kurulum dosyası imzalanır; her imza isteğini onaylayıcı
(Emircan) onaylar. Uygulama, kullanıcı istemedikçe hiçbir yere veri göndermez: ses ayırma kendi bilgisayarında
yapılır; söz bulmak için LRCLIB'e şarkının etiketleri sorulur; odaya girilince oda sunucusuna bağlanılır,
şarkılar oyuncular arasında doğrudan (P2P) gider ve doğrudan bağlantı kurulamazsa Cloudflare TURN üzerinden
aktarılır.
