from timing import CUTS, DURATION, sound_time
import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter,sosfilt
sr=48000
a=np.zeros((sr*DURATION,2))
rng=np.random.default_rng(12)
def add(t,w,pan=0):
 i=int(t*sr);n=min(len(a)-i,len(w))
 if n>0:a[i:i+n]+=w[:n,None]*np.sqrt([1-pan,1+pan])
def time(d):return np.arange(int(sr*d))/sr
def tone(t,n,d=.4,v=.1,style=0,p=0):
 x=time(d);f=440*2**((n-69)/12);q=2*np.pi*f*x
 e=(1-np.exp(-x*(500 if style!=1 else 18)))*np.minimum(1,(d-x)*16)*np.exp(-x/d*[4,1,3,5][style])
 y=[np.sin(q+.9*np.sin(q*2)*np.exp(-x*20))+.24*np.sin(q*2),np.sin(q)+.3*np.sin(q*1.997)+.15*np.sin(3*q),np.sin(q)+.37*np.sin(2*q),np.sin(q)+.31*np.sin(2.99*q)+.16*np.sin(5*q)][style]
 add(t,y*e*v,p)
def rustle(t,d,v,f,p=0):
 x=time(d);z=sosfilt(butter(2,[f,f*1.9],fs=sr,btype='bandpass',output='sos'),rng.normal(size=len(x)))
 add(t,z*v*np.sin(np.pi*x/d)**2,p)
def kick(t):
 x=time(.31);add(t,.21*np.sin(2*np.pi*(49*x+1.75*(1-np.exp(-x*36))))*np.exp(-x*15))
# Original 120 bpm score
chords=[[50,54,57,61,64],[45,52,56,59,61],[47,54,57,61,62],[43,50,54,57,59]]
for bar in range(DURATION//2):
 t=bar*2;notes=chords[bar%4]
 if bar==DURATION//2-1:notes=chords[0]
 for j,n in enumerate(notes[1:]):
  tone(t+.014*j,n,2.25,.041,1,(j-1.5)*.32)
  for b in [.0,.75,1.5]:tone(t+b+.008*j,n+12,.4,.034,0,j*.28-.5)
 if bar>2:
  for b in [0,.75,1.5]:tone(t+b,notes[0]-12,.55,.14,2)
  for b in [0,1]:kick(t+b)
  for b in [.5,1.5]:
   rustle(t+b,.09,.095,1100);rustle(t+b+.02,.08,.052,3200)
  for b in [.25,.75,1.25,1.75]:rustle(t+b,.063,.045,6800,.3)
 if bar%4!=3:
  for j,b in enumerate([.25,.5,1.25]):
   n=notes[[3,2,4][j] if bar%2 else [2,4,3][j]]+12
   tone(t+b,n,.56,.061,3,-.17);tone(t+b+.19,n,.4,.018,3,.42)
for j in range(22):tone(sound_time(.27+j*.29),90-j%2*4,.054,.063,3)
for t in CUTS:
 rustle(t-.28,.52,.125,480);rustle(t-.19,.41,.053,2200)
for j in range(12):rustle(sound_time(.8+j*.29),.155,.143,1800,(-1)**j*.42)
for j in range(3):
 rustle(sound_time(14.31+j*.52),.29,.13,1320);tone(sound_time(14.32+j*.52),49,.14,.1,2)
for t in [8.25,11.45,27.1,27.75,28.4]:
 tone(sound_time(t),74,.08,.105);tone(sound_time(t+.04),81,.09,.08)
for j in range(3):
 for k in range(5):tone(sound_time(8.56+j*.55+k*.085),60+k,.053,.046,2)
for t in [4.8,5.15,16.58,16.92,17.95,18.29]:
 for n in [76,81]:tone(sound_time(t),n,.29,.076,3)
for t in [7.24,11.56,19.95,20.36,20.77,25.95,26.38,26.81,39.6,42.4]:
 tone(sound_time(t),83,.48,.091,3);tone(sound_time(t+.127),90,.61,.071,3)
for j,n in enumerate([67,71,74,78]):tone(sound_time(31.91+j*.57),n,.64,.12)
for j,n in enumerate([62,69,74,78,81,86]):tone(sound_time(43+j*.115),n,1.55,.091,3)
a+=np.roll(a,6300,axis=0)[:,::-1]*.085
a*=np.minimum(1,(DURATION-np.arange(len(a))/sr)*1.42)[:,None]
write('score.wav',sr,(np.tanh(1.65*a)*30000).astype('int16'))
