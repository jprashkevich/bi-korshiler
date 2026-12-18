#pragma once
// "Чистая работа": a clay neighbour clears the path, the canopy drops its snow on it.
namespace yard {
const V snow=rgb(0xf3f6fb),snowShade=rgb(0xdfe7f2),pave=rgb(0x8d8178),plaster=rgb(0xe9c98c),plinth=rgb(0x9b6b52),
 door=rgb(0x2f6150),coat=rgb(0x35506d),trousers=rgb(0x2b2f3a),felt=rgb(0x7b706a),skin=rgb(0xf09a62),cheek=rgb(0xe8604f),
 fur=rgb(0x7a4a2c),scarf=rgb(0xd8342c),mitt=rgb(0xe7b43a),blade=rgb(0x2f78c8),handle=rgb(0xc58b4e),black=rgb(0x251621),white=rgb(0xfff4e2);

// Rounded, thumb-pressed lump: the basic unit of every clay form here.
void lump(Stage&d,V c,V size,V hue,M R={},float bevel=.8f,int res=24,float rough=.05f){
 d.globe(WAX,res,res/2,[&](V q,float u,float v){
   V b{spow(q.x,bevel),spow(q.y,bevel),spow(q.z,bevel)};
   V local=b*size;
   local=local*(1+rough*(noise(q*2.3f+c)+.35f*noise(q*6.1f)));
   return Vertex{c+R*local,hue*(1+.035f*noise(b*4+c)),b*size};
 });
}

// ---------- Timeline ----------
struct Pose{
 V N,G;           // shovel neck (blade end) and grip, in the man's local frame
 float bend,twist,headYaw,headPitch,gx,gy,smile,brow,squash,puff,eye,hatLift,hatTilt,droop,load,both;
};
Pose P(V N,V G,float bend,float twist=0,float hy=0,float hp=.1f,float gx=0,float gy=0,float smile=0,float brow=0,
       float squash=1,float puff=0,float eye=1,float hatLift=0,float hatTilt=0,float droop=0,float load=0,float both=0){
 return {N,G,bend,twist,hy,hp,gx,gy,smile,brow,squash,puff,eye,hatLift,hatTilt,droop,load,both};
}
Pose lerp(const Pose&a,const Pose&b,float t){
 auto m=[&](float x,float y){return x+(y-x)*t;};
 return {mix(a.N,b.N,t),mix(a.G,b.G,t),m(a.bend,b.bend),m(a.twist,b.twist),m(a.headYaw,b.headYaw),m(a.headPitch,b.headPitch),
  m(a.gx,b.gx),m(a.gy,b.gy),m(a.smile,b.smile),m(a.brow,b.brow),m(a.squash,b.squash),m(a.puff,b.puff),m(a.eye,b.eye),
  m(a.hatLift,b.hatLift),m(a.hatTilt,b.hatTilt),m(a.droop,b.droop),m(a.load,b.load),m(a.both,b.both)};
}
// Shovel keys in the man's frame (+z is where he faces).
const V downN{0,.13f,1.35f},downG{.35f,1.45f,.1f};
const V pushN{0,.13f,1.75f},pushG{.3f,1.4f,.5f};
const V liftN{.1f,1.f,1.4f},liftG{.4f,1.85f,.2f};
const V tossN{1.45f,1.55f,.7f},tossG{.45f,1.85f,.05f};
const V standN{.85f,.13f,.45f},standG{.85f,2.05f,.45f};

Pose timeline(float f){
 struct K{float f;Pose p;};
 // Comedy beats: two scoops, the proud pause, the drop, the stare, the sigh, back to work.
 static const K keys[]={
  {0,  P(downN,downG,.55f,0,0,.35f,0,-.5f,0,-.4f,1,0,.75f)},
  {9,  P(pushN,pushG,.62f,0,0,.35f,0,-.5f,0,-.5f,1,0,.7f)},
  {17, P(liftN,liftG,.35f,.1f,0,.2f,0,-.3f,0,-.3f,1.03f,0,.8f,0,0,0,1)},
  {25, P(tossN,tossG,.2f,.55f,.3f,.1f,.4f,0,0,-.2f,1,0,.85f,0,0,0,1)},
  {27, P(tossN,tossG,.2f,.55f,.3f,.1f,.4f,0,0,-.2f,1,0,.85f)},
  {36, P(downN+V{-.15f,0,0},downG,.55f,0,0,.35f,0,-.5f,0,-.4f,1,0,.75f)},
  {45, P(pushN+V{-.15f,0,0},pushG,.62f,0,0,.35f,0,-.5f,0,-.5f,1,0,.7f)},
  {53, P(liftN,liftG,.35f,.1f,0,.2f,0,-.3f,0,-.3f,1.03f,0,.8f,0,0,0,1)},
  {61, P(tossN,tossG,.2f,.55f,.3f,.1f,.4f,0,0,-.2f,1,0,.85f,0,0,0,1)},
  {63, P(tossN,tossG,.2f,.55f,.3f,.1f,.4f,0,0,-.2f,1,0,.85f)},
  {78, P(standN,standG,0,0,0,.05f,0,0,.3f,0,1,0,1,0,0,0,0,1)},
  // proud: turns to look back along the path at the door, chest swells
  {90, P(standN,standG,0,.1f,.45f,.15f,.8f,-.4f,.8f,.4f,1.04f,.6f,1,0,0,0,0,1)},
  {102,P(standN,standG,0,-.05f,-.15f,-.08f,-.2f,.1f,1,.5f,1.06f,1,1,0,0,0,0,1)},
  {110,P(standN,standG,0,-.05f,-.15f,-.1f,0,.1f,1,.5f,1.06f,1,.2f,0,0,0,0,1)},
  {122,P(standN,standG,0,-.05f,-.15f,-.04f,0,.1f,1,.5f,1.05f,.9f,.2f,0,0,0,0,1)},
  {130,P(standN,standG,0,-.05f,-.1f,0,0,0,.9f,.4f,1.03f,.8f,.9f,0,0,0,0,1)},
  // the slab lands at 136: jolt, hat pops
  {135,P(standN,standG,0,-.05f,-.1f,0,0,0,.9f,.4f,1,.8f,1,0,0,0,0,1)},
  {138,P(standN,standG,0,-.05f,-.1f,-.05f,0,.1f,0,1.2f,.86f,0,1.45f,.2f,0,0,0,1)},
  {142,P(standN,standG,0,-.05f,-.1f,.05f,0,.2f,-.2f,1.4f,1.12f,0,1.5f,.75f,-.2f,.3f,0,1)},
  {152,P(standN,standG,0,-.05f,-.1f,0,0,.1f,-.3f,1.3f,1,0,1.45f,0,.32f,.6f,0,1)},
  // slowly turns round to see what happened
  {166,P(standN,standG,0,-.7f,-1.25f,.2f,-.9f,-.4f,-.4f,1.0f,1,0,1.3f,0,.32f,.8f,0,1)},
  {172,P(standN,standG,0,-.7f,-1.25f,.2f,-.9f,-.4f,-.4f,1.0f,1,0,1.3f,0,.32f,.8f,0,1)},
  // slowly to camera, deadpan
  {186,P(standN,standG,0,0,0,.05f,0,0,-.5f,-.1f,1,0,.55f,0,.32f,1,0,1)},
  {196,P(standN,standG,0,0,0,.05f,0,0,-.5f,-.1f,1,0,.55f,0,.32f,1,0,1)},
  // sigh
  {204,P(standN,standG,0,0,0,-.08f,0,.1f,-.5f,.2f,1.07f,.5f,.5f,0,.32f,1,0,1)},
  {214,P(standN,standG,.12f,0,0,.2f,0,-.2f,-.5f,-.3f,.92f,0,.45f,0,.32f,1,0,1)},
  // back to work
  {228,P(downN,downG,.5f,0,0,.35f,0,-.5f,-.2f,-.6f,1,0,.7f,0,.32f,.8f)},
  {239,P(pushN,pushG,.62f,0,0,.35f,0,-.5f,-.2f,-.6f,1,0,.7f,0,.32f,.8f)},
 };
 int n=sizeof(keys)/sizeof(keys[0]);
 if(f<=keys[0].f)return keys[0].p;
 for(int i=0;i+1<n;i++)if(f<=keys[i+1].f){
   float t=smooth((f-keys[i].f)/(keys[i+1].f-keys[i].f));
   return lerp(keys[i].p,keys[i+1].p,t);
 }
 return keys[n-1].p;
}

// ---------- Set ----------
float bank(float x,float z){
 float edge=s(1.3f,1.9f,abs(x))*.42f*s(7.5f,3.5f,z);
 float pile=edge*(1+.25f*noise(V{x*1.7f,0,z*1.3f}));
 return pile+.03f+.02f*noise(V{x*4,0,z*4});
}
void set(Stage&d,float f){
 // snowy ground with a cleared path; the strip ahead of the man thins with each scoop
 float left=1-.45f*s(17,25,f)-.55f*s(53,61,f);
 d.grid(WAX,120,90,[&](float u,float v){
   float x=-7+14*u,z=-3+10*v;
   float y=bank(x,z);
   bool path=abs(x)<1.3f;
   float ahead=0;
   y=path?.015f+ahead:y;
   V p{x,y,z};
   V col=path&&ahead<.05f?mix(pave,snowShade,.18f*noise(V{x*3,0,z*3})):snow;
   return Vertex{p,col,p*.6f};});
 for(int i=0;i<5;i++){float k=left;if(k<.08f)break;V o{1.05f+(i-2)*.28f,.05f,3.0f+.12f*sinf(i*2.3f)};
   float r=(.3f+.1f*noise(V{float(i),3,1}))*k;lump(d,o,{r*1.2f,r*.7f,r},snow,ry(i*1.3f),.95f,18,.2f);}
 // wall, plinth, door, step, window
 box(d,WAX,{0,3.2f,-3.15f},{7.5f,3.3f,.18f},plaster);
 box(d,WAX,{0,.35f,-2.95f},{7.5f,.35f,.06f},plinth);
 box(d,WAX,{0,1.75f,-2.93f},{.98f,1.75f,.07f},door);
 box(d,WAX,{0,1.75f,-2.96f},{1.12f,1.88f,.05f},white*.92f);
 d.ell(LAMP,{0,2.75f,-2.85f},{.36f,.22f,.03f},rgb(0xffc46b)*1.3f);
 d.ell(GOLD,{.68f,1.7f,-2.82f},gray(.07f),rgb(0xffc044));
 box(d,WAX,{0,.12f,-2.55f},{1.35f,.12f,.45f},rgb(0xb5a79c));
 for(float wx:{-3.f,3.f}){
   box(d,WAX,{wx,2.6f,-3.0f},{.75f,.85f,.04f},white);
   d.ell(LAMP,{wx,2.6f,-2.95f},{.62f,.72f,.02f},rgb(0xffb35c)*1.25f,{},24);
   box(d,WAX,{wx,2.6f,-2.93f},{.05f,.75f,.03f},white);box(d,WAX,{wx,2.6f,-2.93f},{.65f,.05f,.03f},white);
   lump(d,{wx,1.78f,-2.85f},{.82f,.1f,.2f},snow,{},.6f,20);
 }
 // roof edge with icicles
 box(d,WAX,{0,6.55f,-3.0f},{7.6f,.12f,.45f},plinth);
 lump(d,{0,6.75f,-3.0f},{7.7f,.2f,.5f},snow,{},.55f,40,.04f);
 for(int i=0;i<15;i++){float x=-6.6f+i*.95f+.2f*noise(V{float(i),1,0});float L=.25f+.35f*noise(V{float(i),2,0});
   turn(d,GLAZE,{x,6.45f,-2.6f},{},rgb(0xd7ecff),{{-L,.004f},{-L*.5f,.03f},{0,.06f}},10);}
 // canopy on brackets
 M tilt=rx(.1f);V cp{0,4.25f,-2.3f};
 box(d,WAX,cp,{1.7f,.09f,.85f},rgb(0x8a5a44),tilt);
 for(float bx:{-1.4f,1.4f})d.bar(METALDARK,{bx,3.55f,-3.05f},{bx,4.18f,-1.55f},.04f,gray(60));
 d.ell(LAMP,{0,4.0f,-2.6f},{.12f,.09f,.12f},rgb(0xfff0c0)*1.6f);
}

// The canopy's slab: creeps (112-126), slides off and falls (126-136), lands as a heap.
void slabFall(Stage&d,float f){
 V home{-.3f,4.62f,-2.25f};
 float creep=.16f*s(110,126,f);
 if(f<136){
   float t=max(0.f,(f-126)/24.f);
   V p=home+V{0,-.1f*creep,creep+2.1f*t}-Y*(30.f*t*t);
   M R=rx(.1f+2.2f*s(126,136,f));
   lump(d,p,{1.62f,.36f,.82f},snow,R,.55f,40,.06f);
   return;
 }
 // heap on the path in front of the door, with a few chunks rolling out and a puff that sinks
 float settle=s(136,141,f);
 V heap{-.4f,.32f,-1.1f};
 lump(d,heap+V{0,.12f*(1-settle),0},{2.0f,.62f*(.75f+.25f*settle)+.15f*(1-settle),1.35f},snow,{},.95f,44,.18f);
 for(int i=0;i<6;i++){float a=i*1.05f;V o=heap+V{.85f*cosf(a)*(.4f+.3f*(i%2)),.4f*settle+.1f,.6f*sinf(a)*(.4f+.3f*(i%2))};
   float r=.35f+.15f*noise(V{float(i),9,1});lump(d,o,{r*1.1f,r*.7f*settle+.05f,r},snow,ry(a),.95f,20,.2f);}
 for(int i=0;i<9;i++){
   float a=i*2.1f+.4f,dist=1.1f+.9f*noise(V{float(i),5,0});
   float t=s(136,150,f);
   V p=heap+V{cosf(a)*dist*(.55f+.45f*t),.12f+.35f*sinf(pi*t)*(1-t),sinf(a)*dist*.8f*(.55f+.45f*t)};
   float r=.13f+.12f*noise(V{float(i),6,0});
   lump(d,p,{r,r*.85f,r},snow,ry(a),.6f,14,.15f);
 }
 if(f<152){
   float t=(f-136)/16.f;
   for(int i=0;i<26;i++){
     float a=i*2.39f;float r=(.8f+1.6f*noise(V{float(i),7,0}))*sqrtf(t)*1.4f;
     V p=heap+V{cosf(a)*r,.3f+1.2f*t*noise(V{float(i),8,0}),sinf(a)*r*.7f};
     float sz=.11f*(1-t)+.02f;
     d.ell(WAX,p,gray(sz),snow,{},8);
   }
 }
}

// ---------- The neighbour ----------
void man(Stage&d,const Pose&a,float f){
 V root{1.05f,0,1.25f};M Y0=ry(.35f);
 auto W=[&](V p){return root+Y0*p;};
 M T=ry(a.twist)*rx(a.bend);
 V hip{0,.95f,0};
 float sz=a.squash,wide=1/sqrtf(sz);
 // legs and felt boots (valenki)
 for(float h:{-1.f,1.f}){
   V foot{.36f*h,.0f,(a.bend>.3f?.25f:0)*(h<0?1.f:-.3f)};
   V top=hip+V{.3f*h,0,0};
   V k=knee(top,foot+Y*.55f,.36f,.36f,Z);
   d.tube(WAX,8,12,[&](float t){return W(bez(top,k,foot+Y*.55f,t));},trousers,.22f,.21f);
   lump(d,W(foot+V{0,.32f,.05f}),{.24f,.36f,.27f},felt,Y0,.7f,20,.04f);
   lump(d,W(foot+V{0,.1f,.15f}),{.25f,.14f,.36f},felt*.9f,Y0,.6f,20,.04f);
 }
 // coat body: egg with squash/stretch and a proud chest
 V bodyC=hip+T*V{0,.78f*sz,0};
 lump(d,W(bodyC),{.84f*wide+.06f*a.puff,1.02f*sz,.7f*wide+.12f*a.puff},coat,Y0*T,.82f,40,.03f);
 lump(d,W(hip+T*V{0,.45f*sz,.55f+.06f*a.puff}),{.5f,.45f*sz,.22f},coat*1.08f,Y0*T,.8f,24,.03f);
 for(int i=0;i<3;i++)d.ell(GOLD,W(hip+T*V{0,(.35f+.38f*i)*sz,.71f+.09f*a.puff-.04f*abs(i-1.f)}),gray(.06f),rgb(0xffc044),Y0*T,10);
 lump(d,W(hip+T*V{0,.1f,0}),{.88f*wide,.18f,.74f*wide},rgb(0x2b3e55),Y0*T,.7f,28,.03f);
 // scarf
 V neck=hip+T*V{0,1.72f*sz,0};
 d.ring(WAX,W(neck),Y0*T*rx(pi/2),.4f,.15f,scarf,30,10);
 d.tube(WAX,10,10,[&](float t){return W(neck+T*V{.28f,-.1f-.55f*t,.38f+.08f*sinf(t*3+f*.1f)});},scarf,.12f,.1f);
 // arms to the shovel
 M B=Y0;
 V G=a.G,N=a.N;V axis=norm(N-G);
 V rightHand=G+axis*.08f,leftHand=mix(G+axis*.6f,G+V{-.12f,-.02f,.04f},a.both);
 for(float h:{-1.f,1.f}){
   V sh=hip+T*V{.7f*h,1.42f*sz,.05f};
   V hand=h>0?rightHand:leftHand;
   V dir=hand-sh;float L=len(dir);if(L>1.6f)hand=sh+dir*(1.6f/L);
   V el=knee(sh,hand,.82f,.82f,V{h*.8f,-.6f,-.3f});
   d.tube(WAX,10,12,[&](float t){return W(bez(sh,el,hand,t));},coat,.21f,.18f);
   lump(d,W(hand),{.2f,.18f,.2f},mitt,B,.7f,18,.05f);
 }
 // shovel: wooden handle with a T-grip, blue plastic blade
 d.bar(WOOD,W(G),W(N),.055f,handle,10);
 V side=norm(cross(axis,Y));if(len2(side)<.01f)side=X;
 d.bar(WOOD,W(G-side*.16f),W(G+side*.16f),.05f,handle,8);
 V bladeNormal=norm(cross(side,axis));
 d.grid(PLASTIC,10,8,[&](float u,float v){
   V p=N+side*((u-.5f)*.78f)+axis*(.05f+.62f*v)+bladeNormal*(.12f*sq(u-.5f)*4-.05f*v);
   return Vertex{W(p),blade,p};});
 // snow riding on the blade, then thrown to his right
 float throw1=s(25,34,f)*(f<36),throw2=s(61,70,f)*(f>=55);
 float thrown=max(throw1,throw2);
 if(a.load>.05f&&thrown<.02f)lump(d,W(N+axis*.4f+bladeNormal*.12f),{.32f,.14f,.26f},snow,B,.6f,16,.12f);
 for(float tf:{25.f,61.f}){
   float t=(f-tf)/10.f;if(t<0||t>1.6f)continue;
   V start=tossN+axis*.3f,end=V{2.6f,.55f,.9f+(tf>30?.5f:0)};
   float tt=min(1.f,t);V p=mix(start,end,tt)+Y*(1.2f*sinf(pi*tt));
   lump(d,W(p),{.3f,.16f+.06f*tt,.28f},snow,ry(tt*2),.6f,16,.14f);
 }
 // head
 M H=Y0*T*rx(-a.bend*.7f)*ry(a.headYaw-a.twist*.4f)*rx(a.headPitch);
 V hc=W(neck)+H*V{0,.62f,.02f};
 auto put=[&](V p,V r,V hue,M R={},float b=.8f,int n=20,float rough=.03f){lump(d,hc+H*p,r,hue,H*R,b,n,rough);};
 put({0,0,0},{.62f,.6f,.58f},skin,{},.9f,40,.02f);
 for(float h:{-1.f,1.f}){
   put({.34f*h,-.13f,.44f},{.14f,.1f,.06f},cheek);
   float open=.15f*a.eye;
   V e{.2f*h,.12f,.5f};
   put(e,{.13f,max(.012f,open),.08f},white,{},.85f,22,.01f);
   if(a.eye>.15f){
     V pp=e+V{.06f*a.gx,.05f*a.gy*a.eye,.07f};
     put(pp,{.055f,.06f*min(1.f,a.eye),.03f},black,{},.85f,14,0);
     put(pp+V{-.02f,.025f,.025f},gray(.016f),white,{},.9f,8,0);
   }
   // brows
   float lift=.06f*a.brow;
   d.tube(WAX,8,8,[&](float t){V p=e+V{h*(-.12f+.26f*t),.2f+open*.6f+lift+.04f*sinf(pi*t)-(h*a.brow<0?0:0)+(.05f*(t-.5f))*(-a.brow*.0f),.03f};return hc+H*p;},black,.035f,.025f);
   // moustache: curls lift with pride, droop with disappointment
   float up=.12f*a.smile-.16f*a.droop;
   d.tube(WAX,16,10,[&](float t){V p=bez(V{.02f*h,-.17f,.64f},V{.25f*h,-.3f,.6f},V{.4f*h,-.18f+up,.45f},V{.36f*h,-.07f+up*1.4f,.4f},t);return hc+H*p;},rgb(0x6b3b22),.07f,.025f);
 }
 put({0,-.04f,.62f},{.16f,.14f,.15f},rgb(0xf0784e),{},.85f,24);
 // mouth: a short clay bead whose ends tip with the mood
 d.tube(WAX,10,8,[&](float t){float x=(t-.5f)*.22f;V p{x,-.33f+.5f*sq(x)*(a.smile*4)-.02f*a.smile+.0f,.52f};return hc+H*p;},rgb(0x7a2730),.03f);
 // ushanka with ear flaps; it can pop off and land crooked
 M hatR=rz(a.hatTilt)*rx(-.1f*a.hatLift);
 V hb=V{0,.36f+.75f*a.hatLift,-.02f};
 put(hb,{.68f,.4f,.66f},fur,hatR,.75f,36,.1f);
 put(hb+hatR*V{0,.12f,.45f},{.6f,.2f,.18f},fur*1.1f,hatR*rx(-.3f),.7f,24,.1f);
 for(float h:{-1.f,1.f})put(hb+hatR*V{.62f*h,-.42f,0},{.13f,.33f,.28f},fur,hatR*rz(h*(.12f+.06f*sinf(f*.3f))),.7f,18,.1f);
}

void scene(Stage&d){
 float f=d.frame;
 Pose a=timeline(f);
 // camera: wide for the action, a push-in for the stare, back out for work
 float push=s(170,190,f)*(1-s(208,226,f));
 V target=mix(V{.2f,2.4f,-.3f},V{1.1f,2.9f,1.2f},push);
 V eye=target+V{.9f,2.9f,10.8f}*mix(1.f,.8f,push);
 float width=mix(7.4f,4.4f,push)*(d.h>d.w?1.f:1.6f);
 d.view(eye,target,width,V{1.1f,2.9f,1.3f},12);
 d.sun({1.05f,.78f,.75f},{0,2,0},16);
 d.key={1.02f,.86f,.66f};d.edge={.5f,.6f,.8f};d.sky=rgb(0xa7c3e6);d.ground=rgb(0xe6edf6);
 d.ambient=.33f;d.fill=.2f;d.keep=.6f;d.fogStart=9;d.fogEnd=30;d.fogColour=rgb(0xc9d6e8);d.fogAmount=.25f;
 d.zenith=rgb(0x8fb2dc);d.horizon=rgb(0xe9eef6);d.grain=2.f;d.bloom=.08f;d.vignette=.5f;d.aoStrength=1.1f;
 set(d,f);slabFall(d,f);man(d,a,f);
}
}
