"""Street-facing shell below the openable bay, plus cut-out foliage silhouettes.
Run on the saved yard56 source with Blender Lab MCP. Distant elevations and
tree silhouettes are visual estimates. They do not change the room envelope.
"""
from pathlib import Path
import random
from math import pi, tau, cos, sin
from collections import defaultdict
HERE=Path(__file__).resolve().parent
def run(script):
    exec(compile((HERE/script).read_text('utf8'),script,'exec'),globals())
run('exterior-authoring.py')
assert before['revision']==bpy.context.scene['web_revision']=='yard56'
N=data['nodes']
run('yard-geometry.py')
def tag(i,**meta):
    changed.add(i);N[i]['userData'].update(meta)
    obs[i]['web_user_data']=json.dumps(N[i]['userData'])
def finish(label):
    return next(m['id'] for m in data['materials'] if m['userData'].get('surfaceFinish')=='Yard / '+label)
render,stone,metal,pine,glass=[finish(x) for x in ('lime cement render','formed cement','oxidized steel','painted steel','distant glazing')]
floor=-9.3825
rand=random.Random(57)
foliage=[finish('leaves '+str(k)) for k in range(3)]
for i in (2098,2099,2100):
    assert N[i]['material'] in foliage
    changed.add(i);N[i]['visible']=False;obs[i].hide_render=True;obs[i].hide_set(True)
# End the full-height void at the edge of the existing 2.80 m bay. The
# real frame sits at -2.40 m, with all infill wholly below or beside it.
for x,w,y,h in [(0,2.80,-4.75,9.50),(-11.4,20,-3.35,12.30),(11.4,20,-3.35,12.30)]:
    slab(render,x,y,-2.244,w,h,.312)
slab(render,0,3.87,-2.244,2.8,2.44,.312)
for x in (-11.4,11.4):slab(render,x,3.945,-2.244,20,2.29,.312)
for col in range(-6,7):
    x=col*3.18
    for row in range(4):
        if col==row==0:continue
        y=1.455-row*3.05
        # Slim reveals, varied interior darkness and a chipped stone sill.
        slab(pine,x,y,-2.415,1.676,1.713,.04)
        for s in (-1,1):
            slab(glass if (row+col+s)%3 else metal,x+.394*s,y,-2.444,.754,1.567,.022)
            slab(stone,x+.837*s,y,-2.463,.071,1.747,.139)
        slab(stone,x,y-.858,-2.506,1.839,.095,.276)
        slab(stone,x,y+.866,-2.461,1.814,.072,.138)
        slab(stone,x,y+.294,-2.473,1.61,.039,.05)
        if row==3 and abs(col)<=4:
            for j in range(9):tube(metal,(x+(j-4)*.184,y-.842,-2.564),(x+(j-4)*.184,y+.851,-2.564),.009,6)
            for j in (-.47,.539):slab(metal,x,y+j,-2.575,1.605,.021,.024)
    if col%2==0:
        x+=1.381
        tube(stone,(x,floor,-2.463),(x,4.949,-2.463),.043,10)
        for y in (-8.845,-6.243,-3.181,-.46,2.43):tube(metal,(x,y,-2.463),(x,y+.056,-2.463),.052,9)
for j in range(4):
    slab(stone,0,-.135-j*3.05,-2.439,42.8,.087,.098)
slab(stone,0,-9.222,-2.441,42.8,.389,.105)
flush('frontage')
# Broken leafy contours at the two ends of the lane. Below the original
# solar opening, no transparent planes and no per-leaf animation cost.
def spray(center,scale):
    c=Vector(center)
    for k in range(48):
        a=rand.uniform(0,tau); b=rand.uniform(-1,1);d=(1-b*b)**.5
        axis=Vector((cos(a)*d,b,sin(a)*d))
        x=c+axis*rand.uniform(.37,1.06)*scale
        u=Vector((cos(a),rand.uniform(-.53,.81),sin(a)))*rand.uniform(.194,.422)
        v=Vector((-sin(a),rand.uniform(-.42,.62),cos(a)))*rand.uniform(.086,.219)
        col=foliage[min(2,max(0,int(1+b+rand.random())))]
        shape(col,[x-u,x-v,x+u,x+v,x+Vector((0,.065,0))],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)])
for x,z in [(-5.75,-7.19),(-9.46,-2.09),(-11.33,-8.45),(-16.04,-7.81),(-19.16,-3.11),(-22,-8.75),(15.6,-6.74),(19.03,-4.184)]:
    for j in range(14):
        a=j*tau/14
        center=(x+1.28*cos(a),-3.907+rand.uniform(-.565,1.208),z+1.16*sin(a))
        spray(center,rand.uniform(.839,1.341))
        tube(finish('mottled bark'),(x+.07,-5.79,z),center,.046,6,.009)
flush('sprays')
for i in range(first,len(N)):
    tag(i,revision='yard57',yardSurround=True,noCollision=True)
# Each batch is static and camera-culled. The interior never uses these
# extra distant leaves or the façade behind the room as sun casters.
details=copy.deepcopy(before['statistics']['exteriorRefinement'])
details['parent']='yard56'
details['frontage57']={'firstNode':first,'lastNode':len(N)-1}
assert len(raw)<100*1024**2
report=save('yard57',details)
result={key:report[key] for key in ('revision','changedNodes','bytes')}
