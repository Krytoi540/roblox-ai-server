from flask import Flask, request, jsonify
from duckduckgo_search import DDGS
import requests
from PIL import Image
from io import BytesIO

app = Flask(__name__)

@app.route('/search')
def search_image():
    query = request.args.get('q', 'cute cat')
    size = int(request.args.get('size', 48))
    
    try:
        with DDGS() as ddgs:
            results = list(ddgs.images(query, max_results=5))
            
        for res in results:
            try:
                img_url = res['image']
                resp = requests.get(img_url, timeout=4)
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
                
        return jsonify({"status": "error", "message": "Не удалось скачать картинку"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
