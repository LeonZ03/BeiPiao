"""Blender Lab MCP. Plane the feet of both shared parking stands at pavement level.
Correct the height of distant proxies using the same ground datum as the near meshes.
"""
from pathlib import Path
from collections import defaultdict
HERE=Path(__file__).resolve().parent
exec(compile((HERE/'exterior-authoring.py').read_text('utf8'),'exterior-authoring.py','exec'))
assert data['revision']==bpy.context.scene['web_revision']=='yard57'
N=data['nodes']
exec(compile((HERE/'yard-geometry.py').read_text('utf8'),'yard-geometry.py','exec'))
grounding={}
for family,ids in [('bicycle',(2060,2061,2062)),('scooter',(2069,2070,2071))]:
    me=obs[ids[0]].data
    assert all(obs[i].data==me and family in N[i]['name'] for i in ids)
    ring=[v for v in me.vertices if v.co.z<.016]
    assert len(ring)==(16 if family=='bicycle' else 32)
    for v in ring:v.co.z=0
    me.update()
    gid=write_indexed(me,family+'-stand-flat-foot')
    data['geometries'][gid]['userData']['revision']='yard58'
    for i in ids:
        N[i]['geometry']=gid
        N[i]['userData']['revision']='yard58'
        obs[i]['web_user_data']=json.dumps(N[i]['userData'])
        geometry_changed.add(i);changed.add(i)
        parent=N[i]['parent']
        proxies=[n for n in N if n['parent']==parent and n['userData'].get('yardProxy')]
        offset=min((obs[n['id']].matrix_local@v.co).z for n in proxies for v in obs[n['id']].data.vertices)
        assert -.001<offset<.03
        for n in proxies:
            o=obs[n['id']]
            o.location.z-=offset
            n['matrix'][13]-=offset
            changed.add(n['id'])
        grounding[parent]=round(offset,6)
bpy.context.view_layer.update()
assert all(N[i]==before['nodes'][i] for i in [644,649,654,*range(750,772)])
details=copy.deepcopy(before['statistics']['exteriorRefinement'])
details.update(parent='yard57',support58=grounding)
report=save('yard58',details)
result={'revision':report['revision'],'bytes':report['bytes'],'grounding':grounding}
