"""Sculpt the profile, then fit the eyes, lips, hair and headset to the volume."""
import numpy as np


AUBURN = ['492523','633125','7F3F2C','9E5134','B66744','CD8658','E9AD78']
INDIGO = ['18162C','22203D','2C284A','383557','474469','605D86','8480A8']


def face(v):
    anime = v.anime
    v.palette.update(cheek='FFD5BB' if anime else 'F6C5A5', light='FFDDC3' if anime else 'FFCFAB',
                     blush='F7B29E' if anime else 'EFAE91', contour='ECA28C' if anime else 'D79270',
                     lip='BA625E' if anime else 'AB574F', rose='F4948B' if anime else 'DF8070',
                     brow='302039' if anime else '713724')
    # Each contour gives height, half width, distance to the face and to the occiput.
    rings = [
        (277,19,21,30), (297,51,53,52), (319,57,70,61), (341,55,73,62),
        (352,54,73,61), (364,53,69,58), (374,53,69,55),
        (385,52,71,49), (397,49,70,42), (408,46,71,33), (417,42,70,24),
        (426,36,68,12), (436,26,66,-8), (442,18,64,-25), (446,10,59,-39)]
    if anime:
        rings[-7:] = [(398,50,69,42),(409,46,69,32),(418,40,68,21),
                      (427,33,66,8),(436,24,65,-9),(442,15,63,-26),(446,8,57,-42)]
    def sculpt(u,d,h):
        x = abs(u-402)
        z, w, front, rear = np.array(rings).T
        w,f,b = [np.interp(h,z,q) for q in (w,front,rear)]
        t = x/w
        # A receding temple, rounded cheeks and a sharper mandible below the lips.
        power = np.interp(h,[310,371,399,427,443],[2.2,2.48 if anime else 2.35,2.28,2.05,1.88])
        arch = np.maximum(0,1-t**power)**(1/power)
        relief = (f+b)*arch*.5+(f-b)*.5
        relief -= 2.3*np.exp(-((x-26)/14)**2-((h-367)/9)**2)
        relief += 2.2*np.exp(-((x-32)/13)**2-((h-387)/11)**2)
        width = np.interp(h,[353,380,395,402],[7,7,10,8])
        depth = np.interp(h,[351,369,382,392,396,402],[0,3,7,14,14,0],left=0,right=0)
        if anime:
            depth = np.interp(h,[355,374,385,393,397,402],[0,1,6,13,11,0],left=0,right=0)
            width = width*.81
            relief += 1.8*np.exp(-((x-33)/12)**2-((h-369)/9)**2)
        relief += depth*np.maximum(0,1-(x/width)**1.65)**.7
        relief += 3*np.exp(-((x-8)/5)**2-((h-398)/3.5)**2)
        relief += (4.2 if anime else 2.5)*np.exp(-(x/15)**4-((h-416)/5)**2)
        return (t<=1)&(d>=-relief)&(d<=(b-f+(b+f)*arch)/2)
    v.fill((341,-90,277),(463,80,446),'cheek',sculpt)
    def tint(color, test):
        v.paint((341,-94,298),(463,0,446),color,lambda u,d,h:test(abs(u-402),d,h))
    tint('skin',lambda x,d,h:(d>-42)|((h>421)&(d>-55)))
    tint('contour',lambda x,d,h:(d>-29)|((h>428)&(d>-46)))
    tint('light',lambda x,d,h:((x<10)&(h<367))|((x<4)&(h<395))|((x<13)&(h>=428)&(h<437)))
    tint('blush',lambda x,d,h: ((x-36)/11)**2+((h-386)/6)**2<1)
    tint('contour',lambda x,d,h:(h>=398)&(h<404)&(x<11))
    tint('skin',lambda x,d,h:(h>=401)&(h<405)&(x<4))
    tint('rose',lambda x,d,h: (x<10)&(h>=419)&(h<422))
    tint('lip',lambda x,d,h: (x<=15)&(h>=415)&(h<418))
    tint('contour',lambda x,d,h: (x==15)&(h>=411)&(h<415))
    if anime:
        tint('cheek',lambda x,d,h: (h>397)&(h<405)&(x<12))
        tint('skin',lambda x,d,h: (h>=398)&(h<403)&(x<=4))
        tint('cheek',lambda x,d,h: ((x>=12)&(x<=15)&(h>=411)&(h<418))|((x<10)&(h>=419)&(h<422)))
        tint('blush',lambda x,d,h: ((x==11.25)&(h>=411)&(h<415))|((x<6)&(h>=419)&(h<422)))
        tint('light',lambda x,d,h: (x==33.75)&(h>=382)&(h<384))
    tint('skin',lambda x,d,h:(x<10)&(h>=423)&(h<427))
    for s in [-1,1]:
        v.oval((402+s*54,4,377),(10,15,20),'skin',p=2.35)
        v.oval((402+s*61,4,376),(4,9,13),'contour')
        v.oval((402+s*63,6,378),(3,5,8),'shade')
    eyes(v)


def eyes(v):
    # Rows run outwards from the nose. A character selects a material, never a flat sprite.
    if v.anime:
        rows = ['...bbbbbb..', '..bb....b..', '...........', '....kkkkkkk',
                '..kkkkkkkk.', '..wpipipwk.', '..wpipipwk', '..wwvaavw.', '....cggc..']

        start = 280
        colors = dict(k='201528',w='FFF9F3',p='291D37',i='4A3049',v='77434A',a='AC6043',g='DF985C',c='D08D7F')
    else:
        rows = ['....bbbbb.', '..bbbbbbbb', '..c.....c.', '...cccccc.',
                '..kkkkkkk.', '..wpippwk.', '..wpvvpw..','...caagc..']
        start = 280
        colors = dict(k='432329',w='FFF8EC',p='19303C',i='182634',v='24516B',a='448197',g='79B4BE',c='DB967C')
    colors.update(l='FFFFFF')
    for side in (-1,1):
        for j,row in enumerate(rows):
            for i,key in enumerate(row):
                if key=='.':
                    continue
                x = side*(i+2)
                z = start-j
                if j==5 and x in ((-7,6) if v.anime else (-8,6)):
                    key = 'l'
                if key=='b':
                    mat = 'brow'
                elif j<4 and key!='k':
                    mat = 'shade'
                else:
                    mat = 'Eye.%d.%s'%(j-4,key)
                    v.palette[mat] = colors[key]
                column = v.mat[x-v.start[0],:,z]
                y = np.flatnonzero(column)[0]
                column[y:y+2] = v.color(mat)
                if key=='b' or (key=='k' and j==4):
                    column[y-1] = v.color(mat)
                    v.bone[x-v.start[0],y-1,z] = v.active


def hair(v):
    anime = v.anime
    H = ['Hair.%d'%i for i in range(7)]
    v.palette.update(zip(H, INDIGO if anime else AUBURN))
    # Cut the face opening into the lower cap; the upper cap joins it at the part.
    def cap(u,d,h):
        x = u-402
        t = (h-352)/96
        f = ((x/78)**2+(np.abs(d-5)/84)**2+abs(t)**2.35)
        edge = -62+np.clip((h-310)*1.5,0,98)
        return (f<=1)&((d>=edge)|(h<312)|((abs(x)>52)&(h<397)))
    v.fill((316,-84,258),(488,99,448),H[2],cap)
    v.paint((315,-90,258),(490,100,430),H[1],lambda u,d,h:h>375,only=H[2])
    v.paint((320,-90,258),(490,100,339),H[3],lambda u,d,h:h<311,only=H[2])
    # Broad tapered locks sweep from the part towards one temple.
    def lock(path, n, power=2.45):
        v.loft([(z,402+x,y,rx,ry) for z,x,y,rx,ry in path],H[n],p=power)
    # Back layers are fanned around the skull. The longer bob flares out at the nape.
    for i,angle in enumerate(range(-90,91,15)):
        a = np.radians(angle)
        side = np.sin(a)
        b = np.cos(a)
        end = (451 if anime else 429) + [3,-7,4,-2,0][i%5]
        length = 9 if anime else -4
        lock([(278,side*38,5+b*40,11,11),(302,side*56,7+b*60,17,15),
              (338,side*66,7+b*70,14,14),(373,side*67,7+b*69,14,14),
              (402,side*(66+length),7+b*(64+length),13,15),
              (end-11,side*(63+length),8+b*(56+length),11,11),
              (end,side*(63+length)+4,10+b*(54+length),4,5)],2+(i*7%3==0))
    for s in (-1,1):
        end = 452 if anime else 427
        lock([(294,44*s,-21,12,16),(329,59*s,-19,15,23),(365,62*s,-15,10,12),
              (399,64*s,-15,12,13),(end-10,64*s,-9,8,9),(end,67*s,-8,3,4)],1)
        lock([(303,45*s,-35,11,17),(337,57*s,-42,13,18),(363,56*s,-38,9,13),
              (389,53*s,-36,6,10),(end-22,55*s,-28,6,8),(end-4,54*s,-22,2,3)],3)
        lock([(286,36*s,-24,12,13),(309,54*s,-27,12,17),(340,65*s,-31,11,14),
              (358,70*s,-24,8,10),(374,72*s,-19,3,5)],4)
        if s<0:
            v.fill((300,-19,351),(339,8,396),None,
                   lambda u,d,h: ((d+5)/14)**2+((h-373)/24)**2 < 1)
            v.oval((344,-5,375),(15,13,20),'skin',p=2.4)
            v.oval((330,-6,375),(3,8,11),'contour')
            v.oval((328,-7,377),(2,5,7),'shade')
        if anime:
            lock([(375,s*70,16,9,14),(408,s*80,14,10,13),(430,s*84,13,7,8),
                  (443,s*90,8,2,3)],3)
    lock([(273,26,-37,11,10),(293,34,-53,16,15),(314,42,-59,15,14),
          (339,55,-53,11,12),(362,61,-44,5,6)],3)
    lock([(279,29,-43,7,10),(306,42,-66,9,8),(323,48,-66,6,6),(342,54,-61,2,4)],4)
    lock([(272,7,-41,17,12),(293,0,-59,31,20),(311,-13,-66,33,17),
          (333,-29,-67,29,15),(352,-52,-51,21,15),(370,-78,-25,6,8)],2)
    lock([(273,0,-40,17,13),(294,-10,-62,27,17),(313,-29,-72,23,14),
          (331,-46,-66,19,13),(351,-62,-57,14,10),(365,-77,-48,4,5)],3)
    lock([(281,8,-54,18,11),(298,-7,-76,20,11),(317,-27,-80,17,10),
          (340,-53,-67,12,7),(355,-73,-54,4,4)],4)
    lock([(285,14,-63,10,12),(305,10,-73,14,14),(323,0,-77,11,11),
          (340,-9,-78,7,8),(350 if anime else 345,-14,-78,3,3)],3)
    lock([(284,19,-56,7,9),(303,19,-72,9,10),(322,13,-77,7,10),
          (342 if anime else 331,6,-76,2,3)],4)
    lock([(290,-6,-74,8,6),(303,-17,-84,10,6),(319,-34,-82,8,6),
          (336,-51,-74,3,4)],5)
    if anime:
        # Tapered strands in front of each ear and a broken, cool band of highlights.
        for s in (-1,1):
            lock([(329,56*s,-46,9,14),(362,55*s,-42,8,11),(391,51*s,-39,7,10),
                  (419,51*s,-33,6,8),(444,45*s,-21,3,4)],2)
            lock([(343,58*s,-39,7,12),(374,59*s,-33,8,9),(405,56*s,-28,5,7),
                  (431,52*s,-23,2,4)],4)
        v.paint((309,-93,285),(496,98,337),H[5],
                lambda u,d,h: (abs(h-307+6*np.cos(u*.05)+2*np.sin(d*.13))<4)&
                ((u+0.32*d+h*.35)%23<13), only=H[2:5])
        lock([(292,7,-72,8,11),(315,1,-81,8,9),(332,-3,-81,7,7),(350,-8,-80,2,3)],3)
        lock([(307,-16,-83,8,7),(326,-28,-79,7,7),(346,-40,-71,3,3)],4)
    # Chisel a few narrow ridges into the crown and temples.
    v.paint((318,-91,282),(484,97,343),H[5],
            lambda u,d,h: (abs(h-312+(u-402)*.16+4*np.sin(u/6))<3.3)&(d<0),only=H[4])
    v.paint((311,-45,301),(493,100,421),H[4],
            lambda u,d,h: (abs(h-322-4*np.cos(u*.2+d*.1))<5)|(abs(h-404+3*np.sin(u/9))<4),
            only=H[3])


def headset(v):
    v.box((473,1,379),(19,43,53),'graphite',8)
    v.box((479,0,377),(14,40,47),'silver',6)
    v.box((486,0,377),(6,31,35),'shine',4)
    v.box((489,0,377),(4,22,27),'pine' if v.anime else 'silver',3)
    if v.anime:
        v.box((492,0,378),(4,15,17),'teal',2)
    for a,b in [((474,-11,392),(467,-37,408)),((467,-37,408),(447,-66,418))]:
        v.tube(a,b,5.1,'graphite')
        v.tube(np.subtract(a,(0,1,3)),np.subtract(b,(0,1,3)),3.6,'silver')
    v.box((446,-69,419),(18,13,11),'graphite',3)
    v.box((446,-75,417),(12,4,5),'steel',1)


def build(v):
    v.use('head')
    face(v)
    hair(v)
    headset(v)
