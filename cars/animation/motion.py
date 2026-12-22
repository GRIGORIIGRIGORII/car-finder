import skia as s,sys,random,subprocess
from math import *
from functools import lru_cache
from PIL import Image
P=sys.argv[1]=='v'
W,H=(720,1280) if P else (1280,720)
M=W/2
N='10223D';D='213E62';O='FF872E';Y='FFCA55';G='008563';R='D74054';B='2875DF';L='EBF5FF';F='FFFFFF';A='64DAC6'
col=lambda v:int(v if len(v)==8 else 'FF'+v,16)
@lru_cache(None)
def paint(v,w=0):
 p=s.Paint(Color=col(v),AntiAlias=True)
 if w:p.setStyle(s.Paint.kStroke_Style);p.setStrokeWidth(w);p.setStrokeCap(s.Paint.kRound_Cap);p.setStrokeJoin(s.Paint.kRound_Join)
 return p
def rect(x,y,w,h,v,r=0,b=0):c.drawRoundRect(s.Rect.MakeXYWH(x,y,w,h),r,r,paint(v,b))
def oval(x,y,a,b,v,w=0):c.drawOval(s.Rect.MakeLTRB(x-a,y-b,x+a,y+b),paint(v,w))
def dot(x,y,r,v):oval(x,y,r,r,v)
def path(v,w,*points):
 p=s.Path();p.moveTo(*points[0])
 for pt in points[1:]:
  if len(pt)==2:p.lineTo(*pt)
  elif len(pt)==4:p.quadTo(*pt)
  else:p.cubicTo(*pt)
 if not w:p.close()
 c.drawPath(p,paint(v,w))
def put(x,y,k=1,a=0):
 c.save();c.translate(x,y);c.rotate(a);c.scale(k,k)
end=lambda:c.restore()
def grad(y,h,a,b):
 c.drawRect(s.Rect.MakeXYWH(0,y,W,h),s.Paint(Shader=s.GradientShader.MakeLinear([(0,y),(0,y+h)],[col(a),col(b)])))
fonts=[s.Typeface.MakeFromFile('/usr/share/fonts/truetype/dejavu/DejaVuSans'+v+'.ttf') for v in ['-Bold','-BoldOblique','']]
@lru_cache(400)
def font(i,z):return s.Font(fonts[i],z)
def txt(t,x,y,z,v=N,limit=999,i=0,left=False):
 f=font(i,z);w=f.measureText(t);k=min(1,limit/max(w,1))
 put(x,y,k);c.drawString(t,0 if left else -w/2,z*.35,f,paint(v));end()
def logo(x,y,k=1):
 put(x,y,k)
 for j in range(3):
  a=-151+14*j;path([Y,O,'FF6821'][j],0,(a,-14),(a+10,-14),(a-11,15),(a-21,15))
 txt('FindThree',21,0,48,F,280,1);end()
def ease(a,d=.45):
 q=max(0,min(1,(t-a)/d));return q*q*(3-2*q)
def pop(a,d=.5):
 q=max(0,min(1,(t-a)/d))-1;return max(.001,1+2.6*q**3+1.6*q**2)
def tick(x,y,r,ok=True):
 put(x,y,r/20);dot(0,0,20,G if ok else R)
 if ok:path(F,4,(-10,0),(-3,7),(10,-7))
 else:
  for a in [-1,1]:path(F,4,(-7,a*7),(7,-a*7))
 end()
def panel(x,y,w,h,v=F,r=20):
 rect(x+2,y+9,w,h,'22102A4A',r);rect(x,y,w,h,v,r)
def photo(i,x,y,w,h,j=0):
 c.save();c.clipRRect(s.RRect.MakeRectXY(s.Rect.MakeXYWH(x,y,w,h),10,10),doAntiAlias=True)
 c.translate(x+w/2,y+h/2)
 c.scale(w/240,h/130)
 grad(-65,130,'89C9F4','FFE7B9')
 dot(74,-34,20,'FFF6C3')
 path('7195AC',0,(-120,22),(-120,-12),(-66,-37),(12,4),(77,-14),(120,-7),(120,22))
 rect(-120,16,240,50,'536680')
 rect(-120,49,240,4,'FFEBAB')
 end()
 put(x+w/2,y+h*.52,min(w/224,h/118))
 oval(0,32,104,9,'55102139')
 body=[[F,'FE8843','87C5F7'],['FA733E','7DD7D3',F],['4396F5',F,'F7B62C']][i][j]
 roof=[((-62,-37),(-50,-42),(39,-42),(73,-15)),((-57,-20),(-32,-36),(21,-36),(65,-12)),((-75,-10),(-72,-41),(29,-41),(62,-11))][i]
 path(body,0,(-102,22),(-102,-3),(-79,-12),*roof,(99,-8),(106,13),(99,25),(-95,25))
 if i==0:
  path(D,0,(-70,-14),(-57,-35),(35,-35),(61,-14))
 elif i==1:
  path(D,0,(-60,-13),(-30,-30),(19,-30),(52,-13))
 else:
  path(D,0,(-63,-13),(-63,-34),(25,-34),(51,-13))
  rect(60,-14,42,5,N,2)
 path(body,5,(0,-35),(2,-11))
 path('90FFFFFF',3,(-81,-7),(82,-6))
 rect(-101,-2,18,8,'FFF3AD',3);rect(92,-4,9,10,R,2)
 rect(-100,17,204,8,N,3)
 for a in [-65,66]:
  dot(a,21,21,N);dot(a,21,12,'C2D5E8');dot(a,21,6,D)
 end()
def city(office=False):
 grad(0,H,'85CDFB','FFF1CC')
 x=W*.79;y=H*.29
 for r,v in [(150,'27FFF3A7'),(103,'58FFF4B0'),(74,'FFF9D7')]:dot(x,y,r,v)
 for i in range(6):
  x=(i*330+12*t)%(W+300)-150;y=H*(.19+.064*(i%4))
  for a,b in [(0,36),(-38,23),(36,26)]:dot(x+a,y-b,b,'EDFFFFFF')
  rect(x-93,y-26,186,28,'EDFFFFFF',14)
 for j in range(2):
  rng=random.Random(21+j)
  x=-100+(j+1)*9*sin(.35*t)
  while x<W:
   w=rng.randint(48,108);h=rng.randint(100,290)*(H/720)**.6;y=.8*H-h+j*54
   v=rng.choice(['91BDD9','A3D0E2','B6DAEF'] if not j else ['709AC3','5D8DB2','7EABC4'])
   rect(x,y,w,H,v,4);rect(x+w*.72,y,w*.28,H,'19102753')
   if h>250:rect(x+w*.28,y-24,w*.44,24,v);rect(x+w*.5,y-64,3,48,v)
   for k in range(4):rect(x+9+k*w*.17,y+12,w*.08,h*.74,'55E7F8FF',2)
   x+=w+6
 if office:
  for x in range(50,W,275):rect(x,0,13,H,F)
  rect(0,.65*H,W,16,F);rect(0,.68*H,W,H,'E0EFF8')
 else:
  for x in range(-20,W+40,65):
   y=.76*H+15*sin(x);dot(x,y,56,'58AEA5');dot(x+26,y+27,45,'268D88')
  rect(0,.81*H,W,H,'BCE9C0')
  for x in (35,W-40):
   rect(x,.58*H,13,.3*H,'81574B',6)
   for a,b in [(-40,27),(48,33),(0,-40)]:oval(x+a,.55*H+b,68,85,'208678')
   oval(x-27,.55*H-53,54,73,'57BC88')
def title(lines,y,z=54):
 if type(lines)==str:lines=[lines]
 for j,line in enumerate(lines):txt(line,M,y+j*z*1.07,z,N,W-66,1)
def phone(x,y,k=1):
 put(x,y,k);rect(-25,-48,50,96,N,9);rect(-22,-45,44,89,'456991',8);rect(-19,-42,19,21,N,6)
 for a,b in [(-14,-36),(-7,-28)]:dot(a,b,3,L)
 end()
def person(i,x,y,k,mode='sad',delay=0):
 # Origin at eye level. Separate body, gaze, head, jaw and two-segment arms.
 sk,shade,hair,shirt,dark=[
 ('F6B287','DC805F','432836',O,'D35E32'),
 ('A75637','783A2D','221E32','7353C4','50329B'),
 ('FFCC9E','EB9469','162D45','128E96','126077'),
 ('F2A876','D67551','7A372B',B,'204C98'),
 ('844634','603126',N,'F6AF31','BD601E')][i]
 q=t*3+i*2;u=t-delay;bob=sin(q)*2
 happy=mode in ('park','wave','yes');sad=mode=='sad'
 raisehand=(ease(delay,.6)-ease(delay+2,.45)) if mode=='call' else 0
 if mode=='park':raisehand=ease(25+i*.23,.65)
 if sad:raisehand=.4+.15*sin(q)
 put(x,y+bob,k)
 if i in [1,3]:oval(0,17,84,110,hair)
 rect(-97,99,194,184,dark,49);rect(-91,89,182,195,shirt,48)
 if i==2: path(F,0,(-45,89),(0,158),(42,89))
 oval(0,95,36,22,dark);rect(-25,45,50,62,sk,18);oval(0,69,25,21,shade)
 put(0,(10 if sad else 0)+bob,1,(-7 if sad else 3)*sin(1.7*t+i)+raisehand*8)
 for a in [-1,1]:dot(a*66,10,15,sk);dot(a*68,11,7,shade)
 rect(-66,-76,132,151,sk,56)
 if i==1:
  for j in range(9):dot(63*cos(pi*j/8),-36-49*sin(pi*j/8),25,hair)
  dot(41,-101,42,hair);path(Y,6,(12,-88),(43,-103,72,-76))
 elif i==3:
  path(hair,0,(-68,7),(-88,-95,0,-107),(88,-107,68,12),(45,-6,35,-53),(-4,-23,-55,-32))
 else:
  path(hair,0,(-65,4),(-89,-60,-59,-80),(-47,-99,-14,-93),(50,-118,74,-83),(92,-65,63,-42),(69,-12),(46,-22,43,-55),(-11,-30,-49,-49))
  if not i:
   for j in range(5):dot(-54+j*26,-74-8*sin(j),23,hair)
   path('75434A',5,(-43,-82),(-34,-93,-21,-87))
 if i in [1,3]:
  for a in [-1,1]:dot(a*71,25,7,Y)
 gaze=sin(q*.8)*3 if mode!='wave' else 0
 for a in [-1,1]:
  xx=a*28;by=-18+2*sin(q)
  path(hair,5,(xx-a*11,by-(6 if sad else 0)),(xx,by-4,xx+a*11,by+1))
  blink=min(1,abs((t+.53*i)%3.1-1.2)*12)
  if blink<.33 or (happy and sin(q)>.85):path(N,4,(xx-9,3),(xx,-6,xx+9,3))
  else:
   oval(xx,2,11,14*blink,F);oval(xx+gaze,3+3*sad,7,10*blink,N);dot(xx+gaze+2,3,2.5,F)
  if i in [2,4]:oval(xx,3,23,20,N,4)
  oval(a*44,24,10,5,'4BFF6C63')
 if i in [2,4]:rect(-6,0,12,4,N)
 path(shade,4,(0,8),(-4,21),(3,21))
 if sad:path(hair,4,(-15,48),(0,33+5*sin(q),15,48))
 elif happy or mode=='call':
  m=19 if happy else 9+8*sin(t*19)
  path('752E3E',0,(-21,35),(0,42,21,35),(9,35+m*1.65,-12,35+m*1.65,-21,35))
  path(F,0,(-18,36),(0,41,18,36),(12,44,-12,44,-18,36))
 else:path(hair,4,(-14,39),(0,49,15,36))
 if i>2:
  path(N,8,(-78,9),(-94,-143,94,-143,78,9));rect(-89,-9,20,39,N,9);rect(69,-9,20,39,N,9)
  path(N,4,(-79,14),(-79,51,-34,51));dot(-34,51,6,N)
 end()
 for a in [-1,1]:
  ex=a*109;ey=187+4*sin(q)
  hx=a*45;hy=199+6*sin(6*q+a)
  if a==1 and mode in ['sad','park','call']:
   hx=108-20*raisehand;hy=170-153*raisehand;ey=167-62*raisehand;ex=145
  if (mode=='wave' or (mode=='park' and i==1 and t<25)) and a==(1 if i%2 else -1):
   ex=a*134;ey=112;hx=ex+a*(32+35*sin(t*7));hy=34
  path(dark,43,(a*68,129),(ex,ey));path(sk,30,(ex,ey),(hx,hy));path(shirt,46,(a*70,125),((ex+a*70)*.5,(ey+125)*.5))
  if a==1 and mode in ['sad','call','park'] and not(mode=='park' and i==1 and t<25):phone(hx-9,hy-28,.9)
  dot(hx,hy,20,sk);dot(hx-a*13,hy-10,8,sk)
  if hy==34:
   for j in range(-1,2):path(sk,9,(hx+10*j,hy),(hx+15*j,hy-30+4*abs(j)))
 end()
def laptop(x,y,k):
 put(x,y,k);rect(-104,-106,208,112,'486583',12);rect(-104,-102,208,109,D,12);dot(0,-46,13,'7291B2');rect(-118,2,236,9,N,4);end()
def pill(x,y,text,v=N,w=220):
 panel(x-w/2,y-24,w,48,v,24);txt(text,x,y,21,F,w-22)
def pointer(x,y,z=1):
 put(x,y,z);path(N,0,(0,0),(10,48),(19,34),(30,54),(40,48),(28,29),(46,25));path(F,0,(5,7),(12,38),(20,27),(31,49),(35,47),(24,26),(36,24));end()
names=['SUV','Sedan','Pickup']
def opening():
 city(True)
 rect(0,0,W,H,'91E5F4FF')
 title(['Searching for a','used car?'] if P else 'Searching for a used car?',104 if P else 61,60 if P else 55)
 y=H*(.49 if P else .546);k=.78 if P else 1.035
 for i in range(3):
  x=M+(i-1)*W*.31
  person(i,x,y+80*(1-ease(i*.18)),k,'sad')
 rect(0,y+218*k,W,H,'AC704F');rect(0,y+218*k,W,30,'FFC383')
 for i in range(3):
  x=M+(i-1)*W*.31
  laptop(x,y+219*k,k*.89);pill(x,y+219*k+60,names[i],N,170)
 for j in range(12):
  i=j%3;u=t-.8-j*.29
  if u<=0:continue
  if not P and i==1:i=(j//3)%2*2
  x=M+(i-1)*W*.31+sin(j*67)*(36 if P else 86)
  yy=y-181*k-((u*72)% (200 if P else 42))
  if P and j>=6:yy=985+(j//3-2)*101
  put(x,yy,pop(t-u)*(.67 if P else .68),sin(j*24)*9)
  panel(-127,-51,254,102);photo(i,-120,-44,87,88)
  txt(names[i],42,-18,20,N)
  if u>.75:txt(['SOLD','FAKE','NO REPLY'][i],43,17,20,R);tick(121,-38,23,False)
  else:rect(-14,15,107,9,'ADC9E1',5)
  end()
 put(M,312 if P else 155,pop(.15)*(.98 if P else .64));dot(0,0,84,N);dot(0,0,75,F)
 for j in range(12):
  c.rotate(30);rect(-2,-68,4,10,N)
 for speed,length,v in [(130,39,N),(660,60,O)]:
  put(0,0,1,t*speed);path(v,7,(0,6),(0,-length));end()
 dot(0,0,7,N);end()
def request():
 city(True)
 rect(0,0,W,H,'9BEAF7FF')
 title('Tell us about your ideal car.',110 if P else 66,53)
 person(0, M if P else 280,365 if P else 350,1.12 if P else 1.42,'yes')
 if not P:
  rect(0,676,W,60,D);laptop(262,677,1.57)
 put(M if P else 863,810 if P else 403,pop(7.05,.65)*(.95 if P else .93))
 panel(-325,-283,650,566,N,35);rect(-310,-204,620,470,F,24);logo(0,-244,.83)
 for j in range(3):
  x=-194+194*j;photo(j,x-87,-179,174,96)
  txt(names[j],x,-55,21)
  if j==0 and t>8.25:rect(x-90,-182,180,152,O,15,5);tick(x+78,-165,18)
 for j,(label,val) in enumerate([('Looking for','White SUV'),('Budget','Up to $35,000'),('Location','Austin, TX')]):
  y=13+51*j;rect(-270,y-22,540,44,L,9);txt(label,-250,y,20,D,170,0,True)
  txt(val[:int(len(val)*ease(8.55+j*.55,.52))],-29,y,21,N,272,0,True)
 rect(-267,161,534,80,G if t>11.45 else O,16)
 txt('Payment received' if t>11.45 else 'One personalized search. $300.',0,200,32,F if t>11.45 else N,530)
 if t<11.58:
  f=ease(8.3,2.4);pointer(-176+285*f,-91+280*f,1-.2*(sin(t*12)**2))
 else:tick(232,200,25*pop(11.45))
 end()
def office():
 city(True)
 phase=0 if t<16.4 else 1 if t<19.8 else 2
 pill(M,76 if P else 50,'FINDTHREE   /   TEAM',N,300)
 title(['We search.','We call.','We verify listing details.'][phase],168 if P else 123,70 if P else 58)
 # Team and moving work queue
 y=375 if P else 344
 for j in range(2):
  x=(190+j*325) if P else (210+j*361)
  person(3+j,x,y,1 if P else 1.22,'call' if phase==1 else ('yes' if phase==2 else 'type'),16.3+j*.29)
 rect(0,y+(218 if P else 264),W,H,'B17A57');rect(0,y+(217 if P else 264),W,32,'FFC080')
 for j in range(2):laptop((175+j*329) if P else 187+j*350,y+(224 if P else 273),1.03 if P else 1.23)
 if not P:logo(365,672,.84)
 put(M if P else 989,912 if P else 427,1.11 if P else .96)
 panel(-259,-240,518,481,N,28)
 c.save();c.clipRect(s.Rect.MakeLTRB(-252,-240,252,240))
 txt(['Reviewing listings','Checking availability','Confirmed by phone'][phase],0,-197,27,F)
 for i in range(3):
  y=-109+i*116;u=t-13.35-.52*i
  if u<0:continue
  dx=0
  if phase==0:dx=600*(1-ease(13.35+i*.52)) - 610*ease(14.32+i*.52,.35)
  if phase==0 and u>1.32:dx=600*(1-ease(14.67+i*.52,.46))
  put(dx,y)
  rect(-235,-50,470,100,F,15);photo(i,-225,-42,115,84)
  txt(names[i],-90,-18,23,N,228,0,True)
  failed=phase==0 and u>.52 and u<1.32
  info=[['Sold','Expired','Closed'][i] if failed else 'Reviewing…','Seller',['Price confirmed','Mileage confirmed','Still for sale'][i]][phase]
  txt(info,-90,18,19,R if failed else D,230,0,True)
  if phase==2 or failed:tick(184,0,29*pop(19.78+i*.41 if phase==2 else 13.87+i*.52),not failed)
  elif phase==1:
   for a in range(7):
    h=5+19*abs(sin(t*12+i+a*.8));rect(148+10*a,-h/2,6,h,G,3)
  else:oval(176,-7,17,17,B,5);path(B,6,(190,7),(203,20))
  end()
 if phase==2:txt('3 verified car listings per search',0,202,21,A)
 else:
  rect(-224,194,448,9,D,5);rect(-224,194,448*ease([13,16.4][phase],3.3),9,O,5)
 end();end()
def results():
 city();rect(0,0,W,217 if P else 138,'E3F5FAFF')
 title(['3 verified car listings','in 30 days.'] if P else '3 verified car listings in 30 days.',82 if P else 63,55)
 for i in range(3):
  x=M+(i-1)*W*.306;y=(553 if P else 363)-ease(25,1)*(142 if P else 78)
  k=(.77 if P else 1.05)
  person(i,x,y,k,'park')
  if t<26:
   if i==0:
    put(x-67,y+86,k,-18+8*sin(t*4));rect(-41,0,82,79,F,13);oval(0,4,40,9,'824C38');oval(-46,38,15,20,F,9)
    for b in [-12,10]:path('CCFFFFFF',4,(b,-12),(b+14*sin(t*6),-30,b,-49))
    end()
   if i==1:person(0,x+77,y+114,k*.52,'wave')
   if i==2:
    put(x,y+120,k);path('F96045',0,(-94,-29),(0,-6),(94,-29),(83,57),(0,78),(-87,57));path(F,4,(0,-4),(0,73));end()
 # foreground picnic table
 edge=(702 if P else 573)-ease(25,1)*(142 if P else 78)
 rect(0,edge,W,H,'B3724D');rect(0,edge,W,29,'F6B270')
 for j in range(1,12):rect(0,edge+53*j,W,4,'995639')
 if t<26:
  pill(M,902 if P else 635,'More time for you.',N,313)
 if t>25.45:
  for i in range(3):
   x=M+(i-1)*W*.307;y=(822 if P else 505)+860*(1-ease(25.45+.18*i,.64))
   put(x,y,.79 if P else .96);panel(-130,-169,260,338,N,30)
   txt(names[i],0,-139,24,F)
   for j in range(3):
    a=-73+j*88;sel=27.1+j*.65+i*.16
    put(0,a,1+.07*exp(-((t-sel)/.28)**2))
    rect(-119,-40,238,80,F,11);photo(i,-113,-33,72,66,j)
    txt('Seller',15,-15,16,N,102);txt('555-01%d%d'%(i,j),23,12,15,D,116)
    tick(92,-12,17*pop(26.2+j*.27+i*.21))
    if t>sel and t<sel+.65:rect(-119,-40,238,80,O,11,5)
    end()
   end()
  if t>28:
   put(M,1089 if P else 675,pop(28));pill(0,0,'Save time. You choose.',N,336);end()
def guarantee():
 grad(0,H,'10213D','1D4167')
 for j in range(6):oval(M,H*.53,240+j*120+t*3,240+j*120+t*3,'122ECFFF',2)
 put(M,160 if P else 78,pop(31)* (1.06 if P else .67))
 path(O,0,(0,-85),(82,-57),(78,25,67,59,0,94),(-67,59,-78,25,-82,-57))
 path(N,0,(0,-72),(69,-48),(66,19,57,51,0,81),(-57,51,-66,19,-69,-48))
 path(A,13,(-32,0),(-6,27),(37,-23));end()
 txt('Money-Back Guarantee',M,310 if P else 186,54,F,W-64,1)
 txt('Fewer than 3 qualifying listings after 30 days?',M,387 if P else 252,31,F,W-48)
 txt('Extend for free or get your money back.',M,432 if P else 296,31,Y,W-48)
 for i in range(4):
  x=M+(i%2-.5)*304 if P else M+(i-1.5)*274
  y=610+217*(i//2) if P else 440
  put(x,y,pop(31.8+i*.57))
  panel(-126,-83,252,166,F)
  rect(-126,-83,252,60,O if i==3 else 'C1E5FF',17);rect(-126,-48,252,25,O if i==3 else 'C1E5FF')
  for a in [-84,84]:rect(a-5,-95,10,29,D,5)
  txt(str(30*(i+1))+' days',0,-52,26)
  txt('$'+str(320+i*20),0,28,54,G);end()
 for j,line in enumerate(['Full refund + $20 inconvenience payment','per completed 30-day period.']):
  txt(line,M,(1001 if P else 575)+j*36,27,F,W-60)
 txt('Day 120: automatic $300 refund + $80',M,1134 if P else 672,29,Y,W-60)
def finale():
 city();rect(0,0,W,H,'50FFFCED')
 y=726 if P else 399
 for i in range(3):
  x=M+(i-1)*W*.305
  put(x,y-164 if P else y-128,pop(39+i*.2)*(.76 if P else 1))
  panel(-128,-76,256,152);photo(i,-121,-69,242,138);end()
 for i in range(3):
  person(i,M+(i-1)*W*.30,y+(50 if P else 34)+400*(1-ease(39+.2*i)),.76 if P else .91,'wave')
 rect(0,958 if P else 599,W,400,N)
 put(M,165 if P else 77,pop(39.15));rect(-210,-55,420,110,N,55);logo(0,0,1.09);end()
 if P:
  title(['We search. We verify.','You choose.'],305,53)
 else:title('We search. We verify. You choose.',174,46)
 if t>40.4:
  put(M,1085 if P else 659,pop(40.4));txt('Save time.',0,-24,31,F);txt('Start your car search today.',0,23,40,O,W-70);end()
def frame(i):
 global c,t
 t=i/30
 c=surface.getCanvas();c.save();c.scale(scale,scale)
 seq=[0,7,13,23,31,39];idx=sum(t>=a for a in seq)-1
 [opening,request,office,results,guarantee,finale][idx]()
 for a in seq[1:]:
  if abs(a-t)<.38:
   for d,v in [(0,O),(-.08,N)]:
    x=W*(t-a+d)*5;path(v,0,(x-65,0),(x+W+65,0),(x+W-30,H),(x-160,H))
 end()
scale=1.5 if len(sys.argv)==2 else .55
surface=s.Surface(round(W*scale),round(H*scale))
if scale<1:
 for j in [4,10,15,18,22,24,29,36,43]:
  frame(j*30);surface.makeImageSnapshot().save('/tmp/'+sys.argv[1]+str(j)+'.png',s.kPNG)
else:
 pipe=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgra','-s',f'{surface.width()}x{surface.height()}','-r','30','-i','-','-c:v','libx264','-preset','veryfast','-crf','18','-threads','3','-pix_fmt','yuv420p','silent'+sys.argv[1]+'.mp4'],stdin=subprocess.PIPE)
 for i in range(1350):
  frame(i);pipe.stdin.write(bytes(surface.makeImageSnapshot()))
 pipe.stdin.close();assert pipe.wait()==0
