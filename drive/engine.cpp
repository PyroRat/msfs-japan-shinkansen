// N700S traffic: moves complete 16-car trains along the real Tokaido and Sanyo Shinkansen (Tokyo - Hakata) in MSFS 2024 via SimConnect.
#ifdef N700S_WASM
#include "plattform_wasm.h"
#else
#include <winsock2.h>
#include "sc.h"
#include <shellapi.h>
#include <mmsystem.h>
#endif
#include <cstdio>
#include <cstdarg>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <vector>
#include <string>
#include <deque>
#include <algorithm>
#include <fstream>
#include <map>
#include <sstream>
#include <set>
using namespace std;
static const double RAD=3.14159265358979323846/180, EARTH=6371008.8, CARLEN=25.0, BOGIE=8.75; static const int NCAR=16;

#ifndef N700S_WASM
#include <conio.h>
// ---------------------------------------------------------------- SimConnect entry points
#define FN(r,n,...) typedef r(__stdcall*P_##n)(__VA_ARGS__); static P_##n n;
FN(HRESULT,Open,HANDLE*,LPCSTR,HWND,DWORD,HANDLE,DWORD) FN(HRESULT,Close,HANDLE)
FN(HRESULT,AddToDataDefinition,HANDLE,DWORD,const char*,const char*,DWORD,float,DWORD)
FN(HRESULT,RequestDataOnSimObject,HANDLE,DWORD,DWORD,DWORD,DWORD,DWORD,DWORD,DWORD,DWORD)
FN(HRESULT,SetDataOnSimObject,HANDLE,DWORD,DWORD,DWORD,DWORD,DWORD,void*)
FN(HRESULT,AICreateSimulatedObject_EX1,HANDLE,const char*,const char*,SC_INITPOS,DWORD)
FN(HRESULT,AICreateSimulatedObject,HANDLE,const char*,SC_INITPOS,DWORD)
FN(HRESULT,AIRemoveObject,HANDLE,DWORD,DWORD) FN(HRESULT,AIReleaseControl,HANDLE,DWORD,DWORD)
FN(HRESULT,MapClientEventToSimEvent,HANDLE,DWORD,const char*) FN(HRESULT,TransmitClientEvent,HANDLE,DWORD,DWORD,DWORD,DWORD,DWORD)
FN(HRESULT,SubscribeToSystemEvent,HANDLE,DWORD,const char*) FN(HRESULT,GetNextDispatch,HANDLE,SC_RECV**,DWORD*) FN(HRESULT,CameraGet,HANDLE,DWORD)
static string exeDir;
static FILE*logFile=0;                                      // N700S_Verkehr.log next to the exe: same text as the window plus details
static void say(bool win,const char*f,...){ char b[1024]; va_list a; va_start(a,f); vsnprintf(b,sizeof b,f,a); va_end(a); if(win){fputs(b,stdout);fflush(stdout);} if(logFile){SYSTEMTIME t;GetLocalTime(&t);fprintf(logFile,"%02d:%02d:%02d %s",t.wHour,t.wMinute,t.wSecond,b);fflush(logFile);} }
#define printf(...) say(true,__VA_ARGS__)
#define note(...) say(false,__VA_ARGS__)
static bool loadSC(){
    vector<string> c={exeDir+"SimConnect.dll"}; for(const char*v:{"MSFS2024_SDK","MSFS_SDK"}) if(const char*e=getenv(v)) c.push_back(string(e)+"\\SimConnect SDK\\lib\\SimConnect.dll");
    c.push_back("C:\\MSFS 2024 SDK\\SimConnect SDK\\lib\\SimConnect.dll"); c.push_back("C:\\MSFS SDK\\SimConnect SDK\\lib\\SimConnect.dll");
    HMODULE m=0; for(auto&s:c) if(GetFileAttributesA(s.c_str())!=INVALID_FILE_ATTRIBUTES && (m=LoadLibraryA(s.c_str()))){printf("SimConnect: %s\n",s.c_str());break;}
    if(!m) return false;
#define L(n) n=(P_##n)(void*)GetProcAddress(m,"SimConnect_" #n);
    L(Open)L(Close)L(AddToDataDefinition)L(RequestDataOnSimObject)L(SetDataOnSimObject)L(AICreateSimulatedObject_EX1)L(AICreateSimulatedObject)L(AIRemoveObject)L(AIReleaseControl)L(MapClientEventToSimEvent)L(TransmitClientEvent)L(SubscribeToSystemEvent)L(GetNextDispatch)L(CameraGet)
    return Open&&Close&&AddToDataDefinition&&RequestDataOnSimObject&&SetDataOnSimObject&&(AICreateSimulatedObject_EX1||AICreateSimulatedObject)&&AIRemoveObject&&GetNextDispatch;
}
static ifstream openData(const char*n){ return ifstream(exeDir+n,ios::binary); }
static LARGE_INTEGER qf,q0; static double wall(){LARGE_INTEGER q;QueryPerformanceCounter(&q);return double(q.QuadPart-q0.QuadPart)/qf.QuadPart;}
#endif
// ---------------------------------------------------------------- settings
#ifndef DY_DAYS
#define DY_DAYS 2      // days from one Doctor Yellow round trip to the next
#endif
static map<string,double> cfg={{"takt_minuten",6},{"radius_km",15},{"max_zuege",5},{"hoehe_m",0},{"tueren_km",3},{"erster_zug_sofort",1},{"halt_sekunden",60},{"neigung_vorzeichen",-1},{"kamera_folgen",1},{"karte",1},{"karte_port",8770},{"karte_oeffnen",1},{"zugtueren_km",1.2},{"bahnhofslicht_km",6},{"ton",1},{"ton_lautstaerke",100},{"ton_zug",100},{"ton_bahnhof",100},{"ton_durchsagen",100},{"vorladen",1},{"doctor_yellow",DY_DAYS}};
static void loadCfg(){ auto f=openData("n700s.ini"); string l; while(getline(f,l)){ size_t c=l.find(';'); if(c!=string::npos)l.resize(c); size_t e=l.find('='); if(e==string::npos)continue; string k=l.substr(0,e); k.erase(remove_if(k.begin(),k.end(),[](unsigned char x){return isspace(x);}),k.end()); if(cfg.count(k)) cfg[k]=atof(l.c_str()+e+1);} 
    cfg["takt_minuten"]=max(3.0,cfg["takt_minuten"]); cfg["radius_km"]=min(40.0,max(2.0,cfg["radius_km"])); cfg["max_zuege"]=min(8.0,max(1.0,cfg["max_zuege"])); cfg["tueren_km"]=min(10.0,max(0.0,cfg["tueren_km"])); cfg["halt_sekunden"]=max(30.0,cfg["halt_sekunden"]); }
// ---------------------------------------------------------------- route
struct Stop{char name[24];int node,flags;float lo,hi;};      // flags: see fahrplan.h; lo, hi: platform range along the track
struct Track{ int n;float step;vector<Stop> st;vector<int> la,lo;vector<float> z,v;vector<unsigned char> tun;
    int first,last;
    double lat(double s)const{return ip(la,s)*1e-7;} double lon(double s)const{return ip(lo,s)*1e-7;} double alt(double s)const{return ip(z,s);}
    template<class T> double ip(const vector<T>&a,double s)const{ double x=min(max(s/step,0.0),n-1.001); int i=(int)x; x-=i; return a[i]*(1-x)+a[i+1]*x; }
    double len()const{return (n-1)*step;}
};
static vector<Track> trk;
static bool loadRoute(){ auto f=openData("n700s_route.bin"); char m[4]; int k; if(!f.read(m,4)||memcmp(m,"N7R4",4))return false; f.read((char*)&k,4); trk.resize(k);
    for(auto&q:trk){ int ns; f.read((char*)&q.n,4);f.read((char*)&q.step,4);f.read((char*)&ns,4); q.st.resize(ns); for(auto&s:q.st){f.read(s.name,24);f.read((char*)&s.node,16);} q.first=q.st.front().node;q.last=q.st.back().node; 
        auto rd=[&](auto&v){v.resize(q.n);f.read((char*)v.data(),q.n*sizeof(v[0]));}; rd(q.la);rd(q.lo);rd(q.z);rd(q.v);rd(q.tun); }
    return (bool)f; }
static double dist(double a,double b,double c,double d){ double x=remainder(d-b,360.)*cos((a+c)/2*RAD),y=c-a; return hypot(x,y)*RAD*EARTH; }
#include "fahrplan.h"
// ---------------------------------------------------------------- trains
struct Car{DWORD obj=0;};
static const int NDOOR=3*NCAR;
// sliding way in m of the front and rear leaf of every car on the platform side, + = towards the front of the car, 0 = the car has no such door. Every car has its doors where the real one has them, the leaves slide to the side without a window.
static const float SL[16][2]={{-.84f,-.84f},{-.84f,.84f},{.84f,-.84f},{-.84f,.84f},{-.84f,-.84f},{-.84f,.84f},{-.84f,-.84f},{0,.84f},{0,-.84f},{-.84f,0},{.84f,1.12f},{-.84f,.84f},{-.84f,-.84f},{-.84f,.84f},{.84f,-.84f},{-.84f,.84f}};
static float slideOf(int i){ return i<NCAR?0:SL[i%NCAR][i/NCAR-1]; }
static int nDoor(){ static int n=0; if(!n){n=NDOOR;for(auto&c:SL)for(float v:c)n-=v==0;} return n; }
struct Train{int dir;long long k;const Plan*pl=0;bool alive=true,dy=false,extra=false;double own=0;int n=NCAR;Car car[NCAR];int asked=0,got=0;double s=0; DWORD door[NDOOR]={};int dAsk=0,dGot=0;bool open=false;double swapAt=-99,leaf=-1,leafAt=-99;double sentS=-1,sentAt=-99;bool sentC=true;};   // door: 16 cars with open door ways, 16 front and 16 rear leaves
static double startOf(const Train*t){ return t->extra?t->own:dep(t->dir,t->k); }     // extra: placed with the photo tool, runs by its own clock instead of the timetable
static const char* title(const string&part){ static map<string,string> m; auto&t=m[part]; if(t.empty())t="N700S_A_"+part; return t.c_str(); }
static string partOf(int i){ char b[8]; snprintf(b,8,"C%02d",i+1); return b; }        // 16 different cars
static string service(const Plan*p){ return p->type==0?"":p->type==4?"_K":"_H"; }     // destination display on the cars: Nozomi, Hikari, Kodama
// Doctor Yellow (class 923, 7 cars): the inspection train is a rare sight: one round trip Tokyo - Hakata in two days. The real one runs about every ten days (doctor_yellow = 10).
// It takes the place of a Nozomi and runs through without a stop (planDY in fahrplan.h).
// doctor_yellow = days from trip to trip, 0 = never. The choice follows the calendar, so it does not repeat every week and a train that leaves the range and comes back is still the same one.
static double clockNow=0;
static const int NDY=7; static bool dyOff=false; static double epoch0=0;      // epoch0 + clock = seconds since 1970; the clock itself starts anew every week
static void startClock(double unix_){ const double W=86400.*7; clockNow=fmod(unix_,W)+W; epoch0=unix_-clockNow; }
static bool isDY(int dir,long long k,const Plan&p){ double P=cfg["doctor_yellow"]*86400; if(dyOff||P<=0||p.type!=0||!p.runs())return false; double H=cfg["takt_minuten"]*60,T=epoch0+dep(dir,k),back=min(86400.,P*.1);
    long long c=(long long)floor(T/P);
    unsigned long long x=(unsigned long long)c+0x9E3779B97F4A7C15ull; x=(x^(x>>30))*0xBF58476D1CE4E5B9ull; x=(x^(x>>27))*0x94D049BB133111EBull; x^=x>>31;
    double at=c*P+(x%100000)/1e5*(P-2*back)*.5+(dir?back:0); if(T<at)return false;                                              // the first train of its kind after this moment
    for(int j=1;j<=SLOTS;j++){ auto&q=planOf(dir,k-j); if(q.runs()&&q.type==0)return T-j*H<at; } return true; }
static const Plan& planFor(int d,long long k){ auto&p=planOf(d,k); return isDY(d,k,p)&&dyPlan[d].runs()?dyPlan[d]:p; }      // what really runs in this slot
static string dyPart(int dir,int i){ int c=dir?NDY-i:i+1; return "DY_Car0"+to_string(c)+(i==NDY-1?"_Tail":""); }       // car 1 is at the Hakata end, car 7 at the Tokyo end
static bool turned(const Train*t,int i){ return t->dy?(t->dir?i>0:i==NDY-1):i==NCAR-1; }                              // cars 1 to 6 are built with their front to Hakata, car 7 with its nose to the front
struct Pose{double lat,lon,alt,pitch,bank,hdg;};        // same order as data definition 1
static Pose pose(const Track&q,double s,bool rev,const Plan*pl=0){ double a=s+BOGIE,b=s-BOGIE,la=q.lat(a),lo=q.lon(a),lb=q.lat(b),ob=q.lon(b),za=q.alt(a),zb=q.alt(b); Pose p;
    if(pl){ double oa=pl->side(a),ob2=pl->side(b); if(oa>0||ob2>0){ double c=cos(la*RAD),x=(lo-ob)*c,y=la-lb,h=hypot(x,y),k=1/EARTH/RAD; la+=oa*x/h*k;lo-=oa*y/h*k/c;lb+=ob2*x/h*k;ob-=ob2*y/h*k/c; } }      // to the left
    p.lat=(la+lb)/2;p.lon=(lo+ob)/2;p.alt=(za+zb)/2+cfg["hoehe_m"]; double e=(lo-ob)*cos(p.lat*RAD),n=la-lb; p.hdg=atan2(e,n)/RAD; double up=atan2(za-zb,2*BOGIE)/RAD; if(rev){p.hdg+=180;up=-up;} p.hdg=fmod(p.hdg+720,360); p.pitch=up*cfg["neigung_vorzeichen"]; p.bank=0; return p; }
// user = the point the traffic is built around: the active camera if the sim reports it, otherwise the aircraft
static HANDLE hs=0; static vector<Train*> trains; static double user[3]={0,0,0},plane[3]={0,0,0},cam[3]={0,0,0},camHdg=0; static double camAt=-99,camAsk=-99,camBlock=-99; static int camUsed=-1; static bool chkOpen=false; static bool haveUser=false,paused=false,quitSim=false; static volatile bool stopAll=false;
static map<DWORD,pair<Train*,int>> pending; static DWORD nextReq=1000; static int createFail=0; static double blockUntil=0;
static double offset=0;
enum{DEF_POSE=1,DEF_USER=2,REQ_USER=10,REQ_REMOVE=60,REQ_CHECK=70,EV_PAUSE=1,EV_FZLL=2,EV_FZALT=3,EV_FZATT=4};
// ground=1: some sim versions never draw objects that are created in the air. The exact height is set right after creation.
static void create(const char*title,const Pose&p,DWORD req,DWORD ground=1){ SC_INITPOS i={p.lat,p.lon,p.alt/.3048,p.pitch,0,p.hdg,ground,0}; if(AICreateSimulatedObject_EX1)AICreateSimulatedObject_EX1(hs,title,"",i,req); else AICreateSimulatedObject(hs,title,i,req); }
static void freeze(DWORD o){ if(TransmitClientEvent)for(DWORD e:{EV_FZLL,EV_FZALT,EV_FZATT})TransmitClientEvent(hs,o,e,1,1,0x10); }
static void kill(Train*t){ for(auto&c:t->car)if(c.obj)AIRemoveObject(hs,c.obj,REQ_REMOVE); for(auto&o:t->door){if(o)AIRemoveObject(hs,o,REQ_REMOVE);o=0;} t->alive=false; for(auto&c:t->car)c.obj=0; }
static double nearest(const Track&q,double la,double lo,double&best){ best=1e12;int bi=0; for(int i=0;i<q.n;i+=10){double d=dist(la,lo,q.la[i]*1e-7,q.lo[i]*1e-7);if(d<best){best=d;bi=i;}} int c=bi; for(int i=max(0,c-10);i<min(q.n,c+11);i++){double d=dist(la,lo,q.la[i]*1e-7,q.lo[i]*1e-7);if(d<best){best=d;bi=i;}} return bi*q.step; }

static bool held=false,planOff=false; static set<pair<int,long long>> banned;      // photo tool: all trains stand, no timetable trains, trains that gave way
#ifdef N700S_WASM
#include "fototool.h"
#else
static void manageExtras(){} static bool blocked(int,long long,const Plan&,double){return false;}
#endif
// ---------------------------------------------------------------- one hidden car of every kind stays 80 m below sea level (below any ground on the line) near the camera. Every car has its own model; without this the simulator loads them only when a train is already close, and its middle cars show up late
static const double HIDE=80;
struct Warm{DWORD obj=0;bool ask=false;double seen=0,at=0;}; static map<pair<string,int>,Warm> warm; static map<DWORD,pair<string,int>> wpending;
static Pose warmPose(const Warm&w,int i){ Pose p; double off=w.obj&&wall()-w.at>8?0:3000; p.lat=user[0]+off/EARTH/RAD; p.lon=user[1]+(i-NCAR/2)*4/EARTH/RAD/cos(user[0]*RAD); p.alt=-HIDE; p.pitch=p.bank=p.hdg=0; return p; }   // a new object shows on the ground for a moment, therefore it starts 3 km away
static void dropWarm(double unused=-1){ for(auto i=warm.begin();i!=warm.end();){ if(wall()-i->second.seen>unused){ if(i->second.obj)AIRemoveObject(hs,i->second.obj,REQ_REMOVE); i=warm.erase(i); } else ++i; } }
static void needWarm(const string&svc){ for(int i=0;i<NCAR;i++)warm[{svc,i}].seen=wall(); }
static void moveWarm(){ static double last=0; bool all=wall()-last>1; if(all)last=wall(); for(auto&w:warm)if(w.second.obj&&(all||wall()-w.second.at<5)){ Pose p=warmPose(w.second,w.first.second); SetDataOnSimObject(hs,DEF_POSE,w.second.obj,0,0,sizeof p,&p); } }
static void manage(){                                       // once per second: which trains exist
    static bool shifted=false; static double lastMsg=-99; double H=cfg["takt_minuten"]*60,R=cfg["radius_km"]*1000,dw=cfg["halt_sekunden"];
    double d0; double s0=nearest(trk[0],user[0],user[1],d0);
    static double begun=wall(); if(wall()-begun>5)shifted=true;    // the clock is only set at program start, so the map stays true when you move there
    if(!shifted&&cfg["erster_zug_sofort"]>0&&d0<10000){ double best=1e12; for(int k=0;k<SLOTS;k++){ if(!planOf(0,k).runs())continue; double x=clockNow+35-planOf(0,k).tauAt(max(s0,trk[0].first*(double)trk[0].step+1))-k*H,P=SLOTS*H; x-=P*floor(x/P+.5); if(fabs(x)<fabs(best))best=x; } offset-=best; clockNow-=best; shifted=true; }
    manageExtras();
    struct Cand{double d;int dir;long long k;}; vector<Cand> c;
    if(!planOff)for(int d=0;d<(int)trk.size();d++){ auto&q=trk[d]; long long k1=(long long)floor((clockNow-(d?H/2:0))/H)+2; for(long long k=k1;dep(d,k)>clockNow-longest-dw;k--){ auto&pl=planFor(d,k); if(!pl.runs())continue; double tau=clockNow-dep(d,k); if(tau<pl.c[0].arr||tau>pl.total()+dw)continue; double s=pl.sAt(tau),m=1e12; if(blocked(d,k,pl,s))continue; for(double o:{0.,-200.,-375.})m=min(m,dist(user[0],user[1],q.lat(s+o),q.lon(s+o))); if(pl.type==DYTYPE&&m<R)m*=.001; c.push_back({m,d,k}); } }
    sort(c.begin(),c.end(),[](const Cand&a,const Cand&b){return a.d<b.d;}); size_t mx=(size_t)cfg["max_zuege"];
    if(cfg["vorladen"]>0&&wall()>blockUntil&&d0<R)for(auto&x:c)if(x.d<R*1.3){ auto&pl=planFor(x.dir,x.k); if(pl.type!=DYTYPE)needWarm(service(&pl)); } dropWarm(60);
    for(auto*t:trains){ if(t->extra)continue; double m=1e12;size_t r=0; for(size_t i=0;i<c.size();i++)if(c[i].dir==t->dir&&c[i].k==t->k){m=c[i].d;r=i;} if(m>R*1.2||r>=mx+1){kill(t);printf("Zug %s entfernt\n",t->dir?"nach Tokio":"nach Hakata");} }
    trains.erase(remove_if(trains.begin(),trains.end(),[](Train*t){return !t->alive;}),trains.end());   // objects keep living in 'pending' until answered
    if(wall()>blockUntil) for(size_t i=0;i<c.size()&&i<mx;i++){ if(c[i].d>R||count_if(trains.begin(),trains.end(),[](Train*t){return !t->extra;})>=(long)mx)break; bool ex=false; for(auto*t:trains)ex|=t->dir==c[i].dir&&t->k==c[i].k; if(!ex){auto*t=new Train;t->dir=c[i].dir;t->k=c[i].k;t->pl=&planFor(t->dir,t->k);t->dy=t->pl->type==DYTYPE;t->n=t->dy?NDY:NCAR;t->s=t->pl->sAt(clockNow-startOf(t));trains.push_back(t);printf("%s %s erscheint in %.1f km Entfernung\n",TYPE_NAME[t->pl->type],t->dir?"nach Tokio":"nach Hakata",c[i].d/1000);} }
    if(wall()-lastMsg>30){ lastMsg=wall(); if(d0>R)printf("Du bist %.0f km von der Strecke entfernt. Guter Ort: Fuji-Ebene, 35.142 N 138.663 E\n",d0/1000);
        else for(int d=0;d<(int)trk.size();d++){ double x,s=max(nearest(trk[d],user[0],user[1],x),trk[d].first*(double)trk[d].step),w=1e12; int ty=0; for(int k=0;k<SLOTS;k++){ auto&pl=planOf(d,k); if(!pl.runs())continue; double P=SLOTS*H,y=clockNow-dep(d,k)-pl.tauAt(s); y=ceil(y/P)*P-y; if(y<w){w=y;ty=pl.type;} } printf("Naechste Durchfahrt %s: %s in %d:%02d min\n",d?"nach Tokio":"nach Hakata",TYPE_NAME[ty],int(w)/60,int(w)%60);} }
    static double lastChk=0; if(wall()-lastChk>10){ lastChk=wall(); note("Beobachter %.5f %.5f, Flugzeug %.5f %.5f, Strecke %.2f km, Zuege %d\n",user[0],user[1],plane[0],plane[1],d0/1000,(int)trains.size());
        for(auto*t:trains)if(t->car[0].obj){ auto&q=trk[t->dir]; Pose p=pose(q,t->s,false,t->pl); note("Kopfwagen Soll: %.6f %.6f %.1f m%s\n",p.lat,p.lon,p.alt,q.tun[min(q.n-1,max(0,(int)(t->s/q.step)))]?" (Tunnel)":""); RequestDataOnSimObject(hs,(chkOpen=true,REQ_CHECK),DEF_USER,t->car[0].obj,1,0,0,0,0); break; } }
    fflush(stdout);
}
// ---------------------------------------------------------------- platform gates: 16 cars x 2 sliding leaf sets per platform
struct Gate{int tr,st;const Plan*pl;double la,lo;bool on=false;DWORD obj[2*NCAR]={};int asked=0;double shown=-1,at=0;}; static vector<Gate> gates; static map<DWORD,pair<int,int>> gpending;
static const double SLIDE=1.10;
static void initGates(){ gates.clear(); for(int d=0;d<(int)trk.size();d++)for(int k=0;k<(int)trk[d].st.size();k++){ Gate g; g.tr=d;g.st=k;g.pl=0; for(auto&p:plans[d])if(p.runs()&&p.stay[k]>=0)g.pl=&p; if(!g.pl)continue; double s=trk[d].st[k].node*trk[d].step-187.5; g.la=trk[d].lat(s);g.lo=trk[d].lon(s); gates.push_back(g); } }
static double smooth(double x){x=min(1.0,max(0.0,x));return x*x*(3-2*x);}
static Pose leafPose(const Gate&g,int i,double open){ auto&q=trk[g.tr]; Pose p=pose(q,q.st[g.st].node*(double)q.step-(i/2)*CARLEN,false,g.pl); double m=(i%2?-1:1)*SLIDE*open; p.lat+=m*cos(p.hdg*RAD)/EARTH/RAD; p.lon+=m*sin(p.hdg*RAD)/EARTH/RAD/cos(p.lat*RAD); p.pitch=0; return p; }
static double gateOpen(const Gate&g){ auto&q=trk[g.tr]; double o=0; (void)q;  // opens 1.5 s after the stop, closes 7 s before departure
    for(auto*t:trains)if(t->alive&&!t->dy&&t->dir==g.tr&&t->pl->stay[g.st]>=0){ double dw=t->pl->stay[g.st],x=clockNow-startOf(t)-t->pl->tau[g.st]; if(x>0&&x<dw)o=max(o,min(smooth((x-1.5)/2.5),1-smooth((x-(dw-7))/2.5))); } return o; }
static void dropGate(Gate&g){ for(auto&o:g.obj){ if(o)AIRemoveObject(hs,o,REQ_REMOVE); o=0; } g.on=false;g.asked=0;g.shown=-1; }
static void manageGates(){ double R=cfg["tueren_km"]*1000; for(auto&g:gates){ double d=dist(user[0],user[1],g.la,g.lo); if(!g.on&&d<R&&wall()>blockUntil){g.on=true;g.asked=0;g.shown=-1;} else if(g.on&&d>R*1.25+200)dropGate(g); } }
// ---------------------------------------------------------------- train doors: while a train stands near the camera its cars are exchanged for the same cars with open door ways, the leaves are separate objects
static double stopTime(const Train*t,double&stay){ double tau=clockNow-startOf(t); for(auto&c:t->pl->c){ double x=tau-c.arr; stay=c.dep-c.arr; if(x>-15&&x<stay+4)return x; } return -99; }   // seconds since the arrival at the platform
static Pose doorPose(const Train*t,int i,double o){ int c=i%NCAR; Pose p=pose(trk[t->dir],t->s-c*CARLEN,c==NCAR-1,t->pl); if(i>=NCAR&&o>0){ double in=.055*min(1.,o/.12),sl=slideOf(i)*max(0.,(o-.1)/.9),h=p.hdg*RAD,r=c==NCAR-1?-1:1; double n=sl*cos(h)-in*r*sin(h),e=sl*sin(h)+in*r*cos(h); p.lat+=n/EARTH/RAD;p.lon+=e/EARTH/RAD/cos(p.lat*RAD); } return p; }
static void moveDoors(Train*t){ if(t->dy)return; double dw=0,x=stopTime(t,dw); auto&q=trk[t->dir]; bool want=x>-15&&x<dw&&t->got==NCAR&&dist(user[0],user[1],q.lat(t->s-190),q.lon(t->s-190))<cfg["zugtueren_km"]*1000*(t->dAsk?1.2:1)+200;
    if(want&&!t->dAsk){t->dAsk=1;t->dGot=0;t->open=false;t->leaf=-1;} if(!t->dAsk)return;
    bool show=want&&t->dGot==nDoor()&&x>.8&&x<dw-1.5; if(show!=t->open){t->open=show;t->swapAt=wall();t->leaf=-1;} bool both=wall()-t->swapAt<.25;
    if(!want&&!both){ for(auto&o:t->door){if(o)AIRemoveObject(hs,o,REQ_REMOVE);o=0;} t->dAsk=0; return; }
    double o=show?min(smooth((x-1.8)/2),1-smooth((x-(dw-9))/2)):0; if(!both&&o==t->leaf&&wall()-t->leafAt<1)return; t->leafAt=wall(); t->leaf=both?-1:o; for(int i=0;i<NDOOR;i++)if(t->door[i]){ if(i<NCAR&&!both&&t->open&&o>0&&o<1)continue; Pose p=doorPose(t,i,o); if(!show&&!both)p.alt-=HIDE; SetDataOnSimObject(hs,DEF_POSE,t->door[i],0,0,sizeof p,&p); } }
static bool closedCar(const Train*t){ return !t->open||wall()-t->swapAt<.25; }
#include "stations.h"
#ifdef N700S_WASM
static const bool sndOn=false;      // V1.0 has no sound; ton_wasm.h holds the attempt
#include "efb.h"
static void soundFrame(){ efbFrame(); }
#else
#include "sound.h"
#endif
static void manageLights(){ double R=cfg["bahnhofslicht_km"]*1000; for(auto&p:parts){ double d=dist(user[0],user[1],p.p.lat,p.p.lon); if(!p.on&&d<R&&wall()>blockUntil){p.on=true;p.ask=false;} else if(p.on&&d>R*1.2+300){if(p.obj)AIRemoveObject(hs,p.obj,REQ_REMOVE);p.obj=0;p.on=p.ask=false;} if(p.obj)SetDataOnSimObject(hs,DEF_POSE,p.obj,0,0,sizeof p.p,&p.p); } }   // once per second: a new object first drops to the ground, a single early call gets lost
static void dropLights(){ for(auto&p:parts){if(p.obj)AIRemoveObject(hs,p.obj,REQ_REMOVE);p.obj=0;p.on=p.ask=false;} }
static map<DWORD,int> lpending;
static void moveGates(){ for(auto&g:gates){ if(!g.on)continue; double o=gateOpen(g); if(fabs(o-g.shown)<1e-3&&!(o!=g.shown&&(o==0||o==1))&&wall()-g.at<1)continue; g.at=wall(); if(g.asked==2*NCAR)g.shown=o;   /* again once per second: a new object first drops to the ground */  for(int i=0;i<2*NCAR;i++)if(g.obj[i]){Pose p=leafPose(g,i,o);SetDataOnSimObject(hs,DEF_POSE,g.obj[i],0,0,sizeof p,&p);} } }
static void spawnWarm(int&n){ for(auto&w:warm)if(!w.second.ask&&n<4){ w.second.ask=true; wpending[nextReq]=w.first; create(title(partOf(w.first.second)+w.first.first),warmPose(w.second,w.first.second),nextReq++); n++; } }
static void spawnSome(){ int n=0; for(auto*t:trains)while(t->alive&&t->asked<t->n&&n<4){ int i=t->asked++; double s=t->s-i*CARLEN; auto&q=trk[t->dir]; pending[nextReq]={t,i}; create(t->dy?dyPart(t->dir,i).c_str():title(partOf(i)+service(t->pl)),pose(q,s,turned(t,i),t->pl),nextReq++); n++; }
    for(auto*t:trains)while(t->alive&&t->dAsk>0&&t->dAsk<=NDOOR&&n<4){ int i=t->dAsk++-1; if(i>=NCAR&&slideOf(i)==0)continue; Pose p=doorPose(t,i,0); p.alt-=HIDE; string c=partOf(i%NCAR); pending[nextReq]={t,NCAR+i}; create(title(i<NCAR?"Door_"+c+service(t->pl):"Leaf_"+c+(i<2*NCAR?"_F":"_B")),p,nextReq++); n++; }
    spawnWarm(n);
    for(int k=0;k<(int)parts.size()&&n<4;k++){ auto&p=parts[k]; if(p.on&&!p.ask){p.ask=true;lpending[nextReq]=k;create(title(p.nah?"Light_Near":"Light_Far"),p.p,nextReq++);n++;} }
    for(int k=0;k<(int)gates.size();k++){ auto&g=gates[k]; while(g.on&&g.asked<2*NCAR&&n<4){ int i=g.asked++,c=i/2; gpending[nextReq]={k,i}; create(title("Gate_"+partOf(c)+(i%2?"_B":"_F")),leafPose(g,i,gateOpen(g)),nextReq++); n++; } } }
static void frame(double dt){ static int fc=0; fc++;
    for(auto*t:trains){ auto&q=trk[t->dir]; t->s=t->pl->sAt(clockNow-startOf(t)); 
        double ud=dist(user[0],user[1],q.lat(t->s-190),q.lon(t->s-190)); int nth=ud<6000?1:ud<12000?2:4; if(fc%nth)continue;
        if(t->got==t->n&&t->s==t->sentS&&closedCar(t)==t->sentC&&wall()-t->sentAt<1)continue; t->sentS=t->s;t->sentC=closedCar(t);t->sentAt=wall();     // a standing train needs no new position every frame
        for(int i=0;i<t->n;i++){ auto&c=t->car[i]; if(!c.obj)continue; Pose p=pose(q,t->s-i*CARLEN,turned(t,i),t->pl); if(!closedCar(t))p.alt-=HIDE; SetDataOnSimObject(hs,DEF_POSE,c.obj,0,0,sizeof p,&p); } }
    for(auto*t:trains)if(t->alive)moveDoors(t); moveGates(); moveWarm(); spawnSome(); soundFrame(); }
#ifdef N700S_WASM
#include "karte_wasm.h"
#else
#include "mapserver.h"
#endif
static void tick(){                                         // called on every rendered frame of the sim
    static double last=-1,acc=0,filt=1/60.; double w=wall(); if(last<0){last=w;return;} double dt=w-last; last=w; if(dt>1){dt=1;} if(paused)return;
    // smooth the frame time so that message jitter does not shake the train, but follow real time
    static double lag=0; filt+=(min(dt,.1)-filt)*.1; lag+=dt; double step=filt+(lag-filt)*.08; if(step<0)step=0; if(lag>.3)step=lag; lag-=step; if(held)step=0; clockNow+=step;
    if(!haveUser||fabs(user[0])+fabs(user[1])<.01)return; acc+=dt; if(acc>1||(trains.empty()&&acc>.25)){acc=0;manage();manageGates();manageLights();if(mapPort)buildState();} frame(step); }
static bool inJapan(double a,double o){return a>24&&a<46&&o>122&&o<147;}
static void gotCamera(const SC_CAMERA*c){ double x=c->x,y=c->y; static int m=0; if(m++<3)note("Kamera roh: %.6f %.6f %.2f ref %d, Blick %.2f Kurs %.2f Neigung %.2f\n",x,y,c->z,c->ref,c->pitch,c->hdg,c->bank);
    if(!inJapan(x,y)&&inJapan(x/RAD,y/RAD)){x/=RAD;y/=RAD;} if(!(fabs(x)<=90&&fabs(y)<=180)||fabs(x)+fabs(y)<.01)return; cam[0]=x;cam[1]=y;cam[2]=c->z;camHdg=c->hdg;camAt=wall(); }
static bool observer(){ static double t0=-1; double w=wall(); if(t0<0)t0=w; if(CameraGet&&cfg["kamera_folgen"]>0&&w>camBlock&&w-camAsk>(sndOn?.1:.5)){camAsk=w;CameraGet(hs,2);}
    bool c=w-camAt<3; if((int)c!=camUsed&&(c||w>5)){ camUsed=c; printf(c?"Zuege folgen der Kamera\n":"Kameraposition nicht verfuegbar, Zuege folgen dem Flugzeug\n"); } memcpy(user,c?cam:plane,24); return c||!CameraGet||cfg["kamera_folgen"]<=0||w-t0>2; }
static void setupSession(){
    auto def=[&](DWORD d,const char*n,const char*u){AddToDataDefinition(hs,d,n,u,4,0,SC_UNUSED);};
    def(DEF_POSE,"PLANE LATITUDE","degrees");def(DEF_POSE,"PLANE LONGITUDE","degrees");def(DEF_POSE,"PLANE ALTITUDE","meters");def(DEF_POSE,"PLANE PITCH DEGREES","degrees");def(DEF_POSE,"PLANE BANK DEGREES","degrees");def(DEF_POSE,"PLANE HEADING DEGREES TRUE","degrees");
    def(DEF_USER,"PLANE LATITUDE","degrees");def(DEF_USER,"PLANE LONGITUDE","degrees");def(DEF_USER,"PLANE ALTITUDE","meters");
    if(MapClientEventToSimEvent){MapClientEventToSimEvent(hs,EV_FZLL,"FREEZE_LATITUDE_LONGITUDE_SET");MapClientEventToSimEvent(hs,EV_FZALT,"FREEZE_ALTITUDE_SET");MapClientEventToSimEvent(hs,EV_FZATT,"FREEZE_ATTITUDE_SET");}
    if(SubscribeToSystemEvent)SubscribeToSystemEvent(hs,EV_PAUSE,"Pause");
    RequestDataOnSimObject(hs,REQ_USER,DEF_USER,SC_USER,PERIOD_VISUAL,0,0,0,0);
}
static void onMessage(SC_RECV*r){ switch(r->id){
          case ID_OPEN:printf("Verbunden mit dem Simulator\n");break; case ID_QUIT:quitSim=true;break;
          case ID_EVENT:{auto*e=(SC_EVENT*)r;if(e->event==EV_PAUSE)paused=e->data!=0;break;}
          case ID_CAMERA:gotCamera((SC_CAMERA*)r);break;
          case ID_EXC:{auto*e=(SC_EXC*)r; note("Ausnahme %lu, Paket %lu, Index %lu\n",e->exc,e->sendId,e->index); if(e->exc==EXC_CAMERA){camBlock=wall()+5;} else if(e->exc==22&&any_of(trains.begin(),trains.end(),[](Train*t){return t->dy&&t->got<t->n;})){ dyOff=true; for(auto*t:trains)if(t->dy)kill(t); note("Doctor Yellow fehlt im Paket, an seiner Stelle faehrt wieder der Nozomi\n"); } else if(e->exc==22){ if(!createFail++)printf("FEHLER: Der Simulator findet die Zugmodelle nicht. Liegt die neueste Fassung von n700s-simobjects im Community-Ordner, und wurde der Simulator danach neu gestartet?\n"); blockUntil=wall()+30; for(auto*t:trains)kill(t); for(auto&g:gates)dropGate(g); dropLights(); dropWarm(); } else {static int m=0;if(m++<8)printf("SimConnect-Hinweis %lu\n",e->exc);} break;}
          case ID_ASSIGNED:{auto*a=(SC_ASSIGNED*)r; auto wt=wpending.find(a->req); if(wt!=wpending.end()){ auto w=warm.find(wt->second); wpending.erase(wt); if(w!=warm.end()&&!w->second.obj){w->second.obj=a->obj;w->second.at=wall();freeze(a->obj);} else AIRemoveObject(hs,a->obj,REQ_REMOVE); break; } auto lt=lpending.find(a->req); if(lt!=lpending.end()){ auto&p=parts[lt->second]; lpending.erase(lt); if(p.on&&!p.obj){p.obj=a->obj;freeze(a->obj);SetDataOnSimObject(hs,DEF_POSE,a->obj,0,0,sizeof p.p,&p.p);} else AIRemoveObject(hs,a->obj,REQ_REMOVE); break; } auto gt=gpending.find(a->req);
              if(gt!=gpending.end()){ auto&g=gates[gt->second.first]; if(g.on&&!g.obj[gt->second.second]){g.obj[gt->second.second]=a->obj;freeze(a->obj);g.shown=-1;} else AIRemoveObject(hs,a->obj,REQ_REMOVE); gpending.erase(gt); }
              else {auto it=pending.find(a->req); if(it!=pending.end()){Train*t=it->second.first; int i=it->second.second; if(t->alive&&i>=NCAR){ if(t->dAsk&&!t->door[i-NCAR]){t->door[i-NCAR]=a->obj;freeze(a->obj);Pose p=doorPose(t,i-NCAR,0);p.alt-=HIDE;SetDataOnSimObject(hs,DEF_POSE,a->obj,0,0,sizeof p,&p);if(++t->dGot==nDoor())note("Zug %s: Wagen mit offenen Tueren bereit\n",t->dir?"nach Tokio":"nach Hakata");} else AIRemoveObject(hs,a->obj,REQ_REMOVE); } else if(t->alive){t->car[it->second.second].obj=a->obj;freeze(a->obj);if(++t->got==t->n)note("Zug %s: alle %d Wagen angelegt\n",t->dir?"nach Tokio":"nach Hakata",t->n);} else AIRemoveObject(hs,a->obj,REQ_REMOVE); pending.erase(it);}} break;}
          case ID_DATA:{auto*d=(SC_DATA*)r; if(d->req==REQ_USER){memcpy(plane,d->d,24);
#ifdef N700S_WASM
              toolFrame();
#endif
              if(observer()){haveUser=true;tick();}} else if(d->req==REQ_CHECK&&chkOpen){ chkOpen=false; double z=d->d[2]; note("Kopfwagen im Simulator: %.6f %.6f %.1f m, Abstand %.2f km\n",d->d[0],d->d[1],z,dist(user[0],user[1],d->d[0],d->d[1])/1000); } break;} } }
static void endSession(){
    if(!quitSim){dropWarm();dropLights();for(auto*t:trains)kill(t);for(auto&g:gates)dropGate(g);Sleep(200);} trains.clear();warm.clear();wpending.clear();pending.clear();gpending.clear();lpending.clear();for(auto&p:parts){p.obj=0;p.on=p.ask=false;}for(auto&g:gates){for(auto&o:g.obj)o=0;dropGate(g);} haveUser=false;
}
#ifdef N700S_WASM
#include "start_wasm.h"
#else
static BOOL WINAPI ctrl(DWORD){stopAll=true;Sleep(1500);return TRUE;}
static void session(){ setupSession();
    while(!stopAll&&!quitSim){ SC_RECV*r;DWORD n;bool any=false; if(_kbhit()){ int c=_getch(); soundKey(c); } while(SUCCEEDED(GetNextDispatch(hs,&r,&n))){ any=true; onMessage(r); } if(!any)Sleep(1); }
    endSession(); }
int main(){
    CreateMutexA(0,TRUE,"N700S_Verkehr"); if(GetLastError()==ERROR_ALREADY_EXISTS){printf("Das Fahrprogramm laeuft schon in einem anderen Fenster.\n");getchar();return 1;}   // a second copy would double every train
    char b[MAX_PATH];GetModuleFileNameA(0,b,MAX_PATH);exeDir=b;exeDir.resize(exeDir.find_last_of("\\/")+1); QueryPerformanceFrequency(&qf);QueryPerformanceCounter(&q0); timeBeginPeriod(1); logFile=fopen((exeDir+"N700S_Verkehr.log").c_str(),"w");
    printf("N700S Shinkansen, automatischer Verkehr Tokio - Hakata\nStreckendaten: (c) OpenStreetMap-Mitwirkende (ODbL)\nBeenden mit Strg+C\n\n"); loadCfg();
    if(!loadRoute()){printf("n700s_route.bin fehlt oder ist beschaedigt.\n");getchar();return 1;}
    buildPlans(); initGates(); if(!loadStations())printf("n700s_bahnhof.txt fehlt, Bahnhoefe bleiben dunkel und still\n");
    startMap(); startSound();
    if(!loadSC()){printf("SimConnect.dll nicht gefunden. Installiere die MSFS 2024 SDK oder kopiere SimConnect.dll aus\n[SDK]\\SimConnect SDK\\lib neben diese Datei.\n");getchar();return 1;}
    SetConsoleCtrlHandler(ctrl,TRUE); FILETIME ft;GetSystemTimeAsFileTime(&ft); startClock(((unsigned long long)ft.dwHighDateTime<<32|ft.dwLowDateTime)/1e7-11644473600.);
    bool said=false; while(!stopAll){ if(FAILED(Open(&hs,"N700S Traffic",0,0,0,0))){ if(!said){printf("Warte auf den Simulator...\n");fflush(stdout);said=true;} for(int i=0;i<30&&!stopAll;i++)Sleep(100); continue; } quitSim=false; session(); Close(hs); said=false; if(quitSim)printf("Simulator beendet\n"); }
    return 0; }
#endif
