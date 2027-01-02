// Stations and what is heard there, shared by the driving program and the simulator module.
static void play(const string&n,double la,double lo,double al,double vol,double ref,double delay=0);
struct Laenge{const char*n;double s;}; static const Laenge LEN[]={
#include "ton_laengen.inc"
};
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
static double trainLen(int dir){ return (tohoku(dir)?NE5:NCAR)*CARLEN-CARLEN; }
static bool rightSide(const Halt&h,const Plan*pl){ for(auto&c:pl->c)if(c.st==h.i)return c.right; return false; }
// Loudspeakers: one announcement or melody at a time in each station. The next one waits, and is left out when it would come too late to make sense.
// Announcements of a certain train are put together from parts (klang/ansagen_elevenlabs.py, "teil_..."), first Japanese, then English. Each part ends with half a second of echo, over which the next one starts. Where a part is missing, the train goes without its number, or the general announcement is played.
typedef vector<pair<string,double>> Satz;                    // sounds, and the pause after each
static const map<string,double>& lens(){ static map<string,double> m; if(m.empty())for(auto&x:LEN)m[x.n]=x.s; return m; }
static bool add(Satz&v,const string&n,double gap){ if(!lens().count("teil_"+n))return false; v.push_back({"teil_"+n,gap}); return true; }
static string key(const string&s){ string k; for(char c:s)if(c!='-')k+=(char)tolower(c); return k; }
static bool addTrain(Satz&v,const string&l,const Plan*p){ const string k=l+"_zug_"+key(TYPE_NAME[p->type]); return add(v,k+"_"+to_string(p->no),.12)||add(v,k,.12); }
static bool addTrack(Satz&v,const string&k,int gl,double gap){ return (gl&&add(v,k+"_"+to_string(gl),gap))||add(v,k,gap); }
static Satz joined(Satz j,const Satz&e,bool good){ if(j.empty()||!good)return j; j.back().second=1.2; j.insert(j.end(),e.begin(),e.end()); return j; }
static string endOf(const Plan*p){ return key(p->q->st[p->c.back().st].name); }
static Satz arrival(const Plan*p,const Call&c,bool last){ Satz j,e; const string to=last?"ende":endOf(p),w=p->type==NOZOMI||p->type==HIKARI?key(TYPE_NAME[p->type]):tohoku(p->dir)?"10":"16";
    if(!addTrack(j,"ja_an",c.gl,.12)||!addTrain(j,"ja",p)||!add(j,"ja_kommt_"+to,.6)||!add(j,"ja_gelb",.6))return {}; if(!last)add(j,"ja_wagen_"+w,0);
    bool g=add(e,"en_achtung",.4)&&addTrain(e,"en",p)&&add(e,"en_nach_"+to,.12)&&addTrack(e,"en_an",c.gl,.6)&&add(e,"en_gelb",.6); if(!last)add(e,"en_wagen_"+w,0); return joined(j,e,g); }
static Satz departure(const Plan*p,const Call&c,bool full){ Satz j,e; const string to=endOf(p); if(c.gl)add(j,"ja_ab_"+to_string(c.gl),.12); if(!addTrain(j,"ja",p)||!add(j,"ja_faehrt_"+to,.6)||!add(j,"ja_tueren",0))return {};
    bool g=!full||(addTrain(e,"en",p)&&add(e,"en_nach_"+to,.12)&&addTrack(e,"en_ab",c.gl,.9)); return joined(j,e,g&&add(e,"en_tueren",0)); }
static Satz following(const Plan*p,const Call&c){ Satz j,e; const string to=endOf(p); int t=(int)fmod(p->start+c.dep+DAY,DAY)/60; const string h=to_string(t/60),m=to_string(t%60); const bool clock=lens().count("teil_ja_h_"+h)&&lens().count("teil_ja_m_"+m)&&lens().count("teil_en_h_"+h)&&lens().count("teil_en_m_"+m);
    vector<string> s; for(auto&x:p->c)if(x.st>c.st&&x.st!=p->c.back().st)s.push_back(key(p->q->st[x.st].name)); bool calls=!s.empty(); for(size_t i=0;i<s.size();i++)for(const char*l:{"teil_ja_","teil_en_"})calls=calls&&lens().count(l+string(i+1<s.size()?"ort_":"letzter_")+s[i]);      // all stops or none
    if(!add(j,"ja_danke",.6))return {}; if(c.gl)add(j,"ja_ab_"+to_string(c.gl),.12); add(j,"ja_naechster",.15); if(clock){add(j,"ja_h_"+h,.03);add(j,"ja_m_"+m,.15);} if(!addTrain(j,"ja",p)||!add(j,"ja_ist_"+to,.6))return {}; if(calls){add(j,"ja_halt",.13);for(size_t i=0;i<s.size();i++)add(j,(i+1<s.size()?"ja_ort_":"ja_letzter_")+s[i],.13);}
    bool g=add(e,"en_danke",.6)&&addTrack(e,"en_naechster",c.gl,.1)&&addTrain(e,"en",p)&&add(e,"en_nach_"+to,clock?.12:.6); if(clock){add(e,"en_h_"+h,.05);add(e,"en_m_"+m,.6);} if(calls){add(e,"en_halt",.12);for(size_t i=0;i<s.size();i++){if(i&&i+1==s.size())add(e,"en_und",.05);add(e,(i+1<s.size()?"en_ort_":"en_letzter_")+s[i],.15);}} return joined(j,e,g); }
struct Said{string st;Satz n;vector<Pose> p;double vol,till;}; static deque<Said> said; struct Speech{Said w;size_t i=0;double at=0;}; static map<string,Speech> speaking;
static double patience(const string&n){ return n=="ansage_tueren"?5:n=="ansage_einfahrt"||n=="ansage_durchfahrt"?8:n.compare(0,8,"melodie_")==0?9:n.compare(0,13,"teil_ja_danke")==0?40:n.compare(0,10,"teil_ja_an")==0?14:n.compare(0,5,"teil_")==0?12:20; }
static void speakers(double now){ auto go=[&](Speech&r){ if(r.i>=r.w.n.size()||now<r.at)return; auto&x=r.w.n[r.i++]; auto l=lens().find(x.first); const bool part=x.first.compare(0,5,"teil_")==0; for(int k=0;k<(int)r.w.p.size();k++)play(x.first,r.w.p[k].lat,r.w.p[k].lon,r.w.p[k].alt,r.w.vol*(k?.5:1),22,k*.13); r.at=now+(l==lens().end()?12:l->second)-(part?.5:0)+(r.i<r.w.n.size()?x.second:1.5); };
    for(auto&r:speaking)go(r.second); for(auto i=said.begin();i!=said.end();){ if(now>i->till){i=said.erase(i);continue;} auto&r=speaking[i->st]; if(r.i<r.w.n.size()||now<r.at){++i;continue;} r.w=*i; r.i=0; r.at=now; go(r); i=said.erase(i); } }
static void announce(const Track&q,const Halt&h,const Plan*pl,const Satz&n,double vol){ if(n.empty())return; double best=1e12,bs=h.s; const double L=trainLen(h.dir); for(double x=5;x<=L-5;x+=10){double d=dist(user[0],user[1],pl->lat(h.s-x),pl->lon(h.s-x));if(d<best){best=d;bs=h.s-x;}} Said w{h.st,n,{},vol,clockNow+patience(n[0].first)}; for(int k=0;k<1+SIDE;k++){ Pose p=pose(q,min(h.s,max(h.s-L,bs-(k?(bs-h.s>-L/2?55:-55):0))),false,pl); double a=(p.hdg+(rightSide(h,pl)?90:-90))*RAD; p.lat+=6*cos(a)/EARTH/RAD;p.lon+=6*sin(a)/EARTH/RAD/cos(p.lat*RAD); p.alt+=4.5; w.p.push_back(p); } said.push_back(w); }
static void announce(const Track&q,const Halt&h,const Plan*pl,const string&n,double vol){ announce(q,h,pl,Satz{{n,0}},vol); }
static void timeline(){ static const bool parts=lens().count("teil_ja_gelb")>0; static double prev=-1; double now=clockNow,was=prev; prev=now; if(was<0||now<was||now-was>2||planOff){said.clear();speaking.clear();return;} speakers(now); double pv=cfg["ton_durchsagen"]/100,tv=cfg["ton_zug"]/100;
    for(auto&h:halts){ if(tohoku(h.dir)&&e5Off)continue; auto&q=trk[h.dir]; const double L=trainLen(h.dir); const bool below=q.tun[min(q.n-1,max(0,(int)(h.s/q.step)))]; if(dist(user[0],user[1],q.lat(h.s-L/2),q.lon(h.s-L/2))>900)continue;
        for(long long k=kFrom(h.dir,now+(parts?150:60));now-dep(h.dir,k)<longest+100;k--){ auto*pl=&planFor(h.dir,k); if(!pl->runs()||banned.count({h.dir,k}))continue; double D=pl->stay[h.i]; if(D<-1.5)continue; const bool stop=D>=0,empty=pl->type==EMPTY,first=!empty&&h.i==pl->c.front().st,last=!empty&&h.i==pl->c.back().st; if(empty&&(!stop||h.i!=pl->c[0].st||pl->g[0].l->b!=q.st[h.i].node))continue;      /* an empty train is only announced when it comes in */ double tau=stop?pl->tau[h.i]:pl->tauAt(h.s-L),x=now-dep(h.dir,k)-tau,y=was-dep(h.dir,k)-tau; if(x<(parts?-145:-40)||x>(stop?D:0)+60)continue; auto at=[&](double e){return y<e&&x>=e;};
            if(!stop){ if(at(-26))announce(q,h,pl,"ansage_durchfahrt",.8*pv); continue; }
            string nm; for(char c:h.st)if(c!='-')nm+=(char)tolower(c); if(empty){ if(at(-32))announce(q,h,pl,"ansage_einfahrt",.8*pv); continue; } const Call*c=0; for(auto&a:pl->c)if(a.st==h.i)c=&a; if(!first&&at(parts?-55:-32)){ Satz v=parts&&c?arrival(pl,*c,last):Satz(); announce(q,h,pl,v.empty()?Satz{{"ansage_einfahrt",0}}:v,.8*pv); } if(!first&&at(4.5))announce(q,h,pl,"ansage_"+nm,.8*pv);
            if(!last&&parts&&c){ const bool full=D>=80; if(first?D>=170&&at(D-140):at(-140))announce(q,h,pl,following(pl,*c),.8*pv); if(D>=58&&at(max(13.,D-(full?47:39))))announce(q,h,pl,h.dir&1?"melodie_tokio":"melodie_osaka",.75*pv); if(at(D-(full?34:26))){ Satz v=departure(pl,*c,full); announce(q,h,pl,v.empty()?Satz{{"ansage_tueren",0}}:v,.8*pv); } }
            else if(!last){ if(at(max(13.,D-27)))announce(q,h,pl,h.dir&1?"melodie_tokio":"melodie_osaka",.75*pv); if(at(D-14))announce(q,h,pl,"ansage_tueren",.8*pv); }
            if(below)continue;      /* Ueno: the train stands below the ground, only the loudspeakers are heard */
            double bc=1e12,bs=0; for(int i=0;i*CARLEN<=L;i++){double s=h.s-i*CARLEN,d=dist(user[0],user[1],pl->lat(s),pl->lon(s));if(d<bc){bc=d;bs=s;}} auto near3=[&](const char*n,double v,double r){ for(int k=-SIDE;k<=SIDE;k++){double s=bs+k*CARLEN;if(s>h.s||s<h.s-L)continue;Pose p=carPos(q,s,pl);play(n,p.lat,p.lon,p.alt,v*tv*(k?.7:1),r,k?.05*(k+2):0);} };
            if(at(.5))near3("zug_druckluft",.35,8); if(at(1.5))near3("bahnsteigtuer",.35,6); if(at(1.8))near3("zug_tuer_auf",.6,6); if(at(D-9.9))near3("bahnsteigtor_zu",.5,8); if(at(D-9.2))near3("zug_tuer_zu",.6,6); if(at(D-.6))near3("zug_druckluft",.25,8); } } }
