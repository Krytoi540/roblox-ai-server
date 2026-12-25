from flask import Flask, request, jsonify
import requests
from PIL import Image
from io import BytesIO
import re

app = Flask(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def search_urls(query):
    urls = []
    # 1. Openverse API
    try:
        u1 = "https://" + "api.openverse.org" + "/v1/images/"
        r = requests.get(u1, params={"q": query, "page_size": 5}, headers=HEADERS, timeout=5)
        if r.status_code == 200:
            for item in r.json().get("results", []):
                u = item.get("thumbnail") or item.get("url")
                if u:
                    urls.append(u)
    except Exception:
        pass

    # 2. Wikimedia Commons API
    if not urls:
        try:
            u2 = "https://" + "commons.wikimedia.org" + "/w/api.php"
            r = requests.get(
                u2,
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
                headers={"User-Agent": "RobloxPixelBot/1.0"},
                timeout=5
            )
            pages = r.json().get("query", {}).get("pages", {})
            for p in pages.values():
                info = p.get("imageinfo", [{}])[0]
                u = info.get("thumburl") or info.get("url")
                if u:
                    urls.append(u)
        except Exception:
            pass

    # 3. Запасной поиск картинок
    if not urls:
        try:
            u3 = "https://" + "https://bing.com" + "/images/search"
            r = requests.get(u3, params={"q": query, "first": 1}, headers=HEADERS, timeout=5)
            found = re.findall(r'murl&quot;:&quot;(https?://[^&]+?)&quot;', r.text)
            urls.extend(found[:5])
        except Exception:
            pass

    return urls

@app.route('/search')
def search_image():
    query = request.args.get('q', 'cute cat')
    size = int(request.args.get('size', 48))

    urls = search_urls(query)
    for img_url in urls:
        try:
            resp = requests.get(img_url, headers=HEADERS, timeout=5)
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
        except Exception:
            continue

    return jsonify({"status": "error", "message": "Не удалось найти или скачать картинку"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
