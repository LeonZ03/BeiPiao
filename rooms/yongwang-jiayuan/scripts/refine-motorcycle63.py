"""cotton59 -> moto63. Install the owner's r74 motorcycle via Blender Lab MCP."""
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
exec(compile((HERE / 'exterior-authoring.py').read_text('utf8'),
             str(HERE / 'exterior-authoring.py'), 'exec'))
assert data['revision'] == bpy.context.scene.get('web_revision') == 'cotton59'
ASSET = SOURCE.parent / 'motorcycle'
metadata = json.loads((ASSET / 'gsx53-source.json').read_text('utf8'))
assert metadata['revision'] == 'gsx63' and metadata['sourceScene'] == 'GSX250R_Owner_r74'
assert metadata['sourceSha256'] == 'a3893ce4f44d18248e672629671ba22d36bb562704643583d7b88ab615f199c8'
details = copy.deepcopy(before['statistics']['exteriorRefinement'])
proof = details['motorcycle53']
assert proof['revision'] == 'gsx54' and proof['parkingNode'] == 750 and proof['pavingNode'] == 2044
ids = [*range(751, 771), 2042, 2043]
assert ids == [n['id'] for n in data['nodes'] if n.get('parent') == 750]
mids = [data['nodes'][i]['material'] for i in ids]
assert sorted(mids) == sorted(details['yard56']['motorcycleMaterials'])
assert not any(n.get('material') in mids for n in data['nodes'] if n['id'] not in ids)
texture_ids = data['materials'][mids[0]]['textures'].copy()
assert not any(set(m['textures'].values()) & set(texture_ids.values())
               for m in data['materials'] if m['id'] not in mids)
for tid in texture_ids.values():
    desc = data['textures'][tid]
    assert desc['revision'] == 'moto54'
    desc['revision'] = 'moto63'
    assert Path(desc['webPath']).name in {'gsx53-albedo.png', 'gsx53-metalness.png'}

old_images = {n.image for mid in mids for n in mats[mid].node_tree.nodes if n.type == 'TEX_IMAGE'}
with bpy.data.libraries.load(str(ASSET / 'GSX250R-courtyard.blend'), link=False) as (src, dst):
    dst.objects = ['GSX53_BakedVehicle']
vehicle = dst.objects[0]
collection.objects.link(vehicle)
bpy.context.view_layer.update()
assert len(vehicle.data.polygons) == metadata['triangles'] <= 320000
assert metadata['windscreenInk'] == 'metalnessMap.g'
pose, paving = metadata['parking'], proof['paving']
assert pose['leanLeft'] == proof['parking']['leanLeft'] == 11 and proof['turnLeft'] == 24
assert all(abs(Vector(v).z) < .00002 and (Vector(v) - Vector(proof['parking']['contacts'][name])).length < .03
           for name,v in pose['contacts'].items())
# The tyre tessellation may change the low points slightly. Solve pitch and
# height again, without shifting the parking bay, its yaw or its ground shadow.
def rotation(angle,axis):
    return Matrix.Rotation(math.radians(angle),4,axis)


x,_,z = before['nodes'][750]['matrix'][12:15]
matrix = (Matrix.Translation((x,-z,paving-pose['ground'])) @ rotation(proof['turnLeft'],'Z')
          @ rotation(pose['pitch'],'X') @ rotation(-pose['leanLeft'],'Y'))
obs[750].matrix_local = matrix
data['nodes'][750]['matrix'] = flat(C.inverted() @ matrix @ C)
changed.add(750)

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


# The public IDs are shared with the yard lighting and navigation. Keep all
# 22, reserving dedicated optical families rather than thresholding transmission.
# Values are the surface family, daylight coverage and owner material names.
special = {
    752: ('instruments', .16, {'COL_R67_ClearLens', 'COL_R67_ScreenGlass', 'COL_R71_antiGlare'}),
    753: ('screen', .19, {'COL_R67_OwnerWindscreen'}),
    754: ('rearSignal', .24, {'COL_R74_SignalGlass'}),
    755: ('frontSignal', .13, {'COL_R69_Indicator_L', 'COL_R69_Indicator_R'}),
    756: ('reflector', 1, {'COL_R71_foil', 'COL_R71_prism', 'COL_R71_nickel', 'COL_R71_alloyReed'}),
    757: ('headlight', .055, {'COL_R71_cover', 'COL_R71_smoke'}),
    766: ('ruby', 1, {'COL_R71_Garnet', 'COL_R71_Ruby', 'COL_R71_RubyFlute', 'COL_R71_Reflector'}),
}
finishes = {751:.045, 758:.155, 759:.221, 760:.27, 761:.289, 762:.314, 763:.35, 764:.38,
            765:.425, 767:.49, 768:.525, 769:.548, 770:.575, 2042:.63, 2043:.685}
groups = {nid: [] for nid in ids}
params = [json.loads(m['gsx53_parameters']) for m in vehicle.data.materials]
slots = []
for mat,p in zip(vehicle.data.materials,params):
    key = mat.name.split('.')[0]
    target = next((nid for nid, (_, _, names) in special.items() if key in names), None)
    if target is None:
        assert p['transmission'] < .1, key
        target = min(finishes, key=lambda n: abs(finishes[n]-p['roughness']))
    slots.append(target)
for poly in vehicle.data.polygons:
    groups[slots[poly.material_index]].append(poly)
assert all(groups.values()), {k:len(v) for k,v in groups.items()}
assert slots[vehicle.data.materials.find('COL_R72_FactorySeat')] == 760
assert len(groups[757]) == sum(count for name,count in metadata['optics'].items()
                               if name in {'Headlight_Lens','Headlight_Bulb'} or name.startswith('Headlight_PositionLens'))
replacements = {}
for index, nid in enumerate(ids):
    polygons, mid = groups[nid], mids[index]
    role, alpha, _ = special.get(nid, ('', 1, None))
    glass = alpha < 1
    mat = vehicle.data.materials[polygons[0].material_index].copy()
    p = params[polygons[0].material_index]
    roughness = finishes.get(nid, {'reflector':.142, 'ruby':.24}.get(role, round(p['roughness'],4)))
    ior = round(p['ior'],3) if glass else 1.5
    mat.name = f'GSX63 {role or "surface"} {index:02d}'
    mat['web_material_id'] = mid
    old_material = mats[mid]
    mats[mid] = mat
    tags = dict(authoring='Blender', motorcycle53=True)
    if role:
        tags['gsxOptic'] = role
    props = dict(roughness=roughness, metalness=1, side=0 if glass else 2,
                 transparent=glass, opacity=alpha, depthWrite=not glass, ior=ior,
                 envMapIntensity=.65)
    if glass or role == 'ruby':
        props.update(clearcoat=round(p['coat'],3), clearcoatRoughness=roughness)
    data['materials'][mid] = dict(id=mid, name=mat.name, type='MeshPhysicalMaterial',
                                  props=props, colors=dict(color=[1,1,1]), vectors={},
                                  textures=texture_ids.copy(), userData=tags)
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['IOR'].default_value = ior
    if not glass and role != 'ruby':
        bsdf.inputs['Transmission Weight'].default_value = 0
        bsdf.inputs['Coat Weight'].default_value = 0

    source_indices = sorted({i for p in polygons for i in p.vertices})
    remap = {old: new for new, old in enumerate(source_indices)}
    me = bpy.data.meshes.new(f'GSX63 surface {index:02d}')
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
    name = f'GSX63 material batch {index:02d}'
    obj = obs[nid]
    obj.modifiers.clear()
    replaced = obj.data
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
    original = before['nodes'][nid]
    gid = original['geometry']
    replacements[gid] = dict(id=gid, attributes=attrs, index=pack(np.array(indices, dtype='uint32')),
                             groups=[], userData=dict(authoring='Blender', revision='moto63'))
    data['nodes'][nid].update(name=name, castShadow=not glass, receiveShadow=not glass,
                              renderOrder=1 if glass else 0)
    changed.add(nid)
    geometry_changed.add(nid)

bpy.data.objects.remove(vehicle, do_unlink=True)
for image in old_images:
    assert not image.users
    bpy.data.images.remove(image)
for image in bpy.data.images:
    if image.name.startswith('GSX63_'):
        image.filepath = str(ASSET / 'textures' / Path(image.filepath).name)
        assert image.users >= 22 and Path(image.filepath).is_file()
assert changed == {750, *ids} and geometry_changed == set(ids)
assert sum(r['index']['length'] for r in replacements.values()) == metadata['triangles'] * 3
details['motorcycle53'] = dict(**metadata, batches=len(ids), pavingNode=proof['pavingNode'],
                              parkingNode=750, parent='cotton59', turnLeft=proof['turnLeft'], paving=paving)
data['statistics'].pop('motorcycle53Delivery')
save('moto63', details, material_changes=mids, texture_changes=texture_ids.values(),
     replacements=replacements)
for tid in texture_ids.values():
    filename = Path(data['textures'][tid]['webPath']).name
    shutil.copyfile(ASSET / 'textures' / filename, OUT / filename)
motorcycle_revision = 'moto63'
__file__ = str(HERE / 'compact-motorcycle52-pack.py')
exec(compile(Path(__file__).read_text('utf8'), __file__, 'exec'))
