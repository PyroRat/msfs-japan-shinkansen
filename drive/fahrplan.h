// Timetable: Nozomi, Hikari and Kodama with their stopping patterns. Every 20 departures the pattern repeats. Slower trains wait on the side tracks until faster ones have passed.
static const double ACC=.65,BRK=.6,VLOOP=20,THROAT=150,SIDEWAY=4.6;     // SIDEWAY: distance of the side track from the main track
enum{EVERY=1,LOOP=2}; static const int SLOTS=20,TYPES=5;
static const int DYTYPE=TYPES; static const char* TYPE_NAME[TYPES+1]={"Nozomi","Hikari","Hikari","Hikari","Kodama","Doctor Yellow"};
static const char* CALLS[TYPES]={"","Odawara Gifu-Hashima Maibara Himeji Fukuyama Shin-Yamaguchi","Toyohashi Gifu-Hashima Maibara Nishi-Akashi Himeji Shin-Kurashiki Fukuyama Shin-Iwakuni Tokuyama Shin-Shimonoseki","Shizuoka Hamamatsu Himeji Aioi Fukuyama Mihara Tokuyama Shin-Yamaguchi","*"};      // besides the stations where every train stops
static char FOLGE[2][SLOTS+1]={"034.0004.132044..000","003040..14324.4000.0"};
static const int RUECK=5;                                                    // so many repetitions of the pattern are looked at: the slowest train is under way for more than six hours, one pattern lasts two
static double LEAD[2]={-120,-120};                                             // a Kodama leaves this many seconds before its regular departure, close behind the train in front
struct Lauf{vector<double> t;vector<float> v;};
struct Call{int st;double arr,dep;};
struct Plan{ int dir=0,type=0; const Track*q=0; const Lauf*l=0; vector<Call> c; vector<double> tau,stay;           // tau: arrival at, or passage of, every station; stay: seconds at the platform, -1 when passing
    bool runs()const{return !c.empty();}        // a dot in the pattern: no train
    double total()const{return c.back().arr;}
    double nodeS(int i)const{return q->st[c[i].st].node*(double)q->step;}
    double run(int i,double s)const{return q->ip(l->t,s)-l->t[q->st[c[i].st].node];}                              // running time from call i to the place s
    double sAt(double x)const{ if(x<=c[0].dep)return nodeS(0); if(x>=total())return nodeS((int)c.size()-1); int i=0; while(i+1<(int)c.size()&&c[i+1].dep<=x)i++; if(x>=c[i+1].arr)return nodeS(i+1); double y=l->t[q->st[c[i].st].node]+x-c[i].dep;
        int n=int(upper_bound(l->t.begin()+q->first,l->t.begin()+q->last+1,y)-l->t.begin())-1; n=min(n,q->last-1); double dt=y-l->t[n],a=((double)l->v[n+1]*l->v[n+1]-(double)l->v[n]*l->v[n])/(2*q->step); return n*q->step+min((double)q->step,l->v[n]*dt+.5*a*dt*dt); }
    double vAt(double x)const{return (sAt(x+.1)-sAt(x-.1))/.2;}
    double tauAt(double s)const{ int i=0; while(i+2<(int)c.size()&&nodeS(i+1)<s)i++; return c[i].dep+run(i,max(s,nodeS(i))); }
    double side(double s)const{ for(auto&x:c){auto&h=q->st[x.st]; if(!(h.flags&LOOP))continue; double d=max(h.lo-s,s-h.hi); if(d<THROAT){d=max(0.,d)/THROAT; return SIDEWAY*(1-d*d*(3-2*d));}} return 0; }
};
static vector<Lauf> lauf[2]; static vector<Plan> plans[2]; static Lauf dyLauf[2]; static Plan dyPlan[2]; static double longest=0,planWorst=0; static int planTight=0;
static double dep(int d,long long k){double H=cfg["takt_minuten"]*60;return k*H+(d?H/2:0);}
static const Plan& planOf(int d,long long k){ return plans[d][(size_t)(((k%SLOTS)+SLOTS)%SLOTS)]; }
static bool callsAt(int type,const Stop&s){ if(s.flags&EVERY)return true; string c=CALLS[type]; return c=="*"||(" "+c+" ").find(" "+string(s.name)+" ")!=string::npos; }
static void drive(const Track&q,int type,Lauf&l){                      // speed limits of the route plus the own stops, then acceleration and braking
    l.v=q.v; l.t.assign(q.n,0); for(auto&s:q.st)if(callsAt(type,s)){ if(s.flags&LOOP){int a=max(0,(int)((s.lo-THROAT)/q.step)),b=min(q.n-1,(int)((s.hi+THROAT+NCAR*CARLEN)/q.step)); for(int i=a;i<=b;i++)l.v[i]=min(l.v[i],(float)VLOOP);} l.v[s.node]=0; }
    for(int i=1;i<q.n;i++){double u=l.v[i-1];l.v[i]=min(l.v[i],(float)sqrt(u*u+2*max(ACC*(1-pow(u/95,1.5)),.12)*q.step));} for(int i=q.n-2;i>=0;i--){double u=l.v[i+1];l.v[i]=min(l.v[i],(float)sqrt(u*u+2*BRK*q.step));}
    for(int i=q.first+1;i<q.n;i++)l.t[i]=l.t[i-1]+2*q.step/max(.5,(double)l.v[i]+l.v[i-1]); }
static void finish(Plan&p){ auto&q=*p.q; p.tau.assign(q.st.size(),0);p.stay.assign(q.st.size(),-1); for(size_t i=0;i<q.st.size();i++)p.tau[i]=p.tauAt(q.st[i].node*(double)q.step); for(auto&x:p.c){p.tau[x.st]=x.arr;p.stay[x.st]=x.dep-x.arr;} }
// may the train x run from call i to call i+1 .. j without meeting an earlier planned train y (time shift m)? gap in seconds
static bool freeRun(const Plan&x,int i,int j,const Plan&y,double m,double gap){ int order=0; int a=x.c[i].st,b=x.c[j].st; auto&q=*x.q;
    for(int s=a;s<=b;s++){ double xa,xd; int ci=-1; for(int k=i;k<=j;k++)if(x.c[k].st==s)ci=k; if(ci>=0){xa=ci==i?x.c[ci].dep:x.c[ci].arr;xd=ci==j?x.c[ci].arr:x.c[ci].dep;} else xa=xd=x.c[i].dep+0; if(ci<0){ int k=i; while(x.c[k+1].st<s)k++; xa=xd=x.c[k].dep+x.run(k,q.st[s].node*(double)q.step); }
        double ya=y.tau[s]+m,yd=ya+max(0.,y.stay[s]); int o=yd+gap<=xa?1:ya>=xd+gap?-1:0; if(!o||(order&&o!=order))return false; order=o; } return true; }
static double longestOf(int type){ double m=0; for(auto&p:plans[0])if(p.runs()&&p.type==type)m=max(m,p.total()/60); return m; }
// Doctor Yellow: runs through without a stop in the slot of a Nozomi. It passes every station in the middle of the time the Nozomi would stand there, so it keeps its distance to the trains around it.
static void planDY(int d){ auto&q=trk[d]; const Plan*n=0; for(auto&p:plans[d])if(p.type==0&&p.runs()){n=&p;break;} if(!n)return; Lauf&l=dyLauf[d]; l.v=q.v;
    for(auto&c:n->c){ int a=q.st[c.st].node; if(a==q.first||a==q.last)continue;                                          // the speeds of the route already hold the stops of all trains, so open them up: 110 km/h, less in tight curves
        for(int side=-1;side<=1;side+=2)for(int i=a+(side>0);i>q.first&&i<q.last;i+=side){ const int w=max(1,(int)(100/q.step)); int u=max(q.first,i-w),o=min(q.last,i+w); double cs=cos(q.la[i]*1e-7*RAD),x1=(q.lo[i]-q.lo[u])*cs,y1=q.la[i]-q.la[u],x2=(q.lo[o]-q.lo[i])*cs,y2=q.la[o]-q.la[i],bend=fabs(atan2(x1*y2-y1*x2,x1*x2+y1*y2))/((o-u)*(double)q.step/2),cap=min(110/3.6,sqrt(1.2/max(bend,1e-5))); if(l.v[i]>=110/3.6)break; l.v[i]=max(l.v[i],(float)cap); } }
    l.v[q.first]=l.v[q.last]=0;
    for(int i=1;i<q.n;i++){double u=l.v[i-1];l.v[i]=min(l.v[i],(float)sqrt(u*u+2*max(ACC*(1-pow(u/95,1.5)),.12)*q.step));} for(int i=q.n-2;i>=0;i--){double u=l.v[i+1];l.v[i]=min(l.v[i],(float)sqrt(u*u+2*BRK*q.step));}
    vector<double> t(q.n,0.),S,D,m; auto sum=[&](){for(int i=q.first+1;i<q.n;i++)t[i]=t[i-1]+2*q.step/max(.5,(double)l.v[i]+l.v[i-1]);}; sum();
    for(size_t i=0;i<n->c.size();i++){ int a=q.st[n->c[i].st].node; double at=!i?n->c[i].dep:i+1==n->c.size()?n->c[i].arr:(n->c[i].arr+n->c[i].dep)/2; S.push_back(a*(double)q.step); D.push_back(at-t[a]); }       // time to lose up to this place
    size_t k=S.size(); m.assign(k,0); vector<double> g; for(size_t i=0;i+1<k;i++)g.push_back(max(0.,(D[i+1]-D[i])/(S[i+1]-S[i]))); for(size_t i=0;i<k;i++)m[i]=!i?g[0]:i+1==k?g[k-2]:g[i-1]*g[i]>0?2*g[i-1]*g[i]/(g[i-1]+g[i]):0;   // smooth and never faster than the line allows
    for(size_t i=0;i+1<k;i++)for(int j=(int)(S[i]/q.step);j<(int)(S[i+1]/q.step);j++){ double h=S[i+1]-S[i],x=(j*(double)q.step-S[i])/h,s=max(0.,6*x*(1-x)*g[i]+(1-x)*(1-3*x)*m[i]+x*(3*x-2)*m[i+1]); if(l.v[j]>.01)l.v[j]=(float)(1/(1/l.v[j]+s)); }
    sum(); l.t.assign(t.begin(),t.end()); Plan&p=dyPlan[d]; p=Plan(); p.dir=d;p.type=DYTYPE;p.q=&q;p.l=&l; double D0=n->c[0].dep-n->c[0].arr; p.c={{n->c[0].st,-D0,0},{n->c.back().st,l.t[q.last],l.t[q.last]+D0}}; finish(p); }
static void buildPlans(){ double H=cfg["takt_minuten"]*60,D=cfg["halt_sekunden"]; longest=0; int tight=0; double most=0;
    for(int d=0;d<(int)trk.size();d++){ auto&q=trk[d]; lauf[d].resize(TYPES); for(int t=0;t<TYPES;t++)drive(q,t,lauf[d][t]); plans[d].assign(SLOTS,Plan()); vector<int> done;
        for(int round=0;round<3;round++)for(int k=0;k<SLOTS;k++){ int ty=FOLGE[d][k]-'0'; if(ty<0)continue; if((ty==0?0:ty==4?2:1)!=round)continue; Plan&p=plans[d][k]; p.dir=d;p.type=ty;p.q=&q;p.l=&lauf[d][ty];
            for(int s=0;s<(int)q.st.size();s++)if(callsAt(ty,q.st[s]))p.c.push_back({s,0,0}); p.c[0].dep=ty==4?LEAD[d]:0;p.c[0].arr=p.c[0].dep-D; int n=(int)p.c.size();
            auto chain=[&](int i,int j){for(int a=i;a<j;a++){p.c[a+1].arr=p.c[a].dep+p.run(a,p.nodeS(a+1));p.c[a+1].dep=p.c[a+1].arr+D;}};
            for(int i=0;i<n-1;){ int j=i+1; while(j<n-1&&!(q.st[p.c[j].st].flags&LOOP))j++; bool wait=q.st[p.c[i].st].flags&LOOP; double first=p.c[i].dep; bool ok=false;
                if(round&&wait)for(double gap:{60.,45.}){ for(double w=0;w<=1500&&!ok;w+=5){ p.c[i].dep=first+w; chain(i,j); ok=true; for(int o:done){ double e=(o-k)*H; for(int r=-RUECK;r<=RUECK&&ok;r++)ok=freeRun(p,i,j,plans[d][o],e+r*SLOTS*H,gap); if(!ok)break; } } if(ok){if(gap<60)tight++;break;} }
                if(!ok){ p.c[i].dep=first; chain(i,j); if(round&&wait){tight+=100;note("Fahrplan: %s %d ab %s ohne freie Strecke\n",TYPE_NAME[ty],k,q.st[p.c[i].st].name);} } i=j; }
            finish(p); for(auto&x:p.c)most=max(most,x.dep-x.arr); longest=max(longest,p.total()); done.push_back(k); } }
    note("Fahrplan: Nozomi %.0f, Hikari %.0f, Kodama %.0f min, laengster Aufenthalt %.0f min, knappe Abstaende %d\n",plans[0][0].total()/60,longestOf(1),longestOf(4),most/60,tight); planWorst=most; planTight=tight; for(int d=0;d<(int)trk.size();d++)planDY(d); }
