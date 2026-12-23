"""Muestras de mobiliario del castillo. Solo usa los 28 colores de la paleta Castillo.
Escala nativa del juego: tile de 16 px, Halbert mide 51 px. Luz de arriba a la derecha."""
import hashlib, os, random, sys
from PIL import Image
C=dict(k="140c0c",K="24161a",p1="3a2626",p2="553a32",p3="73503f",p4="92694f",p5="b08862",p6="ccaa80",
 m1="2e1810",m2="4a2615",m3="6b3a1e",m4="8c5229",m5="ad6f3b",t1="3b2e22",t2="5c4a36",t3="7d6a50",t4="a08e70",
 h1="2f2a2c",h2="4e4448",o1="7a4a2a",o2="a8652e",v1="d9c294",v2="eedcb0",v3="fff3d6",g1="2f3320",g2="4d5230",g3="6f7442",r="7a1f1f")
RGB={k:tuple(int(v[i:i+2],16) for i in (0,2,4))+(255,) for k,v in C.items()}
W=("m1","m2","m3","m4","m5"); DK=("k","m1","m2","m3","m4")
class S:
    def __init__(s,w,h): s.w,s.h=w,h; s.im=Image.new("RGBA",(w+2,h+2)); s.p=s.im.load()
    def px(s,x,y,c):
        if 0<=x<s.w and 0<=y<s.h: s.p[x+1,y+1]=RGB[c] if c else (0,0,0,0)
    def get(s,x,y): return s.p[x+1,y+1] if 0<=x<s.w and 0<=y<s.h else (0,0,0,0)
    def r(s,x,y,w,h,c):
        for j in range(h):
            for i in range(w): s.px(x+i,y+j,c)
    def rows(s,x,y,rs):
        for j,l in enumerate(rs):
            for i,ch in enumerate(l.split()) :
                if ch!=".": s.px(x+i,y+j,ch)
    # tabla horizontal: canto superior con luz, inferior en sombra, vetas largas
    def ph(s,x,y,w,h,ra=W,seed=0):
        R=random.Random(seed*97+x*7+y*13+w)
        s.r(x,y,w,h,ra[3] if h<3 else ra[2]); s.r(x,y,w,1,ra[4])
        if h>2: s.r(x,y+h-1,w,1,ra[1])
        if h>3: s.r(x,y+1,w,1,ra[3])
        for j in range(y+2,y+h-1):
            i=x+R.randint(0,6)
            while i<x+w-3:
                n=R.randint(3,9); c=ra[1] if R.random()<.55 else ra[3]
                for q in range(min(n,x+w-1-i)): s.px(i+q,j,c)
                i+=n+R.randint(4,11)
        for j in range(y,y+h): s.px(x,j,ra[1])
    # tabla vertical: luz a la derecha
    def pv(s,x,y,w,h,ra=W,seed=0):
        R=random.Random(seed*31+x*11+y*5+h)
        s.r(x,y,w,h,ra[2]); s.r(x,y,1,h,ra[1])
        if w>2: s.r(x+w-1,y,1,h,ra[3])
        if w>4:
            for i in range(x+1,x+w-1):
                j=y+R.randint(0,7)
                while j<y+h-3:
                    n=R.randint(3,8); c=ra[1] if R.random()<.5 else ra[3]
                    for q in range(min(n,y+h-1-j)): s.px(i,j+q,c)
                    j+=n+R.randint(6,14)
        s.r(x,y,w,1,ra[4] if w>2 else ra[3])
    def hierro(s,x,y,w,h):
        s.r(x,y,w,h,"h1");
        if w>=h: s.r(x,y,w,1,"h2")
        else: s.r(x+w-1,y,1,h,"h2")
    def rem(s,x,y): s.px(x,y,"t4"); s.px(x,y+1,"h1")
    def vela(s,x,y,h,w=2):
        s.r(x,y,w,h,"v1"); s.r(x+w-1,y,1,h,"v2"); s.r(x,y+h-1,w,1,"t4"); s.px(x,y+2,"t4")
        cx=x+w//2-(0 if w%2 else 1)
        s.px(cx,y-1,"k"); s.px(cx,y-2,"o2"); s.px(cx+1,y-2,"v1"); s.px(cx,y-3,"v3"); s.px(cx+1,y-3,"v2"); s.px(cx,y-4,"v3"); s.px(cx,y-5,"v1")
    def libro(s,x,yb,w,h,c,l,band=None):
        s.r(x,yb-h,w,h,c);
        if w>2: s.r(x+w-1,yb-h,1,h,l)
        s.r(x,yb-h,w,1,l)
        if band:
            s.r(x,yb-h+2,w,1,band)
            if h>9: s.r(x,yb-3,w,1,band)
    def fin(s):
        q=s.im.copy(); a=s.im.load(); b=q.load(); W_,H_=s.im.size
        for y in range(H_):
            for x in range(W_):
                if a[x,y][3]==0 and any(0<=x+i<W_ and 0<=y+j<H_ and a[x+i,y+j][3] for i,j in((1,0),(-1,0),(0,1),(0,-1))): b[x,y]=RGB["k"]
        q=q.crop(q.getbbox()); return q
LIB=[("r","o1","o2"),("g1","g2","t4"),("m3","m4","v1"),("p2","p3","p5"),("t2","t3","v1"),("h1","h2","o2"),("o1","o2","v1"),("g2","g3","v1"),("p1","p2","o2")]
def fila(s,x0,x1,yb,hmax,seed):
    R=random.Random(seed); x=x0; s.last=None
    while x<x1-1:
        w=min(R.choice((2,3,3,4,4)),x1-x); h=R.randint(hmax-4,hmax-1); c=R.choice([b for b in LIB if b!=s.last]); s.last=c
        if R.random()<.1 and x1-x>9:   # hueco con libro tumbado
            s.r(x,yb-3,8,2,c[0]); s.r(x,yb-3,8,1,c[1]); s.r(x+7,yb-2,1,1,"v1"); s.r(x+1,yb-1,7,1,"m3"); x+=9; continue
        s.libro(x,yb,w,h,c[0],c[1],c[2] if R.random()<.6 else None)
        s.r(x,yb-h+ (1),1,h-1,"m1") if w>2 else None
        x+=w
# ---------- 1 CAMA ----------
def tela(s,x,y,w,h,ra,plieg=(),caida=0):
    s.r(x,y,w,h,ra[1]); s.r(x,y,w,2,ra[2]); s.r(x+2,y,w-4,1,ra[3]); s.r(x,y+h-1,w,1,ra[0])
    for i in plieg:
        for j in range(3,h): s.px(x+i+(j>h//2),y+j,ra[0])
        for j in range(3,h-1): s.px(x+i+1+(j>h//2),y+j,ra[2])
LANA=("t1","t2","t3","t4"); ROJA=("p1","r","o1","p4"); LINO=("t4","v1","v2","v3")
def cama_a():
    s=S(60,27)
    s.pv(1,6,4,21); s.pv(55,12,4,15); s.ph(3,17,54,5)
    s.r(5,13,50,4,"t3"); s.r(5,13,50,1,"t4"); s.r(5,16,50,1,"t2")
    for i in range(6,55,5): s.px(i,15,"v1"); s.px(i+2,14,"t2"); s.px(i+1,16,"v1")
    s.r(6,9,11,4,"v1"); s.r(7,8,9,1,"v2"); s.r(8,9,7,1,"v3"); s.r(6,12,11,1,"t4"); s.px(6,9,None)
    tela(s,20,10,34,10,LANA,(6,14,23,29)); s.r(20,12,3,8,"t4"); s.r(20,18,3,2,"t3"); s.r(23,16,31,1,"p4")
    for i in range(20,54,2): s.px(i,20,"t2")
    return s.fin()
def cama_b():
    s=S(70,44)
    for y in range(0,18):                       # cabecero en arco
        d=int((1-((17-y)/17)**2)**.5*6) if y<17 else 6
        s.r(7-d if d<7 else 1,y,2*d+1,1,"m3")
    s.pv(1,14,13,30); s.r(3,16,9,14,"m2"); s.r(4,17,7,12,"m3"); s.r(3,16,9,1,"m1"); s.r(4,28,8,1,"m4")
    for x,y in((7,6),(6,7),(7,7),(8,7),(5,8),(6,8),(8,8),(9,8),(6,9),(7,9),(8,9),(7,10)): s.px(x,y,"o2")
    s.px(7,8,"v1"); s.r(6,1,4,1,"m5")
    s.pv(61,20,8,24); s.r(60,18,10,3,"m4"); s.r(60,18,10,1,"m5"); s.r(63,24,4,14,"m2"); s.r(63,37,4,1,"m4")
    s.ph(13,33,49,6); s.hierro(13,34,3,4); s.hierro(58,34,3,4)
    s.r(14,27,47,6,"t4"); s.r(14,27,47,1,"v1"); s.r(14,32,47,1,"t2")
    s.r(15,20,14,7,"v1"); s.r(16,19,12,1,"v2"); s.r(17,20,10,2,"v3"); s.r(15,26,14,1,"t4"); s.px(15,20,None); s.px(20,24,"t4"); s.px(21,23,"t4")
    tela(s,29,22,32,15,ROJA,(7,15,24)); s.r(29,22,5,14,"v1"); s.r(29,22,5,2,"v2"); s.r(29,35,5,1,"t4"); s.r(33,24,1,12,"t4")
    s.r(34,34,27,1,"o2");
    return s.fin()
def cama_c():
    s=S(64,66)
    s.pv(1,4,5,62); s.pv(58,4,5,62)
    for x in (0,57): s.r(x,1,7,3,"m4"); s.r(x,1,7,1,"m5"); s.r(x+2,0,3,1,"m4")
    for y,ra,al in((22,LANA,0),(50,ROJA,1)):
        s.r(6,y-4,52,4,"t3"); s.r(6,y-4,52,1,"t4"); s.r(6,y-1,52,1,"t2")
        s.r(8,y-8,12,4,"v1"); s.r(9,y-9,10,1,"v2"); s.r(10,y-8,8,1,"v3"); s.r(8,y-5,12,1,"t4")
        s.ph(6,y,52,5,seed=y); tela(s,24,y-7,34,10,ra,(6,15,25))
        s.r(24,y-5,3,7,ra[3] if not al else "v1")
        for x in (3,60): s.rem(x,y+2)
    for x in (43,51): s.pv(x,14,3,52)
    for y in range(20,64,8): s.r(45,y,7,2,"m4"); s.r(45,y,7,1,"m5"); s.r(45,y+2,7,1,"m1")
    return s.fin()
# ---------- 2 MESA ----------
def jarra(s,x,yb):
    s.r(x,yb-8,6,8,"p3"); s.r(x+4,yb-7,1,6,"p5"); s.r(x,yb-7,1,6,"p2"); s.r(x+1,yb-9,4,1,"p4"); s.r(x,yb-5,6,1,"p2"); s.px(x+6,yb-7,"p3"); s.px(x+7,yb-6,"p3"); s.px(x+7,yb-5,"p3"); s.px(x+6,yb-3,"p3")
def pan(s,x,yb):
    s.r(x,yb-3,9,3,"m4"); s.r(x+1,yb-4,7,1,"m5"); s.r(x,yb-1,9,1,"m3")
    for i in(2,4,6): s.px(x+i,yb-3,"v1")
def cuenco(s,x,yb): s.r(x,yb-3,7,1,"m5"); s.r(x,yb-2,7,1,"m3"); s.r(x+1,yb-1,5,1,"m2")
def mesa_a():
    s=S(86,36)
    for x in (12,64):
        for j in range(20): s.r(x+3-j//4,15+j,3,1,"m3"); s.px(x+5-j//4,15+j,"m4"); s.r(x+7+j//4,15+j,3,1,"m3"); s.px(x+9+j//4,15+j,"m4")
        s.r(x+1,26,11,2,"m3"); s.r(x+1,26,11,1,"m4")
    s.r(18,29,50,2,"m2"); s.r(18,29,50,1,"m3")
    s.ph(0,10,86,5); s.r(1,15,84,1,"m1")
    for x in(4,80): s.rem(x,12)
    jarra(s,14,10); pan(s,30,10); cuenco(s,48,10); s.vela(66,6,4)
    return s.fin()
def mesa_b():
    s=S(86,36)
    for x in (6,74):
        s.r(x,13,7,3,"m4"); s.r(x+1,16,5,2,"m2"); s.r(x,18,7,8,"m3"); s.r(x+5,18,1,8,"m4"); s.r(x+6,19,1,6,"m5"); s.r(x,18,1,8,"m2"); s.px(x+6,18,"m4")
        s.r(x+2,26,3,3,"m3"); s.px(x+4,27,"m4"); s.r(x+1,29,5,2,"m4"); s.r(x,31,7,4,"m3"); s.r(x,31,7,1,"m5"); s.r(x,34,7,1,"m1")
    s.ph(12,29,63,3); s.ph(2,8,82,3); s.ph(5,11,76,5,seed=4);
    for i in range(20,68,8): s.r(i,13,4,1,"m1"); s.r(i,14,4,1,"m4")
    s.r(34,8,18,15,"r"); s.r(34,8,18,1,"o1"); s.r(34,8,2,14,"o2"); s.r(50,8,2,14,"o2"); s.r(34,21,18,1,"o2"); s.r(39,10,1,11,"p1"); s.r(46,10,1,11,"p1")
    for x,y in((42,13),(43,13),(41,14),(44,14),(41,15),(44,15),(42,16),(43,16)): s.px(x,y,"v1")
    for i in range(34,52,2): s.px(i,22,"o2")
    for x in(40,45): s.vela(x,4,4)
    s.r(38,8,11,1,"h2"); cuenco(s,14,8); cuenco(s,63,8)
    return s.fin()
def mesa_c():
    s=S(66,42)
    s.pv(4,20,5,22); s.pv(57,20,5,22); s.r(9,36,48,2,"m2"); s.r(9,36,48,1,"m3")
    s.ph(1,14,64,3); s.r(5,17,56,8,"m3"); s.r(5,17,56,1,"m1"); s.r(5,24,56,1,"m1")
    for x in(8,34): s.r(x,18,24,6,"m2"); s.r(x+1,18,23,5,"m4"); s.r(x+1,19,22,4,"m3"); s.r(x+10,20,4,1,"o2"); s.px(x+10,21,"o2"); s.px(x+13,21,"o2"); s.r(x+11,22,2,1,"o1")
    s.r(5,12,17,2,"r"); s.r(5,12,17,1,"o1"); s.r(6,10,15,2,"v1"); s.r(6,11,15,1,"t4"); s.r(5,9,17,1,"g2"); s.r(7,6,13,3,"p2"); s.r(7,6,13,1,"p4"); s.r(19,7,1,1,"v1")
    s.r(27,12,8,2,"v1"); s.r(36,12,8,2,"v1"); s.r(27,11,8,1,"v2"); s.r(36,11,8,1,"v2"); s.r(35,12,1,2,"t3"); s.r(26,13,19,1,"o1")
    for i in(29,31,38,40,42): s.px(i,12,"t3")
    s.r(48,11,5,3,"h1"); s.r(49,10,3,1,"h2"); s.px(52,12,"h2")
    for j in range(7): s.px(51+j//2,9-j,"v2" if j>1 else "t4"); s.px(52+j//2,9-j,"v1") if j>2 else None
    s.vela(59,8,6,3); s.r(57,13,7,1,"h2")
    return s.fin()
# ---------- 3 ESTANTERIA ----------
def caja(s,w,h,top=4):
    s.r(3,top,w-6,h-top-3,"k"); s.r(4,top,w-8,h-top-4,"m1")
    for x in range(10,w-6,7): s.r(x,top,1,h-top-4,"k")
    s.pv(0,top,4,h-top); s.pv(w-4,top,4,h-top)
    s.ph(-1 if 0 else 0,h-4,w,4)
def est_a():
    s=S(50,72); caja(s,50,72); s.ph(0,0,50,4)
    for n,y in enumerate((20,36,52)): s.ph(4,y,42,3,seed=n); s.r(4,y+3,42,1,"k")
    for n,yb in enumerate((20,36,52,68)): fila(s,5,45,yb,13,n+3)
    return s.fin()
def frasco(s,x,yb,c,l,t=0):
    if t==0: s.r(x,yb-5,6,5,c); s.r(x+1,yb-6,4,1,c); s.r(x+2,yb-9,2,3,"t4"); s.r(x+2,yb-10,2,1,"m4"); s.px(x+4,yb-5,l); s.px(x+4,yb-4,"v2"); s.px(x,yb-5,None if 0 else "m1"); s.r(x,yb-1,6,1,"k" if 0 else c)
    else: s.r(x,yb-7,4,7,c); s.r(x+3,yb-6,1,5,l); s.r(x+1,yb-9,2,2,"m4"); s.r(x,yb-4,4,2,"v1")
def est_b():
    s=S(50,72); caja(s,50,72,6); s.ph(0,3,50,4); s.r(4,1,42,2,"m3"); s.r(4,1,42,1,"m5")
    for n,y in enumerate((22,38,54)): s.ph(4,y,42,3,seed=n+9); s.r(4,y+3,42,1,"k")
    frasco(s,6,22,"g2","g3"); frasco(s,14,22,"o1","o2",1); frasco(s,20,22,"r","o2"); frasco(s,28,22,"t2","t4",1); frasco(s,34,22,"g1","g3",1); frasco(s,39,22,"o2","v1")
    fila(s,5,24,38,12,21)
    for x,y in((28,35),(34,35),(31,32),(40,35),(37,32)): s.r(x+1,y,3,3,"v1"); s.r(x,y+1,5,1,"v1"); s.r(x+1,y,3,1,"v2"); s.px(x+2,y+1,"m3"); s.r(x+1,y+2,3,1,"t4"); s.px(x,y+1,"t4"); s.px(x+4,y+1,"v2")
    s.r(7,48,8,5,"v1"); s.r(8,47,6,1,"v2"); s.r(8,50,2,2,"k"); s.r(12,50,2,2,"k"); s.px(11,52,"t3"); s.r(8,53,6,1,"t4")
    frasco(s,19,54,"o1","o2"); fila(s,28,45,54,12,40)
    for x in(5,25): s.r(x,59,19,9,"m3"); s.r(x,59,19,1,"m5"); s.r(x,67,19,1,"m1"); s.r(x+18,60,1,7,"m4"); s.r(x+8,62,3,2,"o2"); s.px(x+9,64,"o1"); s.r(x,59,1,9,"m2")
    return s.fin()
def est_c():
    s=S(54,84)
    cx=27
    for y in range(0,22):                 # remate ojival
        d=min(27,int(27*(1-((21-y)/22)**1.7)+1)); s.r(cx-d,y,2*d,1,"m3")
        s.px(cx+d-1,y,"m5"); s.px(cx+d-2,y,"m4"); s.px(cx-d,y,"m2")
    for y in range(6,22):
        d=int(20*(1-((21-y)/16)**1.7)); s.r(cx-d,y,2*d,1,"m1") if d>0 else None
    s.r(5,20,44,60,"m1"); s.pv(0,20,6,64); s.pv(48,20,6,64); s.ph(0,79,54,5)
    for n,y in enumerate((32,48,64)): s.ph(6,y,42,2,seed=n);
    fila(s,13,41,32,13,51); fila(s,6,48,48,13,52); fila(s,6,48,64,13,57); fila(s,6,48,79,13,54)
    for x in range(8,48,6):
        for y in range(22,79): s.px(x,y,"h1"); s.px(x+1,y,"h2") if y%2 else None
    for y in(28,44,60,75): s.r(6,y,42,1,"h1"); s.r(6,y-1,42,1,"h2")
    s.r(24,50,7,8,"h1"); s.r(24,50,7,1,"h2"); s.r(30,50,1,8,"h2"); s.r(25,47,1,3,"h2"); s.r(29,47,1,3,"h2"); s.r(26,46,3,1,"h2"); s.r(27,53,1,3,"o2"); s.px(26,53,"o2"); s.px(28,53,"o2")
    for x,y in((27,2),(26,3),(28,3),(27,4)): s.px(x,y,"o2")
    return s.fin()
# ---------- 4 ARCON ----------
def cer(s,x,y): s.r(x,y,6,6,"o1"); s.r(x,y,6,1,"o2"); s.r(x+5,y,1,6,"o2"); s.r(x+2,y+2,2,1,"k"); s.px(x+2,y+3,"k")
def arc_a():
    s=S(42,24); s.ph(0,0,42,5); s.r(1,5,40,1,"k")
    s.ph(1,6,40,8,seed=2); s.ph(1,14,40,7,seed=3); s.r(2,21,6,3,"m2"); s.r(34,21,6,3,"m2")
    for x in(6,33): s.hierro(x,0,3,21); s.rem(x+1,2); s.rem(x+1,9); s.rem(x+1,17)
    cer(s,18,4); return s.fin()
def arc_b():
    s=S(42,30)
    for y in range(13):
        d=int(20*(1-((12-y)/13)**2)**.5)+1; c="m5" if y==0 else "m4" if y<4 else "m3" if y<9 else "m2"; s.r(21-d,y,2*d,1,c)
        if y in(4,8): s.r(21-d+1,y,2*d-2,1,"m1")
    s.r(0,13,42,2,"h1"); s.r(0,13,42,1,"h2"); s.r(1,15,40,1,"k")
    s.ph(1,16,40,7,seed=5); s.ph(1,23,40,7,seed=6)
    for x in(5,34):
        for y in range(30):
            if s.get(x+1,y)[3]: s.r(x,y,3,1,"h1"); s.px(x+2,y,"h2")
        for y in(5,18,26): s.rem(x+1,y)
    for x in(0,39): s.r(x,25,3,5,"h1"); s.r(x,25,3,1,"h2")
    cer(s,18,12); return s.fin()
def arc_c():
    s=S(50,28); s.ph(0,0,50,3); s.r(2,3,46,2,"m3"); s.r(2,3,46,1,"m1"); s.pv(1,5,5,23); s.pv(44,5,5,23); s.r(6,5,38,19,"m3"); s.ph(1,22,48,4); s.r(6,26,38,2,None)
    for x in(7,32):
        s.r(x,6,11,15,"m1"); s.r(x+1,8,9,13,"m2"); s.r(x+1,20,10,1,"m5"); s.r(x+10,8,1,12,"m4"); s.px(x+1,8,"m1"); s.px(x+9,8,"m1"); s.r(x+3,7,5,1,"m2"); s.r(x+5,8,1,12,"m3"); s.r(x+2,12,7,1,"m3")
    s.r(19,6,12,15,"m4"); s.r(19,6,1,15,"m2"); s.r(19,20,12,1,"m2"); s.r(19,6,12,1,"m5")
    for j,l in enumerate(["..oooo..",".oovvoo.","oov..voo","ov.vv.vo","ov.vv.oo","ooo..ooo",".oooooo.","..oooo.."]):
        for i,ch in enumerate(l): s.px(21+i,9+j,{"o":"o1","v":"o2",".":None}[ch]) if ch!="." else None
    s.r(24,12,2,2,"v1"); return s.fin()
# ---------- 5 LUZ ----------
def luz_a():
    s=S(30,62); s.r(14,14,2,42,"h1"); s.r(15,14,1,42,"h2")
    for y in(24,38,50): s.r(13,y,4,2,"h2"); s.r(13,y+1,4,1,"h1"); s.px(16,y,"t4")
    s.r(4,17,22,2,"h1"); s.r(4,17,22,1,"h2"); s.r(3,13,2,5,"h1"); s.r(25,13,2,5,"h2"); s.r(8,19,2,2,"h1"); s.r(20,19,2,2,"h1"); s.r(10,21,4,1,"h1"); s.r(16,21,4,1,"h1")
    for x,y in((1,12),(12,10),(23,12)): s.r(x,y,6,2,"h1"); s.r(x,y,6,1,"h2"); s.vela(x+2,y-5,5)
    s.r(13,12,4,3,"h1")
    for j in range(6): s.r(13-j,56+j//2,2,1,"h1"); s.r(15+j,56+j//2,2,1,"h2")
    s.r(5,59,4,2,"h1"); s.r(21,59,4,2,"h2"); s.r(14,56,2,4,"h1"); return s.fin()
def luz_b():
    s=S(20,56)
    s.r(5,8,10,13,"v1"); s.r(12,8,3,13,"v2"); s.r(5,8,2,13,"t4"); s.r(6,7,8,1,"v2"); s.r(9,8,4,1,"v3")
    for x,h in((5,16),(8,14),(11,17),(14,15)): s.r(x,8,1,h,"v2"); s.px(x,8+h,"v1")
    s.r(4,12,1,8,"v1"); s.r(15,14,1,6,"v2"); s.r(9,5,1,2,"k")
    for y,x,w,c in((5,9,3,"o2"),(4,8,4,"v1"),(3,8,4,"v2"),(2,9,2,"v3"),(1,9,2,"v2"),(0,10,1,"v1")): s.r(x,y,w,1,c)
    s.r(9,3,2,2,"v3")
    s.r(1,21,18,3,"m3"); s.r(1,21,18,1,"m5"); s.r(1,23,18,1,"m1"); s.r(5,24,1,2,"v2"); s.r(11,24,1,3,"v2")
    s.r(4,24,12,2,"m2"); s.px(5,24,"v2"); s.r(11,24,1,3,"v2")
    s.r(7,26,6,22,"m3"); s.r(7,26,1,22,"m2"); s.r(11,26,2,22,"m4")
    for y in range(27,48,5):
        for i in range(6): s.px(7+i,y+i//2,"m1"); s.px(7+i,y+1+i//2,"m5")
    s.r(5,47,10,2,"m4"); s.r(5,47,10,1,"m5"); s.r(2,49,16,3,"m3"); s.r(2,49,16,1,"m4"); s.r(0,52,20,4,"m2"); s.r(0,52,20,1,"m4"); s.r(0,55,20,1,"m1"); return s.fin()
def luz_c():
    s=S(34,48)
    for j in range(24):
        s.r(8-j//5,23+j,2,1,"h1"); s.r(24+j//5,23+j,2,1,"h2");
    s.r(16,22,2,24,"h1"); s.r(17,22,1,24,"h2"); s.r(6,35,22,1,"h2"); s.r(6,36,22,1,"h1")
    for y in range(9):
        d=int(16*(1-(y/9.5)**2)**.5); s.r(17-d,14+y,2*d,1,"h1"); s.r(17+d-4,14+y,3,1,"h2")
    s.r(0,12,34,2,"h2"); s.r(0,13,34,1,"h1"); s.r(20,12,12,1,"t4")
    for x in(5,13,21,28): s.r(x,17,2,2,"o2"); s.px(x,18,"r")
    R=random.Random(4)
    for x in range(3,31):
        h=2+R.randint(0,1); s.r(x,12-h,1,h,R.choice(("r","o2","m1","o2")))
    for cx,h in((7,5),(12,9),(17,13),(22,10),(27,6)):
        for j in range(h):
            w=max(1,round((1-j/h)*6)); x=cx-w//2+(j//3)%2
            s.r(x,11-j,w,1,"o2" if j<h*.8 else "r")
            if w>2: s.r(x+1,11-j,w-2,1,"m5" if j>h*.45 else "v1")
            if w>4: s.r(x+2,11-j,w-4,1,"v3")
    return s.fin()
PIEZAS=[("1 · Cama",[("A Catre de novicio",cama_a),("B Cama del maestro",cama_b),("C Litera",cama_c)]),
 ("2 · Mesa",[("A Refectorio",mesa_a),("B Mesa noble",mesa_b),("C Escritorio",mesa_c)]),
 ("3 · Estantería",[("A Libros",est_a),("B Alquimia",est_b),("C Libros prohibidos",est_c)]),
 ("4 · Arcón",[("A Baúl plano",arc_a),("B Cofre curvo",arc_b),("C Arcón tallado",arc_c)]),
 ("5 · Luz de pie",[("A Candelabro",luz_a),("B Cirio",luz_b),("C Brasero",luz_c)])]
if __name__=="__main__":
    out=sys.argv[1]; os.makedirs(out,exist_ok=True)
    for t,vs in PIEZAS:
        for n,fn in vs:
            im=fn(); im.save(os.path.join(out,t[0]+n[0]+".png"))
            print(t[0]+n[0],im.size,hashlib.sha1(im.tobytes()).hexdigest()[:8])
