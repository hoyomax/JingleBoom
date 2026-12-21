from puff import *
d=np.load(AL/'final.npz');T=d['frames'];W=d['weights'];Y=d['trayY']
# Contact-preserving transfer from the leading star to the snowman at rest.
T[27:36,0,1]+=np.array([1,2,4,7,10,13,21,0,0])*.001
T[36:]=hero; W[36:]=0;Y[36:]=.431
np.savez(AL/'take.npz',frames=T,weights=W,trayY=Y)

