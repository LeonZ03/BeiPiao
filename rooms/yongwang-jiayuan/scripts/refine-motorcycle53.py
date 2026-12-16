"""moto52 -> moto53b. Install the owner's r73 GSX on its side stand via Blender Lab MCP."""
from pathlib import Path
import json
import shutil

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
exec(compile((HERE / 'exterior-authoring.py').read_text('utf8'),
             str(HERE / 'exterior-authoring.py'), 'exec'))
# A second pass may re-atlas the checked, unpublished moto53 proof in place.
repack = os.environ.get('GSX53_STAGE') == 'repack'
parent_revision = 'moto53a' if repack else 'moto52'
assert data['revision'] == bpy.context.scene.get('web_revision') == parent_revision
ASSET = ROOT / 'rooms/yongwang-jiayuan/assets/motorcycle'
asset_path = ASSET / 'GSX250R-courtyard.blend'
metadata = json.loads((ASSET / 'gsx53-source.json').read_text('utf8'))
parking = obs[750]
old_ids = [*range(751, 771), 2042, 2043]
assert all(data['nodes'][nid]['parent'] == 750 for nid in old_ids)


def compact_attribute(values, size, normalized=False):
    """Use the existing pack decoder; keep sub-0.1 mm position precision."""
    values = np.asarray(values, dtype=float).reshape(-1, size)
    if normalized:
        quantized = np.rint(np.clip(values, -1, 1) * 32767).astype('<i2')
        extra = dict(normalized=True)
    else:
        low, high = values.min(axis=0), values.max(axis=0)
        centre = (low + high) / 2
        scale = np.maximum((high - low) / 65534, 1e-12)
        quantized = np.rint((values - centre) / scale).astype('<i2')
        assert np.max(np.abs(quantized * scale + centre - values)) < .0001
        extra = dict(decodeScale=scale.tolist(), decodeOffset=centre.tolist())
    while len(raw) % 4:
        raw.append(0)
    descriptor = dict(offset=len(raw), length=quantized.size,
                      type='Int16Array', itemSize=size, **extra)
    raw.extend(quantized.tobytes())
    return descriptor


with bpy.data.libraries.load(str(asset_path), link=False) as (source, target):
    target.objects = ['GSX53_BakedVehicle']
vehicle = target.objects[0]
collection.objects.link(vehicle)
bpy.context.view_layer.update()

assert old_ids == [n['id'] for n in data['nodes'] if n.get('parent') == 750]
if repack:
    proof = before['statistics']['exteriorRefinement']['motorcycle53']
    assert proof['sourceSha256'] == metadata['sourceSha256'] and proof['atlasSize'] == 3072 and metadata['isolatedLivery']
    assert proof['parking'] == metadata['parking'] and proof['pavingNode'] == 2044
    assert all(data['nodes'][i]['userData']['motorcycle53'] for i in old_ids)
else:
    assert all(data['nodes'][i]['userData']['motorcycle52'] for i in old_ids)
old_mats = [data['nodes'][i]['material'] for i in old_ids]
assert len(set(old_mats)) == len(old_ids)
assert not any(n.get('material') in old_mats for n in data['nodes'] if n['id'] not in old_ids)
texture_ids = data['materials'][old_mats[0]]['textures'].copy()
assert not any(set(m['textures'].values()) & set(texture_ids.values())
               for m in data['materials'] if m['id'] not in old_mats)
for key, tid in texture_ids.items():
    desc = data['textures'][tid]
    assert ('gsx53-' if repack else 'gsx52-') in desc['webPath']
    desc['webPath'] = desc['webPath'].replace('gsx52-', 'gsx53-')
    filename = Path(desc['webPath']).name
    shutil.copyfile(ASSET / 'textures' / filename, OUT / filename)

# Retain the bay centre. Turn clear of the bicycle crossing the nose of the
# old parking spot. Extend the concrete strip between its lip and the kerb.
pose = metadata['parking']
turn = 24
def rotate(degrees, axis):
    return Matrix.Rotation(math.radians(degrees), 4, axis)
def place(nid, matrix):
    obs[nid].matrix_local = matrix
    data['nodes'][nid]['matrix'] = flat(C.inverted() @ matrix @ C)
    changed.add(nid)
paving = -9.3825
x, _, z = before['nodes'][750]['matrix'][12:15]
yaw = rotate(turn, 'Z')
place(750, Matrix.Translation((x,-z,paving-pose['ground'])) @ yaw @
      rotate(pose['pitch'],'X') @ rotate(-pose['leanLeft'],'Y'))
if repack:
    slab_id = proof['pavingNode']
    assert obs[slab_id]['purpose'] == 'GSX parking paving return'
else:
    slab = box('GSX parking paving return', (6.75, (paving-9.475)/2, -7.2975),
               (2.0, 9.475+paving, .955), data['nodes'][195]['material'], bevel=.001)
    slab_id = slab['web_node_id']
    slab_node = data['nodes'][slab_id]
    slab_node['userData']['revision'] = 'moto53'
    slab['web_user_data'] = json.dumps(slab_node['userData'])
    sg = data['geometries'][slab_node['geometry']]
    sg['userData']['revision'] = 'moto53'
    sg['attributes']['uv1'] = copy.deepcopy(sg['attributes']['uv'])
    slab.data.uv_layers.new(name='UV1')
    bpy.context.view_layer.update()

if repack:
    assert data['textures'][data['materials'][data['nodes'][771]['material']]['textures']['map']]['webPath'].endswith('gsx53-contact.png')
else:
    # Reuse the existing contact plane draw. Its mask follows the final tyres
    # and foot in rolled/pitched coordinates, independent of the room shadow map.
    place(771, Matrix.Translation((x,-z,paving+.002)) @ yaw)
    side, length = 1.20, 2.50
    v, u = np.mgrid[-length/2:length/2:512j, -side/2:side/2:256j]
    def falloff(x0,y0,a,b):
        return np.exp(-.5*(((u-x0)/a)**2+((v-y0)/b)**2))
    alpha = .29*falloff(-.07,0,.26,.54) + .19*falloff(-.055,0,.17,.34)
    for name, (cx,cy,_) in pose['contacts'].items():
        if name.startswith('Tire'):
            alpha += .38*falloff(cx,cy,.077,.145) + .55*falloff(cx,cy,.032,.066)
        else:
            alpha += .38*falloff(cx,cy,.04,.052) + .5*falloff(cx,cy,.018,.024)
    mask=np.zeros((512,256,4),dtype=np.float32)
    mask[:,:,:3]=(.078,.061,.05)
    mask[:,:,3]=np.minimum(.87,alpha)*np.clip((.6-abs(u))*9,0,1)*np.clip((1.25-abs(v))*6,0,1)
    tid=texture('gsx53-contact',mask)
    data['textures'][tid].update(flipY=True,wrapS=1001,wrapT=1001,channel=0,offset=[0,0],rotation=0)
    mid=material('GSX contact',60,textures=dict(map=tid),transparent=True,depthWrite=False)
    mat=mats[mid]
    shader=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    tex=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
    mat.node_tree.links.new(tex.outputs['Alpha'],shader.inputs['Alpha'])
    surface=mesh('GSX contact',[(a*side,0,-b*length) for a,b in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]],
                 [(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)])
    surface.uv_layers.new(name='UV1')
    surface.uv_layers.active_index=0
    obs[771].data=surface
    set_material(771,mid)
    export(obs[771])
    contact=data['geometries'][data['nodes'][771]['geometry']]
    contact['attributes']['uv1']=copy.deepcopy(contact['attributes']['uv'])
    contact['userData']['revision']='moto53a'
    bpy.context.view_layer.update()

# Reuse the 22 existing draw slots. Only merge adjacent roughness levels
# within one optical family; keep transmission separate from painted parts.
clusters = {}
for i, mat in enumerate(vehicle.data.materials):
    p = json.loads(mat['gsx53_parameters'])
    key = (round(p['roughness'], 4), p['transmission'] > .5, round(p['ior'],3))
    clusters.setdefault(key, []).append(i)
while len(clusters) > len(old_ids):
    keys = sorted(clusters, key=lambda k:(k[1:], k[0]))
    _, a, b = min((b[0]-a[0], a, b) for a,b in zip(keys,keys[1:]) if a[1:] == b[1:])
    clusters[((a[0]+b[0])/2,*a[1:])] = clusters.pop(a) + clusters.pop(b)
groups = {k:[] for k in clusters}
assignment = {i:k for k, slots in clusters.items() for i in slots}
for poly in vehicle.data.polygons:
    groups[assignment[poly.material_index]].append(poly)
assert all(groups.values())
for index, ((roughness, glass, ior), polygons) in enumerate(sorted(groups.items())):
    nid = old_ids[index]
    mid = old_mats[index]
    mat = vehicle.data.materials[polygons[0].material_index].copy()
    old_material = mats[mid]
    if repack:
        old_material.name = 'Replaced proof ' + str(mid)
    mat.name = f'GSX53 surface {index:02d}'
    mat['web_material_id'] = mid
    desc = dict(id=mid, name=mat.name, type='MeshPhysicalMaterial',
                props=dict(roughness=roughness, metalness=1, side=2,
                           transparent=glass, opacity=.28 if glass else 1,
                           depthWrite=not glass, ior=ior,
                           envMapIntensity=.65),
                colors=dict(color=[1, 1, 1]), vectors={}, textures=texture_ids.copy(),
                userData=dict(authoring='Blender', motorcycle53=True))
    data['materials'][mid] = desc
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Alpha'].default_value = desc['props']['opacity']
    mats[mid] = mat

    source_indices = sorted({i for p in polygons for i in p.vertices})
    remap = {old: new for new, old in enumerate(source_indices)}
    me = bpy.data.meshes.new(f'GSX53 surface {index:02d}')
    me.from_pydata([vehicle.data.vertices[i].co for i in source_indices], [],
                  [[remap[i] for i in p.vertices] for p in polygons])
    me.materials.append(mat)
    uv0, uv1 = me.uv_layers.new(name='UVMap'), me.uv_layers.new(name='UV1')
    normals = []
    for original, poly in zip(polygons, me.polygons):
        poly.use_smooth = original.use_smooth
        for source_loop, new_loop in zip(original.loop_indices, poly.loop_indices):
            uv = vehicle.data.uv_layers['UVMap'].data[source_loop].uv
            uv0.data[new_loop].uv = uv
            uv1.data[new_loop].uv = uv
            normals.append(tuple(vehicle.data.corner_normals[source_loop].vector))
    me.uv_layers.active = uv0
    me.update()
    me.normals_split_custom_set(normals)
    name = f'GSX53 material batch {index:02d}'
    obj = obs[nid]
    obj.modifiers.clear()
    replaced = obj.data
    if repack:
        assert len(replaced.vertices) == len(me.vertices) and len(replaced.polygons) == len(me.polygons)
        assert all((a.co-b.co).length < .00001 for a,b in zip(replaced.vertices, me.vertices))
    obj.data = me
    if not replaced.users:
        bpy.data.meshes.remove(replaced)
    obj.name = name
    if not old_material.users:
        bpy.data.materials.remove(old_material)
    obj.matrix_local = Matrix.Identity(4)
    obj.material_slots[0].link = 'DATA'
    obj.hide_render = False
    obj['web_name'] = name
    obj['web_user_data'] = json.dumps(dict(authoring='Blender', blenderNode=nid, motorcycle53=True))
    me.calc_loop_triangles()
    # Index by full vertex attributes, preserving UV seams and custom normals.
    vertices, normals_out, uvs, indices = [], [], [], []
    unique = {}
    for tri in me.loop_triangles:
        for li in tri.loops:
            point = me.vertices[me.loops[li].vertex_index].co
            normal = me.corner_normals[li].vector
            uv = uv0.data[li].uv
            values = (point.x, point.z, -point.y, normal.x, normal.z, -normal.y, uv.x, uv.y)
            if values not in unique:
                unique[values] = len(vertices)
                vertices.append(values[:3])
                normals_out.append(values[3:6])
                uvs.append(values[6:])
            indices.append(unique[values])
    attrs = dict(position=compact_attribute(vertices, 3),
                 normal=compact_attribute(normals_out, 3, normalized=True),
                 uv=compact_attribute(uvs, 2, normalized=True))
    attrs['uv1'] = copy.deepcopy(attrs['uv'])
    gid = len(data['geometries'])
    data['geometries'].append(dict(id=gid, attributes=attrs,
                                   index=pack(np.array(indices, dtype='uint32')),
                                   groups=[], userData=dict(authoring='Blender', revision='moto53b')))
    data['nodes'][nid].update(id=nid, parent=750, name=name, type='Mesh', geometry=gid,
                             material=mid, matrix=flat(Matrix.Identity(4)), visible=True,
                             castShadow=True, receiveShadow=True, frustumCulled=True,
                             userData=dict(authoring='Blender', blenderNode=nid, motorcycle53=True))
    changed.add(nid)
    geometry_changed.add(nid)

bpy.data.objects.remove(vehicle, do_unlink=True)
for image in bpy.data.images:
    if image.name.startswith('GSX53_'):
        image.filepath = str(ASSET / 'textures' / Path(image.filepath).name)
details = copy.deepcopy(before['statistics']['exteriorRefinement'])
details.pop('motorcycle52',None)
data['statistics'].pop('motorcycle52Delivery',None)
details['motorcycle53'] = dict(**metadata, batches=len(groups), pavingNode=slab_id,
                              parkingNode=750, parent='moto52', turnLeft=turn, paving=paving)
assert changed == set(old_ids) | {750} | (set() if repack else {771,slab_id})
result = save('moto53b', details, material_changes=old_mats, texture_changes=texture_ids.values())
motorcycle_revision = 'moto53b'
__file__ = str(HERE / 'compact-motorcycle52-pack.py')
exec(compile(Path(__file__).read_text('utf8'), __file__, 'exec'))
