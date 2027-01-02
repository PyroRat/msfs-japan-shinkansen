// Link to the small Windows tool "Shinkansen Fototool": stop all trains, let them run on, place extra trains.
// Both sides exchange two small text files in the work folder of the package, so the module needs no further calls of the simulator.
//   n700s_tool.txt   written by the tool:   "N7T1 <beat>", then the last commands "<number> <command> <a> <b> <c>", last line "ende"
//   n700s_status.txt written by the module: "key=value" lines, last line "ende", once per second while the tool is open
// Commands: halt | weiter | zug <type, see TOOLTYPE> <dir 0 Hakata 1 Tokyo 2 Omiya 3 Tokyo from Omiya> <place 0 at the camera 1 passes in 20 s 2 at the platform> | weg (extra trains) | plan <0|1> (timetable trains)
static const int MAXEXTRA=6;
static const int TOOLTYPE[11]={NOZOMI,HIKARI,KODAMA,DYTYPE,HAYABUSA,HAYABUSA,YAMABIKO,NASUNO,MIZUHO,SAKURA,TSUBAME};      // numbers of the tool: 4 Hayabusa with E5, 5 with H5
static long long toolLast=0,toolBeat=-1; static double toolSeen=-99,toolRead=-99,toolSent=-99; static bool toolReady=false; static string toolMsg="bereit";
static double carsLen(const Train*t){ return t->n*CARLEN; } static double planLen(const Plan&p){ return (p.type==DYTYPE?NDY:tohoku(p.dir)?NE5:NCAR)*CARLEN; }
// do two trains on the same track touch each other or come closer than gap? A train on a side track lets others pass.
static bool touching(const Plan&a,double sa,double la,const Plan&b,double sb,double lb,double gap){ if(sa-la-gap>sb||sb-lb-gap>sa)return false; double s0=max(sa-la,sb-lb),s1=min(sa,sb); if(s0>s1)swap(s0,s1); return fabs(a.lane(s0)-b.lane(s0))<2.3||fabs(a.lane(s1)-b.lane(s1))<2.3; }
// trains of both directions use the same platforms: is the one at, or within 500 m of, a platform where the other one is too?
static bool samePlatform(const Plan&a,double sa,const Plan&b,double sb){ if(a.dir==b.dir||tohoku(a.dir)!=tohoku(b.dir))return false; for(auto&x:a.c)if(fabs(a.stopS(x)-sa)<500)for(auto&y:b.c)if(x.tk==y.tk&&fabs(b.stopS(y)-sb)<500&&!strcmp(a.q->st[x.st].name,b.q->st[y.st].name))return true; return false; }
static bool inTheWay(const Plan&a,double sa,double la,const Plan&b,double sb,double lb,double gap){ return a.dir==b.dir?touching(a,sa,la,b,sb,lb,gap):samePlatform(a,sa,b,sb); }
static int extras(){ int n=0; for(auto*t:trains)n+=t->alive&&t->extra; return n; }
static void dropExtras(){ for(auto*t:trains)if(t->alive&&t->extra)kill(t); }
static const char* ON[4]={"Richtung Hakata","Richtung Tokio","Richtung Omiya","Richtung Tokio"};
// Extra trains keep to no timetable, so others meet them in the points and at shared platforms. Car by car, now and during the next seconds: a timetable train gives way to an extra one, an earlier extra train to a later one
static vector<Pose> carsAt(const Train*t,double ahead){ const double s=t->pl->sAt(clockNow-startOf(t)+ahead); vector<Pose> v; for(int i=0;i<t->n;i++)v.push_back(pose(trk[t->dir],s-i*CARLEN,false,t->pl)); return v; }
static bool meet(const vector<Pose>&a,const vector<Pose>&b){ const double k=EARTH*RAD,c=cos(a[0].lat*RAD); if(hypot(a[0].lat-b[0].lat,(a[0].lon-b[0].lon)*c)*k>1000)return false; for(auto&x:a){ const double h=x.hdg*RAD; for(auto&y:b){ const double n=(y.lat-x.lat)*k,e=(y.lon-x.lon)*c*k; if(n*n+e*e<484&&fabs(e*cos(h)-n*sin(h))<2.7&&fabs(x.alt-y.alt)<5)return true; } } return false; }
static void makeRoom(){ for(size_t i=trains.size();i-->0;){ auto*t=trains[i]; if(!t->alive||!t->extra)continue; for(double w:{0.,2.,4.,6.}){ if(held&&w>0)break; const auto A=carsAt(t,w); for(size_t j=0;j<trains.size();j++){ auto*o=trains[j]; if(o==t||!o->alive||(o->extra&&j>i)||!meet(A,carsAt(o,w)))continue; if(!o->extra)banned.insert({o->dir,o->k}); kill(o); note("Zug %s macht einem gesetzten Zug Platz\n",ON[o->dir]); } } } }
static void addExtra(int type,int dir,int place){ char m[200];
    if(type<0||type>10||dir<0||dir>=(int)trk.size()||place<0||place>2||tohoku(dir)!=(type>=4&&type<=7))return; const int want=TOOLTYPE[type]; const bool dy=want==DYTYPE; const double len=(dy?NDY:tohoku(dir)?NE5:NCAR)*CARLEN,half=(len-CARLEN)/2; if(!haveUser){toolMsg="Erst einen Flug laden, dann Züge setzen";return;}
    if(wall()<blockUntil){toolMsg="Der Simulator findet die Zugmodelle nicht";return;} if(tohoku(dir)&&e5Off){toolMsg="E5 und H5 fehlen im Zugpaket";return;} if(dy&&dyOff){toolMsg="Der Doctor Yellow fehlt im Zugpaket";return;} if(extras()>=MAXEXTRA){snprintf(m,sizeof m,"Höchstens %d gesetzte Züge, bitte erst welche entfernen",MAXEXTRA);toolMsg=m;return;}
    auto&q=trk[dir]; double d,s=nearest(q,user[0],user[1],d); int st=-1; if(place==2){ double b=1e12; for(int i=0;i<(int)q.st.size();i++){double x=fabs(q.st[i].node*(double)q.step-half-s);if(x<b){b=x;st=i;}} }
    if(d>cfg["radius_km"]*1000){snprintf(m,sizeof m,"Die Kamera ist %.0f km von der Strecke entfernt",d/1000);toolMsg=m;return;}
    // the same train runs on different tracks over the day: take the one that comes closest to the camera. A train that passes by is the first one of the day
    const Plan*pl=0; bool any=false; double best=1e12; for(auto&p:plans[weekend((long long)floor(clockNow/DAY))][dir])if(p.runs()&&p.type==(dy?(int)NOZOMI:want)&&(!dy||wholeLine(p))&&(want!=HAYABUSA||p.h5==(type==5))&&(p.covers(s)||p.covers(s+len))){ any=true; if(st>=0&&p.stay[st]<0&&!dy)continue;
        if(pl&&place==1)break; Pose o=pose(q,st>=0?q.st[st].node*(double)q.step-half:min(max(s,20.),q.len()-20),false,&p); double m=dist(user[0],user[1],o.lat,o.lon); if(m<best-.5){best=m;pl=dy?&asDY(p):&p;} }
    if(place==2&&any&&(dy||!pl)){snprintf(m,sizeof m,"%s hält in %s nicht",(string("Der ")+TYPE_NAME[want]).c_str(),q.st[st].name);toolMsg=m;return;} if(!pl){toolMsg="Dieser Zug fährt hier nicht";return;}
    double tau; if(st>=0&&dist(user[0],user[1],q.lat(q.st[st].node*(double)q.step-half),q.lon(q.st[st].node*(double)q.step-half))>cfg["radius_km"]*1000){snprintf(m,sizeof m,"Der nächste Bahnhof (%s) ist zu weit weg",q.st[st].name);toolMsg=m;return;}
    if(st>=0)tau=pl->tau[st]+min(12.,pl->stay[st]*.4);                                            // doors are open by then
    else { double h=min(max(s+len/2,(q.first+1)*(double)q.step),(q.last-1)*(double)q.step); tau=pl->tauAt(h); if(place==1)tau=max(pl->g[0].x[0]+1,pl->tauAt(max(h-len/2,(q.first+1)*(double)q.step))-20); }
    double at=pl->sAt(tau); for(auto*t:trains)if(t->alive&&inTheWay(*pl,at,len,*t->pl,t->s,carsLen(t),20)){ if(!t->extra)banned.insert({t->dir,t->k}); kill(t); }      // the new train takes the place of one that stands there
    static long long no=0; auto*t=new Train; t->dir=dir;t->k=-1000000000LL-++no;t->pl=pl;t->extra=true;t->own=clockNow-tau;t->dy=dy;t->n=(int)(len/CARLEN);t->s=at;trains.push_back(t); makeRoom();
    snprintf(m,sizeof m,"%s %s gesetzt%s%s%s",TYPE_NAME[pl->type],ON[dir],st>=0?" in ":"",st>=0?q.st[st].name:"",place==1&&held?", er wartet bis zum Weiterfahren":q.tun[min(q.n-1,max(0,(int)((at-len/2)/q.step)))]?", steht aber im Tunnel":""); toolMsg=m; }
static void manageExtras(){ double R=cfg["radius_km"]*1200; vector<Train*> e; for(auto*t:trains)if(t->alive&&t->extra){ auto&q=trk[t->dir]; t->s=t->pl->sAt(clockNow-startOf(t)); double m=1e12; for(double o:{0.,-.5*(carsLen(t)-CARLEN),CARLEN-carsLen(t)})m=min(m,dist(user[0],user[1],q.lat(t->s+o),q.lon(t->s+o)));
        if(m>R||clockNow-startOf(t)>t->pl->total()){kill(t);note("Gesetzter Zug %s entfernt\n",ON[t->dir]);continue;}
        for(auto*o:e)if(o->alive&&inTheWay(*o->pl,o->s,carsLen(o),*t->pl,t->s,carsLen(t),20)){kill(o);note("Gesetzter Zug eingeholt und entfernt\n");} e.push_back(t); } makeRoom(); }
// a timetable train that would run into an extra train stays away for good
static bool blocked(int dir,long long k,const Plan&pl,double s){ if(banned.count({dir,k}))return true; for(auto*t:trains)if(t->alive&&t->extra&&inTheWay(pl,s,planLen(pl),*t->pl,t->s,carsLen(t),200)){ if(banned.size()>200)banned.erase(banned.begin()); banned.insert({dir,k}); return true; } return false; }
static void command(const char*c,int a,int b,int d){ note("Fototool: %s %d %d %d\n",c,a,b,d);
    if(!strcmp(c,"halt")){held=true;toolMsg="Alle Züge stehen";} else if(!strcmp(c,"weiter")){held=false;toolMsg="Die Züge fahren weiter";} else if(!strcmp(c,"zug"))addExtra(a,b,d);
    else if(!strcmp(c,"weg")){dropExtras();toolMsg="Gesetzte Züge entfernt";} else if(!strcmp(c,"plan")){planOff=!a;toolMsg=a?"Fahrplanzüge sind an":"Fahrplanzüge sind ausgeblendet";} }
static void readTool(const string&t){ istringstream f(t); string l; if(!getline(f,l)||l.compare(0,5,"N7T1 "))return; long long beat=atoll(l.c_str()+5); struct C{long long n;char c[16];int a,b,d;}; vector<C> v; bool whole=false;
    while(getline(f,l)){ if(l.compare(0,4,"ende")==0){whole=true;break;} C x={}; if(sscanf(l.c_str(),"%lld %15s %d %d %d",&x.n,x.c,&x.a,&x.b,&x.d)>=2)v.push_back(x); } if(!whole)return;       // the tool is just writing
    if(!toolReady){toolReady=true;toolBeat=beat;for(auto&x:v)toolLast=max(toolLast,x.n);return;}                                  // left over from the last flight
    if(beat!=toolBeat){toolBeat=beat;toolSeen=wall();} for(auto&x:v)if(x.n>toolLast){toolLast=x.n;command(x.c,x.a,x.b,x.d);toolSent=-99;} }
static void toolFrame(){ double w=wall(); if(w-toolRead<.25)return; toolRead=w; { auto f=openData("n700s_tool.txt"); string t((istreambuf_iterator<char>(f)),istreambuf_iterator<char>()); static int empty=0; if(t.empty()&&!toolReady&&++empty>4)toolReady=true; readTool(t); }
    if(w-toolSeen>8||w-toolSent<1)return; toolSent=w; if(FILE*f=fopen("\\work\\n700s_status.txt","w")){ int all=0,ready=0; for(auto*t:trains)if(t->alive){all++;ready+=t->got==t->n;}
        static long long beat=0; fprintf(f,"N7S1 %lld\nfertig=%lld\nhalt=%d\nplan=%d\nzuege=%d\naufgebaut=%d\ngesetzt=%d\nflug=%d\npause=%d\nstrecken=%d\nmeldung=%s\nende\n",++beat,toolLast,(int)held,(int)!planOff,all,ready,extras(),(int)haveUser,(int)paused,(int)trk.size()/2,toolMsg.c_str()); fclose(f); } }
