#!/usr/bin/env python3
"""
MRFood — Automated QR Code & Print-Ready Poster Generator (SVG + PNG)
Uses Node.js + template/assets/vendor/qrcode.js + Pillow + Chrome headless.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import tempfile


def generate_qr(project_dir: str, url: str, name_fa: str, brand_en: str, tagline: str = "") -> None:
    out_dir = os.path.join(project_dir, "assets", "qr")
    os.makedirs(out_dir, exist_ok=True)
    qrcode_js = os.path.join(project_dir, "assets", "vendor", "qrcode.js")
    logo_path = os.path.join(project_dir, "assets", "logo", "tordfit-emblem.png")

    with tempfile.TemporaryDirectory() as tmp:
        matrix_json = os.path.join(tmp, "qr-matrix.json")
        js_script = os.path.join(tmp, "make.js")
        with open(js_script, "w", encoding="utf-8") as f:
            f.write(f"""
const fs = require('fs');
const vm = require('vm');
const code = fs.readFileSync({json.dumps(qrcode_js)}, 'utf8');
const sb = {{}};
vm.createContext(sb);
vm.runInContext(code, sb);
const qr = sb.qrcode(0, 'H');
qr.addData({json.dumps(url)}, 'Byte');
qr.make();
const n = qr.getModuleCount();
const q = 4;
const tot = n + q * 2;
let rects = '';
const matrix = [];
for (let r = 0; r < n; r++) {{
  const row = [];
  for (let c = 0; c < n; c++) {{
    const d = qr.isDark(r, c);
    row.push(d ? 1 : 0);
    if (d) rects += `<rect x="${{c+q}}" y="${{r+q}}" width="0.96" height="0.96" rx="0.22" fill="#0b0c10"/>`;
  }}
  matrix.push(row);
}}
const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${{tot}} ${{tot}}" width="1200" height="1200"><rect width="${{tot}}" height="${{tot}}" fill="#ffffff"/>${{rects}}</svg>`;
fs.writeFileSync({json.dumps(os.path.join(out_dir, 'qr.svg'))}, svg, 'utf8');
fs.writeFileSync({json.dumps(matrix_json)}, JSON.stringify({{ n, q, matrix, svg }}), 'utf8');
""")
        subprocess.run(["node", js_script], check=True)

        data = json.load(open(matrix_json, encoding="utf-8"))
        from PIL import Image, ImageDraw

        n, q, matrix = data["n"], data["q"], data["matrix"]
        tot = n + q * 2
        size = 1200
        cell = size / tot
        img = Image.new("RGBA", (size, size), (255, 255, 255, 255))
        draw = ImageDraw.Draw(img)
        for r in range(n):
            for c in range(n):
                if matrix[r][c]:
                    x0, y0 = (c + q) * cell, (r + q) * cell
                    draw.rounded_rectangle([x0, y0, x0 + cell * 0.96, y0 + cell * 0.96], radius=cell * 0.22, fill=(11, 12, 16, 255))
        if os.path.exists(logo_path):
            logo = Image.open(logo_path).convert("RGBA")
            box_s = int(size * 0.21)
            bx = by = (size - box_s) // 2
            pad = int(box_s * 0.14)
            draw.rounded_rectangle([bx, by, bx + box_s, by + box_s], radius=int(box_s * 0.22), fill=(255, 255, 255, 255), outline=(229, 231, 235, 255), width=4)
            logo.thumbnail((box_s - pad * 2, box_s - pad * 2), Image.Resampling.LANCZOS)
            img.alpha_composite(logo, (bx + (box_s - logo.width) // 2, by + (box_s - logo.height) // 2))
        img.convert("RGB").save(os.path.join(out_dir, "qr.png"), "PNG", optimize=True)

        chrome = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
        if os.path.exists(chrome) and os.path.exists(logo_path):
            b64 = base64.b64encode(open(logo_path, "rb").read()).decode("ascii")
            for theme in ("dark", "light"):
                is_dark = theme == "dark"
                html = f"""<!DOCTYPE html><html lang="fa" dir="rtl"><head><meta charset="UTF-8"><style>
                *{{box-sizing:border-box;margin:0;padding:0}}
                html,body{{width:900px;height:1200px;overflow:hidden;font-family:Tahoma,sans-serif}}
                .p{{width:900px;height:1200px;padding:72px 56px;display:flex;flex-direction:column;align-items:center;justify-content:space-between;text-align:center;border:6px solid {'rgba(255,201,60,0.55)' if is_dark else '#111827'};background:{'radial-gradient(circle at 50% 0%,rgba(255,115,0,0.36),transparent 52%),#0b0c12' if is_dark else '#ffffff'};color:{'#fff5df' if is_dark else '#12141a'}}}
                .q{{width:520px;height:520px;padding:26px;border-radius:44px;background:#fff;border:4px solid #e5e7eb;display:grid;place-items:center;position:relative}}
                .q svg{{width:100%;height:100%;display:block}}
                </style></head><body><div class="p">
                <div style="display:flex;flex-direction:column;align-items:center;gap:14px">
                  <img src="data:image/png;base64,{b64}" style="width:160px;height:160px;object-fit:contain"/>
                  <strong dir="ltr" style="font-size:58px;letter-spacing:0.06em">{brand_en}</strong>
                  <span style="font-size:32px;font-weight:700">{name_fa}</span>
                  <small style="font-size:22px;opacity:.75">{tagline}</small>
                </div>
                <div class="q">{data['svg'].replace('width="1200" height="1200"', '')}</div>
                <div style="display:flex;flex-direction:column;gap:10px;align-items:center">
                  <p style="font-size:36px;font-weight:900">برای مشاهده منو اسکن کنید</p>
                  <p style="font-size:22px;opacity:.78">مشاهده عکس، ترکیبات و قیمت‌های به‌روز</p>
                  <span dir="ltr" style="font-size:20px;opacity:.62">{url}</span>
                </div></div></body></html>"""
                hp = os.path.join(tmp, f"poster-{theme}.html")
                open(hp, "w", encoding="utf-8").write(html)
                subprocess.run([
                    chrome, "--headless=new", "--disable-gpu", "--no-sandbox",
                    f"--user-data-dir={os.path.join(tmp, 'chrome')}",
                    "--force-device-scale-factor=2", "--window-size=900,1200", "--hide-scrollbars",
                    f"--screenshot={os.path.join(out_dir, f'poster-{theme}.png')}",
                    f"file:///{hp.replace(os.sep, '/')}",
                ], check=True)
    print("QR_POSTERS_OK:", out_dir)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", required=True)
    parser.add_argument("--url", required=True)
    parser.add_argument("--name-fa", required=True)
    parser.add_argument("--brand-en", required=True)
    parser.add_argument("--tagline", default="")
    args = parser.parse_args()
    generate_qr(args.dir, args.url, args.name_fa, args.brand_en, args.tagline)


if __name__ == "__main__":
    main()
