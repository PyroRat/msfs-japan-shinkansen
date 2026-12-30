// Live map: http://127.0.0.1:<karte_port>, reachable from this computer only
static CRITICAL_SECTION mapLock; static string mapState="",mapRoute; static double mapAt=-99; static int mapPort=0;
static const char MAP_HTML[]={
#include "karte.inc"
,0};
static void app(string&o,const char*f,...){ char b[512]; va_list a; va_start(a,f); vsnprintf(b,sizeof b,f,a); va_end(a); o+=b; }
static const char* shown(const char*n){ return strcmp(n,"Tokyo")?n:"Tokio"; }
static void buildRoute(){ auto&q=trk[0]; string o="{\"p\":["; for(int i=q.first;i<=q.last;i+=15)app(o,"[%.5f,%.5f],",q.la[i]*1e-7,q.lo[i]*1e-7); app(o,"[%.5f,%.5f]],\"s\":[",q.la[q.last]*1e-7,q.lo[q.last]*1e-7); for(size_t i=0;i<q.st.size();i++)app(o,"%s[\"%s\",%.5f,%.5f]",i?",":"",shown(q.st[i].name),q.la[q.st[i].node]*1e-7,q.lo[q.st[i].node]*1e-7); mapRoute=o+"]}"; }
static void buildState(){                                   // once per second from the sim thread: every train of the timetable, visible or not
    double H=cfg["takt_minuten"]*60; string o="\"trains\":["; bool first=true;
    for(int d=0;d<(int)trk.size();d++){ auto&q=trk[d]; for(long long k=(long long)floor((clockNow-(d?H/2:0))/H)+1;;k--){ auto&pl=planFor(d,k); if(!pl.runs())continue; double tau=clockNow-dep(d,k); if(tau>longest)break; if(tau<pl.c[0].dep||tau>pl.total())continue;
        double s=pl.sAt(tau),v=pl.vAt(tau)*3.6; Pose p=pose(q,max(0.0,s-187.5),false,&pl); int node=(int)(s/q.step); const char*nx="",*at=""; double eta=0;
        for(auto&c:pl.c){ auto&x=q.st[c.st]; double sx=x.node*(double)q.step; if(fabs(s-sx)<5&&v<1)at=x.name; else if(sx>s+5){nx=x.name;eta=c.arr-tau;break;} }
        int got=0; for(auto*t:trains)if(t->alive&&t->dir==d&&t->k==k)for(auto&c:t->car)got+=c.obj!=0;
        app(o,"%s{\"d\":%d,\"t\":\"%s\",\"k\":%lld,\"p\":[%.5f,%.5f],\"h\":%.0f,\"v\":%.0f,\"n\":%d,\"u\":%d,\"st\":\"%s\",\"nx\":\"%s\",\"e\":%.0f",first?"":",",d,TYPE_NAME[pl.type],k,p.lat,p.lon,p.hdg,fabs(v),got,(int)q.tun[min(q.n-1,node)],shown(at),shown(nx),eta); first=false;
        if(tau+120<pl.total()){ Pose f=pose(q,max(0.0,pl.sAt(tau+120)-187.5),false,&pl); app(o,",\"f\":[%.5f,%.5f]",f.lat,f.lon); } o+="}"; } }
    o+="]"; app(o,",\"radius\":%.0f,\"cam\":[%.5f,%.5f]",cfg["radius_km"]*1000,user[0],user[1]);
    EnterCriticalSection(&mapLock); mapState=o; mapAt=wall(); LeaveCriticalSection(&mapLock); }
static string answer(const string&path,const char*&type){ type="application/json"; if(path=="/route.json")return mapRoute; if(path=="/state.json"){ EnterCriticalSection(&mapLock); string b=mapState; double age=wall()-mapAt; LeaveCriticalSection(&mapLock); bool ok=age<4&&!b.empty();
        string m=ok?(camUsed==1?"Live, Züge folgen deiner Kamera":"Live, Züge folgen deinem Flugzeug"):paused?"Simulator ist pausiert, die Züge stehen":b.empty()?"Warte auf den Simulator und einen gestarteten Flug":"Keine neuen Daten vom Simulator"; return "{\"ok\":"+string(ok?"true":"false")+",\"msg\":\""+m+"\","+(b.empty()?"\"trains\":[]":b)+"}"; }
    type="text/html; charset=utf-8"; return path=="/"?string(MAP_HTML):string(); }
static DWORD WINAPI mapThread(void*p){ SOCKET l=(SOCKET)p; for(;;){ SOCKET c=accept(l,0,0); if(c==INVALID_SOCKET){Sleep(50);continue;} DWORD to=1000; setsockopt(c,SOL_SOCKET,SO_RCVTIMEO,(char*)&to,sizeof to); setsockopt(c,SOL_SOCKET,SO_SNDTIMEO,(char*)&to,sizeof to);
        string q; char b[2048]; while(q.size()<16384&&q.find("\r\n\r\n")==string::npos){ int n=recv(c,b,sizeof b,0); if(n<=0)break; q.append(b,n); }
        if(q.compare(0,4,"GET ")==0){ string path=q.substr(4,q.find(' ',4)-4); path=path.substr(0,path.find('?')); const char*ty; string body=answer(path,ty),h; app(h,"HTTP/1.1 %s\r\nContent-Type: %s\r\nContent-Length: %u\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n",body.empty()?"404 Not Found":"200 OK",ty,(unsigned)body.size()); h+=body; for(size_t i=0;i<h.size();){int n=send(c,h.data()+i,(int)(h.size()-i),0);if(n<=0)break;i+=n;} }
        shutdown(c,SD_SEND); closesocket(c); } }
static void startMap(){ InitializeCriticalSection(&mapLock); if(cfg["karte"]<=0)return; buildRoute(); WSADATA w; if(WSAStartup(MAKEWORD(2,2),&w))return;
    for(int i=0;i<10&&!mapPort;i++){ SOCKET l=socket(AF_INET,SOCK_STREAM,0); sockaddr_in a={}; a.sin_family=AF_INET; a.sin_addr.s_addr=htonl(INADDR_LOOPBACK); int port=(int)cfg["karte_port"]+i; a.sin_port=htons((u_short)port); BOOL x=1; setsockopt(l,SOL_SOCKET,SO_EXCLUSIVEADDRUSE,(char*)&x,sizeof x); if(::bind(l,(sockaddr*)&a,sizeof a)==0&&listen(l,16)==0){ mapPort=port; CloseHandle(CreateThread(0,0,mapThread,(void*)l,0,0)); } else closesocket(l); }
    if(!mapPort){printf("Live-Karte konnte nicht gestartet werden\n");return;} printf("Live-Karte: http://127.0.0.1:%d\n",mapPort); if(cfg["karte"]>=1&&cfg["karte_oeffnen"]>0){ char u[64]; snprintf(u,64,"http://127.0.0.1:%d",mapPort); ShellExecuteA(0,"open",u,0,0,SW_SHOWNORMAL); } }
