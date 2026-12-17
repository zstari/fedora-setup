# Fedora telepítés utáni beállító

Egykattintásos alapbeállítások friss Fedora telepítés után, teljes
átláthatósággal: minden feladat megmutatja a pontos parancsokat, mielőtt
bármi lefutna, és semmi nem hajtódik végre, amíg ki nem választod,
át nem nézed és meg nem erősíted.

**[English README](README.md)**

## Feladatok

Rendszer:
- Rendszerfrissítés elsőként
- RPM Fusion Free + Nonfree tárolók
- Teljes multimédia kodekek (ffmpeg, GStreamer)
- Microsoft alap betűtípusok
- Hardveres videógyorsítás (VAAPI)
- Flathub tároló
- Firmware-frissítés ellenőrzés (fwupd)
- Gyorsabb DNF letöltés (párhuzamos letöltés, leggyorsabb tükör)
- Óra javítás Windowsról váltás után (RTC UTC-re + NTP; megszünteti az alvás utáni hangrecsegést és darabos animációt)

Asztal:
- KDE kényelmi finomhangolás (NumLock, dupla kattintás megnyitáshoz)
- macOS-stílusú KDE effektek (Magic Lamp minimalizálási animáció)

Mentés:
- Rendszer-pillanatképek (Timeshift — Fedorán RSYNC módot válassz; a Btrfs mód nem támogatja a Fedora subvolume-elrendezését)
- Személyes fájlok mentése (Pika Backup)

Alkalmazások, egyenként választhatók:
- Brave Origin böngésző (letisztított Brave, Linuxon ingyenes)
- JamesDSP a jobb laptop hangért, mellékelt LaptopSpeakers presettel
  (dinamikus basszuskiemelés, hangolt EQ, sztereó szélesítés, limiter)
- VLC, OnlyOffice, Telegram, Spotify, VS Code, Steam, GIMP (Flatpak)

## Telepítés

    git clone https://github.com/zstari/fedora-setup.git && cd fedora-setup && ./install.sh

Vagy telepítés nélkül futtatva:

    python3 fedora-setup.py

## Biztonság

- Semmi nem fut, amíg meg nem nyomod az "Apply selected" gombot és meg nem erősíted.
- A pontos parancsok mindig látszanak az előnézetben.
- A parancsok látható terminálban futnak, minden kimenetet és jelszókérést látsz.
- Nincs telemetria, nincs rejtett módosítás, nincs fiók.
- **Figyelmeztetés régi hardverre:** a PyQt6 telepítése (és az
  opcionális rendszerfrissítés feladat) rendszerfrissítést is hozhat,
  például Qt és Plasma csomagokat. Nagyon régi hardveren (pl. Intel
  HD Graphics 3000) egy Plasma/Qt frissítés eltörheti a grafikus
  felületet. A telepítő rákérdez a PyQt6 telepítésére. Frissítés
  előtt érdemes Timeshift pillanatképet készíteni.

## Jogi nyilatkozat

Független közösségi projekt. Nem áll kapcsolatban a Fedora Projekttel vagy a
Red Hat vállalattal. A „Fedora” a Red Hat, Inc. védjegye. A Brave és Brave
Origin a Brave Software, Inc. védjegyei. A többi terméknév a tulajdonosaié,
kizárólag a telepítésre kerülő szoftver jelzésére szolgál.

A szoftver „ahogy van” alapon érhető el, mindenféle garancia nélkül, az
[MIT licenc](LICENSE) feltételei szerint. A szerző nem vállal felelősséget a
használatából eredő károkért vagy adatvesztésért. Alkalmazás előtt nézd át a
parancsokat; a rendszer szintű módosítások a te felelősséged.

## Licenc

MIT License — részletek a [LICENSE](LICENSE) fájlban.
