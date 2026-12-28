from PIL import Image, ImageDraw, ImageFont
import sys
D=sys.argv[1]
new=Image.open(f"{D}/avatar-1024.png").convert("RGB"); old=Image.open("/tmp/gen/avatar-old-1024.png").convert("RGB")
W,H=1800,1000; im=Image.new("RGB",(W,H),"#0f131c"); d=ImageDraw.Draw(im)
f=ImageFont.truetype("/tmp/fonts/as.ttf",44); fs=ImageFont.truetype("/tmp/fonts/as.ttf",26)
def circ(a,s):
    a=a.resize((s,s),Image.LANCZOS); m=Image.new("L",(s*4,s*4),0); ImageDraw.Draw(m).ellipse((0,0,s*4-1,s*4-1),255)
    return a, m.resize((s,s),Image.LANCZOS)
for i,(a,label) in enumerate([(old,"Eski / Old"),(new,"Yeni / New")]):
    x0=i*900+70
    d.text((x0,50),label,font=f,fill="#d4a94e")
    big,m=circ(a,520); im.paste(big,(x0,140),m)
    for j,s in enumerate([96,48,32]):
        sm,m=circ(a,s); y=180+j*160; im.paste(sm,(x0+580,y),m)
        up=sm.resize((s*3 if s==32 else s, s*3 if s==32 else s),Image.NEAREST) if s==32 else None
        d.text((x0+580,y+s+8),f"{s} px",font=fs,fill="#a99f8b")
    sm,_=circ(a,32); up=sm.resize((128,128),Image.NEAREST); im.paste(up,(x0+580,700))
    d.text((x0+580,836),"32 px ×4",font=fs,fill="#a99f8b")
d.line((900,40,900,960),fill="#3a3528",width=2)
im.save(f"{D}/compare-old-new.png")
