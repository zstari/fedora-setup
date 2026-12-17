#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python3 -c "import PyQt6" 2>/dev/null || sudo dnf install -y python3-pyqt6
mkdir -p ~/.local/bin ~/.local/share/applications ~/.local/share/fedora-setup
cp presets/LaptopSpeakers.conf ~/.local/share/fedora-setup/
cp fedora-setup.py ~/.local/bin/
chmod +x ~/.local/bin/fedora-setup.py
printf "[Desktop Entry]\nName=Fedora Post-Install Setup\nExec=%s/.local/bin/fedora-setup.py\nIcon=preferences-system\nTerminal=false\nType=Application\nCategories=System;Settings;\n" "$HOME" > ~/.local/share/applications/fedora-setup.desktop
echo "Installed. Launch: fedora-setup.py"
