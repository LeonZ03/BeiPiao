"""Prepare r74 for Yongwang with the original optics and projected livery.
Open the output of freeze-gsx63.py in a new Blender Lab MCP background job.
"""
from pathlib import Path
import hashlib
import json
import os

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
ASSET = HERE.parent / 'assets/motorcycle'
TEMP = HERE.parents[2] / 'analysis/moto63'
scene = bpy.context.scene
bpy.context.preferences.filepaths.save_version = 0
metadata = json.loads(scene['gsx63_input'])
assert metadata['sourceScene'] == 'GSX250R_Owner_r74'
assert metadata['sourceSha256'] == hashlib.sha256(Path(os.environ['GSX63_INPUT']).read_bytes()).hexdigest()
assert metadata['sourceSha256'] == 'a3893ce4f44d18248e672629671ba22d36bb562704643583d7b88ab615f199c8'
assert json.loads((HERE.parents[2] / 'room-site/dist/assets/full-room/scene.json').read_text('utf8'))['revision'] == 'cotton59'


def progress(message):
    (TEMP / 'progress.txt').write_text(message, encoding='utf8')


def reduce_mesh(obj, budget):
    obj.data.calc_loop_triangles()
    count = len(obj.data.loop_triangles)
    if count > budget:
        bpy.context.view_layer.objects.active = obj
        mod = obj.modifiers.new('Courtyard surface budget', 'DECIMATE')
        mod.ratio = budget / count
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)


progress('Preserving r74 optics')
objects = {o.name[2:]: o for o in scene.objects}
assert len(objects) == metadata['sourceParts']
# Keep the scalloped reflector, the vertical prism strips and the dark bulb
# shield intact. Spend fewer triangles on curved clear polycarbonate skins.
protect = {}
for name, obj in objects.items():
    if name.startswith(('Headlight_', 'R71_UpperFlutes', 'R71_OpticSeal',
                        'R71_ReflectorShelf', 'Indicator_', 'Taillight_Lens',
                        'R74_OpticalRib', 'R71_RearLensReed')):
        protect[name] = obj
        if name == 'Headlight_Lens':
            reduce_mesh(obj, 3800)
        elif name.startswith(('Indicator_Rear_Lens', 'Indicator_R', 'Indicator_L', 'Indicator_Base')):
            reduce_mesh(obj, 860)
        elif name.startswith('Indicator_'):
            reduce_mesh(obj, 420)
        elif name in ('Headlight_Housing', 'Headlight_InnerMask'):
            reduce_mesh(obj, 1050)
        obj.data.calc_loop_triangles()
optics = {k: len(o.data.loop_triangles) for k,o in protect.items()}
assert optics['Headlight_Reflector'] > 2000 and optics['R71_UpperFlutes'] > 900
body = objects['Tire_Rear']
for name, obj in objects.items():
    obj.select_set(name not in protect)
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
progress('Simplifying the rest of the assembly')
reduce_mesh(body, 319985 - sum(optics.values()))
for obj in protect.values():
    obj.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()
body.name = 'GSX53_BakedVehicle'
tri = body.modifiers.new('Triangulate optical parts', 'TRIANGULATE')
if hasattr(tri, 'keep_custom_normals'):
    tri.keep_custom_normals = True
bpy.ops.object.modifier_apply(modifier=tri.name)
mesh = body.data
mesh.calc_loop_triangles()
assert 300000 < len(mesh.polygons) == len(mesh.loop_triangles) <= 320000, len(mesh.loop_triangles)
exec(compile((HERE / 'park-gsx53.py').read_text('utf8'), 'park-gsx53.py', 'exec'))
parking = park(body)
bpy.data.orphans_purge(do_recursive=True)
while mesh.uv_layers:
    mesh.uv_layers.remove(mesh.uv_layers[0])
uv0 = mesh.uv_layers.new(name='UVMap')
materials = list(mesh.materials)
assert len(materials) <= 100
nodes = [next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED') for m in materials]
linked = {m.name for m,n in zip(materials,nodes)
          if n.inputs['Base Color'].is_linked or n.inputs['Metallic'].is_linked}
seat = 'COL_R72_FactorySeat'
screen = 'COL_R67_OwnerWindscreen'
print_ids = {'COL_R73_Side', 'COL_R67_TailWordmark', 'COL_R67_NoseBlue',
             'COL_R72_FactoryTank', 'COL_R67_EngineBadge'}
assert print_ids | {screen, seat} <= linked
mat_ids = np.empty(len(mesh.polygons), dtype=np.int32)
mesh.polygons.foreach_get('material_index', mat_ids)
uv = np.zeros((len(mesh.loops), 2), dtype=np.float32)


def layout(names, rect):
    # Pack only textured triangles. Flat metal and rubber parts will use
    # separate solid swatches, avoiding bleeding between tiny UV islands.
    ids = np.flatnonzero(np.isin(mat_ids, [mesh.materials.find(m) for m in names]))
    indices = sorted({i for k in ids for i in mesh.polygons[int(k)].vertices})
    remap = {i:j for j,i in enumerate(indices)}
    sub = bpy.data.meshes.new('Artwork UV chart')
    sub.from_pydata([mesh.vertices[i].co for i in indices], [],
                    [[remap[i] for i in mesh.polygons[int(k)].vertices] for k in ids])
    sub.update()
    tmp = bpy.data.objects.new('Artwork UV chart', sub)
    scene.collection.objects.link(tmp)
    body.select_set(False)
    bpy.context.view_layer.objects.active = tmp
    tmp.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.05, island_margin=.004, area_weight=.1)
    bpy.ops.object.mode_set(mode='OBJECT')
    chart = np.empty((len(sub.loops), 2), dtype='f')
    sub.uv_layers.active.data.foreach_get('uv', chart.ravel())
    assert len(chart) == 3 * len(ids) and np.isfinite(chart).all()
    uv.reshape(-1,3,2)[ids] = (chart.reshape(-1,3,2) * rect[2:] + rect[:2]) / 3072
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.meshes.remove(sub)
    bpy.context.view_layer.objects.active = body
    body.select_set(True)


progress('Packing r74 projection charts')
layout(print_ids, (12, 1320, 3048, 1740))
layout(linked - print_ids - {screen, seat}, (12, 624, 2136, 672))
layout({screen}, (2172, 624, 888, 672))
# Keep the original YZ paint field continuous across folds on either side.
seat_node = nodes[mesh.materials.find(seat)]
stencils = {n.image.name:n.image for n in seat_node.id_data.nodes if n.type == 'TEX_IMAGE'}
seat_faces = [mesh.polygons[int(k)] for k in np.flatnonzero(mat_ids == mesh.materials.find(seat))]
panels = {}
for name, sign, rect in [('RightUZ', 1, (12, 12, 1512, 420)), ('LeftZUI', -1, (1548, 12, 1512, 420))]:
    ids = [li for f in seat_faces if f.center.x * sign > 0 for li in f.loop_indices]
    points = np.array([mesh.vertices[mesh.loops[li].vertex_index].co[:] for li in ids])
    t = (points[:,1:] - [-.491,.599]) / [.646,.201]
    assert t.min() > 0 and t.max() < 1 and np.all(points[:,0] * sign > 0)
    size = np.array(rect[2:]) - 18
    uv[ids] = (np.array(rect[:2]) + 9 + size*t) / 3072
    image = stencils['INK_r72_'+name]
    assert image.packed_file
    panels[name] = dict(triangles=len(ids)//3, source=list(image.size), rect=list(rect),
                        pixelsPerMetre=np.rint(size / [.646,.201]).astype(int).tolist())
assert sum(p['triangles'] for p in panels.values()) == len(seat_faces)

# Two padded rows of constant swatches, shared with the livery textures.
swatches = {}
for i, (mat, shader) in enumerate(zip(materials, nodes)):
    if mat.name not in linked:
        x,y = (i%50)*60+66, (i//50)*72+486
        uv.reshape(-1,3,2)[mat_ids == i] = np.array([x,y])/3072
        swatches[i] = (x,y)
    mat['gsx53_parameters'] = json.dumps(dict(
        roughness=shader.inputs['Roughness'].default_value,
        metalness=shader.inputs['Metallic'].default_value,
        transmission=shader.inputs['Transmission Weight'].default_value,
        ior=shader.inputs['IOR'].default_value, coat=shader.inputs['Coat Weight'].default_value))
assert 0 < uv.min() and uv.max() < 1
uv0.data.foreach_set('uv', uv.ravel())
mesh.update()
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 1
scene.render.threads_mode = 'FIXED'
scene.render.threads = 6
scene.render.bake.margin = 4
scene.render.bake.margin_type = 'EXTEND'
scene.render.bake.use_pass_direct = False
scene.render.bake.use_pass_indirect = False
scene.render.bake.use_pass_color = True
outputs = [next(n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
           for mat in materials]
maps = {}
for key,socket,res in [('albedo','Base Color',3072), ('metalness','Metallic',2048)]:
    progress('Baking r74 ' + key)
    atlas = bpy.data.images.new('GSX63_'+key, width=res, height=res, alpha=False)
    atlas.colorspace_settings.name = 'sRGB' if key == 'albedo' else 'Non-Color'
    for mat, shader, output in zip(materials, nodes, outputs):
        tree = mat.node_tree
        target = tree.nodes.new('ShaderNodeTexImage')
        target.image = atlas
        tree.nodes.active = target
        emission = tree.nodes.new('ShaderNodeEmission')
        value = shader.inputs[socket]
        if mat.name == screen and key == 'metalness':
            # The source uses the windscreen print's alpha for both paint
            # and opacity. Keep that original mask in the unused green
            # channel. Three.js reads metallic from blue only.
            paint = shader.inputs['Base Color'].links[0].from_node
            mask = paint.inputs[0].links[0].from_socket
            assert mask.name == 'Alpha' and mask.node.image.name == 'windscreen_marks.png'
            assert not value.is_linked and value.default_value == 0
            combine = tree.nodes.new('ShaderNodeCombineColor')
            tree.links.new(mask, combine.inputs[1])
            tree.links.new(combine.outputs[0], emission.inputs['Color'])
        elif value.is_linked:
            tree.links.new(value.links[0].from_socket, emission.inputs['Color'])
        else:
            emission.inputs['Color'].default_value = (value.default_value if key == 'albedo'
                                                       else (value.default_value,)*3 + (1,))
        tree.links.new(emission.outputs[0], output.inputs['Surface'])
    assert bpy.ops.object.bake(type='EMIT') == {'FINISHED'}
    rgba = np.empty((res,res,4), dtype='f')
    atlas.pixels.foreach_get(rgba.ravel())
    assert np.max(rgba[res//2:,:,:3]) > .4, key
    for i,(x,y) in swatches.items():
        col = nodes[i].inputs[socket].default_value
        if key == 'albedo':
            col = np.array(col[:3])
            col = np.where(col <= .0031308, 12.92*col, 1.055*col**(1/2.4)-.055)
        a,b,r = round(x*res/3072),round(y*res/3072),round(27*res/3072)
        rgba[b-r:b+r,a-r:a+r,:3] = col
        rgba[b-r:b+r,a-r:a+r,3] = 1
    atlas.pixels.foreach_set(rgba.ravel())
    atlas.update()
    filename = 'gsx53-'+key+'.png'
    atlas.filepath_raw = str(ASSET/'textures'/filename)
    atlas.file_format = 'PNG'
    atlas.save()
    atlas.filepath = '//textures/'+filename
    maps[socket] = atlas
    del rgba
for mat, shader, output in zip(materials, nodes, outputs):
    tree = mat.node_tree
    for node in list(tree.nodes):
        if node not in {shader, output}:
            tree.nodes.remove(node)
    tree.links.new(shader.outputs['BSDF'], output.inputs['Surface'])
    shader.inputs['Emission Strength'].default_value = 0
    # Preserve original transmission, IOR and coat in the editable source.
    for slot,atlas in maps.items():
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.image = atlas
        if mat.name == screen and slot == 'Metallic':
            split = tree.nodes.new('ShaderNodeSeparateColor')
            tree.links.new(tex.outputs['Color'], split.inputs[0])
            tree.links.new(split.outputs[2], shader.inputs['Metallic'])
            clear = tree.nodes.new('ShaderNodeMath')
            clear.operation = 'MULTIPLY_ADD'
            clear.inputs[1].default_value = -shader.inputs['Transmission Weight'].default_value
            clear.inputs[2].default_value = shader.inputs['Transmission Weight'].default_value
            tree.links.new(split.outputs[1], clear.inputs[0])
            tree.links.new(clear.outputs[0], shader.inputs['Transmission Weight'])
        else:
            tree.links.new(tex.outputs['Color'], shader.inputs[slot])
mesh.uv_layers.new(name='UV1').data.foreach_set('uv', uv.ravel())
mesh.uv_layers.active_index = 0
mesh.update()
bpy.data.orphans_purge(do_recursive=True)
for image in list(bpy.data.images):
    if image not in maps.values():
        bpy.data.images.remove(image)
metadata.update(triangles=len(mesh.polygons), materials=len(materials), parking=parking,
                isolatedLivery=True, atlasSize=3072, metalnessSize=2048, revision='gsx63',
                seatPanels=panels, optics=optics, windscreenInk='metalnessMap.g')
scene['gsx53'] = json.dumps(metadata)
bpy.ops.wm.save_as_mainfile(filepath=str(ASSET/'GSX250R-courtyard.blend'), relative_remap=False)
(ASSET/'gsx53-source.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2), encoding='utf8')
progress('r74 parked and prepared')
result = dict(triangles=metadata['triangles'], materials=len(materials), optics=sum(optics.values()),
              contacts=parking['contacts'])
