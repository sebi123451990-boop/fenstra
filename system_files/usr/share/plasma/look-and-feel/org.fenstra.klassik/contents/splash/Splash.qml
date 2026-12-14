/*
 * Fenstra – Anmelde-Übergang (wird nach dem Anmelden gezeigt, bis der Desktop bereit ist).
 */
import QtQuick

Rectangle {
    id: root
    property int stage
    property int takt: 0

    gradient: Gradient {
        GradientStop { position: 0.0; color: "#0b3d78" }
        GradientStop { position: 1.0; color: "#031630" }
    }

    Image {
        id: logo
        source: "images/fenstra-logo.png"
        anchors.centerIn: parent
        anchors.verticalCenterOffset: -height * 0.2
        opacity: root.stage > 0 ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 500; easing.type: Easing.InOutQuad } }
    }

    Row {
        anchors.top: logo.bottom
        anchors.topMargin: 40
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 12
        Repeater {
            model: 5
            Rectangle {
                required property int index
                width: 10; height: 10; radius: 5
                color: "#8cd9ff"
                opacity: index === root.takt % 5 ? 1.0 : 0.3
            }
        }
    }

    Text {
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 48
        anchors.horizontalCenter: parent.horizontalCenter
        text: "Willkommen"
        color: "#d8ecff"
        font.pixelSize: 22
        font.family: "Poppins"
        opacity: 0.85
    }

    Timer {
        interval: 180; running: true; repeat: true
        onTriggered: root.takt++
    }
}
