import os
import shutil

src = r"D:\Py Codes\TordFit"
dst = r"D:\Py Codes\MRFood\template"
os.makedirs(dst, exist_ok=True)

skip_top = {".git", ".env", ".env.local", ".vercel", "__pycache__", "TEMPLATE_PLAYBOOK.md"}
for item in os.listdir(src):
    if item in skip_top:
        continue
    sp = os.path.join(src, item)
    dp = os.path.join(dst, item)
    if os.path.isdir(sp):
        if os.path.exists(dp):
            continue
        def _ign(s, ns):
            b = os.path.basename(s)
            if b == "assets":
                return {"qr"}
            if b == "images":
                return {"snappfood", "studio", "uploads"}
            if b == "scripts":
                return {"extract_snappfood_restaurant.py", "create_restaurant_site.py"}
            return {"__pycache__"}
        shutil.copytree(sp, dp, ignore=_ign)
    else:
        shutil.copy2(sp, dp)

os.makedirs(os.path.join(dst, "assets", "images", "snappfood"), exist_ok=True)
os.makedirs(os.path.join(dst, "assets", "qr"), exist_ok=True)
print("TEMPLATE_COPIED_OK:", sorted(os.listdir(dst)))
