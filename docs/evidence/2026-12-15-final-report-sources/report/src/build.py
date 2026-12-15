"""Ghép nội dung vào mẫu dự án CNTT của khoa, xuất DOCX và PDF. Chạy: python src/build.py"""
import copy,re,subprocess,pathlib,shutil,unicodedata,docx
from docx.shared import Cm,Pt
from docx.oxml import OxmlElement as E,parse_xml
from docx.oxml.ns import qn,nsdecls
from docx.text.paragraph import Paragraph
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
R=pathlib.Path(__file__).resolve().parent.parent; S=R/'src'; W=15.5
NAME='HeteroES-Bao-cao-TDTU'
TITLE='HETEROES: PHƯƠNG PHÁP EVOLUTION STRATEGIES PHÂN TÁN CHO HẬU HUẤN LUYỆN MÔ HÌNH NGÔN NGỮ TRÊN HẠ TẦNG GPU KHÔNG ĐỒNG NHẤT'
TITLE_EN='HETEROES: DISTRIBUTED EVOLUTION STRATEGIES FOR LANGUAGE MODEL POST-TRAINING ON HETEROGENEOUS GPU INFRASTRUCTURE'
BIA=['HETEROES: PHƯƠNG PHÁP','EVOLUTION STRATEGIES PHÂN TÁN','CHO HẬU HUẤN LUYỆN MÔ HÌNH','NGÔN NGỮ TRÊN HẠ TẦNG GPU','KHÔNG ĐỒNG NHẤT']
SV=['NGUYỄN TRẦN HOÀNG NHÂN - 523H0164','NGUYỄN NHỰT KHANG - 523H0145']; GV='PGS.TS. Lê Anh Cường'
# ---------- công thức OMML
def mr(t,plain=False): return f'<m:r>{"<m:rPr><m:sty m:val=%sp%s/></m:rPr>"%(chr(34),chr(34)) if plain else ""}<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/><w:sz w:val="26"/></w:rPr><m:t xml:space="preserve">{t}</m:t></m:r>'
def sub(a,b): return f'<m:sSub><m:e>{mr(a)}</m:e><m:sub>{mr(b)}</m:sub></m:sSub>'
def frac(a,b): return f'<m:f><m:num>{a}</m:num><m:den>{b}</m:den></m:f>'
def nary(lo,hi,e): return f'<m:nary><m:naryPr><m:chr m:val="∑"/><m:limLoc m:val="undOvr"/>{"" if hi else "<m:supHide m:val=%s1%s/>"%(chr(34),chr(34))}</m:naryPr><m:sub>{lo}</m:sub><m:sup>{hi}</m:sup><m:e>{e}</m:e></m:nary>'
def ceil(e): return f'<m:d><m:dPr><m:begChr m:val="⌈"/><m:endChr m:val="⌉"/></m:dPr><m:e>{e}</m:e></m:d>'
def par(e): return f'<m:d><m:e>{e}</m:e></m:d>'
EQ={'perturb':sub('θ','i')+mr(' = θ + σ ')+sub('ε','i'),
 'reward':sub('R','i')+mr(' = ')+frac(mr('1'),mr('|B|'))+nary(mr('x∈B'),'',mr('r')+par(mr('f')+par(sub('θ','i')+mr(', x'))+mr(', x'))),
 'norm':sub('z','i')+mr(' = ')+frac(sub('R','i')+mr(' − μ'),mr('s')),
 'update':mr("θ′ = θ + ")+frac(mr('α'),mr('N'))+nary(mr('i=1'),mr('N'),sub('z','i')+mr(' ')+sub('ε','i')),
 'tail':par(ceil(frac(mr('p'),mr('m')))+mr(' + 1'))+mr(' × d &lt; ')+sub('t','W')}
# ---------- đọc nội dung, đánh số
def parse():
    B=[]; ch=0; h2=h3=0; nf=nt=ne=0; refs={}; app=''
    for f in ('noidung-1','noidung-2','noidung-3','noidung-4'):
        for l in (S/f'{f}.txt').read_text().split('\n'):
            if not l.strip(): continue
            if l.startswith('#* '):
                if 'A.' in l and not any(b[0]=='refs' for b in B): B.append(('refs',))
                app=l[3:].split('.')[0][-1]; nf=nt=0; B.append(('h1x',l[3:]))
            elif l.startswith('# '): ch+=1; h2=nf=nt=ne=0; B.append(('h1',l[2:],f'CHƯƠNG {ch}. '))
            elif l.startswith('## '): h2+=1; h3=0; B.append(('h2',l[3:],f'{ch}.{h2}'))
            elif l.startswith('### '): h3+=1; B.append(('h3',l[4:],f'{ch}.{h2}.{h3}'))
            elif l[0]=='!': k,c,w=l[1:].split('|'); nf+=1; n=f'{app or ch}.{nf}'; refs['h:'+k]='Hình '+n; B.append(('fig',k,c,float(w),n))
            elif l[0]=='=': k,c,w=l[1:].split('|'); nt+=1; n=f'{app or ch}.{nt}'; refs['b:'+k]='Bảng '+n; B.append(('tab',c,[float(x) for x in w.split(',')],[],n))
            elif l[0]=='|': B[-1][3].append(l[1:].split('|'))
            elif l[0]=='$': ne+=1; refs['p:'+l[1:]]=f'({ch}.{ne})'; B.append(('eq',l[1:],f'({ch}.{ne})'))
            elif l.startswith('- '): B.append(('li',l[2:]))
            elif l[0]=='`': B.append(('code',l[1:]))
            else: B.append(('p',l))
    used=set()
    def res(x):
        if isinstance(x,str): return re.sub(r'\[\[(.*?)\]\]',lambda m:(used.add(m[1]),refs[m[1]])[1],x)
        if isinstance(x,list): return [res(y) for y in x]
        return x
    B=[tuple(res(x) for x in b) for b in B]
    print('Hình/bảng chưa được nhắc trong văn bản:',[k for k in refs if k[0] in 'hb' and k not in used])
    return B
SEC={}; cur=None
for l in (S/'phu.txt').read_text().split('\n'):
    if l.startswith('@'): cur=SEC.setdefault(l[1:],[])
    elif l.strip(): cur.append(l)
# ---------- tiện ích Word
def runs(p,t,size=None):
    for tok in re.split(r'(\*\*.+?\*\*|\*[^*]+?\*|~[^~]+?~)',t):
        if not tok: continue
        if tok.startswith('**'): r=p.add_run(tok[2:-2]); r.bold=True
        elif tok[0]=='*' and len(tok)>2: r=p.add_run(tok[1:-1]); r.italic=True
        elif tok[0]=='~': r=p.add_run(tok[1:-1]); r.font.subscript=True
        else: r=p.add_run(tok)
        if size: r.font.size=Pt(size)
def fld(p,kind,instr=None):
    r=p.add_run(); e=E('w:fldChar' if kind!='instr' else 'w:instrText')
    if kind=='instr': e.text=instr; e.set(qn('xml:space'),'preserve')
    else: e.set(qn('w:fldCharType'),kind)
    r._r.append(e); return r
def field(p,instr,cached): fld(p,'begin'); fld(p,'instr',instr); fld(p,'separate'); p.add_run(cached); fld(p,'end')
bid=[1000]
def bookmark(p,name):
    bid[0]+=1; a=E('w:bookmarkStart'); a.set(qn('w:id'),str(bid[0])); a.set(qn('w:name'),name); b=E('w:bookmarkEnd'); b.set(qn('w:id'),str(bid[0]))
    i=1 if p._p.pPr is not None else 0; p._p.insert(i,a); p._p.append(b)
def settext(p,t):
    ts=[x for x in p._p.iter(qn('w:t'))]; ts[0].text=t; ts[0].set(qn('xml:space'),'preserve')
    for x in ts[1:]: x.text=''
def nonum(p):
    n=p._p.get_or_add_pPr().get_or_add_numPr(); n.get_or_add_ilvl().val=0; n.get_or_add_numId().val=0
    p.paragraph_format.first_line_indent=Cm(0); p.paragraph_format.left_indent=Cm(0)
def build(B,pages,live,out):
    d=docx.Document(S/'mau-khoa-cntt.docx'); body=d.element.body; el=list(body); P=lambda i:Paragraph(el[i],d._body)
    for s in d.styles:   # vạch số trang đúng lề phải
        if s.style_id in('TOC1','TOC2','TOC3'):
            for t in s.element.iter(qn('w:tab')):
                if t.get(qn('w:val'))=='right': t.set(qn('w:pos'),'8787')
    # bìa chính và bìa phụ
    for o,title in ((8,13),(33,38)):
        for k in (0,1): settext(P(o+k),SV[k])
        settext(P(title),BIA[0]); 
        for r in P(title).runs: r.font.size=Pt(20)
        for l in BIA[1:]:
            z=[r for r in P(title).runs if r.text][0]; z.add_break(); z.add_text(l)
    for i in (18,43): settext(P(i),'KHOA HỌC MÁY TÍNH')
    for i in (24,49): settext(P(i),'THÀNH PHỐ HỒ CHÍ MINH, NĂM 2026')
    settext(P(46),GV)
    for i in (13,38): f=P(i).paragraph_format; f.line_spacing=1.15; f.left_indent=f.right_indent=f.first_line_indent=Cm(0); f.space_after=Pt(22)
    drop=[14,16,19,20,23,39,41,44,48]           # tên đề tài dài ba dòng nên bớt dòng trống
    # lời cảm ơn
    anchor=P(52)
    for t in SEC['camon']:
        p=anchor.insert_paragraph_before('',style='Nội dung văn bản'); runs(p,t)
    drop+=[51,52,53]; settext(P(54),'TP. Hồ Chí Minh, ngày ... tháng 12 năm 2026'); settext(P(63),'TP. Hồ Chí Minh, ngày ... tháng 12 năm 2026')
    for i in (56,65):
        anchor=P(i)
        q=copy.deepcopy(anchor._p); anchor._p.addnext(q); q=Paragraph(q,d._body); settext(q,'Nguyễn Trần Hoàng Nhân'); q.paragraph_format.space_before=Pt(58); q.paragraph_format.alignment=A.CENTER
        for r in q.runs: r.italic=False; r.bold=True; r.font.size=Pt(13)
        z=copy.deepcopy(q._p); q._p.addnext(z); settext(Paragraph(z,d._body),'Nguyễn Nhựt Khang')
        if i==65: drop+=[66,67,68]
    settext(P(60),P(60).text.replace('Tôi xin','Chúng tôi xin').replace('của riêng tôi','của riêng chúng tôi').replace('TS. Nguyễn Văn A',GV).replace('chính tác giả','chính nhóm tác giả'))
    settext(P(62),P(62).text.replace('nào tôi xin','nào, chúng tôi xin').replace('của mình','của mình').replace('do tôi gây','do chúng tôi gây'))
    for i in (54,55,56,63,64,65):
        f=P(i).paragraph_format; f.left_indent=Cm(6.3); f.right_indent=f.first_line_indent=Cm(0); f.alignment=A.CENTER
        for r in P(i).runs: r.font.size=Pt(13); r.bold=False
    for q in d.paragraphs:
        if q.text in('Nguyễn Trần Hoàng Nhân','Nguyễn Nhựt Khang'): q.paragraph_format.left_indent=Cm(6.3); q.paragraph_format.right_indent=q.paragraph_format.first_line_indent=Cm(0)
    # tóm tắt, abstract
    settext(P(71),TITLE); settext(P(80),TITLE_EN)
    for i,k in ((74,'tomtat'),(83,'abstract')):
        for t in SEC[k]: runs(P(i).insert_paragraph_before('',style='Nội dung văn bản'),t)
    for i in (71,80): P(i).paragraph_format.line_spacing=1.15; P(i).paragraph_format.space_after=Pt(6)
    drop+=[73,74,75,76,77,78,82,83,84,85]
    # mục lục và danh mục, là trường của Word có sẵn kết quả
    heads=[('DANH MỤC HÌNH VẼ',1,'_dmh'),('DANH MỤC BẢNG BIỂU',1,'_dmb'),('DANH MỤC CÁC CHỮ VIẾT TẮT',1,'_dmv')]; figs=[]; tabs=[]
    for k,b in enumerate(B):
        if b[0]=='h1': heads.append((b[2]+b[1],1,f'_m{k}'))
        elif b[0]=='h1x': heads.append((b[1],1,f'_m{k}'))
        elif b[0]=='refs': heads.append(('TÀI LIỆU THAM KHẢO',1,f'_m{k}'))
        elif b[0] in('h2','h3'): heads.append((b[2]+' '+b[1],int(b[0][1]),f'_m{k}'))
        elif b[0]=='fig': figs.append((f'Hình {b[4]}: {b[2]}',4,f'_m{k}'))
        elif b[0]=='tab': tabs.append((f'Bảng {b[4]}: {b[1]}',4,f'_m{k}'))
    def toc(at,items,instr):
        for n,(t,lv,bm) in enumerate(items):
            p=P(at).insert_paragraph_before('',style='table of figures' if lv==4 else f'toc {lv}'); pf=p.paragraph_format
            ts=E('w:tabs')
            for v,pos,ld in (('clear','1560',0),('clear','567',0),('right','8787',1)):
                x=E('w:tab'); x.set(qn('w:val'),v)
                if ld: x.set(qn('w:leader'),'dot')
                x.set(qn('w:pos'),pos); ts.append(x)
            p._p.get_or_add_pPr().append(ts); pr=p._p.pPr; pr.remove(ts); pr.insert(1,ts)
            pf.left_indent=Cm({1:0,2:.6,3:1.2,4:0}[lv]); pf.right_indent=Cm(1) ; pf.line_spacing=1.25 if lv!=4 else 1.15; pf.space_after=Pt(0 if lv!=4 else 4)
            x=p._p.pPr.find(qn('w:ind')); 
            if n==0: fld(p,'begin'); fld(p,'instr',instr); fld(p,'separate')
            h=E('w:hyperlink'); h.set(qn('w:anchor'),bm); h.set(qn('w:history'),'1')
            k0=len(p._p); p.add_run(t); p.add_run('\t'); field(p,f' PAGEREF {bm} \\h ',str(pages.get(t,'0')))
            mv=list(p._p)[k0:]; p._p.append(h)
            for m in mv: h.append(m)
            if n==len(items)-1: fld(p,'end')
            pf.right_indent=Cm(0)
    toc(88,heads,' TOC \\o "1-3" \\h \\z \\u '); toc(111,figs,' TOC \\h \\z \\c "Hình" '); toc(115,tabs,' TOC \\h \\z \\c "Bảng" ')
    drop+=list(range(88,109))+[111,112,115,116]
    for i,bm in ((110,'_dmh'),(114,'_dmb'),(118,'_dmv')): bookmark(P(i),bm)
    for i in (50,58,59,71,72,80,81,87): P(i).paragraph_format.keep_with_next=True
    t=docx.table.Table(el[120],d._body); row=t.rows[0]._tr
    for k,l in enumerate(SEC['viettat']):
        a,b=l.split('|'); r=copy.deepcopy(row); t._tbl.append(r); c=t.rows[-1].cells
        for cell,x in zip(c,(a,b)):
            for q in cell.paragraphs[1:]: q._p.getparent().remove(q._p)
            q=cell.paragraphs[0]
            for z in list(q._p):
                if z.tag!=qn('w:pPr'): q._p.remove(z)
            q.add_run(x).font.size=Pt(13); q.paragraph_format.line_spacing=1.3
    for r in t.rows[:len(t.rows)-len(SEC['viettat'])]: t._tbl.remove(r._tr)
    for x in list(el[109].iter(qn('w:fldChar'))): x.getparent().remove(x)   # dấu kết thúc mục lục cũ của mẫu
    for i in drop+list(range(123,170)): body.remove(el[i])
    # nội dung
    end=el[170]; add=lambda style='Nội dung văn bản':(lambda p:(end.addprevious(p._p),p)[1])(d.add_paragraph(style=style))
    def caption(kind,n,t,k):
        p=add('Caption'); pf=p.paragraph_format; pf.line_spacing=1.15; pf.alignment=A.CENTER
        if live:
            p.add_run(kind+' ')
            if n[0].isdigit(): field(p,' STYLEREF 1 \\s ',n.split('.')[0]); p.add_run('.'); field(p,f' SEQ {kind} \\* ARABIC \\s 1 ',n.split('.')[1]); p.add_run(': '+t)
            else: p.add_run(n.split('.')[0]+'.'); field(p,f' SEQ {kind} \\* ARABIC \\s 1 ',n.split('.')[1]); p.add_run(': '+t)
        else: p.add_run(f'{kind} {n}: {t}')
        bookmark(p,f'_m{k}'); return p
    for k,b in enumerate(B):
        nxt=B[k+1][0] if k+1<len(B) else ''
        if b[0] in('h1','h1x','refs'):
            p=add('Heading 1'); p.add_run({'h1':b[1] if len(b)>1 else '','h1x':b[1] if len(b)>1 else '','refs':'TÀI LIỆU THAM KHẢO'}[b[0]])
            p.paragraph_format.page_break_before=True; p.paragraph_format.keep_with_next=True; p.paragraph_format.space_after=Pt(6)
            if b[0]!='h1': nonum(p); p.alignment=A.CENTER
            bookmark(p,f'_m{k}')
            if b[0]=='refs':
                q=add(); q.add_run('Tiếng Anh').bold=True; q.paragraph_format.first_line_indent=Cm(0); q.paragraph_format.keep_with_next=True
                for t in SEC['thamkhao']:
                    q=add(); runs(q,t); f=q.paragraph_format; f.left_indent=Cm(1.27); f.first_line_indent=Cm(-1.27); f.alignment=A.LEFT; f.line_spacing=1.3; f.space_after=Pt(4)
        elif b[0] in('h2','h3'):
            p=add('Heading '+b[0][1]); p.add_run(b[1]); f=p.paragraph_format; f.keep_with_next=True; f.space_before=Pt(8 if b[0]=='h2' else 4); bookmark(p,f'_m{k}')
        elif b[0]=='p':
            p=add(); runs(p,b[1]); p.paragraph_format.widow_control=True
            if nxt in('li','eq','code'): p.paragraph_format.keep_with_next=True
        elif b[0]=='li':
            p=add(); f=p.paragraph_format; f.left_indent=Cm(1.27); f.first_line_indent=Cm(-.6); f.widow_control=True; f.tab_stops.add_tab_stop(Cm(1.27)); p.add_run('•\t'); runs(p,b[1])
        elif b[0]=='code':
            p=add(); r=p.add_run(b[1]); r.font.name='Courier New'; r.font.size=Pt(10.5); f=p.paragraph_format; f.left_indent=Cm(.6); f.first_line_indent=Cm(0); f.line_spacing=1.1; f.alignment=A.LEFT; f.space_after=Pt(0 if nxt=='code' else 8)
        elif b[0]=='eq':
            p=add(); f=p.paragraph_format; f.first_line_indent=Cm(0); f.alignment=A.LEFT; f.tab_stops.add_tab_stop(Cm(W/2),docx.enum.text.WD_TAB_ALIGNMENT.CENTER); f.tab_stops.add_tab_stop(Cm(W),docx.enum.text.WD_TAB_ALIGNMENT.RIGHT); f.space_before=f.space_after=Pt(3)
            p.add_run('\t'); p._p.append(parse_xml(f'<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" {nsdecls("w")}>{EQ[b[1]]}</m:oMath>')); p.add_run('\t'+b[2])
        elif b[0]=='fig':
            p=add(); f=p.paragraph_format; f.first_line_indent=Cm(0); f.alignment=A.CENTER; f.keep_with_next=True; f.line_spacing=1; f.space_before=Pt(6); f.space_after=Pt(3)
            sh=p.add_run().add_picture(str(R/f'img/{b[1]}.png'),width=Cm(b[3])); sh._inline.docPr.set('descr',b[2]); sh._inline.docPr.set('name','Hình '+b[4])
            caption('Hình',b[4],b[2],k).paragraph_format.space_after=Pt(10)
        elif b[0]=='tab':
            c=caption('Bảng',b[4],b[1],k).paragraph_format; c.keep_with_next=True; c.space_before=Pt(6); c.space_after=Pt(4)
            rows=b[3]; n=len(rows[0]); assert all(len(r)==n for r in rows),b[1]; assert len(b[2])==n and abs(sum(b[2])-W)<.06,(b[1],sum(b[2]))
            t=d.add_table(len(rows),n); t.style='Table Grid'; t.autofit=False; t.alignment=1; end.addprevious(t._tbl)
            lay=t._tbl.tblPr
            mar=E('w:tblCellMar')
            for side,v in (('top',40),('left',85),('bottom',40),('right',85)): x=E('w:'+side); x.set(qn('w:w'),str(v)); x.set(qn('w:type'),'dxa'); mar.append(x)
            lk=lay.find(qn('w:tblLook')); lk.addprevious(mar) if lk is not None else lay.append(mar)
            for g,w in zip(t._tbl.tblGrid.findall(qn('w:gridCol')),b[2]): g.set(qn('w:w'),str(int(w*567)))
            for i,r in enumerate(rows):
                trp=t.rows[i]._tr.get_or_add_trPr(); trp.append(E('w:cantSplit'))
                if i==0: trp.append(E('w:tblHeader'))
                for j,x in enumerate(r):
                    c=t.cell(i,j); c.width=Cm(b[2][j]); c.vertical_alignment=1; p=c.paragraphs[0]; p.style=d.styles['Nội dung văn bản']; f=p.paragraph_format; f.first_line_indent=Cm(0); f.line_spacing=1.1
                    num=i>0 and j>0 and re.fullmatch(r'[\d.,;:%/*+−→ ]+( / [\d ]+)*|Trùng|\(.*\)',x); f.alignment=A.CENTER if i==0 or num else A.LEFT
                    if i<len(rows)-1 and len(rows)<=10: f.keep_with_next=True
                    runs(p,f'**{x}**' if i==0 else x,12)
            if nxt not in('h1','h1x','refs'):
                q=add(); q.paragraph_format.line_spacing=Pt(8); q.paragraph_format.first_line_indent=Cm(0)
    cp=d.core_properties; cp.title='HeteroES: Phương pháp Evolution Strategies phân tán cho hậu huấn luyện mô hình ngôn ngữ trên hạ tầng GPU không đồng nhất'; cp.author='Nguyễn Trần Hoàng Nhân; Nguyễn Nhựt Khang'; cp.comments=''; cp.keywords='Evolution Strategies; LLM; GPU'; cp.last_modified_by=''
    d.save(out)
    return heads,figs,tabs
def topdf(x,outdir): subprocess.run(['soffice','--headless','--convert-to','pdf','--outdir',str(outdir),str(x)],check=True,capture_output=True)
norm=lambda t:re.sub(r'\s+','',unicodedata.normalize('NFC',t))
rom=lambda n:''.join((['','x','xx','xxx'][n//10],['','i','ii','iii','iv','v','vi','vii','viii','ix'][n%10]))
def find(pdf,items):
    n=subprocess.run(['pdftotext','-layout',pdf,'-'],capture_output=True,text=True).stdout.split('\f')[:-1]; T=[norm(t) for t in n]
    first=max(i for i,t in enumerate(T) if norm('CHƯƠNG 1. MỞ ĐẦU VÀ TỔNG QUAN ĐỀ TÀI') in t and i<30)
    pg={}
    for t,lv,bm in items:
        if bm.startswith('_dm'): i=[i for i,x in enumerate(T[:first]) if x.replace('0','').find(norm(t))>=0 and not re.search(norm('MỤC LỤC'),x[:40])]; i=[j for j in i if norm(t) in T[j][:60]]; pg[t]=rom(i[0]-1) if i else '?'; continue
        k=[i for i,x in enumerate(T) if i>=first and norm(t) in x]; k0=k or [i for i,x in enumerate(T) if i>=first and norm(t)[:26] in x]
        pg[t]=k0[0]-first+1 if k0 else '?'
    return pg,len(T),first
if __name__=='__main__':
    B=parse(); w=R/'work'; pages={}
    for it in range(4):
        items=sum(build(B,pages,False,w/'bao-cao.docx'),[]); topdf(w/'bao-cao.docx',w); new,n,first=find(w/'bao-cao.pdf',items)
        print('lượt',it+1,'tổng trang',n,'nội dung bắt đầu ở trang PDF',first+1,[k for k,v in new.items() if v=='?'])
        if new==pages: break
        pages=new
    build(B,pages,True,R/f'files/{NAME}.docx'); shutil.copy(w/'bao-cao.pdf',R/f'files/{NAME}.pdf')
    import json; json.dump(pages,open(w/'pages.json','w'),ensure_ascii=False,indent=0)
