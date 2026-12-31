// MewOS post-login splash — professional minimal: wordmark fade only.
// No loading bar, no dots, no wallpaper overlay.
import QtQuick
Rectangle {
    id: root
    color: "#0D1117"
    property int stage
    Image {
        anchors.centerIn: parent
        source: "file:///usr/share/sddm/themes/mewos/wordmark.png"
        width: 520; height: 159
        fillMode: Image.PreserveAspectFit
        opacity: 0
        Component.onCompleted: opacity = 1
        Behavior on opacity { NumberAnimation { duration: 300; easing.type: Easing.OutCubic } }
    }
}
