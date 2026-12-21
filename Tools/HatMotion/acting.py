"""Additive acting beats, in the same 90 Hz clock as the ballistic simulation."""
import numpy as np
from model import affine
from drive import vector_rotation, smooth

TITLES = [
    ('圣诞树星星帽', '顶星惊醒，探身找平衡'),
    ('融雪人礼帽', '缩肩，打两个寒战'),
    ('驯鹿毛绒帽', '吸鼻子，鹿角机警抬起'),
    ('姜饼人糖霜帽', '糖果双手轮流打招呼'),
    ('拐杖糖蝴蝶结帽', '糖果人荡秋千，回头看'),
    ('冰雪冰晶帽', '冻住，打个喷嚏'),
    ('铃铛贝雷帽', '两只铃铛一唱一和'),
    ('弹簧礼盒帽', '盒盖蓄力，弹开两次'),
    ('苹果糖帽', '小虫钻出果皮，四处张望'),
    ('圣诞球帽', '圆球侧耳听，金环跟着转'),
    ('圣诞袜帽', '袜尖害羞地蜷起又舒展'),
    ('圣诞烟囱帽', '卡住的圣诞老人蹬腿脱困')
]


def perform(m, h, S, nose):
    t = h[:, 0]
    i = m.i
    def pulse(a, peak, stay, b):
        return smooth((t-a)/(peak-a))*(1-smooth((t-stay)/(b-stay)))
    def ringing(start, seconds, hz, decay=3., rise=.07):
        d = (t-start).clip(0, seconds)
        return np.sin(2*np.pi*hz*d)*np.exp(-decay*d)*smooth(d/rise)*smooth((seconds-d)/.14)
    def burst(a, b, frequency):
        d = t-a
        wave = np.sin(2*np.pi*(frequency*d-.66*d*d))
        return pulse(a,a+.12,b-.11,b)*wave
    def xyz(x, y, z):
        return np.stack(np.broadcast_arrays(x, y, z, t)[:3], -1)
    def act(j, x=0., y=0., z=0., dy=0., dx=0., dz=0., pivot=None):
        # Rotate the entire descendant branch about its authored base. No accumulated drift.
        delta = affine(vector_rotation(np.deg2rad(xyz(x, y, z))), xyz(dx, dy, dz)*.001,
                       m.pivot[j] if pivot is None else np.asarray(pivot))
        A = S[:, j] @ delta @ np.linalg.inv(S[:, j])
        for child in range(j, 12):
            r = child
            while r >= 0 and r != j:
                r = m.parent[r]
            if r == j:
                S[:, child] = A @ S[:, child]
    land = np.flatnonzero(h[:,16] == 3)[0]
    hit = t[land]
    catch = pulse(.40,.54,.56,.86)
    plop = pulse(hit-.045,hit+.055,hit+.06,hit+.23)
    recoil = ringing(hit+.06, 1.02, 2.75, 3.48)
    if i == 1:
        peep = pulse(2.63,2.85,3.14,3.59)-.90*pulse(3.55,3.83,4.13,4.5)
        nod = pulse(4.63,4.82,4.84,5.03)-.65*pulse(5.,5.16,5.2,5.46)
        lean = 3.1*peep+1.5*nod-2.4*catch
        for j in [6,7,8]:
            act(j, z=lean*.47)
        act(11, 12*plop-10*recoil+12*nod, 18*peep, 14*peep-8*catch+13*recoil,
            pivot=[.061,.253,.01])
    elif i == 2:
        cold = burst(.07,.92,5.6)*.65+burst(2.26,3.17,6.3)+.87*burst(3.96,4.64,7.0)
        tuck = pulse(2.09,2.34,3.12,3.64)+.81*pulse(3.81,4.01,4.64,5.11)
        sigh = pulse(4.79,5.21,5.42,5.88)
        for j, k in ((7,.20),(8,.58),(9,.22)):
            act(j, k*(7*tuck-6*sigh+6*plop), k*7*cold, k*(4.7*cold+8*sigh),
                k*(-12*tuck-9*plop+6*recoil-2.3*cold*cold), k*3*cold)
    elif i == 3:
        ears = pulse(.16,.37,.56,.82)+pulse(2.19,2.41,2.62,2.94)+.6*pulse(4.42,4.56,4.67,4.91)
        snuff = sum(pulse(v,v+.09,v+.115,v+.25) for v in (2.82,3.12,4.72,5.02))
        for j, sign in [(5,-1),(8,1)]:
            tip = ringing(2.34+.064*sign,.95,3.8)
            act(j, x=4*snuff, z=sign*(7*ears-5*plop+4*tip), pivot=[sign*.053,.15,-.005])
            act(j+2, x=11*tip, z=-sign*(6*ears+6*tip), pivot=[sign*.163,.208,.001])
        act(0, x=1.65*snuff-1.6*ears)
        axis = np.array([-.44,-.1,.892])
        nose[:] = nose @ affine(vector_rotation(xyz(-.26*snuff,0.,.16*snuff)),
                                 xyz(-1.1*snuff,3.8*snuff,3.1*snuff)*.001, m.center-.011*axis)
    elif i == 4:
        hello = pulse(.56,.82,1.09,1.36)+pulse(2.27,2.57,3.35,3.71)
        wave = burst(2.56,3.55,2.95)
        other = pulse(3.51,3.83,4.77,5.15)
        both = pulse(5.03,5.28,5.52,5.92)
        act(5, x=3.8*plop-1.9*both, z=3.1*(hello-other), dy=5*recoil-9*plop+3*both)
        act(6, x=9*wave, z=-22*hello-12*wave-17*both+9*plop, pivot=[-.088,.104,.008])
        act(7, x=-6*other, z=26*other+13*burst(3.79,4.79,3.1)+21*both-9*plop,
            pivot=[.091,.101,.008])
        for j in [8,9,10]:
            act(j, z=7*ringing(2+.04*(j-8),1.,3.), dy=1.8*wave)
    elif i == 5:
        kick = ringing(2.11,1.44,1.86,1.42)+ringing(4.16,1.45,1.8,1.63)
        turn = pulse(3.35,3.76,4.02,4.55)
        act(11, x=22*kick+10*catch, y=29*turn, z=9*turn+5*kick, pivot=[.093,.206,-.006])
        act(1, x=3*recoil-1.9*plop)
    elif i == 6:
        before = pulse(2.59,3.13,3.43,3.57)+.62*pulse(4.11,4.39,4.52,4.65)
        achoo = pulse(3.40,3.55,3.60,3.89)+pulse(4.49,4.64,4.67,4.93)
        shake = burst(3.59,4.11,5.1)+.68*burst(4.69,5.28,5.65)
        act(0, x=-2.55*before+3.25*achoo, z=1.4*shake, dy=-1.5*achoo)
        act(8, x=-10*achoo, z=13*shake)
    elif i == 7:
        for j, sign, beats in [(8,-1,(.47,2.23,3.34,4.44,5.04)), (10,1,(1.,2.76,3.88,4.53,5.1))]:
            ring = sum(ringing(s,.85,2.4,3.27) for s in beats)
            toss = sum(pulse(s-.07,s+.085,s+.10,s+.34) for s in beats)
            act(j, x=-12*toss, y=sign*9*ring, z=sign*11*toss)
            act(j+1, x=8*ring, z=-sign*9*ring)
    elif i == 8:
        wind = pulse(.57,.94,1.13,1.52)+pulse(2.64,3.05,3.17,3.31)+.74*pulse(4.12,4.50,4.58,4.75)
        pop = ringing(3.14,1.18,2.38,2.62)+.76*ringing(4.57,1.25,2.24,2.35)
        for j, k in ((6,.45),(7,.45),(8,.1)):
            act(j, z=k*(7*pop-3*wind), dy=k*(-18*wind+42*pop))
        act(9, y=10*pop, z=-4*wind+4*pop)
        act(11, x=7*ringing(3.26,1.19,3.35)+6*ringing(4.67,1.,3.2))
    elif i == 9:
        hide = pulse(.39,.64,1.96,2.35)+pulse(3.94,4.23,4.54,4.77)
        peek = ringing(2.27,1.02,2.78)+ringing(4.69,.99,2.74)
        turn = pulse(2.58,2.78,3.05,3.32)-pulse(3.24,3.5,3.7,3.93)
        act(8, x=-5*hide, dy=-41*hide+6*peek, dx=-15*hide, dz=-16*hide)
        act(9, z=-16*turn+7*peek, x=7*peek)
        act(10, y=22*turn, z=-5*turn)
        act(6, z=3.4*peek)
    elif i == 10:
        listen = pulse(2.41,2.88,3.31,3.62)-pulse(3.54,3.93,4.33,4.67)
        ping = ringing(2.05,1.33,2.96)+ringing(4.67,1.1,3.04)
        act(0, y=6*listen, z=3.9*listen+1.9*ping, dy=.8*ping)
        act(11, x=19*ping, y=35*listen, z=-15*listen-10*ping)
    elif i == 11:
        curl = pulse(.58,.89,1.14,1.48)+pulse(2.64,3.09,3.54,4.11)
        unfurl = ringing(3.85,1.79,1.73,1.94)
        wag = burst(4.62,5.68,2.2)
        act(7, z=-5*curl+3*unfurl)
        act(8, z=-7*curl+5*unfurl)
        act(9, x=-11*curl, y=-14*curl+10*wag, z=10*curl+9*wag)
        act(10, z=8*curl-8*unfurl)
    elif i == 12:
        stuck = pulse(2.05,2.33,2.46,2.72)+pulse(4.07,4.36,4.59,4.95)
        for j, sign, beats in [(5,-1,(.46,1.51,2.51,3.10,3.64,4.69,5.16)),
                               (8,1,(.90,1.68,2.82,3.39,3.87,4.75,5.38))]:
            kick = sum(pulse(s-.09,s+.082,s+.14,s+.37) for s in beats)
            flap = sum(ringing(s+.06,.55,3.4,4.56) for s in beats)
            act(j, x=sign*6*kick, z=-sign*(8*kick-5*stuck), dy=2*kick-5*stuck)
            act(j+1, x=20*kick-10*stuck, z=sign*(19*kick-5*flap))
            act(j+2, x=-16*kick+8*flap, z=-sign*9*flap)
