#!/usr/bin/env bash
# Läuft einmal beim Bau des Images (nicht auf dem Rechner des Nutzers).
set -euo pipefail

echo "==> Pakete installieren"
# Windows-Kompatibilität, VM-Fallback, Hilfsprogramme
dnf5 install -y \
    wine \
    winetricks \
    cabextract \
    freerdp \
    qemu-kvm \
    libvirt \
    virt-manager \
    virt-install \
    python3 \
    kdialog \
    libnotify \
    efibootmgr \
    cpio

# Windows-Gewohnheiten: Schriften, Drucker/Scanner, Netzlaufwerke, Jugendschutz, Fenster (Qt)
dnf5 install -y --skip-unavailable \
    google-carlito-fonts \
    google-crosextra-caladea-fonts \
    liberation-fonts \
    cups \
    hplip \
    gutenprint-cups \
    foomatic-db-ppds \
    sane-backends-drivers-scanners \
    sane-airscan \
    ipp-usb \
    print-manager \
    skanpage \
    cifs-utils \
    ntfs-3g \
    malcontent-control \
    python3-pyqt6

# Windows-VM per Klick (UEFI, TPM 2.0 für Windows 11, Antwortdatei-ISO), Smartphone-Link, OneDrive,
# Vorgängerversionen (Snapshots), Firmen-Domäne (Active Directory)
dnf5 install -y --skip-unavailable \
    edk2-ovmf \
    swtpm \
    swtpm-tools \
    xorriso \
    kde-connect \
    onedrive \
    snapper \
    realmd \
    sssd \
    sssd-ad \
    adcli \
    oddjob \
    oddjob-mkhomedir \
    samba-common-tools \
    krb5-workstation

# Entwickler-Grundlagen (Kommandozeile, kein Startmenü-Eintrag):
# .NET SDK 10 (LTS), git, NSIS (makensis, erstellt Windows-Setup.exe direkt unter Linux)
dnf5 install -y --skip-unavailable \
    dotnet-sdk-10.0 \
    git \
    mingw32-nsis

# umu-launcher = Proton außerhalb von Steam (für Spiele aus GOG, Epic usw.)
# In manchen Basis-Images schon enthalten; fehlt es im Repo, wird es übersprungen.
dnf5 install -y --skip-unavailable umu-launcher || true

echo "==> Apache OpenOffice (deutsch) installieren"
# OpenOffice gibt es nicht auf Flathub; Apache liefert RPM-Pakete.
OOO_VERSION="4.1.17"
OOO_LANG="de"
OOO_TAR="Apache_OpenOffice_${OOO_VERSION}_Linux_x86-64_install-rpm_${OOO_LANG}.tar.gz"
OOO_URL="https://sourceforge.net/projects/openofficeorg.mirror/files/${OOO_VERSION}/binaries/${OOO_LANG}/${OOO_TAR}/download"
ooo_tmp=$(mktemp -d)
curl -fL --retry 3 -o "$ooo_tmp/$OOO_TAR" "$OOO_URL"
tar -xzf "$ooo_tmp/$OOO_TAR" -C "$ooo_tmp"
ooo_rpms=$(find "$ooo_tmp" -maxdepth 2 -type d -name RPMS | head -n1)
[ -n "$ooo_rpms" ] || { echo "OpenOffice-Archiv hat unerwarteten Aufbau" >&2; exit 1; }
# Die Apache-RPMs tragen nur alte Prüfsummen (MD5/SHA1), die das aktuelle Fedora-rpm ablehnt
# („does not verify: no digest“), und das Menüpaket verlangt „redhat-release“. Darum werden die
# Pakete nur entpackt – OpenOffice ist ohnehin in sich geschlossen (eigene Bibliotheken unter /opt).
ooo_root="$ooo_tmp/root"
mkdir -p "$ooo_root"
for rpmdatei in "$ooo_rpms"/*.rpm "$ooo_rpms"/desktop-integration/*redhat-menus*.rpm; do
    (cd "$ooo_root" && rpm2cpio "$rpmdatei" | cpio -idm --quiet)
done
ooo_dir=$(find "$ooo_root/opt" -maxdepth 1 -type d -name 'openoffice4*' | head -n1)
[ -n "$ooo_dir" ] || { echo "OpenOffice-Installationsverzeichnis nicht gefunden" >&2; exit 1; }
mv "$ooo_dir" /usr/lib/openoffice4   # dauerhaft im Systemteil; /opt-Link per tmpfiles.d
rm -rf "$ooo_root/opt"
# Menüeinträge, Symbole, Dateitypen, Startbefehl: Verweise von /opt/openoffice4 auf /usr/lib umbiegen
while IFS= read -r -d '' link; do
    ziel=$(readlink "$link")
    case "$ziel" in
        /opt/openoffice4*) ln -sfn "/usr/lib/openoffice4${ziel#/opt/openoffice4}" "$link" ;;
    esac
done < <(find "$ooo_root" -type l -print0)
cp -a "$ooo_root/usr/." /usr/
# Menüeinträge als echte Dateien (nicht als Verweis), damit Umbenennen und Standardprogramme greifen
for d in /usr/share/applications/openoffice4*.desktop; do
    [ -L "$d" ] && cp --remove-destination "$(readlink -f "$d")" "$d"
done
ls /usr/share/applications/openoffice4*.desktop >/dev/null 2>&1 \
    || { echo "OpenOffice-Menüeinträge fehlen" >&2; exit 1; }
rm -rf "$ooo_tmp"

echo "==> Standardprogramme festlegen (Firefox, Thunderbird, OpenOffice, FileZilla)"
mapfile -t ooo_desktops < <(find /usr/share/applications -maxdepth 1 -name 'openoffice4*.desktop' ! -name '*startcenter*' ! -name '*printeradmin*')
desktop_args=()
for d in "${ooo_desktops[@]}"; do desktop_args+=(--desktop "$d"); done
python3 /ctx/merge-mimeapps.py /etc/xdg/mimeapps.list \
    /usr/share/fenstra/mimeapps-defaults.list "${desktop_args[@]}"

echo "==> OpenOffice Writer in der Taskleiste anheften"
LAYOUT=/usr/share/plasma/look-and-feel/org.fenstra.klassik/contents/layouts/org.kde.plasma.desktop-layout.js
writer=$(find /usr/share/applications -maxdepth 1 -name 'openoffice4*writer*.desktop' -printf '%f\n' | head -n1)
sed -i "s/@OOO_WRITER@/${writer:-@OOO_WRITER@}/" "$LAYOUT"

echo "==> Windows-ähnliche Bedienung einrichten"
bash /ctx/desktop.sh

echo "==> Konkurrierende binfmt-Regeln für .exe entfernen"
# Unsere eigene Regel (fenstra-exe.conf) übernimmt .exe-Dateien.
for f in /usr/lib/binfmt.d/wine.conf /usr/lib/binfmt.d/wine-*.conf; do
    [ -e "$f" ] && rm -f "$f"
done

echo "==> Rechte setzen"
chmod 0755 /usr/bin/fenstra-* /usr/libexec/fenstra/*

echo "==> Name im Startmenü beim Einschalten: Fenstra"
# Nur der Anzeigename; ID/VARIANT bleiben, damit Bazzite-Werkzeuge weiter funktionieren
sed -i 's/^PRETTY_NAME=.*/PRETTY_NAME="Fenstra"/' /usr/lib/os-release

# --- Signierte Updates: nur mit build_files/cosign.pub (öffentlicher Schlüssel, siehe README)
python3 /ctx/signatur.py /ctx/cosign.pub "${IMAGE_REPO:-}"

echo "==> Startbildschirm (Plymouth) mit Fenstra-Logo"
THEME_DIR=/usr/share/plymouth/themes/fenstra
if [ -d /usr/share/plymouth/themes/spinner ]; then
    # Animationsbilder (Ladekreis, Eingabefelder) vom Standard-Theme übernehmen
    find /usr/share/plymouth/themes/spinner -maxdepth 1 -name '*.png' ! -name 'watermark.png' \
        -exec cp -n {} "$THEME_DIR/" \;
fi
if command -v plymouth-set-default-theme >/dev/null; then
    plymouth-set-default-theme fenstra
    # Das Theme steckt in der Initramfs – neu erzeugen (wie in den Universal-Blue-Vorlagen)
    KVER=$(find /usr/lib/modules -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort -V | tail -n1)
    if [ -n "$KVER" ] && command -v dracut >/dev/null; then
        export DRACUT_NO_XATTR=1
        # /root ist ein Verweis nach /var/roothome, das im Bau-Container fehlt – sonst bricht dracut ab
        roothome_neu=""
        if [ -L /root ] && [ ! -e /root ]; then
            roothome_neu=$(readlink -f /root); mkdir -p "$roothome_neu"
        fi
        dracut --no-hostonly --kver "$KVER" --reproducible --add ostree -f "/usr/lib/modules/$KVER/initramfs.img" \
            || echo "Warnung: Initramfs konnte nicht neu erzeugt werden – Startbildschirm bleibt beim Standard" >&2
        if [ -n "$roothome_neu" ]; then rm -rf "$roothome_neu"; fi
    fi
fi

echo "==> Dienste aktivieren"
systemctl enable fenstra-flatpaks.service
systemctl enable fenstra-dualboot.service
systemctl enable fenstra-schriften.service
systemctl enable fenstra-vorgaenger.service      # Vorgängerversionen (stündliche Snapshots von /home)
# Smartphone-Link (KDE Connect) braucht offene Ports im Heimnetz
firewall-offline-cmd --add-service=kdeconnect >/dev/null 2>&1 \
    || echo "Hinweis: Firewall-Regel für Smartphone-Link nicht gesetzt" >&2
# „Dieser PC“ für alle Benutzer bei neuen Laufwerken aktualisieren
systemctl --global enable fenstra-dieser-pc.path
# Automatische Updates: nur falls die Basis keinen eigenen Update-Dienst mitbringt
if [ ! -e /usr/lib/systemd/system/uupd.timer ] && [ -e /usr/lib/systemd/system/bootc-fetch-apply-updates.timer ]; then
    mkdir -p /usr/lib/systemd/system/bootc-fetch-apply-updates.service.d
    # nur herunterladen und bereitlegen – kein automatischer Neustart
    printf '[Service]\nExecStart=\nExecStart=/usr/bin/bootc upgrade --quiet\n' \
        > /usr/lib/systemd/system/bootc-fetch-apply-updates.service.d/fenstra.conf
    systemctl enable bootc-fetch-apply-updates.timer
fi
# Virtualisierung (modulare libvirt-Dienste in Fedora)
systemctl enable virtqemud.socket || systemctl enable libvirtd.socket || true

echo "==> MIME-Datenbank und Desktop-Einträge aktualisieren"
update-desktop-database /usr/share/applications || true
update-mime-database /usr/share/mime >/dev/null 2>&1 || true

echo "==> Fertig"
