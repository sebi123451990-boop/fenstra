// Fenstra Klassik – Desktop-Anordnung wie unter Windows 7
// Wird beim ersten Anmelden eines Benutzers ausgeführt.
//
//  [Start] [Explorer][Firefox][Thunderbird][Writer] … laufende Programme …  [Tray] [Uhr/Datum] [▌Desktop]

// ---------- Desktop: Hintergrundbild ----------
var allDesktops = desktops();
for (var i = 0; i < allDesktops.length; i++) {
    var d = allDesktops[i];
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    d.writeConfig("Image", "file:///usr/share/wallpapers/FenstraKlassik/");
}

// ---------- Taskleiste ----------
var panel = new Panel;
panel.location = "bottom";
panel.height = 2 * Math.round(gridUnit * 1.1);   // ca. 40 px wie bei Windows 7
panel.hiding = "none";
panel.floating = false;                           // fest am unteren Rand, nicht schwebend

// Start-Schaltfläche (Startmenü öffnet auch mit der Windows-Taste)
var start = panel.addWidget("org.kde.plasma.kickoff");
start.currentConfigGroup = ["General"];
start.writeConfig("icon", "fenstra-start");
start.writeConfig("favoritesDisplay", 1);        // Favoriten als Liste (wie Windows 7)
start.writeConfig("applicationsDisplay", 1);     // Alle Programme als Liste
start.writeConfig("switchCategoryOnHover", true);
start.writeConfig("showActionButtonCaptions", true);
// Favoriten wie im Windows-7-Startmenü: oben Programme, darunter Orte und System
// (werden beim ersten Öffnen in die Favoritenverwaltung von Plasma übernommen)
start.writeConfig("favoritesPortedToKAstats", false);
start.writeConfig("favorites", [
    "org.mozilla.firefox.desktop",
    "org.mozilla.Thunderbird.desktop",
    "org.kde.dolphin.desktop",
    "@OOO_WRITER@",
    "fenstra-ort-dokumente.desktop",
    "fenstra-ort-bilder.desktop",
    "fenstra-ort-musik.desktop",
    "fenstra-ort-downloads.desktop",
    "fenstra-dieser-pc.desktop",
    "fenstra-systemsteuerung.desktop",
    "fenstra-geraete-drucker.desktop",
    "fenstra-standardprogramme.desktop",
    "fenstra-erste-schritte.desktop"
].filter(function (f) { return f.indexOf("@") === -1; }));

// Angeheftete Programme + laufende Fenster (gruppiert, nur Symbole – wie Windows 7)
var tasks = panel.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
    "applications:org.kde.dolphin.desktop",
    "applications:org.mozilla.firefox.desktop",
    "applications:org.mozilla.Thunderbird.desktop",
    "applications:@OOO_WRITER@"
].filter(function (l) { return l.indexOf("@") === -1; }));
tasks.writeConfig("middleClickAction", "NewInstance");   // Mittelklick = neues Fenster
tasks.writeConfig("showOnlyCurrentDesktop", false);

// Infobereich (Lautstärke, Netzwerk, Benachrichtigungen, USB)
panel.addWidget("org.kde.plasma.marginsseparator");
panel.addWidget("org.kde.plasma.systemtray");

// Uhr mit Datum darunter
var clock = panel.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", true);
clock.writeConfig("dateFormat", "shortDate");
clock.writeConfig("showSeconds", 0);

// „Desktop anzeigen“ ganz rechts in der Ecke
panel.addWidget("org.kde.plasma.showdesktop");
