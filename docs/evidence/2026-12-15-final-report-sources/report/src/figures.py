"""Vẽ các hình của báo cáo. Số liệu đọc từ hồ sơ gốc khi có thể."""
import json, pathlib
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch
from PIL import Image
H=pathlib.Path.home(); X=H/'heteroes-experiments'; R=H/'projects/heteroes/runtime/notebooks/experiments'
plt.rcParams.update({'font.family':'Liberation Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,
 'axes.edgecolor':'#c2c2c2','axes.labelcolor':'#444','xtick.color':'#444','ytick.color':'#191919','text.color':'#191919',
 'axes.axisbelow':True,'grid.color':'#e7e7e7','savefig.dpi':230,'figure.dpi':100})
HE,HE2,ES,WAIT,SEND='#f47230','#f9bd98','#8b8a96','#c9c8d0','#55545f'   # HeteroES cam, ES at Scale xám
W=6.1
vn=lambda v,n=1:f'{v:,.{n}f}'.replace(',','_').replace('.',',').replace('_','.')
def save(f,n): f.savefig(f'img/{n}.png',bbox_inches='tight',pad_inches=.04,facecolor='white'); plt.close(f)

def tiles():
    f,ax=plt.subplots(figsize=(W,1.6)); ax.axis('off'); ax.set(xlim=(0,3),ylim=(0,1))
    for k,(h,v,d) in enumerate([('Hai máy khác loại qua Wi-Fi','65–68 giây','mỗi thế hệ; ES at Scale\nmất 438–567 giây'),
      ('Dữ liệu đồng bộ mỗi thế hệ','1,9 KB','thay cho 988 MB\ntrọng số của mô hình'),
      ('Countdown, 250 câu kiểm tra','4 → 31 câu đúng','Qwen2.5-1.5B, huấn luyện\ntrên hai loại GPU')]):
        ax.add_patch(FancyBboxPatch((k+.03,.03),.94,.94,boxstyle='round,pad=0,rounding_size=.03',fc='#fff6f0',ec='#f3c9ae',lw=.8))
        ax.text(k+.5,.84,h,ha='center',va='center',fontsize=7.9,color='#444')
        ax.text(k+.5,.57,v,ha='center',va='center',fontsize=14 if k<2 else 12,fontweight='bold',color='#b8480f')
        ax.text(k+.5,.23,d,ha='center',va='center',fontsize=7.9)
    save(f,'tiles')

def schedule():
    f,axs=plt.subplots(2,1,figsize=(W,3.1),sharex=True); fast,slow=1,3
    ax=axs[0]; t=0
    for r in range(4):
        ax.barh(1,fast-.06,left=t,color=ES,height=.55); ax.barh(1,slow-fast-.06,left=t+fast,color='white',ec='#b5b4bd',hatch='////',lw=.6,height=.55)
        ax.barh(0,slow-.06,left=t,color=ES,height=.55); t+=slow
    ax.set_title('Giao việc theo lượt: GPU nhanh chờ GPU chậm sau mỗi việc',loc='left',fontsize=9.5,fontweight='bold')
    ax.text(12.1,.5,'8 việc\nxong ở 12',va='center',fontsize=9)
    ax=axs[1]
    for k in range(6): ax.barh(1,fast-.06,left=k,color=HE,height=.55)
    for k in range(2): ax.barh(0,slow-.06,left=3*k,color=HE2,height=.55)
    ax.set_title('Máy rảnh tự xin việc: GPU nhanh làm nhiều việc hơn',loc='left',fontsize=9.5,fontweight='bold')
    ax.text(6.15,.5,'8 việc\nxong ở 6',va='center',fontsize=9)
    for a in axs: a.set(yticks=[0,1],yticklabels=['GPU chậm','GPU nhanh'],ylim=(-.45,1.45),xlim=(0,13.6)); a.tick_params(length=0)
    axs[1].set_xlabel('Thời gian (đơn vị: một việc trên GPU nhanh)')
    f.legend(handles=[Patch(fc='white',ec='#b5b4bd',hatch='////',label='Thời gian chờ')],loc='upper right',frameon=False,fontsize=8.5,bbox_to_anchor=(.99,1.0))
    f.tight_layout(h_pad=1.1); save(f,'schedule')

def two_hosts():
    b=json.load(open(X/'vllm-reward-noise-20261209/b-timing-mixed-timed.json'))
    ev=[json.loads(l) for l in open(X/'vllm-reward-noise-20261209/hruns/vllm-a/coordinator/events.jsonl')]
    d=[e['t'] for e in ev if e['event']=='generation_done']; he=[d[1]-d[0],d[2]-d[1]]; print('HeteroES vLLM',he)
    f,ax=plt.subplots(figsize=(W,2.75)); y=[3.1,2.3,1.1,.3]
    for r,yy in zip(b,y):
        x=0
        rest=r['wall_s']-r['gen_5070ti_s']-r['wait_for_3060_s']-r['broadcast_s']
        for v,c,tc in [(r['gen_5070ti_s']+rest,ES,'white'),(r['wait_for_3060_s'],WAIT,'#191919'),(r['broadcast_s'],SEND,'white')]:
            ax.barh(yy,v-2,left=x,color=c,height=.6); ax.text(x+v/2,yy,vn(v,0),ha='center',va='center',color=tc,fontsize=9); x+=v
        ax.text(x+6,yy,vn(r['wall_s'],0)+' giây',va='center',fontweight='bold',fontsize=9.5)
    for v,yy in zip(he,y[2:]): ax.barh(yy,v,color=HE,height=.6); ax.text(v+6,yy,vn(v,0)+' giây',va='center',fontweight='bold',fontsize=9.5)
    ax.set(yticks=y,yticklabels=['ES at Scale, thế hệ 1','ES at Scale, thế hệ 2','HeteroES, thế hệ 2','HeteroES, thế hệ 3'],xlim=(0,620),xlabel='Giây mỗi thế hệ')
    ax.tick_params(axis='y',length=0); ax.grid(axis='x')
    ax.legend(handles=[Patch(color=ES,label='Chấm điểm và việc khác'),Patch(color=WAIT,label='GPU nhanh chờ GPU chậm'),Patch(color=SEND,label='Gửi trọng số qua mạng'),Patch(color=HE,label='HeteroES, cả thế hệ')],
      ncol=2,frameon=False,fontsize=8.6,loc='upper center',bbox_to_anchor=(.42,-.2)); save(f,'two_hosts')

def add_gpu():
    d=json.load(open(X/'vllm-main-check-20261212/mixed-3060/throughput.json'))
    f,(a,b)=plt.subplots(1,2,figsize=(W,2.5),gridspec_kw={'width_ratios':[1,1.25]})
    m=[d['single']['meanSecondsExcludingFirst'],d['dual']['meanSecondsExcludingFirst']]; print(m)
    a.bar([0,1],m,color=HE,width=.55)
    for k,v in enumerate(m): a.text(k,v+1.5,vn(v),ha='center',fontweight='bold')
    a.set(xticks=[0,1],xticklabels=['RTX 5070 Ti','thêm\nRTX 3060'],ylim=(0,100),ylabel='Giây mỗi thế hệ'); a.grid(axis='y'); a.tick_params(axis='x',length=0)
    a.set_title('Thời gian trung bình',fontsize=9.5,fontweight='bold',loc='left')
    for g in d['dual']['generations']:
        k=g['generation']; p,q=g['committed']['w5070'],g['committed']['w3060']; y=2-k
        b.barh(y,p-.15,color='#cf5412',height=.5); b.barh(y,q,left=p,color=HE2,height=.5)
        b.text(p/2,y,p,ha='center',va='center',color='white',fontweight='bold'); b.text(p+q/2,y,q,ha='center',va='center',fontweight='bold')
    b.set(yticks=[2,1,0],yticklabels=['Thế hệ 1','Thế hệ 2','Thế hệ 3'],xlim=(0,30),xlabel='Số biến thể đã chấm'); b.tick_params(axis='y',length=0)
    b.set_title('Cách chia 30 biến thể',fontsize=9.5,fontweight='bold',loc='left',pad=20)
    b.legend(handles=[Patch(color='#cf5412',label='RTX 5070 Ti'),Patch(color=HE2,label='RTX 3060')],ncol=2,frameon=False,fontsize=8.5,loc='lower left',bbox_to_anchor=(-.03,.97))
    f.tight_layout(w_pad=2); save(f,'add_gpu')

def cluster():
    L=['1 GPU\nRTX 5070 Ti\nLinux','2 GPU\n+ RTX 3060\nWindows','3 GPU\n+ RTX 3060\nWSL2','4 GPU\n+ RTX 4070 Ti\nSuper, Linux']
    f,ax=plt.subplots(figsize=(W,2.75)); a=[386,323,248,213]; b=[None,298,236,190]
    for k in range(4):
        if b[k] is None: ax.bar(k,a[k],.36,color=HE); ax.text(k,a[k]+6,a[k],ha='center',fontweight='bold')
        else:
            ax.bar(k-.19,a[k],.35,color=HE); ax.bar(k+.19,b[k],.35,color=HE2)
            ax.text(k-.19,a[k]+6,a[k],ha='center',fontweight='bold'); ax.text(k+.19,b[k]+6,b[k],ha='center',fontweight='bold')
    ax.set(xticks=range(4),xticklabels=L,ylabel='Giây mỗi thế hệ',ylim=(0,440)); ax.grid(axis='y'); ax.tick_params(axis='x',length=0)
    ax.legend(handles=[Patch(color=HE,label='Thế hệ 1'),Patch(color=HE2,label='Thế hệ 2')],frameon=False,loc='upper right',ncol=2); save(f,'cluster')

def fault():
    d=json.load(open('data/fault-small.json')); f,ax=plt.subplots(figsize=(W,2.7))
    for x in d['attempts']:
        y=1 if x['worker']=='w5070' else 0
        if not x['accepted']: ax.barh(0,60.1,left=0,color='white',ec='#b02a2a',hatch='////',lw=.8,height=.5); continue
        re=x['attempt']==2
        ax.barh(y,max(x['end']-x['start'],.75),left=x['start'],color='#b02a2a' if re else ('#cf5412' if y else HE2),ec='white',lw=.5,height=.5)
    for g,r,a in d['updates']: ax.axvline(a,color='#257de0',lw=1.1,ls=(0,(4,2)),ymin=.3,ymax=.8); ax.text(a,1.62,f'Cập nhật {g+1}',ha='center',fontsize=8,color='#1b64be')
    an=dict(arrowstyle='->',color='#555',lw=.8)
    ax.annotate('1. Mất kết nối\nkhi đang giữ 1 việc',(0.6,-.27),(2,-.95),arrowprops=an,fontsize=8.4,va='top')
    ax.text(30,0,'2. Chờ hết hạn giữ việc: 60 giây',ha='center',va='center',fontsize=8.4,bbox=dict(fc='white',ec='none',pad=1.5))
    ax.annotate('3. Giao lại cho RTX 5070 Ti,\nxong sau 1,1 giây',(60.6,.74),(38,.62),arrowprops=an,fontsize=8.4,va='center',ha='center')
    ax.annotate('4. RTX 3060 quay lại,\nlàm thêm 6 việc',(83,-.27),(89.5,-.95),arrowprops=an,fontsize=8.4,va='top')
    ax.set(yticks=[0,1],yticklabels=['RTX 3060','RTX 5070 Ti'],ylim=(-1.6,1.8),xlim=(-1,113),xlabel='Giây kể từ lúc giao việc đầu tiên (mỗi ô là một biến thể)')
    ax.tick_params(axis='y',length=0); ax.spines['left'].set_visible(False); save(f,'fault')

def learning():
    v=[('Countdown\nQwen2.5-1.5B',4,31,250),('Countdown\nQwen2.5-0.5B',0,32,249),('Phép nhân\nQwen2.5-0.5B',95,186,300),('GSM8K*\nQwen2.5-0.5B',462,528,1319),('GSM8K*\nQwen2.5-1.5B',703,871,1319)]
    f,ax=plt.subplots(figsize=(W,2.8))
    for k,(n,a,b,c) in enumerate(v):
        for dx,q,col in((-.19,a,ES),(.19,b,HE)):
            p=100*q/c; ax.bar(k+dx,p,.35,color=col); ax.text(k+dx,p+1.2,vn(p)+'%',ha='center',fontsize=8.6,fontweight='bold' if dx>0 else 'normal')
    ax.set(xticks=range(5),xticklabels=[x[0] for x in v],ylabel='Tỉ lệ câu đúng (%)',ylim=(0,80)); ax.grid(axis='y'); ax.tick_params(axis='x',length=0,labelsize=9)
    ax.legend(handles=[Patch(color=ES,label='Mô hình gốc'),Patch(color=HE,label='Sau huấn luyện bằng HeteroES')],frameon=False,ncol=2,loc='upper left',fontsize=9); save(f,'learning')

def curve():
    d=json.load(open(R/'results/e4-countdown-qwen15.json'))['validation']; f,ax=plt.subplots(figsize=(W,2.4))
    x=[g+1 for g,_ in d]; y=[r for _,r in d]; ax.plot(x,y,'-o',color=HE,lw=2,ms=5.5,mec='white',mew=1)
    ax.axvline(111,color='#999',ls=':',lw=1); ax.text(108,.212,'2 × RTX 5070 Ti',ha='right',fontsize=8.6,color='#444'); ax.text(114,.212,'thêm 2 × RTX 3060',fontsize=8.6,color='#444')
    ax.text(3,y[0]-.012,vn(y[0],3),fontsize=9); ax.text(x[-1],y[-1]-.017,vn(y[-1],3),ha='center',fontsize=9)
    ax.set(xlabel='Số thế hệ đã cập nhật',ylabel='Điểm trung bình\ntrên tập kiểm định',ylim=(.07,.225),xlim=(-4,218)); ax.grid(axis='y')
    ax.yaxis.set_major_formatter(lambda v,_:vn(v,2)); save(f,'curve')

def reuse():
    M=pathlib.Path('../md/img')
    Image.open(M/'asset-9c2d7fb1cebf.png').convert('RGB').save('img/es_steps.png')
    i=Image.open(M/'fig-v3-seed-vs-weights-vi.png').convert('RGB'); i.crop((0,0,i.width,int(i.height*.895))).save('img/seed.png')
    for a,b in [('asset-f18145157fd0','web'),('asset-1efc16d23fa0','worker'),('fig-v3-two-layers-vi','layers')]:
        Image.open(M/(a+'.png')).convert('RGB').save(f'img/{b}.png')
if __name__=='__main__':
    for g in (tiles,schedule,two_hosts,add_gpu,cluster,fault,learning,curve,reuse): g()
