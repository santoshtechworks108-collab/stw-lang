import subprocess
import glob
import os
import zipfile
import shutil

javac_path = r"C:\Program Files\Android\Android Studio\jbr\bin\javac.exe"
lib_dir = r"C:\Program Files\Android\Android Studio\lib"
cp = ";".join(glob.glob(os.path.join(lib_dir, "*.jar")))
src_dir = r"E:\STW_lang\build\plugin_src"
out_dir = r"E:\STW_lang\build\plugin_classes"

if os.path.exists(out_dir):
    shutil.rmtree(out_dir)
os.makedirs(out_dir, exist_ok=True)

java_files = [
    os.path.join(src_dir, "com", "stw", "lang", "STWLanguage.java"),
    os.path.join(src_dir, "com", "stw", "lang", "STWFileType.java")
]

cmd = [javac_path, "-cp", cp, "-d", out_dir] + java_files
print("Compiling Java plugin with JBR javac...")
res = subprocess.run(cmd, capture_output=True, text=True)
if res.returncode != 0:
    print("Error during compilation:", res.stderr)
else:
    print("Compilation successful!")

    # Copy icons to icons/
    icon_dest_dir = os.path.join(out_dir, "icons")
    os.makedirs(icon_dest_dir, exist_ok=True)
    if os.path.exists(os.path.join(src_dir, "icons", "stw.svg")):
        shutil.copy(os.path.join(src_dir, "icons", "stw.svg"), os.path.join(icon_dest_dir, "stw.svg"))
    shutil.copy(r"E:\STW_lang\stw_lang\assets\stw_icon_16.png", os.path.join(icon_dest_dir, "stw_icon_16.png"))

    # Copy META-INF/plugin.xml
    meta_dest = os.path.join(out_dir, "META-INF")
    os.makedirs(meta_dest, exist_ok=True)
    shutil.copy(os.path.join(src_dir, "META-INF", "plugin.xml"), os.path.join(meta_dest, "plugin.xml"))

    # Build stw-plugin-v2.jar
    plugin_dir = r"C:\Users\Santosh\AppData\Roaming\Google\AndroidStudio2026.2.1\plugins\STWLang\lib"
    os.makedirs(plugin_dir, exist_ok=True)
    jar_path = os.path.join(plugin_dir, "stw-plugin-v2.jar")

    with zipfile.ZipFile(jar_path, "w", zipfile.ZIP_DEFLATED) as jar:
        for root, dirs, files in os.walk(out_dir):
            for file in files:
                abs_path = os.path.join(root, file)
                rel_path = os.path.relpath(abs_path, out_dir)
                jar.write(abs_path, rel_path)

    print("Built plugin JAR successfully at:", jar_path)
