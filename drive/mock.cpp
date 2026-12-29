// test double for SimConnect.dll: 60 fps frames, user near the line, logs every pose
#include "sc.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <deque>
#include <vector>
#include <map>
#include <string>
using namespace std; 
struct Msg{vector<char> b;}; static deque<Msg> Q; static Msg cur; static FILE*lg; static DWORD no=100; static LARGE_INTEGER f0,q0; static double nextF=0; static int nf=0; struct O{string t;double d[6];}; static map<DWORD,O> ob; static map<DWORD,DWORD> prq; static int exc;
static vector<int> la,lo;static vector<float> g; static double ulat,ulon; static int rem=0;
static double T(){LARGE_INTEGER q;QueryPerformanceCounter(&q);return double(q.QuadPart-q0.QuadPart)/f0.QuadPart;}
template<class S> static void push(S&s,size_t n){s.size=(DWORD)n;Msg m;m.b.assign((char*)&s,(char*)&s+n);Q.push_back(m);}
static void data(DWORD req,DWORD obj,double a,double b,double c){char buf[64]={0};auto*d=(SC_DATA*)buf;d->id=ID_DATA;d->req=req;d->obj=obj;d->d[0]=a;d->d[1]=b;d->d[2]=c;d->size=64;Msg m;m.b.assign(buf,buf+64);Q.push_back(m);}
#define X extern "C" __declspec(dllexport) HRESULT __stdcall
X SimConnect_Open(HANDLE*h,LPCSTR,HWND,DWORD,HANDLE,DWORD){static int once=0;if(once++)exit(0);*h=(HANDLE)1;QueryPerformanceFrequency(&f0);QueryPerformanceCounter(&q0);lg=fopen("mock.log","w");ulat=atof(getenv("U_LAT"));ulon=atof(getenv("U_LON"));exc=getenv("U_FAIL")?1:0;
  SC_EVENT o={};o.id=ID_OPEN;push(o,sizeof o);return S_OK;}
X SimConnect_Close(HANDLE){fclose(lg);return S_OK;}
X SimConnect_AddToDataDefinition(HANDLE,DWORD,const char*,const char*,DWORD,float,DWORD){return S_OK;}
X SimConnect_RequestDataOnSimObject(HANDLE,DWORD r,DWORD,DWORD o,DWORD per,DWORD,DWORD,DWORD,DWORD){if(per==1&&r>=300){auto&O_=ob[o];data(r,o,o?O_.d[0]:ulat,o?O_.d[1]:ulon,7);return S_OK;}if(o)prq[o]=r;return S_OK;}
X SimConnect_SetDataOnSimObject(HANDLE,DWORD,DWORD o,DWORD,DWORD,DWORD n,void*p){if(n==24){double*v=(double*)p;if(o)memcpy(ob[o].d,p,24);else{ulat=v[0];ulon=v[1];}return S_OK;}if(n!=48)abort();if(!ob.count(o)){fprintf(lg,"BAD %lu\n",o);return S_OK;}memcpy(ob[o].d,p,48);if(!prq.count(o))fprintf(lg,"P %.6f %d %lu %s %.9f %.9f %.4f %.4f %.4f\n",T(),nf,o,ob[o].t.c_str()+6,ob[o].d[0],ob[o].d[1],ob[o].d[2],ob[o].d[3],ob[o].d[5]);return S_OK;}
X SimConnect_AICreateSimulatedObject_EX1(HANDLE,const char*t,const char*,SC_INITPOS i,DWORD r){if(exc){SC_EXC e={};e.id=ID_EXC;e.exc=22;push(e,sizeof e);return S_OK;}DWORD o=++no;ob[o]={t,{i.lat,i.lon,i.altFt*.3048,i.pitch,i.bank,i.hdg}};fprintf(lg,"C %.3f %lu %s\n",T(),o,t);SC_ASSIGNED a={};a.id=ID_ASSIGNED;a.req=r;a.obj=o;push(a,sizeof a);return S_OK;}
X SimConnect_AIRemoveObject(HANDLE,DWORD o,DWORD){fprintf(lg,"R %.3f %lu %d\n",T(),o,(int)ob.erase(o));prq.erase(o);return S_OK;}
X SimConnect_AIReleaseControl(HANDLE,DWORD,DWORD){return S_OK;}
X SimConnect_MapClientEventToSimEvent(HANDLE,DWORD,const char*){return S_OK;}
X SimConnect_TransmitClientEvent(HANDLE,DWORD,DWORD,DWORD,DWORD,DWORD){return S_OK;}
X SimConnect_SubscribeToSystemEvent(HANDLE,DWORD,const char*){return S_OK;}
// U_UHR: seconds by which the clock of the pretended module differs from the computer clock; it is sent once a second like the module does
static DWORD uhrReq=0; static double nextU=0; static double stamp(){FILETIME t;GetSystemTimeAsFileTime(&t);return fmod(((unsigned long long)t.dwHighDateTime<<32|t.dwLowDateTime)/1e7-11644473600.,86400.*7)+86400.*7;}
X SimConnect_MapClientDataNameToID(HANDLE,const char*n,DWORD){fprintf(lg,"K %s\n",n);return S_OK;}
X SimConnect_AddToClientDataDefinition(HANDLE,DWORD,DWORD,DWORD,float,DWORD){return S_OK;}
X SimConnect_RequestClientData(HANDLE,DWORD,DWORD r,DWORD,DWORD,DWORD,DWORD,DWORD,DWORD){uhrReq=r;return S_OK;}
X SimConnect_GetNextDispatch(HANDLE,SC_RECV**r,DWORD*n){ if(Q.empty()&&T()>=nextF){nextF=max(nextF+1/60.,T()-.05);nf++;if(uhrReq&&getenv("U_UHR")&&T()>=nextU){nextU=T()+1;data(uhrReq,0,stamp()+atof(getenv("U_UHR")),6,60);((SC_DATA*)Q.back().b.data())->id=16;}data(10,0,ulat,ulon,100);if(nf%2==0)for(auto&p:prq)if(ob.count(p.first)){auto&o=ob[p.first];data(p.second,p.first,o.d[0],o.d[1],0.0);} double D=atof(getenv("U_DUR"));if(T()>D&&!rem){rem=1;SC_EVENT q={};q.id=ID_QUIT;push(q,sizeof q);} if(T()>D+.5)ExitProcess(0);} if(Q.empty())return E_FAIL; cur=Q.front();Q.pop_front();*r=(SC_RECV*)cur.b.data();*n=(DWORD)cur.b.size();return S_OK;}
X SimConnect_CameraGet(HANDLE,DWORD ref){ if(getenv("C_FAIL")){SC_EXC e={};e.id=ID_EXC;e.exc=46;push(e,sizeof e);return S_OK;} static int n=0; n++; const char*u=getenv("C_LAT"); double k=getenv("C_RAD")?3.14159265358979/180:1; bool away=getenv("C_AWAY")&&T()>atof(getenv("C_AWAY")); SC_CAMERA c={};c.id=ID_CAMERA;c.ref=ref;c.x=(away?35.142:u?atof(u):ulat)*k;c.y=(away?138.663:u?atof(getenv("C_LON")):ulon)*k;c.z=getenv("C_ALT")?atof(getenv("C_ALT")):50;c.hdg=getenv("C_HDG")?atof(getenv("C_HDG")):90;push(c,sizeof c);return S_OK;}
