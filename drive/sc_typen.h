// SimConnect messages and constants used by the driving program and the module
#pragma once
#pragma pack(push,1)
struct SC_INITPOS{double lat,lon,altFt,pitch,bank,hdg;DWORD onGround,airspeed;};
struct SC_RECV{DWORD size,version,id;};
struct SC_ASSIGNED:SC_RECV{DWORD req,obj;};
struct SC_EVENT:SC_RECV{DWORD group,event,data;};
struct SC_EXC:SC_RECV{DWORD exc,sendId,index;};
struct SC_DATA:SC_RECV{DWORD req,obj,def,flags,entry,outof,count;double d[1];};
struct SC_CAMERA:SC_RECV{double x,y,z;int ref;DWORD refObj;double tx,ty,tz;float pitch,hdg,bank;int rref;DWORD rrefObj;double fov;};
#pragma pack(pop)
enum{ID_EXC=1,ID_OPEN=2,ID_QUIT=3,ID_EVENT=4,ID_DATA=8,ID_ASSIGNED=12,ID_CAMERA=40,EXC_CAMERA=46};
enum{PERIOD_NEVER=0,PERIOD_VISUAL=2,PERIOD_SIM=3,PERIOD_SECOND=4}; const DWORD SC_USER=0,SC_UNUSED=0xffffffff;
