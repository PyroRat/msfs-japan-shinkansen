// Data for the EFB app: positions of all trains and the next trains at a chosen station, once per second while the app is open.
#include <MSFS/MSFS_CommBus.h>
#include <stdarg.h>
#include <algorithm>
static double efbSeen=-99,efbSent=-99; static int efbStation=-1;
static void app(string&o,const char*f,...){ char b[512]; va_list a; va_start(a,f); vsnprintf(b,sizeof b,f,a); va_end(a); o+=b; }
static int stationNo(const char*n){ auto&s=trk[0].st; for(size_t i=0;i<s.size();i++)if(!strcmp(s[i].name,n))return (int)i; return -1; }        // numbers follow the order Tokyo -> Hakata
static void onEfb(const char*b,unsigned int n,void*){ efbSeen=wall(); char t[16]={}; if(b)memcpy(t,b,min(n,15u)); int s=atoi(t); if(s!=efbStation){efbStation=s;efbSent=-99;} }        // the open app calls every two seconds, text = station number or -1
static void boardJson(string&o){ o+=",\"b\":["; if(efbStation>=0&&efbStation<(int)trk[0].st.size()){ struct Row{double a,d;int dir,type,to,pass,end;}; vector<Row> r; double H=cfg["takt_minuten"]*60; const char*name=trk[0].st[efbStation].name;
        for(int d=0;d<(int)trk.size();d++){ auto&q=trk[d]; int i=-1; for(size_t j=0;j<q.st.size();j++)if(!strcmp(q.st[j].name,name))i=(int)j; if(i<0)continue; vector<Row> v; bool passed=false; long long k0=(long long)floor((clockNow-longest)/H)-2,k1=(long long)floor(clockNow/H)+20;
            for(long long k=k0;k<=k1;k++){ auto&p=planFor(d,k); if(!p.runs())continue; double a=dep(d,k)+p.tau[i]-clockNow,s=p.stay[i],e=a+max(0.,s); if(e<0)continue; v.push_back({a,e,d,p.type,stationNo(q.st[p.c.back().st].name),s<0,p.c.back().st==i}); }
            sort(v.begin(),v.end(),[](const Row&x,const Row&y){return x.d<y.d;}); int n=0; for(auto&x:v){ if(x.pass){if(x.type==DYTYPE)r.push_back(x);else if(!passed){passed=true;r.push_back(x);}continue;} if(n++<6)r.push_back(x); } }
        for(size_t i=0;i<r.size();i++)app(o,"%s[%d,%d,%d,%.0f,%.0f,%d,%d]",i?",":"",r[i].dir,r[i].type,r[i].to,r[i].a,r[i].d,r[i].pass,r[i].end); }
    o+="]"; }
static void efbFrame(){ double w=wall(); if(w-efbSeen>6||w-efbSent<1)return; efbSent=w; double H=cfg["takt_minuten"]*60; string o; o.reserve(9000); app(o,"{\"s\":%d,\"cam\":[%.5f,%.5f],\"r\":%.0f,\"t\":[",efbStation,user[0],user[1],cfg["radius_km"]*1000); bool first=true;
    auto add=[&](int d,const Plan&pl,long long k,double tau){ auto&q=trk[d];
        double s=pl.sAt(tau),v=held?0:fabs(pl.vAt(tau))*3.6; Pose p=pose(q,max(0.0,s-187.5),false,&pl); int nx=-1,at=-1; double eta=0;
        for(auto&c:pl.c){ auto&x=q.st[c.st]; double sx=x.node*(double)q.step; if(fabs(s-sx)<5&&v<1)at=stationNo(x.name); else if(sx>s+5){nx=stationNo(x.name);eta=c.arr-tau;break;} }
        int got=0,all=NCAR; for(auto*t:trains)if(t->alive&&t->dir==d&&t->k==k&&(all=t->n))for(auto&c:t->car)got+=c.obj!=0;
        app(o,"%s[%d,%d,%lld,%.5f,%.5f,%.0f,%.0f,%d,%d,%d,%d,%.0f,%d]",first?"":",",d,pl.type,llabs(k%100000),p.lat,p.lon,p.hdg,v,got==all,(int)q.tun[min(q.n-1,(int)(s/q.step))],at,nx,eta,stationNo(q.st[pl.c.back().st].name)); first=false; };
    if(!planOff)for(int d=0;d<(int)trk.size();d++){ auto&q=trk[d]; for(long long k=(long long)floor((clockNow-(d?H/2:0))/H)+1;;k--){ double tau=clockNow-dep(d,k); if(tau>longest)break; auto&pl=planFor(d,k); if(!pl.runs()||tau<pl.c[0].dep||tau>pl.total())continue; if(!banned.count({d,k}))add(d,pl,k,tau); } }
    for(auto*t:trains)if(t->alive&&t->extra)add(t->dir,*t->pl,t->k,clockNow-startOf(t));
    o+="]"; boardJson(o); o+="}"; fsCommBusCall("N700S_EFB_STATE",o.c_str(),(unsigned)o.size()+1,FsCommBusBroadcast_JS); }
