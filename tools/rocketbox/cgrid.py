import sys,json;sys.path.insert(0,'/tmp/rb')
from catchrig import *
arm,body=build(); world_and_ground()
c=cam((2.4,.3,.75),(0,0,.6),40,'front'); u=cam((-1.25,-.45,1.25),(.3,0,.55),40,'ump')
YS=[.45,0,-.45]; ZS=[.30,.55,.85,1.15]
res={}
for zi,z in enumerate(ZS):
  for yi,y in enumerate(YS):
    m=pose(arm,{'mitt':[.35,y,z]}); res[f'{zi}{yi}']=round(m,3)
    render(f'/tmp/rb/cg/{zi}{yi}.png',c if '--front' in sys.argv else u,res=(300,300),samples=6)
print('MISS',res)
