"""Bake continuous object-space PBR corrections back into the original 4K UV layout."""
import sys,io,struct,json,numpy as np
from pathlib import Path
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon'
qa=root/'finish_v2/_qa'
i=int(sys.argv[1]);f=np.load(qa/f'{i}.npz');xyz=f['xyz'];pos=f['pos'];ids=f['ids']
file=next((root/'eye_studio_v1').glob(f'{i:02d}_*/*.glb'))
b=file.read_bytes();s=struct.unpack_from('<I',b,12)[0]+20;m=json.loads(b[20:s])
maps={}
for name in ('BaseColor','Normal','ORM')+(('Emissive',) if i==3 else ()):
    im=next(z for z in m['images'] if name+'_4K' in z['name'])
    v=m['bufferViews'][im['bufferView']];a=s+8+v.get('byteOffset',0)
    maps[name]=(im['name']+'.png',np.array(Image.open(io.BytesIO(b[a:a+v['byteLength']])).convert('RGB')))
_,color=maps['BaseColor'];_,norm=maps['Normal'];_,orm=maps['ORM']
H,W=color.shape[:2];uv=f['uv']*np.array([W,H],'f')
def ramp(a,b,x):
    v=np.clip((x-a)/(b-a),0,1)
    return v*v*(3-2*v)
def mix(a,b,t):
    return a+(np.asarray(b,'f')-a)*np.asarray(t,'f')[...,None]
def brush(index,j,xzd,world,ng,k):
    x,z,d=xzd.T;X,Y,Z=world.T
    c=color[index].astype('f');q=orm[index].astype('f');n=norm[index].astype('f')
    r,g,b=c.T;nx,ny,nz=ng.T
    def lay(t,col,rough,metal=0,normal=.35):
        nonlocal c,q,n
        c=mix(c,col,t);n=mix(n,[128,128,255],t*(1-normal))
        q=mix(q,np.stack((np.full_like(t,255),np.broadcast_to(rough,t.shape),np.broadcast_to(metal,t.shape)),axis=1),t)
    grain=np.sin(x*5.83+z*4.28+d*6.61)*np.sin(z*3.52-d*9.17+x*4.75)
    # A low-amplitude detail pass retains the hand-painted and knit cues,
    # while keeping extreme normal-map spikes from breaking the broad reflections.
    if i not in (3,4,8,11):
        tilt=np.hypot(n[:,0]-128,n[:,1]-128)
        n=mix(n,[128,128,255],.04+.51*ramp(39,118,tilt))
    if i==1:
        star=(j==1268)
        orbit=np.minimum(np.hypot((x+7.6)/11.1,(z-10.9)/11.25),np.hypot((x-16.7)/11,(z-2)/11))
        shell=star*ramp(-31,-18,d)*ramp(1.41,1.16,orbit)
        honey=mix(np.array([249,188,70],'f'),[254,213,128],ramp(.69,1.52,orbit))
        lay(shell,honey,65,221,.23)
        brow=np.minimum(np.hypot((x+2)/9.7,(z-26-.24*(x+2))/3.65),np.hypot((x-22.4)/7.45,(z-17+.82*(x-22.4))/4.2))
        lay(star*ramp(-29,-17,d)*ramp(1.48,.94,brow),[244,193,84],63,219,.19)
        lay(star*.19*ramp(123,203,r)*ramp(101,156,g),[254,196,85],65,217,.77)
        # Keep the original tinsel cutout, spiral eyes and light string untouched.
        fabric=(j==0)*ramp(38,49,Z)*ramp(-2,24,g-r)
        lay(fabric*.17,[34,123,56],181,0,.81)
    if i==2:
        # Neither the mouth rings nor their UVs participate in this pass.
        head=(j==1680)*ramp(241,270,Z)*ramp(-40,-20,d)
        orbit=np.minimum(np.hypot((x+13.7)/15,(z-7.3)/15),np.hypot((x-16)/13.5,(z-7.15)/14))
        sky=mix(np.array([175,207,235],'f'),[233,243,255],ramp(.91,1.42,orbit))
        lay(head*ramp(1.67,1.12,orbit)*ramp(-6,1,z),sky,186,0,.25)
        lay((j==0)*ramp(89,111,Z)*ramp(146,126,r)*.24,[42,40,47],198,0,.72)
    if i==3:
        u=x+5
        # Retain the wool grain and replace the baked black triangular fur and
        # the yellow studio reflection under the new nose. Paint in surface space.
        a=ramp(98,72,abs(u))*ramp(-69,-32,d)*ramp(-92,-68,z)
        t=np.clip((z+37)*.006,.0,.6)
        fur=mix(np.array([179,116,71],'f'),[208,151,100],t)
        fibre=1.7*grain+1.95*np.sin(x*2.52+.16*z+np.sin(d*.37+z*.24)*2.2)+1.6*np.sin(x*.48-z*.23+d*.36)
        face=mix(fur,[244,197,150],.18*np.exp(-((u/45)**2+((z-48)/18)**2)))
        # Orbital shading is warm and broad, uninterrupted by the legacy pupils.
        rad=np.hypot((abs(u)-36)/23,(z-1.4)/20.8)
        face=mix(face,[128,75,63],ramp(1.42,.93,rad)*ramp(-8,1,d))
        face=mix(face,[124,68,66],.45*ramp(1.64,.79,np.hypot((abs(u)-38)/19,(z+11)/13)))
        nose=ramp(1.08,.99,((u/55)**2+((z+51)/29.5)**2))*ramp(10,23,d)
        muzzle=mix(np.array([226,183,139],'f'),[249,218,178],ramp(20,63,d)*.60)
        muzzle=mix(muzzle,[76,40,32],ramp(2.6,.3,abs(u+.65))*ramp(-52,-64,z)*ramp(45,60,d)*.9)
        face=mix(face,muzzle,nose)+fibre[:,None]
        tongue=(x>13)&(z< -52)&(d>18)&(b>g*.89)
        a*=np.where(tongue,0,1)*np.maximum(ramp(-78,-68,z),ramp(0,45,abs(u))*ramp(-85,-69,z))
        a=np.maximum(a,((u>-39)&(u<21)&(z<-22)&(z>-75)&(d>41)).astype('f'))
        a=np.maximum(a,((u>-41)&(u<22)&(z<-22)&(z>-78)&(d>41)&(r>1.52*g)).astype('f'))
        face=mix(face,np.clip(c,face-25,face+24),ramp(48,70,abs(u))*.51)
        lay(a,face,182+3*grain,0,.48)
        # Emission from the old, merged polygonal nose no longer belongs on
        # the muzzle. The antler lights live on independent mesh islands.
        maps['Emissive'][1][index]=0
        n=mix(n,[128,128,255],ramp(36,23,abs(u))*ramp(-37,-50,z)*ramp(36,56,d)*.68)
    if i==4:
        # Softly toasted cookie. Preserve the small porous relief from the bake,
        # remove old white pupil fragments and stray icing on both cheeks.
        a=ramp(66,50,abs(x))*ramp(-72,-62,z)*ramp(44,33,z)*ramp(-32,-15,d)
        crumb=(np.sin(2.15*x+1.33*d)*np.cos(2.66*z-.71*d)*np.sin(.44*x+.62*z))**6
        freckles=3.4*grain-24*crumb+2.3*np.sin(.39*x+.19*d+.46*z)
        blush=np.exp(-((abs(x)-44)/12)**2-((z+22)/11)**2)
        face=mix(np.array([191,109,52],'f'),[210,129,66],ramp(57,2,abs(x))*.64)
        face=mix(face,[211,80,49],.42*blush)+freckles[:,None]
        u=abs(x)
        lip=((u/30.1)**3.4+(abs(z+41.1+2.2*np.minimum(u/24,1))/ (13.75+3.95*ramp(0,20,u)))**3.4)**(1/3.4)
        inside=ramp(1.05,.92,lip)*ramp(4,-2,d)
        a*=1-ramp(32,43,z)*ramp(207,235,g)
        a*=1-ramp(49,58,abs(x))*ramp(160,225,g)
        lay(a,face,178+grain*5,0,.59)
        lay(inside*ramp(-17,-6,d),[61,17,13],202,0,.22)
        floor=ramp(1.06,.87,lip)*ramp(-34,-41,z)*ramp(1,-7,d)
        tongue=mix(np.array([62,11,14],'f'),[193,46,65],ramp(-30,-17,d)*ramp(-39,-48,z))
        lay(floor,tongue,151,0,.26)
        # The overhead roll of snow is mapped in the same spatial coordinate
        # system as the frosting border so the join survives atlas seams.
        edge=43+3.85*np.cos((x+26)*.24)-8*ramp(-34,-46,x)+10.2*ramp(-2,9,x)
        glaze=ramp(-.67,.67,z-edge)
        frosting=mix(np.array([203,122,63],'f')+(grain*2.5)[:,None],[249,240,223],glaze)
        lay(ramp(48,39,abs(x))*ramp(-39,-15,d)*ramp(31,36,z)*ramp(74,59,z),frosting,167,0,.32)
        lower=ramp(65,48,abs(x))*ramp(-16,1,d)*ramp(-57,-63,z)*ramp(-81,-74,z)
        lay(lower,mix(np.array([198,115,58],'f'),[251,236,215],ramp(-69,-71,z+1.1*np.cos(.34*x))),172,0,.41)
    if i==5:
        # Restore the narrow candy stripes near the spiral-eye character. The
        # source syrup and its separate transmissive/transparent shell survive.
        cane=(j==2698)*ramp(-17,-10,d)
        orbit=np.minimum(np.hypot((x+7.95)/5.05,(z-9.2)/5.25),np.hypot((x-3.15)/5.71,(z-11.7)/5.95))
        lay(cane*ramp(1.39,1.13,orbit),[226,62,62],76,0,.17)
        smile=cane*ramp(-7,-4,z)*ramp(1,-1,z)*ramp(9,6,abs(x+1.6))
        lay(smile*ramp(68,174,g)*.68,[254,237,214],95,0,.33)
        bow=(j==1584)
        lay(bow*ramp(12,59,r-g)*.37,[190,10,23],68,0,.48)
        for a in (-1,1):
            xx=a*(x+1.8)
            brow=ramp(1.2,.96,np.hypot((xx-8.35)/3.7,(z-18.2+.24*(xx-8.35)-a*1.85)/1.65))
            lay(cane*brow*ramp(100,55,g)*.94,[119,21,24],88,1,.23)
        for bx,bz in [(-9.5,16.6),(3.05,20.27)]:
            skin=ramp(1.42,1,np.hypot((x-bx)/5.3,(z-bz)/3.66))*ramp(-22,-12,d)*(j==2698)
            stripe=mix(np.array([208,20,27],'f'),[246,234,225],ramp(-3,-1,x))
            lay(skin,stripe,84,0,.21)
        # Continuous diagonal stripes in local millimetres through the brow zone.
        distance=abs(np.remainder(x+10.25-.475*(z-20)+9,18)-9)
        stripe=ramp(4.62,4.39,distance)
        ivory=mix(np.array([245,233,221],'f'),[216,19,28],stripe)
        band=ramp(10.7,15,z)*ramp(30.5,25,z)*ramp(18,13,abs(x+2))*ramp(-21,-12,d)*(j==2698)
        lay(band,ivory,82,0,.27)
        arm=(j==2698)*ramp(8,10,x)*ramp(19,15,x)*ramp(3.6,1.8,abs(z+7.8))*ramp(-20,-16,d)
        lay(arm,[217,29,34],82,0,.32)
        # Close the gap above the grin between two enamel stripes.
        lay(cane*ramp(1.4,.8,np.hypot((x+2)/5.5,(z-.5-.18*(x+2))/1.6))*ramp(-11,-6,d),[253,232,214],91,0,.18)
    if i==6:
        # The separate crystalline shell remains sharp and optically clear.
        hat=(j==0)
        orbit=np.minimum(np.hypot((x+21)/16,(z-1)/16.5),np.hypot((x-18)/16.4,(z-2.35)/16.8))
        ice=mix(np.array([98,142,183],'f'),[230,242,250],ramp(.94,1.52,orbit))
        lay(hat*ramp(-26,-10,d)*ramp(1.75,1.10,orbit),ice,196,0,.21)
        lay(hat*ramp(77,48,Z)*.14,[226,240,247],214,0,.82)
    if i==7:
        # Lacquered bells, warm brass hammers and retained expressive brows.
        bell=(j==1692)|(j==2285)
        orbit=np.minimum.reduce([np.hypot((x-h)/6.3,(z-v)/6.65) for h,v in [(-38.6,-.25),(-25.65,.14),(24.25,4.4),(37.2,4.6)]])
        lay(bell*ramp(1.33,1.025,orbit)*ramp(-15,-8,d),[246,187,77],63,206,.19)
        lay(bell*ramp(48,80,r-g*.72)*ramp(17,71,g-b)*.43,[246,193,82],55,225,.57)
        lay(((j==2157)|(j==2743))*.75,[226,153,50],68,212,.58)
        beret=(j==0)*ramp(33,78,r-g)
        lay(beret*.30,[183,24,37],181,0,.65)
    if i==8:
        base=(j==0)
        # Torn cream lining, ruby paper and gold tape, including the reverse.
        box=base*box_faces[k]
        lay(box,np.array([43,39,44],'f')+grain[:,None],173,2,.08)
        exterior=base*(1-box)
        C=np.maximum(abs(X+2),abs(Y+2))
        # Inside and outside of a paper fold meet at an actual crease.
        inner=ramp(10,-12,nx*X-nz*Y)*ramp(39,53,Z)
        inner=np.maximum(inner,ramp(76,71,C)*ramp(29,49,Z))
        inner=np.maximum(inner,ramp(.51,.77,ny)*ramp(50,68,Z))
        inner*=ramp(14,25,Z)
        inner*=ramp(95,86,-Y)*ramp(103,92,abs(X))
        inner*=ramp(5,18,abs(X-2))+(1-ramp(5,18,abs(X-2)))*ramp(-90,-77,Y)
        inner=np.maximum(inner,ramp(12,1,abs(C-79))*ramp(3,-22,nx*X-nz*Y)*ramp(18,37,Z))
        red=np.array([181,19,41],'f')+(grain*1.45+np.sin(X*.08+Y*.1+Z*.12)*3.5)[:,None]
        lining=np.array([245,211,178],'f')+grain[:,None]*3
        ribbon=np.minimum(abs(X-2),abs(Y+2))
        lid=(j==1690)
        U=.93706*X+.20577*Y+.28214*Z-53.58
        V=-.23752*X+.96806*Y+.08322*Z-27.28
        ribbon=np.where(lid,np.minimum(abs(U),abs(V)),ribbon)
        stripe=ramp(15.1,14.1,ribbon)
        gold=np.array([251,191,96],'f')+(grain*1.65+3*np.cos(ribbon*3.1))[:,None]
        gold=mix(gold,[255,228,158],ramp(1.1,.12,abs(ribbon-12.4)))
        col=mix(red,gold,stripe)
        inner=np.where(lid,0,inner)
        col=mix(col,lining,inner)
        mask=np.maximum(exterior*ramp(3,12,Z),lid.astype('f'))
        lay(mask,col,138-62*stripe+inner*(42+62*stripe),stripe*172*(1-inner),.16)
        # Fully gilded bow. Preserve fine metallic relief in each loop.
        lay((j==2184).astype('f'),[242,179,75],59,221,.52)
    if i in (9,10):
        if i==9:
            orbit=np.minimum(np.hypot((x+24.65)/19.4,(z+1.3)/19.7),np.hypot((x-22.9)/19.9,(z-1.65)/19.9))
            case=np.array([190,9,18],'f')
            shine=63
            # Fill the bumpy candy glaze but retain the deliberate taffy strands.
            coat=(j==0)*ramp(30,73,r-g)*ramp(132,75,b)
            lay(coat*.36,case,60,0,.26)
            # Retain the apple worm's small hat and painted smile.
            worm=(j==2253)*ramp(-63,-73,Y)*ramp(199,206,Z)*ramp(220,214,Z)*ramp(16,9,abs(X-65))
            lay(worm*ramp(-30,12,g-r)*.25,[148,196,65],95,0,.44)
        else:
            orbit=np.minimum(np.hypot((x+33.3)/22.5,(z+1.55)/23),np.hypot((x-27.3)/23.35,(z+1.4)/23))
            case=np.array([169,8,29],'f')
            shine=58
            lay(ramp(136,200,r)*ramp(55,91,g)*ramp(24,59,g-b)*.43,[245,186,72],56,225,.41)
            lay(ramp(143,196,Z)*ramp(102,178,r)*ramp(86,120,g)*ramp(12,39,g-b)*.41,[247,183,63],52,220,.33)
        # Eye sockets, graded burgundy into the glazed body.
        field=(j==0)*ramp(-27,-9,d)*ramp(1.41,1.14,orbit)
        skin=mix(case,[115,9,23],ramp(1.29,.93,orbit)*.76)
        lay(field*ramp(29,20,z),skin,shine+14,3,.14)
        # Retain inset enamel and shaded tooth gaps, suppress red bake bleed.
        teeth=(j==0)*ramp(-23,-35,z)*ramp(-80,-68,z)*ramp(45,34,abs(x))*ramp(-40,-17,d)
        lay(teeth*ramp(64,135,g)*ramp(101,50,r-g)*.75,[243,219,193],106,0,.26)
        u=x+2.8
        if i==10:
            depth=d+.0092*u*u-.39*(z+49)
            jaw=teeth*ramp(1,-2.3,depth)*ramp(-19,-11,depth)*ramp(-32,-42,z)*ramp(-67,-60,z)
            lay(jaw,[241,218,190],108,0,.15)
        if i==9:
            depth=d+.007*u*u
            lower=teeth*ramp(-48,-52,z)*ramp(-60,-56,z)*ramp(-18,-12,depth)*ramp(-1,-4,depth)
            upper=teeth*ramp(-29,-36,z)*ramp(-46,-40,z)*ramp(-8,-2,depth)*ramp(8,5,depth)
            lay(np.maximum(lower,upper)*ramp(25,18,abs(u)),[242,214,183],106,0,.18)
    if i==11:
        # Knit follows the original toe outside the soft rim. Bleed green into
        # folded triangles instead of leaving the old jagged red slivers.
        u=x-.25;h=z-.095*x
        ring=np.hypot(u/19.4,h/10.45)
        a=ramp(2.18,1.47,ring)*ramp(-15,-4,d)*ramp(34,24,abs(u))
        fibre=np.sin(x*2.12+.44*np.sin(z*1.86)+.18*d)+grain
        fabric=np.array([75,141,94],'f')+(fibre*6.7+4*np.sin(x*1.44+z*.43))[:,None]
        inner=ramp(1.09,.93,ring)
        col=mix(fabric,[26,40,45],inner)
        a=np.maximum(a,ramp(2.31,1.71,ring)*ramp(-12,1,d)*ramp(23,16,abs(u)))
        lay(a,col,218,0,.17)
        n=mix(n,[128,128,255],ramp(2.25,1.53,ring)*ramp(-10,2,d)*.45)
    if i==12:
        snow=(j==0)*ramp(143,202,g)*ramp(50,15,abs(r-b))
        lay(snow*.54,[230,239,251],198,0,.54)
        brick=(j==0)*ramp(18,44,r-g)*ramp(172,155,Z)*ramp(22,45,Z)
        lay(brick*.14,[145,57,41],193,0,.6)
        boot=(j==1698)*ramp(259,308,Z)*ramp(140,62,r)
        lay(boot*.79,[38,31,32],84,9,.54)
        pant=(j==1698)*ramp(36,102,r-g)
        lay(pant*.39,[194,24,32],161,0,.51)
    color[index]=c.clip(0,255).round().astype('uint8')
    orm[index]=q.clip(0,255).round().astype('uint8')
    norm[index]=n.clip(0,255).round().astype('uint8')
if i==8:
    # Separate the dark spring character from the torn gift-wrap by face rather
    # than a volume mask: some of the two facing surfaces are only 1 mm apart.
    x,y,z=pos.transpose(2,0,1)
    box_faces=((x.min(1)>-61)&(x.max(1)<51)&(y.min(1)>-88)&(y.max(1)<34)&(z.max(1)>86)&(z.mean(1)>70)).astype('f')
def raster():
    # Sample barycentric coordinates and include four texels of edge dilation.
    # Record the best coverage first so neighbouring islands cannot overwrite interiors.
    coverage=np.full((H,W),-5,'f');owner=np.full((H,W),-1,np.int32)
    bary=np.zeros((H,W,2),'f')
    for k,t in enumerate(uv):
        (x0,y0),(x1,y1)=np.maximum(t.min(0).astype(int)-5,0),np.minimum(t.max(0).astype(int)+6,[W,H])
        if x0>=x1 or y0>=y1:continue
        m=np.column_stack([t,np.ones(3,'f')])
        if abs(np.linalg.det(m))<.001:continue
        m=np.linalg.inv(m)
        x=np.arange(x0,x1,dtype='f')+.5;y=np.arange(y0,y1,dtype='f')[:,None]+.5
        b=[x*p+y*q+r for p,q,r in m.T]
        h=np.linalg.norm(m[:2],axis=0)
        weight=np.minimum(np.minimum(b[0]/h[0],b[1]/h[1]),b[2]/h[2])
        rect=np.s_[y0:y1,x0:x1];win=weight>coverage[rect]
        coverage[rect][win]=weight[win];owner[rect][win]=k
        for r in [0,1]:bary[rect][:,:,r][win]=b[r][win]
    normal=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    normal/=np.linalg.norm(normal,axis=1,keepdims=True).clip(1e-9,None)
    active=np.ones(len(ids),bool)
    if i in (3,4,11):active=ids==0
    if i==8:active=(ids==0)|(ids==2184)|(ids==1690)
    for y in range(0,H,80):
        row=owner[y:y+80];v,u=np.where((row>=0)&active[row]);k=row[v,u];v+=y
        if len(v)==0:continue
        b=bary[v,u];w=np.column_stack((b,1-b.sum(1))).clip(0,1);w/=w.sum(1)[:,None]
        brush((v,u),ids[k],np.einsum('ij,ijk->ik',w,xyz[k]),np.einsum('ij,ijk->ik',w,pos[k]),normal[k],k)
raster()
def save(pair):
    name,v=pair
    Image.fromarray(v).save(qa/name,compress_level=3)
with ThreadPoolExecutor(3) as pool:list(pool.map(save,maps.values()))
print('Baked',i,flush=True)
