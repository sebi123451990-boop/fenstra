#!/usr/bin/env bash
# Wird beim Bau des Live-ISOs (Titanoboa, hook-post-rootfs) im Live-System ausgeführt.
# Macht aus dem Fenstra-Image eine Live-Sitzung mit interaktivem Installationsprogramm.
set -euo pipefail

echo "==> Installationsprogramm (Anaconda mit neuer Oberfläche)"
dnf5 install -y --skip-unavailable anaconda-live anaconda-webui || true

echo "==> Eigenes Startsymbol statt des Original-Installers"
mkdir -p /usr/share/fenstra
orig=$(grep -lE '^Exec=.*(liveinst|anaconda|webui-desktop|readymade)' /usr/share/applications/*.desktop 2>/dev/null | head -n1 || true)
if [ -n "$orig" ]; then
    sed -n 's/^Exec=//p' "$orig" | head -n1 > /usr/share/fenstra/installer-exec
    # Original ausblenden (Eintrag direkt in [Desktop Entry] einfügen)
    sed -i '/^\[Desktop Entry\]/a NoDisplay=true' "$orig"
    echo "Original-Installer: $(cat /usr/share/fenstra/installer-exec)"
fi

cat > /usr/share/applications/fenstra-installieren.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=Fenstra installieren
Name[en]=Install Fenstra
Comment=Fenstra auf diesem Computer installieren – auf Wunsch neben Windows
Exec=/usr/bin/fenstra-installieren
Icon=fenstra-start
Terminal=false
Categories=System;
EOF

# Beim Start der Live-Sitzung automatisch öffnen
cat > /etc/xdg/autostart/fenstra-installieren.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=Fenstra installieren
Exec=/usr/bin/fenstra-installieren
OnlyShowIn=KDE;
X-KDE-autostart-phase=2
EOF

echo "==> Funktionen, die nur ins installierte System gehören, im Live-System abschalten"
rm -f /etc/xdg/autostart/fenstra-first-login.desktop
systemctl disable fenstra-dualboot.service fenstra-flatpaks.service 2>/dev/null || true

echo "==> Deutsch als Sprache und Tastatur der Live-Sitzung"
echo 'LANG=de_DE.UTF-8' > /etc/locale.conf
echo 'KEYMAP=de-nodeadkeys' > /etc/vconsole.conf
mkdir -p /etc/X11/xorg.conf.d
cat > /etc/X11/xorg.conf.d/00-keyboard.conf <<'EOF'
Section "InputClass"
    Identifier "system-keyboard"
    MatchIsKeyboard "on"
    Option "XkbLayout" "de"
    Option "XkbVariant" "nodeadkeys"
EndSection
EOF

echo "==> Fertig"
