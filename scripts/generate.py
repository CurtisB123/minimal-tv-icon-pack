import json,re,sys,shutil,hashlib,zipfile,io
from pathlib import Path
import xml.etree.ElementTree as E
from PIL import Image
up=Path(sys.argv[1]); version=int(sys.argv[2])
mapping=json.loads(Path("mappings.json").read_text())
# Import the device export without changing the original banner composition.
archive=Path("native-tv-banners.zip")
friendly={
"com.android.tv.settings":"settings","com.android.vending":"google_play_store",
"com.neilturner.aerialviews":"aerial_views","com.overdevs.at4k":"at4k",
"com.rfmarcos.sofadrop":"sofadrop","com.ubnt.unifi.protect":"unifi_protect",
"io.gh.reisxd.tizentube.cobalt":"tizentube","tv.projectivy.plugin.wallpaperprovider.overflight":"overflight",
"com.alphainventor.filemanager":"file_manager","com.github.razenfr.xtratv":"xtraplus",
"com.klevico.monet":"monet","com.myiptvonline.implayer":"implayer",
"com.nuvio.tv.test":"nuvio_arc","com.windscribe.vpn":"windscribe","com.wolf.arlscr":"screensaver_manager"}
def norm(s): return re.sub("[^a-z0-9]","",s.lower())
extensions={".png",".webp",".jpg",".jpeg"}
updir=up/"icons/solid/3840x2160"
upstream={norm(p.stem):p for p in sorted(updir.iterdir()) if p.suffix.lower() in extensions}
if not upstream: raise ValueError("Missing upstream 4K artwork")
custom={norm(p.stem):p for p in sorted(Path("custom-icons/solid").glob("*")) if p.suffix.lower() in extensions}
selected={**upstream,**custom}
candidates={
"com.android.tv.settings":["settings","androidtvsettings"],
"com.android.vending":["googleplaystore","googleplay","playstore"],
"io.gh.reisxd.tizentube.cobalt":["tizentube","youtube"],
"com.nuvio.tv.test":["nuvioarc","nuvio"],
"com.alphainventor.filemanager":["filemanagerplus","filemanager"],
"com.github.razenfr.xtratv":["xtraplus","xtra"],
"tv.projectivy.plugin.wallpaperprovider.overflight":["overflight","projectivywallpaperoverflight"],
}
coverage=[]
if archive.is_file():
    dest=Path("native-fallback");dest.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        exported=json.loads(z.read("mappings.json"))
        if not exported: raise ValueError("Empty native mapping")
        packages={alias.split("/")[0] for aliases in exported.values() for alias in aliases}
        mapping={k:[a for a in v if a.split("/")[0] not in packages] for k,v in mapping.items()}
        for key,aliases in exported.items():
            if not re.fullmatch("[a-z0-9_]+",key) or not aliases: raise ValueError("Invalid export key")
            pkg=aliases[0].split("/")[0]
            name=friendly.get(pkg,key)
            keys=list(dict.fromkeys([norm(name)]+candidates.get(pkg,[])))
            match=next((k for k in keys if k in custom),None)
            source="custom"
            if match is None:
                match=next((k for k in keys if k in upstream),None)
                source="upstream"
            if match is None:
                match=norm(name)
                if match in selected: match=norm(key)
                info=z.getinfo("banners/"+key+".png")
                if info.file_size>50_000_000: raise ValueError("Oversized banner")
                with Image.open(io.BytesIO(z.read(info))) as im:
                    if im.size!=(3840,2160): raise ValueError("Invalid native banner dimensions")
                    path=dest/(name+".webp")
                    im.convert("RGBA").save(path,lossless=True,method=4)
                selected[match]=path
                source="native fallback"
            expanded=list(aliases)
            for alias in aliases:
                if "/" in alias:
                    p,activity=alias.split("/",1)
                    if activity.startswith(p+"."): expanded.append(p+"/."+activity[len(p)+1:])
            mapping[match]=list(dict.fromkeys(mapping.get(match,[])+expanded))
            coverage.append({"package":pkg,"artwork":selected[match].name,"source":source})
    print(json.dumps(coverage,indent=2))
Path("artwork-report.json").write_text(json.dumps(coverage,indent=2))
for style in ("solid",):
    project=Path("generated")/style
    src=project/"app/src/main"
    draw=src/"res/drawable-nodpi"
    draw.mkdir(parents=True,exist_ok=True)
    (src/"res/xml").mkdir(parents=True,exist_ok=True)
    (src/"assets").mkdir(parents=True,exist_ok=True)
    filters=E.Element("resources"); catalog=E.Element("resources")
    custom=Path("custom-icons")/style
    files=[selected[k] for k in sorted(selected)]
    # Native banner scanner can run without bundled artwork.
    used=set(); names=[]
    for p in files:
        key=re.sub("[^a-z0-9]","",p.stem.lower())
        name="icon_"+re.sub("[^a-z0-9]+","_",p.stem.lower()).strip("_")
        if name in names: name += "_"+hashlib.sha256(p.name.encode()).hexdigest()[:8]
        names.append(name)
        with Image.open(p) as im:
            if im.size != (3840,2160): raise ValueError(f"Unexpected 4K dimensions: {p}: {im.size}")
            im.convert("RGBA").save(draw/(name+".webp"),lossless=True,method=4)
        E.SubElement(catalog,"item",drawable=name)
        for component in mapping.get(key,[]):
            package=component.split("/",1)[0]
            aliases=[package] if "/" not in component else ["ComponentInfo{"+component+"}",component,package]
            for alias in aliases:
                if alias in used: continue
                used.add(alias)
                E.SubElement(filters,"item",component=alias,drawable=name)
        if key not in mapping: print("Unmapped icon:",p.name)
    for filename,tree in (("appfilter.xml",filters),("drawable.xml",catalog)):
        target=src/"res/xml"/filename
        E.ElementTree(tree).write(target,encoding="utf-8",xml_declaration=True)
        shutil.copyfile(target,src/"assets"/filename)
    shutil.copyfile(up/"LICENSE",src/"assets/UPSTREAM-LICENSE.txt")
    (src/"assets/ATTRIBUTION.txt").write_text("Artwork from Mortisshadow/minimal-tv-icons; custom overrides and original Android TV banner fallbacks. Logos belong to their respective owners.")
    from PIL import ImageDraw
    brand=Image.new("RGB",(640,360),"#101827")
    d=ImageDraw.Draw(brand)
    for x,y in ((210,85),(335,85),(210,195),(335,195)):
        d.rounded_rectangle((x,y,x+95,y+80),radius=14,fill="#77B9EF")
    brand.save(draw/"pack_brand.png")
    pkg="com.curtisb123.minimaltvicons."+style
    label="Android TV Icons 4K"
    (project/"settings.gradle").write_text("pluginManagement { repositories { google(); mavenCentral(); gradlePluginPortal() } }\ndependencyResolutionManagement { repositories { google(); mavenCentral() } }\nrootProject.name='MinimalTVIcons'\ninclude ':app'\n")
    (project/"app/build.gradle").write_text(f"""plugins {{ id 'com.android.application' version '8.7.3' }}
android {{
 namespace '{pkg}'
 compileSdk 35
 defaultConfig {{
  applicationId '{pkg}'
  minSdk 21
  targetSdk 35
  versionCode {version}
  versionName '1.0.{version}'
 }}
 signingConfigs {{
  release {{
   storeFile file(System.getenv('KEYSTORE_PATH'))
   storePassword System.getenv('KEYSTORE_PASSWORD')
   keyAlias System.getenv('KEY_ALIAS')
   keyPassword System.getenv('KEY_PASSWORD')
  }}
 }}
 buildTypes {{ release {{ signingConfig signingConfigs.release }} }}
}}
""")
    (src/"AndroidManifest.xml").write_text(f"""<manifest xmlns:android="http://schemas.android.com/apk/res/android">
<uses-feature android:name="android.hardware.touchscreen" android:required="false"/>
<uses-permission android:name="android.permission.INTERNET"/>
<uses-permission android:name="android.permission.WRITE_EXTERNAL_STORAGE" android:maxSdkVersion="28"/>
<uses-permission android:name="android.permission.ACCESS_NETWORK_STATE"/>
<uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES"/>
<uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED"/>
<uses-permission android:name="android.permission.POST_NOTIFICATIONS"/>
<queries>
<intent><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LEANBACK_LAUNCHER"/></intent>
<intent><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent>
</queries>
<application android:label="{label}" android:icon="@drawable/pack_brand" android:banner="@drawable/pack_brand" android:allowBackup="false">
<provider android:name=".UpdateProvider" android:authorities="{pkg}.updates" android:exported="false" android:grantUriPermissions="true"/>
<service android:name=".UpdateJob" android:permission="android.permission.BIND_JOB_SERVICE" android:exported="true"/>
<activity android:name=".PackActivity" android:exported="true">
<intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LEANBACK_LAUNCHER"/></intent-filter>
<intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter>

<intent-filter><action android:name="org.adw.launcher.THEMES"/><category android:name="android.intent.category.DEFAULT"/></intent-filter>
</activity>
<activity android:name=".BannerPicker" android:exported="true" android:label="Original 4K TV banners">
<intent-filter><action android:name="com.spocky.projengmenu.icons.ACTION_PICK_ICON"/><category android:name="android.intent.category.DEFAULT"/></intent-filter>
<intent-filter><action android:name="android.intent.action.GET_CONTENT"/><category android:name="android.intent.category.DEFAULT"/><category android:name="android.intent.category.OPENABLE"/><data android:mimeType="image/*"/></intent-filter>
<intent-filter><action android:name="android.intent.action.PICK"/><category android:name="android.intent.category.DEFAULT"/><data android:mimeType="image/*"/></intent-filter>
</activity></application></manifest>""")
    java=src/"java"/Path(*pkg.split("."))
    java.mkdir(parents=True,exist_ok=True)
    for template in Path("templates").glob("*.java"):
        content=template.read_text().replace("PACK_PACKAGE",pkg).replace("PACK_STYLE",style).replace("PACK_COUNT",str(len(files)))
        (java/template.name).write_text(content)
    print(style,len(files),"icons,",len(used),"mapped activities")
