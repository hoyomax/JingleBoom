# Brass split bell, loose eye and ring.
batch('Split_ring',deco,sway)
torus((-.018,-1.184,-.535),Y,.15,.015,gold,18,5)
finish()
batch('Sleigh_bell',deco,bell)
bellc=V((-.018,-1.184,-.845))
torus(bellc+Z*.133,X,.041,.013,shine,9,5)
lat(bellc,Z,[(-.127,.034),(-.108,.073),(-.06,.108),(-.02,.123),(-.012,.134),(.008,.134),(.017,.115),(.068,.103),(.104,.073),(.12,.045)],16,shine,caps=True)
for j in range(4):
    n=rad(0);a=tau*j/4+.11;d=sin(a)*X-cos(a)*Y
    cyl(bellc+.085*d-Z*.062,bellc+.117*d-Z*.062,.021,coal,8,False)
    tube([bellc+.116*d-Z*.065,bellc+.083*d-Z*.105,bellc+.025*d-Z*.129],.009,coal,4)
finish()
# Folded, serrated holly leaves anchored to both shells
def leaf(base,a,angle,length,width):
    rootx,r=base
    def lp(t,w):
        u=length*t;v=width*w
        h=r+.022+.033*sin(t*pi)+.023*t+.038*(1-abs(w))+.025*sin(w*3.4+t*5)
        return P(rootx+cos(angle)*u-sin(angle)*v,h,a-(sin(angle)*u+cos(angle)*v)/r)
    path=[(0,.025),(.16,.57),(.22,.99),(.35,.781),(.5,.78),(.605,1),(.685,.56),(.815,.37),(1,0)]
    l=points([lp(t,w) for t,w in path[:-1]]);u=points([lp(t,0) for t,w in path]);rgt=points([lp(t,-w) for t,w in path[:-1]])
    for j in range(8):
        for edge in (l,rgt):
            f=[edge[j],edge[j+1],u[j+1],u[j]] if j!=7 else [edge[j],u[j+1],u[j]]
            face(f,holly)
    tube([lp(t,0)+rad(a)*.004 for t in (0,.24,.52,.79,.975)],[.009,.008,.007,.005,.002],vein,4)
for i,(x,r,a,par) in enumerate([(-1.356,.942,1.53,slide),(2.616,.954,1.613,root)]):
    batch('Winterberry_'+str(i+1),deco,par)
    for angle in ([2.328,3.925] if not i else [2.126,.975,-.834]):
        leaf((x,r),a,angle,.48 if not i else .355,.143 if not i else .117)
    for j in range(3):
        t=.47+j*tau/3
        orb(P(x+.091*cos(t),r+.117,a+.082*sin(t)),.078,berry,9,5)
    finish()
batch('Festoon',deco,slide)
def cord(a):return P(-1.325+.061*sin(a*5+.5),.942,a)
tube([cord(tau*j/36) for j in range(36)],.02,dark,4,True)
for j in range(14):
    a=tau*(j+.27)/14
    if abs(a-1.57)<.39:continue
    d=rad(a)*.63-tanv(a)*.48-X*.43
    c=cord(a)
    cyl(c,c+.091*d,.028,brown,5,caps=False)
    lat(c,d,[(.078,.022),(.109,.032),(.158,.027),(.19,.007)],5,lamps[(1,2,0,1,2,0,1,3,2,0,1,3,0,2,3)[j]])
finish()
batch('Pine_boughs',deco,slide)
for j in range(12):
    a=j*tau/12
    def branch(t,w):
        return P(-.942+.629*t,.733+.042*sin(pi*t)+.051*abs(w),a+.19*t+.169*w)
    tube([branch(t,0) for t in [0,.5,1]],.016,brown,4)
    for k in range(11):
        for sign in [-1,1]:
            t=.32+k*.06
            f=points([branch(t,0),branch(t-.047,0),branch(t-random.uniform(.21,.329),sign*random.uniform(.61,1.09))])
            face(f,random.choice([forest,holly,forest,forest]),smooth=False)
finish()
batch('Parcel_placeholder',demo,root,(1.446,0,0))
orb((1.446,0,0),.407,ice,18,11)
ball=finish()


