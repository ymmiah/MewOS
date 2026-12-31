// MewOS installer slideshow — own code and words, animated.
import QtQuick 2.15
import calamares.slideshow 1.0

Presentation {
    id: presentation
    Timer { interval: 6000; running: true; repeat: true; onTriggered: presentation.goToNextSlide() }

        Rectangle {
            color: "#0D1117"
            Image { anchors.fill: parent; source: "wallpaper.jpg"; fillMode: Image.PreserveAspectCrop; opacity: 0.55 }
            Column {
                anchors.centerIn: parent; spacing: 28; width: parent.width * 0.72
                Image { source: "logo.png"; width: 200; height: 200; anchors.horizontalCenter: parent.horizontalCenter
                         fillMode: Image.PreserveAspectFit
                         SequentialAnimation on y { loops: Animation.Infinite
                             NumberAnimation { from: 0; to: -10; duration: 1500; easing.type: Easing.InOutSine }
                             NumberAnimation { from: -10; to: 0; duration: 1500; easing.type: Easing.InOutSine } } }
                Text { text: "Welcome to MewOS"; color: "#F3F4F6"; font.pixelSize: 64; font.bold: true
                        anchors.horizontalCenter: parent.horizontalCenter }
                Text { text: "The best of Mac and Windows, our way — with Mewlith AI built in, not bolted on."; color: "#E5E7EB"; font.pixelSize: 34; wrapMode: Text.WordWrap
                        horizontalAlignment: Text.AlignHCenter; width: parent.width }
            }
        }
        Rectangle {
            color: "#0D1117"
            Image { anchors.fill: parent; source: "wallpaper.jpg"; fillMode: Image.PreserveAspectCrop; opacity: 0.55 }
            Column {
                anchors.centerIn: parent; spacing: 28; width: parent.width * 0.72
                Image { source: "logo.png"; width: 200; height: 200; anchors.horizontalCenter: parent.horizontalCenter
                         fillMode: Image.PreserveAspectFit
                         SequentialAnimation on y { loops: Animation.Infinite
                             NumberAnimation { from: 0; to: -10; duration: 1500; easing.type: Easing.InOutSine }
                             NumberAnimation { from: -10; to: 0; duration: 1500; easing.type: Easing.InOutSine } } }
                Text { text: "AutoMoto built in"; color: "#F3F4F6"; font.pixelSize: 64; font.bold: true
                        anchors.horizontalCenter: parent.horizontalCenter }
                Text { text: "Your assistant does full tasks by voice or typing: edit, build, organise. You approve anything that sends, pays or deletes."; color: "#E5E7EB"; font.pixelSize: 34; wrapMode: Text.WordWrap
                        horizontalAlignment: Text.AlignHCenter; width: parent.width }
            }
        }
        Rectangle {
            color: "#0D1117"
            Image { anchors.fill: parent; source: "wallpaper.jpg"; fillMode: Image.PreserveAspectCrop; opacity: 0.55 }
            Column {
                anchors.centerIn: parent; spacing: 28; width: parent.width * 0.72
                Image { source: "logo.png"; width: 200; height: 200; anchors.horizontalCenter: parent.horizontalCenter
                         fillMode: Image.PreserveAspectFit
                         SequentialAnimation on y { loops: Animation.Infinite
                             NumberAnimation { from: 0; to: -10; duration: 1500; easing.type: Easing.InOutSine }
                             NumberAnimation { from: -10; to: 0; duration: 1500; easing.type: Easing.InOutSine } } }
                Text { text: "Your apps, side by side"; color: "#F3F4F6"; font.pixelSize: 64; font.bold: true
                        anchors.horizontalCenter: parent.horizontalCenter }
                Text { text: "Linux, Windows and many Mac apps on one desktop. We only claim what we have proven, with exact counts."; color: "#E5E7EB"; font.pixelSize: 34; wrapMode: Text.WordWrap
                        horizontalAlignment: Text.AlignHCenter; width: parent.width }
            }
        }
        Rectangle {
            color: "#0D1117"
            Image { anchors.fill: parent; source: "wallpaper.jpg"; fillMode: Image.PreserveAspectCrop; opacity: 0.55 }
            Column {
                anchors.centerIn: parent; spacing: 28; width: parent.width * 0.72
                Image { source: "logo.png"; width: 200; height: 200; anchors.horizontalCenter: parent.horizontalCenter
                         fillMode: Image.PreserveAspectFit
                         SequentialAnimation on y { loops: Animation.Infinite
                             NumberAnimation { from: 0; to: -10; duration: 1500; easing.type: Easing.InOutSine }
                             NumberAnimation { from: -10; to: 0; duration: 1500; easing.type: Easing.InOutSine } } }
                Text { text: "Updates that respect you"; color: "#F3F4F6"; font.pixelSize: 64; font.bold: true
                        anchors.horizontalCenter: parent.horizontalCenter }
                Text { text: "Each part updates alone, same version everywhere, same day. Rollback if anything fails. No forced restarts."; color: "#E5E7EB"; font.pixelSize: 34; wrapMode: Text.WordWrap
                        horizontalAlignment: Text.AlignHCenter; width: parent.width }
            }
        }
}
