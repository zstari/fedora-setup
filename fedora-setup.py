#!/usr/bin/env python3
"""Fedora Post-Install Setup — one-click essentials after a fresh Fedora install.

Every task shows exactly what it will run before anything is executed.
Nothing runs without the user pressing the apply button and confirming.
"""
import shlex
import subprocess
import sys
import tempfile

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
    QPushButton, QScrollArea, QComboBox, QTextEdit, QVBoxLayout, QWidget,
)

# Each task: (id, title, description, commands, needs_root, default_on)
TASKS = [
    ("update", "System update first",
     "Update all installed packages before installing anything else.",
     ["sudo dnf upgrade --refresh -y"],
     True, True),
    ("rpmfusion", "RPM Fusion repositories",
     "Free + Nonfree repos — required for full codecs and many drivers.",
     ["sudo dnf install -y https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-$(rpm -E %fedora).noarch.rpm https://mirrors.rpmfusion.org/nonfree/fedora/rpmfusion-nonfree-release-$(rpm -E %fedora).noarch.rpm"],
     True, True),
    ("codecs", "Multimedia codecs",
     "Full ffmpeg and GStreamer codec set for video playback in browsers and players.",
     ["sudo dnf install -y ffmpeg --allowerasing",
      "sudo dnf install -y @multimedia --exclude=PackageKit-gstreamer-plugin"],
     True, True),
    ("vaapi", "Hardware video acceleration (VAAPI)",
     "Intel/AMD VAAPI drivers so browser video uses the GPU instead of the CPU. "
     "Better battery life on laptops. Requires RPM Fusion.",
     ["if lspci | grep -qi 'VGA.*Intel'; then sudo dnf install -y intel-media-driver libva-intel-driver --allowerasing; fi",
      "if lspci | grep -qiE 'VGA.*(AMD|ATI)'; then sudo dnf install -y mesa-va-drivers-freeworld --allowerasing; fi"],
     True, True),
    ("fonts", "Microsoft core fonts",
     "Arial, Times New Roman, Courier New etc. for document compatibility. "
     "Fonts are not bundled: the installer downloads them under the Microsoft EULA.",
     ["sudo dnf install -y curl cabextract xorg-x11-font-utils fontconfig",
      "sudo rpm -U --nodigest --nosignature https://downloads.sourceforge.net/project/mscorefonts2/rpms/msttcore-fonts-installer-2.6-1.noarch.rpm"],
     True, False),
    ("flathub", "Flathub repository",
     "Enable the Flathub Flatpak remote for desktop apps.",
     ["flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo"],
     False, True),
    ("firmware", "Firmware updates check",
     "Check for BIOS/firmware updates via fwupd (LVFS).",
     ["fwupdmgr refresh --force || true", "fwupdmgr get-updates || true"],
     False, True),
    ("kde_tweaks", "KDE quality-of-life tweaks",
     "NumLock on at login, single-click disabled (double-click to open), "
     "night color schedule left untouched.",
     ["kwriteconfig6 --file kcminputrc --group Keyboard --key NumLock 0",
      "kwriteconfig6 --file kdeglobals --group KDE --key SingleClick false"],
     False, False),
    ("dnf_speed", "Faster DNF downloads",
     "Parallel downloads and fastest mirror selection in dnf.conf.",
     ["sudo sh -c \"grep -q max_parallel_downloads /etc/dnf/dnf.conf || echo 'max_parallel_downloads=10' >> /etc/dnf/dnf.conf\"",
      "sudo sh -c \"grep -q fastestmirror /etc/dnf/dnf.conf || echo 'fastestmirror=True' >> /etc/dnf/dnf.conf\""],
     True, True),
    ("brave_origin", "Brave Origin browser",
     "Minimalist Brave without AI, Rewards, Wallet or VPN — free on Linux. "
     "Official Brave RPM repository.",
     ["sudo dnf install -y dnf-plugins-core",
      "sudo dnf config-manager addrepo --from-repofile=https://brave-browser-rpm-release.s3.brave.com/brave-browser.repo || true",
      "sudo dnf install -y brave-origin"],
     True, False),
    ("clock_fix", "Clock fix after switching from Windows",
     "If Fedora replaced Windows (no dual boot), the installer may leave the "
     "hardware clock in local-time mode. After every sleep the system time "
     "jumps ~1 hour, chrony slows the kernel clock to compensate, and audio "
     "starts crackling while animations stutter. This switches the RTC to "
     "UTC, steps the time immediately and enables NTP. Skip this if you "
     "dual-boot Windows.",
     ["timedatectl status",
      "sudo chronyc makestep",
      "sudo timedatectl set-local-rtc 0",
      "sudo timedatectl set-ntp true",
      "timedatectl status"],
     True, False),
    ("audio", "Better laptop speaker sound (JamesDSP)",
     "Laptop speakers sound thin on Linux because the Windows Dolby/Bang & Olufsen "
     "tuning is missing. JamesDSP adds system-wide bass boost, dynamic range "
     "compression and AutoEQ headphone correction for PipeWire.",
     ["flatpak install -y flathub me.timschneeberger.jdsp4linux",
      "mkdir -p ~/.config/jamesdsp/presets ~/.var/app/me.timschneeberger.jdsp4linux/config/jamesdsp/presets",
      "for src in ~/.local/share/fedora-setup/LaptopSpeakers.conf ~/fedora-setup/presets/LaptopSpeakers.conf; do [ -f \"$src\" ] && cp \"$src\" ~/.config/jamesdsp/presets/ && cp \"$src\" ~/.var/app/me.timschneeberger.jdsp4linux/config/jamesdsp/presets/ && break; done; true",
      "echo 'Open JamesDSP and load the LaptopSpeakers preset (dynamic bass boost, tuned EQ, stereo widening, limiter).'"],
     False, False),
    ("kde_macos", "macOS-style KDE effects (Magic Lamp)",
     "Enable the Magic Lamp minimise effect (window slides into the dock like "
     "on macOS), wobbly windows off, and overview on the top-left hot corner. "
     "Top panel and floating dock layout still need manual arrangement.",
     ["kwriteconfig6 --file kwinrc --group Plugins --key magiclampEnabled true",
      "kwriteconfig6 --file kwinrc --group Plugins --key squashEnabled false",
      "qdbus6 org.kde.KWin /KWin reconfigure || true",
      "echo 'Magic Lamp enabled. For the full macOS look: add a top panel with Global Menu, and set the bottom panel to floating.'"],
     False, False),
    ("backup_system", "System snapshots (Timeshift)",
     "Restore points for the whole system. If an update or setting breaks "
     "Fedora, roll back to a previous snapshot. Note: on Fedora choose RSYNC "
     "mode in the Timeshift wizard — its Btrfs mode only supports Ubuntu-style "
     "@ subvolumes, not Fedora's root/home layout. The first RSYNC snapshot "
     "copies the system files (several GB), later ones are incremental. "
     "Does not back up personal files.",
     ["sudo dnf install -y timeshift",
      "echo 'Open Timeshift, choose RSYNC mode (Btrfs mode does not support Fedora's subvolume layout), create your first snapshot, then enable scheduled snapshots.'"],
     True, False),
    ("backup_files", "Personal file backup (Pika Backup)",
     "Encrypted backup of your documents and photos to an external drive or "
     "network storage, based on Borg. Does not restore the system itself.",
     ["flatpak install -y flathub org.gnome.World.PikaBackup",
      "echo 'Open Pika Backup, choose a backup location and set a schedule.'"],
     False, False),
    ("app_vlc", "VLC media player (Flatpak)",
     "Plays practically any video or audio format.",
     ["flatpak install -y flathub org.videolan.VLC"],
     False, False),
    ("app_onlyoffice", "OnlyOffice (Flatpak)",
     "Office suite with strong Microsoft Office document compatibility.",
     ["flatpak install -y flathub org.onlyoffice.desktopeditors"],
     False, False),
    ("app_telegram", "Telegram (Flatpak)",
     "Telegram desktop messaging client.",
     ["flatpak install -y flathub org.telegram.desktop"],
     False, False),
    ("app_spotify", "Spotify (Flatpak)",
     "Spotify music streaming client.",
     ["flatpak install -y flathub com.spotify.Client"],
     False, False),
    ("app_vscode", "Visual Studio Code (Flatpak)",
     "Code editor. Note: the Flatpak build has sandbox limitations for development.",
     ["flatpak install -y flathub com.visualstudio.code"],
     False, False),
    ("app_steam", "Steam (Flatpak)",
     "Steam game client. Needs 32-bit libraries, handled by Flatpak.",
     ["flatpak install -y flathub com.valvesoftware.Steam"],
     False, False),
    ("app_gimp", "GIMP (Flatpak)",
     "Image editor.",
     ["flatpak install -y flathub org.gimp.GIMP"],
     False, False),
]

# Hungarian translations: id -> (title, description)
HU = {
 "update": ("Rendszerfrissítés elsőként", "Minden telepített csomag frissítése, mielőtt bármi mást telepítenénk."),
 "vaapi": ("Hardveres videógyorsítás (VAAPI)", "Intel/AMD VAAPI driverek, hogy a böngészős videó a GPU-t használja a CPU helyett. Laptopon üzemidőben is számít. RPM Fusion szükséges hozzá."),
 "app_steam": ("Steam (Flatpak)", "Steam játékkliens. A 32 bites könyvtárakat a Flatpak kezeli."),
 "rpmfusion": ("RPM Fusion tárolók", "Free + Nonfree tárolók — a teljes kodekekhez és sok driverhez szükségesek."),
 "codecs": ("Multimédia kodekek", "Teljes ffmpeg és GStreamer kodekcsomag videólejátszáshoz böngészőben és lejátszókban."),
 "fonts": ("Microsoft alap betűtípusok", "Arial, Times New Roman, Courier New stb. dokumentum-kompatibilitáshoz. A betűtípusok nincsenek becsomagolva: a telepítő tölti le őket a Microsoft EULA feltételei szerint."),
 "flathub": ("Flathub tároló", "A Flathub Flatpak tároló engedélyezése asztali alkalmazásokhoz."),
 "firmware": ("Firmware-frissítés ellenőrzése", "BIOS/firmware frissítések keresése fwupd (LVFS) segítségével."),
 "kde_tweaks": ("KDE kényelmi finomhangolás", "NumLock bekapcsolva bejelentkezéskor, dupla kattintás a megnyitáshoz."),
 "dnf_speed": ("Gyorsabb DNF letöltés", "Párhuzamos letöltés és leggyorsabb tükör beállítása a dnf.conf-ban."),
 "brave_origin": ("Brave Origin böngésző", "Letisztított Brave AI, Rewards, Wallet és VPN nélkül — Linuxon ingyenes. Hivatalos Brave RPM tárolóból."),
 "clock_fix": ("Óra javítás Windowsról váltás után", "Ha a Fedora Windowst váltott le (nincs dual boot), a telepítő helyi idős módban hagyhatja a hardverórát. Minden alvás után ~1 órát ugrik a rendszeridő, a chrony lassítja a kernel órajelét, a hang recsegni kezd, az animációk darabosak lesznek. Ez UTC-re állítja az RTC-t, azonnal helyre ugratja az időt és bekapcsolja az NTP-t. Dual boot esetén hagyd ki."),
 "audio": ("Jobb laptop hang (JamesDSP)", "A laptop hangszórói vékonyan szólnak Linuxon, mert hiányzik a Windowsos Dolby/Bang & Olufsen hangolás. A JamesDSP rendszer szintű basszuskiemelést, dinamikakompressziót és AutoEQ fejhallgató-korrekciót ad PipeWire alá."),
 "kde_macos": ("macOS-stílusú KDE effektek (Magic Lamp)", "Magic Lamp minimalizálási effekt (az ablak a dockba csúszik, mint macOS-en). A felső panel és lebegő dock elrendezését kézzel kell beállítani."),
 "backup_system": ("Rendszer-pillanatképek (Timeshift)", "Visszaállítási pontok az egész rendszerhez. Ha egy frissítés vagy beállítás elrontja a Fedorát, visszaállhatsz egy korábbi pillanatképre. Fontos: Fedorán az RSYNC módot válaszd a Timeshift varázslójában — a Btrfs mód csak az Ubuntu-féle @ subvolume elrendezést támogatja, a Fedora root/home elrendezését nem. Az első RSYNC pillanatkép lemásolja a rendszerfájlokat (több GB), a következők már csak a változásokat. Személyes fájlokat nem ment."),
 "backup_files": ("Személyes fájlok mentése (Pika Backup)", "Dokumentumaid és képeid titkosított mentése külső meghajtóra vagy hálózati tárhelyre, Borg alapon. A rendszert magát nem állítja vissza."),
 "app_vlc": ("VLC médialejátszó (Flatpak)", "Gyakorlatilag minden videó- és hangformátumot lejátszik."),
 "app_onlyoffice": ("OnlyOffice (Flatpak)", "Irodai csomag erős Microsoft Office dokumentum-kompatibilitással."),
 "app_telegram": ("Telegram (Flatpak)", "Telegram asztali üzenetküldő kliens."),
 "app_spotify": ("Spotify (Flatpak)", "Spotify zenei streaming kliens."),
 "app_vscode": ("Visual Studio Code (Flatpak)", "Kódszerkesztő. A Flatpak változatnak sandbox korlátai vannak fejlesztéshez."),
 "app_gimp": ("GIMP (Flatpak)", "Képszerkesztő."),
}
UI = {
 "en": dict(sub="Pick what you want, review the exact commands, then apply. Nothing runs until you confirm.",
   legend="[Recommended] = worth installing on almost every fresh Fedora.  [Optional] = only if you need it.",
   rec="Recommended", opt="Optional", cmds="Commands that will run:", all="Select all", none="Deselect all", rec_btn="Recommended only", installed="Installed",
   apply="Apply selected", nothing="(nothing selected)"),
 "hu": dict(sub="Válaszd ki, mit szeretnél, nézd át a pontos parancsokat, majd alkalmazd. Semmi nem fut megerősítés nélkül.",
   legend="[Ajánlott] = szinte minden friss Fedorára érdemes.  [Opcionális] = csak ha szükséged van rá.",
   rec="Ajánlott", opt="Opcionális", cmds="A lefutó parancsok:", all="Mind kijelölése", none="Mind kijelölés törlése", rec_btn="Csak ajánlottak", installed="Telepítve",
   apply="Kijelöltek alkalmazása", nothing="(nincs kijelölés)"),
}

CATEGORIES = [
 ("System", "Rendszer", ["update","rpmfusion","codecs","vaapi","fonts","flathub","firmware","dnf_speed","clock_fix"]),
 ("Desktop", "Asztal", ["kde_tweaks","kde_macos","audio","brave_origin"]),
 ("Backup", "Mentés", ["backup_system","backup_files"]),
 ("Apps (Flatpak)", "Alkalmazások (Flatpak)", ["app_vlc","app_onlyoffice","app_telegram","app_spotify","app_vscode","app_steam","app_gimp"]),
]
import os, shutil
def _rpm(name):
    return subprocess.run(["rpm","-q",name],capture_output=True).returncode==0
def _flatpak(app):
    return subprocess.run(["flatpak","info",app],capture_output=True).returncode==0
def detect_installed():
    d={}
    try:
        d["rpmfusion"]=_rpm("rpmfusion-free-release") and _rpm("rpmfusion-nonfree-release")
        d["codecs"]=_rpm("ffmpeg")
        d["vaapi"]=_rpm("intel-media-driver") or _rpm("mesa-va-drivers-freeworld")
        d["fonts"]=os.path.isdir("/usr/share/fonts/msttcore") or os.path.isdir("/usr/share/fonts/truetype/msttcorefonts")
        d["flathub"]="flathub" in subprocess.run(["flatpak","remotes"],capture_output=True,text=True).stdout
        d["brave_origin"]=_rpm("brave-origin")
        try:
            conf=open("/etc/dnf/dnf.conf").read()
            d["dnf_speed"]="max_parallel_downloads" in conf and "fastestmirror" in conf
        except Exception:
            pass
        try:
            out=subprocess.run(["timedatectl","show","-p","LocalRTC","--value"],capture_output=True,text=True).stdout.strip()
            d["clock_fix"]=False  # UTC is correct state; task stays optional
        except Exception:
            pass
        d["firmware"]=False  # check should run even if fwupd present
        try:
            kw=open(os.path.expanduser("~/.config/kwinrc")).read()
            d["kde_macos"]="magiclampEnabled=true" in kw
        except Exception:
            pass
        d["backup_system"]=_rpm("timeshift")
        d["backup_files"]=_flatpak("org.gnome.World.PikaBackup")
        d["audio"]=_flatpak("me.timschneeberger.jdsp4linux")
        for tid,app in [("app_vlc","org.videolan.VLC"),("app_onlyoffice","org.onlyoffice.desktopeditors"),
          ("app_telegram","org.telegram.desktop"),("app_spotify","com.spotify.Client"),
          ("app_vscode","com.visualstudio.code"),("app_steam","com.valvesoftware.Steam"),
          ("app_gimp","org.gimp.GIMP")]:
            d[tid]=_flatpak(app)
    except Exception:
        pass
    return d

STYLESHEET = """
QMainWindow, QWidget { background: #1b1e24; color: #e8eaed; font-size: 14px; }
QCheckBox { spacing: 10px; padding: 4px; }
QCheckBox::indicator { width: 18px; height: 18px; }
QPushButton { background: #2a2f38; border: 1px solid #3a404c; border-radius: 8px; padding: 10px 18px; }
QPushButton:hover { background: #343b47; }
QPushButton#apply { background: #1a73e8; border: none; font-weight: bold; }
QTextEdit { background: #14171c; border: 1px solid #2a2f38; border-radius: 8px; font-family: monospace; font-size: 12px; }
QLabel#title { font-size: 22px; font-weight: bold; }
QLabel#desc { color: #9aa3b2; }
"""


class SetupWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Fedora Post-Install Setup")
        self.resize(820, 760)
        self.checks = {}

        root = QWidget()
        lay = QVBoxLayout(root)
        title = QLabel("Fedora Post-Install Setup")
        title.setObjectName("title")
        lay.addWidget(title)
        self.lang = "en"
        self.sub = sub = QLabel()
        sub.setObjectName("desc")
        sub.setWordWrap(True)
        lay.addWidget(sub)
        self.legend = legend = QLabel()
        legend.setObjectName("desc")
        legend.setWordWrap(True)
        lay.addWidget(legend)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        ilay = QVBoxLayout(inner)
        self.desc_labels = {}
        self.installed = detect_installed()
        self.cat_labels = []
        task_map = {t[0]: t for t in TASKS}
        for cat_en, cat_hu, ids in CATEGORIES:
            h = QLabel(cat_en)
            h.setObjectName("title"); h.setStyleSheet("font-size:16px; margin-top:10px;")
            self.cat_labels.append((h, cat_en, cat_hu))
            ilay.addWidget(h)
            for tid in ids:
                _id, name, desc, _cmds, _root, default = task_map[tid]
                cb = QCheckBox(name)
                cb.setChecked(default and not self.installed.get(tid))
                cb.stateChanged.connect(self.refresh_preview)
                self.checks[tid] = cb
                ilay.addWidget(cb)
                d = QLabel(desc)
                d.setObjectName("desc"); d.setWordWrap(True)
                d.setContentsMargins(28, 0, 0, 8)
                self.desc_labels[tid] = d
                ilay.addWidget(d)
        ilay.addStretch()
        scroll.setWidget(inner)
        lay.addWidget(scroll, 1)

        self.cmds_label = QLabel()
        lay.addWidget(self.cmds_label)
        self.preview = QTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setFixedHeight(150)
        lay.addWidget(self.preview)

        row = QHBoxLayout()
        self.btn_all = btn_all = QPushButton()
        btn_all.clicked.connect(lambda: self.set_all(True))
        self.btn_none = btn_none = QPushButton()
        btn_none.clicked.connect(lambda: self.set_all(False))
        self.btn_apply = btn_apply = QPushButton()
        btn_apply.setObjectName("apply")
        btn_apply.clicked.connect(self.apply)
        self.lang_box = QComboBox()
        self.lang_box.addItems(["English", "Magyar"])
        self.lang_box.currentIndexChanged.connect(
            lambda i: self.set_lang("hu" if i == 1 else "en"))
        row.addWidget(self.lang_box)
        row.addWidget(btn_all)
        row.addWidget(btn_none)
        self.btn_rec = QPushButton()
        self.btn_rec.clicked.connect(self.select_recommended)
        row.addWidget(self.btn_rec)
        row.addStretch()
        row.addWidget(btn_apply)
        lay.addLayout(row)
        self.setCentralWidget(root)
        self.set_lang("en")

    def set_lang(self, lang):
        self.lang = lang
        ui = UI[lang]
        self.sub.setText(ui["sub"]); self.legend.setText(ui["legend"])
        self.cmds_label.setText(ui["cmds"]); self.btn_all.setText(ui["all"])
        self.btn_none.setText(ui["none"]); self.btn_apply.setText(ui["apply"]); self.btn_rec.setText(ui["rec_btn"])
        for tid, name, desc, _c, _r, default in TASKS:
            if lang == "hu" and tid in HU:
                name, desc = HU[tid]
            badge = ui["rec"] if default else ui["opt"]
            if self.installed.get(tid):
                badge += f" · {ui['installed']}"
            self.checks[tid].setText(f"{name}  [{badge}]")
            self.desc_labels[tid].setText(desc)
        for h, en, hu in self.cat_labels:
            h.setText(hu if lang == "hu" else en)
        self.refresh_preview()

    def select_recommended(self):
        for tid, _n, _d, _c, _r, default in TASKS:
            self.checks[tid].setChecked(default and not self.installed.get(tid))

    def set_all(self, value):
        for cb in self.checks.values():
            cb.setChecked(value)

    def selected_commands(self):
        flatpak_tasks = {"audio","backup_files","app_vlc","app_onlyoffice","app_telegram",
                         "app_spotify","app_vscode","app_steam","app_gimp"}
        need_flathub = any(self.checks[t].isChecked() for t in flatpak_tasks)
        cmds = []
        for tid, _name, _desc, commands, _root, _d in TASKS:
            if self.checks[tid].isChecked() or (tid == "flathub" and need_flathub
                                                and not self.installed.get("flathub")):
                cmds.extend(commands)
        return cmds

    def refresh_preview(self):
        cmds = self.selected_commands()
        self.preview.setPlainText("\n".join(cmds) if cmds else UI[self.lang]["nothing"])

    def apply(self):
        cmds = self.selected_commands()
        if not cmds:
            QMessageBox.information(self, "Nothing selected", "Select at least one task first.")
            return
        reply = QMessageBox.question(
            self, "Run these commands?",
            f"{len(cmds)} command(s) will run in a terminal. "
            "You may be asked for your password.\n\nContinue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        wrapped = []
        for c in cmds:
            wrapped.append("echo " + shlex.quote(">>> " + c))
            wrapped.append(c + " || echo " + shlex.quote("!!! FAILED (continuing): " + c))
        script = "\n".join(wrapped) + "\necho\necho '=== Done. Review any FAILED lines above. You can close this window. ==='\n"
        # Run visibly in a terminal so the user sees progress and password prompts.
        fd, path = tempfile.mkstemp(prefix="fedora-setup-", suffix=".sh")
        with os.fdopen(fd, "w") as fh:
            fh.write("#!/bin/bash\n" + script)
        os.chmod(path, 0o700)
        for term, args in [("konsole", ["--hold", "-e"]), ("gnome-terminal", ["--wait", "--"]),
                           ("xterm", ["-hold", "-e"])]:
            if shutil.which(term):
                subprocess.Popen([term] + args + ["bash", path])
                break
        else:
            QMessageBox.warning(self, "No terminal found",
                                "Install konsole or gnome-terminal to run the tasks.")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)
    win = SetupWindow()
    win.show()
    sys.exit(app.exec())
