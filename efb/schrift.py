"""Cuts the two Noto fonts (Google Fonts, OFL) down to the characters of the app. The simulator draws nothing at all for a character that the font lacks, so both fonts get all Latin characters and every character of the texts; what a font does not have comes from the other one.
Run after every change of texts: schrift.py <NotoSansJP[wght].ttf> <NotoSansSC[wght].ttf>"""
import sys,os; from fontTools import subset; from fontTools.ttLib import TTFont; from fontTools.varLib.instancer import instantiateVariableFont as inst; from fontTools.pens.ttGlyphPen import TTGlyphPen; from fontTools.pens.recordingPen import DecomposingRecordingPen
os.chdir(os.path.dirname(os.path.abspath(__file__))); C={ord(x) for f in ('sprachen.json','app_vorlage.js') for x in open(f,encoding='utf-8').read()}|set(range(32,127))|set(range(160,384))|{ord(x) for x in '–—‘’“”„…•−→←′″€№'}; C={c for c in C if c>=32}
def cut(src,w):
    f=TTFont(src); o=subset.Options(); o.layout_features=[]; o.hinting=False; o.notdef_outline=True; s=subset.Subsetter(o); s.populate(unicodes=C); s.subset(f); return inst(f,{'wght':w})
for w,e in ((500,''),(700,'-bold')):
    F=[cut(a,w) for a in sys.argv[1:3]]; M=[f.getBestCmap() for f in F]
    for a,b in ((0,1),(1,0)):
        f,h,out=F[a],F[b],('tkd-jp','tkd-sc')[a]+e; add=[c for c in C if c not in M[a] and c in M[b]]; gs=h.getGlyphSet(); order=list(f.getGlyphOrder())
        for c in add:
            n='x%04X'%c; r=DecomposingRecordingPen(gs); gs[M[b][c]].draw(r); p=TTGlyphPen(None); r.replay(p); g=p.glyph(); order.append(n); f.setGlyphOrder(order); f['glyf'].glyphs[n]=g; f['glyf'].glyphOrder=order; f['hmtx'].metrics[n]=h['hmtx'].metrics[M[b][c]]
            if 'vmtx' in f: f['vmtx'].metrics[n]=(1000,0)
            for t in f['cmap'].tables:
                if t.isUnicode() and t.format in(4,12): t.cmap[c]=n
        f['maxp'].numGlyphs=len(order); f.save(f'Assets/{out}.ttf'); got=set(TTFont(f'Assets/{out}.ttf').getBestCmap()); print(out,len(got),'aus der anderen Schrift',''.join(map(chr,add)),'fehlt',[hex(c) for c in C if c not in got],os.path.getsize(f'Assets/{out}.ttf'))
