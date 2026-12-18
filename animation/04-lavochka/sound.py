import numpy as np,wave,sys
from numpy.fft import rfft,irfft,rfftfreq
sr=48000;T=17.0;n=int(sr*T);t=np.arange(n)/sr;out=np.zeros((n,2));rng=np.random.default_rng(5)
def add(sig,at,pan=0.):
    i=int(at*sr);m=min(len(sig),n-i)
    out[i:i+m,0]+=sig[:m]*(1-pan)/2*1.4;out[i:i+m,1]+=sig[:m]*(1+pan)/2*1.4
def band(x,f0,w):
    F=rfft(x);fr=rfftfreq(len(x),1/sr);F*=np.exp(-((np.log(fr+1)-np.log(f0))**2)/w);return irfft(F,len(x))
w=band(rng.standard_normal(n),500,.9);w/=np.abs(w).max();w*=.07*(0.7+0.3*np.sin(2*np.pi*t/6))
out[:,0]+=w;out[:,1]+=np.roll(w,700)
def bell(f,d=1.5,a=.12):
    tt=np.arange(int(sr*d))/sr;return a*np.exp(-tt*3)*(np.sin(2*np.pi*f*tt)+.3*np.sin(2*np.pi*f*2.01*tt)*np.exp(-tt*6))*np.minimum(1,tt*400)
N=lambda m:440*2**((m-69)/12)
for at,m in [(0,72),(0.25,76),(0.5,79)]:add(bell(N(m),1.5,.07),at)
# paper rustle as the notice is lifted (frames 344-372)
r=band(rng.standard_normal(int(sr*1.2)),3500,.6);r*=np.sin(np.linspace(0,np.pi,len(r)))**2*.12/np.abs(r).max()*3;add(r,344/24,0)
# three soft pats (368-394)
for k in range(3):
    tt=np.arange(int(sr*.12))/sr;p=.25*band(rng.standard_normal(len(tt)),400,.5)*np.exp(-tt*45);add(p,(372+8*k)/24,.3)
# pleased little ending
for at,m in [(16.0,72),(16.15,76),(16.3,79),(16.45,84)]:add(bell(N(m),1.2,.08),at)
out/=np.abs(out).max()/.6
wv=wave.open(sys.argv[1],'wb');wv.setnchannels(2);wv.setsampwidth(2);wv.setframerate(sr);wv.writeframes((out*32767).astype('<i2').tobytes());wv.close()
