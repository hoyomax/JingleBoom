"""Bake continuous object-space PBR corrections back into the original 4K UV layout."""
import sys,io,struct,json,numpy as np
from pathlib import Path
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon'
qa=root/'atelier_v7/_qa'
i=int(sys.argv[1]);f=np.load(qa/f'geo{i}.npz');xyz=f['xyz'];pos=f['pos'];ids=f['ids']
file=next((root/{1:'thermo_v3',6:'ice_v4'}.get(i,'finish_v2')).glob(f'{i:02d}_*/??_*.glb'))
b=file.read_bytes();s=struct.unpack_from('<I',b,12)[0]+20;m=json.loads(b[20:s])
maps={}
for name in ('BaseColor','Normal','ORM'):
    im=next(z for z in m['images'] if name+'_4K' in z['name'])
    v=m['bufferViews'][im['bufferView']];a=s+8+v.get('byteOffset',0)
    maps[name]=(f'{i}_{name}.png',np.array(Image.open(io.BytesIO(b[a:a+v['byteLength']])).convert('RGB')))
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
    # Bands of brushed yarn, powder, surface grain and glossy enamel are
    # projected in object space. Atlas boundaries share the same field.
    a=np.arctan2(X,-Y);rad=np.hypot(X,Y)
    u=a*107
    wave=np.sin(1.8*X+.5*Y+1.6*Z)*np.cos(2.59*Z+Y*1.38)
    rng=np.random.default_rng(int(index[0][0])+123)
    grain=rng.standard_normal(X.shape).astype('f')
    fleck=np.sin(X*11.8+Y*5.1+Z*2.5)*np.sin(Y*7.1-X*1.5+Z*10.2)+.46*grain
    tuft=np.sin(u*2.6+1.4*np.sin(Z*1.2)+.45*wave)*np.cos(Z*2.6+np.sin(u*.6))
    n=mix(n,[128,128,255],.14+.64*ramp(41,103,np.hypot(n[:,0]-128,n[:,1]-128)))
    def bump(mask,power):
        nonlocal n
        t=mask*power
        n[:,0]+=t*(wave+.48*grain);n[:,1]+=t*(fleck+.26*np.cos(Z*3+X))
    def dust(mask,value):
        nonlocal c
        c+=((grain*.7+wave*.62+.62*fleck)*value*mask)[:,None]
    def dyed(col,shade):return np.array(col,'f')+shade[:,None]
    if i==1:
        leaf=(j==0)*ramp(5,42,g-r)
        lay(leaf*.53,dyed([28,120,57],8*tuft+6*np.sin(a*8+Z*.12)),193,0,.7)
        dust(leaf,6);bump(leaf,16)
        star=(j==1268)*ramp(84,133,g)*ramp(18,56,g-b)
        lay(star*.68,dyed([250,185,58],4*wave),54,217,.24)
        # Tinsel, light sockets and the double wire remain untouched.
    if i==2:
        hat=(j==0)
        felt=hat*ramp(120,56,r)*ramp(48,7,abs(g-r))
        lay(felt*.72,dyed([29,32,43],wave*2+grain*2+1.7*tuft),191,0,.5)
        bump(felt,11);dust(felt,2.2)
        belt=hat*ramp(18,26,Z)*ramp(69,61,Z)*ramp(72,106,rad)
        belt*=1-ramp(32,74,g-r)
        # Reweave a tartan in physical millimetres over the whole ribbon.
        belt=hat*ramp(23,30,Z)*ramp(65,59,Z)*ramp(84,93,rad)*ramp(106,99,rad)
        belt*=ramp(29,35,Z)*ramp(102.2,99.8,rad)*ramp(66,61,Z)
        belt*=1-ramp(-2,9,g-r)*ramp(46,84,g)*ramp(-32,-58,X)*ramp(-44,-69,Y)
        belt*=1-ramp(-35,-54,X)*ramp(-57,-70,Y)*ramp(89,100,rad)
        S=a*18/(2*np.pi)*35;T=Z+.72*np.sin(a*3)-29
        def bars(q,width,soft=.41):
            return ramp(width+soft,width-soft,abs((q+17.5)%35-17.5))
        warp=bars(S,5);weft=bars(T-14,4.1)
        tartan=mix(np.array([155,14,29],'f'),[37,35,44],.79*np.maximum(warp,weft))
        tartan=mix(tartan,[16,31,33],warp*weft*.89)
        accent=np.maximum(bars(S-7,.55),bars(T-21,.64))
        tartan=mix(tartan,[225,183,109],accent*.83)
        fine=np.maximum(bars(S+2.2,.37),bars(T-13,.47))
        tartan=mix(tartan,[244,211,180],fine*.69)
        tartan+=(np.sin(S*6.1)*6+np.cos(T*6.2)*6+grain*3.3)[:,None]
        lay(belt,tartan,169,0,.36);bump(belt,13)
        snow=(j==1680)*ramp(122,197,b)*ramp(130,200,r)
        dust(snow,3);bump(snow,7)
        lay((j==2924)*.34,dyed([239,111,28],np.sin(Y*1.65)*19+grain*4),135,0,.68)
        stick=(j==1680)*ramp(106,57,g)*ramp(8,33,r-b)
        lay(stick*.42,dyed([103,57,34],np.sin(X*4+np.sin(Z)) *7),183,0,.8)
    if i==3:
        antlers=(j==1070)|(j==1436)
        flank=(j==0)*ramp(-5,29,r-b)
        v=np.sin(u*3.2+np.sin(Z*.58+X*.1)*1.2+np.sin(Z*1.55)*.35)
        strand=(v+tuft*.42+grain*.39)
        lay(antlers*.45,dyed([163,94,47],strand*6),174,0,.68)
        c+=((flank*5.2+antlers*4.1)*strand)[:,None]
        bump(antlers*.73+flank*.64,16)
        socks=(j==1774)|(j==2031)
        c+=(socks*(np.cos(X*4+np.sin(Z*2))*5+tuft*4+grain*2.3))[:,None]
        bump(socks,17)
        # Warm, curved lower lip. Keep the pink tongue and fondant nose.
        axis=x+5;chin=(j==0)*ramp(47,54,d)*ramp(34,22,abs(axis))*ramp(-62,-69,z)*ramp(-89,-80,z)
        chin*=1-ramp(8,20,x)*ramp(-9,6,b-g)
        expression=-74-.004*axis**2+2.54*np.exp(-((axis/8)**2))
        seam=ramp(2.53,.68,abs(z-expression))
        line=ramp(1.5,.59,abs(axis))*ramp(-76,-72,z)
        curl=np.maximum(seam,line)
        fur=mix(np.array([184,131,84],'f'),[232,196,155],ramp(-82,-71,z))
        fur+=(strand*3.45)[:,None]
        lay(chin,mix(fur,[79,39,21],curl),181,0,.38)
        back=(j==0)*ramp(8,29,Y)*ramp(138,103,abs(X))*ramp(8,31,Z)
        warm=mix(np.array([172,108,64],'f'),[209,151,100],ramp(34,151,Z))
        lay(back, warm+(strand*7+wave*4)[:,None],191,0,.37)
    if i==4:
        bread=((j==0)|(j==1792)|(j==2016))*ramp(23,77,r-b)*ramp(54,103,g)
        crumb=grain*4+wave*6+fleck*3-22*ramp(.71,.96,wave)
        lay(bread*.42,dyed([199,111,57],crumb+np.sin(Z*.2+X*.15)*4),176,0,.7)
        bump(bread,14);dust(bread,3.5)
        icing=((j==0)|(j==1792)|(j==2016))*ramp(135,211,b)*ramp(156,219,g)
        lay(icing*.57,dyed([255,239,213],grain*1.6),111,0,.33)
        # A piped border follows the cookie continuously around the crown.
        # Keep the actual bitten crumb and shaved flakes on the right side.
        bake=dyed([199,112,60],crumb*.7+4*np.sin(x*.14+Z*.11))
        vanilla=dyed([255,240,215],grain*1.8+wave*.91)
        t0=a+.35
        top=167+7*np.sin(t0*3+.27)+3*np.sin(t0*11)+2.1*np.sin(t0*17+.9)
        for where,height,width in [(-.654,44,.075),(-.98,21,.047),(.22,9,.128),(-1.9,32,.078),(2.4,21,.096)]:
            top-=height*np.exp(-((t0-where)/width)**2)
        bite_zone=ramp(.34,.63,t0)*ramp(1.88,1.47,t0)
        cap=(j==0)*ramp(96,106,Z)*(1-bite_zone)*ramp(36,68,rad)
        top-=np.exp(-((t0+.68)/.1)**2)*12
        flow=ramp(-.89,.89,Z-top)
        lay(cap,mix(bake,vanilla,flow),169-52*flow,0,.38)
        # Replace baked triangular flakes at the cheeks with an unbroken
        # rounded strand. The scalloped lower piping and sugar sprinkles stay.
        partial=(j==0)*ramp(26,34,Z)*ramp(111,99,Z)*ramp(64,85,rad)
        partial*=np.maximum(ramp(59,45,Z),ramp(32,48,abs(x))) 
        stripe=41.8+2.6*np.sin(6*a+.3)+1.89*np.sin(12*a+1.8)
        pipe=ramp(4.2,3.15,abs(Z-stripe))
        lay(partial,mix(bake,vanilla,pipe),181-68*pipe,0,.62)
        # Clear the disjointed lower zigzag, then pipe it around the cookie.
        low=(j==0)*ramp(92,105,rad)*ramp(2,8,Z)*ramp(36,30,Z)
        zig=17.8+6.4*np.cos(14*t0-.64)
        cream=ramp(3.68,2.88,abs(Z-zig))
        sprinkle=ramp(12,48,g-r)+ramp(80,150,r-g)*ramp(44,17,g)
        lay(low,bake,184,0,.53)
        back=(j==0)*ramp(9,46,Y)*ramp(49,60,Z)*ramp(132,97,Z)
        lay(back,bake,183,0,.53)
        for gid,tint in [(2186,[252,186,49]),(2343,[239,44,61]),(2651,[92,186,52])]:
            mask=(j==gid)
            candy=dyed(tint,grain*8+9*wave+16*ramp(.38,.77,fleck))
            candy=mix(candy,[255,248,234],ramp(.61,1.06,fleck)*.7)
            lay(mask*.66,candy,113-51*ramp(.62,1.,fleck),0,1)
            bump(mask,19)
    if i==5:
        red=ramp(24,92,r-g)
        ribbon=j==1584
        lay(ribbon*.64,dyed([196,10,29],tuft*3+grain*2.3+np.sin(X*.26+Z*.57)*3),84,12,.31)
        bump(ribbon,5)
        peppermint=((j==0)|(j==2698))*ramp(101,190,r)
        lay(peppermint*red*.44,[220,11,28],56,0,.28)
        lay(peppermint*ramp(141,216,b)*.61,[255,246,230],66,0,.36)
        n=mix(n,[128,128,255],peppermint*.46)
        # Wrap a smooth two-colour spiral around the original confection,
        # winding the stripes with the shrinking radius. The hook transitions
        # into planar candy stripes along its own bend.
        roll=8*a-.097*Z+.038*(rad-70)
        phase=np.sin(roll)
        tip=np.sin(X*.15-(Z-235)*.099+.038*Y)
        s=ramp(214,249,Z)
        phase=phase*(1-s)+tip*s
        band=ramp(-.077,.061,phase)
        stripe=mix(np.array([209,8,24],'f'),[255,245,225],band)
        stripe+=np.clip((wave+grain)*1.05,-3,3)[:,None]
        t=(j==0)*ramp(9,19,Z)*ramp(5,19,rad)
        lay(t,stripe,55+8*band,0,.14)
        # Candy man's torso, wrists and expression are separately masked.
        torso=(j==2698)*ramp(111,119,Z)*ramp(155,151,Z)*ramp(11.1,8.3,abs(X-100-(Z-145)*(-.083)))
        roll2=np.sin(Z*.29-X*.21+.13*Y)
        sugar=np.array([254,243,230],'f')
        ruby=np.array([201,4,22],'f')
        # The expression stays within its original mapping. Evaluate the
        # mint phase in millimetres across the torso and over the hook.
        local=X-102+.081*(Z-149)
        trunk=ramp(130,134,Z)*ramp(161,158,Z)*ramp(10.3,8.8,abs(local))
        hook=ramp(185.6,189,Z)+ramp(86,83,X)*ramp(175,179,Z)
        hook=np.clip(hook,0,1)
        shield=(j==2698)*np.maximum(hook,trunk)
        turn=(Z-147)-.78*local+.378*(Y-4)
        phase=np.sin(turn*6.2831853/19.3)
        band=ramp(-.096,.069,phase)
        lay(shield,mix(ruby,sugar,band),60,0,.12)
    if i==6:
        weave=(j==0)*ramp(69,84,Z)*ramp(13,41,b-r)
        cable=np.cos(u*2.6+1.9*np.sin(Z*.78))*.6+np.cos(Z*2.2)*.53+tuft*.61
        lay(weave*.19,dyed([102,175,218],cable*13),206,0,1)
        c+=(weave*(cable*4+grain*3.8))[:,None];bump(weave,11)
    if i==7:
        # Interrupted chevrons of felt, subtle and continuous through the folds.
        beret=(j==0)
        wool=grain*3.7+tuft*4.5+np.sin(Z*3.9+2.2*np.sin(a*57))*2.4
        lay(beret*.85,dyed([169,16,34],wool+np.sin(Z*.12+X*.07)*2.5),184,0,.45)
        bump(beret,12)
        brass=((j==1692)|(j==2285)|(j==2157)|(j==2743))*ramp(45,128,g)*ramp(9,47,r-b)
        lay(brass*.81,dyed([255,181,51],3*wave),49,228,.18)
        holly=j==913
        lay(holly*ramp(4,31,g-r)*.58,dyed([26,82,37],4*wave),105,0,.7)
        lay(holly*ramp(42,109,r-g)*.75,[189,7,22],63,0,.47)
        pale=holly*ramp(73,149,b)
        lay(pale,mix(np.array([20,75,38],'f'),[186,7,19],ramp(-5,11,r-g)),116,0,.65)
    if i==8:
        brass=(j==1811)
        lay(brass*.74,dyed([247,168,51],np.sin(Z*6+X+Y)*4+grain*2),62,232,.32)
        tape=((j==1459)|(j==0))*ramp(114,174,g)*ramp(41,72,g-b)
        lay(tape*.63,dyed([252,190,85],3*wave),65,198,.16)
        base=((j==1459)|(j==0))*ramp(73,132,r-g)
        lay(base*.65,dyed([177,12,39],3*wave+grain*1.6),122,0,.15)
        dust(base,1.33)
        U=.93706*X+.20577*Y+.28214*Z-53.58
        V=-.23752*X+.96806*Y+.08322*Z-27.28
        dist=np.minimum(abs(U),abs(V));line=ramp(14.9,14.1,dist)
        foil=dyed([253,186,65],3*np.cos(dist*4.5)+grain*2.4)
        foil=mix(foil,[255,226,149],ramp(.8,.35,abs(dist-12.6)))
        paper=dyed([173,10,35],grain*2.45+wave*2)
        lay((j==1459)*.99,mix(paper,foil,line),139-75*line,204*line,.26)
        # Re-wrap the standing paper on the rear, avoiding the face block
        # and keeping the turned cream paper at the upper edge.
        C=np.maximum(abs(X-2),abs(Y+2))
        top_edge=102.5+11*np.cos(5*a)+7.8*np.sin(11*a)
        fold=(j==0)*ramp(-48,18,Y)*ramp(47,61,C)*ramp(5,14,Z)*ramp(top_edge+1,top_edge-1,Z)
        fold*=ramp(149,125,rad)
        width=np.minimum(abs(X-2),abs(Y+2))
        line=ramp(14.95,13.95,width)
        foil=mix(dyed([249,182,64],3*np.cos(width*4.5)+grain*2),[255,222,142],ramp(.8,.34,abs(width-12.5)))
        lay(fold,mix(paper,foil,line),134-57*line,201*line,.16)
        lay((j==897)*.83,[175,194,220],44,225,.07)
    if i==9:
        apple=(j==0)*ramp(52,115,r-g)
        shell=dyed([193,10,18],np.sin(a*7+Z*.017)*4+np.cos(Z*.052)*3+grain*.83)
        lay(apple*.81,shell,62,0,.14)
        rim=(j==0)*ramp(37,19,Z)*ramp(90,113,rad)
        crystal=ramp(.5,1.02,fleck)
        lay(rim*.94,mix(dyed([198,12,29],wave*9+5*grain),[255,146,139],crystal*.8),79+crystal*23,0,.21)
        bump(rim,12)
        wood=(j==1840)*ramp(3,31,r-g)
        w=np.sin((X+.36*Z)*1.9+Y*2+.9*np.sin(Z*.22))*8+np.sin(X*6+Y*3+Z*2)*6+grain*3.6
        lay(wood*.67,dyed([179,111,57],w),154,0,.63)
        stripe=(j==1840)*ramp(1,32,g-r)
        lay(stripe*.76,dyed([20,108,49],tuft*4),121,0,.4)
        worm=(j==2253)*ramp(5,34,g-r)
        lay(worm*.4,dyed([135,193,54],3*grain+wave*3.9),107,0,.44)
    if i==10:
        scarlet=ramp(45,111,r-g)
        gold=ramp(88,153,g)*ramp(19,72,g-b)*ramp(105,169,r)
        lay(scarlet*.72,dyed([167,6,27],np.cos(a*5+Z*.01)*3+grain*.57),57,0,.12)
        lay(gold*.87,dyed([254,189,50],3*grain),54,219,.16)
        # Carry the fine pinstripe from the brow up to the crimped ferrule.
        theta=np.degrees(a)
        band=np.interp(Z,[137,150,160,170,180,190,200,209],[-25,-17,-13,-8,-2.5,2.8,4,4])
        lead=abs(theta-band)*np.maximum(rad,53)*.017453
        loc=ramp(137,149,Z)*ramp(207,201,Z)*ramp(11,6.3,lead)*ramp(69,120,r)
        pin=ramp(2.4,1.8,lead)
        lay(loc,mix(np.array([167,6,27],'f'),[255,192,54],pin),58,221*pin,.17)
        bandage=ramp(132,186,g)*ramp(82,132,b)*ramp(57,19,g-b)*ramp(-3,15,X)*ramp(60,112,Z)*ramp(196,171,Z)
        patch=ramp(107,137,g)*ramp(52,92,b)*ramp(101,63,g-b)*ramp(-9,11,X)*ramp(82,120,Z)*ramp(201,180,Z)
        raw=color[index].astype('f')
        lay(patch,mix(raw,[232,171,111],.22),162,0,.72)
        dust(patch,4.4);bump(patch,6)
        # Continue the gilded central ribbon cleanly up to the cap.
        band=np.interp(Z,[120,140,160,175,190,203,209],[-87,-77,-62,-55,-46,-40,-38])
        mm=abs(theta-band)*np.maximum(rad,55)*.017453
        t=ramp(126,145,Z)*ramp(207,201,Z)*ramp(25,17,mm)*ramp(103,142,r)
        center=ramp(10.15,9.35,mm)
        lay(t,mix(np.array([167,6,27],'f'),[255,190,55],center),59,215*center,.1)
        # Three continuous gilded spiral sets. Taper the pinstripes under
        # raised facial features, preserving the crack, eyes, tears and patch.
        phi=np.degrees(a)
        long=phi-(-71.5+.354*(Z-95)+.00036*(Z-105)**2)
        arc=abs((long+60)%120-60)
        dist=arc*np.pi/180*np.maximum(66,rad)
        fine=abs(arc-17.8)*np.pi/180*np.maximum(69,rad)
        stripe=np.maximum(ramp(12.4,11.57,dist),ramp(3.21,2.43,fine))
        broad=(j==0)*ramp(8.5,12.3,Z)*ramp(207,200,Z)
        face_area=ramp(1.27,1.,np.hypot((x+2)/61,(z+7)/50))*ramp(-24,-11,d)
        protect=face_area*ramp(158,87,g)
        # Preserve the deliberate adhesive strips, shaded fissures and sweat.
        protect=np.maximum(protect,(1-gold)*ramp(52,108,b)*ramp(-102,-32,Y)*ramp(1,27,Z))
        protect=np.maximum(protect,patch)
        protect=np.maximum(protect,ramp(82,35,r)*ramp(-4,-64,Y)*ramp(47,79,Z))
        tint=mix(dyed([167,6,27],.65*grain+2*np.cos(a*4)),dyed([255,188,57],1.89*grain),stripe)
        protect=np.maximum(protect,ramp(1.44,1.,np.hypot((x+3)/42,(z+44)/20))*ramp(-50,-35,d))
        protect=np.maximum(protect,ramp(1.27,1,np.hypot((X-29)/34,(Z-149)/38))*ramp(4,-21,Y))
        lay(broad*(1-protect),tint,61-7*stripe,226*stripe,.08)
        # Remove residual flakes outside the damaged side of the bauble.
        lay(ramp(12,37,Y)*broad,tint,61-7*stripe,226*stripe,.08)
    if i==12:
        chimney=(j==0)*ramp(197,135,b)
        brick=chimney*ramp(12,52,r-g)
        red=dyed([163,60,40],6.1*wave+3*fleck+grain*5+np.sin(X*.08+Z*.21)*6)
        lay(brick*.63,red,197,0,.65)
        lay((chimney-brick)*.61,dyed([144,123,106],7*grain+wave*6),218,0,.86)
        bump(chimney,14)
        snow=(j==0)*ramp(143,215,b)
        dust(snow,3.4);bump(snow,9)
        wool=(j==1698)*ramp(73,123,r-g)
        lay(wool*.82,dyed([186,18,28],tuft*6.7+grain*3.5),179,0,.6);bump(wool,13)
        leather=(j==1698)*ramp(91,43,r)*ramp(228,250,Z)
        lay(leather*.84,dyed([33,26,28],wave*2.8+grain*1.54),88,5,.35);bump(leather,5)
    color[index]=np.clip(c,0,255).astype('uint8')
    norm[index]=np.clip(n,0,255).astype('uint8')
    orm[index]=np.clip(q,0,255).astype('uint8')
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
    for y in range(0,H,80):
        row=owner[y:y+80];v,u=np.where((row>=0)&active[row]);k=row[v,u];v+=y
        if len(v)==0:continue
        b=bary[v,u];w=np.column_stack((b,1-b.sum(1))).clip(0,1);w/=w.sum(1)[:,None]
        brush((v,u),ids[k],np.einsum('ij,ijk->ik',w,xyz[k]),np.einsum('ij,ijk->ik',w,pos[k]),normal[k],k)
raster()
def save(pair):
    name,v=pair
    Image.fromarray(v).save(qa/name,compress_level=5)
with ThreadPoolExecutor(3) as pool:list(pool.map(save,maps.values()))
print('Baked',i,flush=True)
