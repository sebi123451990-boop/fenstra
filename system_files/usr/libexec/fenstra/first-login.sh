#!/usr/bin/env bash
# Läuft bei jeder Anmeldung (Autostart). Einiges bei jeder Anmeldung,
# anderes nur beim allerersten Mal (Desktop-Symbole, Orte, Erste Schritte).
set -uo pipefail

LIBEXEC=/usr/libexec/fenstra
STAMP="${XDG_CONFIG_HOME:-$HOME/.config}/fenstra/first-login-done"
erstes_mal=0
[[ -f "$STAMP" ]] || erstes_mal=1

# ---------------------------------------------------------------- jedes Mal
# Deutsche Windows-Namen für Flatpak-Programme (Remoteunterstützung, Rechner …)
python3 "$LIBEXEC/flatpak-namen.py" >/dev/null 2>&1 || true
# Leistung: auf schwacher Hardware Effekte und Dateiindex abschalten (nur bei geänderter Stufe)
/usr/bin/fenstra-leistung --anmeldung >/dev/null 2>&1 || true
# Hintergrundprogramme nur bei Bedarf (Smartphone-Link nur mit gekoppeltem Telefon, Steam nur mit Gaming)
python3 "$LIBEXEC/bei-bedarf.py" >/dev/null 2>&1 || true
# „Dieser PC“ auf den aktuellen Stand bringen
/usr/bin/fenstra-dieser-pc --aktualisieren >/dev/null 2>&1 || true
# Hinweis, falls ein Update beim nächsten Neustart installiert wird
(sleep 60; /usr/bin/fenstra-update --benachrichtigen) >/dev/null 2>&1 &
disown

# Willkommensfenster: Zusatzpakete wählen – erscheint bei Administratoren,
# bis einmal eine Auswahl getroffen wurde (auch „keine“ zählt als Auswahl).
# Beim allerersten Anmelden folgt danach die Tour „Erste Schritte“.
zusatz=0
if [[ ! -f /var/lib/fenstra/auswahl ]] && id -nG | tr ' ' '\n' | grep -qx wheel; then
    zusatz=1
fi
if [[ $zusatz -eq 1 || $erstes_mal -eq 1 ]]; then
    (
        sleep 8
        [[ $zusatz -eq 1 ]] && /usr/bin/fenstra-zusatzpakete --erststart
        [[ $erstes_mal -eq 1 ]] && /usr/bin/fenstra-erste-schritte
    ) >/dev/null 2>&1 &
    disown
fi

[[ $erstes_mal -eq 1 ]] || exit 0

# ---------------------------------------------------------------- nur beim ersten Mal
xdg-user-dirs-update >/dev/null 2>&1 || true
DESKTOP_DIR=$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")
mkdir -p "$DESKTOP_DIR" "${XDG_DATA_HOME:-$HOME/.local/share}/fenstra/prefixes"

make_icon() {
    local file="$DESKTOP_DIR/$1"
    shift
    printf '%s\n' "[Desktop Entry]" "$@" > "$file"
    chmod +x "$file"    # ausführbar = vertrauenswürdig, kein Warnhinweis bei Doppelklick
}

make_icon "dieser-pc.desktop" \
    "Type=Application" "Name=Dieser PC" "Icon=computer" "Exec=/usr/bin/fenstra-dieser-pc"
make_icon "eigene-dateien.desktop" \
    "Type=Link" "Name=Eigene Dateien" "Icon=user-home" "URL=file://$HOME"
make_icon "papierkorb.desktop" \
    "Type=Link" "Name=Papierkorb" "Icon=user-trash" "URL=trash:/"
make_icon "systemsteuerung.desktop" \
    "Type=Application" "Name=Systemsteuerung" "Icon=preferences-system" "Exec=/usr/bin/fenstra-systemsteuerung"
make_icon "windows-programme.desktop" \
    "Type=Application" "Name=Windows-Programme" "Icon=wine" "Exec=/usr/bin/fenstra-programme"

# „Dieser PC“ als ersten Eintrag in die Orte-Leiste des Explorers
python3 "$LIBEXEC/orte.py" >/dev/null 2>&1 || true

mkdir -p "$(dirname "$STAMP")"
touch "$STAMP"
