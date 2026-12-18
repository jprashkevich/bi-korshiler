// «Лавочка»: two felted neighbours on a snowy bench argue whose turn it is to hang the notice.
#include "mouth.hpp"
namespace bench {
const V snow=rgb(0xf4f1ea),jet=rgb(0x2a2630),skin=rgb(0xeab497),rose=rgb(0xd98479),
        petrCoat=rgb(0x5a4a3a),galyaCoat=rgb(0x3f6f62),hatRed=rgb(0xc9353d),furGrey=rgb(0x8a8078),
        hairGrey=rgb(0xc9c3bd),wood=rgb(0x8a5a36),paper=rgb(0xfbf6e4);
const V board{0,2.25f,-.86f};

struct Pose{float look,nod,tilt,lean;V hand[2];float mouth,blink;};

float blinkAt(float a,float seed){
  float b=0;for(int k=0;k<6;k++){float t=20+k*70+25*rnd(int(seed)*17+k);b=max(b,bell((a-t)/1.6f));}
  return b;
}

void mitten(Stage&d,V p,M R,V col){
  d.ell(FELT,p,{.095f,.11f,.08f},col,R,18,.05f);
  d.ell(FELT,p+R*V{.07f,.02f,.03f},{.04f,.055f,.04f},col,R*rz(-.5f),12,.05f);
}

// side=-1 for Пётр (left), +1 for Галя (right)
void puppet(Stage&d,V hip,int side,const Pose&P,bool woman){
  V coat=woman?galyaCoat:petrCoat;
  M B=rz(-.06f*P.lean*side)*rx(-.12f*P.lean);
  auto L=[&](float x,float y,float z){return hip+B*V{x,y,z};};
  // body: a soft pear of pressed wool
  d.globe(COAT,44,26,[&](V q,float u,float v){
    float w=1-.22f*q.y;
    V uv{q.x*.44f*w,q.y*.5f,q.z*.36f*w};
    return Vertex{L(uv.x,.48f+uv.y,uv.z),coat*(.95f+.08f*noise(uv*6)),uv};});
  // buttons or a scarf
  if(woman){
    d.ring(COAT,L(0,.93f,.02f),rx(pi/2),.2f,.075f,rgb(0xe0b04a),30,8);
    d.ell(COAT,L(.12f,.8f,.24f),{.07f,.16f,.04f},rgb(0xe0b04a),rz(.2f),12,.05f);
  }else{
    for(int k=0;k<3;k++)d.ell(WOOD,L(0,.42f+.17f*k,.35f-.03f*k),gray(.035f),rgb(0x3a2a1a),{},10);
    d.ring(COAT,L(0,.93f,.02f),rx(pi/2),.19f,.06f,rgb(0x7c8a9a),30,8);
  }
  // legs and felt boots
  for(int j:{-1,1}){
    V h=L(j*.18f,.08f,.05f),knee=hip+V{j*.2f,.04f,.48f},foot=V{hip.x+j*.22f,.13f,.62f};
    d.loft(COAT,12,12,[&](float u){return Vertex{bez(h,knee,knee-Y*.2f,foot+Y*.05f,u),coat*.85f,gray(.14f-.02f*u)};});
    d.ell(FELT,foot+V{0,0,.07f},{.13f,.12f,.2f},woman?rgb(0x6b3a3a):jet*1.3f,{},18,.05f);
  }
  // arms: shoulder to elbow to mitten
  for(int j:{-1,1}){
    V sh=L(j*.34f,.82f,0);
    V hand=P.hand[j>0];
    V elbow=mix(sh,hand,.5f)+V{j*.18f,-.22f,.05f};
    d.loft(COAT,16,12,[&](float u){return Vertex{bez(sh,elbow,hand,u),coat,gray(.11f-.025f*u)};});
    mitten(d,hand,ry(j*.3f),woman?hatRed:rgb(0x9a3b2f));
  }
  // head
  V hp=L(0,1.27f,.04f);
  M H=rz(P.tilt)*ry(P.look)*rx(P.nod);
  auto F=[&](float x,float y,float z){return hp+H*V{x,y,z};};
  d.globe(FELT,56,34,[&](V q,float u,float v){
    V uv{q.x*.3f,q.y*.31f,q.z*.29f};
    uv.y-=.03f*max(0.f,-q.y)*sq(q.x*2);
    return Vertex{hp+H*(uv*(1+.025f*noise(uv*9))),skin,uv};});
  float open=1-.95f*P.blink;
  for(int j:{-1,1}){
    V e=F(j*.1f,.05f,.27f);
    d.ell(EYE,e,{.04f,.05f*open+.004f,.03f},rgb(0x15121c),H,16);
    if(open>.3f)d.ell(BRIGHT,e+H*V{-.012f,.018f*open,.025f},gray(.01f),gray(255),H,8);
    d.ell(FELT,F(j*.17f,-.07f,.22f),{.07f,.05f,.04f},rose,H,12,.05f);
    // brows: Пётр bushy grey, Галя thin
    d.stroke(woman?MATTE:FLUFF,F(j*.05f,.13f,.29f),F(j*.09f,.16f+.02f*P.mouth,.29f),F(j*.13f,.155f,.28f),F(j*.16f,.13f,.26f),woman?rgb(0x8b7f78):hairGrey,woman?.01f:.025f);
  }
  d.ell(FELT,F(0,-.02f,.31f),{.065f,.06f,.06f},rose*1.05f,H,14,.04f);
  // mouth: a dark felt slot that opens with the voice
  float m=P.mouth;
  d.ell(MATTE,F(0,-.13f-.015f*m,.27f),{.06f+.015f*m,.012f+.05f*m,.03f},rgb(0x4a1822),H,16);
  if(m>.35f)d.ell(FELT,F(0,-.15f-.03f*m,.27f),{.035f,.015f,.02f},rgb(0xc4576a),H,10);
  if(!woman){
    for(int j:{-1,1})d.ell(FLUFF,F(j*.065f,-.085f+.008f*m,.3f),{.075f,.03f,.035f},hairGrey,H*rz(j*.35f),14,.12f);
    // ushanka
    d.globe(FLUFF,40,18,[&](V q,float u,float v){V uv{q.x*.33f,max(q.y,-.1f)*.2f,q.z*.33f};
      return Vertex{hp+H*(uv+V{0,.2f,-.01f}),furGrey,uv};});
    d.ell(FLUFF,F(0,.17f,.2f),{.3f,.08f,.1f},furGrey*1.1f,H,20,.1f);
    for(int j:{-1,1})d.ell(FLUFF,F(j*.29f,.0f,-.02f),{.07f,.16f,.13f},furGrey,H*rz(j*.15f),16,.1f);
  }else{
    for(int j:{-1,1})d.ell(FLUFF,F(j*.25f,.05f,-.05f),{.09f,.13f,.11f},hairGrey,H,14,.15f);
    d.globe(COAT,40,18,[&](V q,float u,float v){V uv{q.x*.32f,max(q.y,-.05f)*.26f,q.z*.32f};
      return Vertex{hp+H*(uv+V{0,.12f,-.03f}),hatRed*(.92f+.1f*sinf(u*60)),uv};});
    d.ring(COAT,F(0,.13f,-.03f),H*rx(pi/2),.3f,.04f,hatRed*.85f,32,8);
    d.ell(FLUFF,F(0,.42f,-.04f),gray(.1f),snow,H,16,.2f);
  }
}

void set(Stage&d,float a){
  // ground snow and the yard
  d.grid(FELT,36,18,[&](float u,float v){V p{-5+10*u,.06f*noise2(u*9,v*7),-1.1f+5*v};return Vertex{p,snow*(.96f+.04f*noise2(u*20,v*20)),p};});
  // house wall, door, the notice board
  d.grid(CLOTH,24,14,[&](float u,float v){V p{-5+10*u,-.1f+6*v,-1.1f};return Vertex{p,mix(rgb(0xe2cba0),rgb(0xd2b48a),.5f+.5f*noise2(u*7,v*5)),p};});
  d.box(WOOD,{1.95f,1.2f,-1.06f},{.6f,1.25f,.04f},rgb(0x3d6b4f));
  d.ell(METAL,{1.5f,1.15f,-1.0f},gray(.04f),rgb(0xd9b25a));
  d.box(WOOD,board+V{0,0,-.17f},{.82f,.55f,.05f},wood*.9f);
  d.box(CLOTH,board+V{0,0,-.11f},{.74f,.47f,.02f},rgb(0xb98a5e));
  // an old torn notice already on the board, and a felt icicle fringe over the door
  d.box(PAPER,board+V{.48f,.18f,-.08f},{.17f,.12f,.005f},rgb(0xe8dfc6),rz(.1f));
  for(int i=0;i<9;i++)d.ell(FELT,{1.42f+i*.13f,2.48f-.08f*rnd(i+3),-1.0f},{.035f,.1f+.08f*rnd(i+7),.035f},snow,{},10,.06f);
  // bench: three seat planks, two back planks, iron legs, snow caps
  for(int k=0;k<3;k++)d.box(WOOD,{0,.6f,-.18f+.18f*k},{1.45f,.03f,.075f},wood*(.92f+.1f*rnd(k+20)));
  for(int k=0;k<2;k++)d.box(WOOD,{0,.92f+.24f*k,-.32f},{1.45f,.07f,.025f},wood*(.9f+.1f*rnd(k+30)),rx(-.12f));
  for(int j:{-1,1}){
    d.bar(METAL,{j*1.25f,0,.2f},{j*1.25f,.57f,.12f},.035f,jet);
    d.bar(METAL,{j*1.25f,0,-.25f},{j*1.25f,1.25f,-.35f},.035f,jet);
    d.ell(FLUFF,{j*1.3f,.66f,0},{.18f,.06f,.26f},snow,{},18,.2f);
  }
  d.ell(FLUFF,{0,1.33f,-.34f},{1.4f,.05f,.06f},snow,{},30,.25f);
  // drifting snow
  for(int i=0;i<90;i++){
    float x=-3+6*rnd(i*7+1),z=-.9f+3*rnd(i*7+2),sp=.006f+.004f*rnd(i*7+3);
    float y=5-fmodf(a*sp*24*.04f+5*rnd(i*7+4),5.2f);
    d.ell(BRIGHT,{x+.1f*sinf(a*.05f+i),y,z},gray(.012f+.012f*rnd(i*7+5)),gray(250),{},6);
  }
}

void shot(Stage&d){
  float f=d.frame,a=floorf(f*.5f)*2;
  int ai=min(407,max(0,int(a)));
  d.sun({-.55f,.9f,.75f},{0,1.2f,0},7.5f);
  d.key={1.1f,.98f,.86f};d.sky=rgb(0xb8cbe6);d.ground=rgb(0xe8e4dc);d.ambient=.38f;d.fill=.2f;
  d.edge={1.0f,.8f,.55f};d.fogAmount=.18f;d.fogColour=rgb(0xc9d4e4);d.fogStart=4;d.fogEnd=12;
  d.grain=2;d.bloom=.08f;d.keep=.9f;d.vignette=.45f;d.exposure=1.0f;
  // camera: a frontal two-shot, a slow push, then a tilt up to the board
  float push=s(0,330,f),up=s(340,380,f);
  V target{0,1.3f+.55f*up,0};
  V eye=target+V{.25f,.35f-.2f*up,7.2f-.8f*push};
  d.view(eye,target,d.h>d.w?3.0f:5.2f,{0,1.5f,.1f},20,0);
  set(d,a);

  // timeline (frames on twos): Пётр 12-110, Галя 116-218, Пётр 226-276, Галя 284-364, then the hanging
  V hp{-.58f,.64f,0},hg{.58f,.64f,0};
  // the notice: flat on the bench between them, lifted at 344-372, pressed to the board
  float lift=s(344,372,a);
  V np=mix(V{0,.66f,.12f},board+V{-.05f,-.02f,.02f},lift)+Y*(.35f*sinf(pi*lift));
  M NR=rx(-pi/2*(1-lift))*rz(.06f*(1-lift)-.04f*lift);
  d.box(PAPER,np,{.3f,.21f,.004f},paper,NR);
  d.box(INK,np+NR*V{0,.13f,.006f},{.22f,.025f,.002f},rgb(0xc2313b),NR);
  for(int r=0;r<4;r++)d.box(INK,np+NR*V{-.03f*(r&1),.04f-.06f*r,.006f},{.2f-.04f*(r&1),.008f,.002f},rgb(0x2b2b3a),NR);

  // Пётр
  Pose P{};
  {
    float talk1=pulse(10,20,104,116,a),talk2=pulse(222,230,272,282,a);
    float toG=s(8,18,a)*(1-s(300,310,a))+s(314,320,a)*(1-s(340,346,a));
    float atBoard=s(346,356,a)*(1-s(392,400,a));
    P.look=.75f*toG;P.nod=.1f*bell((a-60)/8)-.35f*atBoard+.08f*sinf(a*.5f)*talk1*.3f;
    P.tilt=.08f*talk2;P.lean=.3f*talk1+.2f*talk2;
    P.mouth=mouth_petr[ai];P.blink=blinkAt(a,1);
    V restL=hp+V{-.25f,.35f,.42f},restR=hp+V{.25f,.35f,.42f};
    V point=V{0,.72f,.2f};                                   // taps the notice on "очередь"
    float tap=pulse(40,52,90,104,a)*(1+.0f);
    V rr=mix(restR,point+Y*(.06f*fabsf(sinf(a*.4f))),tap);
    V finger=hp+V{.32f,1.45f,.35f};                          // finger up on "с котом — это про собрание"
    rr=mix(rr,finger+Y*.04f*sinf(a*.6f),pulse(228,240,268,280,a));
    rr=mix(rr,V{0,.72f,.2f},pulse(326,340,344,346,a));       // picks the notice up
    if(a>=344)rr=mix(V{0,.72f,.2f},np+V{-.32f,-.05f,.05f},s(344,372,a));
    rr=mix(rr,restR,s(392,404,a));
    P.hand[1]=rr;P.hand[0]=mix(restL,np+V{-.32f,.12f,.05f},pulse(356,372,390,402,a));
    float sh=pulse(296,304,312,320,a);                       // a little shrug on her suggestion
    P.hand[0]+=Y*.08f*sh;P.hand[1]+=Y*.08f*sh*(1-tap);
  }
  // Галя
  Pose G{};
  {
    float talk1=pulse(112,122,212,222,a),talk2=pulse(280,290,360,368,a);
    float toP=s(50,60,a)*(1-s(340,346,a));
    float atBoard=s(348,358,a)*(1-s(394,402,a));
    G.look=-.75f*toP;G.nod=-.35f*atBoard+.06f*sinf(a*.35f)*(talk1+talk2);
    G.tilt=-.12f*pulse(284,292,300,312,a)+.06f*talk1;G.lean=.25f*talk1+.15f*talk2;
    G.mouth=mouth_galya[ai];G.blink=blinkAt(a,2);
    V restL=hg+V{-.25f,.35f,.42f},restR=hg+V{.25f,.35f,.42f};
    // "я в прошлый раз вешала": both hands to her chest; "с котом": draws a cat's ears in the air
    V chest=hg+V{0,.9f,.42f};
    float self=pulse(118,128,150,160,a);
    V l=mix(restL,chest+V{-.08f,0,0},self),r=mix(restR,chest+V{.08f,0,0},self);
    float cat=pulse(160,170,200,212,a);
    V ears=hg+V{-.05f,1.55f,.45f};
    l=mix(l,ears+V{-.18f,.08f*fabsf(sinf(a*.35f)),0},cat);r=mix(r,ears+V{.18f,.08f*fabsf(sinf(a*.35f+1)),0},cat);
    // "ну давай вместе": opens hands; "ты держишь": points to him; "я клею": to herself
    l=mix(l,hg+V{-.45f,.6f,.5f},pulse(284,292,306,314,a));r=mix(r,hg+V{.45f,.6f,.5f},pulse(284,292,306,314,a));
    l=mix(l,hp+V{.35f,.85f,.45f},pulse(316,324,334,340,a));
    r=mix(r,chest+V{.05f,.05f,0},pulse(338,344,352,358,a));
    // pats the notice onto the board, three times
    float pat=pulse(368,374,394,400,a);
    l=mix(l,np+V{.2f,.0f,.06f+.05f*fabsf(sinf((a-368)*.45f))},pat);
    G.hand[0]=l;G.hand[1]=r;
  }
  // both look to camera at the end, pleased
  float end=s(398,406,a);
  P.look*=1-end;G.look*=1-end;P.nod*=1-end;G.nod*=1-end;
  puppet(d,hp,-1,P,false);
  puppet(d,hg,1,G,true);
}
}
