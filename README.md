# Fenstra

**Eine kostenfreie Alternative zu Windows**: ein Linux-Desktop, auf dem Linux- *und*
Windows-Programme laufen – für Büro, Alltag, Spiele und Engineering.

---

## Wie es funktioniert

```
┌─────────────────────────────────────────────────────────────────┐
│  KDE Plasma Desktop (Startleiste unten, wie gewohnt)            │
├──────────────┬──────────────────────┬───────────────────────────┤
│ Linux-Apps   │ Windows-Programme    │ Windows-VM (Fallback)     │
│ (nativ)      │ fenstra-run         │ fenstra-vm               │
│              │  ├ Wine   → Programme│  RDP-RemoteApp: einzelne  │
│ LibreOffice, │  ├ Proton → Spiele   │  Programme erscheinen als │
│ Firefox,     │  └ Rezepte + eigener │  normale Fenster          │
│ FreeCAD …    │    Sandkasten je App │  (TIA Portal, M365, CAD)  │
├──────────────┴──────────────────────┴───────────────────────────┤
│  Bazzite / Fedora Atomic: Treiber, Steam, Proton, HDR,          │
│  atomare Updates mit Rückkehr per Klick                         │
└─────────────────────────────────────────────────────────────────┘
```

### Was passiert bei Doppelklick auf eine `.exe`?

1. `fenstra-run` sucht ein passendes **Rezept** (`/usr/share/fenstra/recipes/`).
2. Das Programm bekommt einen **eigenen Sandkasten** (Wine-Prefix) unter
   `~/.local/share/fenstra/prefixes/<name>`. Ein kaputtes Programm reißt keine anderen mit.
3. Je nach Rezept:
   | Laufzeit  | Bedeutung                                             | Beispiele                      |
   |-----------|-------------------------------------------------------|--------------------------------|
   | `wine`    | normales Windows-Programm, wird automatisch eingerichtet | Notepad++, unbekannte Programme |
   | `proton`  | Spiel, läuft über Proton (umu-launcher)               | GOG-Installer                  |
   | `vm`      | läuft unter Wine nicht zuverlässig → Hinweis auf die VM | TIA Portal, CODESYS, M365, AutoCAD |
   | `native`  | bessere Linux-Variante ist schon da → Hinweis         | Steam, 7-Zip, Epic             |
4. Programme, die im Sandkasten installiert wurden, landen automatisch im Startmenü.

`.exe`-Dateien mit Ausführungsrecht starten auch direkt im Terminal (`./programm.exe`).

### Befehle

```bash
fenstra-run programm.exe            # starten / installieren
fenstra-run --dry-run setup.exe     # zeigen, was passieren würde
fenstra-run --list                  # alle Sandkästen
fenstra-run --config NAME           # Wine-Einstellungen eines Sandkastens
fenstra-run --tricks NAME dotnet48  # Komponenten nachinstallieren
fenstra-run --delete NAME           # Programm samt Sandkasten entfernen

fenstra-vm einrichten               # Windows-VM vorbereiten (einmalig)
fenstra-vm app "C:\...\prog.exe"    # Windows-Programm als Linux-Fenster
fenstra-vm verknuepfung "Name" "C:\...\prog.exe"   # ins Startmenü
fenstra-vm hilfe                    # inkl. SPS-Netzwerk und USB-Dongles
```

---

## Bedienung wie unter Windows

Fenstra übernimmt Anordnung, Begriffe und Tastenkürzel von Windows 7, damit Umsteiger
sofort zurechtkommen. Grafiken (Start-Knopf, Hintergrund) sind eigene Gestaltungen –
bewusst ohne Microsoft-Logos oder -Bilder, damit die Distribution frei verteilt werden darf.

### Bildschirm

| Windows 7                                | Fenstra                                          |
|------------------------------------------|------------------------------------------------------|
| Taskleiste unten, ca. 40 px, fest        | gleich – dunkel und leicht durchscheinend (Glas-Effekt) |
| Start-Knopf links, Startmenü mit Suche   | Start-Knopf (blaue Kugel), Liste mit Favoriten + „Alle Programme“, sofort lostippen zum Suchen |
| Angeheftete Programme, gruppierte Fenster | Explorer, Firefox, Thunderbird, OpenOffice Writer angeheftet; Vorschaubilder beim Überfahren |
| Infobereich, Uhr mit Datum, „Desktop anzeigen“ ganz rechts | gleich |
| Desktop-Symbole                           | Eigene Dateien, Papierkorb, Systemsteuerung, Windows-Programme |
| Fenster: Symbol links, _ □ X rechts       | gleich; Doppelklick auf Titelleiste maximiert        |
| Fenster an den Rand ziehen (Aero Snap)    | gleich                                               |
| Alt+Tab mit Vorschaubildern               | gleich                                               |
| Doppelklick öffnet Dateien                | gleich                                               |
| „Wirklich in den Papierkorb verschieben?“ | gleich                                               |
| Nach Neustart leerer Desktop              | gleich (keine Wiederherstellung offener Programme)   |

### Programmnamen im Startmenü

| Windows-Begriff                      | Programm dahinter        |
|--------------------------------------|--------------------------|
| Explorer                             | Dolphin                  |
| Systemsteuerung                      | Systemeinstellungen      |
| Task-Manager                         | Systemmonitor            |
| Editor                               | KWrite                   |
| Eingabeaufforderung                  | Konsole                  |
| Bildschirmfoto                       | Spectacle                |
| Programme installieren und entfernen | Discover                 |
| Systeminformationen                  | Infozentrum              |
| Datenträgerverwaltung                | KDE-Partitionsverwaltung |

Die Suche im Startmenü findet die Programme auch unter weiteren Windows-Wörtern
(z. B. „Arbeitsplatz“, „cmd“, „Notepad“, „Control Panel“).

### Tastenkürzel

| Kürzel             | Wirkung                                   |
|--------------------|-------------------------------------------|
| Windows-Taste      | Startmenü                                 |
| Win+E              | Explorer                                  |
| Win+R              | Ausführen (Programm/Befehl eingeben)      |
| Win+D              | Desktop anzeigen                          |
| Win+M              | Alle Fenster minimieren                   |
| Win+L              | Bildschirm sperren                        |
| Win+I              | Systemsteuerung                           |
| Win+Pause          | Systeminformationen                       |
| Win+Tab            | Alle Fenster im Überblick                 |
| Win+↑ / Win+↓      | Maximieren / Minimieren                   |
| Win+← / Win+→      | Fenster an linke / rechte Bildschirmhälfte |
| Win+1 … 9          | Angeheftetes Programm Nr. 1 … 9 starten   |
| Win+V              | Zwischenablage-Verlauf                    |
| Win+.              | Emojis                                    |
| Win+Umschalt+S     | Bildschirmausschnitt aufnehmen            |
| Druck              | Bildschirmfoto                            |
| Strg+Umschalt+Esc  | Task-Manager                              |
| Strg+Alt+Entf      | Abmelden / Herunterfahren / Neu starten   |
| Alt+F4             | Fenster schließen                         |
| F2 / Entf / Umschalt+Entf | Umbenennen / Papierkorb / endgültig löschen |

Alle Vorgaben stehen in `build_files/desktop.sh` und gelten für neue Benutzerkonten;
jeder Nutzer kann sie in der Systemsteuerung ändern. Das Layout der Taskleiste liegt im
Plasma-Theme `system_files/usr/share/plasma/look-and-feel/org.fenstra.klassik/`.
Vier Hintergrundbilder liegen bei, alle mit dem Schriftzug „Fenstra OS“
(Rechtsklick auf den Desktop → „Desktop und Hintergrundbild einrichten“):

| Name | Motiv |
|------|-------|
| **Fenstra Klassik** (Standard, auch Sperr- und Anmeldebildschirm) | blaue Lichtbänder, Schriftzug in der Mitte |
| Fenstra Nacht | Sternenhimmel mit Polarlicht, dunkle Hügel |
| Fenstra Morgen | Morgendämmerung mit Lichtstrahlen |
| Fenstra Wald | Hügelketten im Nebel |

Jeweils in 1920×1080, 2560×1440 und 3840×2160. Alle werden mit
`python3 tools/make-wallpaper.py` neu erzeugt (eigene Gestaltung, Lizenz CC BY-SA 4.0).

---

## Weitere Windows-Gewohnheiten

| Windows | Fenstra | Wo |
|---------|---------|----|
| Systemsteuerung (Kategorieansicht) | eigene Systemsteuerung mit 8 Kategorien und Suche | Desktop, Startmenü |
| Windows Update | „Updates“: Version, „Update bereit – wird beim Neustart installiert“, Programme aktualisieren, **vorherige Version wiederherstellen** | Systemsteuerung → System und Sicherheit |
| Programme und Features | „Windows-Programme verwalten“: starten, Einstellungen, Komponenten, Deinstallieren, komplett entfernen | Desktop, Startmenü |
| Dieser PC | Eigene Dateien, **Windows (C:)** (nur lesend), Netzlaufwerke mit Buchstaben, USB-Sticks – aktualisiert sich selbst | Desktop, Explorer-Seitenleiste |
| Netzlaufwerk verbinden | `\\Server\Freigabe` → Laufwerk Z: … (bleibt nach Neustart, auch für Windows-Programme sichtbar) | Startmenü, Systemsteuerung |
| Geräte und Drucker | Druckerverwaltung; Treiber für HP, Epson, Canon u. v. m. schon dabei; Scannen-Programm | Startmenü |
| Treiber von der Herstellerseite | Doppelklick auf `.rpm` → „Treiber installieren“ (bei `.deb`/`.exe` gibt es eine verständliche Erklärung) | Doppelklick |
| Arial, Times New Roman, Calibri … | Microsoft-Schriften werden beim ersten Start geladen; Calibri/Cambria durch maßgleiche Carlito/Caladea | automatisch |
| Sichern und Wiederherstellen | Déjà Dup (unter diesem Namen im Startmenü) | Startmenü, Systemsteuerung |
| Remoteunterstützung | RustDesk (freie Alternative zu TeamViewer) | Startmenü |
| Windows-7-Startmenü | Favoriten: Firefox, Thunderbird, Explorer, Writer, darunter Dokumente, Bilder, Musik, Downloads, Dieser PC, Systemsteuerung, Geräte und Drucker, Standardprogramme, Erste Schritte | Start-Knopf |
| Rechtsklick → Senden an | ZIP-komprimierter Ordner, Desktop (Verknüpfung erstellen), Dokumente, E-Mail-Empfänger; außerdem „Verknüpfung erstellen“ | Explorer |
| Windows-EasyTransfer | „Daten von Windows übernehmen“: Dokumente, Bilder, Musik, Videos, Desktop, Downloads, OneDrive, Lesezeichen (Chrome, Edge, Firefox → HTML zum Import), Thunderbird | Startmenü, Erste Schritte |
| Jugendschutz | Malcontent: Programme für Kinderkonten sperren, Altersfreigaben im Software-Center | Systemsteuerung → Benutzerkonten |
| Startbildschirm | Fenstra-Logo beim Hochfahren | – |
| Systemklänge | eigenes Klang-Theme (Anmelden, Hinweis, Fehler, USB, Papierkorb …) | – |
| Willkommen | „Erste Schritte“: 6 Seiten Tour, startet beim ersten Anmelden | Startmenü |
| Sicherheit und Wartung | „Sicherheitscenter“: Ampel für Firewall, Updates, Secure Boot, Datensicherung, Vorgängerversionen, Verschlüsselung – jeweils mit „Beheben“-Knopf | Systemsteuerung → System und Sicherheit |
| Vorgängerversionen | Rechtsklick auf eine Datei → „Vorgängerversionen wiederherstellen …“: stündliche Schnappschüsse des Benutzerordners, als Kopie öffnen oder zurückholen | Explorer |
| Hilfe und Support (F1) | Windows-Taste + F1: durchsuchbare Hilfe mit 14 Themen, Knopf für Remoteunterstützung | Startmenü, Taste |
| Smartphone-Link | KDE Connect: Fotos und Dateien, Benachrichtigungen, SMS, Zwischenablage mit Android (iPhone eingeschränkt) | Startmenü, Systemsteuerung |
| OneDrive | „OneDrive verbinden“: Anmeldung im Browser, danach Ordner `OneDrive` im Benutzerordner und in „Dieser PC“, Abgleich im Hintergrund | Startmenü, Systemsteuerung |
| Windows-VM | „Windows-VM einrichten“: Windows-ISO wählen, Benutzer und Kennwort eingeben – Windows installiert sich selbst (UEFI, TPM 2.0, Remotedesktop an) | Startmenü, Systemsteuerung |
| Domäne beitreten | Firmen-PC: Active-Directory-Domäne beitreten, Anmeldung mit Firmenkonto, Ordner wird automatisch angelegt | Systemsteuerung → System und Sicherheit |
| Taskleiste anpassen | Taskleiste hell oder dunkel; Startmenü wahlweise Fenstra-Standard oder zweispaltig wie Windows 7 (Vorschau) | Systemsteuerung → Darstellung |
| Anmeldung | Anmeldebildschirm und Sperrbildschirm im Fenstra-Design, danach Willkommensbildschirm mit Logo | – |
| Englisch | alle Fenstra-Fenster und Startmenü-Namen auch auf Englisch (Systemsprache) | – |

**Bewusste Grenzen**
- Windows (C:) wird **nur lesend** eingebunden, damit ein Windows im Schnellstart/Ruhezustand nicht beschädigt wird.
- Jugendschutz filtert keine Webseiten – dafür eignet sich der Router (z. B. Kindersicherung der Fritzbox).
- Outlook-Postfächer (.pst) lassen sich unter Linux nicht direkt übernehmen; der Umzugsassistent kopiert sie mit den Dokumenten.
- Die Microsoft-Schriften stammen aus Microsofts „Core fonts for the Web“ (Lizenz von Microsoft; Weitergabe nur unverändert – darum Download statt Mitlieferung).
- Startmenü: Standard ist Kickoff mit Windows-üblichen Favoriten. Das zweispaltige Windows-7-Menü ist eine **Vorschau** und wird nur auf Wunsch eingeschaltet (Systemsteuerung → Taskleiste und Startmenü); es ist vorerst nur deutsch.
- Englisch: die Fenstra-Fenster (Qt) und die Startmenü-Namen sind übersetzt. Kleine Rückfragen-Dialoge (kdialog) und die Hilfe-Themen sind teilweise noch deutsch.
- Vorgängerversionen gibt es nur mit dem Dateisystem Btrfs (Standard bei der Fenstra-Installation); sie ersetzen keine Sicherung auf einem anderen Datenträger.
- OneDrive: Abgleich wie unter Windows, aber ohne „Dateien bei Bedarf“ – synchronisierte Dateien liegen vollständig auf der Festplatte.
- Smartphone-Link mit iPhone: nur eingeschränkt (Dateien über die App), Anrufe/SMS nur mit Android.
- Windows-VM per Klick: das Windows-ISO lädt man selbst von Microsoft (der Assistent öffnet die Seite); Windows braucht danach eine eigene Lizenz.

**Beim ersten echten Bau zu prüfen**
- Favoriten im Startmenü (Plasma übernimmt `favorites` aus dem Layout beim ersten Start)
- Anmeldeklang (Plasma-Ereignis `startkde`) und Klang-Theme
- Startbildschirm: Neuerzeugen der Initramfs im Image-Bau
- Namen der Einstellungsseiten (`kcm_…`) in der Systemsteuerung für die aktuelle Plasma-Version
- Paketnamen in `build.sh` (werden bei Fehlen übersprungen, nicht abgebrochen)
- Windows-VM per Klick: Windows-Setup mit der Antwortdatei bis zum Desktop (Windows 10 und 11)
- Zweispaltiges Startmenü (Plasma-Widget `org.fenstra.startmenue`), Umschalten in „Taskleiste und Startmenü“
- Domänenbeitritt an einem echten Active Directory; Anmeldung über „Anderer Benutzer“ am Anmeldebildschirm
- Willkommensbildschirm nach der Anmeldung (KSplash-Theme)
- Signaturprüfung: `bootc switch --enforce-container-sigpolicy` mit eigenem Schlüssel
- zram-Größe nach dem Start (`zramctl`) – überschreibt die Vorgabe der Basis?
- Startet das Smartphone-Link-Symbol in der Taskleiste KDE Connect trotzdem sofort? (dann Symbol ausblenden)
- Startet Bazzite Steam auf dem Desktop über einen anderen Weg als den Autostart-Ordner?
- Installation aus dem ISO: Anaconda-Profil, `%pre`/`%include` mit automatischer NVIDIA-Wahl, Secure-Boot-Schlüssel

---

## Software: Grundausstattung und Zusatzpakete

Fest im System: **Apache OpenOffice 4.1.17** (deutsch), Wine, Windows-VM-Werkzeuge,
Steam (aus Bazzite) und die KDE-Grundprogramme.

Weitere Programme sind in vier Pakete aufgeteilt (`system_files/usr/share/fenstra/pakete/`):

| Paket           | Wann                         | Programme |
|-----------------|------------------------------|-----------|
| Grundausstattung | immer, automatisch beim ersten Start | Firefox, Thunderbird, FileZilla, VLC, Okular, Gwenview, Ark, Rechner, RustDesk (Remoteunterstützung), Déjà Dup (Sichern und Wiederherstellen) |
| Gaming-Paket    | nur wenn gewählt             | Steam (sonst ausgeblendet), Heroic (Epic/GOG/Amazon), Lutris, Bottles, ProtonUp-Qt |
| Engineering-Paket | nur wenn gewählt           | FreeCAD, LibreCAD, KiCad, QElectroTech, VSCodium, Arduino IDE, Wireshark |
| Entwickler-Tools | nur wenn gewählt            | Visual Studio Code, JetBrains Rider, GitHub Desktop, Meld, DBeaver, Podman Desktop, Flatpak Builder, Flatseal, Installer-Werkzeuge (NSIS, Inno Setup) |
| Kreativ-Paket   | nur wenn gewählt             | GIMP (Bildbearbeitung), Inkscape (Vektorgrafik), Kdenlive (Videoschnitt) – bei älteren Installationen automatisch übernommen |

### Entwickler-Tools

| Aufgabe | Werkzeug |
|---------|----------|
| Code-Editor | **Visual Studio Code** (Microsoft-Version als Flatpak) |
| C#/.NET wie in Visual Studio | **JetBrains Rider** – für private, nicht-kommerzielle Nutzung kostenlos |
| .NET bauen und ausführen | **.NET SDK 10** (`dotnet`, immer im System) |
| Git mit Oberfläche / Dateien vergleichen | GitHub Desktop, Meld |
| Datenbanken / Container | DBeaver, Podman Desktop |
| **Windows-Setup.exe erstellen** | **„Windows-Installer erstellen (NSIS)“** – .nsi-Skript wählen, Setup.exe entsteht direkt unter Linux (`makensis`) |
| | **„Inno Setup“** – lädt beim ersten Start Inno Setup von jrsoftware.org und startet den Compiler über Wine |
| Linux-Pakete | Flatpak Builder |

**Visual Studio selbst** (die große IDE) gibt es nicht für Linux, und es lässt sich auch nicht
unter Wine installieren. Wer z. B. den WinForms-/WPF-Designer braucht, installiert Visual Studio
in der Windows-VM; ein Doppelklick auf den Visual-Studio-Installer weist automatisch darauf hin.

Ohne das Paket sind „Windows-Installer erstellen (NSIS)“ und „Inno Setup“ im Startmenü ausgeblendet
(allgemein: Zeile `# Systemprogramme:` in der Paketliste).

Hinweis zu VS Code als Flatpak: Im eingebauten Terminal sieht man zunächst die Sandbox. Für
`dotnet`, `git` usw. des Systems das Terminal-Profil auf `host-spawn` umstellen
(Anleitung auf der Flathub-Seite von Visual Studio Code).

### Auswahl beim ersten Start

Beim ersten Anmelden eines Administrators erscheint ein Willkommensfenster mit zwei
Häkchen (Gaming, Engineering, Entwickler-Tools). Nach Eingabe des Kennworts werden die gewählten Pakete im
Hintergrund installiert; eine Meldung sagt Bescheid, wenn alles fertig ist.
Wird das Fenster abgebrochen, erscheint es beim nächsten Anmelden erneut.

Später ändern: Startmenü → **„Zusatzpakete hinzufügen oder entfernen“**
(wie „Windows-Features aktivieren oder deaktivieren“). Abgewählte Pakete werden entfernt –
aber nur Programme, die Fenstra selbst installiert hat; selbst installierte Programme bleiben.

Für Administratoren auf der Kommandozeile:
```bash
sudo /usr/libexec/fenstra/pakete status
sudo /usr/libexec/fenstra/pakete auswahl gaming engineering entwickler   # oder ohne Gruppe = keine
```

Fehlt beim Installieren das Internet, versucht der Dienst `fenstra-flatpaks.service` es
erneut (bis zu 5-mal pro Stunde und bei jedem Neustart).

### Standardprogramme

| Aufgabe                          | Programm      |
|----------------------------------|---------------|
| Webbrowser (Links, .html)        | Firefox       |
| E-Mail (mailto-Links, .eml), Kalender (.ics) | Thunderbird |
| Office-Dateien (.odt, .doc, .docx, .xls, .xlsx, .ppt …) | OpenOffice |
| ftp:// und sftp://-Links         | FileZilla     |
| Windows-Programme (.exe, .msi)   | fenstra-run  |

Festgelegt in `system_files/usr/share/fenstra/mimeapps-defaults.list`; beim Bau nach
`/etc/xdg/mimeapps.list` übernommen. Jeder Nutzer kann sie in den Systemeinstellungen ändern.

---

## Systemvoraussetzungen

| | Minimum (Büro, Internet, Mail) | Empfohlen |
|---|---|---|
| Prozessor | 64 Bit, 4 Kerne (ca. ab 2015) | 6–8 Kerne |
| Arbeitsspeicher | 8 GB (4 GB nutzbar, dann automatisch „Optimale Leistung“) | 16 GB |
| Speicher | 64 GB **SSD** | 256 GB SSD |
| Grafik | Vulkan 1.3 (Intel ab 6. Gen., AMD ab RX 400, NVIDIA ab GTX 900 – Treiber wird beim Installieren automatisch gewählt) | eigene Grafikkarte fürs Spielen |
| Start | UEFI (kein alter BIOS-/CSM-Modus) | Secure Boot möglich |

Zusätzlich: Gaming-Paket 500 GB+ SSD · Engineering/Entwickler 16–32 GB RAM · Windows-VM (z. B. TIA Portal)
32 GB RAM, 8 Kerne, Virtualisierung im BIOS eingeschaltet, 100–150 GB zusätzlicher Platz.

**Was Fenstra tut, damit es auch auf schwächeren Rechnern stabil läuft**
- **Komprimierter Auslagerungsspeicher (zram)** bis zur Größe des Arbeitsspeichers statt nur 25 %
  (`usr/lib/systemd/zram-generator.conf.d/90-fenstra.conf`, passende Werte in `usr/lib/sysctl.d/`).
- **Leistung automatisch:** Bei weniger als 6 GB RAM, höchstens 2 Prozessor-Threads oder fehlender
  Grafikbeschleunigung schaltet Fenstra Glas-Effekt, Animationen, Alt+Tab-Vorschaubilder und den Dateiindex ab
  (wie „Für optimale Leistung anpassen“). Umschaltbar unter Systemsteuerung → Leistung anpassen;
  `fenstra-leistung --status` zeigt die Einstufung.
- **Dateiindex** durchsucht nur Dateinamen, nicht alle Inhalte.
- **Hintergrundprogramme nur bei Bedarf:** Smartphone-Link erst mit gekoppeltem Telefon, Steam nur mit
  Gaming-Paket, kein zweiter Update-Hinweis (`usr/libexec/fenstra/bei-bedarf.py`).
- **Schlanke Grundausstattung:** GIMP, Inkscape und Kdenlive sind ins Kreativ-Paket gewandert (rund 2–3 GB weniger).

## Bauen und installieren

### Images bauen (GitHub)

1. Dieses Projekt als GitHub-Repository hochladen.
2. Der Workflow `.github/workflows/build.yml` baut täglich zwei Images und
   veröffentlicht sie unter `ghcr.io/<dein-name>/fenstra` und `…/fenstra-nvidia`.
3. Paket in GitHub unter *Packages → Package settings* auf **public** stellen.

### Signierte Images (empfohlen)

Mit einer Signatur nimmt ein installiertes Fenstra nur Updates an, die wirklich aus deinem Repository stammen.

1. Schlüsselpaar erzeugen (einmalig, `cosign` installieren):
   `COSIGN_PASSWORD="" cosign generate-key-pair`
2. Inhalt von `cosign.key` (privat!) in GitHub unter *Settings → Secrets and variables → Actions*
   als Geheimnis **`SIGNING_SECRET`** hinterlegen – danach `cosign.key` löschen oder sicher verwahren.
3. `cosign.pub` (öffentlich) nach `build_files/cosign.pub` legen und einchecken.

Ab dem nächsten Bau wird jedes Image signiert, und das Image prüft Updates gegen `cosign.pub`.
Bereits installierte Rechner schalten einmalig um auf:
`sudo bootc switch --enforce-container-sigpolicy ghcr.io/<dein-name>/fenstra:latest`.
Ohne `SIGNING_SECRET` und `cosign.pub` wird wie bisher unsigniert gebaut.

### Installations-ISO (USB-Stick)

Auf GitHub unter *Actions → „Image bauen“ → Run workflow* starten. Der Job `iso` baut mit
[Titanoboa](https://github.com/ublue-os/titanoboa) ein **Live-ISO**: Fenstra startet vom
USB-Stick, man kann es ausprobieren, und das Installationsprogramm ist **immer interaktiv**
– es installiert nie ohne Rückfrage. Das ISO liegt danach als Download unter dem Workflow-Lauf
(7 Tage). Auf den Stick schreiben z. B. mit Fedora Media Writer oder Rufus.

Beim Start der Live-Sitzung öffnet sich „Fenstra installieren“ und
1. erinnert an die Datensicherung und prüft die Internetverbindung (Fenstra wird bei der
   Installation aus dem Internet geladen – das ISO bleibt so klein),
2. erkennt BitLocker und erklärt, wie man in Windows vorher Platz schafft,
3. erkennt Windows und zeigt, welche Auswahl es erhält („Speicherplatz freigeben“ →
   Windows-Partition „Verkleinern“) und welche es löschen würde,
4. erklärt bei eingeschaltetem Secure Boot das einmalige Bestätigen des Schlüssels
   (blauer „MOK management“-Bildschirm, Kennwort `universalblue`, wie bei Bazzite),
5. startet dann das Installationsprogramm (Anaconda).

**Direkte Installation wie ein Windows-Setup:** Vom USB-Stick ist „Fenstra installieren“ vorausgewählt.
In diesem Modus wird die Desktop-Oberfläche ausgeblendet; es erscheinen nur die Setup-Hinweise
(inkl. WLAN-Einrichtung) und das Installationsprogramm, am Ende „Jetzt neu starten“. Wer abbricht,
landet im normalen Ausprobier-Desktop. „Fenstra ausprobieren (ohne Installation)“ ist der zweite Eintrag.

**Ein ISO für alle Rechner:** Das Live-System läuft auf jeder Grafikkarte (bei NVIDIA mit dem einfachen
Treiber). Beim Installieren erkennt `usr/libexec/fenstra/grafik-erkennen` eine NVIDIA-Grafikkarte, und
Anaconda lädt dann automatisch `fenstra-nvidia` statt `fenstra` (Kickstart mit `%pre` und `%include`).

Das ISO entsteht nach dem „Container-native ISO contract“ des neuen Titanoboa: Die Live-Schicht
`iso/Containerfile.live` (Skript `iso/live-build.sh`, Startmenü `iso/iso.yaml`) baut auf dem fertigen
Image auf und ergänzt Live-Start, Live-Sitzung, Anaconda samt Profil und die EFI-Startdateien.

> Das `anaconda-iso` von bootc-image-builder wird absichtlich **nicht** verwendet: Es installiert
> unbeaufsichtigt auf die erste Festplatte und würde Windows löschen. `just iso` ist deshalb gesperrt.

### Alternative ohne eigenes ISO

[Bazzite](https://bazzite.gg) (KDE-Variante) installieren, dann:
```bash
rpm-ostree rebase ostree-unverified-registry:ghcr.io/<dein-name>/fenstra:latest
systemctl reboot
```

---

## Parallel zu Windows (Dual-Boot)

Nach der Installation kümmert sich der Dienst `fenstra-dualboot.service` bei jedem Start um:

| Was | Wie |
|-----|-----|
| **Auswahlmenü beim Einschalten** | Windows wird automatisch erkannt und als Eintrag „Windows“ ins Startmenü (GRUB) geschrieben (`/boot/grub2/user.cfg`). Das Menü wird 5 Sekunden angezeigt; vorausgewählt bleibt Fenstra. Wird Windows entfernt, verschwindet der Eintrag. |
| **Bootreihenfolge** | Drängelt sich nach einem Windows-Update der Windows-Bootmanager vor, setzt Fenstra sich beim nächsten Start wieder an Platz 1. |
| **„Windows starten“** (Startmenü) | Startet den Computer einmalig in Windows neu (UEFI „BootNext“) – danach kommt wieder Fenstra. Nur sichtbar, wenn Windows vorhanden ist. Von mehreren Windows-Einträgen wird nur einer gewählt, dessen Partition wirklich existiert. |
| **„Startmenü reparieren“** (Startmenü) | Legt den Fenstra-Booteintrag neu an, falls er verloren ging (Administrator-Kennwort). |

Ein Eintrag „Windows“ in `user.cfg` stünde vor den Linux-Einträgen. Damit Windows nicht zum
Standard wird, setzt der Block die Vorauswahl auf Position 1 – aber nur, wenn keine andere
Vorauswahl gespeichert ist.

**Bekannte Grenze:** Bei „Festplatte teilen“ nutzt das Installationsprogramm die vorhandene
EFI-Partition von Windows mit. Eine getrennte EFI-Partition (noch robuster gegen
Windows-Updates) ist derzeit nur über die manuelle Partitionierung möglich.

Falls Windows nach einem Update direkt startet: beim Einschalten das Firmware-Bootmenü
öffnen (je nach Hersteller F12, F11, F8 oder Esc), „Fenstra“ wählen und dort
„Startmenü reparieren“ ausführen – oder einfach einmal neu starten, der Dienst repariert es selbst.

---

## Eigene Rezepte

Datei nach `~/.config/fenstra/recipes/` (eigene) oder `system_files/usr/share/fenstra/recipes/` (für alle):

```toml
id = "mein-programm"
name = "Mein Programm"
match = ["meinprogramm*.exe"]      # Dateinamen, Groß-/Kleinschreibung egal
runtime = "wine"                   # wine | proton | vm | native
status = "gut"                     # gut | eingeschränkt | vm
winver = "win10"
winetricks = ["corefonts", "vcrun2022", "dotnet48"]
prefix_per_file = false            # true = jede Datei eigener Sandkasten
notes = "Wird beim ersten Start angezeigt, wenn status nicht 'gut' ist."

[dll_overrides]
d3dcompiler_47 = "native"

[env]
DXVK_HUD = "0"
```

Das genaueste passende Muster gewinnt.

---

## Ehrliche Grenzen

- **Windows-VM braucht eine Windows-Lizenz** (Pro, wegen Remotedesktop). Für Programme
  wie TIA Portal ist das der einzige zuverlässige Weg – die VM ist ein Fallback, kein Muss.
- **Spiele mit Kernel-Anti-Cheat** (einige Online-Shooter) verweigern Linux grundsätzlich.
- **Microsoft 365 Desktop** läuft nicht unter Wine → OpenOffice oder Office im Browser.
- **OpenOffice öffnet .docx/.xlsx/.pptx, speichert sie aber nicht** in diesen Formaten,
  sondern als .doc/.xls/.ppt oder ODF. Wer Dateien im neuen Microsoft-Format zurückschicken muss,
  kann ONLYOFFICE ergänzen (eine Zeile in `pakete/basis.list`: `org.onlyoffice.desktopeditors`).
- Programme mit **eigenen Windows-Treibern** (Dongles, Programmieradapter) → VM mit USB-Durchreichung.

---

## Roadmap

- [ ] Grafischer Assistent „Windows-Programm installieren“ statt Kommandozeile
- [ ] Vorbereitungswerkzeug für Windows (BitLocker, Schnellstart, C: verkleinern)
- [ ] Getrennte EFI-Partition bei „Festplatte teilen“ automatisch anlegen
- [x] VM-Einrichtung automatisieren (virt-install mit Antwortdatei)
- [ ] VirtIO-Treiber in der VM (schnellere Festplatte/Netzwerk)
- [ ] Rezept-Datenbank erweitern und Ergebnisse aus der Praxis sammeln
- [x] Eigenes Bootlogo und Startbildschirm (Plymouth)
- [x] Umstiegsassistent: Daten, Lesezeichen und E-Mails von Windows übernehmen
- [x] Optionales helles Taskleisten-Design
- [x] Signierte Images (cosign)
- [x] Zweispaltiges Startmenü im Windows-7-Stil (Vorschau)
- [ ] Startmenü-Widget und Rückfragen-Dialoge vollständig übersetzen

## Aufbau des Projekts

```
Containerfile                 Image-Definition (Basis: Bazzite)
build_files/build.sh          Paketinstallation beim Bauen (inkl. OpenOffice)
build_files/merge-mimeapps.py Standardprogramme setzen
build_files/desktop.sh        Windows-Bedienung, Tastenkürzel, Programmnamen
build_files/rename-apps.py    Windows-Begriffe im Startmenü
system_files/                 wird 1:1 ins System kopiert
  usr/bin/fenstra-run        Starter für Windows-Programme (Python)
  usr/bin/fenstra-vm         Windows-VM-Anbindung (Bash)
  usr/lib/binfmt.d/           .exe direkt ausführbar
  usr/share/fenstra/recipes  Rezept-Datenbank
  usr/share/fenstra/pakete/  Grundausstattung, Gaming- und Engineering-Paket
  usr/libexec/fenstra/pakete Installieren/Entfernen der Pakete (root)
  usr/bin/fenstra-zusatzpakete  Auswahlfenster
usr/share/plasma/look-and-feel/  Theme „Fenstra Klassik“ (Taskleisten-Layout)
tests/                        Tests (python3 -m unittest)
tools/make-wallpaper.py       erzeugt die vier Hintergrundbilder
tools/make-sounds.py          erzeugt das Klang-Theme
tools/make-branding.py        erzeugt den Startbildschirm
  usr/bin/fenstra-systemsteuerung, -programme, -update, -erste-schritte   Qt-Fenster
  usr/bin/fenstra-dieser-pc, -netzlaufwerk, -umzug, -kontext, -treiber     Windows-Gewohnheiten
iso/Containerfile.live, live-build.sh, iso.yaml   Live-Schicht für das Installations-ISO (Titanoboa)
build_files/signatur.py       Signaturprüfung für Updates einrichten (cosign.pub)
  usr/bin/fenstra-vm-einrichten, usr/libexec/fenstra/vm-einrichten   Windows-VM per Klick
  usr/bin/fenstra-sicherheit, -hilfe, -onedrive, -vorgaenger, -domaene, -darstellung
  usr/bin/fenstra-starte       Programmliste/Start für das Windows-7-Startmenü
  usr/share/plasma/plasmoids/org.fenstra.startmenue   zweispaltiges Startmenü
  usr/share/fenstra/i18n/en.json   englische Texte
  usr/share/fenstra/hilfe/      Hilfe-Themen (de, en)
  usr/libexec/fenstra/dualboot  Windows-Erkennung, GRUB-Eintrag, Bootreihenfolge
.github/workflows/build.yml   automatischer Bau
Justfile                      lokale Befehle
```
