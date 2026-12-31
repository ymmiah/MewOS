// Mew Combined: top menu bar + floating dock. Own layout, Plasma scripting.
var desktops = desktops();
for (var i = 0; i < desktops.length; i++) {
    desktops[i].wallpaperPlugin = "org.kde.image";
    desktops[i].currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    desktops[i].writeConfig("Image", "file:///usr/share/wallpapers/MewOS/mewos-wallpaper-violet.jpg");
}
// Remove existing panels (config backed up by vm-desktop.sh first)
var old = panels();
for (var i = 0; i < old.length; i++) { old[i].remove(); }

// Top menu bar
var top = new Panel();
top.location = "top"; top.height = 44; top.floating = false;
var kick = top.addWidget("org.kde.plasma.kickoff");
kick.currentConfigGroup = ["General"];
kick.writeConfig("icon", "mewos-cat");
kick.writeConfig("showActionButtonCaptions", false);
var tasks = top.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", "");
top.addWidget("org.kde.plasma.panelspacer");
var clock = top.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", true);
top.addWidget("org.kde.plasma.panelspacer");
var autoBtn = top.addWidget("org.kde.plasma.icon");
autoBtn.currentConfigGroup = ["General"];
autoBtn.writeConfig("url", "file:///usr/share/applications/automoto.desktop");
autoBtn.writeConfig("icon", "mewos-cat");
top.addWidget("org.kde.plasma.systemtray");

// Bottom floating dock
var dock = new Panel();
dock.location = "bottom"; dock.height = 68; dock.floating = true;
dock.alignment = "center";
try { dock.lengthMode = "fit"; } catch (e) {}
var dockTasks = dock.addWidget("org.kde.plasma.icontasks");
dockTasks.currentConfigGroup = ["General"];
dockTasks.writeConfig("launchers",
  "applications:org.kde.dolphin.desktop,applications:mewpaw.desktop," +
  "applications:mew-media.desktop,applications:mew-documents.desktop," +
  "applications:mew-developer.desktop,applications:automoto.desktop," +
  "applications:systemsettings.desktop");
dockTasks.writeConfig("showOnlyCurrentDesktop", false);
var trash = dock.addWidget("org.kde.plasma.trash");
print("Mew Combined panels created");
