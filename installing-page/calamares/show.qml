// MewOS Installing page — reads slides.json, own code and words.
// Integration: copy beside branding pack show.qml in the ISO build;
// pack folder (slides.json + media/) ships in the installer image and
// is refreshed from the signed GitHub pack when online (see README).
import QtQuick 2.15
import calamares.slideshow 1.0

Presentation {
    id: presentation
    property var slides: []
    property int current: 0
    property string packDir: "installing-page"

    function loadPack() {
        var xhr = new XMLHttpRequest()
        xhr.open("GET", packDir + "/slides.json", false)
        xhr.send()
        if (xhr.status === 200 || xhr.status === 0) {
            slides = JSON.parse(xhr.responseText).slides
        }
    }
    Component.onCompleted: loadPack()

    Timer {
        interval: slides.length ? slides[current].duration_seconds * 1000 : 7000
        running: slides.length > 1; repeat: true
        onTriggered: current = (current + 1) % slides.length
    }

    Rectangle {
        color: "#0D1117"; anchors.fill: parent
        Image { anchors.fill: parent; source: "wallpaper.jpg"
                fillMode: Image.PreserveAspectCrop; opacity: 0.45 }
        Column {
            anchors.centerIn: parent; spacing: 26; width: parent.width * 0.78
            // Animated asset (WebP/GIF) or still image, crossfaded
            AnimatedImage {
                id: slideMedia; anchors.horizontalCenter: parent.horizontalCenter
                width: parent.width * 0.86; height: width * 0.5
                fillMode: Image.PreserveAspectCrop; playing: true
                source: slides.length ? packDir + "/" + slides[current].media : ""
                Behavior on source { SequentialAnimation {
                    NumberAnimation { target: slideMedia; property: "opacity"; to: 0; duration: 350 }
                    NumberAnimation { target: slideMedia; property: "opacity"; to: 1; duration: 350 } } }
            }
            Text { text: slides.length ? slides[current].title : "Welcome to MewOS"
                   color: "#F3F4F6"; font.pixelSize: 60; font.bold: true
                   anchors.horizontalCenter: parent.horizontalCenter }
            Text { text: slides.length ? slides[current].text : ""
                   color: "#E5E7EB"; font.pixelSize: 32; wrapMode: Text.WordWrap
                   horizontalAlignment: Text.AlignHCenter; width: parent.width }
            // Progress bar + plain status (installer feeds progress value)
            Rectangle { width: parent.width; height: 14; radius: 7; color: "#1F2937"
                Rectangle { width: parent.width * 0.64; height: parent.height
                            radius: 7; color: "#8B5CF6" } }
            Text { text: "Installing MewOS — 64 of 100. You can leave this running."
                   color: "#9CA3AF"; font.pixelSize: 26
                   anchors.horizontalCenter: parent.horizontalCenter }
        }
    }
}
