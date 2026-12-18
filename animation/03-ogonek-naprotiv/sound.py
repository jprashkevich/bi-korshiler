import numpy as np, wave, sys
sr=48000; T=12.0; n=int(sr*T); t=np.arange(n)/sr; out=np.zeros((n,2))
rng=np.random.default_rng(3)
def add(sig,at,pan=0.):
    i=int(at*sr); m=min(len(sig),n-i)
    out[i:i+m,0]+=sig[:m]*(1-pan)*.5+sig[:m]*.5*(1-abs(pan)); out[i:i+m,1]+=sig[:m]*(1+pan)*.5+sig[:m]*.5*(1-abs(pan))
# soft wind: filtered noise, slow swell
w=rng.standard_normal(n); 
from numpy.fft import rfft,irfft,rfftfreq
F=rfft(w); fr=rfftfreq(n,1/sr); F*=np.exp(-((np.log(fr+1)-np.log(700))**2)/0.8); w=irfft(F,n); w/=np.abs(w).max()
w*=.10*(0.7+0.3*np.sin(2*np.pi*t/5.5))*np.minimum(1,t/1.5)*np.minimum(1,(T-t)/1.5)
out[:,0]+=w; out[:,1]+=np.roll(w,900)
def bell(f,d=1.6,a=.18):
    tt=np.arange(int(sr*d))/sr
    return a*np.exp(-tt*3.2)*(np.sin(2*np.pi*f*tt)+.35*np.sin(2*np.pi*f*2.01*tt)*np.exp(-tt*6)+.15*np.sin(2*np.pi*f*3.98*tt)*np.exp(-tt*9))*np.minimum(1,tt*400)
def click(a=.25):
    tt=np.arange(int(sr*.04))/sr; return a*rng.standard_normal(len(tt))*np.exp(-tt*180)
N=lambda m:440*2**((m-69)/12)
# music box: gentle motif, A major-ish
mel=[(0.4,76),(1.0,73),(1.6,69),(2.2,71),(2.8,73),(4.0,76),(4.6,78),(5.2,76),(5.8,73),(7.4,71),(8.0,73),(8.6,69),(9.6,76),(10.2,81)]
for at,m in mel: add(bell(N(m)),at,pan=.2*np.sin(m))
for at,m in [(0.4,57),(2.8,62),(5.2,57),(8.0,62),(9.6,57)]: add(bell(N(m),2.5,.10),at)
# garland bulbs light from frame 66+2.2i: tiny pings
for i in range(14): add(bell(N(88+(i%5)*2),.25,.05),(66+2.2*i)/24,pan=-.5+i/13)
# torch clicks at 151 and 170 (blink), bulbs off/on at 181,187,192,198
for fr in [146,151,170]: add(click(.22),fr/24,-.4)
for fr in [181,187,192,198]: add(click(.12),fr/24,.4)
# final warm chord as they wave
for m in [69,73,76,81]: add(bell(N(m),2.8,.09),214/24)
out/=np.abs(out).max()/0.8
wv=wave.open(sys.argv[1],'wb'); wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(sr); wv.writeframes((out*32767).astype('<i2').tobytes()); wv.close()
