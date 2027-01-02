// Sound inside the simulator: every sound is a tiny object of category "airplane" with a sound bank of its own (klang/tonbank.py). Creating it starts the sound, removing it ends the sound.
// The simulator plays only a limited number of sounding objects, so there are few: the three nearest trains, one station and up to nine single sounds.
static const bool sndOn=true; static const DWORD REQ_TON0=0x40000000; static DWORD REQ_TON=REQ_TON0; static const size_t TRAINS=3,SHOTS=9;
struct Ton{string name;Pose p;DWORD req=0,obj=0;double from=0,end=0;}; static vector<Ton> shots;
struct Loop{DWORD req=0,obj=0;}; static Loop amb;
struct Voice_{string name;DWORD req=0,obj=0;double since=0;}; struct Loud{Voice_ now,old;double seen=0;}; static map<long long,Loud> loops;
static void quiet(Voice_&v){ if(v.obj)AIRemoveObject(hs,v.obj,REQ_REMOVE); v=Voice_(); }
static bool tonOff=false; static set<DWORD> tonSent;      // tonOff: the package has no sound objects
static void tonCreate(const string&n,const Pose&p,DWORD req){ create(title("Ton_"+n),p,req); DWORD id=0; if(SUCCEEDED(SimConnect_GetLastSentPacketID(hs,&id))&&id){ if(tonSent.size()>64)tonSent.erase(tonSent.begin()); tonSent.insert(id); } }
static bool tonFailed(DWORD sendId){ if(!tonSent.count(sendId))return false; if(!tonOff)printf("Ton: Klangobjekte fehlen im Paket, es bleibt still\n"); tonOff=true; return true; }      // without this a missing sound would count as a missing train
static void tonSet(DWORD o,const Pose&p){ static const DWORD DEF_STILL=3; static bool once=false; if(!once){ once=true; for(const char*n:{"VELOCITY BODY X","VELOCITY BODY Y","VELOCITY BODY Z"})AddToDataDefinition(hs,DEF_STILL,n,"feet per second",4,0,0xFFFFFFFF); }
    SetDataOnSimObject(hs,DEF_POSE,o,0,0,sizeof p,(void*)&p); double still[3]={0,0,0}; SetDataOnSimObject(hs,DEF_STILL,o,0,0,sizeof still,still); }      // a held object still picks up speed, up to 85 knots, and must not count as an aircraft in flight
static bool tonAssigned(DWORD req,DWORD obj){ if(req<REQ_TON0)return false; note("Tonobjekt %lu angelegt\n",(unsigned long)obj);
    for(auto&l:loops)if(l.second.now.req==req){l.second.now.obj=obj;l.second.now.since=wall();freeze(obj);return true;} if(amb.req==req){amb.obj=obj;freeze(obj);return true;}
    for(auto&t:shots)if(t.req==req){ t.obj=obj; for(auto&x:LEN)if(t.name==x.n)t.end=wall()+x.s+.5; freeze(obj); tonSet(obj,t.p); return true; }      // every single sound ends with .8 s of silence
    AIRemoveObject(hs,obj,REQ_REMOVE); return true; }
static void drop(Loop&l){ if(l.obj)AIRemoveObject(hs,l.obj,REQ_REMOVE); l=Loop(); }
static void dropTon(){ for(auto&l:loops){quiet(l.second.now);quiet(l.second.old);} loops.clear(); drop(amb); for(auto&t:shots)if(t.obj)AIRemoveObject(hs,t.obj,REQ_REMOVE); shots.clear(); }
static void play(const string&n,double la,double lo,double al,double vol,double ref,double delay){ if(cfg["ton"]<=0||tonOff||vol<=0||shots.size()>=SHOTS)return; Ton t; t.name=n; t.p=Pose{la,lo,al,0,0,0}; t.from=wall()+delay; shots.push_back(t); }
// What a train sounds like right now, nothing while it stands. Arrival and departure are recordings that fit the braking (.6 m/s2) and the acceleration of the trains, so they must begin in time: who comes too late hears the loops for the nearest speed.
static const double ARRIVAL=33.3,DEPARTURE=29; static const int SPEED[4]={10,25,45,75};
static string sounds(const Train*t,const string&was){ const string k=t->e5()?"fahrt_e5_":"fahrt_zug_"; double tau=clockNow-startOf(t); if(held)return "";
    for(auto&c:t->pl->c){ double in=c.arr-tau,out=tau-c.dep; if(in>0&&in<ARRIVAL&&(in>ARRIVAL-1.5||was==k+"ankunft"))return k+"ankunft"; if(in<=0&&out<0)return ""; if(out>=0&&t->pl->g.back().x.back()<=c.dep)return ""; if(out>=0&&out<DEPARTURE&&(out<1.5||was==k+"abfahrt"))return k+"abfahrt"; }
    double v=t->pl->vAt(tau); if(v<.3)return ""; static const double UP[3]={17,35,60}; int i=0; while(i<3&&v>UP[i]*(was==k+to_string(SPEED[i])?1.08:was==k+to_string(SPEED[i+1])?.92:1))i++; return k+to_string(SPEED[i]); }
static void hold(Loud&l,const string&n,Pose p){ l.seen=wall(); p.pitch=p.bank=0; if(n.empty()){ if(l.now.obj||!l.now.req){quiet(l.now);quiet(l.old);} return; } if(l.now.name!=n&&(l.now.obj||!l.now.req)){ quiet(l.old); l.old=l.now; l.now=Voice_(); l.now.name=n; l.now.req=REQ_TON++; tonCreate(n,p,l.now.req); }
    if(l.now.obj)tonSet(l.now.obj,p); if(l.old.obj){ if(l.now.obj&&wall()-l.now.since>1.2)quiet(l.old); else tonSet(l.old.obj,p); } }      // the new sound fades in over the old one
static void soundFrame(){ efbFrame(); if(cfg["ton"]<=0||tonOff||wall()<blockUntil)return; static double sec=0; bool each=wall()-sec>1; if(each)sec=wall(); static const double REACH=700;
    struct Near{double d,s;Train*t;}; vector<Near> near_; if(cfg["ton_zug"]>0)for(auto*t:trains){ if(!t->alive)continue; auto&q=trk[t->dir]; double best=1e12,bs=t->s,back=(t->n-1)*CARLEN; auto look=[&](double a,double b,double step){for(double s=max(a,t->s-back);s<=min(b,t->s);s+=step){double d=dist(user[0],user[1],t->pl->lat(s),t->pl->lon(s));if(d<best){best=d;bs=s;}}};
        look(t->s-back,t->s,25); if(best>REACH)continue; double m=bs; look(m-20,m+20,5);    // the sound comes from the point of the train next to the camera
        if(!q.tun[min(q.n-1,max(0,(int)(bs/q.step)))])near_.push_back({best,bs,t}); }
    sort(near_.begin(),near_.end(),[](const Near&a,const Near&b){return a.d<b.d;}); if(near_.size()>TRAINS)near_.resize(TRAINS);
    for(auto&x:near_){ auto*t=x.t; Pose p=pose(trk[t->dir],x.s,false,t->pl); p.alt+=1.5; auto&l=loops[(t->k*4+t->dir)*2+t->extra]; hold(l,sounds(t,l.now.name),p); }
    for(auto i=loops.begin();i!=loops.end();)if(wall()-i->second.seen>1&&(i->second.now.obj||wall()-i->second.seen>10)){quiet(i->second.now);quiet(i->second.old);i=loops.erase(i);}else ++i;
    timeline();
    static vector<Pose> hall; if(hall.empty()){ for(auto&p:parts)hall.push_back(p.p); for(auto&h:halts)if(h.dir==2)hall.push_back(pose(trk[2],h.s-trainLen(2)/2,false)); }      // the Tohoku stations have no platform lights that could mark the place
    const Pose*b=0; double bd=1e12; if(cfg["ton_bahnhof"]>0)for(auto&p:hall){double d=dist(user[0],user[1],p.lat,p.lon);if(d<bd){bd=d;b=&p;}}
    if(b&&bd<300){ Pose p=*b; p.alt+=2; p.pitch=p.bank=0; static const Pose*at=0; if(!amb.req){amb.req=REQ_TON++;tonCreate("bahnhof_atmosphaere",p,amb.req);} else if(amb.obj&&(each||at!=b))tonSet(amb.obj,p); at=b; } else if(bd>400&&amb.obj)drop(amb);
    for(auto i=shots.begin();i!=shots.end();){ if(!i->req&&wall()>=i->from){i->req=REQ_TON++;i->end=wall()+20;tonCreate(i->name,i->p,i->req);} else if(i->req&&wall()>i->end){if(i->obj)AIRemoveObject(hs,i->obj,REQ_REMOVE);i=shots.erase(i);continue;} else if(each&&i->obj)tonSet(i->obj,i->p); ++i; } }
