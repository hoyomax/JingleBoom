from art_stack import *
soft=np.array([.92,.46,.79,.72,.57,.03,1.,.35,.58,.3,.98,.51,.45,.25,.72,.15,.5,.63])
def bake():
    r=np.load(OUT/'pile910.npz')['frames'][-1]
    rows=[];tr=[]
    # Short contact impulse on the first departing lid sample. Pressure wave
    # initially drives upwards, then broadens as the rim no longer constrains it.
    for j in range(96):
        row=r.copy()
        E=lambda a,b:ramp((j-a)/(b-a))
        hit=np.exp(-.5*((j-17)/.72)**2)
        width=.605+.117*E(21,28)+.278*E(28,35)
        release=E(17,26)
        fanned=E(23,35)
        rise=np.interp(j,np.arange(17,36),[.854,.947,1.020,1.094,1.152,1.193,1.216,1.232,1.244,1.251,1.258,1.271,1.304,1.351,1.398,1.447,1.492,1.522,1.536])
        h=rise-.89927*width
        if j>35:h=.637-.042*E(35,42)+.004*np.sin((j-42)*.91)*np.exp(-.35*max(0,j-42))*(42<j<46)
        row[:,:3]-=[0,.595,0]
        row[:,:3]*=width
        row[:,7:]*=width
        for i,p in enumerate(row):
            load=soft[i]
            # Softer cloth squashes more than the rigid gifts. The recovery is
            # staggered by layer while keeping the top constrained under the lid.
            pulse=(E(18,23+i%3)-E(23+i%3,30))
            kick=(E(27,33+i%3)-E(34,40+i%3))
            press=load*(.022*(1-release)+.056*hit+.014*pulse+.019*kick)
            p[8]*=1-press
            p[7]*=1-.60*press
            p[9]*=1-.60*press
            p[1]+=h+kick*.009*load*max(0,(r[i,1]-.68)/.6)
            if i not in (7,10,8,16):
                a=(kick*1.5+pulse)*load*np.array([(-1)**i,1,(-1)**(i//2)*1.6])
                q=rotation(a);v=p[3:7].copy()
                p[3:6]=v[:3]*q[3]+q[:3]*v[3]+np.cross(q[:3],v[:3]);p[6]=v[3]*q[3]-q[:3]@v[:3]
        tr.append(h-.164);rows.append(row)
    np.savez(OUT/'pile913.npz',frames=np.array(rows),trayY=np.array(tr),shelf=.164)
if __name__=='__main__':bake()
