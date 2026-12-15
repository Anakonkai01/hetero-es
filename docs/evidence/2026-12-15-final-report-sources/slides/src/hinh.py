"""Hình đồi cho slide (nhãn tiếng Anh). Cùng phép tính với Hình 2.1 của báo cáo: điểm và bước đi tính đúng công thức ES."""
import numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, pathlib
from matplotlib.colors import LinearSegmentedColormap
OUT=pathlib.Path(__file__).resolve().parent.parent/'img'
plt.rcParams['font.family']='Liberation Sans'
NAVY,TEAL,CORAL,GREY='#12263F','#0B8A7D','#E0633A','#5B6B7F'
cm=LinearSegmentedColormap.from_list('d',['#EEF6F5','#C3E2DD','#7CC0B6','#2F9486'])
R=lambda x,y:.08+.84*np.exp(-((x-1.5)**2/5.2+(y-1.2)**2/3.8))+.10*np.exp(-((x+1.6)**2+(y-1.7)**2)/1.0)
sig,al,N=.5,.75,8
def chay(seed):
    rng=np.random.default_rng(seed); th=np.array([-1.2,-1.1]); P=[th]; D=[]
    for g in range(7):
        e=rng.normal(size=(N,2)); v=th+sig*e; r=R(v[:,0],v[:,1]); z=(r-r.mean())/r.std(); D.append((v,r,z,e)); th=th+al/N*(z[:,None]*e).sum(0); P.append(th)
    return np.array(P),D
for seed in range(20000):
    P,D=chay(seed); v,r,z,e=D[0]; q=R(P[:,0],P[:,1]); u=np.linalg.norm(v[:,None]-v[None],axis=-1)+9*np.eye(N)
    if np.all(np.diff(q)>.03) and q[-1]>.88 and 3<=(z>0).sum()<=4 and abs(v-P[0]).max()<1.0 and u.min()>.24 and np.linalg.norm(v-P[0],axis=1).min()>.25 and np.linalg.norm(P[1]-P[0])>.5: break
lim=1.12; X0,Y0=P[0]
def flat(n,step):
    f=plt.figure(figsize=(3.6,3.6)); a=f.add_axes([0,0,1,1]); gx,gy=np.meshgrid(np.linspace(X0-lim,X0+lim,160),np.linspace(Y0-lim,Y0+lim,160)); Z=R(gx,gy)
    a.contourf(gx,gy,Z,16,cmap=cm); a.contour(gx,gy,Z,9,colors='white',linewidths=1); a.axis('off'); a.set(xlim=(X0-lim,X0+lim),ylim=(Y0-lim,Y0+lim))
    for k in range(N):
        t=z[k]>0
        if not step: a.plot([X0,v[k,0]],[Y0,v[k,1]],color=GREY,lw=1.2,ls=(0,(3,2)),zorder=3)
        a.scatter(*v[k],marker='^' if t else 'v',s=70 if step else 170,c=CORAL if t else '#41618F',edgecolors='white',linewidths=1.2,zorder=5,alpha=.5 if step else 1)
    a.scatter(X0,Y0,s=170,c=NAVY,edgecolors='white',linewidths=1.5,zorder=6)
    if step: a.annotate('',P[1],P[0],arrowprops=dict(arrowstyle='-|>',color=NAVY,lw=4,shrinkA=5,shrinkB=0,mutation_scale=26),zorder=7)
    f.savefig(OUT/f'{n}.png',dpi=300); plt.close(f)
def hill(n,dark=False):
    f=plt.figure(figsize=(6,4.6)); ax=f.add_axes([-.25,-.3,1.5,1.6],projection='3d',computed_zorder=False); ax.patch.set_alpha(0)
    gx,gy=np.meshgrid(np.linspace(-2.5,3.1,140),np.linspace(-2.3,3.0,140)); Z=R(gx,gy)
    c=LinearSegmentedColormap.from_list('k',['#173353','#1B5566','#178A80','#6FD3C4']) if dark else cm
    ax.plot_surface(gx,gy,Z,cmap=c,rcount=140,ccount=140,linewidth=0,antialiased=True,shade=False,zorder=1); ax.contour(gx,gy,Z,11,colors='white',linewidths=.7,alpha=.5 if dark else 1,zorder=2)
    ink='white' if dark else NAVY; zz=R(P[:,0],P[:,1])+.015
    ax.plot(P[:,0],P[:,1],zz,color=ink,lw=2.4,zorder=5); ax.scatter(P[:,0],P[:,1],zz,s=[70]+[38]*(len(P)-2)+[110],c=[ink]*(len(P)-1)+[CORAL],edgecolors=NAVY if dark else 'white',linewidths=.8,depthshade=False,zorder=6)
    ax.view_init(38,-112); ax.set_axis_off(); ax.set_box_aspect((1,1,.52),zoom=.95)
    f.savefig(OUT/f'{n}.png',dpi=260,transparent=True); plt.close(f)
flat('hill-try',0); flat('hill-step',1); hill('hill-path'); hill('hill-cover',True)
from PIL import Image
for n in('hill-path','hill-cover'):
    i=Image.open(OUT/f'{n}.png'); i=i.crop(i.getbbox()); i.save(OUT/f'{n}.png'); print(n,i.size)
