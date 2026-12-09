"""Small, fail-closed LaTeX-to-OMML adapter for the manuscript's equations.

It handles only the explicitly used grammar. Unknown commands raise an error.
The rendered equations, not this conversion alone, are the visual QA authority.
"""
from lxml import etree
import re

NS = 'http://schemas.openxmlformats.org/officeDocument/2006/math'
WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

def elem(name, *children, **attrs):
    out = etree.Element('{%s}%s' % (NS, name))
    for key, val in attrs.items(): out.set('{%s}%s' % (NS,key),str(val))
    for child in children:
        if isinstance(child,list): out.extend(child)
        elif child is not None: out.append(child)
    return out

def run(value, upright=False, bold=False):
    r = elem('r')
    r.append(elem('rPr', elem('sty',val='b' if bold else ('p' if upright else 'i'))))
    rp = etree.SubElement(r,'{%s}rPr' % WNS)
    fonts=etree.SubElement(rp,'{%s}rFonts' % WNS)
    for k in ('ascii','hAnsi','eastAsia','cs'): fonts.set('{%s}%s' % (WNS,k),'Cambria Math')
    t=elem('t'); t.text=value
    if ' ' in value: t.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
    r.append(t); return r

SYMBOLS=dict(Delta='Δ',Pi='Π',beta='β',delta='δ',epsilon='ε',eta='η',
             lambda_='λ',nu='ν',omega='ω',pi='π',psi='ψ',rho='ρ',
             tau='τ',theta='θ',xi='ξ',gamma='γ',cdot='·',circ='°',times='×',top='T',le='≤',
             in_='∈',sum='∑')
SYMBOLS['lambda']=SYMBOLS.pop('lambda_'); SYMBOLS['in']=SYMBOLS.pop('in_')

def split_top(text, sep):
    result=[]; start=0; braces=0; env=0; i=0
    while i<len(text):
        if text.startswith('\\begin{',i):
            env+=1; i=text.index('}',i)+1; continue
        if text.startswith('\\end{',i):
            env-=1; i=text.index('}',i)+1; continue
        if text[i]=='{' and (i==0 or text[i-1]!='\\'): braces+=1
        elif text[i]=='}' and (i==0 or text[i-1]!='\\'): braces-=1
        if braces==0 and env==0 and text.startswith(sep,i):
            result.append(text[start:i]); i+=len(sep); start=i; continue
        i+=1
    result.append(text[start:]); return result

class Parser:
    def __init__(self,text): self.s=text; self.i=0; self.upright=False
    def skip(self):
        while self.i<len(self.s) and self.s[self.i].isspace(): self.i+=1
    def raw_group(self):
        self.skip()
        if self.i>=len(self.s) or self.s[self.i]!='{': raise ValueError('Expected group: '+self.s[self.i:])
        start=self.i+1; self.i+=1; depth=1
        while self.i<len(self.s):
            c=self.s[self.i]
            if c=='{': depth+=1
            elif c=='}':
                depth-=1
                if depth==0:
                    result=self.s[start:self.i]; self.i+=1; return result
            self.i+=1
        raise ValueError('Unclosed group')
    def argument(self):
        self.skip()
        if self.i<len(self.s) and self.s[self.i]=='{': return Parser(self.raw_group()).parse()
        return [self.atom()]
    def delimiter(self):
        self.skip()
        if self.s[self.i:self.i+1]=='\\':
            self.i+=1
            if self.s[self.i:self.i+1] in '{}|':
                c=self.s[self.i]; self.i+=1; return c
            m=re.match(r'[A-Za-z]+',self.s[self.i:]);
            if not m: raise ValueError('Bad delimiter')
            name=m.group(); self.i+=len(name)
            return {'langle':'⟨','rangle':'⟩','Vert':'‖','vert':'|'}.get(name,name)
        c=self.s[self.i]; self.i+=1; return '' if c=='.' else c
    def environment(self,name):
        start=self.i; pos=self.i; depth=1
        event=re.compile(r'\\(begin|end)\{([^}]+)\}')
        for m in event.finditer(self.s,pos):
            if m.group(1)=='begin': depth+=1
            else:
                depth-=1
                if depth==0:
                    raw=self.s[start:m.start()]; self.i=m.end(); break
        else: raise ValueError('Unclosed environment '+name)
        rows=split_top(raw,'\\\\')
        if name=='aligned':
            arr=elem('eqArr')
            for row in rows:
                if row.strip(): arr.append(elem('e',Parser(''.join(split_top(row,'&'))).parse()))
            return arr
        if name=='bmatrix':
            mat=elem('m'); columns=[split_top(row,'&') for row in rows if row.strip()]
            for cells in columns:
                mr=elem('mr')
                for cell in cells: mr.append(elem('e',Parser(cell).parse()))
                mat.append(mr)
            return elem('d',elem('dPr',elem('begChr',val='['),elem('endChr',val=']'),elem('grow',val='1')),elem('e',mat))
        raise ValueError('Unsupported environment '+name)
    def atom(self):
        self.skip()
        if self.i>=len(self.s): return run('')
        c=self.s[self.i]
        if c=='{': return elem('box',elem('e',Parser(self.raw_group()).parse()))
        if c!='\\': self.i+=1; return run('−' if c=='-' else c,self.upright)
        self.i+=1
        if self.i>=len(self.s): raise ValueError('Trailing slash')
        if self.s[self.i] in ',;! ':
            sp=self.s[self.i];self.i+=1; return run(' ' if sp!='!' else '',True)
        if self.s[self.i] in '{}|':
            ch=self.s[self.i]; self.i+=1; return run('‖' if ch=='|' else ch)
        m=re.match(r'[A-Za-z]+',self.s[self.i:])
        if not m: raise ValueError('Unknown slash token '+self.s[self.i:])
        cmd=m.group();self.i+=len(cmd)
        if cmd in SYMBOLS: return run(SYMBOLS[cmd],cmd in ('top',))
        if cmd in ('min','max','arg'): return run(cmd,True)
        if cmd=='rm': self.upright=True; return run('',True)
        if cmd in ('qquad','quad'): return run('    ' if cmd=='qquad' else '  ',True)
        if cmd=='frac': return elem('f',elem('num',self.argument()),elem('den',self.argument()))
        if cmd=='sqrt': return elem('rad',elem('radPr',elem('degHide',val='1')),elem('deg'),elem('e',self.argument()))
        if cmd in ('hat','dot','bar'):
            char={'hat':'̂','dot':'̇','bar':'̄'}[cmd]
            return elem('acc',elem('accPr',elem('chr',val=char)),elem('e',self.argument()))
        if cmd=='operatorname': return run(self.raw_group(),True)
        if cmd in ('mathbf','mathrm','mathcal'):
            nodes=self.argument()
            for nd in nodes:
                for sty in nd.iter('{%s}sty' % NS): sty.set('{%s}val' % NS,'b' if cmd=='mathbf' else ('p' if cmd=='mathrm' else 'i'))
            return elem('box',elem('e',nodes))
        if cmd=='begin': return self.environment(self.raw_group())
        if cmd=='left':
            beg=self.delimiter(); nodes=self.parse(stop_right=True)
            if not self.s.startswith('\\right',self.i): raise ValueError('Missing right delimiter')
            self.i+=6; end=self.delimiter()
            return elem('d',elem('dPr',elem('begChr',val=beg),elem('endChr',val=end),elem('grow',val='1')),elem('e',nodes))
        raise ValueError('Unsupported command '+cmd)
    def parse(self,stop_right=False):
        out=[]
        while self.i<len(self.s):
            self.skip()
            if self.i>=len(self.s): break
            if stop_right and self.s.startswith('\\right',self.i): break
            base=self.atom(); sub=sup=None
            while True:
                self.skip()
                if self.i>=len(self.s) or self.s[self.i] not in '_^': break
                which=self.s[self.i];self.i+=1; args=self.argument()
                if which=='_': sub=args
                else: sup=args
            if sub is not None and sup is not None:
                base=elem('sSubSup',elem('e',base),elem('sub',sub),elem('sup',sup))
            elif sub is not None: base=elem('sSub',elem('e',base),elem('sub',sub))
            elif sup is not None: base=elem('sSup',elem('e',base),elem('sup',sup))
            out.append(base)
        return out

def omath(latex):
    latex=re.sub(r'\\tag\{\d+\}','',latex).strip()
    return elem('oMath',Parser(latex).parse())
