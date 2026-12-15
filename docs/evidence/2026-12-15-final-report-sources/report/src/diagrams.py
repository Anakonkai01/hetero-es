import matplotlib; matplotlib.use('Agg')
from figures import plt,save,FancyBboxPatch,vn
def box(ax,x,y,w,h,t,b,fc,ec,fs=8.4):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size=.1',fc=fc,ec=ec,lw=1))
    ax.text(x+w/2,y+h-.2,t,ha='center',va='top',fontweight='bold',fontsize=fs+.8); ax.text(x+w/2,y+h-.62,b,ha='center',va='top',fontsize=fs,linespacing=1.35)
G,B,O,N=('#eef6ef','#3f8a56'),('#eef3fb','#3567b5'),('#fff4ec','#cf6a2a'),('#f5f5f5','#777')
def arrow(ax,a,b,t='',xy=None,st='->',ha='left'):
    ax.annotate('',b,a,arrowprops=dict(arrowstyle=st,color='#444',lw=1.1,shrinkA=2,shrinkB=2))
    if t: ax.text(*xy,t,fontsize=8,color='#333',ha=ha,va='center')
def arch():
    f,ax=plt.subplots(figsize=(6.1,4.15)); ax.axis('off'); ax.set(xlim=(0,10),ylim=(0,6.9))
    box(ax,.05,5.15,2.5,1.6,'Người nghiên cứu','Trình duyệt web\nhoặc notebook',*N)
    box(ax,4.1,5.0,4.6,1.8,'Lab Server','Tài khoản, duyệt máy, hàng đợi,\nđiểm lưu, kết quả (chạy trên CPU)',*B)
    box(ax,2.7,2.65,4.9,1.6,'Coordinator','Giao việc, chấm câu trả lời, tính hệ số,\nghi sổ cái, chốt bước cập nhật',*G)
    for k,(t,b) in enumerate([('Worker 1','RTX 5070 Ti\nLinux'),('Worker 2','RTX 3060\nWindows'),('Worker 3','RTX 3060\nWSL2')]): box(ax,.2+3.35*k,.05,2.9,1.4,t,b,*O)
    arrow(ax,(2.55,5.95),(4.1,5.95),'HTTPS',(3.32,6.17),'<->','center')
    arrow(ax,(5.3,5.0),(5.3,4.25),'cấu hình, trạng thái, điểm lưu',(5.45,4.62),'<->')
    for k in range(3): arrow(ax,(4.0+1.15*k,2.65),(1.65+3.35*k,1.45),st='<->')
    ax.text(.1,2.2,'xin việc, gửi câu trả lời,\nnhận bản ghi cập nhật',fontsize=8,color='#333',va='center'); save(f,'arch')
def six():
    import numpy as np
    from matplotlib.patches import Rectangle, Circle, Polygon
    from matplotlib.colors import LinearSegmentedColormap
    f,ax=plt.subplots(figsize=(6.1,5.5)); ax.axis('off'); ax.set(xlim=(0,30.5),ylim=(0,27.5)); ax.set_aspect('equal')
    cm=LinearSegmentedColormap.from_list('m',['#3567b5','#f4f4f4','#cf6a2a']); INK='#191919'; MUT='#444'
    seeds=[11,27,58,93]; n=4; g=np.random.default_rng(3); th=g.normal(0,.8,(n,n))
    eps=[np.random.default_rng(s).normal(0,1,(n,n)) for s in seeds]; R=np.array([.75,.25,.5,.5]); z=(R-R.mean())/R.std()
    new=th+.9/4*sum(a*b for a,b in zip(z,eps))
    def T(x,y,s,fs=8,**k): ax.text(x,y,s,**{'ha':'center','va':'center','fontsize':fs,'color':INK,**k})
    def grid(x,y,m,c=.5,ec='white',box='#777'):
        for i in range(n):
            for j in range(n): ax.add_patch(Rectangle((x+j*c,y+(n-1-i)*c),c,c,fc=cm(np.clip(m[i,j]/4+.5,0,1)),ec=ec,lw=.5))
        ax.add_patch(Rectangle((x,y),n*c,n*c,fc='none',ec=box,lw=.8))
    def panel(k,x,y,t,who,c):
        ax.add_patch(FancyBboxPatch((x,y),9.4,12.3,boxstyle='round,pad=0,rounding_size=.35',fc='white',ec='#c9c9c9',lw=.9))
        ax.add_patch(Circle((x+.95,y+11.35),.6,fc=c[1],ec='none')); T(x+.95,y+11.32,str(k),9,color='white',fontweight='bold')
        T(x+1.85,y+11.35,t,9.2,ha='left',fontweight='bold')
        ax.add_patch(FancyBboxPatch((x+.35,y+.3),8.7,.95,boxstyle='round,pad=0,rounding_size=.2',fc=c[0],ec='none')); T(x+4.7,y+.76,who,7.6,color=c[1],fontweight='bold')
    def gpu(x,y,name,big,c=O):
        w=3.4; h=1.7
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size=.18',fc=c[0],ec=c[1],lw=1))
        for q in ([.85,2.1] if big else [.85]): ax.add_patch(Circle((x+q,y+h/2),.52,fc='white',ec=c[1],lw=.9)); ax.add_patch(Circle((x+q,y+h/2),.14,fc=c[1],ec='none'))
        for q in range(4): ax.add_patch(Rectangle((x+.4+q*.35,y-.2),.22,.2,fc=c[1],ec='none'))
        T(x+w/2,y-.75,name,7.4,color=MUT)
    def chip(x,y,s,w=1.75,fc='#eef6ef',ec='#3f8a56',ls='-'):
        ax.add_patch(FancyBboxPatch((x,y),w,.95,boxstyle='round,pad=0,rounding_size=.2',fc=fc,ec=ec,lw=.9,ls=ls)); T(x+w/2,y+.46,s,7.8)
    def ar(a,b,c='#444',**k): ax.annotate('',b,a,arrowprops=dict(arrowstyle='-|>',color=c,lw=1.1,shrinkA=1,shrinkB=1,mutation_scale=8,**k))
    X=[.1,10.55,21.0]; Y=[14.9,.3]
    # 1
    x,y=X[0],Y[0]; panel(1,x,y,'Mở thế hệ','Coordinator',G)
    grid(x+.9,y+5.6,th,.75); T(x+2.4,y+9.35,'Mô hình',8); T(x+2.4,y+4.9,'mã băm 5e1…',7.2,color=MUT)
    T(x+6.9,y+9.35,'4 seed',8)
    for k,s in enumerate(seeds): chip(x+6.0,y+7.75-1.25*k,str(s))
    T(x+4.7,y+2.55,'Mỗi seed là một biến thể.\nMọi biến thể dùng chung\nmột lô câu hỏi.',7.6,color=MUT,linespacing=1.3)
    # 2
    x,y=X[1],Y[0]; panel(2,x,y,'Giao việc','Coordinator',G)
    for k,s in enumerate(seeds): chip(x+.55+2.1*k,y+8.9,str(s),fc='#eef6ef' if k<2 else 'white',ls='-' if k<2 else (0,(3,2)))
    gpu(x+.8,y+4.5,'GPU mạnh',True); gpu(x+5.3,y+4.5,'GPU yếu',False)
    ar((x+1.45,y+8.85),(x+2.3,y+6.35)); ar((x+3.55,y+8.85),(x+6.8,y+6.35)); T(x+7.0,y+8.25,'chờ máy rảnh',7.2,color=MUT)
    T(x+4.7,y+2.1,'Máy nào rảnh thì xin việc.\nMỗi việc có thời hạn.',7.6,color=MUT,linespacing=1.3)
    # 3
    x,y=X[2],Y[0]; panel(3,x,y,'Sinh câu trả lời','Từng worker',O)
    grid(x+.5,y+7.3,th); T(x+3.0,y+8.3,'+',11); grid(x+3.5,y+7.3,eps[0]); T(x+6.1,y+8.3,'=',11); grid(x+6.8,y+7.3,th+.6*eps[0],box='#cf6a2a')
    T(x+1.5,y+9.85,'mô hình',7.4); T(x+4.5,y+9.85,'nhiễu 11',7.4); T(x+7.8,y+9.85,'biến thể',7.4)
    ar((x+7.8,y+7.2),(x+7.8,y+5.95))
    ax.add_patch(FancyBboxPatch((x+.6,y+3.4),8.1,2.4,boxstyle='round,pad=0,rounding_size=.3',fc='#fff8f2',ec='#cf6a2a',lw=.9))
    T(x+1.0,y+5.05,'Dùng 3, 5, 7 tạo ra 22',7.4,ha='left'); T(x+1.0,y+4.05,'→  3 × 5 + 7',7.4,ha='left',fontweight='bold')
    T(x+4.7,y+2.1,'Xong thì khôi phục\nmô hình ban đầu.',7.6,color=MUT,linespacing=1.3)
    # 4
    x,y=X[2],Y[1]; panel(4,x,y,'Chấm điểm','Coordinator',G)
    for k,(s,v) in enumerate(zip(seeds,R)):
        yy=y+8.6-1.55*k; chip(x+.5,yy,str(s))
        for q in range(4):
            ok=q<round(v*4); cx=x+3.1+q*1.05; ax.add_patch(Circle((cx,yy+.47),.4,fc='#3f8a56' if ok else 'white',ec='#3f8a56' if ok else '#b02a2a',lw=1))
            if ok: ax.plot([cx-.18,cx-.04,cx+.2],[yy+.47,yy+.3,yy+.65],color='white',lw=1.2)
            else: ax.plot([cx-.15,cx+.15],[yy+.32,yy+.62],color='#b02a2a',lw=1); ax.plot([cx-.15,cx+.15],[yy+.62,yy+.32],color='#b02a2a',lw=1)
        T(x+8.0,yy+.46,vn(v,2),8.4,fontweight='bold')
    T(x+4.7,y+2.5,'Worker gửi văn bản về.\nMỗi dòng là một biến thể.',7.6,color=MUT,linespacing=1.3)
    # 5
    x,y=X[1],Y[1]; panel(5,x,y,'Ghi sổ cái','Coordinator',G)
    x0=x+.9; ax.add_patch(Rectangle((x0,y+3.5),7.6,6.9,fc='#fbfdfb',ec='#3f8a56',lw=1)); ax.add_patch(Rectangle((x0,y+9.2),7.6,1.2,fc='#dcebdf',ec='#3f8a56',lw=1))
    for cx,t in((1.2,'Seed'),(3.6,'Điểm'),(6.2,'Hệ số')): T(x0+cx,y+9.8,t,7.8,fontweight='bold')
    for k,(s,v,c) in enumerate(zip(seeds,R,z)):
        yy=y+8.5-1.45*k; T(x0+1.2,yy,str(s)); T(x0+3.6,yy,vn(v,2)); T(x0+6.2,yy,('+' if c>.01 else '−' if c<-.01 else '')+vn(abs(c),1) if abs(c)>.01 else '0',8,color='#b8480f' if c>.01 else '#2a57a0' if c<-.01 else MUT,fontweight='bold')
        if k: ax.plot([x0,x0+7.6],[yy+.72]*2,color='#d5e3d8',lw=.7)
    T(x+4.7,y+2.3,'Bản ghi khoảng 1,9 KB.\nGhi xong mới đổi mô hình.',7.4,color=MUT,linespacing=1.3)
    # 6
    x,y=X[0],Y[1]; panel(6,x,y,'Cập nhật','Mọi máy, tự tính',B)
    for k,nm in enumerate(('Máy A','Máy B')):
        yy=y+7.55-3.35*k; T(x+.45,yy+2.45,nm,7.4,ha='left',color=MUT); grid(x+.5,yy,th); ax.add_patch(Rectangle((x+3.15,yy+.45),1.1,1.15,fc='#dcebdf',ec='#3f8a56',lw=.9))
        for q in (.75,1.02,1.29): ax.plot([x+3.35,x+4.05],[yy+q]*2,color='#3f8a56',lw=.9)
        T(x+2.82,yy+1,'+',9); ar((x+4.35,yy+1),(x+5.2,yy+1)); grid(x+5.35,yy,new,box='#3567b5'); T(x+8.3,yy+1,'9c4…',7.3,fontweight='bold',color='#2a57a0')
    T(x+8.35,y+6.95,'trùng',7.2,color='#3f8a56',fontweight='bold'); ar((x+8.35,y+7.4),(x+8.35,y+8.15),c='#3f8a56'); ar((x+8.35,y+6.5),(x+8.35,y+5.75),c='#3f8a56')
    T(x+4.7,y+2.5,'Cùng mô hình cũ và bản ghi\nthì ra cùng mô hình mới.',7.4,color=MUT,linespacing=1.3)
    # nối
    for a,b in [((9.55,21),(10.5,21)),((20,21),(20.95,21)),((25.7,14.85),(25.7,12.65)),((20.95,6.4),(20,6.4)),((10.5,6.4),(9.55,6.4)),((4.8,12.65),(4.8,14.85))]:
        ax.annotate('',b,a,arrowprops=dict(arrowstyle='-|>',color='#222',lw=1.8,shrinkA=0,shrinkB=0,mutation_scale=12))
    T(5.3,13.72,'thế hệ tiếp theo',7.8,ha='left',color=MUT); T(26.2,13.72,'văn bản',7.8,ha='left',color=MUT); save(f,'six')
if __name__=='__main__': arch(); six()
def view():
    f,ax=plt.subplots(figsize=(6.1,2.55)); ax.axis('off'); ax.set(xlim=(0,10),ylim=(0,4.2))
    ax.text(1.75,4.0,'Tên tham số trong mô hình gốc',ha='center',fontsize=9.2,fontweight='bold'); ax.text(8.2,4.0,'Vùng nhớ của vLLM',ha='center',fontsize=9.2,fontweight='bold')
    for y,a,b,t,c in [(2.75,'q_proj, k_proj, v_proj','qkv_proj (đã gộp)','khung nhìn, không chép',O),(1.45,'gate_proj, up_proj','gate_up_proj (đã gộp)','khung nhìn, không chép',O),(.15,'Tensor nhỏ, bản FP16','Cùng tensor, bản FP32','chép trước mỗi lần sinh',B)]:
        for x,w,s in((.05,3.4,a),(6.45,3.5,b)):
            ax.add_patch(FancyBboxPatch((x,y),w,.85,boxstyle='round,pad=0,rounding_size=.1',fc=c[0],ec=c[1],lw=1)); ax.text(x+w/2,y+.42,s,ha='center',va='center',fontsize=9)
        arrow(ax,(3.45,y+.42),(6.45,y+.42)); ax.text(4.95,y+.6,t,ha='center',fontsize=8.2,color='#333')
    save(f,'view')
if __name__=='__main__': view()
