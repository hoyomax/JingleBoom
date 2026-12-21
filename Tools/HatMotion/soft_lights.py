"""Two travelling pulses on the authored wire. Every bulb keeps its own hue."""
import json
import numpy as np
from export_v3 import TREE
from stage import W,H

L=json.loads((TREE/'layout.json').read_text(encoding='utf-8-sig'))['lights']
TINT=np.asarray([row['color'] for row in L])
assert len(L)==15
# Bright red and amber on the wire, slightly warmer at the centre.
TINT=TINT**1.42
PERIOD=2.8


def level(t):
    delta=(t/PERIOD*len(L)-np.arange(len(L)))%(len(L)/2)
    delta[delta>len(L)/2-1.55]-=len(L)/2
    u=np.clip(np.where(delta<0,1+delta/1.55,1-delta/3.5),0.,1.)
    return .045+.955*u*u*(3-2*u)


def spots(t,track):
    for j,((x,y,r,v),a) in enumerate(zip(track,level(t))):
        if v<=0: continue
        power=a*np.sqrt(v)
        if power<.009: continue
        yield x,y,r,TINT[j],power


def particles(t,track,buf):
    for x,y,r,c,p in spots(t,track):
        buf.extend([(x,y,12.5*r,1,0,*c,.69*p,0),
                    (x,y,6.8*r,1,.27,*c,1.2*p,.22*p),
                    (x,y,3.3*r,1,.27,*c,1.2*p,.17*p),
                    (x,y,2.15*r,1,0,1.,.9,.65,.99*p,0)])


def project(balls,j,vp):
    # Resolve occlusions in the same camera space, including a stabilized cuff.
    q=vp@balls.suit.world[j]
    h=balls.xy[j]@q[:,:3].T+q[:,3]
    w=h[:,3]
    xy=(h[:,:2]/w[:,None]*[1,-1]+1)*[W/2,H/2]
    r=balls.radii*np.linalg.norm(q[0,:3])*W/2/w
    depth=balls.studio.final.read(components=1,attachment=-1,dtype='f4',alignment=1)
    z=np.frombuffer(depth,'<f4').reshape(H,W)[::-1]
    a=np.arange(12)*np.pi/6
    taps=np.vstack([[0.,0.],.62*np.column_stack((np.sin(a),np.cos(a)))])
    px=np.floor(xy[:,None]+r[:,None,None]*taps).astype(int)
    d=.04008/(2.004-2*z[px[:,:,1].clip(0,H-1),px[:,:,0].clip(0,W-1)])
    radius=balls.radii*np.linalg.norm(q[3,:3])
    ok=(d>w[:,None]-radius[:,None]*1.13)&(d<w[:,None]+radius[:,None]*.7)
    vis=np.clip((ok.sum(1)-1)/8,0.,1.)
    return np.column_stack((xy,r,vis))


def halo(rgb,t,track):
    # Small screen-blend patches for the macro passes. The source plate is bottom-up RGB.
    rgb=rgb[::-1]
    for x,y,r,c,p in spots(t,track):
        ext=9*r
        l,b=max(int(x-ext),0),max(int(y-ext),0)
        u,d=min(int(x+ext+1),W),min(int(y+ext+1),H)
        if l>=u or b>=d:continue
        X=(np.arange(l,u,dtype='f')+.5-x)/r
        Y=(np.arange(b,d,dtype='f')[:,None]+.5-y)/r
        rr=X*X+Y*Y
        rim=.24*np.exp(-.037*rr)+.56*np.exp(-.18*rr)+.91*np.exp(-.72*rr)
        spike=np.exp(-.16*rr-7*np.minimum(abs(.961*X+.276*Y),abs(.961*Y-.276*X)))
        glow=(p*rim+.45*p*p*spike)[...,None]*c.astype('f')
        core=(p*np.exp(-1.5*rr))[...,None]*np.array([1,.92,.68],'f')
        patch=rgb[b:d,l:u]
        patch[:]=255.-(255.-patch.astype('f'))*(1.-np.minimum(glow,1.))*(1.-core)+.49
