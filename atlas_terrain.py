"""Plaque muette du Dieu Mort. Python + Pillow, numpy, opencv-python-headless."""
from pathlib import Path
import ast,re,random,math
import numpy as np
import cv2 as cv
from PIL import Image
root=Path(__file__).resolve().parent
out=root/'edition/atlas'
sites=ast.literal_eval(re.search(r'sites=(\[\[.*?\]\]);',(root/'sauvegarde-silicium/edition/atlas/index.html').read_text()).group(1))
W,H=3000,1950
rng=np.random.default_rng(72631); random.seed(527)
u=random.uniform; r=random.random
Y,X=np.indices((H,W),dtype='f')
def noise(s,sy=None):
    return cv.resize(rng.standard_normal((round(H/(sy or s))+1,round(W/s)+1),dtype='f'),(W,H),interpolation=cv.INTER_CUBIC)
def sat(a):return a.clip(0,1)
def pts(s):return np.array(list(map(float,s.split()))).reshape(-1,2)
M=np.zeros((H,W),'uint8')
def shape(s,k=255):cv.fillPoly(M,[np.int32(pts(s)*3)],k)
shape('''42 221 72 199 103 198 130 170 107 159 83 170 65 150 105 132 159 147 178 171 217 175 195 151 200 118 167 100 191 73 249 96 276 135 292 117 279 80 309 93 330 132 346 102 334 64 363 47 381 70 396 43 416 57 433 23 466 39 455 68 484 92 505 71 530 91 497 113 528 124 566 95 588 108 615 82 599 52 631 65 649 109 630 141 656 144 692 104 749 87 789 47 836 39 815 68 781 88 761 121 796 115 819 88 878 105 892 132 942 123 917 154 869 156 851 196 873 224 919 206 953 218 924 243 868 247 830 220 802 233 817 250 850 271 841 300 808 324 827 339 856 308 896 312 927 350 898 341 874 367 834 376 812 413 842 438 889 462 940 447 903 491 871 503 831 479 836 519 799 563 746 567 735 598 688 580 709 549 765 540 785 503 746 478 727 515 680 529 649 496 614 485 596 511 562 504 543 537 507 523 498 484 461 466 427 421 403 440 393 495 363 511 387 535 359 573 308 592 278 563 318 549 291 523 255 542 241 518 212 511 171 558 121 554 145 535 160 483 198 468 197 448 148 442 104 470 67 452 104 408 144 414 176 379 214 380 246 352 212 337 167 354 132 328 87 336 64 307 116 305 157 263 205 249 187 226 160 239 126 213 90 237''')
# Bras de mer ; seuils et golfes
for s in ['115 252 146 207 201 194 232 215 203 221 180 211 159 233','163 375 243 327 275 330 265 300 289 272 329 263 342 243 367 255 350 281 311 292 307 310 328 324 302 351 263 344 238 374','420 514 427 441 447 413 433 379 462 350 479 369 466 389 461 426 483 459','665 554 676 499 656 473 675 435 645 421 624 392 575 385 553 366 565 334 605 345 626 364 668 356 693 382 684 410 707 443 683 465 688 498','892 215 822 200 791 215 770 196 797 175 836 178 849 145 859 167','515 62 549 104 568 73 581 130 553 122 525 142 517 126','374 202 403 178 413 202 399 228 377 234 387 215','713 282 730 257 744 268 740 297 711 316 694 306','174 100 228 139 250 165 226 156','313 44 353 80 363 120 344 85','380 40 400 103 389 99','447 32 422 83 431 45','760 55 714 144 723 103','684 77 672 144 662 127','217 93 257 143 230 119','39 182 130 180 171 194 135 190']:
    shape(s,0)
for s in ['50 265 86 249 106 259 70 275','114 75 143 66 166 83 160 103 126 96','290 299 304 285 299 311','590 369 604 352 613 377','647 398 664 377 666 395','884 277 926 261 936 279 902 292','914 379 945 353 959 370 944 405 934 382','80 502 119 479 106 506 70 521','530 70 544 44 566 51 560 75','855 69 875 55 915 79 884 90','423 552 452 525 465 543 444 564']:
    shape(s)
# Les Îles de Suie
isles=[(539,558,22,14),(513,585,19,13),(478,604,24,12),(452,616,10,6),(575,582,13,8),(556,608,10,7),(609,606,16,9),(628,623,7,5)]
for x,y,a,b in isles+[(u(950,975),u(235,322),5,4) for _ in range(6)]:
    cv.ellipse(M,(int(x*3),int(y*3)),(int(a*3),int(b*3)),u(-40,40),0,360,255,-1)
for i in range(200):
    x,y=random.choice([(130,98),(96,280),(382,70),(290,95),(807,75),(898,286),(896,522),(546,579),(515,587),(119,502),(913,176),(138,366)])
    cv.circle(M,(int((x+u(-45,45))*3),int((y+u(-30,30))*3)),int(u(3,15)),255,-1)
def warp():return sum(noise(s)*v for s,v in [(104,16),(42,9),(18,5),(8,2.8),(4,1.5),(2,.74)])
damp=np.ones_like(X)
for name,x,y,*_ in sites:
    damp=np.minimum(damp,sat((np.hypot(X-x*3,Y-y*3)-9)/44))
for x,y,a,b in isles:damp=np.minimum(damp,.34+sat(np.hypot(X-x*3,Y-y*3)/85))
M=cv.remap(M,X+warp()*damp,Y+warp()*damp,cv.INTER_LINEAR)
M=cv.GaussianBlur(M,(5,5),1)
M=np.uint8(M>=128)*255
# Entrées de rade orientées vers la haute mer
shape('218 508 235 511 240 520 224 519');shape('836 278 846 279 847 290 836 289')
shape('226 518 232 517 241 522 218 555 212 534',0);shape('843 284 848 281 861 293 844 294',0)
def dist(a):return cv.distanceTransform(a,cv.DIST_L2,5)
D=dist(M); S=dist(255-M)
_,land=cv.connectedComponents(M);_,sea=cv.connectedComponents(255-M)
for name,x,y,*info in sites:
    i,j=y*3,x*3
    print(name,round(float((D[i,j]-S[i,j])/3),2))
    if name=='Tritons':assert sea[i,j]==sea[0,0]
    else:assert land[i,j]==land[909,1878]!=0
    if info[-1]=='port':assert D[i,j]<=9 and np.any(sea[i-9:i+10,j-9:j+10]==sea[0,0])
del land,sea,damp
X/=3;Y/=3
# Lavis et bathymétrie
cloud=noise(158)*.52+noise(66)*.29+noise(29)*.18+noise(13)*.1
woods=np.zeros_like(X)
for x,y,a,b in [(725,174,105,76),(803,130,110,48),(657,228,60,47),(595,193,43,61),(773,242,33,46),(351,217,47,35),(405,263,32,38),(236,287,39,34),(375,361,52,26),(169,179,42,27),(496,157,44,26),(775,383,34,29),(277,181,33,25),(572,305,36,24),(440,316,24,29),(723,337,30,20)]:
    woods=np.maximum(woods,1-((X-x)/a)**2-((Y-y)/b)**2)
woods=sat((woods+cloud*.41+noise(23)*.17-.34)*2.1)
dry=sat((Y-346+cloud*26)/80)
def wash(c,t,a):return np.array(c,'f')+a[:,:,None]*np.array(t,'f')
A=wash((105,135,135),(100,65,30),np.exp(-S/49)+cloud*.16)
B=wash((228,207,160),(-71,-49,-29),woods*.85+cloud*.18)+wash((0,0,0),(-2,-19,-31),dry)
A[M>0]=B[M>0];del B
A-=((sat(1-D/26)*(M>0)*34)+sat(1-abs(D-S)/3.6)*151)[:,:,None]
for d,w,f in [(6,1.5,76),(10,1.3,46),(16,1.4,34),(24,1.4,22),(35,1.6,17),(49,1.6,11)]:A-=(sat(1-abs(S-d)/w)*f)[:,:,None]
A=np.uint8(A.clip(0,255))
ink=(59,43,32);um=(109,77,47); pale=(179,140,92)
def line(P,c=ink,w=1):cv.polylines(A,[np.int32(P)],False,c,w,cv.LINE_AA)
def poly(P,c):cv.fillPoly(A,[np.int32(P)],c,cv.LINE_AA)
def dot(x,y,c):cv.circle(A,(int(x),int(y)),0,c,1,cv.LINE_AA)
for _ in range(32000):
    x=random.randrange(25,W-25);y=random.randrange(15,H-15)
    if S[y,x]>32:
        w=u(5,23);c=random.choice([(86,115,116),(144,161,150),(88,114,119)])
        line([(x-w,y),(x-3,y-u(0,2)),(x+4,y),(x+w,y-u(0,1))],c)
        if r()<.3:line([(x-8,y+4),(x+5,y+4)],c)
    elif D[y,x]>12:
        for _ in range(5):dot(x+u(-9,9),y+u(-6,6),um)
        if y>1140 and x<1260:
            w=u(7,28);h=w*u(.16,.38)
            line([(x-w,y),(x-.5*w,y-.35*h),(x,y-h),(x+w*.45,y-.21*h),(x+w,y)],pale)
            for j in range(3):line([(x+j*3,y-h+j*2),(x+w*.34+j*3,y+1)],um)
        elif y>1140 and r()<.6:
            for j in range(4):line([(x+j*3,y),(x+j*3+u(-4,4),y-u(2,7))],um)
        elif r()<.28:line([(x-7,y+2),(x,y),(x+12,y+1)],pale)
# Réseaux dendritiques
R=np.zeros_like(M)
def bend(a,b):
    d=np.linalg.norm(b-a)
    if d<6:return [a]
    m=(a+b)/2+np.array([a[1]-b[1],b[0]-a[0]])*u(-.22,.22)
    return bend(a,m)+bend(m,b)
for chain in ['431 145 416 160 376 168 354 185 328 195 308 222 316 277','280 192 291 219 308 222','463 227 440 241 435 275 413 289 398 317 367 317 315 359 258 354','451 344 433 315 398 317','374 238 395 266 413 289','228 225 245 248 236 274 252 300 213 337','519 183 546 210 584 217 620 238 651 244 709 278 724 285','659 173 647 210 651 244','628 270 602 266 584 217','528 295 573 281 602 304 626 303 649 320 682 307 720 302','593 242 580 265 573 281','705 159 733 156 760 169 807 192','765 105 774 151 760 169','734 303 754 332 782 340 800 322 838 301','703 339 732 355 754 332','540 374 516 392 480 402 453 425','526 428 496 425 480 402','562 411 595 439 628 436 662 462','745 400 756 433 793 451 836 421','722 417 732 445 756 433','414 379 385 395 332 389 303 416 278 412 246 447 237 483 230 534','214 393 240 414 246 447','337 551 354 528 333 496 348 471','493 167 524 166 548 146 530 129','297 155 262 171 226 193 198 196']:
    P=pts(chain)*3;Q=[]
    for a,b in zip(P,P[1:]):Q+=bend(a,b)
    for j,(a,b) in enumerate(zip(Q,Q[1:])):
        if not M[tuple(np.int32(a[::-1]))] and j>4:break
        t=j/len(Q);cv.line(R,tuple(np.int32(a)),tuple(np.int32(b)),255,1+int(t*4),cv.LINE_AA)
A[(R>40)&(M>0)]=(66,85,75)
A[(cv.erode(R,np.ones((3,3),'uint8'))>164)&(M>0)]=(141,164,142)
river=dist(255-np.uint8(R>100)*255)
# Massifs : les plans se recouvrent du nord au sud
rel=[]
for s,size,n in [('402 71 435 120 468 159 480 208 501 247 486 294 504 338 526 380 533 443 540 514',61,4),('460 134 401 126 350 147 318 162 269 215 202 273 159 316',45,3),('235 251 211 209 143 177',31,2),('456 146 520 159 561 144 598 164 648 175 680 221',37,2),('500 225 553 257 596 273 647 274 668 297',26,2),('519 332 546 320 568 315',24,2),('492 279 446 270 420 239',30,2),('697 361 724 375 765 365 826 380',24,2),('808 75 819 129 877 145',33,2),('138 426 198 404 230 371',26,2),('378 410 384 465 353 515 335 562',29,2),('302 108 358 134',35,2),('752 535 797 508 811 464 860 479',26,2),('202 480 155 522',27,2),('573 451 600 462 637 457',20,2)]:
    P=pts(s)*3
    for a,b in zip(P,P[1:]):
        for t in np.arange(0,1,size*.56/np.linalg.norm(a-b)):
            for j in range(n):
                x,y=(a+(b-a)*t)+rng.normal(size=2)*size*(.16+j*.33)
                h=size*u(.64,1.37)/(1+j*.35)
                if 0<x<W and 0<y<H and min(D[int(y),int(x)],river[int(y),int(x)]*2)>h*.55:rel.append((y,x,h,0))
for x,y,h in [(559,148,56),(641,184,40),(681,232,48),(507,359,59),(537,403,70),(525,466,65),(543,501,59)]+[(x,y+3,a*1.74) for x,y,a,b in isles]:rel.append((y*3,x*3,h,1))
for _ in range(65000):
    x=random.randrange(W);y=random.randrange(H)
    if D[y,x]>9 and river[y,x]>6 and r()<woods[y,x]*.85:rel.append((y,x,u(10,23),2))

for y,x,h,v in sorted(rel):
    if v==2:
        w=h*u(.24,.44);line([(x,y),(x,y-h)],ink)
        P=[(x,y-h),(x-w*.55,y-h*.63),(x-w,y-h*.22),(x,y-h*.13),(x+w,y-h*.24),(x+w*.65,y-h*.65),(x,y-h)]
        poly(P,(155,157,97));poly([P[0],P[3],P[4],P[5]],(64,78,51));line(P,(63,62,39))
        for f in [.43,.67]:line([(x-w*f,y-h*(1-f)+2),(x,y-h*(1-f)-1),(x+w*f,y-h*(1-f)+3)],(78,83,48))
        continue
    w=h*u(.74,1.18);top=x+w*u(-.29,.29);q=.21*w*v
    def slope(side):
        return [(top+side*q,y-h)]+[(top+(x-top)*t+side*(q*(1-t)+w*(t**1.22+u(-.065,.065))),y-h*(1-t)) for t in np.linspace(.125,1,8)]
    L=slope(-1);T=slope(1);mid=[(top,y-h)]+[(top+(x-top)*t+w*(u(-.14,.12)-.12*t),y-h*(1-t)) for t in np.linspace(.125,1,8)]
    poly(L+T[::-1],(203,161,117) if v else (241,222,178));poly(mid+T[::-1],(120,78,55) if v else (157,127,90))
    line(L,ink,1+int(h>48));line(T,ink,1+int(h>48));line(mid[:-1],um)
    for a in np.arange(1,7.8,16/h):
        j=int(a);t=a-j
        def at(P):return np.array(P[j])*(1-t)+np.array(P[j+1])*t
        m=at(mid);b=at(T);d=at(L)
        line([m,(m+b)/2+[0,h*u(.04,.12)],b+[u(-2,2),h*.13]],ink)
        line([d,d+(m-d)*u(.12,.69)+[0,-h*.09]],um)
    if v:
        cv.ellipse(A,(int(top),int(y-h)),(int(q)+1,int(q*.31)+1),0,0,360,ink,-1,cv.LINE_AA)
        line([(top-q*.7,y-h),(top,y-h-1),(top+q*.7,y-h)],(217,101,43))
        for j in range(14):
            t=j/14;xx=top+h*(.51*t*t+.09*math.sin(7*t));yy=y-h*(1.04+t*.71)
            cv.circle(A,(int(xx),int(yy)),int(h*(.045+t*.098)),(101,85,66),-1,cv.LINE_AA)
            for k in range(12):dot(xx+u(-1,1)*h*(.065+t*.16),yy+u(-5,5),random.choice([ink,pale]))
# Grain de la feuille et morsure irrégulière de l'encre
vignette=((X-500)/534)**4+((Y-325)/356)**4
gr=noise(1)*7+noise(2)*3+noise(6)*2+noise(47,3)*1.8+cloud*5-28*vignette
A=np.uint8((A+gr[:,:,None]).clip(0,255))
Image.fromarray(A).save(out/'relief.webp',quality=94,method=6)
Image.fromarray(M).save(out/'masque.png')
assert np.array_equal(np.asarray(Image.open(out/'masque.png')),M)
assert Image.open(out/'relief.webp').size==(W,H)
