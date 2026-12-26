from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
W,H=1600,900
im=Image.new('RGB',(W,H),'white');d=ImageDraw.Draw(im)
reg='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
med='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def f(s,b=False):return ImageFont.truetype(med if b else reg,s)
black='#202322';gray='#6a6d6a';green='#287c56';line='#dededf'
d.rounded_rectangle((90,76,156,142),radius=15,fill=black)
d.text((110,85),'P',font=f(42,True),fill='white')
d.text((180,91),'PawPledge',font=f(38,True),fill=black)
d.text((96,210),'Make every',font=f(101),fill=black)
d.text((96,325),'good action count.',font=f(85),fill=black)
d.text((100,455),'Verified engagement · Accountable funding',font=f(29),fill=gray)
d.rounded_rectangle((100,575,1500,766),radius=15,outline=line,width=2)
d.line((800,605,800,736),fill=line,width=2)
d.text((134,604),'38.6% less abuse approved',font=f(40,True),fill=green)
d.text((134,679),r'$13.20 → $8.10 · held-out synthetic test',font=f(25),fill=gray)
d.text((830,604),'20% matched review budget',font=f(37,True),fill=black)
d.text((830,679),'Client-side ML · exact sponsor cap',font=f(25),fill=gray)
d.text((100,817),'AI FUR GOOD  /  SYNTHETIC RESEARCH PROTOTYPE  /  NO REAL TRANSFERS',font=f(21),fill=gray)
im.save(root/'cover.png',optimize=True)
