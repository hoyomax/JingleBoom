"""Single impulse. The far-right two shapes compress under the rolling lid; they have no second impulse."""
from puff import *
def pulse(t,i):
    start=17.
    x=max(0.,t-start)
    end=6.25+.65*np.sin(i*3.71)
    q=1.-(1.-np.clip(x/end,0,1))**1.4
    push=np.sin(np.pi*np.clip(x/end,0,1))
    # No oscillation after the leading impulse.
    drive=smooth((x-.38)/end)
    recover=1.-smooth((x-end-.3)/(5.1+.47*np.sin(i)))
    return q,push,drive*recover
def take(t):
    row,W,h=targets(min(t,17))
    if t<=17:return row,W,h
    for i,r in enumerate(row):
        q,s,hop=pulse(t,i)
        k=soft[i];p=hero[i]
        attack=spec[i,8]
        spring=spec[i,9]
        x=t-17
        lean=1-smooth((t-17.2)/8.1)
        # The root and the material have separate easing. The contact bulge
        # trails the crown on release, and the two sides trade tension.
        blend=smooth((x-1.25)/(5.3+.8*np.cos(i)))
        delay=smooth((x-.45)/(6.6+.42*np.sin(i)))
        lift=spec[i,11]*.001*.79
        phase=hop*.88
        radial=spec[i,10]*.00064
        r[0]=r[0]*(1-blend)+p[0]*blend+radial*phase
        r[2]=r[2]*(1-delay)+p[2]*delay+.012*hop*np.cos(i)+.015*phase
        r[1]+=q*(p[1]-r[1])+lift*phase
        twist=attack*lean+spring*(s*.75-.5*phase)
        r[3:7]=qmul(axisrot(np.radians([k*(s*10-5*phase)*(-1)**i, 10.*k*s*np.cos(i)+6*phase,twist*k])),p[3:7])
        relax=smooth((x-.45)/(5.8+.61*np.sin(3*i)))
        r[7:]+=relax*(p[7:]-r[7:])
        tension=(s*.18-.09*phase)*k
        r[7:]*=np.array([(1+tension)**(-.62),1+tension,(1+tension)**(-.38)])
        bend=.78*k*s*np.sign(attack)-.64*k*phase*np.sign(attack)
        curl=k*(.79*s-.52*phase)
        W[i]=[k*(.75*(1-relax)+.48*phase),k*s,max(0,bend),max(0,-bend),max(0,curl),max(0,-curl)]
        if i in [1,4]:
            # The lid grazes the right side until frame 32. Roll with the edge.
            clear=smooth((t-27)/(8 if i==1 else 9))
            w=1-clear
            r[7:]*=[1-.115*w,1-.253*w,1-.067*w]
            r[0]-=(.015 if i==1 else .021)*w
            r[2]+=(.029 if i==1 else .058)*w
            W[i,0]=max(W[i,0],w*.56)
            if i==1:
                cap=np.interp(t,[17,18,19,20,21,22,23,24,28,29,30,31,32,33,34,35],[.855,.949,1.018,1.094,1.144,1.175,1.192,1.211,1.232,1.26,1.317,1.374,1.430,1.473,1.488,1.49430])
            else:
                cap=np.interp(t,[17,18,19,20,21,22,23,24,27,30,31,32,33,34,35,36],[.801,.898,.969,1.005,1.055,1.088,1.105,1.115,1.16,1.20,1.235,1.281,1.326,1.351,1.363,1.369])
            if t<36:r[1]+=cap-surface(i,r,W[i])[:,1].max()
        if i==0:
            top=np.interp(t,[17,18,19,20,21,22,23,24,25,26,28,30,32,33,34,35,36],[.826,.955,1.079,1.229,1.363,1.468,1.539,1.573,1.564,1.547,1.531,1.513,1.498,1.475,1.441,1.407,1.384])
            if t<36:r[1]+=top-surface(i,r,W[i])[:,1].max()
            r[7:]*=1+np.array([.02,.115,.04])*(1-smooth((t-28)/8))*smooth((t-19)/4)
            if t<36:r[1]+=top-surface(i,r,W[i])[:,1].max()
        if t>=36:r[:]=hero[i];W[i]=0
    return row,W,h
T,W,H=map(np.array,zip(*(take(t) for t in range(96))))
np.savez(AL/'ideal.npz',frames=T,weights=W,trayY=H-.164)

