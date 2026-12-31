// Mew Combined: clean top menu bar + floating dock. Own layout.
// Top bar only: cat menu, open apps, clock, AutoMoto, wifi/volume/battery.
// No notifications, clipboard or other unnecessary widgets.
var desktops = desktops();
for (var i = 0; i < desktops.length; i++) {
    desktops[i].wallpaperPlugin = "org.kde.image";
    desktops[i].currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    desktops[i].writeConfig("Image", "file:///usr/share/wallpapers/MewOS/mewos-wallpaper-violet.jpg");
    // Desktop right-click: hide stock toolbox, folder view keeps our
    // service-menu actions (Open Mew Files, Ask AutoMoto, Mew Settings).
    // Plasma limit, honestly: the stock menu frame itself stays, styled
    // Midnight by the colour scheme; its entries are ours where Plasma
    // allows configuration.
    try {
        desktops[i].currentConfigGroup = ["General"];
        desktops[i].writeConfig("showToolbox", false);
        desktops[i].writeConfig("ToolBoxButtonState", "topright");
    } catch (e) {}
}
var old = panels();
for (var i = 0; i < old.length; i++) { old[i].remove(); }

// Top menu bar — clean
var top = new Panel();
top.location = "top"; top.height = 46; top.floating = false;
var kick = top.addWidget("org.kde.plasma.kickoff");
kick.currentConfigGroup = ["General"];
kick.writeConfig("icon", "mew-launcher");
kick.writeConfig("showActionButtonCaptions", false);
kick.writeConfig("favoritesPortedToKAstats", true);
try { kick.writeConfig("favorites", "applications:mew-documents.desktop,applications:mew-visual.desktop,applications:mew-developer.desktop,applications:mew-files.desktop,applications:mew-file-search.desktop,applications:mew-lens.desktop,applications:mewpaw.desktop,applications:mew-web-search.desktop,applications:mew-chat.desktop,applications:mew-media.desktop,applications:automoto.desktop,applications:mew-settings.desktop,applications:mew-backup.desktop,applications:mew-update-centre.desktop,applications:mew-welcome.desktop"); } catch (e) {}
try {
    var appmenu = top.addWidget("org.kde.plasma.appmenu");
    appmenu.currentConfigGroup = ["General"];
    appmenu.writeConfig("compactView", false);
} catch (e) {}
var tasks = top.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", "");
tasks.writeConfig("showOnlyCurrentDesktop", true);
top.addWidget("org.kde.plasma.panelspacer");
var clock = top.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", true);
top.addWidget("org.kde.plasma.panelspacer");
var autoBtn = top.addWidget("org.kde.plasma.icon");
autoBtn.currentConfigGroup = ["General"];
autoBtn.writeConfig("url", "file:///usr/share/applications/automoto.desktop");
autoBtn.writeConfig("icon", "mew-automoto");
var tray = top.addWidget("org.kde.plasma.systemtray");
tray.currentConfigGroup = ["General"];
// Only wifi, volume, battery — nothing else.
tray.writeConfig("shownItems",
    "org.kde.plasma.networkmanagement,org.kde.plasma.volume,org.kde.plasma.battery");
tray.writeConfig("hiddenItems",
    "org.kde.plasma.notifications,org.kde.plasma.clipboard," +
    "org.kde.plasma.devicenotifier,org.kde.plasma.printmanager," +
    "org.kde.plasma.mediacontroller,org.kde.plasma.keyboardlayout," +
    "org.kde.plasma.brightness,org.kde.plasma.bluetooth");

// Bottom floating dock — our apps only, no stock names
var dock = new Panel();
dock.location = "bottom"; dock.height = 70; dock.floating = true;
dock.alignment = "center";
try { dock.lengthMode = "fit"; } catch (e) {}
var dockTasks = dock.addWidget("org.kde.plasma.icontasks");
dockTasks.currentConfigGroup = ["General"];
dockTasks.writeConfig("launchers", "applications:mew-documents.desktop,applications:mew-visual.desktop,applications:mew-developer.desktop,applications:mew-files.desktop,applications:mew-file-search.desktop,applications:mew-lens.desktop,applications:mewpaw.desktop,applications:mew-web-search.desktop,applications:mew-chat.desktop,applications:mew-media.desktop,applications:automoto.desktop,applications:mew-settings.desktop,applications:mew-backup.desktop,applications:mew-update-centre.desktop,applications:mew-welcome.desktop,applications:mew-trash.desktop");
dockTasks.writeConfig("showOnlyCurrentDesktop", false);
print("Mew Combined clean panels created");
