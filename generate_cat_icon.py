import urllib.request
from PIL import Image
import io
import os

url = 'https://image.pollinations.ai/prompt/A%20cute%20minimalist%20flat%20vector%20icon%20of%20a%20small%20cat%20sitting%20upright%20properly%20in%20a%20seat%20with%20both%20hands%20placed%20properly%20on%20the%20desk,%20white%20background?nologo=true'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req) as response:
    img_data = response.read()

img = Image.open(io.BytesBytesIO(img_data) if hasattr(io, 'BytesBytesIO') else io.BytesIO(img_data))
img = img.resize((256, 256))

# Save for App
img.save('icon.ico', format='ICO')
img.save('icon.png', format='PNG')

# Save for website
os.makedirs('website/assets', exist_ok=True)
img.save('website/assets/icon.png', format='PNG')
img.save('website/favicon.ico', format='ICO')

print("Icons generated successfully!")
