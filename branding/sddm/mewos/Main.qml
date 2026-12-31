// MewOS SDDM login theme — own code, Midnight Line, large text.
// Qt6 compatible: unversioned imports, no extra greeter components.
import QtQuick
import QtQuick.Controls

Rectangle {
    id: root
    width: 1920; height: 1080
    color: "#0D1117"
    property int sessionIndex: (typeof sessionModel !== "undefined" && sessionModel)
                               ? sessionModel.lastIndex : 0

    function friendlySessionName(name) {
        var n = (name || "").toString()
        var lower = n.toLowerCase()
        if (lower.indexOf("x11") !== -1)
            return "Mew Combined (X11)"
        if (lower.indexOf("plasma") !== -1 || lower.indexOf("wayland") !== -1
                || lower.indexOf("kde") !== -1 || lower.indexOf("ubuntu") !== -1
                || lower.indexOf("kubuntu") !== -1 || n === "")
            return "Mew Combined"
        return n
    }

    function doLogin() {
        if (typeof sddm !== "undefined" && sddm)
            sddm.login(userField.text, passwordField.text, root.sessionIndex)
    }

    Image {
        anchors.fill: parent
        source: "wallpaper.jpg"
        fillMode: Image.PreserveAspectCrop
    }
    Rectangle { anchors.fill: parent; color: "#0D1117"; opacity: 0.35 }

    Column {
        anchors.centerIn: parent
        spacing: 18
        width: 560

        Image {
            source: "wordmark.png"; width: 400; height: 112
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
            placeholderTextColor: "#9CA3AF"
            leftPadding: 24; rightPadding: 24
            text: (typeof userModel !== "undefined" && userModel && userModel.lastUser)
                  ? userModel.lastUser : ""
            font.pixelSize: 28; color: "#F3F4F6"
            background: Rectangle { radius: 20; color: "#141926"; border.color: "#8B5CF6"; border.width: 2 }
            Keys.onReturnPressed: passwordField.forceActiveFocus()
        }
        TextField {
            id: passwordField
            width: parent.width; height: 72
            placeholderText: "Password"
            placeholderTextColor: "#9CA3AF"
            leftPadding: 24; rightPadding: 24
            echoMode: TextInput.Password
            font.pixelSize: 28; color: "#F3F4F6"
            background: Rectangle { radius: 20; color: "#141926"; border.color: "#8B5CF6"; border.width: 2 }
            Keys.onReturnPressed: root.doLogin()
        }
        Button {
            width: parent.width; height: 76
            text: "Log in"
            font.pixelSize: 30; font.bold: true
            background: Rectangle { radius: 38; color: "#8B5CF6" }
            contentItem: Text { text: parent.text; color: "white"; font: parent.font
                                horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
            onClicked: root.doLogin()
        }
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 18
            ComboBox {
                id: sessionBox
                visible: false
                width: 0; height: 0
                model: (typeof sessionModel !== "undefined") ? sessionModel : null
                textRole: "name"
                currentIndex: root.sessionIndex
                font.pixelSize: 24
                onCurrentIndexChanged: root.sessionIndex = currentIndex
                contentItem: Text {
                    text: root.friendlySessionName(sessionBox.displayText); color: "#F3F4F6"
                    font: sessionBox.font; leftPadding: 20
                    verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight
                }
                indicator: Text {
                    text: "\u25BE"; color: "#C4B5FD"; font.pixelSize: 24
                    anchors.right: parent.right; anchors.rightMargin: 16
                    anchors.verticalCenter: parent.verticalCenter
                }
                background: Rectangle {
                    radius: 18; color: "#141926"
                    border.color: "#8B5CF6"; border.width: 2
                }
                delegate: ItemDelegate {
                    width: sessionBox.width; height: 56
                    contentItem: Text {
                        text: root.friendlySessionName(model.name ? model.name : modelData)
                        color: "#F3F4F6"; font.pixelSize: 24; leftPadding: 20
                        verticalAlignment: Text.AlignVCenter
                    }
                    background: Rectangle { color: highlighted ? "#8B5CF6" : "#141926" }
                    highlighted: sessionBox.highlightedIndex === index
                }
                popup: Popup {
                    y: sessionBox.height + 6; width: sessionBox.width
                    padding: 6
                    contentItem: ListView {
                        clip: true; implicitHeight: contentHeight
                        model: sessionBox.popup.visible ? sessionBox.delegateModel : null
                        currentIndex: sessionBox.highlightedIndex
                    }
                    background: Rectangle {
                        radius: 18; color: "#141926"
                        border.color: "#8B5CF6"; border.width: 2
                    }
                }
            }
            Button {
                text: "Restart"; height: 60; font.pixelSize: 24
                leftPadding: 24; rightPadding: 24
                background: Rectangle {
                    radius: 18; color: "#141926"
                    border.color: "#8B5CF6"; border.width: 2
                }
                contentItem: Text {
                    text: parent.text; color: "#F3F4F6"; font: parent.font
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
                onClicked: { if (typeof sddm !== "undefined" && sddm) sddm.reboot() }
            }
            Button {
                text: "Shut down"; height: 60; font.pixelSize: 24
                leftPadding: 24; rightPadding: 24
                background: Rectangle {
                    radius: 18; color: "#141926"
                    border.color: "#8B5CF6"; border.width: 2
                }
                contentItem: Text {
                    text: parent.text; color: "#F3F4F6"; font: parent.font
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
                onClicked: { if (typeof sddm !== "undefined" && sddm) sddm.powerOff() }
            }
        }
        Text {
            id: errorText; color: "#FCA5A5"; font.pixelSize: 24
            anchors.horizontalCenter: parent.horizontalCenter
        }
    }
    Text {
        anchors.bottom: parent.bottom; anchors.bottomMargin: 28
        anchors.horizontalCenter: parent.horizontalCenter
        text: "MewOS by Mewlith — Build. Automate. Evolve."
        color: "#F3F4F6"; opacity: 0.75; font.pixelSize: 24
    }
    Connections {
        target: (typeof sddm !== "undefined") ? sddm : null
        function onLoginFailed() {
            errorText.text = "Login failed. Check the password and try again."
            passwordField.text = ""
            passwordField.forceActiveFocus()
        }
    }
    Component.onCompleted: {
        var mewIndex = sessionBox.find("Mew Combined")
        if (mewIndex >= 0)
            sessionBox.currentIndex = mewIndex
        passwordField.forceActiveFocus()
    }
}
