/*
 * Fenstra Startmenü – zweispaltig im Stil von Windows 7.
 *
 * Links:  Favoriten · „Alle Programme“ · Suchfeld (sofort lostippen)
 * Rechts: Eigene Dateien, Dokumente, Bilder, Musik, Dieser PC, Systemsteuerung,
 *         Geräte und Drucker, Standardprogramme, Hilfe · Sperren/Abmelden/Herunterfahren
 *
 * Programmliste und Programmstart über das Hilfsprogramm „fenstra-starte“ – dadurch
 * keine Abhängigkeit von internen Plasma-Schnittstellen.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PC3
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as P5Support

PlasmoidItem {
    id: root

    preferredRepresentation: compactRepresentation
    activationTogglesExpanded: true
    toolTipMainText: "Start"
    toolTipSubText: ""

    property var programme: []
    property string suche: ""
    property bool alleProgramme: false
    readonly property string listeBefehl: "fenstra-starte --liste"

    readonly property var orte: [
        { name: "Eigene Dateien",     symbol: "user-home",                                befehl: "fenstra-ort home" },
        { name: "Dokumente",          symbol: "folder-documents",                         befehl: "fenstra-ort dokumente" },
        { name: "Bilder",             symbol: "folder-pictures",                          befehl: "fenstra-ort bilder" },
        { name: "Musik",              symbol: "folder-music",                             befehl: "fenstra-ort musik" },
        { name: "Dieser PC",          symbol: "computer",                                 befehl: "fenstra-dieser-pc" },
        { name: "",                   symbol: "",                                         befehl: "" },
        { name: "Systemsteuerung",    symbol: "preferences-system",                       befehl: "fenstra-systemsteuerung" },
        { name: "Geräte und Drucker", symbol: "printer",                                  befehl: "systemsettings kcm_printer_manager" },
        { name: "Standardprogramme",  symbol: "preferences-desktop-default-applications", befehl: "systemsettings kcm_componentchooser" },
        { name: "Hilfe und Support",  symbol: "help-contents",                            befehl: "fenstra-hilfe" }
    ]

    // Was links angezeigt wird: Suchergebnisse, alle Programme oder Favoriten
    readonly property var anzeige: {
        const s = suche.trim().toLowerCase();
        if (s.length > 0) {
            return programme.filter(p => p.name.toLowerCase().includes(s) || p.suchwoerter.includes(s)).slice(0, 40);
        }
        if (alleProgramme) {
            return programme;
        }
        const favs = [];
        for (const kennung of Plasmoid.configuration.favoriten) {
            const p = programme.find(x => x.kennung === kennung);
            if (p) {
                favs.push(p);
            }
        }
        return favs;
    }

    function ausfuehren(befehl) {
        if (befehl.length > 0) {
            quelle.connectSource(befehl);
        }
    }
    function oeffne(kennung) {
        ausfuehren("fenstra-starte '" + kennung.replace(/'/g, "") + "'");
        root.expanded = false;
    }

    onExpandedChanged: {
        if (expanded) {
            suche = "";
            alleProgramme = false;
            quelle.connectSource(listeBefehl);   // Liste aktualisieren (neu installierte Programme)
        }
    }

    P5Support.DataSource {
        id: quelle
        engine: "executable"
        connectedSources: []
        onNewData: (name, daten) => {
            if (name === root.listeBefehl) {
                try {
                    root.programme = JSON.parse(daten["stdout"]);
                } catch (e) {
                    console.warn("Fenstra-Startmenü: Programmliste nicht lesbar", e);
                }
            }
            disconnectSource(name);
        }
    }

    Component.onCompleted: quelle.connectSource(listeBefehl)

    compactRepresentation: MouseArea {
        id: knopf
        hoverEnabled: true
        onClicked: root.expanded = !root.expanded
        Kirigami.Icon {
            anchors.fill: parent
            source: Plasmoid.configuration.icon
            active: knopf.containsMouse || root.expanded
        }
    }

    fullRepresentation: Item {
        id: menue
        Layout.preferredWidth: Kirigami.Units.gridUnit * 30
        Layout.preferredHeight: Kirigami.Units.gridUnit * 28
        Layout.minimumWidth: Kirigami.Units.gridUnit * 26
        Layout.minimumHeight: Kirigami.Units.gridUnit * 24

        Keys.onEscapePressed: root.expanded = false

        Connections {
            target: root
            function onExpandedChanged() {
                if (root.expanded) {
                    suchfeld.text = "";
                    suchfeld.forceActiveFocus();
                }
            }
        }

        RowLayout {
            anchors.fill: parent
            spacing: Kirigami.Units.smallSpacing

            // ------------------------------------------------ linke Spalte (hell)
            Rectangle {
                Layout.fillHeight: true
                Layout.fillWidth: true
                Layout.preferredWidth: 62
                Kirigami.Theme.colorSet: Kirigami.Theme.View
                Kirigami.Theme.inherit: false
                color: Kirigami.Theme.backgroundColor
                radius: Kirigami.Units.cornerRadius

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: Kirigami.Units.smallSpacing * 2
                    spacing: Kirigami.Units.smallSpacing

                    PC3.Label {
                        visible: root.suche.trim().length > 0 || root.alleProgramme
                        text: root.suche.trim().length > 0 ? "Programme" : "Alle Programme"
                        font.bold: true
                        opacity: 0.7
                    }

                    ListView {
                        id: liste
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        model: root.anzeige
                        currentIndex: -1
                        delegate: PC3.ItemDelegate {
                            required property var modelData
                            required property int index
                            width: ListView.view.width
                            text: modelData.name
                            icon.name: modelData.symbol
                            icon.width: Kirigami.Units.iconSizes.medium
                            icon.height: Kirigami.Units.iconSizes.medium
                            highlighted: liste.currentIndex === index
                            onClicked: root.oeffne(modelData.kennung)
                            PC3.ToolTip.text: modelData.beschreibung
                            PC3.ToolTip.visible: hovered && modelData.beschreibung.length > 0
                            PC3.ToolTip.delay: Kirigami.Units.toolTipDelay
                        }
                        PC3.ScrollBar.vertical: PC3.ScrollBar {}
                    }

                    Kirigami.Separator { Layout.fillWidth: true }

                    PC3.ItemDelegate {
                        Layout.fillWidth: true
                        visible: root.suche.trim().length === 0
                        text: root.alleProgramme ? "◂  Zurück" : "Alle Programme  ▸"
                        onClicked: root.alleProgramme = !root.alleProgramme
                    }

                    PC3.TextField {
                        id: suchfeld
                        Layout.fillWidth: true
                        placeholderText: "Programme und Einstellungen durchsuchen"
                        focus: true
                        onTextChanged: {
                            root.suche = text;
                            liste.currentIndex = text.length > 0 ? 0 : -1;
                        }
                        Keys.onReturnPressed: {
                            if (root.anzeige.length > 0) {
                                root.oeffne(root.anzeige[Math.max(0, liste.currentIndex)].kennung);
                            }
                        }
                        Keys.onDownPressed: liste.incrementCurrentIndex()
                        Keys.onUpPressed: liste.decrementCurrentIndex()
                    }
                }
            }

            // ------------------------------------------------ rechte Spalte (dunkel)
            Rectangle {
                Layout.fillHeight: true
                Layout.fillWidth: true
                Layout.preferredWidth: 38
                Kirigami.Theme.colorSet: Kirigami.Theme.Complementary
                Kirigami.Theme.inherit: false
                color: Kirigami.Theme.backgroundColor
                radius: Kirigami.Units.cornerRadius

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: Kirigami.Units.smallSpacing * 2
                    spacing: 0

                    Repeater {
                        model: root.orte
                        delegate: Loader {
                            required property var modelData
                            Layout.fillWidth: true
                            sourceComponent: modelData.befehl.length > 0 ? eintrag : abstand
                            Component {
                                id: eintrag
                                PC3.ItemDelegate {
                                    text: modelData.name
                                    icon.name: modelData.symbol
                                    onClicked: {
                                        root.ausfuehren(modelData.befehl);
                                        root.expanded = false;
                                    }
                                }
                            }
                            Component {
                                id: abstand
                                Item { implicitHeight: Kirigami.Units.largeSpacing }
                            }
                        }
                    }

                    Item { Layout.fillHeight: true }

                    RowLayout {
                        Layout.fillWidth: true
                        PC3.Button {
                            Layout.fillWidth: true
                            text: "Herunterfahren"
                            icon.name: "system-shutdown"
                            onClicked: root.ausfuehren("dbus-send --session --type=method_call --dest=org.kde.LogoutPrompt /LogoutPrompt org.kde.LogoutPrompt.promptShutDown")
                        }
                        PC3.ToolButton {
                            icon.name: "system-log-out"
                            PC3.ToolTip.text: "Abmelden"
                            PC3.ToolTip.visible: hovered
                            onClicked: root.ausfuehren("dbus-send --session --type=method_call --dest=org.kde.LogoutPrompt /LogoutPrompt org.kde.LogoutPrompt.promptLogout")
                        }
                        PC3.ToolButton {
                            icon.name: "system-lock-screen"
                            PC3.ToolTip.text: "Sperren"
                            PC3.ToolTip.visible: hovered
                            onClicked: {
                                root.ausfuehren("loginctl lock-session");
                                root.expanded = false;
                            }
                        }
                    }
                }
            }
        }
    }
}
