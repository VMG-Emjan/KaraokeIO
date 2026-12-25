# Privacy policy

This program will not transfer any information to other networked systems unless specifically requested by
the user or the person installing or operating it. In particular:

- **Vocal separation runs on your own computer.** Your audio files are not uploaded anywhere.
- **Lyrics lookup:** when a song has no lyrics file, the app asks [LRCLIB](https://lrclib.net/) for synced
  lyrics using the artist, title and duration from the file's tags. If there are no tags or nothing is found, the
  lyrics are written from the song's own audio by a Whisper model on your computer; the audio is not sent anywhere.
- **A room on your computer (only when you press "Oda kur"):** the app starts the room server on your own
  computer and opens a temporary Cloudflare tunnel (`trycloudflare.com`) so that friends can reach it with the
  room code. The KaraokeIO site is not involved. Nicknames, photos, chat, voice recordings, uploaded subtitles,
  reports, song titles and lyrics, IP addresses and a connection log of the people in the room are kept in a
  temporary folder on your computer while the room is open, and deleted when you close the room or the app (after
  a crash: at the next start). Cloudflare processes this traffic and the visitors' IP addresses. The app also asks
  Cloudflare's DNS (`1.1.1.1`) whether the new address is ready.
- **Joining a friend's room (only when you paste a room code or link):** the same data about you goes, through the Cloudflare
  tunnel, to the computer of the person who opened the room. A link to the KaraokeIO site
  (`karaoke.vmnotebook.cloud`) opens a room on the site instead; its own privacy notice is shown there.
- **Songs in a room:** the lyrics of a song you add go to the room server. The song itself, and a silent copy of the
  video if the file was a video, are sent directly to the other players (peer-to-peer, WebRTC), which lets them see
  your IP address. Cloudflare's STUN server is asked
  to set up the connection. Only rooms on the site can relay the data through Cloudflare's TURN service when a
  direct connection is not possible.
- **YouTube:** if someone opens a YouTube video in the room, the player is loaded from YouTube (Google).

---

**Türkçe özet.** Uygulama, kullanıcı istemedikçe hiçbir yere veri göndermez: ses ayırma kendi bilgisayarında
yapılır; söz bulmak için LRCLIB'e şarkının etiketleri sorulur, bulunamazsa sözler şarkının sesinden yine kendi bilgisayarında yazılır. "Oda kur" odayı senin bilgisayarında açar ve arkadaşların
girebilsin diye geçici bir Cloudflare tüneli kurar; KaraokeIO sitesi kullanılmaz. Odadakilerin takma adı, fotoğrafı,
mesajları, ses kayıtları, IP adresleri ve bağlantı günlüğü oda açıkken senin bilgisayarında durur, oda ya da uygulama
kapanınca silinir (çökmede: sonraki açılışta). Arkadaşının koduyla katılırsan aynı bilgiler onun bilgisayarına
gider. Şarkılar ve görüntüleri oyuncular arasında doğrudan (P2P) gider; odadakiler birbirinin IP adresini görebilir.
Cloudflare tünel trafiğini ve IP adreslerini işler. Odada YouTube videosu açılırsa oynatıcı YouTube'dan (Google) gelir.
