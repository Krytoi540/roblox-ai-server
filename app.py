from flask import Flask, request, jsonify
import requests
from PIL import Image
from io import BytesIO
import urllib.parse
import re

app = Flask(__name__)

@app.route('/search')
def search_image():
    query = request.args.get('q', 'cute cat')
    size = int(request.args.get('size', 48))
    urls = []
    errors = []

    # 1. Openverse API (требует уникальный User-Agent приложения, не браузера)
    try:
        r = requests.get(
            "https://openverse.org",
            params={"q": query, "page_size": 5},
            headers={"User-Agent": "SpikeRobloxApp/1.0"},
            timeout=6
        )
        if r.status_code == 200:
            for item in r.json().get("results", []):
                u = item.get("thumbnail") or item.get("url")
                if u:
                    urls.append(u)
        else:
            errors.append(f"openverse:{r.status_code}")
    except Exception as e:
        errors.append(f"openverse_err:{e}")

    # 2. Wikimedia Commons API
    if not urls:
        try:
            r = requests.get(
                "https://wikimedia.org",
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrsearch": f"filetype:bitmap {query}",
                    "gsrnamespace": 6,
                    "gsrlimit": 5,
                    "prop": "imageinfo",
                    "iiprop": "url",
                    "iiurlwidth": 200,
                    "format": "json"
                },
                headers={"User-Agent": "SpikeRobloxApp/1.0 (https://roblox.com)"},
                timeout=6
            )
            if r.status_code == 200:
                pages = r.json().get("query", {}).get("pages", {})
                for p in pages.values():
                    info = p.get("imageinfo", [{}])[0]
                    u = info.get("thumburl") or info.get("url")
                    if u:
                        urls.append(u)
            else:
                errors.append(f"wiki:{r.status_code}")
        except Exception as e:
            errors.append(f"wiki_err:{e}")

    # 3. Запасной поиск картинок (Bing Images)
    if not urls:
        try:
            q_enc = urllib.parse.quote(query)
            r = requests.get(
                f"https://bing.com{q_enc}&first=1",
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
                timeout=6
            )
            found = re.findall(r'murl&quot;:&quot;(https?://[^&]+?)&quot;', r.text)
            urls.extend(found[:5])
        except Exception as e:
            errors.append(f"bing_err:{e}")

    for img_url in urls:
        try:
            resp = requests.get(img_url, headers={"User-Agent": "SpikeRobloxApp/1.0"}, timeout=5)
            if resp.status_code != 200:
                continue
            img = Image.open(BytesIO(resp.content)).convert('RGB')
            img = img.resize((size, size), Image.Resampling.BILINEAR)

            pixels = []
            for y in range(size):
                for x in range(size):
                    r, g, b = img.getpixel((x, y))
                    pixels.append(f"{r:02x}{g:02x}{b:02x}")

            return jsonify({"status": "ok", "pixels": "".join(pixels), "size": size})
        except Exception as e:
            errors.append(f"dl_err:{e}")
            continue

    return jsonify({"status": "error", "message": "Failed", "details": errors})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
