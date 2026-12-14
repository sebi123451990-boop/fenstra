#!/usr/bin/env bash
# shellcheck disable=SC1111  # deutsche Anführungszeichen sind gewollt
# Macht aus dem Fenstra-Image ein bootfähiges Live-System mit Installationsprogramm.
# Vorbild: titanoboa/examples/bazzite (ublue-os). Läuft nur im Live-Layer, nie im installierten System.
set -euo pipefail
: "${IMAGE_REF:?IMAGE_REF fehlt (Adresse des zu installierenden Images)}"
: "${IMAGE_REF_NVIDIA:?IMAGE_REF_NVIDIA fehlt (Image mit NVIDIA-Treiber)}"

mkdir -p "$(realpath /root)"          # /root zeigt auf /var/roothome, das im Container fehlt
dnf5 versionlock clear >/dev/null 2>&1 || true

echo "==> Live-Pakete und Installationsprogramm"
dnf5 install -y dracut-live livesys-scripts anaconda-live \
    libblockdev-btrfs libblockdev-lvm libblockdev-dm \
    grub2-efi-x64-cdboot xorriso isomd5sum
dnf5 install -y --skip-unavailable mokutil
# Start auch im alten BIOS-Modus (ältere PCs, VirtualBox ohne EFI): GRUB-Module unter /usr/lib/grub/i386-pc
dnf5 install -y grub2-pc-modules
# Spart Platz auf dem Stick (im installierten Fenstra bleiben sie natürlich)
dnf5 remove -y steam lutris >/dev/null 2>&1 || true

echo "==> Initramfs mit Live-Start (dmsquash-live)"
kernel=$(find /usr/lib/modules -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort -V | tail -n1)
DRACUT_NO_XATTR=1 dracut -v --force --zstd --reproducible --no-hostonly \
    --add "dmsquash-live dmsquash-live-autooverlay" \
    "/usr/lib/modules/${kernel}/initramfs.img" "${kernel}"

echo "==> Live-Sitzung (KDE, automatische Anmeldung)"
sed -i "s/^livesys_session=.*/livesys_session=kde/" /etc/sysconfig/livesys
systemctl enable livesys.service livesys-late.service

echo "==> EFI-Startdateien für das ISO"
mkdir -p /boot/efi
cp -av /usr/lib/efi/*/*/EFI /boot/efi/
cp -v /boot/efi/EFI/fedora/grubx64.efi /boot/efi/EFI/BOOT/fbx64.efi

echo "==> Größeres /var/tmp im Arbeitsspeicher"
cat > /etc/systemd/system/var-tmp.mount <<'UNIT'
[Unit]
Description=Larger tmpfs for /var/tmp on live system

[Mount]
What=tmpfs
Where=/var/tmp
Type=tmpfs
Options=size=50%%,nr_inodes=1m,x-systemd.graceful-option=usrquota

[Install]
WantedBy=local-fs.target
UNIT
systemctl enable var-tmp.mount

echo "==> ISO-Beschreibung (Bezeichnung, Startmenü)"
install -Dm0644 /src/iso.yaml /usr/lib/bootc-image-builder/iso.yaml

echo "==> Installationsprogramm: Profil und zu installierendes Image ($IMAGE_REF)"
install -Dm0644 /src/anaconda-profil.conf /etc/anaconda/profile.d/fenstra.conf
mkdir -p /etc/anaconda/conf.d
printf '[Payload]\nflatpak_remote = flathub https://dl.flathub.org/repo/\n' > /etc/anaconda/conf.d/fenstra.conf
cat >> /usr/share/anaconda/interactive-defaults.ks <<KS

# --- Fenstra: ein ISO für alle Rechner. Die passende Variante wird beim Installieren
# --- erkannt (NVIDIA-Grafik → Image mit NVIDIA-Treiber) und aus dem Internet geladen.
%pre --log=/tmp/fenstra-grafik.log
if [ "\$(/usr/libexec/fenstra/grafik-erkennen)" = nvidia ]; then
    bild=${IMAGE_REF_NVIDIA}
else
    bild=${IMAGE_REF}
fi
echo "Fenstra-Variante: \$bild"
echo "ostreecontainer --url=\$bild --transport=registry --no-signature-verification" > /tmp/fenstra-image.ks
%end
%include /tmp/fenstra-image.ks

%post --nochroot --log=/tmp/fenstra-secureboot.log
# Secure Boot: Schlüssel des Fenstra/Bazzite-Kernels zur Aufnahme vormerken (Bestätigung beim nächsten Start)
KEY=/etc/pki/akmods/certs/akmods-ublue.der
if [ -d /sys/firmware/efi ] && [ -f "\$KEY" ] && command -v mokutil >/dev/null; then
    if mokutil --sb-state 2>/dev/null | grep -qi enabled; then
        mokutil --timeout -1 || true
        printf 'universalblue\nuniversalblue\n' | mokutil --import "\$KEY" || true
    fi
fi
%end
KS

echo "==> Eigenes Startsymbol „Fenstra installieren“ statt des Original-Installers"
mkdir -p /usr/share/fenstra
orig=$(grep -lE '^Exec=.*(liveinst|anaconda)' /usr/share/applications/*.desktop 2>/dev/null | head -n1 || true)
if [ -n "$orig" ]; then
    sed -n 's/^Exec=//p' "$orig" | head -n1 > /usr/share/fenstra/installer-exec
    sed -i '/^\[Desktop Entry\]/a NoDisplay=true' "$orig"
fi
cat > /usr/share/applications/fenstra-installieren.desktop <<'DESK'
[Desktop Entry]
Type=Application
Name=Fenstra installieren
Name[en]=Install Fenstra
Comment=Fenstra auf diesem Computer installieren – auf Wunsch neben Windows
Exec=/usr/bin/fenstra-installieren
Icon=fenstra-start
Terminal=false
Categories=System;
DESK
mkdir -p /etc/skel/Desktop
install -m0755 /usr/share/applications/fenstra-installieren.desktop /etc/skel/Desktop/
cat > /etc/xdg/autostart/fenstra-installieren.desktop <<'DESK'
[Desktop Entry]
Type=Application
Name=Fenstra installieren
Exec=/usr/bin/fenstra-installieren --auto
OnlyShowIn=KDE;
X-KDE-autostart-phase=2
DESK

echo "==> Was nur ins installierte System gehört, im Live-System abschalten"
rm -f /etc/xdg/autostart/fenstra-first-login.desktop
for dienst in fenstra-dualboot.service fenstra-flatpaks.service fenstra-schriften.service fenstra-vorgaenger.service \
              uupd.timer rpm-ostreed-automatic.timer rpm-ostree-countme.timer bootloader-update.service \
              bazzite-hardware-setup.service ublue-system-setup.service check-sb-key.service \
              ublue-guest-user.service tailscaled.service flatpak-add-fedora-repos.service; do
    systemctl disable "$dienst" >/dev/null 2>&1 || true
done
for dienst in ublue-flatpak-manager.service ublue-user-setup.service podman-auto-update.timer; do
    systemctl --global disable "$dienst" >/dev/null 2>&1 || true
done
mkdir -p /etc/skel/.config
printf '[Wallet]\nEnabled=false\n' > /etc/skel/.config/kwalletrc

# Installationsprogramm (GTK) mit OpenGL zeichnen lassen – vermeidet schwarze Fenster
# mit dem einfachen NVIDIA-Treiber (Nouveau) der Live-Sitzung, schadet anderen Karten nicht
mkdir -p /etc/environment.d
echo 'GSK_RENDERER=gl' > /etc/environment.d/90-fenstra-live-grafik.conf

echo "==> Deutsch als Sprache und Tastatur der Live-Sitzung"
echo 'LANG=de_DE.UTF-8' > /etc/locale.conf
echo 'KEYMAP=de-nodeadkeys' > /etc/vconsole.conf
mkdir -p /etc/X11/xorg.conf.d
cat > /etc/X11/xorg.conf.d/00-keyboard.conf <<'XKB'
Section "InputClass"
    Identifier "system-keyboard"
    MatchIsKeyboard "on"
    Option "XkbLayout" "de"
    Option "XkbVariant" "nodeadkeys"
EndSection
XKB

echo "==> Live-Schicht fertig"
