// clang++ -std=c++17 -O2 -DN700S_WASM -I<stubs> tooltest.cpp <daten.S as native assembler>; native check of the photo tool link: real engine.cpp, stand-in for SimConnect, commands through the same text files the Windows tool writes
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
static int fails=0; static void ok(bool b,const char*w){ fprintf(stderr,"%s %s\n",b?"ok    ":"FEHLER",w); fails+=!b; }
static long long nr=0,beatNo=0; static string lines; static bool beatOn=true;
static void put(){ FILE*f=fopen("\\work\\n700s_tool.txt","w"); fprintf(f,"N7T1 %lld\n%sende\n",beatNo,lines.c_str()); fclose(f); }
static void run(double sec){ static double nb=0; for(int f=0;f<sec*30;f++){ NOW+=1/30.; if(beatOn&&NOW>nb){nb=NOW+2;beatNo++;put();} while(!asg.empty()){SC_ASSIGNED a={};a.id=ID_ASSIGNED;a.req=asg.front().first;a.obj=asg.front().second;asg.pop_front();onMessage(&a);}
    char b[64]={}; auto*d=(SC_DATA*)b; d->id=ID_DATA;d->req=REQ_USER;d->d[0]=CA;d->d[1]=CO;d->d[2]=50; onMessage(d); } }
static void cmd(const char*c){ char b[99]; snprintf(b,99,"%lld %s\n",++nr,c); lines=b; put(); }
static map<DWORD,Ob> snap(){return ob;} static double moved(const map<DWORD,Ob>&a){ double m=0; for(auto&k:a){ if(k.second.t.find("Light")!=string::npos||k.second.t.find("Gate")!=string::npos||k.second.t.find("Leaf")!=string::npos||k.second.t.find("Door")!=string::npos)continue; auto i=ob.find(k.first); if(i!=ob.end())m=max(m,dist(k.second.p[0],k.second.p[1],i->second.p[0],i->second.p[1])); } return m; }
static string msg(){ string t,l; ifstream f("\\work\\n700s_status.txt"); while(getline(f,l))if(!l.compare(0,8,"meldung="))t=l.substr(8); return t; }
static Train* last(){ Train*r=0; for(auto*t:trains)if(t->alive&&t->extra)r=t; return r; }
static void at(const char*n,double off){ for(auto&s:trk[0].st)if(!strcmp(s.name,n)){double x=s.node*(double)trk[0].step-187.5+off;CA=trk[0].lat(x);CO=trk[0].lon(x);} }
int main(){ loadCfg(); if(!loadRoute())return 1; buildPlans(); initGates(); loadStations(); cfg["doctor_yellow"]=0; hs=(HANDLE)1; startClock(1798650000+1000); setupSession();
  nr=5000; lines="5000 halt\n"; at("Nagoya",0); { FILE*f=fopen("\\work\\n700s_tool.txt","w"); fprintf(f,"N7T1 1\n5000 ha"); fclose(f); beatOn=false; run(1); beatOn=true; } run(60); ok(!held,"Befehl aus dem letzten Flug wird nicht wiederholt"); ok(!trains.empty(),"Fahrplanzuege da"); 
  auto a=snap(); run(3); ok(moved(a)>1,"Zuege fahren vor dem Anhalten"); double c0=clockNow; cmd("halt"); run(1); double c1=clockNow; a=snap(); run(120); ok(held&&clockNow==c1&&c1-c0<.5,"Halt wirkt in unter 0,5 s, Uhr steht"); ok(moved(a)<.001,"nach 2 Minuten hat sich nichts bewegt");
  for(int d=0;d<2;d++)for(int ty=0;ty<4;ty++){ char b[50]; snprintf(b,50,"zug %d %d 0",ty,d); cmd(b); run(5); auto*t=last(); char w[200]; snprintf(w,200,"halt, %s",b); bool g=t&&t->got==t->n&&t->dir==d; double m=0; if(g){auto&o=ob[t->car[t->n/2].obj];m=dist(CA,CO,o.p[0],o.p[1]);} ok(g&&m<60,(string(w)+": "+msg()+", Wagenmitte "+to_string((int)m)+" m").c_str()); }
  ok(extras()==2,"je Gleis bleibt nur der zuletzt gesetzte Zug an der Stelle"); 
  cmd("weg"); run(3); ok(extras()==0,"gesetzte Zuege entfernt"); cmd("zug 2 0 2"); run(8); { auto*t=last(); ok(t&&t->open&&fabs(t->leaf-1)<1e-9,("Kodama am Bahnsteig, Tueren offen: "+msg()).c_str()); double o=0; for(auto&g:gates)if(g.tr==0&&!strcmp(trk[0].st[g.st].name,"Nagoya"))o=gateOpen(g); ok(o==1,"Bahnsteigtueren offen"); }
  cmd("zug 3 0 2"); run(1); ok(msg().find("nicht")!=string::npos,msg().c_str());
  cmd("weiter"); run(1); c1=clockNow; run(200); ok(fabs(clockNow-c1-200)<1,"Uhr laeuft weiter"); { auto*t=last(); ok(t&&t->s-trk[0].st[t->pl->c[0].st].node>1000&&!t->open,"gesetzter Zug ist abgefahren, Tueren zu"); }
  cmd("weg"); run(2); cmd("zug 0 1 1"); run(1); { auto*t=last(); double lo=1e9,tm=0; for(int i=0;i<60;i++){run(1);t=last();if(!t)break;auto&q=trk[1];double m=dist(CA,CO,q.lat(t->s),q.lon(t->s));if(m<lo){lo=m;tm=i;}} ok(lo<100&&tm>5&&tm<40,("Vorbeifahrt nach s: "+to_string(tm)+", "+to_string(lo)).c_str()); }
  // open line, passing at speed; an hour with extra trains must not lead to trains inside each other
  cmd("weg"); run(1); at("Toyohashi",20000); run(30); int hit=0,seen=0; for(int r=0;r<40;r++){ char b[50]; snprintf(b,50,"zug %d %d %d",r%4,(r/4)%2,r%2); cmd(b); for(int i=0;i<90;i++){ run(1); for(auto*x:trains)for(auto*y:trains)if(x<y&&x->alive&&y->alive&&x->dir==y->dir){seen++; if(touching(*x->pl,x->s,carsLen(x),*y->pl,y->s,carsLen(y),0))hit++;} } } ok(hit==0,("keine Zuege ineinander, Paare geprueft: "+to_string(seen)+", Treffer "+to_string(hit)).c_str());
  cmd("weg"); run(1); cmd("plan 0"); run(5); ok(trains.empty(),"Fahrplanzuege ausgeblendet"); cmd("plan 1"); run(400); ok(!trains.empty(),"Fahrplanzuege wieder da");
  CA=51;CO=10; run(60); cmd("zug 0 0 0"); run(1); ok(msg().find("entfernt")!=string::npos,msg().c_str());
  beatOn=false; run(12); remove("\\work\\n700s_status.txt"); run(5); FILE*f=fopen("\\work\\n700s_status.txt","r"); ok(!f,"ohne Tool schreibt das Modul nichts"); at("Nagoya",0); run(300); size_t n=0; for(auto*t:trains)for(auto&c:t->car)n+=c.obj!=0; size_t cars=0; for(auto&o:ob)cars+=o.second.t.find("_C")!=string::npos&&o.second.t.find("Leaf")==string::npos&&o.second.t.find("Gate")==string::npos&&o.second.t.find("Door")==string::npos; ok(n==cars,("keine verwaisten Wagen: "+to_string(cars)+" / "+to_string(n)).c_str());
  fprintf(stderr,fails?"%d FEHLER\n":"alles in Ordnung\n",fails); return fails; }
