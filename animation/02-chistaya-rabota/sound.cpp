// Score for "Чистая работа". Frame numbers match yard.hpp (24 fps, 240 frames).
#include <cstdio>
#include <cstdint>
#include <cmath>
#include <vector>
const int SR=48000;const float DUR=10.f;const int N=int(SR*DUR);
std::vector<float> L(N),R(N),mus(N);
uint32_t rs=777;float rnd(){rs=rs*1664525u+1013904223u;return (rs>>8)*0x1p-24f*2-1;}
float fr(float f){return f/24.f;}
float m2f(float m){return 440.f*powf(2.f,(m-69)/12.f);}
void add(int i,float l,float r){if(i>=0&&i<N){L[i]+=l;R[i]+=r;}}
void addm(int i,float v){if(i>=0&&i<N)mus[i]+=v;}
float clampf(float x,float a,float b){return x<a?a:x>b?b:x;}
// marimba: bright mallet with fast-decaying fourth partial
void marimba(float at,float m,float amp){
 float f=m2f(m);int s=int(at*SR);
 for(int k=0;k<SR*0.9f;k++){float t=k/float(SR);
  float v=(sinf(2*M_PI*f*t)*expf(-t*5)+.35f*sinf(2*M_PI*f*4.f*t)*expf(-t*25))*fminf(1,t/.002f);addm(s+k,v*amp);}
}
// brassy note with optional slide: band-limited saw through a soft filter
void brass(float at,float len,float m0,float m1,float amp,float wah=0){
 int s=int(at*SR);float ph=0,lp=0,lp2=0;
 for(int k=0;k<int(len*SR);k++){float t=k/float(SR),u=t/len;
  float f=m2f(m0+(m1-m0)*u*u)*(1+.006f*sinf(2*M_PI*5.5f*t));ph+=f/SR;ph-=floorf(ph);
  float saw=0;for(int h=1;h<=10;h++)saw+=sinf(2*M_PI*h*ph)/h;
  float env=fminf(1,t/.04f)*fminf(1,(len-t)/.08f);
  float cut=.05f+.12f*env*(1-wah*.5f*(1+cosf(2*M_PI*u*2)));
  lp+=(saw-lp)*cut;lp2+=(lp-lp2)*cut;addm(s+k,lp2*env*amp);}
}
void noiseBurst(float at,float len,float amp,float cutA,float cutB,float pan=0,float attack=.005f,float rough=0){
 int s=int(at*SR);float a=0,b=0;
 for(int k=0;k<int(len*SR);k++){float t=k/float(SR),u=t/len;
  float c=cutA+(cutB-cutA)*u;a+=(rnd()-a)*c;b+=(a-b)*c;
  float env=fminf(1,t/attack)*(1-u)*(1-u)*(1+rough*rnd());
  float v=b*env*amp;add(s+k,v*(1-pan*.5f),v*(1+pan*.5f));}
}
void thump(float at,float amp,float pitch,float decay=30){
 int s=int(at*SR);
 for(int k=0;k<SR*.5f;k++){float t=k/float(SR);
  float v=sinf(2*M_PI*(pitch*t-pitch*.35f*t*t*3))*expf(-t*decay)*amp;add(s+k,v,v);}
}
int main(){
 // wind bed, quiet; it is all that is left in the comedy pause
 {float a=0,b=0,c=0,sl=0;for(int i=0;i<N;i++){float t=i/float(SR);
  a+=(rnd()-a)*.04f;b+=(a-b)*.04f;sl+=(b-sl)*.005f;c=b-sl;
  float g=(.5f+.5f*sinf(t*1.1f)*sinf(t*.43f+2))*fminf(1,t/.5f)*fminf(1,(DUR-t)/.3f);
  add(i,c*1.1f*g,c*1.1f*g*.9f);}}
 // shovel: scrape on the paving during each push, scoop crunch, whoosh of the toss, plop on the bank
 for(float p:{0.f,36.f,228.f}){
   noiseBurst(fr(p+1),fr(9),.28f,.25f,.35f,-.1f,.03f,.8f);
   noiseBurst(fr(p+9),.12f,.35f,.08f,.03f,-.1f);
 }
 for(float tf:{25.f,61.f}){
   noiseBurst(fr(tf-6),.25f,.15f,.03f,.25f,.3f,.08f);
   thump(fr(tf+10),.35f,95,40);noiseBurst(fr(tf+10),.15f,.3f,.06f,.02f,.6f);
 }
 thump(fr(78),.25f,140,45);noiseBurst(fr(78),.06f,.2f,.2f,.05f,.4f);
 // creak of the canopy (wood: an irregular pulse train through a resonance)
 {int s=int(fr(110)*SR),e=int(fr(127)*SR);float ph=0,y1=0,y2=0;
  for(int i=s;i<e;i++){float t=(i-s)/float(SR),u=(i-s)/float(e-s);
   float rate=60+40*sinf(t*9)+30*u;ph+=rate/SR;float imp=0;if(ph>1){ph-=1;imp=1+.5f*rnd();}
   float f=700+200*sinf(t*3),r=.995f,w=2*M_PI*f/SR;float y=imp+2*r*cosf(w)*y1-r*r*y2;y2=y1;y1=y;
   float env=sinf(M_PI*u)*(.4f+.6f*u);add(i,y*.02f*env,y*.016f*env);}}
 // slide whoosh, then the big WHUMP and a scatter of chunks
 noiseBurst(fr(126),fr(10),.3f,.02f,.2f,-.4f,.15f);
 thump(fr(136),1.f,62,12);noiseBurst(fr(136),.6f,.8f,.06f,.01f,-.3f,.003f);
 for(int i=0;i<6;i++)thump(fr(138+i*2.2f),.18f,110+20*i,40);
 // hat pops: a springy boing up, a soft pat when it lands crooked
 {int s=int(fr(140)*SR);for(int k=0;k<SR*.45f;k++){float t=k/float(SR);
   float f=300+250*expf(-t*6)*(1+.25f*sinf(2*M_PI*14*t));
   static float ph=0;ph+=f/SR;float v=sinf(2*M_PI*ph)*expf(-t*5)*.25f;addm(s+k,v);}}
 thump(fr(150),.15f,180,50);
 // music: perky marimba while he works, a little proud fanfare, silence, the sad trombone sigh
 float b=60.f/132/2; // eighths at 132 bpm
 int tune[]={72,76,79,76,74,77,81,77,72,76,79,84,83,79,77,74,72,-1,79,76,74,77,76,72,-1,-1,72,76,79,76,74,77,81,77};
 for(int k=0;k<34;k++){float at=.05f+k*b;if(at>fr(76))break;if(tune[k]>0)marimba(at,tune[k],.12f);
   if(k%4==0)marimba(at,tune[k]-24,.1f);}
 // proud fanfare (90-108)
 brass(fr(88),.22f,67,67,.10f);brass(fr(94),.22f,72,72,.10f);brass(fr(100),.6f,76,76,.11f);
 marimba(fr(100),88,.06f);marimba(fr(102),91,.05f);
 // after the stare: wah-wah-wah-waaah on the sigh (198-224)
 brass(fr(198),.42f,55,54,.13f,1);brass(fr(209),.42f,54,53,.13f,1);brass(fr(220),.42f,53,52,.13f,1);brass(fr(231),.9f,52,50,.14f,1);
 // back to work: the marimba picks up again under the last push
 for(int k=0;k<4;k++)marimba(fr(228)+k*b,tune[k],.09f);
 // room on the music, mix, fade, normalise
 int dl[]={1871,2251,2647};std::vector<float> wet(N);
 for(int c=0;c<3;c++){std::vector<float> buf(N);for(int i=0;i<N;i++){buf[i]=mus[i]+(i>=dl[c]?buf[i-dl[c]]*.5f:0);wet[i]+=buf[i]*.12f;}}
 float peak=0;
 for(int i=0;i<N;i++){float t=i/float(SR),f=fminf(1,(DUR-t)/.15f);
  L[i]=(L[i]+mus[i]+wet[i])*f;R[i]=(R[i]+mus[i]+(i>173?wet[i-173]:0))*f;peak=fmaxf(peak,fmaxf(fabsf(L[i]),fabsf(R[i])));}
 float g=.89f/peak;FILE*o=fopen("score.wav","wb");int bytes=N*4;
 auto w32=[&](uint32_t v){fwrite(&v,4,1,o);};auto w16=[&](uint16_t v){fwrite(&v,2,1,o);};
 fwrite("RIFF",1,4,o);w32(36+bytes);fwrite("WAVEfmt ",1,8,o);w32(16);w16(1);w16(2);w32(SR);w32(SR*4);w16(4);w16(16);fwrite("data",1,4,o);w32(bytes);
 for(int i=0;i<N;i++){w16(int16_t(clampf(L[i]*g,-1,1)*32767));w16(int16_t(clampf(R[i]*g,-1,1)*32767));}
 fclose(o);printf("peak %.2f\n",peak);
}
