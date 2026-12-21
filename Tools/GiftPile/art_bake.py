from art_stack import *

def bake():
    r=np.load(OUT/'pile702.npz')['frames'][-1]
    soft=np.array([0.92, 0.46, 0.79, 0.72, 0.57, 0.03, 1.0, 0.35, 0.58, 0.3, 0.98, 0.51, 0.45, 0.25, 0.72, 0.15, 0.5, 0.63])
    F=[];tr=[]
    for j in range(96):
        row=r.copy()
        # Release lid pressure. Lower layer drives lift before the upper row fans out.
        pop=ramp((j-18)/14)
        hit=np.exp(-.5*((j-17)/.89)**2)
        h=.331-.026*hit+.399*pop-.135*ramp((j-32)/10)
        h+=.009*np.sin((j-42)*.65)*np.exp(-.25*(j-42)) if 42<j<47 else 0
        tr.append(h-.164)
        u=ramp((j-27)/9)
        scale=.59+.41*u
        row[:,:3]-=[0,.595,0]
        row[:,:3]*=scale
        row[:,1]+=h
        row[:,7:]*=scale
        for i,p in enumerate(row):
            load=soft[i]
            air=(1-abs(ramp((j-26)/(8+i%3)) - ramp((j-35)/(7+i%3))-1))
            peak=.010+.028*load+.01*(i%3)
            p[1]+=air*peak*max(0,(r[i,1]-.70)/.5)
            press=(.026*(1-u)+.079*hit+.037*air)*load
            p[8]*=1-press
            p[7]*=1-.014*load*air-press*.55
            p[9]*=1-.014*load*air-press*.55
            if 26<j<44 and i not in (7,10,8,13,16,17):
                a=air*load*np.array([(-1)**i*3.0,2.0,(-1)**(i//2)*4])
                q=rotation(a);v=p[3:7].copy()
                p[3:6]=v[:3]*q[3]+q[:3]*v[3]+np.cross(q[:3],v[:3]);p[6]=v[3]*q[3]-q[:3]@v[:3]
        F.append(row)
    np.savez(OUT/'pile704.npz',frames=np.array(F),trayY=np.array(tr),shelf=.164)
if __name__=='__main__':bake()
