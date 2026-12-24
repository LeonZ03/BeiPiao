"""Read the owner's r74 via Blender Lab MCP, leaving the original file untouched.

GSX63_INPUT must point at the approved GSX250R.blend. Open a small working
blend for this step. The intermediate is regenerated for each new source.
"""
from pathlib import Path
import hashlib
import json
import os

import bpy

ROOT = Path(__file__).resolve().parents[3]
TEMP = ROOT / 'analysis/moto63'
TEMP.mkdir(exist_ok=True, parents=True)
source = Path(os.environ['GSX63_INPUT'])
sha = hashlib.sha256(source.read_bytes()).hexdigest()
assert sha == 'a3893ce4f44d18248e672629671ba22d36bb562704643583d7b88ab615f199c8'
assert json.loads((ROOT / 'room-site/dist/assets/full-room/scene.json').read_text('utf8'))['revision'] == 'cotton59'


def progress(message):
    (TEMP / 'progress.txt').write_text(message, encoding='utf8')


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
bpy.context.preferences.filepaths.save_version = 0
progress('Reading r74')
with bpy.data.libraries.load(str(source), link=False) as (src, dst):
    assert 'GSX250R_Owner_r74' in src.scenes
    dst.objects = list(src.objects)
parts = [o for o in dst.objects if o.type in {'MESH', 'CURVE', 'EMPTY'}]
visible = [o for o in parts if o.type != 'EMPTY' and not o.hide_render and not o.name.startswith('Tool_')]
assert len(visible) == 1593
for obj in parts:
    for mod in obj.modifiers:
        if mod.type == 'SUBSURF':
            mod.levels = min(mod.levels, 2)
            mod.render_levels = mod.levels
    if obj.type == 'CURVE':
        obj.data.bevel_resolution = min(obj.data.bevel_resolution, 2)
    scene.collection.objects.link(obj)
progress('Evaluating r74 assemblies')
bpy.context.view_layer.update()
graph = bpy.context.evaluated_depsgraph_get()
frozen, counts = [], {}
for i, obj in enumerate(visible):
    evaluated = obj.evaluated_get(graph)
    mesh = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True, depsgraph=graph)
    mesh.calc_loop_triangles()
    counts[obj.name] = len(mesh.loop_triangles)
    copy = bpy.data.objects.new('f_' + obj.name, mesh)
    copy.matrix_world = evaluated.matrix_world.copy()
    if obj.name.startswith(('SideStand', 'R70_Stand', 'Tire_')):
        group = copy.vertex_groups.new(name=obj.name)
        group.add(list(range(len(mesh.vertices))), 1, 'REPLACE')
    frozen.append(copy)
    if i % 100 == 0:
        progress(f'Freezing {i}/{len(visible)}')
bpy.data.batch_remove(ids=list(dst.objects))
for obj in frozen:
    scene.collection.objects.link(obj)
    obj.select_set(False)
bpy.data.orphans_purge(do_recursive=True)
progress('Reducing dense mechanical meshes')
# Reduce very large parts before any global simplification. Do not change the
# upstream voxel sizes, which would punch holes in thin painted surfaces.
dense = []
for obj in frozen:
    name = obj.name[2:]
    budget = 16000 if name.startswith('Tire_') else 24000
    if counts[name] > budget * 1.15:
        mod = obj.modifiers.new('Surface budget', 'DECIMATE')
        mod.ratio = budget / counts[name]
        mod.use_collapse_triangulate = True
        dense.append(obj)
bpy.context.view_layer.update()
graph = bpy.context.evaluated_depsgraph_get()
reduced = [(o, bpy.data.meshes.new_from_object(o.evaluated_get(graph),
            preserve_all_data_layers=True, depsgraph=graph)) for o in dense]
for obj, mesh in reduced:
    obj.modifiers.clear()
    obj.data = mesh
bpy.data.orphans_purge(do_recursive=True)
for obj in frozen:
    obj.data.calc_loop_triangles()
remaining = {o.name[2:]: len(o.data.loop_triangles) for o in frozen}
(TEMP / 'evaluated.json').write_text(json.dumps(remaining), encoding='utf8')
result = dict(sourceSha256=sha, sourceFile=source.name, sourceScene='GSX250R_Owner_r74',
              sourceParts=len(visible), evaluatedTriangles=sum(counts.values()), sourceRemeshPreserved=True)
scene['gsx63_input'] = json.dumps(result)
bpy.ops.wm.save_as_mainfile(filepath=str(TEMP / 'evaluated.blend'))
progress('r74 frozen')
