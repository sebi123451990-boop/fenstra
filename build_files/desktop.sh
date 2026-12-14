#!/usr/bin/env bash
# Windows-ähnliche Bedienung als Systemvorgabe für alle Benutzer.
# Wird von build.sh beim Bau des Images aufgerufen.
# Alle Werte landen in /etc/xdg und gelten für neue Benutzerkonten;
# jeder Benutzer kann sie später selbst ändern.
set -euo pipefail

KW=kwriteconfig6
command -v "$KW" >/dev/null || { echo "kwriteconfig6 fehlt" >&2; exit 1; }
T=$'\t'   # Trenner für mehrere Tastenkürzel

xdg() { local file=$1; shift; "$KW" --file "/etc/xdg/$file" "$@"; }

WALL="/usr/share/wallpapers/FenstraKlassik/contents/images/2560x1440.png"

echo "--> Erscheinungsbild"
xdg kdeglobals --group KDE --key LookAndFeelPackage org.fenstra.klassik
xdg kdeglobals --group KDE --key widgetStyle Breeze
xdg kdeglobals --group KDE --key SingleClick false          # Doppelklick öffnet (wie Windows)
xdg kdeglobals --group General --key ColorScheme FenstraKlassik
xdg kdeglobals --group Icons --key Theme breeze
xdg plasmarc --group Theme --key name breeze-dark            # dunkle, transparente Taskleiste
xdg ksplashrc --group KSplash --key Theme org.fenstra.klassik      # Anmelde-Übergang mit Logo
xdg ksplashrc --group KSplash --key Engine KSplashQML
xdg kwinrc --group org.kde.kdecoration2 --key library org.kde.breeze
xdg kwinrc --group org.kde.kdecoration2 --key theme Breeze
xdg kwinrc --group org.kde.kdecoration2 --key ButtonsOnLeft M        # Programmsymbol links
xdg kwinrc --group org.kde.kdecoration2 --key ButtonsOnRight IAX     # _ □ X rechts
xdg kwinrc --group TabBox --key LayoutName thumbnail_grid           # Alt+Tab mit Vorschaubildern
xdg kwinrc --group Plugins --key blurEnabled true                    # Glas-Effekt
xdg kwinrc --group Plugins --key minimizeallEnabled true             # Win+M
xdg kscreenlockerrc --group Greeter --group Wallpaper --group org.kde.image --group General --key Image "file://$WALL"

echo "--> Systemklänge"
xdg kdeglobals --group Sounds --key Theme fenstra
xdg kdeglobals --group Sounds --key Enable true
# Anmeldeklang einschalten (Ereignis „startkde“ der Plasma-Sitzung)
xdg plasma_workspace.notifyrc --group "Event/startkde" --key Action Sound
xdg plasma_workspace.notifyrc --group "Event/startkde" --key Sound desktop-login

echo "--> Verhalten wie Windows"
xdg kcminputrc --group Keyboard --key NumLock 0               # NumLock beim Start an
xdg kiorc --group Confirmations --key ConfirmTrash true       # „In den Papierkorb verschieben?“
xdg kiorc --group Confirmations --key ConfirmDelete true
xdg ksmserverrc --group General --key loginMode emptySession  # nach Neustart leerer Desktop
xdg dolphinrc --group General --key RememberOpenedTabs false  # Explorer startet frisch
xdg dolphinrc --group General --key ShowFullPath false
xdg dolphinrc --group General --key ShowZoomSlider true
xdg dolphinrc --group General --key ConfirmClosingMultipleTabs false
xdg dolphinrc --group General --key BrowseThroughArchives true # ZIP öffnen wie einen Ordner

echo "--> Tastenkürzel wie Windows"
sc() { xdg kglobalshortcutsrc "$@"; }
# Programme
sc --group services --group org.kde.dolphin.desktop --key _launch "Meta+E"
sc --group services --group fenstra-hilfe.desktop --key _launch "Meta+F1"
sc --group services --group org.kde.krunner.desktop --key _launch "Alt+Space${T}Alt+F2${T}Meta+R"
sc --group services --group org.kde.plasma-systemmonitor.desktop --key _launch "Ctrl+Shift+Esc"
sc --group services --group systemsettings.desktop --key _launch "Meta+I"
sc --group services --group org.kde.kinfocenter.desktop --key _launch "Meta+Pause"
sc --group services --group org.kde.spectacle.desktop --key RectangularRegionScreenShot "Meta+Shift+Print${T}Meta+Shift+S"
# Fenster (KWin): Win+↑ maximieren, Win+↓ minimieren, Win+←/→ halbe Seite
sc --group kwin --key "Window Maximize" "Meta+PgUp${T}Meta+Up,Meta+PgUp,Fenster maximieren"
sc --group kwin --key "Window Minimize" "Meta+PgDown${T}Meta+Down,Meta+PgDown,Fenster minimieren"
sc --group kwin --key "Window Quick Tile Top" "none,Meta+Up,Fenster oben anordnen"
sc --group kwin --key "Window Quick Tile Bottom" "none,Meta+Down,Fenster unten anordnen"
sc --group kwin --key "MinimizeAll" "Meta+M,Meta+Shift+D,Alle Fenster minimieren"
# Win+Tab = Aufgabenansicht (alle Fenster im Überblick)
sc --group kwin --key "Overview" "Meta+W${T}Meta+Tab,Meta+W,Übersicht"
sc --group plasmashell --key "next activity" "none,Meta+Tab,Zwischen Aktivitäten wechseln"

echo "--> Vertraute Programmnamen im Startmenü"
python3 /usr/libexec/fenstra/rename_apps.py /usr/share/applications \
    "org.kde.dolphin.desktop=Explorer|Arbeitsplatz;Computer;Dateien;Eigene Dateien;Ordner;" \
    "systemsettings.desktop=Alle Einstellungen|Einstellungen;Systemeinstellungen;Settings;" \
    "org.kde.plasma-systemmonitor.desktop=Task-Manager|Prozesse;Leistung;" \
    "org.kde.kinfocenter.desktop=Systeminformationen|Computer;Hardware;" \
    "org.kde.kwrite.desktop=Editor|Notepad;Text;Notizen;" \
    "org.kde.spectacle.desktop=Bildschirmfoto|Screenshot;Ausschneiden;Snipping;" \
    "org.kde.discover.desktop=Programme installieren und entfernen|Software;Store;Deinstallieren;Updates;" \
    "io.github.kolunmi.Bazaar.desktop=Programme installieren und entfernen|Software;Store;Deinstallieren;App Store;Bazaar;" \
    "org.kde.konsole.desktop=Eingabeaufforderung|cmd;Terminal;PowerShell;Konsole;" \
    "org.kde.partitionmanager.desktop=Datenträgerverwaltung|Festplatte;Partition;" \
    "org.kde.kwalletmanager5.desktop=Anmeldeinformationsverwaltung|Passwörter;Kennwörter;" \
    "org.kde.kwalletmanager.desktop=Anmeldeinformationsverwaltung|Passwörter;Kennwörter;" \
    "org.freedesktop.MalcontentControl.desktop=Jugendschutz|Kindersicherung;Eltern;Kinder;Family;" \
    "org.kde.skanpage.desktop=Scannen|Scanner;Einscannen;Dokument;" \
    "org.kde.kdeconnect.app.desktop=Smartphone-Link|Handy;Smartphone;Android;iPhone;Phone Link;KDE Connect;"

echo "--> Anmeldebildschirm"
mkdir -p /etc/sddm.conf.d
cat > /etc/sddm.conf.d/fenstra.conf <<EOF
[Theme]
Current=breeze
EOF
if [ -d /usr/share/sddm/themes/breeze ]; then
    printf '[General]\nbackground=%s\n' "$WALL" > /usr/share/sddm/themes/breeze/theme.conf.user
fi

echo "--> Schlank im Hintergrund"
# Dateiindex: nur Dateinamen (schnelle Suche im Startmenü), kein Durchsuchen aller Dateiinhalte –
# das kostet sonst nach der Anmeldung lange Zeit Prozessor, Festplatte und Arbeitsspeicher.
# (Versteckte Ordner wie ~/.local mit den Windows-Programmen schließt Baloo ohnehin aus.)
xdg baloofilerc --group General --key "only basic indexing" true
# Autostart-Einträge, die nicht jeder braucht, startet /usr/libexec/fenstra/bei-bedarf.py gezielt
BEDARF=/usr/share/fenstra/autostart-bei-bedarf
mkdir -p "$BEDARF"
for ordner in /etc/xdg/autostart /etc/skel/.config/autostart; do
    [ -d "$ordner" ] || continue
    for f in "$ordner"/org.kde.discover.notifier.desktop "$ordner"/org.kde.kdeconnect.daemon.desktop \
             "$ordner"/*[Ss]team*.desktop; do
        [ -e "$f" ] || continue
        echo "    bei Bedarf: $(basename "$f")"
        mv -f "$f" "$BEDARF/"
    done
done

echo "--> Symbole aktualisieren"
gtk-update-icon-cache -f /usr/share/icons/hicolor >/dev/null 2>&1 || true
