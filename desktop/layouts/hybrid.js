
var ds=desktops(); for(var i=0;i<ds.length;i++){ds[i].wallpaperPlugin="org.kde.image";ds[i].currentConfigGroup=["Wallpaper","org.kde.image","General"];ds[i].writeConfig("Image","file:///usr/share/wallpapers/MewOS/mewos-wallpaper-violet.jpg");try{ds[i].currentConfigGroup=["General"];ds[i].writeConfig("showToolbox",false);}catch(e){}}
var old=panels(); for(var i=0;i<old.length;i++) old[i].remove();
function kickoff(p){var k=p.addWidget("org.kde.plasma.kickoff");k.currentConfigGroup=["General"];k.writeConfig("icon","mew-launcher");try{k.writeConfig("favorites","applications:mew-documents.desktop,applications:mew-visual.desktop,applications:mew-developer.desktop,applications:mew-files.desktop,applications:mew-file-search.desktop,applications:mew-lens.desktop,applications:mewpaw.desktop,applications:mew-web-search.desktop,applications:mew-chat.desktop,applications:mew-media.desktop,applications:automoto.desktop,applications:mew-settings.desktop,applications:mew-backup.desktop,applications:mew-update-centre.desktop,applications:mew-welcome.desktop");}catch(e){} return k;}
function tasks(p,launchers){var t=p.addWidget("org.kde.plasma.icontasks");t.currentConfigGroup=["General"];t.writeConfig("launchers",launchers);return t;}
function clock(p){var c=p.addWidget("org.kde.plasma.digitalclock");c.currentConfigGroup=["Appearance"];c.writeConfig("showDate",true);return c;}
function tray(p){var t=p.addWidget("org.kde.plasma.systemtray");t.currentConfigGroup=["General"];t.writeConfig("shownItems","org.kde.plasma.networkmanagement,org.kde.plasma.volume,org.kde.plasma.battery");t.writeConfig("hiddenItems","org.kde.plasma.notifications,org.kde.plasma.clipboard,org.kde.plasma.devicenotifier,org.kde.plasma.printmanager,org.kde.plasma.mediacontroller,org.kde.plasma.keyboardlayout,org.kde.plasma.brightness,org.kde.plasma.bluetooth");return t;}
function automoto(p){var a=p.addWidget("org.kde.plasma.icon");a.currentConfigGroup=["General"];a.writeConfig("url","file:///usr/share/applications/automoto.desktop");a.writeConfig("icon","mew-automoto");return a;}

// Hybrid: Windows + Mac combined, default. Top menu bar + floating dock.
var top=new Panel(); top.location="top"; top.height=46; kickoff(top);
try{top.addWidget("org.kde.plasma.appmenu");}catch(e){}
tasks(top,""); top.addWidget("org.kde.plasma.panelspacer"); clock(top); top.addWidget("org.kde.plasma.panelspacer"); automoto(top); tray(top);
var dock=new Panel(); dock.location="bottom"; dock.height=70; dock.floating=true; dock.alignment="center"; try{dock.lengthMode="fit";}catch(e){}
tasks(dock,"applications:mew-documents.desktop,applications:mew-visual.desktop,applications:mew-developer.desktop,applications:mew-files.desktop,applications:mew-file-search.desktop,applications:mew-lens.desktop,applications:mewpaw.desktop,applications:mew-web-search.desktop,applications:mew-chat.desktop,applications:mew-media.desktop,applications:automoto.desktop,applications:mew-settings.desktop,applications:mew-backup.desktop,applications:mew-update-centre.desktop,applications:mew-welcome.desktop,applications:mew-trash.desktop");
print("MewOS Hybrid layout");
