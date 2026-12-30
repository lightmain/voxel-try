"""Tank, seat, tool covers and luggage. Source coordinates are centimetres."""
from forge import (bar, beveled_case, box, cyl, extrude_x, group, loft,
                   rx, tube)

CELL = 180 / 152
SIDES = (-1, 1)


def shell(name, rows, mat):
    """Join chamfered tank sections. Rows are y, bottom, top, width radius, bevel."""
    rings = []
    for y, lo, hi, w, c in rows:
        rings.append([(x, y, z) for x, z in (
            (-w + c, lo), (w - c, lo), (w, lo + c), (w, hi - c),
            (w - c, hi), (-w + c, hi), (-w, hi - c), (-w, lo + c))])
    return loft(name, rings, mat, smooth=False)


def label(name, x, u, v, rows, ink):
    # Run-length strips on the outside cheek, aligned with the cell centres.
    import re
    side = 1 if x > 0 else -1
    for j, row in enumerate(rows):
        for m in re.finditer('1+', row):
            y = u + side * ((m.start() + m.end() - len(row)) / 2)
            z = v + (len(rows) - 1) / 2 - j
            box(name, (x, CELL*y, CELL*(z+.5)),
                (.56, CELL*len(m[0]), CELL), ink)['priority'] = 4


def tank():
    group('12 Tank')
    shell('Sealed tank | belly', [
        (-37,83,91,7,2), (-30,79,96,14,3), (-18,78,98,15,4),
        (0,78,95,14,4), (12,74,87,12,3), (18,74,81,9,2)], 'gun')
    shell('Fibre gasket', [
        (-36,84,93,8,2), (-30,80,97,15,3), (-19,79,99,16,3),
        (0,79,95,15,4), (12,76,89,12,3), (17,75,83,10,2)], 'ochre')
    shell('Long range tank', [
        (-35,85,93,9,2), (-31,82,98,14,4), (-25,81,103,16,5),
        (-10,81,103.7,16.5,5), (-4,81,101,16,4), (5,80,95,14.5,3),
        (13,78,89,12,3), (16,77,83,10,2)], 'yellow')
    # Recessed centre strip and recessed aluminium bayonet cap
    box('Cap bed', (0,-17.4,103.15), (11,16,1.4), 'gold', .6, rx(2))
    for r,h,z,m in [(5.3,1.2,104,'gun'), (4.3,.9,104.8,'nickel'),
                    (3.4,.65,105.35,'steel')]:
        cyl('Fuel cap', (0,-15.4,z), r,h,m, bevel=.16, n=12)
    box('Folding key', (0,-15.4,105.7),(5,1.6,.7),'silver',.24)
    shell('Tank protector', [(-7,99.5,102.9,5,1.2), (-2,96,101.7,6,1),
                             (6,91,96.6,7,1.4), (14,85,90.3,7,1.2),
                             (17,80,85,6,1)], 'coal')
    for j in range(5):
        box('Grip flute', (0,-1+3.2*j,101.45-2.16*j),
            (10+j*.6,2.3,1.45),'rubber',.5,rx(-34))

    for s in SIDES:
        def plate(name, coords, x0, x1, mat, bevel=.45):
            return extrude_x(name, coords, s*x0,s*x1,mat,bevel)
        plate('Fairing | dark edge', [(-34,84),(-31,95),(-24,98),(-7,98),
              (11,88),(13,80),(-25,80)], 10,15.8,'gold')
        plate('Fairing | vane', [(-30,83),(-27,96),(-9,97),(10,88),(12,82)],
              11,16.35,'yellow')
        plate('Cheek | gasket', [(-32,85),(-32,93),(-27,97),(-5,97),
              (-2,94),(-2,82),(-26,82)], 14,17.28,'gold')
        plate('Cheek | enamel', [(-32,86),(-32,93),(-27,96.5),(-5,96.5),
              (-2.6,94),(-2.6,82.6),(-26,82.6)], 15.5,17.89,'yellow',.7)
        box('Ivory pinstripe', (17.91*s,-16,95.32),(.59,21.3,.96),'ivory',.12)
        label('Mark | PX4', s*17.78, -14+2*s,75,[
            '11101010101','10101010101','11100100111','10001010001','10001010001'], 'gun')
        label('Mark | chevrons',s*17.78,-14+9.5*s,75,
              ['10','10','11','10','10'],'gun')
        for y,z in [(-28,85.8),(-5,84.8)]:
            cyl('Retainer',(s*17.65,y,z),.68,.55,'brass',(1,0,0),.1,n=8)


def saddle():
    group('13 Saddle')
    shell('Seat pan', [(11,74,81,10,2), (23,73,79,12,1.8), (39,73,80,13,2),
                       (49,76,84,13,2), (58,81,90,11,1.8)],'gun')
    shell('Seat | piped welt', [(13,77,82,11,1.5), (23,75,79,12.7,1),
                                (40,75,80,13.6,1), (56,82,89,12,2)],'steel')
    shell('Seat | cushion', [(13,79,89,10,2), (17,78,89,11.7,2.8),
        (24,76,84,12.6,2.4),(39,76,84.4,13.5,2.3),(45,77,86,13.7,2.6),
        (53,81,92,12.8,2.5),(57,83,92.6,11.5,2),(59,85,90,10,1.8)],'coal')
    for y,z,w,a in [(17,88,19,-15),(20.5,86,20,-30),(24,84.1,21,-7),
                    (28,84,21.6,0),(32,84.1,22,1),(36,84.25,22.3,1),
                    (40,84.7,22.6,9),(44,85.8,22.6,23),(47.6,88,22,36),
                    (51,90.6,21,33),(54.6,92.3,20,6)]:
        box('Seat | stitched bolster',(0,y,z),(w,3.65,2.15),'rubber',.94,rx(a))
    group('14 Side panels')
    box('Battery drawer',(0,28,69),(22,21,12),'gun',1.6)
    for s in SIDES:
        for pts, x0, x1, m in [
            ([(14,70),(19,75),(49,75),(42,65),(34,65),(29,58),(19,58)],8,13.4,'ochre'),
            ([(16,71),(19,74.6),(49,74.6),(41,66.3),(33,66.3),(29,59.5),(20,59.5)],10,14,'yellow'),
            ([(17,71),(19,74),(35,74),(35,67),(29,60),(21,60)],13.4,15.1,'gold'),
            ([(17.4,71),(19.5,73.8),(34.8,73.8),(34.8,67.4),(28.8,60.6),(21.5,60.6)],14,15.8,'yellow')]:
            extrude_x('Battery fairing',pts,s*x0,s*x1,m,.38)
        box('Pull recess',(s*15.8,27.8,70.15),(1.05,9.7,2.65),'gun',.4)
        box('Pull',(s*16.2,27.8,70.8),(1,8.6,1),'nickel',.18)
        for y,z in [(21,71),(24,63)]:
            cyl('Cover screw',(s*15.8,y,z),.97,1.1,'steel',(1,0,0),.14,8)
        for y in (38,41.7):
            box('Cooling slot',(s*14,y,70),(1.2,1.7,3.4),'gun',.18)


def rack():
    group('15 Carrier')
    beveled_case('Rear tray',(0,72,82.7),(34,47,4.8),'gun',1.4)
    beveled_case('Rear tray | rolled lip',(0,73,84.6),(36,45,2.4),'gold',.9)
    for s in SIDES:
        tube('Saddle brace',[(11*s,39,74),(14*s,51,76),(15*s,64,81),
             (15*s,84,81),(12*s,93,80)],2,'steel')
        for y in (60,85):
            box('Top case | rubber feet',(10*s,y,86.7),(17,5.7,3.7),'rubber',.6)
            bar('Hanger',(14*s,y,82),(22*s,y,71),3.3,4,'steel',.42,1)
        tube('Pannier support',[(15*s,53,79),(19*s,55,62),(19*s,89,62),
             (15*s,91,80)],1.8,'gun')
    # A separate curved tail with outboard indicators and a bolted plate.
    beveled_case('Tail | valance',(0,94,76),(27,7,9),'coal',1.4)
    beveled_case('Tail | ruby surround',(0,97,76.8),(17,4,7.2),'reflector',1)
    box('Tail | running light',(0,99,77),(14.5,1.75,4.6),'tail',.7)
    for s in SIDES:
        box('Tail | turn pod',(s*15.6,95.8,75),(8,6,6.6),'gun',1.1)
        box('Tail | flasher',(s*15.6,98.7,75),(5.4,2.2,3.8),'amber',.6)
        box('Tail | light divider',(s*4.75,99.7,77),(1,1.2,4.6),'reflector',.12)
    bar('Plate | hanger',(0,93,74),(0,99.5,66),3,7,'gun',.6)
    box('Plate | frame',(0,100.7,65.6),(21,2.1,12),'gun',.65,rx(20))
    box('Plate | enamel',(0,101.8,66),(19.4,1.4,10),'ivory',.4,rx(20))
    for x in (-8,8):
        for z in (-3.6,3.6):
            cyl('Plate | rivet',(x,102.5-z*.36,66+z),.72,1,'steel',(0,1,.36),n=8)


def pannier(s):
    group('16 Pannier.L' if s>0 else '17 Pannier.R')
    x = s*29.5
    def case(name, z, w, l, h, mat, c):
        beveled_case('Outboard | '+name,(x,73,z),(w,l,h),mat,c)
    case('Tub',66,18.5,41.8,23.7,'slate',2.25)
    case('Skid',55.6,18.8,41.8,4.5,'gun',1.35)
    case('Weather seal',74,19.6,43.4,2.4,'black',.65)
    case('Lid',78.2,18.9,42.6,7.5,'steel',2)
    for d in SIDES:
        for e in SIDES:
            for z,h in [(56.9,6.8),(78,6.8)]:
                beveled_case('Corner shoe',(x+d*7.1,73+18.3*e,z),
                             (5.8,6.4,h),'nickel',1.5)
            box('Vertical bumper',(x+d*8,73+18.9*e,66.8),(3.5,4.2,17),'gun',.67)
        y = 73+10*d
        beveled_case('Belt | shadow',(x,y,67.75),(20.3,4.65,29.9),'black',1.42)
        beveled_case('Belt | webbing',(x,y,67.75),(21,3,30.6),'gun',.92)
        for z in (58.6,76.9):
            box('Buckle',(40*s,y,z),(2.55,4,5.4),'nickel',.46)
            box('Lock',(41*s,y,z),(1.7,1.8,2.7),'black',.28)
        box('Lid end',(x,73+d*21.1,78),(8.4,2.1,6.1),'gold',.54)
        box('Latch',(x,73+d*22,76),(3.3,1.5,4.4),'gun',.31)
        for dx in (-2.1,2.1):
            box('Trail insignia',(x+dx,73+d*20.97,66),(1.65,1.4,5.9),'gold',.15)
        box('Trail insignia',(x,73+d*20.97,66),(4.7,1.4,1.9),'gold',.15)
    box('Side recess',(s*38.65,73,66),(1,15.4,9.7),'steel',.42)
    box('Safety badge',(s*39,73,66),(1,10,6),'yellow',.18)
    for d in SIDES:
        box('Mark | bars',(s*39.38,73.3+d*2.37,65.7),(1.1,2.25,3.2),'gun',.1,rx(-16))
    box('Caution',(s*39,73.4,78.74),(1.3,15.8,3.6),'yellow',.18)
    for j in range(-1,2):
        box('Caution | diagonal',(s*39.54,73.4+4.74*j,78.74),
            (1.15,1.72,4.25),'gun',.1,rx(-40))


def trunk(s):
    group('18 Trunk.L' if s>0 else '19 Trunk.R')
    x = s*10.9
    def case(name,z,w,l,h,m,c=1.2):
        beveled_case('Trunk | '+name,(x,76.5,z),(w,l,h),m,c)
    case('Body',97.55,20.3,38,19.3,'yellow',2.0)
    case('Base',89.6,20.55,38.6,4.4,'steel')
    case('Lower lip',91.55,20.65,38.7,1.7,'gold',.5)
    case('Gasket',105,20.8,39.25,2.35,'gun',.65)
    case('Lid',109,20.55,38.2,7.65,'yellow',1.85)
    for d in SIDES:
        y = 76.5+d*10.2
        # Steel retainers surround the lid, then black tie-downs run to the base.
        beveled_case('Trunk | strap',(x,y,100.4),(21.6,3.7,26.4),'gun',1.2)
        beveled_case('Trunk | retainer',(x,y,108.5),(21.85,3.12,10.7),'nickel',.98)
        for z,mat in [(91,'steel'),(106.7,'silver')]:
            box('Trunk | cam lock',(s*22,y,z),(2,3.55,6.3),mat,.45)
            box('Trunk | key',(s*22.93,y,z),(.97,1.55,2.5),'gun',.24)
        for e in SIDES:
            box('Trunk | trim',(x+e*8.6,76.5+d*18.2,99.6),(2.8,2.8,19),'gold',.72)
            beveled_case('Trunk | heel',(x+e*8,76.5+d*17.5,90.6),
                         (5.1,5.45,5.6),'nickel',1.22)
        for z,h,w,m in [(97.6,13.6,3.5,'gun'),(92,5.2,4,'nickel'),
                        (108.2,10.1,4,'steel'),(105.8,4.3,2,'silver')]:
            box('Trunk | buckle',(x+s*1.7,76.5+d*19.45,z),(w,2.3,h),m,.38)
        box('Trunk | lid bead',(x+d*5,76.5,112.7),(2.9,31.4,1.4),'yellow',.46)
    label('Trunk | stencil',s*21.29,64,83,
          ['00011001','01011001','11100000','01111111','00111111'],'gun')
    # Rail for the grab handle on the rider-facing side.
    box('Trunk | handhold',(x,56.6,98.4),(13.3,2.55,5.2),'steel',.8)
    box('Trunk | pull',(x,55.5,99.5),(11.7,2.1,2.4),'nickel',.46)


def build():
    tank()
    saddle()
    rack()
    for side in SIDES:
        pannier(side)
        trunk(side)
