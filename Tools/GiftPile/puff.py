"""Eighteen independently loaded soft bodies. Art controls are shape, drag, confinement and release thresholds."""
from alive import *
# x,z and y of packed center (mm), three axis fractions at rest pressure,
# frame breaking free, frame at full volume, roll anticipation, recoil, lateral run and bounce height.
spec=np.array([
[-65,  6,744, .74,.59,.74, 18,27, 22,-21,  -48,108], # tree bends out from under the lid
[100,-20,756, .74,.58,.73, 24,34,  8, 17,  -23, 60], # snowman carries lid before his brim tips
[-121,173,586,.62,.53,.68, 20,30,-18, 19,  -42, 93], # reindeer rolls out at front left
[-202,-77,657,.67,.57,.71, 21,28, 21,-15,  -42, 74],
[207,-98,716,.72,.59,.71, 28,36,-16, 21,   30, 66],
[-137,-175,705,.71,.69,.71,20,29,-5,8,   -21, 69],
[-185, 33,531,.70,.58,.74,20,28, 17,-18,  -39, 46],
[ 59,-84,409,.78,.68,.76,21,33,  5,-12,   16, 20],
[-71, 81,499,.78,.59,.76,20,30,-16,  7,  -12, 32],
[ 31,112,642,.69,.58,.66,20,31, 16,-20,   16,105], # ornament wobbles free and dips
[-95,-60,414,.72,.52,.74,20,31,-17, 9,  -14, 26],
[146,143,575,.65,.59,.66,21,34, 15,-22,   42, 93],
[ 70,251,536,.77,.72,.73,23,35,  2,-13,   -3,145], # lagging snowball
[137, 61,612,.75,.63,.68,28,36, 18,-11,   22, 36],
[ -6,-99,684,.78,.59,.73,21,32,-16, 13,  -12, 80],
[  2,202,497,.74,.64,.72,21,31,-13, 19,    6, 71],
[-66,146,352,.74,.68,.72,22,33, 11, -9,   -8, 18],
[-52,-54,569,.74,.64,.71,22,30, -8, 11,   18, 26]])
soft=np.array([.97,.63,.87,.84,.70,.18,.99,.54,.75,.61,.96,.61,.83,.69,.73,.57,.78,.77])
# Non-affine, volume-compensating barrel, pinch, corkscrew and tip curl.
# Progressively stiffer near the face centre than at brim or crown.
def modes(i):
    v=V[i].astype(float)
    half=np.ptp(v,axis=0)*.5
    s=v/half
    x,y,z=s.T
    b=(1-.92*y*y)
    bulge=np.stack([x*(.19*b-.052),-.18*y**3,z*(.20*b-.053)],axis=1)
    neck=np.stack([-x*(.19*b-.05),.16*y**3,-z*(.16*b-.05)],axis=1)
    curve=np.stack([.24*(y*y-.28),-.26*x*y,-.13*(y*y-.28)],axis=1)
    curl=np.stack([.24*y*z, -.09*y*x,-.24*y*x],axis=1)
    return np.stack([bulge,neck,curve,-curve,curl,-curl])*half
M=[modes(i) for i in range(18)]
def surface(i,p,w):
    v=V[i]+np.einsum('a,aij->ij',w,M[i])
    return v*p[7:]@rot(p[3:7]).T+p[:3]
def targets(t):
    row=hero.copy();Ws=[]
    for i,(x,z,y,a,b,c,start,end,lead,trail,side,hop) in enumerate(spec):
        k=soft[i]; p=row[i];rest=hero[i]
        # Independent compression at impact, lateral squeeze while traversing
        # the mouth, and a damped restitution oscillation as each item clears.
        release=smooth((t-start)/(end-start))
        leave=smooth((t-17)/(start-13))
        through=smooth((t-start+1)/(end-start-1))
        pressure=np.exp(-.5*((t-17-.12*(i%3))/.86)**2)
        snap=np.sin(np.pi*through)
        dt=max(0,t-end+1)
        spring=np.exp(-dt*(.20+.02*(i%4)))*np.sin(dt*(.74+.065*(i%5)))
        fade=1-smooth((t-37)/5)
        wave=(.72*snap-.52*spring)*fade
        jiggle=np.sin((t-17)*(.56+.045*(i%5))+.50*i)*leave*(1-release)
        v=(1-release)*np.array([a,b,c])+release
        strain=k*(.195*wave-.125*pressure-.031*jiggle)
        v*=np.array([(1+strain)**(-.58),1+strain,(1+strain)**(-.42)])
        p[7:]=rest[7:]*v
        roll=(lead*(1-release)+trail*wave+6*jiggle)*k
        axis=[(-1)**i*(wave*11+4*jiggle), (9*np.sin(i)+9*jiggle)*(1-release)+wave*6,roll]
        p[3:7]=qmul(axisrot(np.radians(axis)),rest[3:7])
        w=k*fade*np.array([.53*(1-release)+.38*pressure+max(0,-spring)*.86,
            max(0,wave), .53*(1-release)*np.sign(lead)-wave*.76+.26*jiggle,0, .24*jiggle+.72*wave*(-1)**i,0])
        w[3]=max(0,-w[2]);w[5]=max(0,-w[4]);w=np.maximum(0,w)
        # Horizontal path is separate from the vertical recoil. The lower layer
        # takes the first shock, then the top breaks free in an asymmetric wave.
        p[0]=x*.001*(1-release)+rest[0]*release+side*.001*wave
        p[2]=z*.001*(1-release)+rest[2]*release+.016*jiggle+rest[2]*.11*wave
        up=t-17
        emergence=(1-np.exp(-max(0,up)*(.30+.028*(i%4))))
        press=pressure*(.024 if i not in [0,1,4] else .001)
        approach=(1-emergence)*y*.001+emergence*(rest[1]-.19-(.075 if i in [1,4] else 0))
        p[1]=approach*(1-release)+rest[1]*release-press
        ballistic=max(0,1-((t-end+.67)/(4.7+i%3*.37))**2)
        p[1]+=hop*.001*ballistic+.018*spring*fade
        # Transmission of the compression wave through the contents: bottom first,
        # followed by the front row. Different impulses stretch the central silhouettes.
        surge=[0,0,.103,0,0,.037,.043,.185,.105,.121,.168,.062,.065,.067,.089,.069,.177,.096][i]
        up=smooth((t-16.8)/(4.65+.46*(i%3)))*(1-smooth((t-23.5-(i%3))/8.6))
        p[1]+=surge*up
        if i==1 and t<=29:
            top=np.interp(t,np.arange(17,30),[.855,.950,1.023,1.095,1.139,1.168,1.183,1.201,1.217,1.226,1.231,1.244,1.276])
            p[1]+=top-surface(i,p,w)[:,1].max()
        if i==0 and t<20:
            p[1]+=np.interp(t,[17,18,19,20],[.826,.935,1.064,1.144])-surface(i,p,w)[:,1].max()
        if i==4 and t<31:
            p[1]+=np.interp(t,[17,18,19,20,22,24,28,30,31],[.801,.879,.931,.990,1.052,1.131,1.190,1.250,1.32])-surface(i,p,w)[:,1].max()
        if t>=42:p[:]=rest
        Ws.append(w)
    tray=np.interp(t,[0,16,17,18,19,20,21,23,25,27,31,34,37,40,42],[.25,.25,.218,.324,.401,.460,.509,.558,.581,.602,.615,.616,.600,.595,.595])
    return row,np.array(Ws),tray
if __name__=='__main__':
    T,W,Y=map(np.array,zip(*(targets(t) for t in range(96))))
    np.savez(AL/'ideal.npz',frames=T,weights=W,trayY=Y-.164)

