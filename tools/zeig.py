"""Shows little instead of much: python tools/zeig.py FILE   lists functions and classes with line, size and comment
python tools/zeig.py FILE NAME [NAME ...]   prints only these definitions. Python, C++ and JavaScript."""
import ast,re,sys
def python(s):
    L=s.splitlines(keepends=True)
    def walk(body,pre=''):
        for n in body:
            if isinstance(n,(ast.FunctionDef,ast.ClassDef)):
                a=min([n.lineno]+[d.lineno for d in n.decorator_list]); yield pre+n.name,a,''.join(L[a-1:n.end_lineno]),(ast.get_docstring(n) or '').split('\n')[0]
                if isinstance(n,ast.ClassDef): yield from walk(n.body,n.name+'.')
            elif isinstance(n,ast.Assign) and isinstance(n.value,ast.Lambda):
                for t in n.targets:
                    if isinstance(t,ast.Name): yield pre+t.id,n.lineno,''.join(L[n.lineno-1:n.end_lineno]),''
            elif isinstance(n,(ast.If,ast.With,ast.Try)): yield from walk(n.body,pre)
    return walk(ast.parse(s).body)
def blank(s):
    """same length, but without the content of comments and strings, so that braces can be counted"""
    return re.sub(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'',lambda m:re.sub(r'[^\n]',' ',m[0]),s,flags=re.S)
HEAD=re.compile(r'\b(?:(?:struct|class|enum|namespace)\s+(\w+)[^;{}()=]*|function\s*(\w*)\s*\([^{}]*?\)\s*|(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?(?:\([^{}]*?\)|\w+)\s*=>\s*|(?<![.\w])(\w+)\s*\([^;{}]*\)\s*(?:const\s*)?)\{')
def braces(s):
    t=blank(s); i=0
    while m:=HEAD.search(t,i):
        n=next((g for g in m.groups() if g),''); i=m.end()
        if not n or '[' in t[m.start():m.end()] and n in('remove_if','any_of','sort','find_if') or n in('printf','if','for','while','switch','catch','return','sizeof'): continue
        d,e=1,m.end()
        while e<len(t) and d: d+=(t[e]=='{')-(t[e]=='}'); e+=1
        a=s.rfind('\n',0,m.start())+1; x=max(a,t.rfind(';',a,m.start())+1,t.rfind('}',a,m.start())+1); end=s.find('\n',e); end=len(s) if end<0 else end; c=s[e:end]; c=c if re.match(r'\s*;?\s*//',c) else ''
        above=s[:a].rstrip('\n').rsplit('\n',1)[-1]; yield n,s.count('\n',0,x)+1,s[x:e].strip()+c,(c.strip(' ;/') or (above.strip(' /') if above.startswith('//') else ''))
        if e-m.end()<400 and '\n' not in s[x:e]: i=e                                    # nothing worth listing inside a short one
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8'); f=sys.argv[1]; s=open(f,encoding='utf-8').read(); D=list(python(s) if f.endswith('.py') else braces(s)); want=sys.argv[2:]
    if want:
        for w in want:
            H=[d for d in D if d[0]==w or d[0].split('.')[-1]==w]; print('\n'.join(f'{f}:{l}\n{t.rstrip()}' for _,l,t,_ in H) or f'{w}: not defined in {f}')
    else:
        print(f, len(s),'characters'); h=ast.get_docstring(ast.parse(s)) if f.endswith('.py') else (re.match(r'(?://[^\n]*\n)+',s) or [''])[0]; h and print(h.strip()[:300])
        for n,l,t,c in D: print(f'{l:5} {len(t):6} {n}'+(f'  {c[:90]}' if c else ''))
