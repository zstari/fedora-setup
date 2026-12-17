# Fedora Post-Install Setup

One-click essentials after a fresh Fedora install, with full transparency:
every task shows the exact commands before anything runs, and nothing
executes until you select tasks, review them and confirm.

**[Magyar leírás / Hungarian README](README.hu.md)**

## Tasks

System:
- System update first
- RPM Fusion Free + Nonfree repositories
- Full multimedia codecs (ffmpeg, GStreamer)
- Microsoft core fonts
- Hardware video acceleration (VAAPI)
- Flathub remote
- Firmware update check (fwupd)
- Faster DNF downloads (parallel downloads, fastest mirror)
- Clock fix after switching from Windows (RTC to UTC + NTP; fixes crackling audio and stuttering animations after sleep)

Desktop:
- KDE quality-of-life tweaks (NumLock, double-click to open)
- macOS-style KDE effects (Magic Lamp minimise animation)

Backup:
- System snapshots (Timeshift — choose RSYNC mode on Fedora; its Btrfs mode does not support Fedora's subvolume layout)
- Personal file backup (Pika Backup)

Apps, each selectable individually:
- Brave Origin browser (minimalist Brave, free on Linux)
- JamesDSP for better laptop speaker sound, with a bundled LaptopSpeakers
  preset (dynamic bass boost, tuned EQ, stereo widening, limiter)
- VLC, OnlyOffice, Telegram, Spotify, VS Code, Steam, GIMP (Flatpak)

## Install

    git clone https://github.com/zstari/fedora-setup.git && cd fedora-setup && ./install.sh

Or run without installing:

    python3 fedora-setup.py

## Safety

- Nothing runs until you press "Apply selected" and confirm.
- The exact commands are always visible in the preview pane.
- Commands run visibly in a terminal, so you see all output and password
  prompts.
- No telemetry, no hidden changes, no accounts.
- **Warning for older hardware:** installing PyQt6 (and the optional
  "System update" task) updates system packages such as Qt and Plasma.
  On very old hardware (e.g. Intel HD Graphics 3000) a Plasma/Qt
  update can break the graphical session. The installer asks before
  installing PyQt6. Consider a Timeshift snapshot before updating.

## Legal notice

Independent community project. Not affiliated with the Fedora Project or
Red Hat. "Fedora" is a trademark of Red Hat, Inc. Brave and Brave Origin are
trademarks of Brave Software, Inc. Other product names belong to their
respective owners and are used only to indicate what gets installed.

The software is provided "as is", without warranty of any kind, under the
terms of the [MIT License](LICENSE). The author is not liable for any damage
or data loss arising from its use. Review the commands before applying them;
system-level changes are your responsibility.

## License

MIT License — see [LICENSE](LICENSE).
