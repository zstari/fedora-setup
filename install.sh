#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if ! python3 -c "import PyQt6" 2>/dev/null; then
  echo "PyQt6 is missing. Installing it may also update some system packages."
  echo "This is NOT a full system update; only PyQt6 and its dependencies."
  read -r -p "Continue? [y/N] " ans
  [ "$ans" = "y" ] || [ "$ans" = "Y" ] || { echo "Cancelled."; exit 1; }
  sudo dnf install -y python3-pyqt6
fi
mkdir -p ~/.local/bin ~/.local/share/applications ~/.local/share/fedora-setup
cp presets/LaptopSpeakers.conf ~/.local/share/fedora-setup/
cp fedora-setup.py ~/.local/bin/
chmod +x ~/.local/bin/fedora-setup.py
printf "[Desktop Entry]\nName=Fedora Post-Install Setup\nExec=%s/.local/bin/fedora-setup.py\nIcon=preferences-system\nTerminal=false\nType=Application\nCategories=System;Settings;\n" "$HOME" > ~/.local/share/applications/fedora-setup.desktop
echo "Installed. Launch: fedora-setup.py"
