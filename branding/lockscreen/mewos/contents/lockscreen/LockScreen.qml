import QtQuick
import QtQuick.Controls
// MewOS lock screen: ours only, one logo, large text, no stock naming.
Rectangle {
    id: root
    color: "#0D1117"
    property var authenticator: null
    Image { anchors.fill: parent; source: "file:///usr/share/sddm/themes/mewos/wallpaper.jpg"; fillMode: Image.PreserveAspectCrop; opacity: 0.9 }
    Column {
        anchors.centerIn: parent; spacing: 18; width: Math.min(parent.width * 0.8, 520)
        Image { anchors.horizontalCenter: parent.horizontalCenter; source: "file:///usr/share/sddm/themes/mewos/wordmark.png"; width: 400; height: 112; fillMode: Image.PreserveAspectFit }
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: "Welcome back"; color: "#F3F4F6"; font.pixelSize: 34; font.bold: true }
        Text { id: clock; anchors.horizontalCenter: parent.horizontalCenter; color: "#F3F4F6"; font.pixelSize: 22
               text: Qt.formatDateTime(new Date(), "dddd d MMMM  hh:mm") }
        TextField { id: password; width: parent.width; height: 56; echoMode: TextInput.Password
                    placeholderText: "Password"; font.pixelSize: 20; color: "#F3F4F6"; placeholderTextColor: "#9CA3AF"
                    background: Rectangle { radius: 18; color: "#141926"; border.color: "#8B5CF6"; border.width: 2 }
                    onAccepted: unlockBtn.clicked() }
        Button { id: unlockBtn; width: parent.width; height: 56; text: "Unlock"
                 font.pixelSize: 20; font.bold: true
                 background: Rectangle { radius: 18; color: "#8B5CF6" }
                 contentItem: Text { text: unlockBtn.text; color: "white"; font: unlockBtn.font; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                 onClicked: { if (root.authenticator) root.authenticator.respond(password.text) } }
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: "MewOS by Mewlith — Build. Automate. Evolve."; color: "#D1D5DB"; font.pixelSize: 16 }
    }
    Timer { interval: 1000; running: true; repeat: true; onTriggered: clock.text = Qt.formatDateTime(new Date(), "dddd d MMMM  hh:mm") }
}
