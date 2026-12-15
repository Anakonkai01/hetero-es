"""Đo phần trống cuối mỗi trang và xuất ảnh để xem."""
import subprocess,glob,os,sys
from PIL import Image
import numpy as np
for f in glob.glob('work/pg-*.png'): os.remove(f)
subprocess.run('pdftoppm -r 60 -png work/bao-cao.pdf work/pg',shell=True); F=sorted(glob.glob('work/pg-*.png')); o=[]
for k,f in enumerate(F):
    a=np.array(Image.open(f).convert('L')); r=np.where((a<200).any(1))[0]; b=r[r>40]; end=b.max() if len(b) else 0; gap=(a.shape[0]*(1-3/29.7)-end)/(a.shape[0]*(29.7-6.5)/29.7)
    if gap>.12: o.append(f'{k+1}:{gap:.0%}')
print('trang có khoảng trống:',' '.join(o))
