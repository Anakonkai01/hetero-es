import sys
from PIL import Image
a,b,n=map(int,sys.argv[1:4]); im=[Image.open(f'work/pg-{i:02d}.png') for i in range(a,b+1)]; w,h=im[0].size
S=Image.new('RGB',(n*(w+6),((len(im)+n-1)//n)*(h+6)),'#777')
for k,i in enumerate(im): S.paste(i,((k%n)*(w+6),(k//n)*(h+6)))
S.save('/tmp/claude-1000/s/490608451747/scratchpad/s.png')
