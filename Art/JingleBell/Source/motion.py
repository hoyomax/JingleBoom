"""Editable assembly timeline. Physical secondary motion is integrated at 240 Hz."""
FPS=s.render.fps
for frame,title in [(1,'01   Pick up'),(30,'02   Unseal'),(57,'03   Open'),(69,'04   Load'),(89,'05   Close'),(106,'06   Locked'),(114,'07   Push'),(125,'08   Compress'),(132,'09   Extend'),(138,'10   Fire'),(145,'11   Rebound'),(166,'12   Reset')]:
    s.timeline_markers.new(title,frame=frame)
def prop(ob,ch,values):
    for f,v in values:
        setattr(ob,ch,v);ob.keyframe_insert(data_path=ch,frame=f)
def xyz(ob,seq):
    prop(ob,'location',[(f,S*V(p)) for f,*p in seq])
def rot(ob,seq):
    prop(ob,'rotation_euler',[(f,tuple(radians(a) for a in p)) for f,*p in seq])
def unit(ob,k,seq):
    base=tuple(ob.rotation_euler[:])
    rot(ob,[(f,*[v if i==k else 0 for i in range(3)]) for f,v in seq])
xyz(root,[(1,.34,.42,-2.06),(4,.327,.421,-2.02),(16,-.022,.04,.079),(21,-.041,-.012,.12),(29,0,0,0),(57,0,0,0),(77,0,0,-.03),(88,0,0,0),(102,0,0,0),(106,.01,0,-.065),(113,0,0,0),(124,.012,0,.016),(131,.11,0,.026),(135,.015,0,.02),(138,.051,0,.024),(141,.477,.023,.193),(145,.35,.01,.174),(152,-.074,0,-.041),(161,.036,0,.023),(176,0,0,0),(192,0,0,0)])
rot(root,[(1,6,-17,-8),(6,5,-12,-7),(18,-2.5,3,1),(30,0,0,0),(36,.2,0,0),(52,-.6,0,0),(57,0,0,0),(78,-2,.5,-2),(88,0,0,0),(102,.5,-.5,0),(106,1,-1.5,0),(112,0,0,0),(125,-.4,-1,0),(132,0,1.5,1),(137,0,.1,0),(142,-3,7,-1),(146,-1.7,6,.3),(153,.9,-1.6,0),(161,-.6,.7,0),(172,0,0,0),(192,0,0,0)])
unit(hinge,0,[(1,0),(29,0),(33,-6),(47,-129),(52,-146),(57,-143),(88,-143),(91,-139),(102,-21),(105,0),(107,-2.25),(110,0),(192,0)])
unit(pin,1,[(1,-117),(16,-102),(23,-124),(31,-109),(42,4),(52,58),(57,44),(64,48),(73,29),(79,-79),(82,-52),(87,-65),(97,-67),(106,-16),(110,-33),(116,-27),(121,63),(126,119),(129,101),(133,126),(136,118),(140,-131),(143,-81),(148,-123),(154,-93),(164,-117),(192,-117)])
press=[(1,0),(114,0),(117,.025),(121,.124),(123,.132),(129,.131),(134,.131),(139,.118),(142,0),(144,.014),(147,0),(192,0)]
xyz(button,[(f,*(piv[button]+Y*v)) for f,v in press])
travel=[(1,0),(112,0),(116,.012),(122,.079),(125,.092),(127,.089),(129,-.182),(131,-.635),(132,-.729),(134,-.651),(137,-.692),(140,-.667),(143,-.307),(148,.043),(152,-.09),(157,.022),(164,-.004),(169,0),(192,0)]
xyz(slide,[(f,x,0,0) for f,x in travel])
prop(extend,'value',[(f,(.093-x)/.826) for f,x in travel])
xyz(ball,[(1,1.446,-.205,4.6),(59,1.446,-.205,4.6),(63,1.446,-.205,2.79),(67,1.446,-.205,1.983),(70,1.446,-.18,1.626),(75,1.446,-.176,.495),(78,1.446,-.094,.075),(80,1.446,-.05,.123),(85,1.446,0,0),(106,1.446,0,0),(115,.97,0,0),(123,.232,0,0),(130,.15,0,0),(132,-.187,0,0),(134,-1.085,0,0),(136,-2.721,0,0),(138,-4.631,0,0),(140,-6.873,0,0),(144,-12,0,0),(192,-12,0,0)])
prop(ball,'scale',[(f,(v,)*3) for f,v in [(1,0),(58,0),(59,1),(144,1),(145,0),(192,0)]])
# Simulate a pivot, a coupled lower bob and a pair of independently damped silk loops.
base={}
for f in range(1,193):
    s.frame_set(f)
    base[f]=(root.location.copy(),slide.location.x,root.rotation_euler.copy(),hinge.rotation_euler.x)
dt=1/(FPS*8)
pend=pvel=child=cvel=lean=lvel=0.
silk=[[0.,0.] for i in range(5)]
trace=[]
for f in range(1,193):
    p,x,a,h=base[f];pp,xx,aa,hh=base[max(f-1,1)];pn,xn,an,hn=base[min(f+1,192)]
    ax=(pn.x+pp.x-2*p.x)*900;az=(pn.z+pp.z-2*p.z)*900
    frontax=(xn+xx-2*x)*900+ax
    for step in range(8):
        pacc=((9.81+max(-6,min(az,8)))*sin(a.y-pend)+max(-22,min(ax,22))*cos(pend))/.062-4.24*pvel
        pvel+=dt*pacc;pend+=dt*pvel
        if abs(pend)>1.01:pend=copysign(1.01,pend);pvel*=-.42
        cvel+=dt*(.8*pacc-385*child-7.1*cvel)
        child+=dt*cvel
        lvel+=dt*(-157*lean-5*lvel+.31*(hn+hh-2*h)*900-ax*2.4)
        lean+=dt*lvel
        for j,(freq,loss,gain) in enumerate([(24,11,3.8),(19.7,6,7.2),(17.3,5.6,6.6),(18.3,7.3,5.1),(15.3,6.8,4)]):
            z,v=silk[j]
            v+=dt*(-freq*freq*z-loss*v+gain*(frontax-.64*az)+.33*(hn+hh-2*h)*900)
            z+=dt*v
            silk[j]=[z,v]
    def damp(v,b):return b*tanh(v/b)
    def key(o,u,v,w):
        o.rotation_euler=(u,v,w);o.keyframe_insert(data_path='rotation_euler',frame=f)
    wob=damp(lean,.146)
    key(sway,wob,-pend,wob*.41)
    key(bell,wob*.6,-damp(child,.49),.75*pend)
    z=[q[0] for q in silk]
    key(bow,.19*wob,-damp(z[0],.137),wob*.28)
    for i,sign in enumerate([-1,1]):
        y=damp(z[i+1],.427)
        key(wings[i],sign*.52*y,-.81*y,sign*.68*y)
        y=damp(z[i+3],.212)
        key(tails[i],sign*.64*abs(y),-.25*y,sign*.83*y)
    trace.append((f,degrees(pend),degrees(wob),degrees(damp(z[1],.427))))
for ob in [*list(piv),spring.data.shape_keys]:
    if ob.animation_data and ob.animation_data.action:
        ob.animation_data.action.name='AN_'+ob.name.replace('CTRL_','')+'_01'
        for layer in ob.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for key in fc.keyframe_points:
                            key.handle_left_type=key.handle_right_type='AUTO_CLAMPED'
                        fc.update()
s.frame_set(57)
print('DYNAMICS',[(min(row[i] for row in trace),max(row[i] for row in trace)) for i in (1,2,3)])

