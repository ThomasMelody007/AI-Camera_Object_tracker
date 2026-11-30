from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parent
logo=Image.open(root/'assets'/'argus_logo.png').convert('RGBA')
logo=logo.resize((232,round(232*logo.height/logo.width)),Image.Resampling.LANCZOS)
im=Image.new('RGBA',(256,256),'black')
im.paste(logo,((256-logo.width)//2,(256-logo.height)//2))
im.save(root/'app.ico',sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
