import sys,numpy as np; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from pose7 import *
V=Vm[:nA]; c=(Vm[nS+234]+Vm[nS+454])/2
x=(V-c)@G['xa']; y=(V-c)@G['ya']; z=(V-c)@G['fwd']; ok=EAR_W[:nA]<0.02
br=max(np.ptp(x[ok&(np.abs(y-y0)<0.004)]) for y0 in np.arange(0.0,0.07,0.005))
gl=(Vm[nS+9]-c)@G['fwd']; back=z[ok&(y>-0.01)].min()
print('skull breadth (no ears) %.0f mm, glabella-occiput %.0f mm, nasion-vertex %.0f mm'%(1000*br,1000*(gl-back),1000*((V-Vm[nS+168])@G['ya']).max()))
