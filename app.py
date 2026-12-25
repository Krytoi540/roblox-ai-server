from flask import Flask, request, jsonify
import requests
from PIL import Image, ImageEnhance
from io import BytesIO
import urllib.parse
import re

app = Flask(__name__)

def host(parts):
    return "".join(parts)

@app.route('/search')
def search_image():
    query = request.args.get('q', 'cute cat')
    size = int(request.args.get('size', 96))
    size = max(16, min(size, 128))
    urls = []
    errors = []

    try:
        q_enc = urllib.parse.quote(query)
        bing_async = "https://www." + host(["bing", ".", "com"]) + f"/images/async?q={q_enc}&first=1&count=10&mmasync=1"
        r = requests.get(
            bing_async,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9"
            },
            timeout=6
        )
        found = re.findall(r'murl&quot;:&quot;(https?://[^&]+?)&quot;', r.text)
        if not found:
            found = re.findall(r'"murl":"(https?://[^"]+?)"', r.text)
        urls.extend(found[:8])
    except Exception as e:
        errors.append(f"bing_async_err:{e}")

    if not urls:
        try:
            q_enc = urllib.parse.quote(query)
            bing_url = "https://www." + host(["bing", ".", "com"]) + f"/images/search?q={q_enc}&form=HDRSC2"
            r = requests.get(
                bing_url,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                    "Accept-Language": "en-US,en;q=0.9"
                },
                timeout=6
            )
            found = re.findall(r'murl&quot;:&quot;(https?://[^&]+?)&quot;', r.text)
            if not found:
                found = re.findall(r'"murl":"(https?://[^"]+?)"', r.text)
            urls.extend(found[:8])
        except Exception as e:
            errors.append(f"bing_err:{e}")

    if not urls:
        try:
            q_enc = urllib.parse.quote(query)
            yahoo_url = "https://images." + host(["search", ".", "yahoo", ".", "com"]) + f"/search/images?p={q_enc}"
            r = requests.get(
                yahoo_url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
                timeout=6
            )
            found = re.findall(r'"iurl":"(https?://[^"]+?)"', r.text)
            for u in found[:8]:
                urls.append(u.replace("\/", "/"))
        except Exception as e:
            errors.append(f"yahoo_err:{e}")

    for img_url in urls:
        try:
            resp = requests.get(
                img_url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
                timeout=5
            )
            if resp.status_code != 200:
                continue
            img = Image.open(BytesIO(resp.content)).convert('RGB')
            img = img.resize((size, size), Image.Resampling.LANCZOS)
            img = ImageEnhance.Sharpness(img).enhance(1.35)
            img = ImageEnhance.Contrast(img).enhance(1.08)

            pixels = []
            for y in range(size):
                for x in range(size):
                    r, g, b = img.getpixel((x, y))
                    pixels.append(f"{r:02x}{g:02x}{b:02x}")

            return jsonify({"status": "ok", "pixels": "".join(pixels), "size": size, "src": img_url})
        except Exception as e:
            errors.append(f"dl_err:{e}")
            continue

    return jsonify({"status": "error", "message": "Failed", "details": errors})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
