from flask import Flask, request, jsonify
import requests
from PIL import Image
from io import BytesIO

app = Flask(__name__)

HEADERS = {
    "User-Agent": "RobloxPixelBot/1.0 (https://roblox.com)"
}

def search_urls(query):
    urls = []
    # 1. Поиск через Openverse (открытый поисковик картинок)
    try:
        r = requests.get(
            "https://openverse.org",
            params={"q": query, "page_size": 6},
            headers=HEADERS,
            timeout=5
        )
        if r.status_code == 200:
            for item in r.json().get("results", []):
                if item.get("thumbnail"):
                    urls.append(item["thumbnail"])
                elif item.get("url"):
                    urls.append(item["url"])
    except Exception:
        pass

    # 2. Запасной поиск через Wikimedia Commons
    if not urls:
        try:
            r = requests.get(
                "https://wikimedia.org",
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrsearch": f"filetype:bitmap {query}",
                    "gsrnamespace": 6,
                    "gsrlimit": 6,
                    "prop": "imageinfo",
                    "iiprop": "url",
                    "iiurlwidth": 200,
                    "format": "json"
                },
                headers=HEADERS,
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
