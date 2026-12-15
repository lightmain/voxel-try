"""Walk cycle in centimetres. X left, -Y forward, Z up. Phase zero is heel strike."""
from math import cos, sin, pi, radians, sqrt, degrees, atan2
from mathutils import Vector, Euler

FPS = 24
STRIDE = 126.0
SIDES = ((1, '.L'), (-1, '.R'))
V = Vector
PELVIS = V((0, 0, 95))
SPINE = V((0, 0, 109))
CHEST = V((0, 0, 121))


def joints(s):
    return V((s*9.1, 0, 95)), V((s*11.95, -.25, 55)), V((s*12.52, 3.68, 15))


def angles(x=0, y=0, z=0):
    return Euler(tuple(map(radians, (x,y,z)))).to_quaternion()


def spline(t, knots):
    """Hermite interpolation of (frame, value, slope per frame)."""
    for (a,x,u),(b,y,v) in zip(knots,knots[1:]):
        if t<=b:
            d = b-a
            k = (t-a)/d
            return x+(y-x)*k*k*(3-2*k)+d*k*(1-k)*(u*(1-k)-v*k)
    return knots[-1][1]


def step(t, s, sole):
    # Rotate about the trailing tread at contact and the leading tread at push-off.
    pitch = spline(t, [(0,-11,4), (2.5,0,0), (8,0,0), (10,4.2,2.7),
                       (12,11.6,5), (14,26,8), (15.8,35,0), (17,30,-8.5),
                       (19,10,-10.5), (21.5,-10,-4), (23,-13,0), (24,-11,4)])
    rot = angles(pitch)
    a = radians(pitch)
    # Exact vertical support of the evaluated sole, including the bevelled lugs.
    height = max(-y*sin(a)-z*cos(a) for y,z in sole)
    speed = STRIDE/FPS
    def roll(u, deg):
        angle = radians(deg)
        pivot = -21.5 if deg>0 else 10.9
        return -29.8+speed*u+pivot*(1-cos(angle))-15*sin(angle)
    depth = roll(t,pitch)
    lateral = 10.65
    if t>14:
        depth = spline(t,[(14,roll(14,26),2.0),(15,35.4,-.8),(17,21,-11.6),
                          (19,-5.1,-12.4),(21,-24.6,-6.7),(22.6,-30.3,0),
                          (24,roll(0,-11),4.08)])
        height = spline(t,[(14,22.91,1.78),(16.5,27.35,.4),(17.5,26.89,-1.6),
                           (19,23.1,-2.7),(21,19.8,-1.0),(23,18.55,-.9),
                           (24,16.8,-2.55)])
        lateral += 1.1*sin(pi*(t-14)/10)**2
    return V((s*lateral,depth,height)),rot


def solve_leg(s, hip, ankle):
    """Two-bone inverse kinematics with a slight outward knee pole."""
    h0,k0,a0 = joints(s)
    u,v = k0-h0, a0-k0
    delta = ankle-hip
    d = delta.length
    axis = delta.normalized()
    along = (u.length_squared-v.length_squared+d*d)/(2*d)
    pole = V((.10*s,-1,0))
    bend = (pole-axis*pole.dot(axis)).normalized()
    knee = hip+axis*along+bend*sqrt(max(0,u.length_squared-along*along))
    return u.rotation_difference(knee-hip), v.rotation_difference(ankle-knee), knee, u.length+v.length-d


def pose(frame, soles, trace=False):
    t = (frame-1)%FPS
    phase = 2*pi*t/FPS
    strike = cos(phase-.06)
    weight = sin(phase-.14)
    bob = spline(t%12, [(0,-2.95,-.50),(2.2,-3.45,0),(6.45,-.96,0),
                        (9,-1.89,-.38),(12,-2.95,-.50)])
    center = PELVIS + V((2.85*weight,.35*sin(2*phase),bob))
    pelvis = angles(1.4-.85*cos(2*phase), -2*weight,-5.2*strike)
    trunk = angles(5.8+.85*sin(2*phase-.6),1.85*weight,5.6*cos(phase-.21))
    rotations = {
        'pelvis':pelvis, 'spine':pelvis.slerp(trunk,.65), 'chest':trunk,
        'neck':angles(3.6, .65*weight, 2.2*strike),
        'head':angles(2.2+.7*sin(2*phase-1),-.6*weight,1.15*cos(phase-.56)),
        'pack':trunk @ angles(.85*cos(2*phase-.51),0,-1.0*sin(phase)),
    }
    bounds = []
    for s, suffix in SIDES:
        ft = (t + (0 if s==1 else 12))%FPS
        hip = center + pelvis @ (joints(s)[0]-PELVIS)
        ankle,foot = step(ft,s,soles[s])
        thigh,shin,knee,slack = solve_leg(s,hip,ankle)
        bounds.append(slack)
        if trace and s==1:
            pitch = lambda vec: degrees(atan2(vec.y,-vec.z))
            print('%2d ankle %5.1f %5.1f | thigh %5.1f shin %5.1f foot %5.1f | reach %5.2f' %
                  (ft,ankle.y,ankle.z,pitch(knee-hip),pitch(ankle-knee),
                   degrees(foot.to_euler().x),slack))
        swing = s*cos(phase-.2)
        trail = s*cos(phase-.53)
        rotations.update({
            'thigh'+suffix:thigh, 'shin'+suffix:shin, 'foot'+suffix:foot,
            'kneepad'+suffix:thigh.slerp(shin,.49),
            'upper_arm'+suffix:angles(-1.2+16.3*swing,-s*2.0,2.4*strike),
            'forearm'+suffix:angles(-3.7+18.5*trail,-s*2.85,2.7*strike),
            'hand'+suffix:angles(-1.2+12.5*s*cos(phase-.67),-s*1.9,3.1*strike),
        })
    return center-PELVIS, rotations, min(bounds)


if __name__ == '__main__':
    floor = {s:[(-21.5,-15),(10.9,-15)] for s,_ in SIDES}
    for f in range(1,25):
        pose(f,floor,True)
