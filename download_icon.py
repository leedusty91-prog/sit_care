import urllib.request
import urllib.parse

prompt = "A flat, minimalist 2D vector icon of a cute little cat sitting up straight with its hands placed properly on a desk. Bright, solid background."
url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt)}?width=512&height=512&nologo=true"

req = urllib.request.Request(
    url, 
    data=None, 
    headers={
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
)

try:
    with urllib.request.urlopen(req) as response, open('website/assets/icon.png', 'wb') as out_file:
        data = response.read()
        out_file.write(data)
    print("Icon downloaded successfully.")
except Exception as e:
    print(f"Failed to download icon: {e}")
