"""Sơ đồ của chương 3 và 4. Đơn vị trục là cm trên trang giấy (rộng 15,5). save() báo lỗi nếu chữ tràn khung hoặc đè nhau."""
import matplotlib; matplotlib.use('Agg')
import numpy as np
from figures import plt,FancyBboxPatch,vn
from matplotlib.patches import Rectangle,Circle,Polygon
W=15.5; INK,MUT='#191919','#4a4a4a'
XANH,LAM,CAM,XAM,DO,TRANG=('#eaf4ec','#3f8a56'),('#e9f0fb','#3567b5'),('#fff1e7','#cf6a2a'),('#f3f3f3','#8a8a8a'),('#fcebea','#b02a2a'),('#ffffff','#8a8a8a')
class S:
    def __init__(s,H):
        s.f,s.ax=plt.subplots(figsize=(6.1,6.1*H/W)); s.f.subplots_adjust(0,0,1,1); s.ax.axis('off'); s.ax.set(xlim=(0,W),ylim=(0,H)); s.H=H; s.t=[]
    def T(s,x,y,t,fs=8,box=None,**k):
        o=s.ax.text(x,y,t,**{'ha':'center','va':'center','fontsize':fs,'color':INK,'linespacing':1.28,'zorder':5,**k}); s.t.append((o,box or (0,0,W,s.H))); return o
    def R(s,x,y,w,h,c=TRANG,title=None,body=None,fs=8,tfs=None,ls='-',r=.14,lw=1,z=2,va='center'):
        s.ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={r}',fc=c[0],ec=c[1],lw=lw,ls=ls,zorder=z)); b=(x,y,x+w,y+h); tfs=tfs or fs+.6
        if title and body:
            n=body.count('\n')+1; m=title.count('\n')+1; lt,lb=.44*m*tfs/8.6,.38*n*fs/8; top=y+h/2+(lt+lb+.08)/2 if va=='center' else y+h-.16
            s.T(x+w/2,top-lt/2,title,tfs,b,fontweight='bold'); s.T(x+w/2,top-lt-.08-lb/2,body,fs,b,color=MUT)
        elif title: s.T(x+w/2,y+h/2,title,tfs,b,fontweight='bold')
        elif body: s.T(x+w/2,y+h/2,body,fs,b)
    def A(s,p,q,t=None,at=None,c='#444',st='-|>',ls='-',lw=1.2,fs=7.6,cs=None,tc=None,**k):
        s.ax.annotate('',q,p,arrowprops=dict(arrowstyle=st,color=c,lw=lw,ls=ls,shrinkA=0,shrinkB=0,mutation_scale=9,connectionstyle=cs),zorder=3)
        if t: s.T(*(at or ((p[0]+q[0])/2,(p[1]+q[1])/2+.2)),t,fs,color=tc or MUT,**k)
    def L(s,xs,ys,c='#444',lw=1.2,ls='-',z=3): s.ax.plot(xs,ys,color=c,lw=lw,ls=ls,zorder=z,solid_capstyle='round')
    def no(s,x,y,k,c=LAM,r=.24): s.ax.add_patch(Circle((x,y),r,fc=c[1],ec='white',lw=.8,zorder=6)); s.T(x,y-.015,str(k),8,color='white',fontweight='bold',zorder=7)
    def save(s,n):
        s.f.canvas.draw(); rd=s.f.canvas.get_renderer(); inv=s.ax.transData.inverted(); B=[]
        for o,b in s.t:
            e=o.get_window_extent(rd); (x0,y0),(x1,y1)=inv.transform([(e.x0,e.y0),(e.x1,e.y1)]); B.append((x0,y0,x1,y1,o.get_text()))
            if x0<b[0]-.0 or x1>b[2]+.0 or y0<b[1]-.02 or y1>b[3]+.02: print(f'  {n}: TRÀN KHUNG {o.get_text()!r} {x0-b[0]:.2f} {b[2]-x1:.2f} {y0-b[1]:.2f} {b[3]-y1:.2f}')
        for i in range(len(B)):
            for j in range(i):
                a,b=B[i],B[j]
                if min(a[2],b[2])-max(a[0],b[0])>.03 and min(a[3],b[3])-max(a[1],b[1])>.05: print(f'  {n}: ĐÈ CHỮ {a[4]!r} / {b[4]!r}')
        s.f.savefig(f'img/{n}.png',dpi=230,facecolor='white'); plt.close(s.f)
def mini(s,x,y,m,c=.22,ec='#777'):
    from matplotlib.colors import LinearSegmentedColormap
    cm=LinearSegmentedColormap.from_list('m',['#3567b5','#f4f4f4','#cf6a2a'])
    for i in range(3):
        for j in range(3): s.ax.add_patch(Rectangle((x+j*c,y+(2-i)*c),c,c,fc=cm(np.clip(m[i,j]/4+.5,0,1)),ec='white',lw=.4,zorder=4))
    s.ax.add_patch(Rectangle((x,y),3*c,3*c,fc='none',ec=ec,lw=.8,zorder=4))
def tep(s,x,y,c=XANH,w=.42,h=.54):
    s.ax.add_patch(Rectangle((x,y),w,h,fc=c[0],ec=c[1],lw=.9,zorder=4))
    for q in(.3,.5,.7): s.L([x+.08,x+w-.08],[y+h*q]*2,c[1],.8,z=5)

def arch():
    s=S(10.2)
    s.R(.05,6.75,15.4,3.4,('#f6f9fe','#c9d8ef'),lw=.8,z=1); s.T(.3,9.83,'PHẦN QUẢN LÝ (chỉ cần CPU)',7.6,ha='left',color=LAM[1],fontweight='bold')
    s.R(.05,.05,15.4,5.4,('#f8fbf8','#cfe2d3'),lw=.8,z=1); s.T(.3,.35,'PHẦN TÍNH TOÁN (cần GPU)',7.6,ha='left',color=XANH[1],fontweight='bold')
    s.R(.35,7.2,3.4,2.0,XAM,'Người nghiên cứu','gửi bằng notebook,\ntheo dõi trên web')
    s.R(5.6,7.0,9.6,2.5,LAM); s.T(10.4,9.18,'Lab Server',9,fontweight='bold')
    for k,(a,b) in enumerate([('Tài khoản','duyệt người\nvà máy'),('Hàng đợi','giữ chỗ GPU'),('Theo dõi','điểm, trạng\nthái máy'),('Kho lưu','điểm lưu,\ndữ liệu')]): s.R(5.85+2.32*k,7.2,2.15,1.6,TRANG,a,b,7.6)
    s.A((3.75,8.2),(5.6,8.2),'HTTPS',st='<|-|>')
    s.R(.35,.75,7.3,4.45,TRANG,ls='-'); s.T(4.0,.98,'Máy 1: RTX 5070 Ti, Linux',8,fontweight='bold')
    s.R(.6,4.05,6.8,.85,XAM,None,'Agent: nhận lệnh, bật và tắt chương trình')
    s.R(.6,1.4,2.35,2.2,CAM,'Worker A','sinh câu\ntrả lời'); s.R(3.6,1.4,3.8,2.2,XANH,'Coordinator','giao việc, chấm điểm,\ncập nhật, giữ sổ cái')
    for k,(t,g) in enumerate([('Máy 2','Windows'),('Máy 3','WSL2')]):
        x=8.75+3.45*k; s.R(x,.75,3.2,4.45,TRANG); s.T(x+1.6,1.0,f'{t}: {g}',8,(x,.75,x+3.2,5.2),fontweight='bold'); s.R(x+.25,4.05,2.7,.85,XAM,None,'Agent'); s.R(x+.25,1.9,2.7,1.7,CAM,f'Worker {"BC"[k]}','RTX 3060\nsinh câu trả lời',7.8)
    s.A((2.95,2.5),(3.6,2.5),c=CAM[1],st='<|-|>'); s.A((9.0,2.9),(7.4,2.9),c=CAM[1],st='<|-|>')
    s.L([13.8,13.8,8.2,8.2],[1.9,1.6,1.6,2.1],CAM[1]); s.A((8.2,2.1),(7.4,2.1),c=CAM[1]); s.A((13.8,1.6),(13.8,1.9),c=CAM[1])
    for x in(6.6,10.35,13.8): s.A((x,4.9),(x,7.0),c='#777',ls=(0,(4,2)))
    s.L([.75,1.4],[6.25,6.25],'#777',1.3,(0,(4,2))); s.T(1.55,6.25,'báo trạng thái, hỏi lệnh',7.6,ha='left',color=MUT); s.L([.75,1.4],[5.8,5.8],CAM[1],1.3); s.T(1.55,5.8,'xin việc, gửi câu trả lời, lấy bản ghi',7.6,ha='left',color=MUT,va='center')
    s.save('arch')

def noise(v=None):
    s=S(6.4); y=3.0; h=2.6
    raw=[3512401963,1066812754,2210987345]
    P=[('Địa chỉ','Seed 11\nma trận số 0\nđoạn số 3',2.35),('Băm SHA-256','128 bit đầu\nlàm hạt giống',2.5),('PCG64','dãy số nguyên\n{}\n{}\n…',2.75),('Tra bảng','',3.0),('Nhiễu FP16','{}\n{}\n…',2.2)]
    r,z=v; P[2]=(P[2][0],'dãy số nguyên\n'+'\n'.join(f'{int(q):,}'.replace(',','.') for q in r[:2])+'\n…',P[2][2]); P[4]=(P[4][0],'\n'.join(vn(float(q),3).replace('-','−') for q in z[:2])+'\n…',P[4][2])
    x=.1; gap=(15.3-sum(p[2] for p in P))/4
    for k,(t,b,w) in enumerate(P):
        s.R(x,y,w,h,[XAM,XANH,XANH,XANH,CAM][k],None if k==3 else t,None if k==3 else b)
        if k==3:
            s.T(x+w/2,y+h-.36,t,8.6,fontweight='bold'); q=np.linspace(-2.7,2.7,19); d=np.exp(-q*q/2)
            s.ax.bar(x+w/2+q*.46,d*1.25,.2,bottom=y+.55,color='#3f8a56',zorder=4); s.L([x+.2,x+w-.2],[y+.55]*2,'#777',.8); s.T(x+w/2,y+.28,'gần 0 xuất hiện nhiều',7.4,color=MUT)
        if k<4: s.A((x+w+.03,y+h/2),(x+w+gap-.03,y+h/2),lw=1.5)
        x+=w+gap
    s.L([2.9,2.9,10.9,10.9],[2.85,2.65,2.65,2.85],XANH[1],1); s.T(6.9,2.35,'Chỉ dùng số nguyên và bảng có sẵn, không có bước làm tròn',7.8,color=XANH[1],fontweight='bold')
    for k,t in enumerate(['RTX 5070 Ti','RTX 3060','CPU']): s.R(.6+3.3*k,.35,2.8,1.1,TRANG,t,'cùng nhiễu')
    s.A((10.3,.9),(11.2,.9),lw=1.5); s.R(11.2,.35,4.0,1.1,LAM,None,'Không cần gửi nhiễu,\nchỉ cần gửi seed'); s.save('noise')

def catchup():
    s=S(6.1); rng=np.random.default_rng(5); m=[rng.normal(0,.9,(3,3))]
    for _ in range(3): m.append(m[-1]+rng.normal(0,.55,(3,3)))
    X=[3.3,6.5,9.7,12.9]
    s.T(.1,5.05,'Coordinator',8.6,ha='left',fontweight='bold',color=XANH[1]); s.T(.1,1.0,'Worker B',8.6,ha='left',fontweight='bold',color=CAM[1])
    for k,x in enumerate(X):
        mini(s,x,4.6,m[k],.28); s.T(x+.42,5.78,f'Mô hình {k+4}',8)
        if k<3: s.A((x+.95,5.02),(X[k+1]-.1,5.02),lw=1.5); tep(s,x+1.75,5.15); s.T(x+1.95,4.72,f'bản ghi {k+4}',7.4,color=MUT)
    for k in range(3):
        x=X[k]; s.A((x+1.95,4.5),(x+1.95,1.75),c=LAM[1],ls=(0,(4,2)))
    s.R(6.15,2.65,4.6,.85,LAM,None,'B tải ba bản ghi còn thiếu',8,z=4); 
    for k,x in enumerate(X):
        mini(s,x,.6,m[k],.28,CAM[1]); s.T(x+.42,.28,f'Mô hình {k+4}',8)
        if k<3: s.A((x+.95,1.02),(X[k+1]-.1,1.02),lw=1.5,c=CAM[1]); tep(s,x+1.75,1.15)
    s.A((13.32,1.6),(13.32,4.45),c=XANH[1],st='<|-|>',lw=1.5); s.T(13.5,3.05,'mã băm\ntrùng nhau',7.8,ha='left',color=XANH[1],fontweight='bold')
    s.R(.1,2.45,2.9,1.2,XAM,None,'B tắt khi đang giữ\nmô hình 4'); s.A((1.6,2.4),(3.2,1.3),c='#777'); s.save('catchup')

def state():
    s=S(6.6); y=3.3; h=1.5
    s.R(.1,y,3.2,h,XAM,'Chờ','chưa có máy làm'); s.R(6.15,y,3.4,h,CAM,'Đang giữ','một máy đang làm'); s.R(12.1,y,3.3,h,XANH,'Đã ghi','có đúng một điểm')
    s.A((3.35,4.35),(6.1,4.35),'máy rảnh xin việc',(4.72,4.62),lw=1.6); s.A((9.6,4.05),(12.05,4.05),'gửi kết quả\nhợp lệ',(10.82,4.52),lw=1.6)
    s.A((7.2,y-.02),(2.2,y-.02),c=DO[1],cs='arc3,rad=-.32',lw=1.4); s.T(4.7,1.95,'quá 60 giây không có tín hiệu,\nhoặc worker báo lỗi',7.8,color=DO[1])
    s.A((7.1,y+h+.02),(8.6,y+h+.02),c=CAM[1],cs='arc3,rad=-1.1',lw=1.4); s.T(7.85,6.2,'báo "đang làm" mỗi 20 giây thì được gia hạn',7.8)
    s.A((1.0,y-.02),(1.0,1.25),c=DO[1],lw=1.4); s.R(.1,.2,5.4,1.0,DO,None,'Đã hỏng ba lần: dừng lần chạy, báo lỗi')
    s.A((13.75,y-.02),(13.75,1.25),c=XANH[1],lw=1.4); s.R(9.6,.2,5.8,1.0,LAM,None,'Đủ N biến thể: tính bước cập nhật'); s.save('state')

def ledger():
    s=S(9.4)
    def bang(x,y,w,ten,cot,hang,c,cw,to=()):
        rh=.5; n=len(hang); H=.56+rh*(n+1); s.ax.add_patch(Rectangle((x,y-H),w,H,fc='white',ec=c[1],lw=1,zorder=2)); s.ax.add_patch(Rectangle((x,y-.56),w,.56,fc=c[1],ec=c[1],lw=1,zorder=3)); s.T(x+.15,y-.28,ten,8,(x,y-.56,x+w,y),ha='left',color='white',fontweight='bold')
        s.ax.add_patch(Rectangle((x,y-.56-rh),w,rh,fc=c[0],ec='none',zorder=2.5))
        for i,r in enumerate([cot]+hang):
            q=x; yy=y-.56-rh*(i+.5)
            if i: s.L([x,x+w],[yy+rh/2]*2,'#d8d8d8',.6,z=3)
            for t,wi in zip(r,cw): s.T(q+wi/2,yy,t,7.4,(q,yy-rh/2,q+wi,yy+rh/2),fontweight='bold' if i==0 else 'normal',color=DO[1] if (i,r.index(t)) in to else INK); q+=wi
        return y-H
    bang(.1,9.2,6.2,'Thế hệ',['Thế hệ','Cấu hình','Mã mô hình gốc'],[['1','mã băm','c9118c8a…']],LAM,[1.5,2.0,2.7])
    bang(7.6,9.2,7.8,'Biến thể',['Thế hệ','Số','Seed','Trạng thái'],[['1','2','…3721928','Đã ghi']],LAM,[1.5,1.1,2.6,2.6])
    bang(.1,6.6,15.3,'Lần thử',['Biến thể','Lần','Máy','Giao lúc (giây)','Thời hạn (giây)','Kết thúc'],[['1 / 2','1','RTX 3060','0,0','60','hết hạn, không có kết quả'],['1 / 2','2','RTX 5070 Ti','60,1','60','có kết quả sau 1,1 giây']],CAM,[1.9,1.2,2.5,2.6,2.6,4.5],{(1,5)})
    bang(.1,3.8,6.2,'Kết quả (tối đa một dòng mỗi biến thể)',['Biến thể','Lần','Điểm'],[['1 / 2','2','0,0172']],XANH,[2.0,1.8,2.4])
    bang(7.6,3.8,7.8,'Bản ghi cập nhật (một dòng mỗi thế hệ)',['Thế hệ','Seed, hệ số','Mã mô hình mới'],[['1','20 seed, 20 hệ số','1e06547a…']],XANH,[1.6,2.8,3.4])
    s.A((6.35,8.4),(7.55,8.4),lw=1.3); s.T(6.95,8.66,'N dòng',7.4,color=MUT); s.L([11.5,11.5],[7.62,6.62]); s.A((11.5,7.0),(11.5,6.62)); s.T(11.7,7.12,'một hoặc nhiều lần thử',7.4,ha='left',color=MUT)
    s.A((3.2,4.5),(3.2,3.82)); s.T(3.4,4.17,'chỉ lần thành công',7.4,ha='left',color=MUT); s.A((6.35,3.0),(7.55,3.0),lw=1.3); s.T(6.95,3.26,'đủ N',7.4,color=MUT)
    for k,(a,b) in enumerate([('Câu trả lời','văn bản của biến thể'),('Chấm lại','máy nào, khớp hay không'),('Máy bị cách ly','lý do, thời điểm'),('Thành viên','vào, ra từ thế hệ nào')]): s.R(.1+3.88*k,.15,3.66,1.25,XAM,a,b,7.6)
    s.T(.1,1.72,'Các bảng khác:',7.8,ha='left',color=MUT); s.save('ledger')

def seq(s,ten,X,y0,y1):
    for (t,c),x in zip(ten,X): s.R(x-1.5,y0,3.0,.75,c,t); s.L([x,x],[y0,y1],'#b5b5b5',1.1,(0,(3,2)),z=1)
def lost():
    s=S(10.0); X=[2.0,7.6,13.2]; seq(s,[('Worker A',CAM),('Coordinator',XANH),('Worker B',CAM)],X,9.1,.1); a,c,b=X
    def m(y,p,q,t,col='#444',**k): s.A((p,y),(q,y),t,((p+q)/2,y+.23),c=col,fs=7.8,**k)
    s.ax.add_patch(Rectangle((b-.13,6.6),.26,1.6,fc='#f9bd98',ec=CAM[1],lw=.8,zorder=3))
    m(8.65,b-.05,c+.05,'xin việc'); m(8.2,c+.05,b-.15,'biến thể 2, thời hạn 60 giây'); m(7.4,b-.15,c+.05,'đang làm (gia hạn)')
    s.L([b-.32,b+.32],[6.28,6.82],DO[1],2.4,z=6); s.L([b-.32,b+.32],[6.82,6.28],DO[1],2.4,z=6); s.T(b+.3,5.95,'mất kết nối',7.8,color=DO[1],fontweight='bold')
    s.L([c+.5,c+.35,c+.35,c+.5],[7.4,7.4,4.95,4.95],DO[1],1.1); s.T(c+.55,5.75,'60 giây không\ncó tín hiệu',7.8,ha='left',color=DO[1])
    s.ax.add_patch(Rectangle((a-.13,5.3),.26,2.2,fc='#f9bd98',ec=CAM[1],lw=.8,zorder=3)); s.T(a+.3,6.4,'vẫn làm các\nbiến thể khác',7.8,ha='left',color=MUT)
    s.R(c-2.5,4.3,5.0,.62,DO,None,'Hết hạn: biến thể 2 trở về trạng thái chờ',7.5)
    m(3.85,a+.05,c-.05,'xin việc'); m(3.35,c-.05,a+.15,'biến thể 2, cùng seed, lần thử 2'); s.ax.add_patch(Rectangle((a-.13,2.75),.26,.6,fc='#f9bd98',ec=CAM[1],lw=.8,zorder=3)); m(2.75,a+.15,c-.05,'câu trả lời: được ghi')
    m(2.3,b-.05,c+.05,'kết nối lại, lấy bản ghi còn thiếu',LAM[1]); s.R(b-2.0,1.25,4.0,.7,LAM,None,'Dựng lại mô hình, so mã băm',7.6); m(.6,b-.05,c+.05,'xin việc như bình thường'); s.save('lost')

def accept():
    s=S(8.4); x,w,h=.1,7.4,1.15; Y=[6.1,4.3,2.5]; Q=['Đúng biến thể, đúng mô hình\nvà cấu hình đã giao?','Đúng lần thử mới nhất\nvà đúng mã bí mật?','Biến thể này đã có\nkết quả chưa?']
    s.R(x+1.6,7.6,4.2,.7,CAM,None,'Kết quả gửi về'); s.A((x+w/2,7.6),(x+w/2,Y[0]+h),lw=1.5)
    for k,(y,q) in enumerate(zip(Y,Q)):
        s.ax.add_patch(Polygon([(x,y+h/2),(x+.6,y+h),(x+w-.6,y+h),(x+w,y+h/2),(x+w-.6,y),(x+.6,y)],fc=LAM[0],ec=LAM[1],lw=1,zorder=2)); s.T(x+w/2,y+h/2,q,8.2,(x+.3,y,x+w-.3,y+h))
        s.A((x+w/2,y),(x+w/2,(Y+[1.15])[k+1]+(h if k<2 else 0)),'đúng' if k<2 else 'chưa có',(x+w/2+.2,y-.32),lw=1.5,ha='left')
    s.R(x+.7,.15,6.0,1.0,XANH,'Ghi kết quả','đóng lần thử trong cùng một giao dịch',7.6)
    s.A((x+w,Y[0]+h/2),(9.0,Y[0]+h/2),'sai',c=DO[1]); s.R(9.0,Y[0],6.4,h,DO,'Từ chối','không ghi gì vào sổ cái',7.6)
    s.A((x+w,Y[1]+h/2),(9.0,Y[1]+h/2),'sai',c=DO[1]); s.R(9.0,Y[1],6.4,h,DO,'Từ chối','biến thể đã giao cho máy khác',7.6)
    s.A((x+w,Y[2]+h/2),(9.0,Y[2]+h/2),'đã có'); s.R(9.0,2.5,6.4,h,XANH,'Giống kết quả đã ghi','trả lời "đã ghi trước đó", không ghi lại',7.6); s.R(9.0,.95,6.4,h,DO,'Khác kết quả đã ghi','giữ kết quả cũ, báo lỗi xung đột',7.6); s.L([8.4,8.4],[3.07,1.52]); s.A((8.4,1.52),(9.0,1.52)); s.save('accept')

def crash():
    s=S(6.9); P=['Thu đủ\nkết quả','Ghi bản ghi\nvào sổ cái','Cập nhật\nmô hình','Ghi mã băm\nmô hình mới','Lưu mô hình\nmới']; w=2.35; g=(15.3-5*w)/4; y=5.5
    for k,t in enumerate(P):
        x=.1+k*(w+g); s.R(x,y,w,1.15,[XAM,XANH,CAM,XANH,XANH][k],None,t,8)
        if k<4: s.A((x+w+.04,y+.57),(x+w+g-.04,y+.57),lw=1.5)
    D=[(.1+w*.5,'Dừng trước\nkhi có bản ghi','Giữ các kết quả\nđã có, chỉ làm\nbiến thể còn thiếu'),(.1+2*(w+g)+w*.0,'Dừng khi đã có\nbản ghi','Nạp mô hình cũ,\náp dụng lại\nbản ghi đã lưu'),(.1+3*(w+g)+w+g/2,'Dừng trước khi\nlưu xong mô hình','Áp dụng lại bản ghi\ntừ mô hình cũ,\nso với mã băm đã ghi'),(0,'Dừng sau khi\nlưu mô hình','Nạp mô hình mới,\nmở thế hệ\ntiếp theo')]
    bw=3.6; gg=(15.3-4*bw)/3; T=[.1+w/2,.1+2*(w+g)-g/2+.9,.1+3*(w+g)+w+g/2,15.4-w/2+.6]
    for k,(_,t,b) in enumerate(D):
        x=.1+k*(bw+gg); cx=x+bw/2; tx=T[k]; s.A((cx,3.9),(min(tx,15.1),5.38),c=DO[1],lw=1.3,ls=(0,(4,2))); s.R(x,2.75,bw,1.15,DO,None,t,8); s.A((cx,2.75),(cx,2.05),lw=1.5); s.R(x,.35,bw,1.7,LAM,None,b,8)
    s.T(2.3,4.6,'Nếu dừng ở đây',7.6,ha='left',color=DO[1],fontweight='bold'); s.save('crash')

def member():
    s=S(5.2); x0,w=2.2,3.3; G=['Thế hệ 5','Thế hệ 6','Thế hệ 7','Thế hệ 8']
    for k,t in enumerate(G): s.T(x0+w*(k+.5),4.85,t,8.2,fontweight='bold'); s.L([x0+w*k]*2,[.75,4.6],'#b5b5b5',1,(0,(3,2)),z=1)
    s.L([x0+4*w]*2,[.75,4.6],'#b5b5b5',1,(0,(3,2)),z=1)
    for k,(t,y) in enumerate([('Máy A',3.65),('Máy B',2.45),('Máy C',1.25)]): s.T(.1,y+.35,t,8.4,ha='left',fontweight='bold')
    s.R(x0+.08,3.65,4*w-.16,.7,CAM,None,'làm việc'); s.R(x0+.08,2.45,2*w-.16,.7,CAM,None,'làm việc'); s.R(x0+w+.08,1.25,3*w-.16,.7,CAM,None,'dựng lại mô hình, rồi làm việc')
    s.R(x0+2*w+.08,2.45,2*w-.16,.7,XAM,None,'đã rời đi, GPU được trả về',ls='--')
    s.A((x0+.5*w,.85),(x0+.5*w,1.5),c=LAM[1],lw=1.5); s.T(x0+.5*w,.5,'người dùng thêm máy C',7.8,color=LAM[1]); s.A((x0+1.6*w,3.5),(x0+1.6*w,3.18),c=DO[1],lw=1.5); s.T(x0+1.6*w-.2,3.4,'chủ máy B tắt đóng góp',7.4,ha='right',color=DO[1]); s.save('member')

def journey():
    s=S(11.6); s.f.set_size_inches(6.1,6.1*10.65/W); s.ax.set_ylim(.95,11.6); X=[.16,4.0,7.9,11.8]; w=3.6
    for x,t,c in zip(X,['Người nghiên cứu','Lab Server','Coordinator','Các worker'],[XAM,LAM,XANH,CAM]): s.ax.add_patch(Rectangle((x-.07,1.0),w+.07,10.5,fc=c[0],ec='none',alpha=.45,zorder=0)); s.T(x+w/2,11.2,t,9,fontweight='bold',color=c[1] if c!=XAM else INK)
    def b(k,y,n,t,c,h=1.2): s.R(X[k]+.12,y,w-.3,h,(('#ffffff',c[1])),None,t,7.8); s.no(X[k]+.12,y+h,n,c)
    b(0,9.5,1,'Chuẩn bị dữ liệu,\nhàm chấm, mô hình',XAM); b(1,9.5,2,'Kiểm tra các tệp,\nđưa vào hàng đợi',LAM); b(1,7.6,3,'Đủ máy thì giữ chỗ,\ngửi lệnh khởi động',LAM)
    b(2,7.6,4,'Kiểm tra đầu vào,\nmở sổ cái',XANH); b(3,7.6,4,'Tải mô hình gốc,\nso mã băm',CAM)
    s.R(8.02,4.0,7.2,2.85,('#ffffff','#777'),ls='--',z=1); s.no(8.02,6.85,5,XANH); s.T(11.62,6.5,'Lặp lại cho từng thế hệ',8.2,fontweight='bold')
    s.R(8.2,4.75,2.75,1.2,XANH,None,'giao việc, chấm,\ncập nhật',7.8); s.R(12.2,4.75,2.8,1.2,CAM,None,'sinh câu trả lời,\ntự cập nhật',7.8); s.A((10.97,5.6),(12.18,5.6)); s.A((12.18,5.1),(10.97,5.1)); s.T(11.6,4.35,'trao đổi trực tiếp, không qua Lab Server',7.4,color=MUT)
    b(1,4.75,6,'Cập nhật biểu đồ,\nlưu điểm lưu',LAM); b(0,4.75,6,'Theo dõi, có thể\ntạm dừng hoặc hủy',XAM); b(2,2.0,7,'Chấm mô hình tốt nhất\ntrên tập kiểm tra',XANH); b(3,2.0,7,'Dừng chương trình',CAM); b(1,2.0,8,'Lưu kết quả,\ntrả máy về danh sách',LAM); b(0,2.0,9,'Xem kết quả,\ntải mô hình',XAM)
    r=lambda k:X[k]+w-.18; l=lambda k:X[k]+.12
    s.A((r(0),10.1),(l(1),10.1)); s.A((X[1]+w/2,9.5),(X[1]+w/2,8.8)); s.A((r(1),8.2),(l(2),8.2)); s.L([X[1]+w/2,X[1]+w/2,X[3]+w/2],[7.6,7.2,7.2],'#444'); s.A((X[3]+w/2,7.2),(X[3]+w/2,7.6)); s.A((8.02,5.35),(r(1),5.35)); s.A((l(1),5.35),(r(0),5.35))
    s.A((X[2]+w/2,4.0),(X[2]+w/2,3.2)); s.A((X[3]+w/2,4.0),(X[3]+w/2,3.2)); s.A((l(2),2.6),(r(1),2.6)); s.A((l(1),2.6),(r(0),2.6))
    s.A((X[2]+w/2+.9,7.6),(X[2]+w/2+.9,6.85)); s.A((X[3]+w/2+.9,7.6),(X[3]+w/2+.9,6.85))
    s.T(7.75,1.42,'Khi thế hệ cuối cùng xong, worker và coordinator dừng hẳn rồi GPU mới được trả về.',7.8,color=MUT); s.save('journey')

def lab():
    s=S(8.6)
    for k,t in enumerate(['Trình duyệt','Notebook (thư viện Python)','Agent trên máy GPU']): s.R(.1+5.2*k,7.65,4.9,.8,XAM,None,t,8.4); s.A((2.55+5.2*k,7.65),(2.55+5.2*k,6.95),st='<|-|>')
    for y,h,t,d,I,c in [(5.2,1.75,'Lớp giao tiếp','HTTP, kiểm tra quyền',['Tài khoản','Thí nghiệm','Máy GPU','Lưu trữ','Theo dõi\ntrực tiếp'],LAM),(2.9,1.75,'Lớp nghiệp vụ','quy tắc',['Xếp hàng','Giữ chỗ\nGPU','Kiểm định\nmáy','Điểm lưu','Thông báo'],XANH)]:
        s.R(.1,y,15.3,h,c); s.T(.3,y+h/2+.22,t,8.8,ha='left',fontweight='bold'); s.T(.3,y+h/2-.27,d,7.6,ha='left',color=MUT)
        for k,i in enumerate(I): s.R(4.1+2.25*k,y+.3,2.08,h-.6,TRANG,None,i,8)
    s.A((7.75,5.2),(7.75,4.65),st='<|-|>'); s.A((7.75,2.9),(7.75,2.35),st='<|-|>'); s.R(.1,.3,15.3,2.05,CAM); s.T(.3,1.55,'Lớp dữ liệu',8.8,ha='left',fontweight='bold'); s.T(.3,1.06,'nơi duy nhất dùng SQL',7.6,ha='left',color=MUT)
    s.R(4.1,.6,5.4,1.45,TRANG,'Cơ sở dữ liệu SQLite','người dùng, máy, thí nghiệm,\nhàng đợi, việc giữ chỗ',7.6); s.R(9.8,.6,5.35,1.45,TRANG,'Kho tệp','điểm lưu, dữ liệu;\nmỗi tệp được gọi bằng mã băm',7.6); s.save('lab')

def runstate():
    s=S(6.7); w,h=2.55,1.0; y=3.5; g=(15.3-5*w)/4; X=[.1+k*(w+g) for k in range(5)]
    for x,t,c in zip(X,['Chờ','Khởi động','Đang chạy','Thu dọn','Hoàn tất'],[XAM,LAM,XANH,LAM,XANH]): s.R(x,y,w,h,c,t)
    for k in range(4): s.A((X[k]+w+.03,y+h/2),(X[k+1]-.03,y+h/2),lw=1.6)
    s.T(X[0]+w/2,y-.35,'ghi rõ lý do\nnếu thiếu máy',7.4,color=MUT,va='center'); s.T(X[1]+w/2,y-.35,'đã giữ chỗ\nmọi máy',7.4,color=MUT); s.T(X[3]+w/2,y-.35,'chờ chương trình\ndừng hẳn',7.4,color=MUT)
    cx=X[2]+w/2; s.R(X[1]+.4,5.5,w+.2,h,CAM,'Tạm dừng','đã trả GPU',7.4); s.A((cx-.6,y+h),(X[1]+w+.65,5.75),'người dùng\ntạm dừng',(X[2]+.75,5.2),ha='left'); s.L([X[1]+.4,X[0]+w/2],[6.0,6.0]); s.A((X[0]+w/2,6.0),(X[0]+w/2,y+h+.03)); s.T(X[0]+w/2+1.5,6.25,'chạy tiếp',7.6,color=MUT)
    s.R(X[2]-.3,1.2,w+.6,h,CAM,'Khôi phục','coordinator khởi động lại',7.2); s.A((cx-.5,y),(cx-.5,2.2)); s.A((cx+.5,2.2),(cx+.5,y)); s.T(cx-.65,2.6,'dừng\nđột ngột',7.4,ha='right',color=MUT); s.T(cx+.65,2.6,'lần đầu',7.4,ha='left',color=MUT)
    s.R(X[4]-.5,1.2,w+.5,h,DO,'Lỗi','kèm nguyên nhân',7.4); s.A((X[2]+w+.3,1.7),(X[4]-.5,1.7),'lỗi không xử lý được, hoặc dừng lần thứ hai',(X[3]+w/2-.05,1.0),fs=7.4,c=DO[1])
    s.R(.1,1.2,w+.5,h,XAM,'Đã hủy','',7.4) if 0 else s.R(.1,1.2,w+.9,h,XAM,None,'Đã hủy: người dùng\nhủy ở bất kỳ bước nào',7.4); s.T(7.75,.35,'Ở mọi trạng thái kết thúc, GPU chỉ được trả về sau khi các chương trình đã dừng.',7.8,color=MUT); s.save('runstate')

def enroll():
    s=S(5.6); D=[('Cài đặt','một lệnh,\nhoặc ứng dụng\nWindows',CAM),('Tự kiểm tra','chạy thử, so\nmã băm tham\nchiếu',CAM),('Ghép máy','mã dùng một\nlần, hết hạn\nsau 10 phút',CAM),('Duyệt','quản trị viên\nxem GPU và\nchủ máy',LAM),('Bật đóng góp','chủ máy tự\nquyết định khi\nnào bật',CAM),('Nhận việc','sau khi kiểm\nđịnh với\nmô hình',XANH)]; w=2.3; g=(15.3-6*w)/5
    for k,(t,b,c) in enumerate(D):
        x=.1+k*(w+g); s.R(x,2.35,w,2.5,c,t,b,7.6,8.2); s.no(x+w/2,4.95,k+1,c)
        if k<5: s.A((x+w+.02,3.6),(x+w+g-.02,3.6),lw=1.5)
    s.A((.1+w*1.5+g,2.35),(.1+w*1.5+g,1.45),c=DO[1]); s.R(.9,.35,4.4,1.1,DO,None,'Không khớp: không ghép được,\nmáy hiện nguyên nhân',7.6)
    x=.1+4*(w+g)+w/2; s.A((x,1.45),(x,2.35),st='<|-|>'); s.R(9.3,.35,6.1,1.1,XAM,None,'Tắt bất cứ lúc nào: máy rời lần chạy\nở đầu thế hệ kế tiếp',7.6)
    for k,(t,c) in enumerate([('chủ máy',CAM),('quản trị viên',LAM),('hệ thống',XANH)]): s.ax.add_patch(Rectangle((5.95,1.25-.42*k),.28,.28,fc=c[0],ec=c[1],lw=1)); s.T(6.4,1.39-.42*k,t,7.6,ha='left')
    s.save('enroll')

def ckpt():
    s=S(7.6); x0,w=.1,15.3/4
    for k,t in enumerate(['Thế hệ 1–10','Thế hệ 11–20','Thế hệ 21–30','…']): s.R(x0+k*w,6.5,w-.12,.75,XANH if k<3 else XAM,None,t,8.2,r=.05)
    for k in range(3): s.ax.add_patch(Circle((x0+(k+1)*w-.06,6.87),.2,fc=CAM[1],ec='white',lw=1,zorder=6))
    s.A((x0+w-.06,6.6),(2.6,5.6),c=CAM[1],lw=1.4)
    s.R(.1,3.3,4.9,2.3,CAM,'Điểm lưu','trọng số của mô hình\nbản sao sổ cái\ncấu hình và mã băm từng tệp',7.8); s.A((5.0,4.45),(6.5,4.45),lw=1.5); s.T(5.75,4.95,'tải lên\nmạng riêng',7.4,color=MUT)
    s.R(6.5,3.3,4.0,2.3,LAM,'Kho của lab','tính lại mã băm từng tệp,\nkhớp hết mới cho dùng,\ngiữ 3 bản gần nhất',7.8); s.R(11.5,3.3,3.9,2.3,XAM,None,'Trong lúc đó\nthế hệ tiếp theo\nvẫn đang chạy',7.8,ls='--')
    s.L([8.5,8.5],[3.3,2.6]); s.L([2.6,12.9],[2.6,2.6])
    for k,(t,b) in enumerate([('Chạy tiếp','sau khi tạm dừng'),('Lần chạy mới','từ kết quả cũ, hoặc khi\nmáy coordinator hỏng'),('Xuất mô hình','định dạng Hugging Face')]): x=.1+5.2*k; s.A((x+2.5,2.6),(x+2.5,1.8)); s.R(x,.25,4.9,1.55,XANH,t,b,7.8)
    s.save('ckpt')
def submit():
    s=S(11.2); X=[2.0,7.75,13.5]; seq(s,[('Notebook',XAM),('Lab Server',LAM),('Agent (máy GPU)',CAM)],X,10.35,.1); u,l,a=X
    def m(y,p,q,t,c='#444',ls='-'): d=.05 if q>p else -.05; s.A((p+d,y),(q-d,y),t,((p+q)/2,y+.23),c=c,fs=7.8,ls=ls)
    def k(y,t,c=LAM,x=l,w=4.5,h=.62): s.R(x-w/2,y,w,h,c,None,t,7.6)
    re=(0,(4,2))
    m(9.8,u,l,'khai báo mô hình, tải dữ liệu'); k(8.95,'1. Kiểm tra các tệp'); m(8.5,l,u,'mã của mô hình và dữ liệu','#777',re)
    m(7.85,u,l,'gửi cấu hình'); k(7.0,'2. Kiểm tra cấu hình và các máy'); m(6.55,l,u,'bản nháp, hoặc lỗi cụ thể','#777',re)
    m(5.9,u,l,'xác nhận chạy'); k(5.05,'3. Kiểm tra quyền, xếp hàng'); m(4.6,l,u,'mã lần chạy','#777',re)
    k(3.65,'4. Đủ máy thì giữ chỗ GPU'); m(3.2,a,l,'có lệnh mới không?',CAM[1]); m(2.65,l,a,'lệnh khởi động và cấu hình')
    k(1.75,'Tải tệp, so mã băm',CAM,a-.1,3.9); m(1.25,a,l,'trạng thái, điểm từng thế hệ',CAM[1]); m(.6,l,u,'tiến độ của lần chạy','#777',re); s.save('submit')

def leodoi():
    """Hình 2.1: một thế hệ ES nhìn như leo đồi. Các điểm và bước đi được tính đúng theo công thức (2.1)-(2.4) trên một mặt đồi tự chọn."""
    from matplotlib.colors import LinearSegmentedColormap
    cm=LinearSegmentedColormap.from_list('doi',['#f3f8f1','#cfe5cf','#8fc29b','#4d9563'])
    R=lambda x,y:.08+.84*np.exp(-((x-1.5)**2/5.2+(y-1.2)**2/3.8))+.10*np.exp(-((x+1.6)**2+(y-1.7)**2)/1.0)
    sig,al,N=.5,.75,8
    def chay(seed):
      rng=np.random.default_rng(seed); th=np.array([-1.2,-1.1]); P=[th]; D=[]
      for g in range(7):
        e=rng.normal(size=(N,2)); v=th+sig*e; r=R(v[:,0],v[:,1]); z=(r-r.mean())/r.std(); D.append((v,r,z,e)); th=th+al/N*(z[:,None]*e).sum(0); P.append(th)
      return np.array(P),D
    # chọn một dãy nhiễu dễ nhìn: điểm tăng đều, số biến thể cao và thấp gần bằng nhau, mọi điểm nằm trong khung
    for seed in range(20000):
        P,D=chay(seed); v,r,z,e=D[0]; q=R(P[:,0],P[:,1]); u=np.linalg.norm(v[:,None]-v[None],axis=-1)+9*np.eye(N)
        if np.all(np.diff(q)>.03) and q[-1]>.88 and 3<=(z>0).sum()<=4 and abs(v-P[0]).max()<1.0 and u.min()>.24 and np.linalg.norm(v-P[0],axis=1).min()>.25 and np.linalg.norm(P[1]-P[0])>.5: break
    else: raise SystemExit('không tìm được dãy nhiễu phù hợp')
    H=2.62; f=plt.figure(figsize=(6.1,H)); TOT,XAU='#d1601f','#3567b5'
    lim=1.12; X0,Y0=P[0]; gx,gy=np.meshgrid(np.linspace(X0-lim,X0+lim,120),np.linspace(Y0-lim,Y0+lim,120)); Z=R(gx,gy); w=1.62; h=w/6.1; hh=w/H
    def chung(x,t):
        a=f.add_axes([x,.275,h,hh]); a.contourf(gx,gy,Z,14,cmap=cm,zorder=0); a.contour(gx,gy,Z,9,colors='white',linewidths=.7,zorder=1); a.set(xlim=(X0-lim,X0+lim),ylim=(Y0-lim,Y0+lim),xticks=[],yticks=[],aspect='equal')
        for q in a.spines.values(): q.set(color='#8a8a8a',visible=True,linewidth=.8)
        a.set_title(t,fontsize=8.4,fontweight='bold',pad=5); return a
    a=chung(.005,'1. Thử quanh chỗ đứng'); b=chung(.005+h+.02,'2. Bước về phía cao hơn')
    for k in range(N):
        tot=z[k]>0; kw=dict(marker='^' if tot else 'v',s=44,c=TOT if tot else XAU,edgecolors='white',linewidths=.7,zorder=5)
        a.plot([X0,v[k,0]],[Y0,v[k,1]],color='#6b6b6b',lw=.7,ls=(0,(3,2)),zorder=3); a.scatter(*v[k],**kw); b.scatter(*v[k],**{**kw,'alpha':.45,'s':30})
    for q in (a,b): q.scatter(X0,Y0,s=48,c='#191919',edgecolors='white',linewidths=.8,zorder=6)
    b.annotate('',P[1],P[0],arrowprops=dict(arrowstyle='-|>',color='#191919',lw=2,shrinkA=3,shrinkB=0,mutation_scale=13),zorder=7)
    b.text(P[1][0]+.06,P[1][1]-.3,'mô hình\nmới',fontsize=7.8,ha='center',va='top',color=INK,zorder=8,linespacing=1.1)
    ax=f.add_axes([.55,-.02,.47,1.0],projection='3d',computed_zorder=False); gx,gy=np.meshgrid(np.linspace(-2.5,3.1,90),np.linspace(-2.3,3.0,90)); Z=R(gx,gy)
    ax.plot_surface(gx,gy,Z,cmap=cm,rcount=90,ccount=90,linewidth=0,antialiased=True,alpha=1,zorder=1,shade=False); ax.contour(gx,gy,Z,11,colors='white',linewidths=.6,zorder=2)
    zz=R(P[:,0],P[:,1])+.015; ax.plot(P[:,0],P[:,1],zz,color='#191919',lw=1.6,zorder=5); ax.scatter(P[:,0],P[:,1],zz,s=[34]+[20]*(len(P)-2)+[40],c=['#191919']*(len(P)-1)+[TOT],edgecolors='white',linewidths=.6,depthshade=False,zorder=6)
    ax.view_init(38,-112); ax.set_axis_off(); ax.set_box_aspect((1,1,.52),zoom=1.42)
    f.text(.785,.9375,'3. Lặp lại qua nhiều thế hệ',ha='center',va='center',fontsize=8.4,fontweight='bold')
    f.text(.75,.155,'xuất phát',fontsize=7.8,va='center',color=INK); f.text(.85,.815,'sau 7 thế hệ',fontsize=7.8,va='center',color=INK)
    L=f.add_axes([0,0,1,.24]); L.axis('off'); L.set(xlim=(0,15.5),ylim=(0,1.5))
    for x,m,c,t in((.25,'o','#191919','mô hình hiện tại'),(3.2,'^',TOT,'biến thể điểm cao'),(6.3,'v',XAU,'biến thể điểm thấp')): L.scatter(x,.95,marker=m,s=34,c=c,edgecolors='white',linewidths=.6); L.text(x+.28,.93,t,fontsize=7.8,va='center',color=INK)
    L.text(.1,.32,'Màu xanh càng đậm thì điểm càng cao.',fontsize=7.8,va='center',color=MUT)
    f.savefig('img/leodoi.png',dpi=230,facecolor='white'); plt.close(f)
    print('leodoi: seed',seed,'điểm từng thế hệ',np.round(R(P[:,0],P[:,1]),2),'z',np.round(z,2))
if __name__=='__main__':
    import json; v=json.load(open('data/nhieu-vi-du.json')); leodoi(); arch(); noise((v['raw'],v['noise']))
    for g in (submit,catchup,state,ledger,lost,accept,crash,member,journey,lab,runstate,enroll,ckpt): g()
