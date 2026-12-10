import base64
import os

png_path = r"E:\STW_lang\stw_lang\assets\Santosh_TechWorks_Developer_Icon_512.png"
with open(png_path, "rb") as f:
    b64_data = base64.b64encode(f.read()).decode("utf-8")

svg_content = f'''<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 512 512">
  <image href="data:image/png;base64,{b64_data}" width="512" height="512"/>
</svg>'''

os.makedirs(r"E:\STW_lang\build\plugin_src\icons", exist_ok=True)
with open(r"E:\STW_lang\build\plugin_src\icons\stw.svg", "w", encoding="utf-8") as f:
    f.write(svg_content)

print("Generated icons/stw.svg successfully!")
