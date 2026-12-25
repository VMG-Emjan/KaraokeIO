// KaraokeIO İngilizce sözlüğü (2026-10-29): kio.js KIO.dil yalnız İngilizce seçilince yükler.
// sozluk: sayfadaki Türkçe metin (baştaki / sondaki boşluksuz) → İngilizce. kaliplar: değişken içeren metinler
// (ad, süre, sayı); sırayla denenir, ilk eşleşen kazanır. Sayfaya yeni Türkçe metin eklenince buraya da eklenmeli;
// eksikleri bulmak için İngilizcedeyken konsolda: KIO_EN.eksik()
window.KIO_EN = (() => {
  const S = {
    // ---- ortak / giriş ----
    "Mikrofonunu al, birlikte söyle!": "Grab your mic, sing together!",
    "Takma adın": "Your nickname",
    "OYNA!": "PLAY!",
    "📷 Fotoğraf seç": "📷 Choose photo", "Fotoğraf seç": "Choose photo", "Profil fotoğrafı seç": "Choose profile photo",
    "Çizgi avatar": "Cartoon avatar", "Önceki avatar": "Previous avatar", "Sonraki avatar": "Next avatar",
    "Bu dosya açılamadı, başka bir fotoğraf dene.": "Couldn't open this file, try another photo.",
    "Bu dosya açılamadı, başka bir fotoğraf dene": "Couldn't open this file, try another photo",
    "Bu dosya açılamadı, başka bir resim dene": "Couldn't open this file, try another image",
    "ODA KUR": "CREATE ROOM", "ya da koda katıl": "or join with a code", "KATIL": "JOIN", "Oda kodu": "Room code",
    "Son odaların": "Your recent rooms", "değiştir": "change",
    "Odayı kuran kodu ya da bağlantıyı paylaşır, ötekiler kodla katılır. Odada kimse kalmayınca oda birkaç dakika sonra kapanır.":
      "Whoever creates the room shares the code or link; the others join with the code. When nobody is left, the room closes after a few minutes.",
    "Hep birlikte": "All together",
    "Kod 6 karakter: harf ve rakam (ör. K7Q-F3M).": "The code is 6 characters: letters and digits (e.g. K7Q-F3M).",
    "Oda kurulamadı.": "Couldn't create the room.", "Sunucuya ulaşılamadı.": "Couldn't reach the server.", "Katılınamadı.": "Couldn't join.",
    "Dublaj · oda": "Dubbing · room", "KaraokeIO · Dublaj": "KaraokeIO · Dubbing", "KaraokeIO Dublaj": "KaraokeIO Dubbing",
    // ---- Dublaj odası: giriş, üst çubuk ----
    "YouTube linkini yapıştır, birlikte izleyin, herkes kendi bölümünü seslendirsin. Kulaklık takın: video sesi mikrofona girmesin.":
      "Paste a YouTube link, watch together, everyone dubs their own part. Wear headphones so the video's sound doesn't get into the mic.",
    "Başka oda": "Another room", "· Diğer modlar:": "· Other modes:",
    "· Dublaj": "· Dubbing", "Video yok": "No video", "YouTube linki yapıştır": "Paste a YouTube link", "YouTube linki": "YouTube link", "Aç": "Open",
    "Oda kodunu kopyala": "Copy room code", "Oda kodu": "Room code", "Ayarlar": "Settings", "Kısayollar (?)": "Shortcuts (?)", "Kısayollar": "Shortcuts",
    // ---- oyuncular, sözler ----
    "Puan": "Score", "çıktı": "left", "♪ seslendiriyor": "♪ dubbing", "Profilini değiştir": "Change your profile",
    "Sözler": "Lyrics", "Şarkı sözleri": "Lyrics", "Sözleri gizle": "Hide lyrics", "Sözleri göster": "Show lyrics",
    // ---- sahne ----
    "YouTube linkini yapıştır": "Paste a YouTube link",
    "Video buraya gömülür; indirilmez. Çekim'de herkes kendi cihazında oynatır, Hype'ta birlikte izlenir.":
      "The video is embedded here, not downloaded. In Recording everyone plays it on their own device; in Hype you watch together.",
    "Oynat / durdur": "Play / pause", "Oynat": "Play", "Videoda konum": "Position in video",
    "▶ Videoya bir kez dokun": "▶ Tap the video once", "▶ Video başlamadı: bir kez dokun": "▶ The video didn't start: tap once",
    "Baştan izle": "Watch from start", "Baştan birlikte izle": "Watch together from start",
    "Video sesi": "Video sound", "Video sesi (bu cihaz)": "Video sound (this device)",
    "⏹ Durdur": "⏹ Stop", "Vazgeç, odaya dön": "Cancel, back to room", "Vazgeçildi": "Cancelled",
    "Hazırlan…": "Get ready…", "Sıra sende!": "Your turn!",
    "Bölümler · kim nerede seslendirecek": "Parts · who dubs where",
    "Geri al (Ctrl+Z)": "Undo (Ctrl+Z)", "Geri al": "Undo", "İleri al (Ctrl+Y)": "Redo (Ctrl+Y)", "İleri al": "Redo",
    "Uzaklaştır": "Zoom out", "Yakınlaştır": "Zoom in", "Tıkla: oraya sar": "Click: jump there",
    "Altyazıyı aç": "Show subtitles", "Altyazıyı kapat": "Hide subtitles",
    "Orijinal vokal kapalı: tıkla aç": "Original vocals off: click to turn on",
    "Orijinal vokal: tıkla kapat, üstüne gel ayarla": "Original vocals: click to mute, hover to set the volume",
    "Müzik kapalı: tıkla aç": "Music off: click to turn on", "Müzik: tıkla kapat, üstüne gel ayarla": "Music: click to mute, hover to set the volume",
    "Müzik": "Music", "Orijinal vokal": "Original vocals",
    "Ayrı ses yok": "No separate audio", "Ayrı ses yükleniyor…": "Loading separate audio…",
    "Ayrı ses yüklenemedi, video sesi çalıyor": "Couldn't load separate audio, playing the video's sound",
    "Ayrı ses yüklenemedi, video sesiyle devam": "Couldn't load separate audio, continuing with the video's sound",
    "Ses sırada; ses işçisi kapalı, o gelene kadar video sesi": "Audio queued; no audio worker is on, video sound until one comes",
    "Hazırla": "Prepare", "Tekrar dene": "Try again",
    // ---- bölüm paneli ----
    "Sil": "Delete", "Kapat": "Close", "Kaydet": "Record", "🎙 Kaydet": "🎙 Record", "🎙 Yeniden kaydet": "🎙 Record again", "Yeniden kaydet": "Record again",
    "▶ Dinle": "▶ Listen", "Dinle": "Listen", "✂ Böl": "✂ Split", "Prova": "Rehearse",
    "Kırmızı çizginin olduğu yerden ikiye böl (Ctrl+T)": "Split in two at the red line (Ctrl+T)",
    "Bölüme ad ver (ör. Hoca'nın repliği)": "Name the part (e.g. the teacher's line)", "Bölüm adı": "Part name",
    "🔊 Bu kaydın sesi": "🔊 This take's volume", "(yalnız sende)": "(only for you)", "Bu kaydın sesi (yalnız bu cihaz)": "This take's volume (this device only)",
    "Bu kayıt henüz sunucuya gitmedi.": "This take hasn't reached the server yet.", "⤴ Tekrar yükle": "⤴ Upload again", "Gönderiliyor…": "Sending…",
    "Ctrl + tıkla: seçime ekle / çıkar. Ctrl + boş yerde sürükle: kutuyla seç. Seçilenlerden birini sürükle: hepsi birlikte kayar. Delete: hepsini sil.":
      "Ctrl + click: add to / remove from selection. Ctrl + drag on empty space: box select. Drag one of the selected: they all move together. Delete: delete them all.",
    // ---- sağ sütun: tepki, sohbet, geçiş ----
    "Tepki gönder": "Send a reaction", "Alkış": "Applause", "Ateş": "Fire", "Kalp": "Heart", "Gülme": "Laugh", "Özel tepki": "Custom reaction",
    "Emoji yükle (resim)": "Upload emoji (image)", "Emoji yükle": "Upload emoji", "Emoji yüklenemedi": "Couldn't upload the emoji",
    "Seslendirilmiş bölüm çalarken gelen her tepki o bölümün sahibine 10 puan.": "Every reaction while a dubbed part plays gives that part's owner 10 points.",
    "Bir şey yaz…": "Type something…", "Mesaj": "Message", "Gönder": "Send",
    "Hype'a geçiş": "On to Hype", "İndirme'ye geçiş": "On to Download", "✋ Hazırım": "✋ I'm ready", "Hazırım ✓ · Vazgeç": "Ready ✓ · Cancel",
    // ---- miks kartı, Hype, İndirme ----
    "🎚️ Çıkacak videonun sesi": "🎚️ Sound of the final video", "Çıkacak videonun sesi": "Sound of the final video", "· herkes için": "· for everyone",
    "🎵 Müzik": "🎵 Music", "🎤 Orijinal vokal": "🎤 Original vocals", "🎙️ Kayıtlar": "🎙️ Takes",
    "Müzik ve orijinal vokal, videonun ayrı sesi hazır olunca açılır.": "Music and original vocals open once the video's separate audio is ready.",
    "Kayıtlı bölümde orijinal vokal": "Original vocals in recorded parts", "Kapalı": "Off", "Açık": "On",
    "Bu sürgüler genel düzeydir: her aşamada, herkeste ve mp3'te geçerli. Herkesin kendi ayarı (🎤 🎵, oyuncu sesi, kaydın sesi) bununla çarpılır; genel %0 ise kimse duymaz. Kişi sürgüsü = o kişinin bütün kayıtlarının sesi (mikrofon düzeyi gibi).":
      "These sliders are the overall level: they apply in every stage, for everyone and in the mp3. Everyone's own settings (🎤 🎵, player volume, take volume) are multiplied by this; at 0% nobody hears it. A person's slider = the volume of all their takes (like a mic level).",
    "🔥 Hype": "🔥 Hype", "← Çekime dön": "← Back to Recording", "Şu an seslendirilen bölüm yok": "No dubbed part playing right now",
    "⬇️ İndirme": "⬇️ Download", "İndirme": "Download", "Hype": "Hype", "Çekim": "Recording", "← Hype'a dön": "← Back to Hype",
    "Hepsini indir": "Download all", "İndir": "Download", "Bu bölümü videoyla dinle": "Listen to this part with the video", "Bu bölümün kaydı (mp3)": "This part's take (mp3)",
    "Henüz seslendirilmiş bölüm yok.": "No dubbed parts yet.", "⬇ Dublajı indir (mp3)": "⬇ Download the dub (mp3)", "Hazırlanıyor…": "Preparing…",
    "Dublajın mp3'ü için videonun ayrı sesi gerekiyor.": "The dub's mp3 needs the video's separate audio.",
    // P2P şarkının finali: oda sahibinin tarayıcısı üretir, P2P ile gelir (index.html "P2P şarkının dublaj mp3'ü")
    "🎧 Birlikte dinle": "🎧 Listen together", "✕ Kapat": "✕ Close",
    "Bu şarkının mp3'ünü oda sahibinin bilgisayarı hazırlar (o odada değilse odada en uzun süredir bulunanın) ve sana doğrudan gönderir (sunucuya yüklenmez).": "The room owner's computer makes this song's mp3 (or, if the owner isn't in the room, the computer of whoever has been in the room longest) and sends it to you directly (it isn't uploaded to the server).",
    "Odadakilerle finali aynı anda dinle ve Hype bas": "Listen to the final at the same time as the room and press Hype",
    "Önce finalin dosyası hazırlanır, sonra birlikte dinleme açılır": "The final's file is made first, then listening together opens",
    "Önce bir final gerekiyor": "A final is needed first", "Final hazırlanamadı (ayrıntı sohbette)": "The final couldn't be made (details in the chat)",
    // ---- ayarlar (çark) ----
    "Bu cihaz": "This device", "Oda (herkes için)": "Room (for everyone)", "İzinler (oda, herkes için)": "Permissions (room, for everyone)",
    "🎤 Orijinal vokal": "🎤 Original vocals", "💬 Altyazı": "💬 Subtitles", "📜 Şarkı sözleri paneli": "📜 Lyrics panel",
    "Otomatik": "Auto", "Göster": "Show", "Gizle": "Hide", "Evet": "Yes", "Hayır": "No", "Yok": "None", "Tarayıcı": "Browser",
    "🎙️ Gürültü engelleme": "🎙️ Noise suppression", "🔤 Altyazı yazısı": "🔤 Subtitle script", "Altyazı dili": "Subtitle language", "Altyazı çevriliyor…": "Translating subtitles…",
    "Altyazı çevrilemedi, asıl dili gösteriliyor": "Couldn't translate the subtitles, showing the original", "Latin": "Latin", "Orijinal": "Original",
    "Kayıt alırken ortam gürültüsü: Tarayıcı = cihazın kendi engellemesi, RNNoise = yapay zekâ ile (her cihazda aynı). Şarkı söylüyorsan Yok.":
      "Background noise while recording: Browser = the device's own suppression, RNNoise = with AI (same on every device). If you're singing, None.",
    "💬 Altyazı dosyası (.srt / .vtt)": "💬 Subtitle file (.srt / .vtt)", "Yükle": "Upload",
    "Bu videonun altyazısı olur (YouTube'unkinin yerine), herkeste.": "Becomes this video's subtitles (instead of YouTube's), for everyone.",
    "🎧 Başkalarının kayıtlarını duy": "🎧 Hear others' takes",
    "Hayır: herkes yalnız kendi kaydını duyar; başkalarının bölümünde yalnız müzik çalar.": "No: everyone hears only their own take; in others' parts only the music plays.",
    "↕️ Kişiye taşıma": "↕️ Move to another person", "↔️ Zamanda kaydırma, uzatma": "↔️ Shift in time, resize", "🗑️ Silme": "🗑️ Deleting", "➕ Oluşturma": "➕ Creating",
    "Hayır: başkasının bölümünde o iş yapılamaz, herkes kendi şeridinde serbest. Kişiye taşıma Hayır: hiçbir bölüm başka şeride geçmez.":
      "No: that can't be done on someone else's part; everyone is free on their own lane. Move to another person No: no part moves to another lane.",
    "Oluşturma: çizme, yapıştırma, bölme. Silme: bölüm ve kayıt. Ctrl+Z / Ctrl+Y her zaman çalışır.":
      "Creating: drawing, pasting, splitting. Deleting: parts and takes. Ctrl+Z / Ctrl+Y always work.",
    "Hayır: başkasının bölümünde o iş yapılamaz, herkes kendi şeridinde serbest. Kişiye taşıma Hayır: hiçbir bölüm başka şeride geçmez. Oluşturma: çizme, yapıştırma, bölme. Silme: bölüm ve kayıt. Ctrl+Z / Ctrl+Y her zaman çalışır.":
      "No: that can't be done on someone else's part; everyone is free on their own lane. Move to another person No: no part moves to another lane. Creating: drawing, pasting, splitting. Deleting: parts and takes. Ctrl+Z / Ctrl+Y always work.",
    "🎵 Müzik": "🎵 Music",
    // "IP'mi gizle" (çark → Bu cihaz; P2P açıkken, index.html ipGizle)
    "🛡️ IP'mi gizle": "🛡️ Hide my IP", "IP'mi gizle": "Hide my IP",
    "Açık: şarkı aktarımında bağlantın Cloudflare'in aktarıcısından (TURN) geçer; odadakiler IP adresini görmez. Aktarım biraz yavaşlayabilir.":
      "On: when songs are transferred, your connection goes through Cloudflare's relay (TURN); people in the room don't see your IP address. Transfers may be a bit slower.",
    "Kapalı: oyuncularla doğrudan bağlanırsın; odadakiler IP adresini görebilir.": "Off: you connect to the players directly; people in the room can see your IP address.",
    "Açık: şarkı aktarımında bağlantın Cloudflare'in aktarıcısından (TURN) geçer; odadakiler IP adresini görmez. Aktarım biraz yavaşlayabilir. Kapalı: oyuncularla doğrudan bağlanırsın; odadakiler IP adresini görebilir.":
      "On: when songs are transferred, your connection goes through Cloudflare's relay (TURN); people in the room don't see your IP address. Transfers may be a bit slower. Off: you connect to the players directly; people in the room can see your IP address.",
    "IP gizleme açık ama aktarıcıya ulaşılamadı: şarkı alıp veremezsin. Kapatırsan doğrudan bağlanırsın.":
      "Hide my IP is on but the relay can't be reached: you can't receive or send songs. If you turn it off, you connect directly.",
    // ---- "?" açıklamaları (2026-10-29), podyum ----
    "Gürültü engelleme": "Noise suppression", "Başkalarının kayıtlarını duy": "Hear others' takes", "Altyazı dosyası": "Subtitle file", "İzinler": "Permissions",
    "Bu sürgüler genel düzeydir: her aşamada, herkeste ve mp3'te geçerli. Herkesin kendi ayarı (🎤 🎵, oyuncu sesi, kaydın sesi) bununla çarpılır; genel %0 ise kimse duymaz.":
      "These sliders are the overall level: they apply in every stage, for everyone and in the mp3. Everyone's own settings (🎤 🎵, player volume, take volume) are multiplied by this; at 0% nobody hears it.",
    "Kişi sürgüsü = o kişinin bütün kayıtlarının sesi (mikrofon düzeyi gibi).": "A person's slider = the volume of all their takes (like a mic level).",
    "Kayıt alırken ortam gürültüsü: Tarayıcı = cihazın kendi engellemesi, RNNoise = yapay zekâ ile (her cihazda aynı).":
      "Background noise while recording: Browser = the device's own suppression, RNNoise = with AI (same on every device).",
    "Şarkı söylüyorsan Yok.": "If you're singing, None.",
    "Hayır: başkasının bölümünde o iş yapılamaz, herkes kendi şeridinde serbest.": "No: that can't be done on someone else's part; everyone is free on their own lane.",
    "Kişiye taşıma Hayır: hiçbir bölüm başka şeride geçmez.": "Move to another person No: no part moves to another lane.",
    "Aç / kapat": "Open / close", "Hype podyumu": "Hype podium",
    // ---- profil, kısayollar ----
    "Profilin": "Your profile",
    "Fotoğraf ortadan kare kırpılıp küçültülür; odadaki herkes görür. Oklar çizgi avatara döner.":
      "The photo is cropped to a square from the middle and shrunk; everyone in the room sees it. The arrows go back to the cartoon avatar.",
    "Klavye": "Keyboard", "Geri aldığını yeniden yapar; Ctrl+Shift+Z de olur": "Redoes what you undid; Ctrl+Shift+Z works too",
    "Seçili bölümleri sil": "Delete selected parts", "Backspace de olur": "Backspace works too", "Seçili bölümleri kopyala": "Copy selected parts",
    "Seçili bölümleri kes": "Cut selected parts", "Kopyalar ve siler; Ctrl+V ile başka yere taşınır": "Copies and deletes; move it elsewhere with Ctrl+V",
    "İmlecin olduğu yere yapıştır": "Paste at the cursor", "Tek kişinin bölümleri imlecin altındaki şeride gider; kayıt gelmez": "One person's parts go to the lane under the cursor; takes don't come along",
    "Bölümü ikiye böl": "Split the part in two",
    "İmlecin ya da kırmızı çizginin olduğu yerden; kayıt da bölünür. Tarayıcı Ctrl+T'yi yeni sekmeye ayırırsa Ctrl+B":
      "At the cursor or the red line; the take is split too. If the browser keeps Ctrl+T for a new tab, Ctrl+B",
    "Tekerlek": "Wheel", "Çizelgeyi yakınlaştır / uzaklaştır": "Zoom the timeline in / out", "Bu pencere": "This window", "Açık pencereyi kapat": "Close the open window",
    "Çizelgede fare / parmak": "Mouse / finger on the timeline", "Sürükle": "Drag", "Boş yerde: yeni bölüm": "On empty space: new part",
    "Telefonda: basılı tut, sonra sürükle": "On a phone: hold, then drag", "Tıkla": "Click", "Bölümü seç, altta paneli aç": "Select the part, open the panel below",
    "Çift tıkla": "Double-click", "Bölüme ad ver": "Name the part", "Enter kaydeder, Esc vazgeçer": "Enter saves, Esc cancels",
    "Bölümü sürükle": "Drag the part", "Zamanda kaydır": "Shift in time", "Başka kişinin şeridine bırakınca o seslendirir": "Drop it on another person's lane and they dub it",
    "Kenardan sürükle": "Drag the edge", "Uzat / kısalt": "Lengthen / shorten", "Seçime ekle / çıkar": "Add to / remove from selection",
    "Seçilenlerden birini sürükleyince hepsi kayar": "Dragging one of the selected moves them all", "Seçim kutusu": "Selection box",
    "Boş yerden başla; değdiği bölümler seçilir": "Start on empty space; the parts it touches get selected", "Boş yere tıkla": "Click on empty space",
    "Kırmızı çizgi oraya gelir": "The red line moves there", "Her şeritte ve cetvelde; video oraya sarar": "On every lane and the ruler; the video jumps there",
    "Kırmızı çizgiyi sürükle": "Drag the red line", "Videoyu oraya sar": "Jump the video there",
    "Çizginin her yerinden ya da cetvelden; bırakınca sarar": "Anywhere on the line or the ruler; jumps when you let go", "Mac'te Ctrl yerine ⌘.": "On a Mac, ⌘ instead of Ctrl.",
    // ---- bildirimler (toast) ----
    "Önce videonun üstüne bir kez dokun": "Tap the video once first", "Videoyu ilk kez başlatmak için videonun üstüne dokun": "Tap the video to start it the first time",
    "Önce bir YouTube linki yapıştır": "Paste a YouTube link first", "Link bozuk görünüyor.": "The link looks broken.",
    "Bağlantı koptu, yeniden bağlanıyor…": "Connection lost, reconnecting…", "Bağlantı yok: bu işlem gitmedi, birazdan tekrar dene": "No connection: this didn't go through, try again shortly",
    "Mikrofon izni verilmedi": "Microphone permission not granted", "Kayıt başlamadı": "Recording didn't start", "Kayıt başlamadı, tekrar dene": "Recording didn't start, try again",
    "Kayıt geç başladı: bölümün başı kayıtta yok. Gerekirse \"Yeniden kaydet\"": "The recording started late: the start of the part is missing. If needed, \"Record again\"",
    "Kayıt gönderiliyor…": "Sending the take…", "Kayıt yüklenemedi": "Couldn't upload the take",
    "Kayıt yüklenemedi (bağlantı). Bölüm panelinde \"⤴ Tekrar yükle\" ile yeniden gönder": "Couldn't upload the take (connection). Send it again with \"⤴ Upload again\" in the part panel",
    "Kaydın yüklendi. \"Dinle\" ile kontrol et, kaymışsa ± ile ayarla.": "Your take is uploaded. Check it with \"Listen\"; if it's off, adjust with ±.",
    "Kayıt iptal edildi: kayıt sürerken sayfadan çıkıldı. Tekrar kaydet": "Recording cancelled: you left the page while recording. Record again",
    "Kayıt sürüyor: bitirmek için ⏹ Durdur, atmak için \"Vazgeç, odaya dön\"": "Recording: ⏹ Stop to finish, \"Cancel, back to room\" to discard",
    "Bölüm başlamadan durduruldu, kayıt atıldı": "Stopped before the part started, the take was discarded",
    "Kaydı süren bölüm silinmez; önce ⏹ Durdur ya da Vazgeç": "A part being recorded can't be deleted; first ⏹ Stop or Cancel",
    "Bölmek için kırmızı çizgiyi (ya da imleci) bölümün içine getir": "To split, bring the red line (or the cursor) inside the part",
    "RNNoise açılamadı, bu kayıt gürültü engellemesiz": "Couldn't start RNNoise, this take has no noise suppression",
    "Site güncellendi: kaydın gidince sayfayı yenile": "The site was updated: refresh the page once your take is sent",
    "Fotoğraf yüklenemedi": "Couldn't upload the photo", "Fotoğraf yüklenemedi (bağlantı)": "Couldn't upload the photo (connection)",
    "Altyazı yüklenemedi": "Couldn't upload the subtitles", "Altyazı yüklenemedi (bağlantı)": "Couldn't upload the subtitles (connection)",
    "Bu tarayıcı videoyu oynatamadı.": "This browser couldn't play the video.", "Video bulunamadı ya da gizli.": "Video not found or private.",
    "Video sahibi başka sitelerde oynatılmasını kapatmış.": "The owner has disabled playback on other sites.",
    // ---- dinleme (kio-dinle.js, dinle.html) ----
    "← Odaya dön": "← Back to room", "bağlanıyor…": "connecting…", "bağlı": "connected", "bağlantı koptu…": "connection lost…", "bağlı değil": "not connected",
    "Kişiler": "People", "Bölümler": "Parts", "ŞİMDİ": "NOW", "Kimse söylemiyor": "Nobody is singing", "🎧 Katıl": "🎧 Join", "Önce 🎧 Katıl": "First 🎧 Join",
    "Ses bu dokunuşla açılır. Kulaklıkla da olur.": "Sound starts with this tap. Headphones work too.",
    "⏸ Dinleme duraklatıldı": "⏸ Listening paused", "🎵 Şu an kimse söylemiyor": "🎵 Nobody is singing right now", "🎤 Senin bölümün": "🎤 Your part",
    "✓ Bu bölüme 3/3 verdin": "✓ You gave this part 3/3", "Henüz Hype yok: beğendiğin anda 🔥 HYPE'a bas.": "No Hype yet: press 🔥 HYPE when you like a moment.",
    "Bu dinlemede Hype yok.": "No Hype in this listening.", "↻ Tekrar dinle": "↻ Listen again", "Haklar aynı finalde sürer.": "Your rights carry over in the same final.",
    "Açık dinleme yok. Bir final seç, oda birlikte dinlesin:": "No open listening. Pick a final and the room listens together:",
    "final indirilemedi (silinmiş olabilir)": "couldn't download the final (it may have been deleted)",
    "⚠ Bu finalin bölüm haritası yok: bölümler finalden sonra değişmiş olabilir.": "⚠ This final has no part map: parts may have changed after the final.",
    // ---- raporlama ve oylama (Dublaj, 2026-11-02) ----
    "🚩 Fotoğrafını raporla": "🚩 Report photo", "🚩 Adını raporla": "🚩 Report name", "🗳️ Susturma oylaması aç": "🗳️ Start a mute vote",
    "🗳️ Susturma kalksın mı?": "🗳️ Lift the mute?", "🗳️ Fotoğraf yasağı kalksın mı?": "🗳️ Lift the photo ban?", "🗳️ Adını geri alsın mı?": "🗳️ Give the name back?",
    "🔇 Benim için sustur": "🔇 Mute for me", "🔊 Benim için sesini aç": "🔊 Unmute for me",
    "Rapor yöneticilere gelir; oylama odada yarıdan fazlası ve en az 2 Evet ile geçer.": "Reports go to the administrators; a vote passes with more than half of the room and at least 2 Yes.",
    // rapor kapsamı (K7, 2026-11-23): sohbet mesajı, kayıt, emoji, altyazı
    "🚩 Emojisini raporla": "🚩 Report emoji", "🚩 Yüklediği altyazıyı raporla": "🚩 Report uploaded subtitles", "🚩 Raporla": "🚩 Report",
    "🚩 Kaydı raporla": "🚩 Report take", "Mesajı raporla": "Report message", "Raporladığın mesaj gizlendi.": "The message you reported is hidden.",
    "Mesaj bulunamadı.": "Message not found.", "Bu bölümde kayıt yok.": "This part has no take.", "Bu odada yüklenmiş altyazı yok.": "This room has no uploaded subtitles.",
    "Emoji bulunamadı.": "Emoji not found.", "Bunu zaten raporladın.": "You've already reported this.", "Çok fazla rapor: biraz sonra yeniden dene.": "Too many reports: try again a little later.",
    "Bir profil fotoğrafı bildirim üzerine kaldırıldı.": "A profile photo was removed following a notice.", "Yüklenen altyazı bildirim üzerine kaldırıldı.": "The uploaded subtitles were removed following a notice.",
    "Bir kayıt bildirim üzerine kaldırıldı.": "A take was removed following a notice.", "Bir sohbet mesajı bildirim üzerine kaldırıldı.": "A chat message was removed following a notice.",
    "Bir emoji bildirim üzerine kaldırıldı.": "An emoji was removed following a notice.",
    // ---- hukuki uyum: aydınlatma bandı, notlar, bağlantılar (2026-11-05; çevirisi 2026-11-23, karar 3.2 a) ----
    // Bağlantılı cümle üç metin düğümü: "Oynayarak " + [Kullanım Koşulları] + "'nı kabul edersin." → "By playing you accept the " + [Terms of Use] + "."
    "KaraokeIO'da takma adın, istersen fotoğrafın ve ses kayıtların odadakilerle paylaşılır; oda kapanınca sunucudan silinir. Sunucumuz Türkiye dışında. Video oynatıcı YouTube'dan (Google) gelir.":
      "On KaraokeIO your nickname, your photo if you add one, and your voice recordings are shared with the people in the room; they are deleted from the server when the room closes. Our server is outside Türkiye. The video player comes from YouTube (Google).",
    "Oynayarak": "By playing you accept the", "'nı kabul edersin.": ".", "Kullanım Koşulları": "Terms of Use", "Gizlilik ve Aydınlatma": "Privacy Notice",
    "Ayrıntı:": "Details:", "Okudum": "I've read it", "Hakkında": "About", "Tamam": "OK", "Kayıt hakkında": "About recording",
    "Fotoğrafın odadakilere görünür. Raporlanırsa incelenmek üzere 30 gün saklanır.": "Your photo is visible to the people in the room. If it's reported, it's kept for 30 days for review.",
    "🎙️ Kaydın sunucuya yüklenir.": "🎙️ Your take is uploaded to the server.",
    "Odadakiler kaydını dinleyebilir ve final mp3'ü indirebilir. Oda kapanınca kayıt sunucudan silinir. Raporlanırsa kopyası incelenmek üzere 30 gün saklanır.":
      "People in the room can listen to your take and download the final mp3. The take is deleted from the server when the room closes. If it's reported, a copy is kept for 30 days for review.",
    "Bu odada, bu videonun altyazısı olur (YouTube'unkinin yerine); oda kapanınca silinir.": "Becomes this video's subtitles in this room (instead of YouTube's); deleted when the room closes.",
    "Başkasının çevirisini ya da sözlerini izinsiz yükleme.": "Don't upload someone else's translation or lyrics without permission.",
    "Kaldır": "Remove", "Altyazı kaldırılamadı": "Couldn't remove the subtitles", "Altyazı kaldırılamadı (bağlantı)": "Couldn't remove the subtitles (connection)",
    "Bu oylama senin hakkında; oy veremezsin.": "This vote is about you; you can't vote.", "Oylama açıldığında odada değildin; oy veremezsin.": "You weren't in the room when the vote opened; you can't vote.",
    "Rapor alındı. Teşekkürler.": "Report received. Thanks.",
    "🗳️ Oylama ·": "🗳️ Vote ·", "Bilinmeyen oylama.": "Unknown vote.", "Önce şu oylama bitsin.": "Let the current vote finish first.",
    "Kendin için oylama açamazsın.": "You can't start a vote about yourself.", "Bu ceza zaten uygulanıyor.": "This penalty is already in effect.",
    "Kaldırılacak bir ceza yok.": "There's no penalty to lift.", "Biraz bekle: kişi 2 dakikada bir oylama açabilir.": "Wait a bit: a person can start one vote every 2 minutes.",
    "Bu öneri az önce düştü; birkaç dakika sonra yeniden açılabilir.": "This proposal just failed; it can be started again in a few minutes.",
    "Oylama için odada en az 3 kişi gerekir; \"benim için\" seçeneklerini kullan.": "A vote needs at least 3 people in the room; use the \"for me\" options.",
    "Oyuncu bulunamadı.": "Player not found.", "Bölüm bulunamadı.": "Part not found.",
    // ---- şarkı sırası (Dublaj, 2026-11-02) ----
    "+ Sıraya ekle": "+ Add to queue", "Sıraya ekle (odada video yoksa hemen açılır)": "Add to the queue (opens right away if the room has no video)",
    "Sıradakiler": "Up next", "Sıradaki şarkı": "Next song", "⏭ Sıradaki şarkı": "⏭ Next song",
    "Kendi şarkına oy veremezsin": "You can't vote for your own song", "Oyunu geri al": "Take your vote back", "Beğen, öne al": "Like it, move it up",
    "Sıradan çıkar": "Remove from the queue", "Sıradan çıkarılsın mı? (oylama)": "Remove from the queue? (vote)",
    "Sıra boş. Üstteki kutudan link ekle; İndirme'de herkes hazır olunca sıradaki açılır.":
      "The queue is empty. Add a link in the box above; the next song opens in Download when everyone is ready.",
    "Bu video şu an açık.": "This video is open right now.", "Şarkıyı yalnız ekleyen çıkarır; uygunsuzsa oylama aç.": "Only whoever added the song can remove it; if it's inappropriate, start a vote.",
    "Şarkı artık sırada değil.": "The song isn't in the queue any more.", "🗳️ Oylama kapandı: şarkı artık sırada değil.": "🗳️ Vote closed: the song isn't in the queue any more.",
    // ---- P2P şarkı (Dublaj, KIO_P2P; 2026-12-03) ----
    "🎵 Dosya ekle": "🎵 Add file", "Bilgisayarındaki bir şarkıyı ya da videoyu sıraya ekle": "Add a song or video from your computer to the queue",
    "Dosya eklemek için odaya KaraokeIO uygulamasından gir: \"Odaya katıl\"a bu odanın kodunu yapıştır.": "To add a file, join from the KaraokeIO app: paste this room's code into \"Odaya katıl\" (join).",
    "Şarkının sözleri odaya gönderilemedi": "The song's lyrics couldn't be sent to the room",
    "Sırada şarkı yok": "No song in the queue", "Kim nerede söyledi": "Who sang where",
    "Yeni şarkı ekleyin. Sonra herkes \"⏭ Sıradaki şarkı\" deyince açılır.": "Add a new song. It opens when everyone presses \"⏭ Next song\".",
    "▶ Sesi açmak için bir kez dokun": "▶ Tap once to turn the sound on", "Sesi açmak için bir kez dokun": "Tap once to turn the sound on",
    "Sözler yok": "No lyrics", "Şarkı çözülüyor…": "Decoding the song…", "Şarkı bekleniyor…": "Waiting for the song…",
    "Şarkı bekleniyor: verebilecek kimse bağlı değil": "Waiting for the song: no one who can share it is connected",
    "Bu cihazda şarkılara ayrılan bellek dolu": "The memory set aside for songs on this device is full", "Bu odadan çıkarıldın.": "You were removed from this room.",
    "Şarkının bu cihaza gelişi": "The song's arrival on this device", "Şarkı çözülemedi": "Couldn't decode the song",
    // odadan atma ve davet (modes/dublaj/atma.py)
    "Bu odadan çıkarıldın; yalnız davetle girebilirsin.": "You were removed from this room; you can only get back in with an invite.",
    "🚪 Odadan at": "🚪 Remove from room", "✔ Evet, odadan at": "✔ Yes, remove", "Vazgeç": "Cancel",
    "Yalnız davet bağlantısıyla geri girebilir.": "They can only get back in with an invite link.",
    "🎟️ Davet bağlantısı": "🎟️ Invite link", "Davet bağlantısı": "Invite link", "Oluştur ve kopyala": "Create and copy",
    "Odadan attığın biri yalnız davet bağlantısıyla geri girebilir.": "Someone you removed from the room can only get back in with an invite link.",
    "Her bağlantı tek kullanımlık, 24 saat geçerli. Ötekiler oda koduyla girer.": "Each link works once and for 24 hours. Everyone else joins with the room code.",
    "Davet bağlantısı kopyalandı: tek kullanımlık, 24 saat geçerli": "Invite link copied: works once, valid for 24 hours",
    "Davet bağlantısı hazır: çarktaki kutudan kopyala": "Invite link ready: copy it from the box in settings",
    "Bunu yalnız oda sahibi yapabilir.": "Only the room owner can do this.",
    "Bu odada çok geçerli davet var; biraz sonra dene.": "This room has too many open invites; try again later.",
    "Şarkı paylaşımı açılamadı, sayfayı yenile": "Couldn't start song sharing, reload the page",
    "Şarkı paylaşımı hazır değil": "Song sharing isn't ready", "Sunucu yanıt vermedi": "The server didn't respond", "Şarkı bilgisi bozuk.": "The song's details are broken.",
    "Bu şarkının dublaj mp3'ü henüz yapılamıyor (ses yalnız oyuncularda).": "This song's dub mp3 can't be made yet (the audio is only on the players' devices).",
    // ---- miks masası (kio.js) ----
    "Miks masası": "Mixing desk", "▶ Önizle": "▶ Preview", "■ Durdur": "■ Stop", "Yükleniyor…": "Loading…", "Finali oluştur": "Create the final",
    "Sürgüler odada herkeste aynı; önizleme bu cihazda çalar. Final, seçili dengeyle yeni mp3.": "The sliders are the same for everyone in the room; the preview plays on this device. The final is a new mp3 with the chosen balance.",
    // ---- Hep birlikte (phone.html, host.html) ----
    "KATIL!": "JOIN!", "Dublaj": "Dubbing",
    "YouTube linki yapıştır, birlikte izle, bölümleri seslendir, dublajı birlikte izle.": "Paste a YouTube link, watch together, dub the parts, watch the dub together.",
    "Herkes aynı anda, kulaklıkla kendi bölümünü söyler.": "Everyone sings their own part at the same time, with headphones.",
    "Hangi solisti söyleyeceksin?": "Which singer will you sing?", "Solisti değiştir": "Change singer", "Kulaklık tak": "Put on headphones",
    "Orijinal ses de çalsın": "Play the original voice too", "Tam şarkı": "Full song", "Hazırsın": "You're ready", "Hazırım": "I'm ready",
    "Henüz kimse yok.": "Nobody yet.", "Hep birlikte · şimdi çalan": "All together · now playing",
    "Herkes \"Hazırım\" deyince biri bassın, şarkı hepsinde aynı anda başlar.": "When everyone says \"I'm ready\", someone presses and the song starts on all phones at once.",
    "Herkes aynı anda, kendi telefonundan, kulaklıkla söyler. Kayıtlar tek şarkıda birleşir.": "Everyone sings at the same time, on their own phone, with headphones. The takes are merged into one song.",
    "Herkesinki gelince birleştirilmiş şarkı burada çalar.": "When everyone's take arrives, the merged song plays here.",
    "Kayıtlar birleştiriliyor…": "Merging the takes…", "Birleştiriliyor…": "Merging…", "birleştiriliyor": "merging", "Gönderildi": "Sent", "Gönderilemedi": "Couldn't send",
    "Bitir (baştan almak için)": "Finish (to start over)", "Deneme süresi doldu": "Trial time is up", "Şarkı bitti": "Song finished",
    "Şarkı telefonundan çalacak, sen kendi bölümlerini söyleyeceksin. Hoparlörden çalarsa müzik de kayda girer.": "The song plays from your phone and you sing your own parts. If it plays from the speaker, the music gets into the recording too.",
    "Şarkıyı ezbere bilmiyorsan aç: şarkıcının sesi kısık çalar, sen üstüne söylersin. Kulaklıkla kayda girmez.": "Turn it on if you don't know the song by heart: the singer's voice plays quietly and you sing over it. With headphones it doesn't get into the recording.",
    "hazır": "ready", "hizalandı": "aligned", "hizalanamadı": "couldn't align", "hizalanamadı (tahmini yerde)": "couldn't align (estimated position)",
    "Başla": "Start", "Yeniden başla": "Start again", "Telefonla katıl": "Join with your phone", "Katılım QR kodu": "Join QR code",
    "Oyuncu": "Player", "Solist": "Singer", "Gecikme": "Delay", "Güven": "Confidence", "Durum": "Status", "çalıyor": "playing", "Şarkı çalıyor · kayıt alınıyor": "Song playing · recording",
    "Birleştirilmiş şarkı ·": "Merged song ·", "indir": "download", "(en çok söylenen yer)": "(most sung part)", "Gelişmiş → Devam et": "Advanced → Proceed", "güvenli değil": "not secure",
    "Herkes kulaklık taksın. Evde PC'den açınca tarayıcı ilk seferde \"güvenli değil\" der: \"Gelişmiş → Devam et\" (mikrofon için gerekli).":
      "Everyone should wear headphones. When opened from a home PC, the browser says \"not secure\" the first time: \"Advanced → Proceed\" (needed for the mic).",
    // ---- sunucunun sabit iletileri ----
    "Ses işçisi kapandı; yeni ses gelene kadar video sesi.": "The audio worker stopped; video sound until new audio arrives.",
    "Ayrı ses hazır: video sessiz, vokal ve müzik ayrı çalıyor.": "Separate audio ready: the video is muted, vocals and music play separately.",
    "Geri alınacak bir şey yok.": "Nothing to undo.", "İleri alınacak bir şey yok.": "Nothing to redo.",
    "Bu bölümler bu arada değişmiş, ileri alınamadı.": "These parts changed in the meantime; couldn't redo.",
    "Bu bir YouTube linki değil gibi. Ör. https://youtu.be/… ya da youtube.com/watch?v=…": "That doesn't look like a YouTube link. E.g. https://youtu.be/… or youtube.com/watch?v=…",
    "Yalnız kendi bölümünü kaydedebilirsin.": "You can only record your own part.",
    "Bu bölüm oylamayla finalden çıkarıldı; kayıt yapılamaz.": "This part was removed from the final by vote; it can't be recorded.",
    "Bu bölümdeki kayıt başkasının; silme izni kapalı (çark → İzinler).": "The take in this part is someone else's; deleting is off (gear → Permissions).",
    "Bu odada fotoğraf yükleyemezsin (oylamayla gizlendi).": "You can't upload a photo in this room (hidden by vote).",
    "Bu odada bölüm taşıma kapalı (çark → Bölüm taşıma).": "Moving parts is off in this room (gear → Moving parts).",
    "Bölmek için bölümün içinde bir yer seç (kenarlardan 0.3 sn içeride).": "To split, pick a spot inside the part (0.3 s in from the edges).",
    "Final için videonun ayrı sesi (müzik + vokal) hazır olmalı.": "The final needs the video's separate audio (music + vocals).",
    "Henüz seslendirilmiş bölüm yok": "No dubbed parts yet", "Final zaten hazırlanıyor.": "The final is already being prepared.",
    "Bu odada susturuldun: sohbete yazamazsın.": "You've been muted in this room: you can't write in the chat.",
    "Bu final bulunamadı (son 3 final saklanır).": "This final wasn't found (the last 3 finals are kept).", "Açık dinleme yok.": "No open listening.",
    "Bu oyuncunun fotoğrafı yok.": "This player has no photo.", "kayıt çözülemedi": "couldn't decode the take",
    "fotoğraf JPEG olmalı, en çok 200 KB": "the photo must be JPEG, at most 200 KB", "emoji PNG olmalı, en çok 48 KB": "the emoji must be PNG, at most 48 KB",
    "altyazı dosyası en çok 1 MB": "the subtitle file is at most 1 MB",
  };

  // değişkenli metinler
  const ASAMA = { "Çekim": "Recording", "Hype": "Hype", "İndirme": "Download" };
  const as = (x) => ASAMA[x] || x;
  const bolum = (n) => `${n} ${n === "1" ? "part" : "parts"}`;
  // işçiden gelen "Ses hazırlanamadı" sebepleri
  const SES_HATA = { "Video bilgisi alınamadı (video kapalı ya da gizli olabilir).": "Couldn't get the video's details (it may be private or unavailable).",
    "Videonun sesi alınamadı (birkaç kez denendi).": "Couldn't get the video's audio (tried several times)." };
  const sesHata = (x) => SES_HATA[x] || x;
  const AYAR = {   // server.py AYARLAR
    "herkes başkalarının kayıtlarını duyar.": "everyone hears the others' takes.", "herkes yalnız kendi kaydını duyar.": "everyone hears only their own take.",
    "bölümler sürüklenerek başka kişiye taşınabilir.": "parts can be dragged to another person.", "bölümler başka kişiye taşınamaz.": "parts can't be moved to another person.",
    "başkasının bölümü zamanda kaydırılıp uzatılabilir.": "others' parts can be shifted in time and resized.",
    "başkasının bölümü zamanda kaydırılamaz, uzatılıp kısaltılamaz (kendi bölümün serbest).": "others' parts can't be shifted in time or resized (your own are free).",
    "başkasının bölümü ve kaydı silinebilir.": "others' parts and takes can be deleted.", "başkasının bölümü ve kaydı silinemez (kendi bölümün serbest).": "others' parts and takes can't be deleted (your own are free).",
    "başkasının şeridine bölüm açılabilir.": "parts can be created on others' lanes.",
    "başkasının şeridine bölüm açılamaz: çizme, yapıştırma, bölme (kendi şeridin serbest).": "no parts can be created on others' lanes: drawing, pasting, splitting (your own lane is free).",
  };
  const MIKS = { "müzik": "music", "orijinal vokal": "original vocals", "kayıtlar": "takes" };
  const IZIN = { "zamanda kaydırma": "shifting in time", "silme": "deleting", "bölüm açma": "creating parts" };
  const Z = "(\\d+:\\d\\d(?:\\.\\d)?)";   // 0:31 ya da 0:04.3
  const ic = (x) => KIO.dil.t(x);          // başka bir cümlenin içindeki cümle (oylama sorusu, hata) de çevrilsin
  const K = [
    // giriş, oda
    [/^(\S+) kodlu açık bir oda yok\. Kod yanlış ya da oda kapanmış olabilir\.$/, "There's no open room with code $1. The code may be wrong or the room closed."],
    [/^Oda dolu \(en çok (\d+) kişi\)\. Yer açılınca girersin\.$/, "The room is full (at most $1 people). You'll get in when a spot opens."],
    [/^Oda kodu kopyalandı: (.*)$/, "Room code copied: $1"],
    [/^Açıklama: (.+)$/, (a) => `Info: ${S[a] || a}`],
    // oyuncular, bölümler
    [/^(sen · )?🔇 susturuldu · (\d+) bölüm$/, (ben, n) => `${ben ? "you · " : ""}🔇 muted · ${bolum(n)}`],
    [/^sen · (\d+) bölüm$/, (n) => `you · ${bolum(n)}`], [/^(\d+) bölüm$/, bolum],
    [/^(\d+) bölüm · ([\d.]+) sn$/, (n, s) => `${bolum(n)} · ${s} s`], [/^([\d.]+) sn$/, "$1 s"],
    [/^(\d+) bölüm seçili$/, (n) => `${bolum(n)} selected`],
    [/^(.+): kayıtlarının sesi( \(bu cihaz\))?$/, (a, c) => `${a}: volume of their takes${c ? " (this device)" : ""}`],
    [/^(.+) sesi \(bu cihaz\)$/, (a) => `${KIO_EN.sozluk[a] || a} volume (this device)`],
    [/^(.+): bölümlerini sırayla videoyla dinle$/, "$1: listen to their parts in order with the video"],
    [/^(.+): bütün bölümleri tek mp3'te, sırayla$/, "$1: all parts in one mp3, in order"],
    [/^(.+): seslendirdiği bölümler$/, "$1: the parts they dubbed"],
    [/^(.+) · hazır$/, "$1 · ready"],
    // kayıt
    [new RegExp(`^Kayıt: ${Z}–${Z} · bölüm sonunda kendiliğinden durur$`), "Recording: $1–$2 · stops by itself at the end of the part"],
    [new RegExp(`^(Dinle|Prova): ${Z}–${Z}(?: · sonra (\\d+) bölüm daha)?$`), (k, a, b, n) => `${k === "Dinle" ? "Listen" : "Rehearse"}: ${a}–${b}${n ? ` · then ${n} more` : ""}`],
    [/^Hazırlan… (\d+)$/, "Get ready… $1"],
    [/^Kayıt gönderilemedi, ([\d.]+) sn sonra yeniden deneniyor…$/, "Couldn't send the take, retrying in $1 s…"],
    [/^Altyazı yüklendi \((\d+) satır\)$/, "Subtitles uploaded ($1 lines)"],
    [/^(.+) \+10 puan$/, "$1 +10 points"],
    [/^(\d+) bölüm (kesildi|kopyalandı)\. Ctrl\+V: imlecin olduğu yere yapıştırır$/, (n, k) => `${bolum(n)} ${k === "kesildi" ? "cut" : "copied"}. Ctrl+V: pastes at the cursor`],
    [/^(\d+) bölüm kopyalandı; başkasının (\d+) bölümü silinmedi \(çark → İzinler\)$/, (n, m) => `${bolum(n)} copied; ${bolum(m)} of others weren't deleted (gear → Permissions)`],
    [/^(.*)Bu odada başkasının bölümünde (.+) kapalı \(çark → İzinler\)\.?$/, (b, k) => `${b}In this room ${IZIN[k] || k} is off on others' parts (gear → Permissions).`],
    [/^Oynatıcı hatası \((.+)\)\.$/, "Player error ($1)."], [/^(.+) Başka bir link dene\.$/, (a) => `${KIO_EN.sozluk[a] || a} Try another link.`],
    // ses durumu
    [/^Ses (hazırlanıyor|işleniyor|kuruluyor)(?: \((.+)\))?…$/, (a, k) => `${{ "hazırlanıyor": "Preparing", "işleniyor": "Processing", "kuruluyor": "Setting up" }[a]} audio${k ? ` (${k})` : ""}…`],
    [/^Ses sırada, hazırlayan: (.+)…$/, "Audio queued, prepared by: $1…"],
    [/^Ses hazırlanamadı: (.*) Video sesiyle devam\.$/, (a) => `Couldn't prepare the audio: ${sesHata(a)} Continuing with the video's sound.`],
    [/^Ses hazırlanamadı: (.*)$/, (a) => `Couldn't prepare the audio: ${sesHata(a)}`],
    // geçiş kartı
    [/^(Hype|İndirme)'y?[ae] geçiş$/, (a) => `On to ${as(a)}`], [/^Devam → (.+)$/, (a) => `Continue → ${as(a)}`],
    [/^Oda (.+) bölümünde\. Basınca sen de geçersin\.$/, (a) => `The room is in ${as(a)}. Press to join it.`],
    [/^(\d+)\/(\d+) hazır\. Bekleniyor: (.*)$/, "$1/$2 ready. Waiting for: $3"],
    [/^(\d+)\/(\d+) hazır\. Herkes basınca (.+) bölümü açılır\.$/, (a, b, c) => `${a}/${b} ready. ${as(c)} opens when everyone presses.`],
    [/^Şimdi:$/, "Now:"],
    // dinleme
    [/^(\d+) hak kaldı$/, (n) => `${n} ${n === "1" ? "right" : "rights"} left`], [/^Oda (.+)$/, "Room $1"],
    [/^✓ (.+) için (\d+)\/(\d+)$/, "✓ $2/$3 for $1"],
    // sohbet: sunucu duyuruları
    [new RegExp(`^(.+) ${Z}–${Z} bölümünü kendine aldı\\.$`), "$1 took the $2–$3 part."],
    [new RegExp(`^(.+) ${Z}–${Z} bölümünü (.+?)'y?[ae] verdi\\.$`), "$1 gave the $2–$3 part to $4."],
    [new RegExp(`^(.+) ${Z}–${Z} bölümünü (.+?)'y?[ae] taşıdı\\.$`), "$1 moved the $2–$3 part to $4."],
    [new RegExp(`^(.+) ${Z}–${Z} bölümünü seslendirdi\\.$`), "$1 dubbed the $2–$3 part."],
    [new RegExp(`^(.+) ${Z}–${Z} bölümünü sildi\\.$`), "$1 deleted the $2–$3 part."],
    [/^(.+) (\d+) bölümü sildi\.$/, (a, n) => `${a} deleted ${bolum(n)}.`],
    [new RegExp(`^(.+) (\\d+) bölüm yapıştırdı \\(${Z}\\)\\.$`), (a, n, z) => `${a} pasted ${bolum(n)} (${z}).`],
    [new RegExp(`^(.+) ${Z}–${Z} bölümünü ${Z}'[dt][ae] ikiye böldü\\.$`), "$1 split the $2–$3 part in two at $4."],
    [new RegExp(`^(.+) sildiği ${Z}–${Z} bölümünü geri getirdi\\.$`), "$1 brought back the $2–$3 part they deleted."],
    [/^(.+) sildiği (\d+) bölümü geri getirdi\.$/, (a, n) => `${a} brought back ${bolum(n)} they deleted.`],
    [/^(.+) yapıştırdığı (\d+) bölümü geri aldı\.$/, (a, n) => `${a} undid pasting ${bolum(n)}.`],
    [new RegExp(`^(.+) eklediği ${Z}–${Z} bölümünü geri aldı\\.$`), "$1 undid adding the $2–$3 part."],
    [/^(.+) böldüğü bölümü birleştirdi\.$/, "$1 joined the part they split."], [/^(.+) sildiği kaydı geri getirdi\.$/, "$1 brought back the take they deleted."],
    [/^(.+) yeni video açtı\.$/, "$1 opened a new video."],
    [/^Ses işçisi bağlandı: (.+)\.$/, "Audio worker connected: $1."], [/^Sesi artık (.+) hazırlıyor\.$/, "$1 is now preparing the audio."],
    [/^Dublajın mp3'ü hazır \(#(\d+), (.+), (.+)\)\.$/, "The dub's mp3 is ready (#$1, $2, $3)."],
    [/^(.+) dublajın mp3'ünü hazırlıyor…$/, "$1 is preparing the dub's mp3…"],
    [/^(.+) dublajın mp3'ünü istedi; oda sahibi (.+) hazırlıyor…$/, "$1 asked for the dub's mp3; the room owner, $2, is making it…"],
    [/^(.+) dublajın mp3'ünü istedi; oda sahibi odada değil, (.+) hazırlıyor…$/, "$1 asked for the dub's mp3; the room owner isn't here, so $2 is making it…"],
    [/^Hazırlanıyor… %(\d+)$/, "Preparing… $1%"],
    [/^Final alınamadı: (.*)$/, (a) => `Couldn't get the final: ${({ "dosyayı tutan oyuncu odada değil": "the player who has the file isn't in the room", "P2P bağlantısı kurulmadı": "no peer connection" })[a] || a}`], [/^Final oluşturulamadı: hazırlayan oyuncu zamanında hazırlayamadı\.$/, "Couldn't create the final: the player making it ran out of time."],
    [/^Final oluşturulamadı: hazırlayan oyuncu odadan çıktı\.$/, "Couldn't create the final: the player making it left the room."],
    [/^Final oluşturulamadı: odada kimse yok\.$/, "Couldn't create the final: nobody is in the room."],
    [/^Final oluşturulamadı: dosya bilgisi geçersiz\.$/, "Couldn't create the final: the file's details are invalid."],
    [/^Final oluşturulamadı: (.*)$/, "Couldn't create the final: $1"],
    [/^(.+) altyazı dosyası yükledi \((\d+) satır\)\.$/, "$1 uploaded a subtitle file ($2 lines)."],
    [/^(.+) altyazı dosyası yükledi \((\d+) satır; yalnız bu odada\)\.$/, "$1 uploaded a subtitle file ($2 lines; this room only)."],
    [/^(.+) yüklenen altyazıyı kaldırdı\.$/, "$1 removed the uploaded subtitles."],
    [/^(.+) şarkı sözlerini (gösterdi|gizledi)\.$/, (a, k) => `${a} ${k === "gösterdi" ? "showed" : "hid"} the lyrics.`],
    [/^(.+) şarkı sözlerini otomatiğe aldı\.$/, "$1 set the lyrics to auto."],
    [/^(.+) (Çekim|Hype|İndirme) bölümüne geçti\.$/, (a, b) => `${a} moved on to ${as(b)}.`],
    [/^(.+) (Çekim|Hype|İndirme) bölümüne döndü\.$/, (a, b) => `${a} went back to ${as(b)}.`],
    [/^🎚️ (.+): (müzik|orijinal vokal|kayıtlar) %(\d+)\.$/, (a, k, n) => `🎚️ ${a}: ${MIKS[k]} ${n}%.`],
    [/^🎚️ (.+): (.+) kayıtları %(\d+)\.$/, "🎚️ $1: $2's takes $3%."],
    [/^🎚️ (.+): kayıtlı bölümlerde orijinal vokal (kapalı|açık)\.$/, (a, k) => `🎚️ ${a}: original vocals in recorded parts ${k === "kapalı" ? "off" : "on"}.`],
    [/^🎧 (.+) Final #(\d+)'[iıuü] birlikte dinlemeye açtı\.$/, "🎧 $1 opened Final #$2 for listening together."],
    [/^(.+): (.+)$/, (a, b) => AYAR[b] ? `${a}: ${AYAR[b]}` : null],
    [/^(.+) (geri aldı|ileri aldı): (\d+) bölüm (geri geldi|yeniden silindi)\.$/, (a, k, n, s) => `${a} ${k === "geri aldı" ? "undid" : "redid"}: ${bolum(n)} ${s === "geri geldi" ? "came back" : "deleted again"}.`],
    [/^🗳️ Oylama açıldı: (.+) \((\d+) sn\)$/, (q, n) => `🗳️ Vote opened: ${ic(q)} (${n} s)`],
    [/^🗳️ Oylama geçti \((\d+) Evet\): (.+)$/, (n, q) => `🗳️ Vote passed (${n} Yes): ${ic(q)}`],
    [/^🗳️ Oylama düştü \((\d+) Evet, (\d+) Hayır\): (.+)$/, (e, h, q) => `🗳️ Vote failed (${e} Yes, ${h} No): ${ic(q)}`],
    // oylama sorusu ve geçince duyurusu (modes/dublaj/oylama.py _soru), oylama bandı
    [/^(.+) susturulsun mu\?$/, "Mute $1?"], [/^(.+) susturuldu: kayıtları çalmaz, sohbete yazamaz\.$/, "$1 was muted: their takes don't play and they can't write in the chat."],
    [/^(.+) için susturma kalksın mı\?$/, "Lift the mute for $1?"], [/^(.+) için susturma kalktı\.$/, "The mute for $1 was lifted."],
    [/^(.+) adlı oyuncunun fotoğrafı gizlensin mi\?$/, "Hide $1's photo?"], [/^(.+) adlı oyuncunun fotoğrafı gizlendi\.$/, "$1's photo was hidden."],
    [/^(.+) yeniden fotoğraf yükleyebilsin mi\?$/, "Let $1 upload a photo again?"], [/^(.+) yeniden fotoğraf yükleyebilir\.$/, "$1 can upload a photo again."],
    [/^"(.+)" adı gizlensin mi\?$/, "Hide the name \"$1\"?"], [/^"(.+)" adı gizlendi\.$/, "The name \"$1\" was hidden."],
    [/^(.+) kendi adını geri alsın mı\?$/, "Give $1 their name back?"], [/^(.+) adını geri aldı\.$/, "$1 got their name back."],
    [new RegExp(`^${Z}–${Z} bölümü \\((.+)\\) finalden çıkarılsın mı\\?$`), "Remove the $1–$2 part ($3) from the final?"],
    [new RegExp(`^${Z}–${Z} bölümü \\((.+)\\) finalden çıkarıldı\\.$`), "The $1–$2 part ($3) was removed from the final."],
    [new RegExp(`^${Z}–${Z} bölümü \\((.+)\\) finale geri dönsün mü\\?$`), "Put the $1–$2 part ($3) back in the final?"],
    [new RegExp(`^${Z}–${Z} bölümü \\((.+)\\) finale geri döndü\\.$`), "The $1–$2 part ($3) is back in the final."],
    [/^✔ (\d+) Evet · ✖ (\d+) Hayır$/, "✔ $1 Yes · ✖ $2 No"], [/^geçmesi için (\d+) \/ (\d+)$/, "needs $1 / $2 to pass"],
    [/^(.+): raporla \/ oylama$/, "$1: report / vote"],
    [/^(.+) · seslendirildi$/, "$1 · dubbed"], [/^(.+) · oylamayla çalmıyor$/, "$1 · not playing (by vote)"],
    [/^en çok (\d+) özel emoji eklenebilir$/, "at most $1 custom emoji can be added"], [/^altyazı okunamadı: (.*)$/, "couldn't read the subtitles: $1"],
    [/^Rapor alındı\. Oylama açılmadı: (.*)$/, (a) => `Report received. No vote opened: ${ic(a)}`],
    // şarkı sırası
    [/^(\d+) hakkın kaldı$/, "songs left: $1"],
    [/^hakkın doldu$/, "song limit reached"],
    [/^(\d+)\/(\d+) hazır\. Herkes basınca açılır: (.+)$/, "$1/$2 ready. Opens when everyone presses: $3"],
    [/^Bu video zaten sırada \((.+) ekledi\)\.$/, "This video is already in the queue ($1 added it)."],
    [/^En çok (\d+) şarkı: birini çıkar ya da çalmasını bekle\.$/, "At most $1 songs: remove one or wait for it to play."],
    [/^(.+) sıraya bir şarkı ekledi\.$/, "$1 added a song to the queue."], [/^(.+) sıradan bir şarkı çıkardı\.$/, "$1 removed a song from the queue."],
    [/^⏭ Sıradaki şarkı açıldı: (.+) \((.+) ekledi\)\.$/, "⏭ Next song opened: $1 ($2 added it)."],
    [/^"(.+)" sıradan çıkarılsın mı\?$/, "Remove \"$1\" from the queue?"], [/^"(.+)" sıradan çıkarıldı\.$/, "\"$1\" was removed from the queue."],
    // P2P şarkı (KIO_P2P)
    [/^Şarkı geliyor: %(\d+)$/, "Song arriving: $1%"], [/^Şarkı geliyor: sırada (\d+)$/, "Song arriving: number $1 in line"],
    [/^Şarkı alınamadı \((.+)\), yeniden denenecek$/, "Couldn't get the song ($1), will retry"],
    [/^⏳ Hazırlanıyor · (\d+)\/(\d+) hazır · (\d+) sn$/, "⏳ Preparing · $1/$2 ready · $3 s"],
    [/^Şarkı eklenemedi: (.+)$/, (a) => `Couldn't add the song: ${S[a] || a}`],
    [/^Şarkı en çok (\d+) dakika olabilir\.$/, "A song can be at most $1 minutes."],
    [/^Şarkının bir parçası en çok (\d+) MB olabilir\.$/, "Each part of a song can be at most $1 MB."],
    [/^⏳ Şarkı hazırlanıyor: (.+) \((.+) ekledi\)\. Herkes hazır olunca başlar \(en çok (\S+) sn\)\.$/,
      "⏳ Preparing the song: $1 ($2 added it). It starts when everyone is ready (at most $3 s)."],
    [/^▶ Şarkı açıldı: (.+) \((.+) ekledi\)\.(?: (\d+) kişi hazır değildi, hazır olunca katılır\.)?$/,
      (a, b, n) => `▶ Song opened: ${a} (${b} added it).${n ? ` ${n} ${n === "1" ? "person wasn't" : "people weren't"} ready; they join when ready.` : ""}`],
    [/^(.+) ekledi$/, "added by $1"],
    [/^♪ "(.+)" sıradan düştü: şarkıyı verebilecek kimse kalmadı\.$/, "♪ \"$1\" dropped out of the queue: no one is left who can share the song."],
    [/^♪ "(.+)" açılamadı: şarkıyı verebilecek kimse kalmadı\.$/, "♪ \"$1\" couldn't open: no one is left who can share the song."],
    [/^(.+) odadan çıkarıldı\.$/, "$1 was removed from the room."], [/^(.+) odadan atılsın mı\?$/, "Remove $1 from the room?"],
    // Hep birlikte
    [/^BAŞLAT(?: \((\d+) hazır\))?$/, (n) => n ? `START (${n} ready)` : "START"],
    [/^(.+) modu →$/, (a) => `${S[a] || a} mode →`],
    [/^· (\d+) kişi, (\d+) hazır$/, "· $1 people, $2 ready"],
    [/^Mikrofon açılamadı: (.+)\. Tarayıcı izinlerini kontrol et\.$/, "Couldn't open the microphone: $1. Check the browser permissions."],
    [/^Ses çalınamadı: (.+)$/, "Couldn't play the sound: $1"], [/^Kaydı gelmeyen: (.+)$/, "No take from: $1"],
    [/^gecikme (\S+) ms · güven (\S+)$/, "delay $1 ms · confidence $2"], [/^Solist (\d+)$/, "Singer $1"],
  ];
  // ifadesi null dönen kalıp eşleşmemiş sayılır (KIO.dil sıradakine geçmez; null döner)
  const kaliplar = K.map(([re, f]) => [re, typeof f === "function" ? (...a) => f(...a) : f]);
  function eksik() {   // İngilizcedeyken çevrilmemiş görünen Türkçe metinler (sözlüğe eklemek için)
    const tr = /[çğıöşüÇĞİÖŞÜ]|\b(ve|bir|bu|ile|için|yok|var|bölüm|kayıt|oda|ses|Dinle|Kapat|Sil)\b/;
    // sözlükten çıkmış İngilizce metin sayılmaz ("I've read it"teki "ve", "Türkiye"deki "ü" Türkçe sanılıyordu; 2026-11-23)
    const cevrilmis = new Set(Object.values(S));
    const out = new Set(), w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) { const t = w.currentNode.data.trim(); if (t && tr.test(t) && !cevrilmis.has(t) && !w.currentNode.parentNode.closest("script,style,[data-cevirme]")) out.add(t); }
    document.querySelectorAll("[title],[placeholder],[aria-label]").forEach(el => ["title", "placeholder", "aria-label"].forEach(a => {
      const v = el.getAttribute(a); if (v && tr.test(v) && !cevrilmis.has(v) && !el.closest("[data-cevirme]")) out.add(`@${a}: ${v}`); }));
    return [...out];
  }
  return { sozluk: S, kaliplar, eksik };
})();
