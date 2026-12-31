// MewOS SDDM login theme — own code, Midnight Line, large text.
import QtQuick 2.15
import QtQuick.Controls 2.15
import SddmComponents 2.0

Rectangle {
    id: root
    width: 1920; height: 1080
    color: "#0D1117"
    property int sessionIndex: sessionModel.lastIndex

    Image {
        anchors.fill: parent
        source: "wallpaper.jpg"
        fillMode: Image.PreserveAspectCrop
    }
    Rectangle { anchors.fill: parent; color: "#0D1117"; opacity: 0.35 }

    Column {
        anchors.centerIn: parent
        spacing: 26
        width: 560

        Image {
            source: "cat.png"; width: 180; height: 180
            anchors.horizontalCenter: parent.horizontalCenter
            fillMode: Image.PreserveAspectFit
            SequentialAnimation on y {
                loops: Animation.Infinite
                NumberAnimation { from: 0; to: -8; duration: 1600; easing.type: Easing.InOutSine }
                NumberAnimation { from: -8; to: 0; duration: 1600; easing.type: Easing.InOutSine }
            }
        }
        Image {
            source: "wordmark.png"; width: 420; height: 128
            anchors.horizontalCenter: parent.horizontalCenter
            fillMode: Image.PreserveAspectFit
        }
        Text {
            text: "Welcome back"
            color: "#F3F4F6"; font.pixelSize: 40; font.bold: true
            anchors.horizontalCenter: parent.horizontalCenter
        }
        TextField {
            id: userField
            width: parent.width; height: 72
            placeholderText: "User name"
            text: userModel.lastUser
            font.pixelSize: 28; color: "#F3F4F6"
            background: Rectangle { radius: 20; color: "#141926"; border.color: "#8B5CF6"; border.width: 2 }
            Keys.onReturnPressed: passwordField.focus = true
        }
        TextField {
            id: passwordField
            width: parent.width; height: 72
            placeholderText: "Password"
            echoMode: TextInput.Password
            font.pixelSize: 28; color: "#F3F4F6"
            background: Rectangle { radius: 20; color: "#141926"; border.color: "#8B5CF6"; border.width: 2 }
            Keys.onReturnPressed: sddm.login(userField.text, passwordField.text, root.sessionIndex)
        }
        Button {
            width: parent.width; height: 76
            text: "Log in"
            font.pixelSize: 30; font.bold: true
            background: Rectangle { radius: 38; color: "#8B5CF6" }
            contentItem: Text { text: parent.text; color: "white"; font: parent.font
                                horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
            onClicked: sddm.login(userField.text, passwordField.text, root.sessionIndex)
        }
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 18
            ComboBox {
                id: sessionBox
                width: 300; height: 60
                model: sessionModel; textRole: "name"
                currentIndex: sessionModel.lastIndex
                font.pixelSize: 24
                onCurrentIndexChanged: root.sessionIndex = currentIndex
            }
            Button { text: "Restart"; height: 60; font.pixelSize: 24; onClicked: sddm.reboot() }
            Button { text: "Shut down"; height: 60; font.pixelSize: 24; onClicked: sddm.powerOff() }
        }
        Text {
            id: errorText; color: "#FCA5A5"; font.pixelSize: 24
            anchors.horizontalCenter: parent.horizontalCenter
        }
    }
    Text {
        anchors.bottom: parent.bottom; anchors.bottomMargin: 36
        anchors.horizontalCenter: parent.horizontalCenter
        text: "MewOS by Mewlith — Build. Automate. Evolve."
        color: "#F3F4F6"; opacity: 0.75; font.pixelSize: 24
    }
    Connections {
        target: sddm
        function onLoginFailed() { errorText.text = "Login failed. Check the password and try again."; passwordField.text = "" }
    }
    Component.onCompleted: passwordField.focus = true
}
