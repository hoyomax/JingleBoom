# Cross sections of the two bias-cut loops in the reference camera.
# The section is lofted in true 3-D along the ribbon width, with separate turned rims.
def section_projector():
    az,el=map(radians,(34.84,19.20))
    d=V((-sin(az)*cos(el),-cos(az)*cos(el),sin(el)))
    eye=V((-.155,0,-.004))+17.23*d
    h=Z.cross(d).normalized();v=d.cross(h).normalized()
    anchor=V((-2.263,0,1.137))
    lens=1152*74/36
    def unproject(x,y,plane):
        aim=anchor-eye+((eye-anchor).dot(d)/lens)*(h*(x-328)+v*(376-y))
        return eye+aim*((plane-eye.x)/aim.x)
    return unproject
cut=section_projector()
near=[(315,378),(326,377),(337,372),(348,365),(358,362),(367,363),(375,368),(381.5,377),(385,388),(385.8,399),(384.6,410),(381,419),(374.5,425),(366,426.5),(357,424.5),(349,419),(341,411),(334,402),(328,394),(320,389)]
far=[(320,379),(306,363),(294,348),(282,334),(272,323),(262,316),(253,313),(246,314),(240,319),(236.5,328),(236.5,339),(239,350),(244,360),(251,368),(260,374),(270,377),(280,379),(292,380),(304,381),(315,382)]
satin=mat('Satin • Ruby warp','A81C20',.55,.304,coat=.13)
satin_back=mat('Satin • Inner fold','771217',.34,.423)
satin_edge=mat('Satin • Rolled hem','BC3128',.47,.32)
for i,sign in enumerate([-1,1]):
    batch('Satin_loop_'+str(i+1),deco,wings[i])
    corners=[cut(x,y,-2.475+.117*(max(0,1-abs(x-319)/40))**2) for x,y in [near,far][i]]
    # Tuck both selvages inside the keeper before flaring them.
    if i==0:
        corners[0]=V((-2.345,-.062,1.147));corners[1]=V((-2.374,-.164,1.19))
        corners[2].z-=.001;corners[2].x+=.013;corners[3].z-=.007
        corners[-1]=V((-2.345,-.058,1.116));corners[-2]=V((-2.365,-.192,1.10))
    else:
        corners[0]=V((-2.343,.026,1.159));corners[1]=V((-2.378,.072,1.218))
        corners[2].z-=.018;corners[2].x+=.019
        corners[-2]=V((-2.364,.071,1.112));corners[-1]=V((-2.342,.027,1.12))
    rings=[];l=len(corners)
    for offset,edge in [(0,.009),(.013,0),(.053,0),(.14,0),(.201,0),(.27,0),(.356,0),(.422,0),(.427,.012),(.412,.026),(.23,.030),(.038,.030),(.009,.026)]:
        shape=[]
        u=offset/.427
        for j,q in enumerate(corners):
            t=j/l*tau
            a=corners[(j+1)%l]-corners[j-1];n=V((0,a.z,-a.y)).normalized()
            if n.dot(V((0,sign*.625,1.252))-q)<0:n=-n
            vol=sin(pi*u)
            
            fac=min(1,abs(q.y)/.25)
            stretch=(.68+.32*fac)*offset
            pleat=.011*sin(5.7*pi*u+.35*cos(t))+.019*vol*sin(3*t+u*pi*.7)-.021*vol
            ridge=.008*cos(2*t+u*2)+.008*sin(5*pi*u+t)
            k=q+X*stretch+n*(edge+pleat)+Z*(ridge+.019*u)
            k.y+=sign*.03*u-.039*sign*vol*(.6-.4*cos(t))
            if not i:
                k.y-=.094*u*fac
                k.z-=.063*u**1.4*fac*max(0,sin(t+.49))
                k.z+=.029*u*fac*max(0,-sin(t))
            k.z+=.011*sin(4*pi*u+1.26*t)*max(.0,1.05-abs(q.y))
            shape.append(k)
        rings.append(points(shape))
    for k,row in enumerate(rings):
        b=rings[(k+1)%len(rings)]
        for j in range(l):
            face([row[j-1],row[j],b[j],b[j-1]],satin_edge if k in (0,7,8,12) else satin_back if k in (9,10,11) else satin)
    finish(68)
batch('Pinched_silk',deco,bow)
rows=[]
for along,rd in [(-.177,.103),(-.156,.146),(-.124,.158),(-.098,.142),(-.066,.166),(-.024,.175),(.008,.166),(.033,.155),(.058,.163),(.106,.15),(.134,.158),(.158,.141),(.163,.071)]:
    strip=[]
    for j in range(14):
        a=tau*j/14
        radius=rd+.007*sin(3*a+along*13)+.004*cos(5*a+along*17)
        strip.append((-2.263+cos(a)*radius*1.24,along+.035*sin(a+.25)+.013*cos(2*a+along*14),1.137+sin(a)*radius*.91-.092*along))
    rows.append(points(strip))
for u,v in zip(rows,rows[1:]):
    for j in range(14):face([u[j-1],u[j],v[j],v[j-1]],satin)
face(rows[0],satin);face(rows[-1],satin)
finish(62)
for i,sign in enumerate([-1,1]):
    batch('Swallowtail_'+str(i+1),deco,tails[i])
    strip=[]
    for j in range(10):
        row=[]
        for k in range(5):
            w=(k-2)*.5;t=j/9
            a=(.034+(.973-.238*i)*t+abs(w)*.165*t**7)
            r=1.047+.046*(1-t)**2+.025*t**4+.013*cos(w*4.15+t*4)
            if i:r+=.135*t**5+.037*sin(pi*1.93*t)
            x=-2.27+.009*t+(.088+.107*t)*w-.346*t*t*i
            if i:
                a=.042+.585*t+.025*abs(w)*t**6+.036*w*t
                r+=.089*w*t+.051*t**7
            row.append(P(x,r,-a*sign))
        strip.append(points(row))
    for a,b in zip(strip,strip[1:]):
        for j in range(4):face([a[j],a[j+1],b[j+1],b[j]],satin)
    finish()

