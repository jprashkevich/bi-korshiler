// Procedural score for the winter courtyard film. Event times are derived from village.hpp bag().
#include "src/57/stage.hpp"
#include <cstdio>
#include <vector>
#include <cmath>
const int SR=48000;const float DUR=6.f;const int N=int(SR*DUR);
std::vector<float> L(N),R(N),music(N);
float sec(float t){return t*143.f/24.f;}
uint32_t rs=12345;float rnd(){rs=rs*1664525u+1013904223u;return (rs>>8)*0x1p-24f*2-1;}
float m2f(float m){return 440.f*powf(2.f,(m-69)/12.f);}
void add(std::vector<float>&b,int i,float v){if(i>=0&&i<N)b[i]+=v;}
// music-box note: inharmonic tine partials with exponential decay
void tine(float at,float midi,float amp,float decay=1.1f){
 float f=m2f(midi);int s=int(at*SR);
 for(int k=0;k<int(SR*decay*3);k++){
  float t=k/float(SR),env=fminf(1.f,t/.002f)*expf(-t/decay);
  float v=sinf(2*M_PI*f*t)+.32f*expf(-t*6)*sinf(2*M_PI*f*3.01f*t)+.12f*expf(-t*12)*sinf(2*M_PI*f*5.43f*t);
  add(music,s+k,v*env*amp);
 }
}
// soft thump on snow: low sine drop plus muffled crunch
void thump(float at,float amp,float pitch){
 int s=int(at*SR);float lp=0;
 for(int k=0;k<int(SR*.18f);k++){
  float t=k/float(SR);
  float body=sinf(2*M_PI*(pitch*t-18*t*t))*expf(-t*38);
  lp+=(rnd()-lp)*.08f;float crunch=lp*expf(-t*55)*2.2f;
  float v=(body*.8f+crunch)*amp;add(L,s+k,v);add(R,s+k,v);
 }
}
int main(){
 // 1. Wind: two slow bands of filtered noise
 float a=0,b=0,c=0,d=0;
 for(int i=0;i<N;i++){
  float t=i/float(SR),fade=fminf(1.f,t/.8f)*fminf(1.f,(DUR-t)/.4f);
  a+=(rnd()-a)*.05f;b+=(a-b)*.05f;c+=(rnd()-c)*.045f;d+=(c-d)*.045f;
  static float sb=0,sd=0;sb+=(b-sb)*.006f;sd+=(d-sd)*.006f;
  float gust=.55f+.45f*sinf(t*1.3f)*sinf(t*.71f+1);
  L[i]+=(b-sb)*.55f*gust*fade;R[i]+=(d-sd)*.55f*gust*fade;
 }
 // 2. Distant sleigh bells: sparse jingles
 for(int j=0;j<16;j++){
  float at=.4f+j*.33f+.05f*rnd();if(at>5.1f)break;
  for(int p=0;p<3;p++){
   float f=4200+900*p+300*rnd(),start=at+.012f*p;int s=int(start*SR);
   for(int k=0;k<int(SR*.25f);k++){float t=k/float(SR);
    float v=sinf(2*M_PI*f*t)*sinf(2*M_PI*f*1.47f*t)*expf(-t*22)*(.5f+.5f*sinf(2*M_PI*28*t))*.022f;
    add(L,s+k,v*(p==1?.6f:1));add(R,s+k,v*(p==1?1:.6f));}
  }
 }
 // 3. Paper bag rustle while it drops (village.hpp: drop=S(.072,.263,t))
 float bp1=0,bp2=0;
 for(int i=int(sec(.06f)*SR);i<int(sec(.30f)*SR);i++){
  float t=i/float(SR)/(143.f/24.f);
  float env=powf(fmaxf(0.f,sinf(M_PI*lin(.06f,.30f,t))),1.5f)*(.55f+.45f*fabsf(rnd()));
  float n=rnd();bp1+=(n-bp1)*.35f;bp2+=(bp1-bp2)*.35f;float hi=n-bp2;
  float crackle=(fabsf(rnd())>.985f?rnd()*2:0);
  float v=(hi*.11f+crackle*.06f)*env;add(L,i,v*1.1f);add(R,i,v*.8f);
 }
 thump(sec(.263f),.55f,85);
 // 4. Tangerines: landing and bounce times from bag()
 for(int i=0;i<21;i++){
  bool last=i==0;
  float start=last?.227f:.114f+noise(i,1)*.145f;
  float h=706-316*S(.11,.279,start);
  float land=sqrtf(h/30247);
  float amp=(last?.5f:.28f)*(.8f+.4f*noise(i,9)),pitch=120+70*noise(i,4);
  thump(sec(start+land),amp,pitch);
  thump(sec(start+land+M_PI/37),amp*.35f,pitch*1.1f);
  thump(sec(start+land+2*M_PI/37),amp*.12f,pitch*1.2f);
 }
 // 5. Last tangerine rolling over snow until it stops at t=.884
 float rl=0;
 for(int i=int(sec(.30f)*SR);i<int(sec(.90f)*SR);i++){
  float t=i/float(SR)/(143.f/24.f),f=fminf(1.f,(t-.227f)/(.884f-.227f));
  float speed=fmaxf(0.f,(.762f+2*.238f*f)*(1-S(.75f,1.f,f)));
  rl+=(rnd()-rl)*.05f;float grain=rl*(.6f+.4f*fabsf(rnd()));
  float v=grain*speed*.45f*S(.30f,.36f,t);add(L,i,v*.8f);add(R,i,v);
 }
 // 6. Music box: an original phrase in G major, eighths at 96 bpm
 float e=60.f/96/2;int mel[]={74,79,78,74,71,74,76,-1,74,79,81,79,78,76,74,-1,71};
 for(int k=0;k<17;k++)if(mel[k]>0)tine(.25f+k*e,mel[k],k%4==0?.11f:.08f);
 float stop=sec(.884f);
 int chord[]={67,71,74,79,83,86};
 for(int k=0;k<6;k++)tine(stop+.035f*k,chord[k],.075f,1.4f);
 // simple stereo reverb on the music (feedback combs)
 int dl[]={1687,2053,2389,2791};std::vector<float> wet(N);
 for(int c2=0;c2<4;c2++){std::vector<float> buf(N);
  for(int i=0;i<N;i++){buf[i]=music[i]+(i>=dl[c2]?buf[i-dl[c2]]*.62f:0);wet[i]+=buf[i]*.18f;}}
 for(int i=0;i<N;i++){L[i]+=music[i]*.9f+wet[i];R[i]+=music[i]*.9f+(i>211?wet[i-211]:0);}
 // master: fade out, normalise to -1 dBFS
 float peak=0;for(int i=0;i<N;i++){float t=i/float(SR),f=fminf(1.f,(DUR-t)/.12f);L[i]*=f;R[i]*=f;peak=fmaxf(peak,fmaxf(fabsf(L[i]),fabsf(R[i])));}
 float g=.89f/peak;
 FILE*o=fopen("score.wav","wb");int bytes=N*4;
 auto w32=[&](uint32_t v){fwrite(&v,4,1,o);};auto w16=[&](uint16_t v){fwrite(&v,2,1,o);};
 fwrite("RIFF",1,4,o);w32(36+bytes);fwrite("WAVEfmt ",1,8,o);w32(16);w16(1);w16(2);w32(SR);w32(SR*4);w16(4);w16(16);fwrite("data",1,4,o);w32(bytes);
 for(int i=0;i<N;i++){w16(int16_t(L[i]*g*32767));w16(int16_t(R[i]*g*32767));}
 fclose(o);printf("peak %.3f, stop at %.2fs\n",peak,stop);
}
