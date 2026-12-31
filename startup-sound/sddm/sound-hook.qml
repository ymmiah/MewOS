// MewOS SDDM login-screen sound hook.
// Add to the MewOS SDDM theme Main.qml (branding/sddm/mewos/Main.qml):
//   import QtMultimedia
// then place this block inside the root item. It plays the Mew Chime
// once when the login screen appears, so the sound arrives with our
// branding at startup — Plymouth itself is silent on most systems.
//
// Honest limits: needs QtMultimedia in the SDDM greeter and a working
// audio device before login; verify in the VM. If either is missing
// the login screen simply stays silent and the autostart player
// (autostart/mewos-play-startup-sound) plays the chime after sign-in
// instead. A marker file prevents playing twice in one boot.

import QtMultimedia

Item {
    id: mewosStartupSound
    MediaPlayer {
        id: chime
        source: "file:///usr/share/sounds/mewos/stereo/mewos-startup.ogg"
        audioOutput: AudioOutput { volume: 0.8 }
    }
    Component.onCompleted: chime.play()
}
