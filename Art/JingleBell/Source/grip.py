# Button socket, bearing eye, momentary cap and a single broad stirrup.
batch('Button_socket',watch)
bc=V((-.018,-.872,-.033))
lat(bc,-Y,[(0,.264),(.135,.306),(.25,.313),(.283,.342),(.339,.342),(.366,.308),(.366,.249),(.297,.235),(.12,.235)],24,[brown,brown,gold,gold,gold,brown,dark,dark])
for j in range(6):
    a=tau*(j+.5)/6
    bolt(bc-Y*.366+(.286*cos(a)*X+.286*sin(a)*Z),-Y,.022,brown,6)
torus((-.018,-1.184,-.396),X,.059,.016,gold,12,5)
finish()
batch('Plunger_RED',watch,button)
lat(bc,-Y,[(.187,.213),(.352,.22),(.414,.226),(.468,.223),(.505,.197),(.522,.125)],24,[dark,berry,berry,berry,berry],caps=True)
finish(51)
batch('Carry_stirrup',body)
gy=-.332;grx=[.158,2.721];depth=-1.89
path=[]
for x in grx:
    box((x,gy,-.918),(.405,.284,.455),brown,.041)
    box((x,gy,-1.067),(.384,.096,.417),gold,.019)
    for q in [-1,1]:bolt((x,gy+q*.229,-.963),Y*q,.052,gold,8)
path=[(.158,-1.015),(.158,-1.618)]
for i in range(1,7):
    a=pi*i/12;path.append((.43-.272*cos(a),-1.618-.272*sin(a)))
path.append((2.449,depth))
for i in range(1,7):
    a=pi*i/12;path.append((2.449+.272*sin(a),-1.618-.272*cos(a)))
path+=[(2.721,-1.015)]
profile=[(-.107,-.115),(-.072,-.166),(.072,-.166),(.107,-.115),(.107,.115),(.072,.166),(-.072,.166),(-.107,.115)]
handle_segs=[]
for j,(x,z) in enumerate(path):
    tx,tz=path[max(0,j-1)];ex,ez=path[min(j+1,len(path)-1)]
    n=V((ez-tz,0,tx-ex)).normalized()
    handle_segs.append(points([V((x,gy,z))+n*t+Y*y for t,y in profile]))
for j,(a,b) in enumerate(zip(handle_segs,handle_segs[1:])):
    for k in range(8):
        face([a[k-1],b[k-1],b[k],a[k]],green,[(j*.147,k*.09),((j+1)*.147,k*.09),((j+1)*.147,(k+1)*.09),(j*.147,(k+1)*.09)])
# Soft-touch grip and ferrules.
lt=lat((0,gy,depth),X,[(.582,.15),(.62,.2),(.726,.2),(.751,.192),(.791,.188),(2.088,.188),(2.128,.192),(2.153,.2),(2.259,.2),(2.297,.15)],16,[brown,gold,gold,brown,dark,brown,gold,gold,brown])
for row in lt:
    for k in row:verts[k].z=depth+.83*(verts[k].z-depth)
for x in [.885,1.014,1.865,1.994]:
    for row in lat((0,gy,depth),X,[(x-.016,.184),(x,.2),(x+.016,.184)],12,brown):
        for k in row:verts[k].z=depth+.83*(verts[k].z-depth)
finish()

