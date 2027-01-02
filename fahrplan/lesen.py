"""Real timetable -> zuege.json: trains of one ordinary Wednesday (wk) and one ordinary Saturday (we) with every stop, times in minutes and platform numbers.
python lesen.py FOLDER     FOLDER: zug/*.html = pages of single trains, v_001d1.html ... = tables of the whole line, both from timetables.jreast.co.jp
Only the facts are kept (train, station, time, platform). The pages themselves do not belong into the repository."""
import re,glob,html,json,sys,os,unicodedata
from html.parser import HTMLParser
DAYS={'wk':(1,20),'we':(1,16)}                                                        # 20 January 2027 is a Wednesday, 16 January a Saturday
EN=dict(zip('東京 品川 新横浜 小田原 熱海 三島 新富士 静岡 掛川 浜松 豊橋 三河安城 名古屋 岐阜羽島 米原 京都 新大阪 新神戸 西明石 姫路 相生 岡山 新倉敷 福山 新尾道 三原 東広島 広島 新岩国 徳山 新山口 厚狭 新下関 小倉 博多 上野 大宮'.split(),'Tokyo Shinagawa Shin-Yokohama Odawara Atami Mishima Shin-Fuji Shizuoka Kakegawa Hamamatsu Toyohashi Mikawa-Anjo Nagoya Gifu-Hashima Maibara Kyoto Shin-Osaka Shin-Kobe Nishi-Akashi Himeji Aioi Okayama Shin-Kurashiki Fukuyama Shin-Onomichi Mihara Higashi-Hiroshima Hiroshima Shin-Iwakuni Tokuyama Shin-Yamaguchi Asa Shin-Shimonoseki Kokura Hakata Ueno Omiya'.split()))
KIND={'のぞみ':'Nozomi','ひかり':'Hikari','こだま':'Kodama','みずほ':'Mizuho','さくら':'Sakura','つばめ':'Tsubame','はやぶさ':'Hayabusa','はやて':'Hayate','やまびこ':'Yamabiko','なすの':'Nasuno'}
plain=lambda x:unicodedata.normalize('NFKC',html.unescape(re.sub(r'<[^>]*>|\s','',x))); hm=lambda h,m:(int(h)+(24 if int(h)<4 else 0))*60+int(m)
def page(f):
    t=open(f,encoding='utf-8').read(); name=plain(re.search(r'停車駅一覧（新幹線(.*?)（',t).group(1)); no=plain(re.search(r'列車番号</th>\s*<td[^>]*>(.*?)</td>',t,re.S).group(1)); run=set()
    for m in re.finditer(r'<caption>(\d+)年(\d+)月</caption>(.*?)</table>',t,re.S):
        for c in re.finditer(r'<td([^>]*)>\s*<span class="\w+">\s*(\d+)\s*</span>',m.group(3)): 'none' in c.group(1) or run.add((int(m.group(2)),int(c.group(2))))
    st=[]
    for r in re.finditer(r'<tr class="time">(.*?)</tr>',t,re.S):
        g=lambda p:plain(re.search(p,r.group(1),re.S).group(1)); n=EN.get(g(r'<th class="time">(.*?)</th>')); x=g(r'<td class="time">(.*?)</td>'); a,d=[(lambda m:m and hm(*m.groups()))(re.search(r'(\d\d):(\d\d)'+k,x)) for k in'着発']
        if n and (a is not None or d is not None): st.append([n,a,d,g(r'<td class="platform">(.*?)</td>')])
    return name,no,run,st
class Tab(HTMLParser):
    def __init__(s): super().__init__(); s.R=[]; s.c=None
    def handle_starttag(s,t,a):
        if t=='tr': s.R.append([])
        elif t in('td','th') and s.R: s.R[-1].append(''); s.c=1
    def handle_endtag(s,t):
        if t in('td','th'): s.c=None
    def handle_data(s,d):
        if s.c: s.R[-1][-1]+=d.strip()
def dates(t):
    o=set(); mo=0
    for m in re.finditer(r'(?:(\d+)月)?(\d+)(?:～(?:(\d+)月)?(\d+))?(?=[・日])',unicodedata.normalize('NFKC',t).replace('~','～')):
        mo=int(m[1] or mo); a=(mo,int(m[2])); e=(int(m[3] or mo),int(m[4])) if m[4] else a; mo=e[0]; k=a
        while True:
            o.add(k)
            if k==e: break
            k=(k[0],k[1]+1) if k[1]<31 else (k[0]%12+1,1)
    return o
def whole(f,day,wk):
    """trains of the whole table that run on this day; a column 'changed times' replaces the usual one"""
    p=Tab(); p.feed(open(f,encoding='utf-8').read()); R=[r for r in p.R if len(r)>50]; g={r[0]+r[1]:r[2:] for r in R}; T={}
    for i,no in enumerate(g['列車番号']):
        t=g['運転日'][i]; hit=day in dates(t); ch='時変' in t
        if ch: ok='からは' in t or hit
        elif '運休' in t: ok=not(hit or '土曜' in t and not wk)
        elif '運転' in t: ok=hit or '土曜' in t and not wk or 'から運転' in t
        else: ok=True
        if not ok or (no in T and not ch): continue
        m=re.match(r'(\D+)(\d+)',unicodedata.normalize('NFKC',g['列車名'][i])); st=[]
        for r in R:
            n=EN.get(r[0]); x=re.match(r'(\d\d)(\d\d)',r[i+2])
            if n is None or x is None or r[1] not in'着発': continue
            if not st or st[-1][0]!=n: st.append([n,None,None,''])
            st[-1]['着発'.index(r[1])+1]=hm(*x.groups())
        plat={}
        for r in R:
            k=r[0][:-2]; q=re.search(r'\((\d+)\)',unicodedata.normalize('NFKC',r[i+2])) if r[0].endswith('番線') else None
            if q and k in EN: plat[EN[k]]=q[1]
        for s in st: s[3]=plat.get(s[0],'')
        if st and st[-1][1] is None: st[-1][1],st[-1][2]=st[-1][2],None
        elif st and st[-1][0]!='Hakata': st[-1][2]=None
        if len(st)>1: T[no]=(m[1]+m[2],no,st)
    return T
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor as Pool
    D=sys.argv[1]; F=sorted(glob.glob(D+'/zug/*.html')); out={}
    with Pool(4) as X: P=list(X.map(page,F,chunksize=40))
    for w,day in DAYS.items():
        L={no:(name,no,st) for name,no,run,st in P if day in run}; n0=len(L); S={}
        for d in'du': S.update(whole(f'{D}/v_001{d}{1 if w=="wk" else 2}.html',day,w=='wk'))
        both=[k for k in S if k in L]; diff=[k for k in both if {(s[0],s[2]) for s in S[k][2] if s[2]}-{(s[0],s[2]) for s in L[k][2] if s[2]}]; miss=[k for k in L if k not in S and re.match('のぞみ|ひかり|こだま',L[k][0])]
        have={v[0].replace('号','') for v in L.values()}                                               # the same train can have two internal numbers
        for k,v in S.items():
            if k not in L and v[0] not in have: L[k]=v
        extra=[S[k][0] for k in S if k not in L]; print(w,'pages',n0,'table',len(S),'in both',len(both),'different times',diff[:5],'only page',miss[:5],'only table with Tokyo',extra[:5],'Sanyo only',len(L)-n0)
        R=[]
        for name,no,st in L.values():
            m=re.match(r'(\D+)(\d+)',name); k=KIND.get(m[1])
            if not k: continue
            for s in st: s[3]=s[3].lstrip('0') if s[3].isdigit() else ''
            i=[j for j,s in enumerate(st) if s[0]=='Hakata']; st=st[:i[0]+1] if i and i[0] else st
            for s in st[1:-1]: s[2]=s[1]+1 if s[2] is None else s[2]                    # the table only has the arrival there, the trains stop for one minute
            st[-1][1]=st[-1][1] or st[-1][2]; st[-1][2]=None; st[0][1]=None
            if len(st)>1: R.append([k,int(m[2]),[list(s) for s in st]])
        # other trains at the Tohoku platforms of Tokyo (Joetsu, Hokuriku, Yamagata, Akita): they do not run in the simulator, but a real train has to leave the platform for them
        out['other_'+w]=sorted([s[3],int(s[1] is None),s[2] if s[1] is None else s[1]] for name,no,st in L.values() if KIND.get(re.match(r'\D+',name)[0]) is None for s in st if s[0]=='Tokyo' and s[3])
        R.sort(key=lambda r:r[2][0][2]); out[w]=R
    import collections; print({w:len(R) if w[0]=='o' else dict(collections.Counter(r[0] for r in R)) for w,R in out.items()}); json.dump(out,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'zuege.json'),'w',newline='\n'),separators=(',',':'))
