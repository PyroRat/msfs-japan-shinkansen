// Link to the small Windows tool "Shinkansen Fototool": stop all trains, let them run on, place extra trains.
// Both sides exchange two small text files in the work folder of the package, so the module needs no further calls of the simulator.
//   n700s_tool.txt   written by the tool:   "N7T1 <beat>", then the last commands "<number> <command> <a> <b> <c>", last line "ende"
//   n700s_status.txt written by the module: "key=value" lines, last line "ende", once per second while the tool is open
// Commands: halt | weiter | zug <type 0 Nozomi 1 Hikari 2 Kodama 3 Doctor Yellow> <dir 0 Hakata 1 Tokyo> <place 0 at the camera 1 passes in 20 s 2 at the platform> | weg (extra trains) | plan <0|1> (timetable trains)
static const int MAXEXTRA=6; static const double TRAINLEN=400;
static long long toolLast=0,toolBeat=-1; static double toolSeen=-99,toolRead=-99,toolSent=-99; static bool toolReady=false; static string toolMsg="bereit";
static double carsLen(const Train*t){ return t->n*CARLEN; }
// do two trains on the same track touch each other or come closer than gap? A train on a side track lets others pass.
static bool touching(const Plan&a,double sa,double la,const Plan&b,double sb,double lb,double gap){ if(sa-la-gap>sb||sb-lb-gap>sa)return false; auto in=[](const Plan&p,double s,double l){return p.side(s)>2.3&&p.side(s-l)>2.3;}; return in(a,sa-CARLEN/2,la-CARLEN)==in(b,sb-CARLEN/2,lb-CARLEN); }
static int extras(){ int n=0; for(auto*t:trains)n+=t->alive&&t->extra; return n; }
static void dropExtras(){ for(auto*t:trains)if(t->alive&&t->extra)kill(t); }
static const char* ON[2]={"Richtung Hakata","Richtung Tokio"};
static void addExtra(int type,int dir,int place){ char m[200];
    if(type<0||type>3||dir<0||dir>=(int)trk.size()||place<0||place>2)return; if(!haveUser){toolMsg="Erst einen Flug laden, dann Züge setzen";return;}
    if(wall()<blockUntil){toolMsg="Der Simulator findet die Zugmodelle nicht";return;} if(type==3&&dyOff){toolMsg="Der Doctor Yellow fehlt im Zugpaket";return;} if(extras()>=MAXEXTRA){snprintf(m,sizeof m,"Höchstens %d gesetzte Züge, bitte erst welche entfernen",MAXEXTRA);toolMsg=m;return;}
    auto&q=trk[dir]; double d,s=nearest(q,user[0],user[1],d); int st=-1; if(place==2){ double b=1e12; for(int i=0;i<(int)q.st.size();i++){double x=fabs(q.st[i].node*(double)q.step-187.5-s);if(x<b){b=x;st=i;}} }
    if(d>cfg["radius_km"]*1000){snprintf(m,sizeof m,"Die Kamera ist %.0f km von der Strecke entfernt",d/1000);toolMsg=m;return;}
    const Plan*pl=0; bool any=false; if(type==3)pl=dyPlan[dir].runs()?&dyPlan[dir]:0; else for(auto&p:plans[dir])if(p.runs()&&(type==0?p.type==0:type==2?p.type==4:p.type>=1&&p.type<=3)){ any=true; if(!pl&&(st<0||p.stay[st]>=0))pl=&p; }
    if(place==2&&(type==3||(!pl&&any))){snprintf(m,sizeof m,"%s hält in %s nicht",type==3?"Der Doctor Yellow":type==1?"Der Hikari":"Der Nozomi",q.st[st].name);toolMsg=m;return;} if(!pl){toolMsg="Dieser Zug fährt hier nicht";return;}
    double len=type==3?NDY*CARLEN:TRAINLEN,tau; if(st>=0&&dist(user[0],user[1],q.lat(q.st[st].node*(double)q.step-187.5),q.lon(q.st[st].node*(double)q.step-187.5))>cfg["radius_km"]*1000){snprintf(m,sizeof m,"Der nächste Bahnhof (%s) ist zu weit weg",q.st[st].name);toolMsg=m;return;}
    if(st>=0)tau=pl->tau[st]+min(12.,pl->stay[st]*.4);                                            // doors are open by then
    else { double h=min(max(s+len/2,(q.first+1)*(double)q.step),(q.last-1)*(double)q.step); tau=pl->tauAt(h); if(place==1)tau=max(pl->c[0].dep+1,pl->tauAt(max(h-len/2,(q.first+1)*(double)q.step))-20); }
    double at=pl->sAt(tau); for(auto*t:trains)if(t->alive&&t->dir==dir&&touching(*pl,at,len,*t->pl,t->s,carsLen(t),20)){ if(!t->extra)banned.insert({t->dir,t->k}); kill(t); }      // the new train takes the place of one that stands there
    static long long no=0; auto*t=new Train; t->dir=dir;t->k=-1000000000LL-++no;t->pl=pl;t->extra=true;t->own=clockNow-tau;t->dy=type==3;t->n=t->dy?NDY:NCAR;t->s=at;trains.push_back(t);
    snprintf(m,sizeof m,"%s %s gesetzt%s%s%s",TYPE_NAME[pl->type],ON[dir],st>=0?" in ":"",st>=0?q.st[st].name:"",place==1&&held?", er wartet bis zum Weiterfahren":q.tun[min(q.n-1,max(0,(int)((at-len/2)/q.step)))]?", steht aber im Tunnel":""); toolMsg=m; }
static void manageExtras(){ double R=cfg["radius_km"]*1200; vector<Train*> e; for(auto*t:trains)if(t->alive&&t->extra){ auto&q=trk[t->dir]; t->s=t->pl->sAt(clockNow-startOf(t)); double m=1e12; for(double o:{0.,-200.,-375.})m=min(m,dist(user[0],user[1],q.lat(t->s+o),q.lon(t->s+o)));
        if(m>R||clockNow-startOf(t)>t->pl->total()+cfg["halt_sekunden"]){kill(t);note("Gesetzter Zug %s entfernt\n",ON[t->dir]);continue;}
        for(auto*o:e)if(o->alive&&o->dir==t->dir&&touching(*o->pl,o->s,carsLen(o),*t->pl,t->s,carsLen(t),20)){kill(o);note("Gesetzter Zug eingeholt und entfernt\n");} e.push_back(t); } }
// a timetable train that would run into an extra train stays away for good
static bool blocked(int dir,long long k,const Plan&pl,double s){ if(banned.count({dir,k}))return true; for(auto*t:trains)if(t->alive&&t->extra&&t->dir==dir&&touching(pl,s,pl.type==DYTYPE?NDY*CARLEN:TRAINLEN,*t->pl,t->s,carsLen(t),200)){ if(banned.size()>200)banned.erase(banned.begin()); banned.insert({dir,k}); return true; } return false; }
static void command(const char*c,int a,int b,int d){ note("Fototool: %s %d %d %d\n",c,a,b,d);
    if(!strcmp(c,"halt")){held=true;toolMsg="Alle Züge stehen";} else if(!strcmp(c,"weiter")){held=false;toolMsg="Die Züge fahren weiter";} else if(!strcmp(c,"zug"))addExtra(a,b,d);
    else if(!strcmp(c,"weg")){dropExtras();toolMsg="Gesetzte Züge entfernt";} else if(!strcmp(c,"plan")){planOff=!a;toolMsg=a?"Fahrplanzüge sind an":"Fahrplanzüge sind ausgeblendet";} }
static void readTool(const string&t){ istringstream f(t); string l; if(!getline(f,l)||l.compare(0,5,"N7T1 "))return; long long beat=atoll(l.c_str()+5); struct C{long long n;char c[16];int a,b,d;}; vector<C> v; bool whole=false;
    while(getline(f,l)){ if(l.compare(0,4,"ende")==0){whole=true;break;} C x={}; if(sscanf(l.c_str(),"%lld %15s %d %d %d",&x.n,x.c,&x.a,&x.b,&x.d)>=2)v.push_back(x); } if(!whole)return;       // the tool is just writing
    if(!toolReady){toolReady=true;toolBeat=beat;for(auto&x:v)toolLast=max(toolLast,x.n);return;}                                  // left over from the last flight
    if(beat!=toolBeat){toolBeat=beat;toolSeen=wall();} for(auto&x:v)if(x.n>toolLast){toolLast=x.n;command(x.c,x.a,x.b,x.d);toolSent=-99;} }
static void toolFrame(){ double w=wall(); if(w-toolRead<.25)return; toolRead=w; { auto f=openData("n700s_tool.txt"); string t((istreambuf_iterator<char>(f)),istreambuf_iterator<char>()); static int empty=0; if(t.empty()&&!toolReady&&++empty>4)toolReady=true; readTool(t); }
    if(w-toolSeen>8||w-toolSent<1)return; toolSent=w; if(FILE*f=fopen("\\work\\n700s_status.txt","w")){ int all=0,ready=0; for(auto*t:trains)if(t->alive){all++;ready+=t->got==t->n;}
        static long long beat=0; fprintf(f,"N7S1 %lld\nfertig=%lld\nhalt=%d\nplan=%d\nzuege=%d\naufgebaut=%d\ngesetzt=%d\nflug=%d\npause=%d\nmeldung=%s\nende\n",++beat,toolLast,(int)held,(int)!planOff,all,ready,extras(),(int)haveUser,(int)paused,toolMsg.c_str()); fclose(f); } }
