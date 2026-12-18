# Читает petr.wav и galya.wav, пишет в C++ массив открытия рта на каждый из 408 кадров (24 к/с).
import numpy as np,wave,sys
def load(p):
    w=wave.open(p);a=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)/32768
    if w.getnchannels()==2:a=a[::2]
    return a,w.getframerate()
out=[]
for name in ['petr','galya']:
    a,sr=load(name+'.wav');hop=sr//24;N=408
    env=np.array([np.sqrt(np.mean(a[i*hop:(i+1)*hop]**2)+1e-12) for i in range(N)])
    env=env/np.percentile(env[env>env.max()*.05],95)
    env=np.clip((env-.08)/.8,0,1)
    sm=np.copy(env)
    for i in range(1,N): sm[i]=max(env[i],sm[i-1]*.55)
    out.append('const float mouth_'+name+'['+str(N)+']={'+','.join('%.2ff'%x for x in sm)+'};')
open(sys.argv[1],'w').write('#pragma once\n'+'\n'.join(out)+'\n')
