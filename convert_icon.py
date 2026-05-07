from PIL import Image
import sys

img = Image.open('website/assets/icon.png')
img.save('icon.ico', format='ICO', sizes=[(32, 32), (64, 64), (128, 128), (256, 256)])
print('Icon converted to icon.ico')
