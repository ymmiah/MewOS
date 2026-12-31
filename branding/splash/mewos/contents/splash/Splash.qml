// MewOS post-login splash — own code, Midnight Line, large text.
import QtQuick

Rectangle {
    id: root
    color: "#0D1117"
    property int stage

    Image {
        anchors.fill: parent
        source: "file:///usr/share/sddm/themes/mewos/wallpaper.jpg"
        fillMode: Image.PreserveAspectCrop
        opacity: 0.55
    }
    Column {
        anchors.centerIn: parent
        spacing: 24
        Image {
            id: cat
            source: "file:///usr/share/sddm/themes/mewos/cat.png"
            width: 190; height: 190
            anchors.horizontalCenter: parent.horizontalCenter
            fillMode: Image.PreserveAspectFit
            SequentialAnimation on y {
                loops: Animation.Infinite
                NumberAnimation { from: 0; to: -18; duration: 650; easing.type: Easing.InOutSine }
                NumberAnimation { from: -18; to: 0; duration: 650; easing.type: Easing.InOutSine }
            }
        }
        Image {
            source: "file:///usr/share/sddm/themes/mewos/wordmark.png"
            width: 460; height: 140
            anchors.horizontalCenter: parent.horizontalCenter
            fillMode: Image.PreserveAspectFit
        }
        Text {
            text: "MewOS by Mewlith"
            color: "#F3F4F6"; font.pixelSize: 34; font.bold: true
            anchors.horizontalCenter: parent.horizontalCenter
        }
        Rectangle {
            width: 560; height: 24; radius: 12; color: "#1F2937"
            anchors.horizontalCenter: parent.horizontalCenter
            Rectangle {
                height: parent.height; radius: 12; color: "#8B5CF6"
                width: Math.max(28, parent.width * Math.min(1, root.stage / 6))
                Behavior on width { NumberAnimation { duration: 350 } }
            }
        }
        Row {
            spacing: 18
            anchors.horizontalCenter: parent.horizontalCenter
            Repeater {
                model: 3
                Rectangle {
                    width: 22; height: 22; radius: 11; color: "#8B5CF6"
                    SequentialAnimation on scale {
                        loops: Animation.Infinite
                        PauseAnimation { duration: index * 180 }
                        NumberAnimation { from: 0.7; to: 1.6; duration: 420; easing.type: Easing.InOutSine }
                        NumberAnimation { from: 1.6; to: 0.7; duration: 420; easing.type: Easing.InOutSine }
                    }
                }
            }
        }
    }
    Text {
        anchors.bottom: parent.bottom; anchors.bottomMargin: 36
        anchors.horizontalCenter: parent.horizontalCenter
        text: "Build. Automate. Evolve."
        color: "#F3F4F6"; opacity: 0.8; font.pixelSize: 26
    }
}
