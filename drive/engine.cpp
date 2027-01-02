// Shinkansen traffic: moves complete trains along the real Tokaido and Sanyo Shinkansen (Tokyo - Hakata, N700S) and the Tohoku Shinkansen (Tokyo - Omiya, E5 and H5) in MSFS 2024 via SimConnect.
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
static map<string,double> cfg={{"radius_km",6},{"max_zuege",16},{"hoehe_m",0},{"tueren_km",3},{"neigung_vorzeichen",-1},{"kamera_folgen",1},{"karte",1},{"karte_port",8770},{"karte_oeffnen",1},{"zugtueren_km",1.2},{"bahnhofslicht_km",6},{"ton",1},{"ton_lautstaerke",100},{"ton_zug",100},{"ton_bahnhof",100},{"ton_durchsagen",100},{"doctor_yellow",DY_DAYS},{"simulator_zeit",1}};
static void loadCfg(){ auto f=openData("n700s.ini"); string l; while(getline(f,l)){ size_t c=l.find(';'); if(c!=string::npos)l.resize(c); size_t e=l.find('='); if(e==string::npos)continue; string k=l.substr(0,e); k.erase(remove_if(k.begin(),k.end(),[](unsigned char x){return isspace(x);}),k.end()); if(cfg.count(k)) cfg[k]=atof(l.c_str()+e+1);} 
    cfg["radius_km"]=min(40.0,max(2.0,cfg["radius_km"])); cfg["max_zuege"]=min(24.0,max(1.0,cfg["max_zuege"])); cfg["tueren_km"]=min(10.0,max(0.0,cfg["tueren_km"])); }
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
static const int NDOOR=4*NCAR;
// sliding way in m of the front and rear leaf of every car on the platform side, + = towards the front of the car, 0 = the car has no such door. Every car has its doors where the real one has them, the leaves slide to the side without a window.
static const float SL[16][2]={{-.84f,-.84f},{-.84f,.84f},{.84f,-.84f},{-.84f,.84f},{-.84f,-.84f},{-.84f,.84f},{-.84f,-.84f},{0,.84f},{0,-.84f},{-.84f,0},{.84f,1.12f},{-.84f,.84f},{-.84f,-.84f},{-.84f,.84f},{.84f,-.84f},{-.84f,.84f}};
// E5 and H5 series, 10 cars, same meaning; the leaves slide towards the middle of the car. Car 10 runs in front to Omiya, car 1 to Tokyo. There are two versions of both: nose in front and, as _Tail, nose at the back
static const int NE5=10; static const float SE[NE5][2]={{-.84f,.84f},{-.84f,.84f},{-.84f,.84f},{-.84f,.84f},{-1.15f,.84f},{-.84f,.84f},{-.84f,.84f},{-.84f,.84f},{-1.15f,0},{-.84f,0}}; static bool e5Off=false;
struct Train{int dir;long long k;const Plan*pl=0;bool alive=true,dy=false,extra=false;double own=0;int n=NCAR;Car car[NCAR];                 // car 0 runs in front
    bool e5()const{return tohoku(dir);}
    int carNo(int c,bool door=false)const{return e5()&&(dir==2)!=(door&&flip)?NE5-c:c+1;}             // number of the car that runs at place c; door: of the one with open doors, places counted from the other end if the train stands there the other way round
    float slide(int i)const{ int c=i%NCAR,part=i/NCAR; if(part<1||part>2||c>=n)return 0; return e5()?SE[carNo(c,true)-1][part-1]:SL[c][part-1]; }
    bool has(int i)const{ int c=i%NCAR,part=i/NCAR; return c<n&&(part==0||(part==3?e5():slide(i)!=0)); }      // is there such an object
    int nDoor()const{ int m=0; for(int i=0;i<NDOOR;i++)m+=has(i); return m; }
    int asked=0,got=0;bool flip=false;double s=0,over=-1; DWORD door[NDOOR]={};int dAsk=0,dGot=0;bool open=false;double swapAt=-99,leaf=-1,leafAt=-99,near_=1e12;double sentS=-1,sentAt=-99;bool sentC=true; DWORD eye=0,eyeReq=0;double eyeS=-1;};   // flip: the platform is on the right, so the cars with open doors stand there the other way round; over: since when the run is finished; door: cars with open door ways, front leaves, rear leaves, rooms behind the doors (E5 and H5 only); 16 places each
static double startOf(const Train*t){ return t->extra?t->own:dep(t->dir,t->k); }     // extra: placed with the photo tool, runs by its own clock instead of the timetable
static const char* title(const string&part){ static map<string,string> m; auto&t=m[part]; if(t.empty())t="N700S_A_"+part; return t.c_str(); }
static string partOf(int i){ char b[8]; snprintf(b,8,"C%02d",i+1); return b; }        // 16 different cars
static string e5Title(const Train*t,int c,const char*part){ char b[48]; snprintf(b,48,"%s_%sCar%02d%s",t->pl->h5?"H5":"E5",part,t->carNo(c,*part),c==t->n-1?"_Tail":t->flip&&c&&!strcmp(part,"Door_")?"_R":"");      /* _R: roof the other way round, see train/seiten.py */ return b; }
static string service(const Plan*p){ return p->svc==NOZOMI?"":p->svc==KODAMA||p->svc==TSUBAME?"_K":"_H"; }     // destination display on the cars: Nozomi; Hikari, also for Sakura and Mizuho; Kodama
// Doctor Yellow (class 923, 7 cars): the inspection train is a rare sight: one round trip Tokyo - Hakata in two days. The real one runs about every ten days (doctor_yellow = 10).
// It takes the place of a Nozomi and runs through without a stop (asDY in fahrplan.h).
// doctor_yellow = days from trip to trip, 0 = never. The choice follows the calendar, so it does not repeat every week and a train that leaves the range and comes back is still the same one.
static double clockNow=0;                                     // seconds, 0 = a Monday, 0:00 in Japan
static const int NDY=7; static bool dyOff=false; static double epoch0=0;      // epoch0 + clock = seconds since 1970; the clock itself starts anew every week
static const double WEEK=DAY*7,MONDAY=4*DAY-9*3600;      // the first Monday of 1970 in Japan
static void setClock(double t){ clockNow=t-WEEK*floor(t/WEEK)+WEEK; epoch0=MONDAY+WEEK*floor(((double)time(0)-MONDAY-clockNow)/WEEK+.5); }
static void startClock(double unix_){ setClock(unix_-MONDAY); }
static bool isDY(int dir,long long k,const Plan&p){ double P=cfg["doctor_yellow"]*DAY; if(dyOff||P<=0||tohoku(dir)||!wholeLine(p))return false; double T=epoch0+dep(dir,k),back=min(DAY,P*.1);
    long long c=(long long)floor(T/P);
    unsigned long long x=(unsigned long long)c+0x9E3779B97F4A7C15ull; x=(x^(x>>30))*0xBF58476D1CE4E5B9ull; x=(x^(x>>27))*0x94D049BB133111EBull; x^=x>>31;
    double at=c*P+(x%100000)/1e5*(P-2*back)*.5+(dir?back:0); if(T<at)return false;                                              // the first train of its kind after this moment
    for(int j=1;j<=2*SLOTS;j++)if(wholeLine(planOf(dir,k-j)))return epoch0+dep(dir,k-j)<at; return true; }
static const Plan& planFor(int d,long long k){ auto&p=planOf(d,k); return isDY(d,k,p)?asDY(p):p; }      // what really runs in this slot
static string dyPart(int dir,int i){ int c=dir?NDY-i:i+1; return "DY_Car0"+to_string(c)+(i==NDY-1?"_Tail":""); }       // car 1 is at the Hakata end, car 7 at the Tokyo end
static bool turned(const Train*t,int i){ return t->dy?(t->dir?i>0:i==NDY-1):i==t->n-1; }                              // cars 1 to 6 are built with their front to Hakata, car 7 with its nose to the front
struct Pose{double lat,lon,alt,pitch,bank,hdg;};        // same order as data definition 1
static Pose pose(const Track&q,double s,bool rev,const Plan*pl=0){ double a=s+BOGIE,b=s-BOGIE,la,lo,lb,ob,za,zb; Pose p; if(pl&&pl->w){la=pl->lat(a);lo=pl->lon(a);lb=pl->lat(b);ob=pl->lon(b);za=pl->alt(a);zb=pl->alt(b);} else {la=q.lat(a);lo=q.lon(a);lb=q.lat(b);ob=q.lon(b);za=q.alt(a);zb=q.alt(b);}
    if(pl){ double oa=pl->side(a),ob2=pl->side(b); if(oa||ob2){ double c=cos(la*RAD),x=(lo-ob)*c,y=la-lb,h=hypot(x,y),k=1/EARTH/RAD; la+=oa*x/h*k;lo-=oa*y/h*k/c;lb+=ob2*x/h*k;ob-=ob2*y/h*k/c; } }      // to the left
    p.lat=(la+lb)/2;p.lon=(lo+ob)/2;p.alt=(za+zb)/2+cfg["hoehe_m"]; double e=(lo-ob)*cos(p.lat*RAD),n=la-lb; p.hdg=atan2(e,n)/RAD; double up=atan2(za-zb,2*BOGIE)/RAD; if(rev){p.hdg+=180;up=-up;} p.hdg=fmod(p.hdg+720,360); p.pitch=up*cfg["neigung_vorzeichen"]; p.bank=0; return p; }
// user = the point the traffic is built around: the active camera if the sim reports it, otherwise the aircraft
static HANDLE hs=0; static vector<Train*> trains; static double user[3]={0,0,0},plane[3]={0,0,0},cam[3]={0,0,0},camHdg=0; static double camAt=-99,camAsk=-99,camBlock=-99; static int camUsed=-1; static bool chkOpen=false; static bool haveUser=false,paused=false,quitSim=false; static volatile bool stopAll=false;
static map<DWORD,pair<Train*,int>> pending; static DWORD nextReq=1000; static int createFail=0; static double blockUntil=0;
static double offset=0;
enum{DEF_POSE=1,DEF_USER=2,DEF_TIME=7,REQ_USER=10,REQ_TIME=11,REQ_REMOVE=60,REQ_CHECK=70,EV_PAUSE=1,EV_FZLL=2,EV_FZALT=3,EV_FZATT=4};
// ground=1: some sim versions never draw objects that are created in the air. The exact height is set right after creation.
static void create(const char*title,const Pose&p,DWORD req,DWORD ground=1){ SC_INITPOS i={p.lat,p.lon,p.alt/.3048,p.pitch,0,p.hdg,ground,0}; if(AICreateSimulatedObject_EX1)AICreateSimulatedObject_EX1(hs,title,"",i,req); else AICreateSimulatedObject(hs,title,i,req); }
static void freeze(DWORD o){ if(TransmitClientEvent)for(DWORD e:{EV_FZLL,EV_FZALT,EV_FZATT})TransmitClientEvent(hs,o,e,1,1,0x10); }
static void kill(Train*t){ for(auto&c:t->car)if(c.obj)AIRemoveObject(hs,c.obj,REQ_REMOVE); for(auto&o:t->door){if(o)AIRemoveObject(hs,o,REQ_REMOVE);o=0;} if(t->eye)AIRemoveObject(hs,t->eye,REQ_REMOVE); t->eye=t->eyeReq=0; t->alive=false; for(auto&c:t->car)c.obj=0; }
static double nearest(const Track&q,double la,double lo,double&best){ best=1e12;int bi=0; for(int i=0;i<q.n;i+=10){double d=dist(la,lo,q.la[i]*1e-7,q.lo[i]*1e-7);if(d<best){best=d;bi=i;}} int c=bi; for(int i=max(0,c-10);i<min(q.n,c+11);i++){double d=dist(la,lo,q.la[i]*1e-7,q.lo[i]*1e-7);if(d<best){best=d;bi=i;}} return bi*q.step; }

static bool held=false,planOff=false; static set<pair<int,long long>> banned;      // photo tool: all trains stand, no timetable trains, trains that gave way
#ifdef N700S_WASM
#include "fototool.h"
#else
static void manageExtras(){} static bool blocked(int,long long,const Plan&,double){return false;}
#endif
// Which trains are worth their objects: only those the eye can see. A train whose cars are all deep in a tunnel stays away until it comes near the mouth.
static bool inTunnel(const Plan&p,double s,double len){ auto&q=*p.q; for(double x=s-len-500;x<=s+900;x+=50)if(!q.tun[min(q.n-1,max(0,(int)(x/q.step)))])return false; return true; }
static double away(const Plan&p,double s,double len){ double m=1e12; for(int i=0;i<=4;i++)m=min(m,dist(user[0],user[1],p.lat(s-len*i/4),p.lon(s-len*i/4))); return m; }      // distance of the nearest part of the train
static double lenOf(const Plan&p){ return (p.type==DYTYPE?NDY:tohoku(p.dir)?NE5:NCAR)*CARLEN; }
static void manage(){                                       // once per second: which trains exist
    static double lastMsg=-99; double R=cfg["radius_km"]*1000; double d0; nearest(trk[0],user[0],user[1],d0); if(trk.size()>2&&!e5Off){ double d2; nearest(trk[2],user[0],user[1],d2); d0=min(d0,d2); }
    manageExtras();
    struct Cand{double d;int dir;long long k;}; vector<Cand> c;
    if(!planOff)for(int d=0;d<(int)trk.size();d++){ if(tohoku(d)&&e5Off)continue; for(long long k=kFrom(d,clockNow);;k--){ double tau=clockNow-dep(d,k); if(tau>longest)break; auto&pl=planFor(d,k); if(!pl.runs()||tau<0||tau>=pl.total())continue; double s=pl.sAt(tau); if(blocked(d,k,pl,s))continue; double m=away(pl,s,lenOf(pl)); if(m>R*1.2||(m>1000&&inTunnel(pl,s,lenOf(pl))))continue; if(pl.type==DYTYPE&&m<R)m*=.001; c.push_back({m,d,k}); } }
    sort(c.begin(),c.end(),[](const Cand&a,const Cand&b){return a.d<b.d;}); size_t mx=(size_t)cfg["max_zuege"];
    auto next=[&](const Train*t)->const Train*{ if(t->pl->nd<0)return 0; long long k=dayOf(t->k)*SLOTS+t->pl->ni; for(auto*u:trains)if(u->alive&&!u->extra&&u->dir==t->pl->nd&&u->k==k)return u; return 0; };
    for(auto*t:trains){ if(t->extra)continue; double m=1e12;size_t r=0; for(size_t i=0;i<c.size();i++)if(c[i].dir==t->dir&&c[i].k==t->k){m=c[i].d;r=i;}
        if(!planOff&&clockNow-startOf(t)>=t->pl->total()){ if(t->over<0)t->over=wall(); auto*u=next(t); double x=wall()-t->over; if(t->pl->nd>=0&&(x<1.5||(u&&u->got<u->n&&x<20)))continue; }      // the same train set goes on as another run: stay until its cars are there
        if(m>R*1.2||r>=mx+1){kill(t);printf("Zug %s entfernt\n",dirName(t->dir));} }
    trains.erase(remove_if(trains.begin(),trains.end(),[](Train*t){return !t->alive;}),trains.end());   // objects keep living in 'pending' until answered
    if(wall()>blockUntil) for(size_t i=0;i<c.size()&&i<mx;i++){ if(count_if(trains.begin(),trains.end(),[](Train*t){return !t->extra&&t->over<0;})>=(long)mx)break; if(c[i].d>R)continue; bool ex=false; for(auto*t:trains)ex|=t->dir==c[i].dir&&t->k==c[i].k; if(!ex){auto*t=new Train;t->dir=c[i].dir;t->k=c[i].k;t->pl=&planFor(t->dir,t->k);t->dy=t->pl->type==DYTYPE;t->n=t->dy?NDY:t->e5()?NE5:NCAR;t->s=t->pl->sAt(clockNow-startOf(t));trains.push_back(t);printf("%s %d %s erscheint in %.1f km Entfernung\n",TYPE_NAME[t->pl->type],t->pl->no,dirName(t->dir),c[i].d/1000);} }
    if(wall()-lastMsg>30){ lastMsg=wall(); if(d0>R)printf("Du bist %.0f km von der Strecke entfernt. Guter Ort: Fuji-Ebene, 35.142 N 138.663 E\n",d0/1000);
        else for(int d=0;d<(int)trk.size();d++){ double x,s=nearest(trk[d],user[0],user[1],x),w=1e12; if(x>R||(tohoku(d)&&e5Off))continue; const Plan*b=0; for(long long k=kFrom(d,clockNow-longest);dep(d,k)<clockNow+min(w,8*3600.);k++){ auto&pl=planOf(d,k); if(!pl.runs()||pl.type==EMPTY||!pl.covers(s))continue; double y=dep(d,k)+pl.tauAt(s)-clockNow; if(y>0&&y<w){w=y;b=&pl;} } if(b)printf("Naechste Durchfahrt %s: %s %d in %d:%02d min\n",dirName(d),TYPE_NAME[b->type],b->no,int(w)/60,int(w)%60); else printf("Naechste Durchfahrt %s: in den naechsten acht Stunden keine\n",dirName(d)); } }
    static double lastChk=0; if(wall()-lastChk>10){ lastChk=wall(); int z=(int)fmod(clockNow,DAY); note("%02d:%02d:%02d in Japan, Beobachter %.5f %.5f, Flugzeug %.5f %.5f, Strecke %.2f km, Zuege %d\n",z/3600,z/60%60,z%60,user[0],user[1],plane[0],plane[1],d0/1000,(int)trains.size());
        for(auto*t:trains)if(t->car[0].obj){ auto&q=trk[t->dir]; Pose p=pose(q,t->s,false,t->pl); note("Kopfwagen Soll: %.6f %.6f %.1f m%s\n",p.lat,p.lon,p.alt,q.tun[min(q.n-1,max(0,(int)(t->s/q.step)))]?" (Tunnel)":""); RequestDataOnSimObject(hs,(chkOpen=true,REQ_CHECK),DEF_USER,t->car[0].obj,1,0,0,0,0); break; } }
    fflush(stdout);
}
// ---------------------------------------------------------------- platform gates: 16 cars (E5 and H5: 10) x 2 sliding leaf sets per platform
static bool e5Gates=true;      // false: the package has none for E5 and H5
struct Gate{int tr,st,tk; const char*name; int n()const{return 2*(tohoku(tr)?NE5:NCAR);}const Plan*pl;double la,lo,far=1e9;bool on=false;DWORD obj[2*NCAR]={};int asked=0;double shown=-1,at=0;}; static vector<Gate> gates; static map<DWORD,pair<int,int>> gpending;
static const double SLIDE=1.10;
// Every platform that the timetable uses has gates, in the direction that has the platform on its left. The ones beside the running tracks are seen from far, the others only from near by
static void initGates(){ gates.clear(); static deque<Plan> own; own.clear(); for(int d=0;d<(int)trk.size();d++)for(int k=0;k<(int)trk[d].st.size();k++){ auto&q=trk[d]; auto&s_=q.st[k]; if(tohoku(d)&&q.tun[s_.node])continue; /* Ueno: platform below the ground, not modelled */
        const bool tokyo=!strcmp(s_.name,"Tokyo"),both=tokyo||(!tohoku(d)&&!(s_.flags&LOOP)); set<int> used; for(auto&W:plans)for(int e=0;e<(int)trk.size();e++)if(e==d||(both&&e==(d^1)))for(auto&p:W[e])if(p.type!=EMPTY)for(auto&x:p.c)if(!strcmp(trk[e].st[x.st].name,s_.name))used.insert(x.tk);
        if(any_of(used.begin(),used.end(),[](int t){return t>=30;})){ int a=*used.rbegin()<40?30:40,b=a==30?37:45; for(int t=a;t<=b;t++)used.insert(t); }      // Shin-Osaka, Hakata: also at a track that no train uses
        for(int tk:used){ Call c={k,0,0,0,tk,0,false}; place(d,c); if(c.right||(!tohoku(d)&&s_.flags&LOOP&&!c.off))continue; own.emplace_back(); Plan&p=own.back(); p.dir=d;p.q=&q; if(tokyoGl(tk))p.w=wayOf(d,tk); if(c.off||ownPlace(tk))p.off={c};
            Gate g; g.tr=d;g.st=k;g.tk=tk;g.name=s_.name;g.pl=&p; if(p.w||(c.off&&!(s_.flags&LOOP)))g.far=700; Pose a=pose(q,s_.node*(double)q.step-(g.n()/2-1)*CARLEN/2,false,&p); g.la=a.lat;g.lo=a.lon; gates.push_back(g); } } }
static double smooth(double x){x=min(1.0,max(0.0,x));return x*x*(3-2*x);}
static Pose leafPose(const Gate&g,int i,double open){ auto&q=trk[g.tr]; Pose p=pose(q,q.st[g.st].node*(double)q.step-(i/2)*CARLEN,false,g.pl); double m=(i%2?-1:1)*SLIDE*open; p.lat+=m*cos(p.hdg*RAD)/EARTH/RAD; p.lon+=m*sin(p.hdg*RAD)/EARTH/RAD/cos(p.lat*RAD); p.pitch=0; return p; }
static double gateOpen(const Gate&g){ double o=0;  // opens 1.5 s after the stop, starts to close 9.6 s before departure, a moment before the train doors, and is shut 1.2 s after them; the direction of the train does not matter
    for(auto*t:trains)if(t->alive&&!t->dy&&t->pl->type!=EMPTY&&tohoku(t->dir)==tohoku(g.tr))for(auto&c:t->pl->c)if(c.tk==g.tk&&!strcmp(trk[t->dir].st[c.st].name,g.name)){ double dw=c.dep-c.arr,x=clockNow-startOf(t)-c.arr; if(x>0&&x<dw)o=max(o,min(smooth((x-1.5)/2.5),1-smooth((x-(dw-9.6))/4.4))); } return o; }
static void dropGate(Gate&g){ for(auto&o:g.obj){ if(o)AIRemoveObject(hs,o,REQ_REMOVE); o=0; } g.on=false;g.asked=0;g.shown=-1; }
static void manageGates(){ for(auto&g:gates){ double R=min(g.far,cfg["tueren_km"]*1000); double d=dist(user[0],user[1],g.la,g.lo); if(!g.on&&d<R&&wall()>blockUntil&&!(tohoku(g.tr)&&(e5Off||!e5Gates))){g.on=true;g.asked=0;g.shown=-1;} else if(g.on&&d>R*1.25+200)dropGate(g); } }
// ---------------------------------------------------------------- train doors: while a train stands near the camera its cars are exchanged for the same cars with open door ways, the leaves are separate objects
static const double HIDE=80;
static const Call* stopNow(const Train*t,double&x){ if(t->dy||t->pl->type==EMPTY)return 0; double tau=clockNow-startOf(t); for(auto&c:t->pl->c){ x=tau-c.arr; if(x>-15&&x<c.dep-c.arr+4)return (trk[t->dir].st[c.st].flags&LOOP)&&!c.off?0:&c;      // no platform beside the main track
        } return 0; }   // the stop and the seconds since the arrival at the platform
// The cars have their doors on the left. At a platform on the right the whole train with open doors is shown turned round: the car of place c then stands at the place counted from the other end.
static Pose doorPose(const Train*t,int i,double o){ int c=i%NCAR; bool rev=(c==t->n-1)!=t->flip; Pose p=pose(trk[t->dir],t->s-(t->flip?t->n-1-c:c)*CARLEN,rev,t->pl); if(i>=NCAR&&i<3*NCAR&&o>0){ double in=.055*min(1.,o/.12),sl=t->slide(i)*max(0.,(o-.1)/.9),h=p.hdg*RAD,r=c==t->n-1?-1:1; double n=sl*cos(h)-in*r*sin(h),e=sl*sin(h)+in*r*cos(h); p.lat+=n/EARTH/RAD;p.lon+=e/EARTH/RAD/cos(p.lat*RAD); } return p; }
static const size_t DOORTRAINS=8;      // so many trains at the platforms have open doors at once, the nearest ones; Tokyo has up to eight
static void nearDoors(){ vector<double> d; for(auto*t:trains){ double x; t->near_=t->alive&&stopNow(t,x)?away(*t->pl,t->s,(t->n-1)*CARLEN)*(t->dAsk?.8:1):1e12; if(t->near_<1e12)d.push_back(t->near_); } if(d.size()<=DOORTRAINS)return; sort(d.begin(),d.end()); for(auto*t:trains)if(t->near_>d[DOORTRAINS-1])t->near_=1e12; }
static void moveDoors(Train*t){ if(t->dy)return; double x=-99; const Call*c=stopNow(t,x); double dw=c?c->dep-c->arr:0; bool want=c&&x<dw&&t->got==t->n&&t->near_<cfg["zugtueren_km"]*1000*(t->dAsk?1.2:1);
    if(want&&!t->dAsk){t->dAsk=1;t->dGot=0;t->open=false;t->leaf=-1;t->flip=c->right;} if(!t->dAsk)return;
    bool show=want&&t->dGot==t->nDoor()&&x>.8&&x<dw-1.5; if(show!=t->open){t->open=show;t->swapAt=wall();t->leaf=-1;} bool both=wall()-t->swapAt<.25;
    if(!want&&!both){ for(auto&o:t->door){if(o)AIRemoveObject(hs,o,REQ_REMOVE);o=0;} t->dAsk=0; return; }
    double o=show?min(smooth((x-1.8)/2),1-smooth((x-(dw-9))/2.6)):0; /* shut at the hiss in zug_tuer_zu */ if(!both&&o==t->leaf&&wall()-t->leafAt<1)return; t->leafAt=wall(); t->leaf=both?-1:o; for(int i=0;i<NDOOR;i++)if(t->door[i]){ if((i<NCAR||i>=3*NCAR)&&!both&&t->open&&o>0&&o<1)continue; Pose p=doorPose(t,i,o); if(!show&&!both)p.alt-=HIDE; SetDataOnSimObject(hs,DEF_POSE,t->door[i],0,0,sizeof p,&p); } }
static bool closedCar(const Train*t){ return !t->open||wall()-t->swapAt<.25; }
#include "stations.h"
#ifdef N700S_WASM
#include "efb.h"
#include "ton_wasm.h"
#include "kamera_wasm.h"
#else
#include "sound.h"
#endif
static void manageLights(){ double R=cfg["bahnhofslicht_km"]*1000; for(auto&p:parts){ double d=dist(user[0],user[1],p.p.lat,p.p.lon); if(!p.on&&d<R&&wall()>blockUntil){p.on=true;p.ask=false;} else if(p.on&&d>R*1.2+300){if(p.obj)AIRemoveObject(hs,p.obj,REQ_REMOVE);p.obj=0;p.on=p.ask=false;} if(p.obj)SetDataOnSimObject(hs,DEF_POSE,p.obj,0,0,sizeof p.p,&p.p); } }   // once per second: a new object first drops to the ground, a single early call gets lost
static void dropLights(){ for(auto&p:parts){if(p.obj)AIRemoveObject(hs,p.obj,REQ_REMOVE);p.obj=0;p.on=p.ask=false;} }
static map<DWORD,int> lpending;
static void moveGates(){ for(auto&g:gates){ if(!g.on)continue; double o=gateOpen(g); if(fabs(o-g.shown)<1e-3&&!(o!=g.shown&&(o==0||o==1))&&wall()-g.at<1)continue; g.at=wall(); if(g.asked==g.n())g.shown=o;   /* again once per second: a new object first drops to the ground */  for(int i=0;i<g.n();i++)if(g.obj[i]){Pose p=leafPose(g,i,o);SetDataOnSimObject(hs,DEF_POSE,g.obj[i],0,0,sizeof p,&p);} } }
static void spawnSome(){ int n=0; for(auto*t:trains)while(t->alive&&t->asked<t->n&&n<4){ int i=t->asked++; double s=t->s-i*CARLEN; auto&q=trk[t->dir]; pending[nextReq]={t,i}; string own=t->e5()?e5Title(t,i,""):""; create(t->e5()?own.c_str():t->dy?dyPart(t->dir,i).c_str():title(partOf(i)+service(t->pl)),pose(q,s,turned(t,i),t->pl),nextReq++); n++; }
    for(auto*t:trains)while(t->alive&&t->dAsk>0&&t->dAsk<=NDOOR&&n<4){ int i=t->dAsk++-1; if(!t->has(i))continue; Pose p=doorPose(t,i,0); p.alt-=HIDE; string c=partOf(i%NCAR); pending[nextReq]={t,NCAR+i}; static const char* PART[4]={"Door_","Leaf1_","Leaf2_","Room_"}; string own=t->e5()?e5Title(t,i%NCAR,PART[i/NCAR]):""; create(t->e5()?own.c_str():title(i<NCAR?"Door_"+c+service(t->pl):"Leaf_"+c+(i<2*NCAR?"_F":"_B")),p,nextReq++); n++; }
    for(int k=0;k<(int)parts.size()&&n<4;k++){ auto&p=parts[k]; if(p.on&&!p.ask){p.ask=true;lpending[nextReq]=k;create(title(p.nah?"Light_Near":"Light_Far"),p.p,nextReq++);n++;} }
    for(int k=0;k<(int)gates.size();k++){ auto&g=gates[k]; while(g.on&&g.asked<g.n()&&n<4){ int i=g.asked++,c=i/2; gpending[nextReq]={k,i}; char e5[24]; snprintf(e5,24,"E5_Gate_%c%02d_%c",g.tr==2?'O':'T',c+1,i%2?'B':'F'); create(tohoku(g.tr)?e5:title("Gate_"+partOf(c)+(i%2?"_B":"_F")),leafPose(g,i,gateOpen(g)),nextReq++); n++; } } }
static void frame(double dt){ static int fc=0; fc++;
    for(auto*t:trains){ auto&q=trk[t->dir]; t->s=t->pl->sAt(clockNow-startOf(t)); 
        double ud=dist(user[0],user[1],q.lat(t->s-190),q.lon(t->s-190)); int nth=ud<2500?1:2; if(fc%nth)continue;
        if(t->got==t->n&&t->s==t->sentS&&closedCar(t)==t->sentC&&wall()-t->sentAt<1)continue; t->sentS=t->s;t->sentC=closedCar(t);t->sentAt=wall();     // a standing train needs no new position every frame
        for(int i=0;i<t->n;i++){ auto&c=t->car[i]; if(!c.obj)continue; Pose p=pose(q,t->s-i*CARLEN,turned(t,i),t->pl); if(!closedCar(t))p.alt-=HIDE; SetDataOnSimObject(hs,DEF_POSE,c.obj,0,0,sizeof p,&p); } }
    if(fc%15==1)nearDoors(); for(auto*t:trains)if(t->alive)moveDoors(t); moveGates(); spawnSome(); soundFrame();
#ifdef N700S_WASM
    eyeFrame();
#endif
}
#ifdef N700S_WASM
#include "karte_wasm.h"
#else
#include "mapserver.h"
#endif
// The time of day comes from the simulator, so the trains of 8 o'clock run when it is 8 o'clock there. Small differences are evened out, a jump (the user sets another time) is followed at once.
static bool timeSeen=false; static double simRate=1,slew=0;
static void gotTime(double zulu,double dow,double rate){ static double lastT=0,lastC=0; if(cfg["simulator_zeit"]<=0||!(zulu>=0&&zulu<=DAY)||!(dow>=0&&dow<7)){timeSeen=true;return;} simRate=rate>=.1&&rate<=16?rate:1;
    double t=(floor(dow)-1)*DAY+zulu+9*3600; t-=WEEK*floor(t/WEEK); double step=remainder(t-lastT,WEEK)-remainder(clockNow-lastC,WEEK),diff=remainder(t-clockNow,WEEK);
    if(!timeSeen||fabs(step)>5){ setClock(t); slew=0; int z=(int)t; printf("Uhr gestellt: Tag %d, %02d:%02d in Japan\n",z/86400+1,z/3600%24,z/60%60); } else slew=!held&&fabs(diff)<30&&fabs(step)<.5?min(.03,max(-.03,diff*.1)):0;
    timeSeen=true; lastT=t; lastC=clockNow; }
static void tick(){                                         // called on every rendered frame of the sim
    static double last=-1,acc=0,filt=1/60.; double w=wall(); if(last<0){last=w;return;} double dt=w-last; last=w; if(dt>1){dt=1;} if(paused)return; if(!timeSeen&&w<4)return;
    // smooth the frame time so that message jitter does not shake the train, but follow real time
    static double lag=0; filt+=(min(dt,.1)-filt)*.1; lag+=dt; double step=filt+(lag-filt)*.08; if(step<0)step=0; if(lag>.3)step=lag; lag-=step; step*=simRate; if(held)step=0; clockNow+=step*(1+slew);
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
    def(DEF_TIME,"ZULU TIME","seconds");def(DEF_TIME,"ZULU DAY OF WEEK","number");def(DEF_TIME,"SIMULATION RATE","number");
    if(MapClientEventToSimEvent){MapClientEventToSimEvent(hs,EV_FZLL,"FREEZE_LATITUDE_LONGITUDE_SET");MapClientEventToSimEvent(hs,EV_FZALT,"FREEZE_ALTITUDE_SET");MapClientEventToSimEvent(hs,EV_FZATT,"FREEZE_ATTITUDE_SET");}
    if(SubscribeToSystemEvent)SubscribeToSystemEvent(hs,EV_PAUSE,"Pause");
    RequestDataOnSimObject(hs,REQ_USER,DEF_USER,SC_USER,PERIOD_VISUAL,0,0,0,0); RequestDataOnSimObject(hs,REQ_TIME,DEF_TIME,SC_USER,PERIOD_SECOND,0,0,0,0);
}
static void onMessage(SC_RECV*r){ switch(r->id){
          case ID_OPEN:printf("Verbunden mit dem Simulator\n");break; case ID_QUIT:quitSim=true;break;
          case ID_EVENT:{auto*e=(SC_EVENT*)r;if(e->event==EV_PAUSE)paused=e->data!=0;break;}
          case ID_CAMERA:gotCamera((SC_CAMERA*)r);break;
          case ID_EXC:{auto*e=(SC_EXC*)r; note("Ausnahme %lu, Paket %lu, Index %lu\n",e->exc,e->sendId,e->index);
#ifdef N700S_WASM
              if(e->exc==22&&(tonFailed(e->sendId)||eyeFailed(e->sendId)))break;
#endif
              if(e->exc==EXC_CAMERA){camBlock=wall()+5;} else if(e->exc==22&&any_of(trains.begin(),trains.end(),[](Train*t){return t->dy&&t->got<t->n;})){ dyOff=true; for(auto*t:trains)if(t->dy)kill(t); note("Doctor Yellow fehlt im Paket, an seiner Stelle faehrt wieder der Nozomi\n"); } else if(e->exc==22&&any_of(trains.begin(),trains.end(),[](Train*t){return t->alive&&t->e5()&&(t->got<t->n||(t->dAsk&&t->dGot<t->nDoor()));})){ e5Off=true; for(auto*t:trains)if(t->e5())kill(t); for(auto&g:gates)if(tohoku(g.tr))dropGate(g); printf("E5 und H5 fehlen im Paket, auf der Tohoku-Strecke faehrt nichts\n"); } else if(e->exc==22&&(e5Off||any_of(gpending.begin(),gpending.end(),[](const pair<const DWORD,pair<int,int>>&x){return tohoku(gates[x.second.first].tr);}))){ e5Gates=false; for(auto i=gpending.begin();i!=gpending.end();)if(tohoku(gates[i->second.first].tr))i=gpending.erase(i);else ++i; for(auto&g:gates)if(tohoku(g.tr))dropGate(g); note("Bahnsteigtore fuer E5 und H5 fehlen im Paket\n"); } else if(e->exc==22){ if(!createFail++)printf("FEHLER: Der Simulator findet die Zugmodelle nicht. Liegt die neueste Fassung von japan-shinkansen im Community-Ordner, und wurde der Simulator danach neu gestartet?\n"); blockUntil=wall()+30; for(auto*t:trains)kill(t); for(auto&g:gates)dropGate(g); dropLights(); } else {static int m=0;if(m++<8)printf("SimConnect-Hinweis %lu\n",e->exc);} break;}
          case ID_ASSIGNED:{auto*a=(SC_ASSIGNED*)r;
#ifdef N700S_WASM
              if(eyeAssigned(a->req,a->obj)||tonAssigned(a->req,a->obj))break;
#endif
              auto lt=lpending.find(a->req); if(lt!=lpending.end()){ auto&p=parts[lt->second]; lpending.erase(lt); if(p.on&&!p.obj){p.obj=a->obj;freeze(a->obj);SetDataOnSimObject(hs,DEF_POSE,a->obj,0,0,sizeof p.p,&p.p);} else AIRemoveObject(hs,a->obj,REQ_REMOVE); break; } auto gt=gpending.find(a->req);
              if(gt!=gpending.end()){ auto&g=gates[gt->second.first]; if(g.on&&!g.obj[gt->second.second]){g.obj[gt->second.second]=a->obj;freeze(a->obj);g.shown=-1;} else AIRemoveObject(hs,a->obj,REQ_REMOVE); gpending.erase(gt); }
              else {auto it=pending.find(a->req); if(it!=pending.end()){Train*t=it->second.first; int i=it->second.second; if(t->alive&&i>=NCAR){ if(t->dAsk&&!t->door[i-NCAR]){t->door[i-NCAR]=a->obj;freeze(a->obj);Pose p=doorPose(t,i-NCAR,0);p.alt-=HIDE;SetDataOnSimObject(hs,DEF_POSE,a->obj,0,0,sizeof p,&p);if(++t->dGot==t->nDoor())note("Zug %s: Wagen mit offenen Tueren bereit\n",dirName(t->dir));} else AIRemoveObject(hs,a->obj,REQ_REMOVE); } else if(t->alive){t->car[it->second.second].obj=a->obj;freeze(a->obj);if(++t->got==t->n)note("Zug %s: alle %d Wagen angelegt\n",dirName(t->dir),t->n);} else AIRemoveObject(hs,a->obj,REQ_REMOVE); pending.erase(it);}} break;}
          case ID_DATA:{auto*d=(SC_DATA*)r; if(d->req==REQ_USER){memcpy(plane,d->d,24);
#ifdef N700S_WASM
              toolFrame();
#endif
              if(observer()){haveUser=true;tick();}} else if(d->req==REQ_TIME)gotTime(d->d[0],d->d[1],d->d[2]); else if(d->req==REQ_CHECK&&chkOpen){ chkOpen=false; double z=d->d[2]; note("Kopfwagen im Simulator: %.6f %.6f %.1f m, Abstand %.2f km\n",d->d[0],d->d[1],z,dist(user[0],user[1],d->d[0],d->d[1])/1000); } break;} } }
static void endSession(){
#ifdef N700S_WASM
    if(!quitSim)dropTon();
#endif
    if(!quitSim){dropLights();for(auto*t:trains)kill(t);for(auto&g:gates)dropGate(g);Sleep(200);} trains.clear();pending.clear();gpending.clear();lpending.clear();for(auto&p:parts){p.obj=0;p.on=p.ask=false;}for(auto&g:gates){for(auto&o:g.obj)o=0;dropGate(g);} haveUser=false;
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
    printf("Japan Shinkansen, automatischer Verkehr Tokio - Hakata\nStreckendaten: (c) OpenStreetMap-Mitwirkende (ODbL)\nBeenden mit Strg+C\n\n"); loadCfg();
    if(!loadRoute()){printf("n700s_route.bin fehlt oder ist beschaedigt.\n");getchar();return 1;}
    if(!loadPlans()){printf("n700s_fahrplan.txt fehlt oder ist beschaedigt.\n");getchar();return 1;} initGates(); if(!loadStations())printf("n700s_bahnhof.txt fehlt, Bahnhoefe bleiben dunkel und still\n");
    startMap(); startSound();
    if(!loadSC()){printf("SimConnect.dll nicht gefunden. Installiere die MSFS 2024 SDK oder kopiere SimConnect.dll aus\n[SDK]\\SimConnect SDK\\lib neben diese Datei.\n");getchar();return 1;}
    SetConsoleCtrlHandler(ctrl,TRUE); FILETIME ft;GetSystemTimeAsFileTime(&ft); startClock(((unsigned long long)ft.dwHighDateTime<<32|ft.dwLowDateTime)/1e7-11644473600.);
    bool said=false; while(!stopAll){ if(FAILED(Open(&hs,"N700S Traffic",0,0,0,0))){ if(!said){printf("Warte auf den Simulator...\n");fflush(stdout);said=true;} for(int i=0;i<30&&!stopAll;i++)Sleep(100); continue; } quitSim=false; session(); Close(hs); said=false; if(quitSim)printf("Simulator beendet\n"); }
    return 0; }
#endif
