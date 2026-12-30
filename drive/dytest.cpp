// native check of the drive module: runs the real engine.cpp against a small stand-in for SimConnect and follows one Doctor Yellow and one normal train
#include <map>
#include <string>
#include <vector>
#include <deque>
#include <cstring>
#include <cmath>
#include <ctime>
static double NOW=0; static int fake_clock(int,timespec*t){t->tv_sec=(time_t)NOW;t->tv_nsec=(long)((NOW-floor(NOW))*1e9);return 0;}
#define clock_gettime fake_clock
#include "engine.cpp"
struct Ob{string t;double p[6];}; static map<DWORD,Ob> ob; static DWORD no=100; static deque<pair<DWORD,DWORD>> asg; static bool missing=false; static int excq=0; static double CA,CO; static map<string,int> created;
#include "stubs.inc"
int main(int c,char**v){ int N=atoi(v[1]); missing=c>2&&atoi(v[2]); loadCfg(); if(!loadRoute()){puts("route");return 1;} buildPlans(); initGates(); loadStations(); cfg["doctor_yellow"]=N; hs=(HANDLE)1; clockNow=86400*7+1000; setupSession();
  // how often
  for(int d=0;d<2;d++){int n=0,z=0;for(long long k=0;k<20000;k++){auto&p=planOf(d,k);if(p.runs()&&p.type==0){z++;n+=isDY(d,k,p);}} fprintf(stderr,"dir %d: Nozomi %d je Tag %.0f, davon Doctor Yellow %d (einer in %.1f), im Mittel alle %.1f h\n",d,z,z/20000.*240,n,n?z/(double)n:0,n?20000*.1/n:0);}
  int bad=0,seen[2]={0,0},gmax=0; double maxgap=0; auto&q0_=trk[0];
  for(int d=0;d<2;d++){ // camera at Nagoya
    int st=-1; for(size_t i=0;i<trk[d].st.size();i++)if(!strcmp(trk[d].st[i].name,"Nagoya"))st=i; double s=trk[d].st[st].node*(double)trk[d].step-90; CA=trk[d].lat(s);CO=trk[d].lon(s); (void)q0_;
    for(int f=0;f<60*60*(N==1?14:30);f++){ NOW+=1/30.; while(!asg.empty()){SC_ASSIGNED a={};a.id=ID_ASSIGNED;a.req=asg.front().first;a.obj=asg.front().second;asg.pop_front();onMessage(&a);} if(excq){excq=0;SC_EXC e={};e.id=ID_EXC;e.exc=22;onMessage(&e);}
      user[0]=cam[0]=CA;user[1]=cam[1]=CO;camAt=wall();haveUser=true;tick();
      for(auto*t:trains)if(t->dy&&t->got==t->n){ if(t->n!=7)bad++; seen[t->dir]|=1; bool stand=false; double dw; if(stopTime(t,dw)>5&&dw-stopTime(t,dw)>5&&t->pl->stay[0]>=0)stand=true; if(stand)seen[t->dir]|=2; if(t->dAsk)bad++;
        for(int i=0;i<7;i++){ auto&o=ob[t->car[i].obj]; string w=dyPart(t->dir,i); if(o.t!=w)bad++; double hd=o.p[5]; Pose p=pose(trk[t->dir],t->s-i*25,false,t->pl); double x=fabs(remainder(hd-p.hdg,360)); bool r=x>90; bool want=t->dir==0?i==6:i>0; if(r!=want)bad++; if(i){auto&a=ob[t->car[i-1].obj]; double g=dist(a.p[0],a.p[1],o.p[0],o.p[1]); maxgap=max(maxgap,fabs(g-25));} }
        // gates at this station stay shut unless another train stands there
        if(stand)for(auto&g:gates)if(g.tr==t->dir&&g.st==st){bool other=false;for(auto*u:trains)if(u!=t&&u->dir==t->dir){double z;if(stopTime(u,z)>-5)other=true;} if(!other&&gateOpen(g)>0)gmax++;} } } }
  size_t alive=0; for(auto*t:trains)alive+=t->n; map<string,int> cnt; for(auto&k:created)if(k.first[0]=='D')cnt[k.first]=k.second; for(auto&k:cnt)fprintf(stderr,"  %s x%d\n",k.first.c_str(),k.second);
  fprintf(stderr,"gesehen dir0 %d dir1 %d (3 = fahrend und im Halt), Fehler %d, Abstand der Wagen weicht hoechstens %.3f m ab, Bahnsteigtueren faelschlich offen %d, Objekte %zu, dyOff %d, Zuege %zu\n",seen[0],seen[1],bad,maxgap,gmax,ob.size(),dyOff,trains.size()); }
