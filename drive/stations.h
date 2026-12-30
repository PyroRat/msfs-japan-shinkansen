// Stations and what is heard there, shared by the driving program and the simulator module.
static void play(const string&n,double la,double lo,double al,double vol,double ref,double delay=0);
#ifdef N700S_WASM
static const int SIDE=0;    // every sound is an object of its own there, so one source has to do
#else
static const int SIDE=1;
#endif
struct Part{string st;bool nah;Pose p;DWORD obj=0;bool on=false,ask=false;}; static vector<Part> parts;
struct Halt{string st;int dir,i;double s;}; static vector<Halt> halts;       // i: number of the station on this track, s: stopping place of the train head
static bool loadStations(){ auto f=openData("n700s_bahnhof.txt"); string l; while(getline(f,l)){ char a[32],k[16]; Part p; if(l.empty()||l[0]=='#'||sscanf(l.c_str(),"%31s %15s %lf %lf %lf %lf",a,k,&p.p.lat,&p.p.lon,&p.p.alt,&p.p.hdg)!=6)continue; p.st=a;p.nah=k[0]=='N';p.p.pitch=p.p.bank=0;p.p.alt+=cfg["hoehe_m"];parts.push_back(p); }
    for(int d=0;d<(int)trk.size();d++)for(int i=0;i<(int)trk[d].st.size();i++)halts.push_back({trk[d].st[i].name,d,i,trk[d].st[i].node*(double)trk[d].step}); return !parts.empty(); }
static Pose carPos(const Track&q,double s,const Plan*pl){ Pose p=pose(q,s,false,pl); p.alt+=1.5; return p; }
static void announce(const Track&q,const Halt&h,const Plan*pl,const string&n,double vol){ double best=1e12,bs=h.s; for(double x=5;x<=370;x+=10){double d=dist(user[0],user[1],q.lat(h.s-x),q.lon(h.s-x));if(d<best){best=d;bs=h.s-x;}} for(int k=0;k<1+SIDE;k++){ Pose p=pose(q,min(h.s,max(h.s-375,bs-(k?(bs-h.s>-190?55:-55):0))),false,pl); double a=(p.hdg-90)*RAD; p.lat+=6*cos(a)/EARTH/RAD;p.lon+=6*sin(a)/EARTH/RAD/cos(p.lat*RAD); play(n,p.lat,p.lon,p.alt+4.5,vol*(k?.5:1),22,k*.13); } }
static void timeline(){ static double prev=-1; double now=clockNow,was=prev,H=cfg["takt_minuten"]*60; prev=now; if(was<0||now<was||now-was>2)return; double pv=cfg["ton_durchsagen"]/100,tv=cfg["ton_zug"]/100;
    for(auto&h:halts){ auto&q=trk[h.dir]; if(dist(user[0],user[1],q.lat(h.s-187),q.lon(h.s-187))>900)continue;
        for(long long k=(long long)floor((now-(h.dir?H/2:0)+200)/H)+2;now-dep(h.dir,k)<longest+400;k--){ auto*pl=&planFor(h.dir,k); if(!pl->runs())continue; double D=pl->stay[h.i]; bool stop=D>=0,first=h.i==0,last=h.i+1==(int)q.st.size(); double tau=stop?pl->tau[h.i]:pl->tauAt(h.s-375),x=now-dep(h.dir,k)-tau,y=was-dep(h.dir,k)-tau; if(x<-40||x>(stop?D:0)+60)continue; auto at=[&](double e){return y<e&&x>=e;};
            if(!stop){ if(at(-26))announce(q,h,pl,"ansage_durchfahrt",.8*pv); continue; }
            string nm; for(char c:h.st)if(c!='-')nm+=(char)tolower(c); if(at(first?-13:-32))announce(q,h,pl,"ansage_einfahrt",.8*pv); if(at(4.5))announce(q,h,pl,"ansage_"+nm,.8*pv);
            if(!last){ if(at(max(13.,D-27)))announce(q,h,pl,h.dir?"melodie_tokio":"melodie_osaka",.75*pv); if(at(D-14))announce(q,h,pl,"ansage_tueren",.8*pv); }
            double bc=1e12,bs=0; for(int i=0;i<NCAR;i++){double s=h.s-i*CARLEN,d=dist(user[0],user[1],q.lat(s),q.lon(s));if(d<bc){bc=d;bs=s;}} auto near3=[&](const char*n,double v,double r){ for(int k=-SIDE;k<=SIDE;k++){double s=bs+k*CARLEN;if(s>h.s||s<h.s-375)continue;Pose p=carPos(q,s,pl);play(n,p.lat,p.lon,p.alt,v*tv*(k?.7:1),r,k?.05*(k+2):0);} };
            if(at(.5))near3("zug_druckluft",.35,8); if(at(1.5))near3("bahnsteigtuer",.35,6); if(at(1.8))near3("zug_tuer_auf",.6,6); if(at(D-9.5))near3("zug_tuer_zu",.6,6); if(at(D-7))near3("bahnsteigtuer",.35,6); if(at(D-.6))near3("zug_druckluft",.25,8); } } }
