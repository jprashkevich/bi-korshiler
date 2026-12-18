// "Огонёк напротив": a boy at his window answers a neighbour's new garland with a torch.
namespace lights {
V sweater=rgb(0xd0533a),skin=rgb(0xf2b48c),hair=rgb(0x6b3f26),frame=rgb(0xf1ece2),wall=rgb(0x8a5d45),
  facade=rgb(0xb98a6a),warm=rgb(0xffc56e),dim=rgb(0x2d3a5e),shawl=rgb(0x7d4b7a),grey=rgb(0xd9d4cc),coal=rgb(0x2a2236);
const V bulbs[]={rgb(0xff4d3d),rgb(0xffd25a),rgb(0x4fe08a),rgb(0x5aa9ff),rgb(0xff8ad1)};
// Where her window sits across the yard
const V herWin{.55f,4.15f,-11.5f};
float torch(float f){return max(max(pulse(151,152,155,156,f),pulse(158,159,162,163,f)),pulse(165,166,169,170,f));}
float garlandOn(float f,int i){
 float lit=s(66+2.2f*i,68+2.2f*i,f);
 float off=max(pulse(181,182,186,187,f),pulse(192,193,197,198,f));
 return lit*(1-off);
}
void box(Stage&d,int m,V c,V r,V col){
 for(int a=0;a<3;a++)for(float sgn:{-1.f,1.f}){
   V n=a==0?X:a==1?Y:Z,u=a==0?Y:a==1?Z:X,v=a==0?Z:a==1?X:Y;
   float ru=a==0?r.y:a==1?r.z:r.x,rv=a==0?r.z:a==1?r.x:r.y,rn=a==0?r.x:a==1?r.y:r.z;
   d.grid(m,2,2,[&](float p,float q){V w=c+n*(sgn*rn)+u*((2*p-1)*ru)+v*((2*q-1)*rv*sgn);return Vertex{w,col,w};});
 }
}
// ---------- across the yard ----------
void yard(Stage&d,float f){
 // facade with a grid of windows; a few are lit, hers waits dark until 66
 auto wallPart=[&](float ax,float ay,float bx,float by){d.grid(HIDE,12,12,[&](float u,float v){V p{mix(ax,bx,u),mix(ay,by,v),-11.75f};float uu=(p.x+14)/28,vv=(p.y+1)/16;return Vertex{p,mix(facade,rgb(0x9a6d58),.3f*noise2(uu*9,vv*7)),p};});};
 float hx0=herWin.x-.62f,hx1=herWin.x+.62f,hy0=herWin.y-.87f,hy1=herWin.y+.87f;
 wallPart(-14,-1,hx0,15);wallPart(hx1,-1,14,15);wallPart(hx0,-1,hx1,hy0);wallPart(hx0,hy1,hx1,15);
 {float on=s(60,64,f);V back=mix(rgb(0x2a3050),rgb(0xf0b070),on);
  d.grid(on>.5f?BRIGHT:HIDE,8,8,[&](float u,float v){V p{hx0-.4f+(hx1-hx0+.8f)*u,hy0-.3f+(hy1-hy0+.6f)*v,-12.6f};return Vertex{p,on>.5f?mix(rgb(0xc98a52),rgb(0xf2c080),bell(len(V{p.x-herWin.x-.45f,p.y-herWin.y-.1f,0})/.9f)):back,p};});
  d.ell(on>.5f?BRIGHT:HIDE,{herWin.x+.45f,herWin.y+.1f,-12.4f},{.16f,.2f,.05f},mix(rgb(0x504a60),rgb(0xffe4b0),on),{},12);
  for(float sx:{-1.f,1.f})d.grid(HIDE,3,6,[&](float u,float v){V p{(sx<0?hx0:hx1)+sx*.1f*u-sx*.05f,hy0+(hy1-hy0)*v,-11.75f-.85f*u};return Vertex{p,back*.8f,p};});
  d.grid(HIDE,3,3,[&](float u,float v){V p{hx0+(hx1-hx0)*u,hy0,-11.75f-.85f*v};return Vertex{p,back*.7f,p};});}
 for(int fl=0;fl<4;fl++)for(int c=-5;c<=5;c++){
   V w{herWin.x+c*2.3f,1.1f+fl*3.05f,-11.6f};
   bool hers=c==0&&fl==1;
   bool lit=!hers&&rnd(fl*31+c*7+40)>.78f;
   V glass=lit?mix(warm,rgb(0xffe2a8),rnd(fl*13+c)):dim;
   if(hers){for(float sx:{-1.f,1.f}){box(d,HIDE,w+V{.67f*sx,0,-.02f},{.05f,1.0f,.05f},frame*.85f);box(d,HIDE,w+V{0,.95f*sx,-.02f},{.72f,.05f,.05f},frame*.85f);}}
   else box(d,HIDE,w+V{0,0,-.02f},{.72f,1.0f,.05f},frame*.85f);
   if(!hers)d.grid(lit?BRIGHT:HIDE,4,4,[&](float u,float v){V p=w+V{(u-.5f)*1.24f,(v-.5f)*1.75f,.05f};return Vertex{p,glass,p};});
   box(d,HIDE,w+V{0,0,.07f},{.04f,.88f,.03f},frame*.85f);
   box(d,HIDE,w+V{0,.2f,.07f},{.62f,.035f,.03f},frame*.85f);
   box(d,HIDE,w+V{0,-1.05f,.12f},{.82f,.06f,.18f},rgb(0xf8f9ff));
 }
 // snowy yard, pines, a lamp post with a warm head, the ground glow below it
 d.grid(HIDE,60,40,[&](float u,float v){V p{-14+28*u,-.02f+.05f*noise2(u*20,v*20),-11.5f+12*v};
   float pool=bell(len(V{p.x-2.4f,0,p.z+5.5f})/2.2f);
   return Vertex{p,mix(rgb(0xe8eefc),rgb(0xffd9a0),.6f*pool),p};});
 for(int i=0;i<6;i++){float x=-5.5f+2.4f*i+.6f*bipolar(i+3);snow::pine(d,{x,0,-8.5f+1.2f*bipolar(i+9)},2.2f+1.2f*rnd(i+4),i,rgb(0x1f4256));}
 d.bar(HIDE,{2.4f,0,-5.5f},{2.4f,3.3f,-5.5f},.06f,coal,8);
 d.ell(BRIGHT,{2.4f,3.4f,-5.5f},{.22f,.16f,.22f},rgb(0xffe0a0));
 // falling snow
 for(int i=0;i<260;i++){
   float a=rnd(i*31+5),b=rnd(i*31+6),c=rnd(i*31+7);
   V p={-5+10*a+.2f*sinf(.05f*f+i),7*frac(b-.0021f*f*(1+c))-.5f,-1.2f-10*c};
   float r=.012f+.03f*rnd(i*31+8);
   d.ell(BRIGHT,p,{r,r*1.1f,r},rgb(0xf4f8ff),{},6);
 }
 // her room behind the glass: the lamp, the garland arc and the neighbour
 V w{herWin.x,herWin.y,-11.6f};
 for(int i=0;i<14;i++){
   float u=i/13.f;
   V p=w+V{(u-.5f)*1.1f,.62f-.28f*sinf(pi*u),.1f};
   float on=garlandOn(f,i);
   d.ell(on>.5f?BRIGHT:HIDE,p,gray(.055f+.02f*on),mix(rgb(0x3a3550),bulbs[i%5]*1.15f,on),{},8);
 }
 // the neighbour: steps in at 54, reaches for the plug, admires, leans to the glass, waves
 float in=s(50,62,f),lean=s(168,178,f)*(1-s(240,256,f)),wave=pulse(212,218,248,254,f);
 V base=w+V{-.75f+.95f*in,-1.0f,-.55f+.25f*lean};
 if(in>.01f){
   d.ell(HIDE,base+V{0,.42f,0},{.3f,.5f,.2f},shawl,{},16);
   V head=base+V{.02f,1.08f+.03f*lean,0};
   d.ell(HIDE,head,{.14f,.16f,.14f},skin,{},14);
   d.ell(HIDE,head+V{0,.12f,-.04f},{.12f,.08f,.11f},grey,{},12);
   d.ell(HIDE,head+V{0,.2f,-.06f},gray(.065f),grey,{},10);
   for(float sx:{-1.f,1.f}){d.ring(MATTE,head+V{.055f*sx,.01f,.13f},{},.04f,.007f,coal,16,5);d.ell(MATTE,head+V{.055f*sx,.01f,.14f},gray(.012f),coal,{},6);}
   d.ell(HIDE,head+V{0,-.03f,.15f},{.025f,.03f,.03f},skin*.95f,{},8);
   d.path(MATTE,head+V{-.04f,-.08f,.13f},head+V{-.01f,-.095f,.135f},head+V{.02f,-.095f,.135f},head+V{.045f,-.08f,.13f},.006f,.004f,rgb(0x9a3b3b),6,4);
   for(float sx:{-1.f,1.f})d.ell(HIDE,head+V{.08f*sx,-.04f,.11f},gray(.025f),rgb(0xf08b7a),{},6);
   V sh=base+V{.22f,.78f,.05f};
   float up=wave*(.5f+.5f*sinf(f*.6f));
   V hand=mix(sh+V{.12f,-.35f,.08f},sh+V{.18f+.12f*up,.45f,.1f},wave);
   hand=mix(hand,sh+V{.3f,-.05f,.15f},pulse(178,182,198,202,f)); // to the switch
   d.bar(HIDE,sh,hand,.05f,shawl,6);d.ell(HIDE,hand,gray(.045f),skin,{},8);
 }
 // the torch reaches her window as a small bright spot on the frame
 float t=torch(f);
 if(t>.05f)d.ell(BRIGHT,w+V{-.62f,-.3f,.14f},{.14f*t,.14f*t,.01f},rgb(0xfff6d8),{},12);
}
// ---------- his room ----------
void room(Stage&d,float f){
 // wall with a tall window opening, white frame, the sill, a cactus
 float x0=-.62f,x1=.62f,y0=1.0f,y1=2.75f;
 auto panel=[&](float ax,float ay,float bx,float by){d.grid(HIDE,6,6,[&](float u,float v){V p{mix(ax,bx,u),mix(ay,by,v),0};return Vertex{p,wall,p};});};
 panel(-3,-1,x0-.08f,5);panel(x1+.08f,-1,3,5);panel(x0-.08f,-1,x1+.08f,y0-.05f);panel(x0-.08f,y1+.08f,x1+.08f,5);
 box(d,HIDE,{x0-.04f,(y0+y1)/2,.02f},{.06f,(y1-y0)/2+.08f,.08f},frame);
 box(d,HIDE,{x1+.04f,(y0+y1)/2,.02f},{.06f,(y1-y0)/2+.08f,.08f},frame);
 box(d,HIDE,{0,y1+.04f,.02f},{.7f,.06f,.08f},frame);
 box(d,HIDE,{0,1.95f,-.02f},{.62f,.03f,.03f},frame);
 box(d,HIDE,{0,(y0+y1)/2,-.02f},{.03f,(y1-y0)/2,.03f},frame);
 box(d,HIDE,{0,y0-.02f,.22f},{.9f,.04f,.3f},frame);
 d.ell(HIDE,{.42f,1.1f,.2f},{.08f,.08f,.08f},rgb(0xc4673e),{},12);
 d.ell(HIDE,{.42f,1.23f,.2f},{.05f,.1f,.05f},rgb(0x3f7a4a),{},12);
}
void boy(Stage&d,float f){
 float lift=s(102,114,f),reach=s(136,146,f),aim=s(146,150,f),lower=s(206,216,f),wave=pulse(214,220,252,258,f);
 float smile=s(200,212,f);
 V chest{-.3f,.86f+.08f*lift,.68f};
 d.ell(HIDE,chest,{.2f,.27f,.17f},sweater,rx(-.35f+.15f*lift),20);
 d.ring(HIDE,chest+V{0,.3f,-.06f},rx(pi/2-.3f),.11f,.04f,sweater*1.1f,20,6);
 // head: resting on the arms, then lifted to watch; looks up across the yard
 V head=V{-.3f,1.21f+.13f*lift,.4f+.04f*lift};
 M H=ry(.35f-.2f*lift)*rx(.32f-.55f*lift)*rz(.18f*(1-lift));
 auto at=[&](V q){return head+H*q;};
 d.ell(HIDE,head,{.13f,.145f,.135f},skin,H,24);
 d.ell(HIDE,head+H*V{0,.05f,.04f},{.135f,.11f,.12f},hair,H,18);
 for(int i=0;i<26;i++){
   float a=rnd(i+3)*tau,b=.35f+.6f*rnd(i+9);
   V p=V{sinf(a)*.14f*b,.08f+.08f*b,cosf(a)*.14f*b-.02f};
   if(p.z<-.06f&&p.y<.1f)continue;
   d.path(HIDE,at(p),at(p*1.08f+V{0,.03f,0}),at(p*1.1f+V{.02f,0,-.03f}),at(p*1.12f+V{.03f*bipolar(i),-.02f,-.05f}),.03f,.004f,mix(hair,rgb(0x8a5534),rnd(i)),5,5);
 }
 d.ell(HIDE,at({-.06f,.07f,-.02f}),{.12f,.1f,.12f},hair,H,16);
 d.ell(HIDE,at({.135f,0,0}),{.03f,.045f,.03f},skin*.95f,H,10);
 // eye (camera sees his right side), with a blink and wide-open surprise
 float blink=max(pulse(30,33,34,37,f),pulse(88,91,92,95,f));
 float open=(.55f+.45f*lift)*(1-.9f*blink);
 V e{.075f,.02f,-.12f};
 d.ell(MATTE,at(e),{.022f,.03f*open,.015f},coal,H,10);
 if(open>.3f)d.ell(BRIGHT,at(e+V{.008f,.01f,-.01f}),gray(.006f),white,H,6);
 d.ell(HIDE,at({.11f,-.04f,-.08f}),{.03f,.022f,.02f},rgb(0xf08b7a),H,10);
 d.path(MATTE,at({.04f,-.075f,-.125f}),at({.07f,-.08f+.01f*smile,-.115f}),at({.09f,-.07f+.02f*smile,-.1f}),at({.1f,-.06f+.03f*smile,-.09f}),.006f,.004f,rgb(0x9a3b3b),8,5);
 // arms: folded on the sill, the right one takes the torch from the sill and aims it; the left one waves
 V sill{-.2f,1.03f,.25f};
 V rSh=chest+V{.17f,.18f,-.05f},lSh=chest+V{-.17f,.18f,-.05f};
 V torchRest{.15f,1.03f,.18f};
 V rHand=mix(sill+V{.12f,.03f,-.02f},torchRest,reach*(1-aim));
 V aimPt=V{-.05f,1.42f,.05f};
 rHand=mix(rHand,aimPt,aim*(1-lower));rHand=mix(rHand,sill+V{.15f,.05f,0},lower);
 V lHand=sill+V{-.15f,.03f,0};
 float w=wave*(.5f+.5f*sinf(f*.55f));
 lHand=mix(lHand,lSh+V{.05f+.08f*w,.45f,-.25f},wave);
 for(auto [sh,hand]:{std::pair{rSh,rHand},std::pair{lSh,lHand}}){
   V el=ik(sh,hand,.24f,.24f,-Y+Z*.5f);
   d.loft(HIDE,8,10,[&](float u){return Vertex{bez(sh,el,hand,u),sweater,gray(.055f)};});
   d.ell(HIDE,hand,{.045f,.04f,.05f},skin,{},10);
 }
 // the torch: on the sill until he picks it up; its lens flares when clicked
 V tp=reach>.5f?rHand:torchRest;
 V dir=norm(mix(V{1,0,-.2f},herWin-tp,aim*(1-lower)));
 d.bar(HIDE,tp-dir*.05f,tp+dir*.12f,.025f,rgb(0x3a74c8),8,.03f);
 float t=torch(f);
 d.ell(t>.1f?BRIGHT:HIDE,tp+dir*.125f,{.03f,.03f,.03f},mix(rgb(0x99a3b5),rgb(0xfffbe8),t),{},8);
 if(t>.1f)d.ell(BRIGHT,tp+dir*.13f,gray(.07f*t),rgb(0xfffbe8),{},10);
}
}
V eSky(Stage&d,float x,float y){
 V v=d.ray(x,y);
 return mix(rgb(0x3b4a7a),rgb(0x121a3a),s(-.05f,.5f,v.y))*(1+.05f*noise2(v.x*9,v.y*14));
}
V eShade(Stage&d,int m,V p,V n,V eye,V c,V uv,int x,int y,float z){
 bool inside=p.z>-.3f||(p.z<-11.68f&&fabsf(p.x-lights::herWin.x)<.75f&&fabsf(p.y-lights::herWin.y)<1.f&&d.frame>=60);
 V lampDir=norm(V{.6f,.9f,1.2f});
 float k=s(-.6f,.95f,dot(n,inside?lampDir:d.lamp))*(inside?1.f:(.5f+.5f*d.shade(p,n)));
 V b=inside?mix(c*V{.36f,.3f,.36f}+rgb(0x2a1e30)*.3f,c*V{1.12f,.98f,.8f},k)
           :mix(c*V{.3f,.36f,.52f}+rgb(0x18234a)*.5f,c*V{.78f,.84f,1.f},k);
 if(!control){
   float wash=noise(uv*4.63f)+.54f*noise(uv*10.72f)+.27f*noise(uv*28.91f);
   float drag=noise2((uv.x+.44f*uv.y)*19,uv.y*62+12*uv.z);
   b=mix(b,white*(inside?.95f:.8f),.18f*s(.12f,.87f,wash)+.07f*s(.31f,.67f,drag));
   b=b*(.98f+.084f*wash-.12f*pow4(1-sat(dot(n,eye))));
 }
 return inside?b:mix(b,rgb(0x2b3762),s(4,20,z)*.35f);
}
void eScene(Stage&d){
 using namespace lights;
 float f=d.frame;
 // a slow drift toward the window, then a hold on the two of them
 bool her=(f>=64&&f<104)||(f>=172&&f<214);
 if(her){
   float k=f<104?s(64,104,f):s(172,214,f);
   V target=herWin+V{0,-.15f,0};
   V eye=target+V{.35f,-.35f,4.6f-.6f*k};
   d.view(eye,target,d.h>d.w?2.6f:4.6f,herWin,0,.0f);
 }else{
   float push=s(0,280,f);
   V target=mix(V{-.15f,1.62f,.1f},V{-.2f,1.55f,.25f},push);
   V eye=target+V{1.55f,-.15f,2.45f}*mix(1.f,.85f,push);
   d.view(eye,target,d.h>d.w?1.9f:3.3f,{-.3f,1.3f,.4f},0,.0f);
 }
 d.sun({-.4f,.8f,.6f},{0,1.5f,-6},26);d.softness=.05f;d.bloom=.12f;d.grain=.8f;d.vignette=.25f;
 yard(d,f);room(d,f);boy(d,f);
}
