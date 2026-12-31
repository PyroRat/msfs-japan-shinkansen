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
int main(int c,char**v){ double N=atof(v[1]); missing=c>2&&atoi(v[2]); loadCfg(); if(!loadRoute()){puts("route");return 1;} buildPlans(); initGates(); loadStations(); cfg["doctor_yellow"]=N; hs=(HANDLE)1; startClock(1798650000+1000); setupSession();
  // how often
  vector<double> run[2]; int noz=0; const int DAYS=4000; for(int d=0;d<2;d++)for(long long k=0;k<240LL*DAYS;k++){auto&p=planOf(d,k);if(!p.runs())continue;noz+=p.type==0&&!d;if(isDY(d,k,p)){run[d].push_back(dep(d,k));}}
  if(run[0].size()&&run[1].size()){double lo=1e12,hi=0,rl=1e12,rh=0;for(size_t i=1;i<run[0].size();i++){double g=run[0][i]-run[0][i-1];lo=min(lo,g);hi=max(hi,g);} size_t j=0;for(double o:run[0]){while(j<run[1].size()&&run[1][j]<o)j++;if(j<run[1].size()){rl=min(rl,run[1][j]-o);rh=max(rh,run[1][j]-o);}}
    fprintf(stderr,"%d Tage: hin %zu, zurueck %zu, Nozomi je Tag %.0f; Abstand der Fahrten %.1f bis %.1f Tage, Rueckfahrt nach %.1f bis %.1f h\n",DAYS,run[0].size(),run[1].size(),noz/(double)DAYS,lo/86400,hi/86400,rl/3600,rh/3600);} else fprintf(stderr,"keine Fahrten\n");
  // running through: no stop, no jump, and never too close to the other trains in every slot of a Nozomi
  for(int d=0;d<2;d++){ auto&q=trk[d]; auto&y=dyPlan[d]; const Plan*no=0; for(auto&p:plans[d])if(p.type==0&&p.runs())no=&p; double vm=0,am=0,jump=0,slow=1e9,ls=0,lv=0; for(double x=0;x<y.total();x+=1){double z=y.sAt(x),v=x>0?z-ls:0;if(x>1){am=max(am,fabs(v-lv));vm=max(vm,v);} if(x>240&&x<y.total()-240)slow=min(slow,v);ls=z;lv=v;}
    fprintf(stderr,"dir %d: Doctor Yellow %.1f min, Nozomi %.1f min, hoechstens %.0f km/h, nie unter %.0f km/h unterwegs, groesste Aenderung %.2f m/s2, Halte dazwischen %d\n",d,y.total()/60,no->total()/60,vm*3.6,slow*3.6,am,(int)y.c.size()-2);
    double H=cfg["takt_minuten"]*60,g0=1e12,g1=1e12; string w; for(int k=0;k<SLOTS;k++){auto&p=plans[d][k];if(!p.runs()||p.type)continue; for(int o=-40;o<=40;o++)if(o){auto&u=planOf(d,k+o);if(!u.runs())continue; for(double x=0;x<y.total();x+=5){double t2=x-o*H;if(t2<0||t2>u.total())continue;double b=u.sAt(t2);bool side=u.side(b)>2.3||u.side(b-375)>2.3; if(side)continue; for(int e=0;e<2;e++){double a=(e?y:p).sAt(x),L=e?175:400,g=a>b?a-L-b:b-400-a;double&m=e?g1:g0;if(g<m){m=g;if(e){char z[90];snprintf(z,90,"Slot %d, %s, km %.1f",k,TYPE_NAME[u.type],a/1000);w=z;}}}}}}
    fprintf(stderr,"        kleinster Abstand auf dem Hauptgleis: Nozomi %.0f m, Doctor Yellow %.0f m (%s)\n",g0,g1,w.c_str()); }
  int bad=0,seen[2]={0,0},gmax=0; double maxgap=0; auto&q0_=trk[0];
  for(int d=0;d<2;d++){ // camera at Nagoya
    int st=-1; for(size_t i=0;i<trk[d].st.size();i++)if(!strcmp(trk[d].st[i].name,"Nagoya"))st=i; double s=trk[d].st[st].node*(double)trk[d].step-90; CA=trk[d].lat(s);CO=trk[d].lon(s); (void)q0_;
    for(int f=0;f<60*60*(N<1?40:12);f++){ NOW+=1/30.; while(!asg.empty()){SC_ASSIGNED a={};a.id=ID_ASSIGNED;a.req=asg.front().first;a.obj=asg.front().second;asg.pop_front();onMessage(&a);} if(excq){excq=0;SC_EXC e={};e.id=ID_EXC;e.exc=22;onMessage(&e);}
      user[0]=cam[0]=CA;user[1]=cam[1]=CO;camAt=wall();haveUser=true;tick();
      for(auto*t:trains)if(t->dy&&t->got==t->n){ if(t->n!=7)bad++; seen[t->dir]|=1; bool stand=false; double dw; if(stopTime(t,dw)>5&&dw-stopTime(t,dw)>5&&t->pl->stay[0]>=0)stand=true; if(stand)seen[t->dir]|=2; if(t->dAsk)bad++;
        for(int i=0;i<7;i++){ auto&o=ob[t->car[i].obj]; string w=dyPart(t->dir,i); if(o.t!=w)bad++; double hd=o.p[5]; Pose p=pose(trk[t->dir],t->s-i*25,false,t->pl); double x=fabs(remainder(hd-p.hdg,360)); bool r=x>90; bool want=t->dir==0?i==6:i>0; if(r!=want)bad++; if(i){auto&a=ob[t->car[i-1].obj]; double g=dist(a.p[0],a.p[1],o.p[0],o.p[1]); maxgap=max(maxgap,fabs(g-25));} }
        // gates at this station stay shut unless another train stands there
        if(stand)for(auto&g:gates)if(g.tr==t->dir&&g.st==st){bool other=false;for(auto*u:trains)if(u!=t&&u->dir==t->dir){double z;if(stopTime(u,z)>-5)other=true;} if(!other&&gateOpen(g)>0)gmax++;} } } }
  size_t alive=0; for(auto*t:trains)alive+=t->n; map<string,int> cnt; for(auto&k:created)if(k.first[0]=='D')cnt[k.first]=k.second; for(auto&k:cnt)fprintf(stderr,"  %s x%d\n",k.first.c_str(),k.second);
  fprintf(stderr,"gesehen dir0 %d dir1 %d (1 = durchgefahren, 3 = hat gehalten), Fehler %d, Abstand der Wagen weicht hoechstens %.3f m ab, Bahnsteigtueren faelschlich offen %d, Objekte %zu, dyOff %d, Zuege %zu\n",seen[0],seen[1],bad,maxgap,gmax,ob.size(),dyOff,trains.size()); }
