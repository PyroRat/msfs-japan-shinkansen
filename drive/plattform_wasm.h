// Platform layer for the module that runs inside MSFS 2024 (WebAssembly, no threads, no Windows calls).
#pragma once
#include <MSFS/MSFS.h>
#include <MSFS/MSFS_WindowsTypes.h>
#include <SimConnect.h>
#include <MSFS/MSFS_Camera.h>
#include <ctime>
#include <string>
#include <sstream>
#include <cstdio>
#include <cstdarg>
#include <cmath>
using std::isspace;
#include "sc_typen.h"
#ifndef SUCCEEDED
#define SUCCEEDED(h) ((h)>=0)
#endif
#ifndef FAILED
#define FAILED(h) ((h)<0)
#endif
static double wall(){ static double t0=-1; timespec t; clock_gettime(CLOCK_MONOTONIC,&t); double x=t.tv_sec+t.tv_nsec*1e-9; if(t0<0)t0=x; return x-t0; }
static inline void Sleep(int){}
// data files are part of the module, so there is nothing to find or open at run time
extern "C" { extern const char datei_strecke[],datei_strecke_ende[],datei_bahnhof[],datei_bahnhof_ende[]; }
static std::istringstream openData(const char*n){ std::string s=n; if(s=="n700s_route.bin")return std::istringstream(std::string(datei_strecke,datei_strecke_ende)); if(s=="n700s_bahnhof.txt")return std::istringstream(std::string(datei_bahnhof,datei_bahnhof_ende));
    std::string t; if(FILE*f=fopen(("\\work\\"+s).c_str(),"rb")){ char b[1024]; size_t k; while((k=fread(b,1,sizeof b,f))>0)t.append(b,k); fclose(f); } return std::istringstream(t); }
static FILE*logFile=0;                                      // \work\n700s.log in the storage folder of the package, plus the console of the simulator
static void say(bool win,const char*f,...){ char b[1024]; va_list a; va_start(a,f); vsnprintf(b,sizeof b,f,a); va_end(a); if(win)fprintf(stderr,"[N700S] %s",b); static int lines=0; if(logFile&&lines++<20000){ time_t t=time(0); tm*g=gmtime(&t); if(g)fprintf(logFile,"%02d:%02d:%02d ",g->tm_hour,g->tm_min,g->tm_sec); fputs(b,logFile); fflush(logFile); } }
#define printf(...) say(true,__VA_ARGS__)
#define note(...) say(false,__VA_ARGS__)
static HRESULT AddToDataDefinition(HANDLE h,DWORD d,const char*n,const char*u,DWORD t,float e,DWORD i){return SimConnect_AddToDataDefinition(h,d,n,u,(SIMCONNECT_DATATYPE)t,e,i);}
static HRESULT RequestDataOnSimObject(HANDLE h,DWORD r,DWORD d,DWORD o,DWORD p,DWORD f,DWORD a,DWORD b,DWORD c){return SimConnect_RequestDataOnSimObject(h,r,d,o,(SIMCONNECT_PERIOD)p,f,a,b,c);}
static HRESULT SetDataOnSimObject(HANDLE h,DWORD d,DWORD o,DWORD f,DWORD n,DWORD z,void*p){return SimConnect_SetDataOnSimObject(h,d,o,f,n,z,p);}
static HRESULT createObject(HANDLE h,const char*t,const SC_INITPOS&i,DWORD r){ static_assert(sizeof(SIMCONNECT_DATA_INITPOSITION)==sizeof(SC_INITPOS),"layout"); SIMCONNECT_DATA_INITPOSITION p; memcpy(&p,&i,sizeof p); return SimConnect_AICreateSimulatedObject(h,t,p,r);}
static HRESULT AICreateSimulatedObject(HANDLE h,const char*t,const SC_INITPOS&i,DWORD r){return createObject(h,t,i,r);}
static HRESULT (*AICreateSimulatedObject_EX1)(HANDLE,const char*,const char*,const SC_INITPOS&,DWORD)=0;     // only calls that shipped modules are known to use, an unknown one keeps the module from loading
static HRESULT AIRemoveObject(HANDLE h,DWORD o,DWORD r){return SimConnect_AIRemoveObject(h,o,r);}
static HRESULT MapClientEventToSimEvent(HANDLE h,DWORD e,const char*n){return SimConnect_MapClientEventToSimEvent(h,e,n);}
static HRESULT TransmitClientEvent(HANDLE h,DWORD o,DWORD e,DWORD d,DWORD g,DWORD f){return SimConnect_TransmitClientEvent(h,o,e,d,g,f);}
static HRESULT SubscribeToSystemEvent(HANDLE h,DWORD e,const char*n){return SimConnect_SubscribeToSystemEvent(h,e,n);}
static void openClock(HANDLE h,DWORD id,DWORD def,DWORD n){ SimConnect_MapClientDataNameToID(h,"N700S_CLOCK",id); SimConnect_CreateClientData(h,id,n,SIMCONNECT_CREATE_CLIENT_DATA_FLAG_READ_ONLY); SimConnect_AddToClientDataDefinition(h,def,0,n,0,SC_UNUSED); }      // read by the sound program, see engine.cpp
static void SetClientData(HANDLE h,DWORD id,DWORD def,DWORD n,void*p){ SimConnect_SetClientData(h,id,def,SIMCONNECT_CLIENT_DATA_SET_FLAG_DEFAULT,0,n,p); }
static void gotCamera(const SC_CAMERA*c); static bool inJapan(double a,double o);
static HRESULT CameraGet(HANDLE,DWORD ref){ FsCameraData d={}; if(!fsCameraGet((int)ref,&d))return -1; const double g=57.29577951308232; double v[3]={d.position.x,d.position.y,d.position.z}; int la=0,lo=1; double f=1;    // the order and unit of the three values are not documented, so look for the pair that lies in Japan
    for(double u:{1.,g})for(int a=0;a<3;a++)for(int o=0;o<3;o++)if(a!=o&&inJapan(v[a]*u,v[o]*u)){la=a;lo=o;f=u;goto found;} found:
    static double next=0; if(wall()>=next){next=wall()+60;say(false,"Kamera roh: %.6f %.6f %.6f, Winkel %.3f %.3f %.3f\n",v[0],v[1],v[2],(double)d.pbh.p,(double)d.pbh.b,(double)d.pbh.h);}
    SC_CAMERA c={}; c.x=v[la]*f;c.y=v[lo]*f;c.z=v[3-la-lo];c.ref=2; gotCamera(&c); return 0; }
