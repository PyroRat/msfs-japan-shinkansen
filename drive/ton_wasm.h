// Sound inside the simulator: every sound is an invisible object with its own soundai.xml. Creating it starts the sound, removing it ends the sound.
static const bool sndOn=true; enum{DEF_VEL=3,DEF_MOT=4,DEF_TRG=5}; static DWORD REQ_TON=0x40000000;
struct Ton{string name;Pose p;DWORD req=0,obj=0;double from=0,end=0;}; static vector<Ton> shots;
struct Laenge{const char*n;double s;}; static const Laenge LEN[]={
#include "ton_laengen.inc"
};
struct Loop{DWORD req=0,obj=0;double seen=0;float v=-1;double last=0;}; static map<long long,Loop> loops; static Loop amb;
static map<DWORD,DWORD> tonGot; static bool tonFrei=false;
static bool tonAssigned(DWORD req,DWORD obj){ if(req<0x40000000)return false; note("Tonobjekt %lu angelegt\n",(unsigned long)obj); auto take=[&](Loop&l){ if(l.req!=req)return false; l.obj=obj; freeze(obj); return true; };
    for(auto&l:loops)if(take(l.second))return true; if(take(amb))return true; for(auto&t:shots)if(t.req==req){t.obj=obj;for(auto&x:LEN)if(t.name==x.n)t.end=wall()+x.s+.3;freeze(obj);SetDataOnSimObject(hs,DEF_POSE,obj,0,0,sizeof t.p,&t.p);return true;} if(tonGot.empty()){tonGot[req]=obj;if(tonFrei)note("Tontest ohne Festhalten\n");else freeze(obj);return true;} AIRemoveObject(hs,obj,REQ_REMOVE); return true; }
static void drop(Loop&l){ if(l.obj)AIRemoveObject(hs,l.obj,REQ_REMOVE); l=Loop(); }
static void dropTon(){ for(auto&l:loops)drop(l.second); loops.clear(); drop(amb); for(auto&g:tonGot)AIRemoveObject(hs,g.second,REQ_REMOVE); tonGot.clear(); for(auto&t:shots)if(t.obj)AIRemoveObject(hs,t.obj,REQ_REMOVE); shots.clear(); }
static void play(const string&n,double la,double lo,double al,double vol,double ref,double delay){ if(cfg["ton"]<=0||vol<=0||shots.size()>=12)return; Ton t; t.name=n; t.p=Pose{la,lo,al,0,0,0}; t.from=wall()+delay; shots.push_back(t); }
static void hold(Loop&l,const char*n,const Pose&p,double v){ l.seen=wall(); if(!l.req){l.req=REQ_TON++;create(title(n),p,l.req);return;} if(!l.obj)return; Pose q=p; q.pitch=q.bank=0; q.hdg=10+2*min(80.,max(0.,v)); SetDataOnSimObject(hs,DEF_POSE,l.obj,0,0,sizeof q,&q); /* heading = speed, see mktest.py */ }
// Sound test: six objects right at the camera, one after the other, each with its own number of beeps and its own way of starting a sound
static void tonTest(double nearest){ static Loop t; static int k=0,round=0; static double at=0; if(round>=4||camUsed!=1||nearest>1500)return; if(at==0)at=wall()+15; if(wall()<at)return;
    if(!t.req){ Pose p{user[0],user[1],user[2],0,0,0}; t.req=REQ_TON++; char n[24]; snprintf(n,24,"Ton_test%d",k+1); tonFrei=k!=0&&k!=3; /* 7: vehicle sound of another installed add-on, only as a comparison */ create(k==6?"ApronLife_GA_SomCaminhao":title(n),p,t.req); at=wall(); t.seen=wall()+8; note("Tontest %d angelegt\n",k+1); return; }
    if(tonGot.count(t.req)){ t.obj=tonGot[t.req]; Pose p{user[0],user[1],user[2],0,0,0}; if(wall()>at+1.5)p.hdg=90; static double set=0; if(!tonFrei||wall()-set>1){set=wall();SetDataOnSimObject(hs,DEF_POSE,t.obj,0,0,sizeof p,&p);}  }
    if(wall()>t.seen){ note("Tontest %d Ende, Objekt %lu\n",k+1,(unsigned long)t.obj); drop(t); tonGot.clear(); if(++k==7){k=0;round++;at=wall()+45;} } }
static void soundFrame(){ if(cfg["ton"]<=0||wall()<blockUntil)return; static double sec=0; bool each=wall()-sec>1; if(each)sec=wall(); static const double REACH=700;
    for(auto*t:trains){ if(!t->alive)continue; auto&q=trk[t->dir]; double best=1e12,bs=t->s; for(double x=0;x<=375;x+=25){double s=t->s-x,d=dist(user[0],user[1],q.lat(s),q.lon(s));if(d<best){best=d;bs=s;}} if(best>REACH)continue;
        for(double s=max(t->s-375,bs-20),e=min(t->s,bs+20);s<=e;s+=5){double d=dist(user[0],user[1],q.lat(s),q.lon(s));if(d<best){best=d;bs=s;}}    // the sound comes from the point of the train next to the camera
        double v=t->pl->vAt(clockNow-dep(t->dir,t->k)); if(q.tun[min(q.n-1,max(0,(int)(bs/q.step)))])continue; Pose p=pose(q,bs,false,t->pl); p.alt+=1.5; hold(loops[t->k*2+t->dir],"Ton_zug",p,v);
        auto&l=loops[t->k*2+t->dir]; if(l.last>=9&&v<9&&v>5)play("zug_bremse",p.lat,p.lon,p.alt,1,8); l.last=v; }
    for(auto i=loops.begin();i!=loops.end();)if(wall()-i->second.seen>1&&(i->second.obj||wall()-i->second.seen>10)){drop(i->second);i=loops.erase(i);}else ++i;
    timeline();
    const Part*b=0; double bd=1e12; for(auto&p:parts){double d=dist(user[0],user[1],p.p.lat,p.p.lon);if(d<bd){bd=d;b=&p;}} static const Part*at=0;
    if(b&&bd<300){ if(at!=b){at=b;if(amb.obj){Pose p=b->p;p.alt+=2;SetDataOnSimObject(hs,DEF_POSE,amb.obj,0,0,sizeof p,&p);}} if(!amb.req){Pose p=b->p;p.alt+=2;amb.req=REQ_TON++;create(title("Ton_bahnhof_atmosphaere"),p,amb.req);} } else if(bd>400&&amb.obj){drop(amb);at=0;}
    if(each){ if(amb.obj&&at){Pose p=at->p;p.alt+=2;SetDataOnSimObject(hs,DEF_POSE,amb.obj,0,0,sizeof p,&p);} for(auto&t:shots)if(t.obj)SetDataOnSimObject(hs,DEF_POSE,t.obj,0,0,sizeof t.p,&t.p); } static double ld=1e12; if(each)nearest(trk[0],user[0],user[1],ld); tonTest(ld);
    for(auto i=shots.begin();i!=shots.end();){ if(!i->req&&wall()>=i->from){i->req=REQ_TON++;i->end=wall()+20;string n=i->name;create(title("Ton_"+n),i->p,i->req);} else if(i->req&&wall()>i->end){if(i->obj)AIRemoveObject(hs,i->obj,REQ_REMOVE);i=shots.erase(i);continue;} ++i; } }
