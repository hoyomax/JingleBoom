# One-colour pad printing in tangent space, including the brand's asymmetric hand lettering
def logo():
    art=Image.new('L',(1500,1130));d=ImageDraw.Draw(art)
    title='HOYO-BooM'
    d.text((750,121),title,255,font=font(248),anchor='mm',stroke_width=4,stroke_fill=255)
    def sweep(*knots):
        for a,b in zip(knots,knots[1:]):
            for i in range(45):
                t=i/44;x,y,r=[p*(1-t)+q*t for p,q in zip(a,b)]
                x+=270;y+=208
                d.ellipse((x-r,y-r,x+r,y+r),255)
    sweep((104,145,72),(102,208,80),(173,449,66),(196,500,52))
    sweep((162,328,48),(349,326,49))
    sweep((407,206,59),(391,304,57),(348,485,35))
    sweep((660,252,51),(673,309,47),(718,409,42),(665,517,40))
    sweep((723,401,40),(842,314,43))
    for x,y in [(504,447),(826,513)]:
        x+=270;y+=208
        d.ellipse((x-81,y-81,x+81,y+81),255)
        d.ellipse((x-34,y-34,x+34,y+34),0)
    sweep((217,806,48),(205,745,48),(231,614,44),(293,722,33),(387,614,41),(388,685,44),(352,817,50))
    sweep((495,811,38),(509,708,42),(549,622,37),(602,680,38),(635,805,38))
    sweep((506,744,22),(609,744,23))
    sweep((719,666,36),(843,803,36));sweep((842,666,37),(730,804,37))
    art.save(OUT/'HOYO-BooM.png')
    return art
def stamps(ink,name,size):
    W,H=size
    if name in ('Bore','Frost'):
        # Use the slant length of the frustum for the horizontal axis, not the atlas aspect.
        inside=name=='Bore'
        du_dx=1/2.077 if inside else .21/hypot(.37,.071)
        radius=.812 if inside else 1.010
        half_size=.147 if inside else .165
        sx,sy=round(2*half_size*du_dx*W),round(2*half_size*H/(tau*radius))
        art=Image.new('L',(512,512));snow(ImageDraw.Draw(art),256,256,248,255)
        art=art.resize((sx,sy),Image.Resampling.LANCZOS)
        for j in range(12):
            a=tau*(j+.4)/12
            if a>pi:a-=tau
            ink.paste(art,(round(W*(.132 if inside else .458)-sx*.5),round(H*(.5-a/tau)-sy*.5)))
    if name=='Receiver':
        master=logo()
        for i in (1,-1):
            art=master.resize((520,245),Image.Resampling.LANCZOS)
            if i>0:art=art.transpose(Image.Transpose.ROTATE_180)
            ink.paste(art,(int(.149*W),int(H*(.5-i*1.639/tau)-122)))

