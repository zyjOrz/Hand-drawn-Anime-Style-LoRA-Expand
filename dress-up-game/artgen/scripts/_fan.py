"""One-off: the folding fan came with an opaque pale backdrop and a soft shadow; both go."""
import cv2, numpy as np, sys
sys.path.insert(0,'scripts')
import cut
from PIL import Image
a=np.asarray(Image.open('out/acc/fan32.png').convert('RGB').resize((1664,1664),Image.LANCZOS)).astype('f4')/255
L=cut.lab(a); C=np.hypot(L[...,1],L[...,2])
pale=((L[...,0]>50)&(C<36)&(L[...,2]<2.5)&(L[...,1]>-2)).astype('u1')
pale=cv2.morphologyEx(pale,cv2.MORPH_OPEN,np.ones((3,3),'u1'))
n,lb=cv2.connectedComponents(pale,connectivity=4)
edge=np.unique(np.r_[lb[0],lb[-1],lb[:,0],lb[:,-1]]); out=np.isin(lb,edge[edge>0])
n,lb,st,_=cv2.connectedComponentsWithStats(pale,connectivity=4)
yy=np.mgrid[0:1664,0:1][0]
for i in range(1,n):  # gaps between the lattice and the tassel cords
    if st[i,4]>300 and st[i,1]>640: out|=lb==i
m=(~out).astype('u1'); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
n,lb,st,_=cv2.connectedComponentsWithStats(m); m=np.isin(lb,[i for i in range(1,n) if st[i,4]>2500]).astype('u1')
m=cv2.erode(m,np.ones((3,3),'u1')); al=cv2.GaussianBlur(m.astype('f4'),(0,0),1.1)
Image.fromarray((np.dstack([a,al])*255).round().astype('u1'),'RGBA').save('out/acc/fan_cut.png')
