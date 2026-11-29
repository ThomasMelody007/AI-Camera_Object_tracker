from PIL import Image, ImageDraw
im=Image.new('RGBA',(256,256),'#0c111b')
d=ImageDraw.Draw(im)
d.rounded_rectangle((28,48,228,208),radius=30,outline='#6ee7c0',width=12)
d.ellipse((78,78,178,178),outline='#6ee7c0',width=12)
d.ellipse((112,112,144,144),fill='#e5ebf5')
im.save('app.ico',sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
