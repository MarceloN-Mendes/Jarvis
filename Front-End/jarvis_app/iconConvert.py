from PIL import Image

imagem = Image.open("img/iconJarvis.png")
imagem.save("jarvis.ico", format="ICO")