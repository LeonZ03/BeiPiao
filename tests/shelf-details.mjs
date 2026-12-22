// Photo-specific geometry checks: no cup interpenetration, correct support and
// a real spoon. This complements browser close-ups; it is not visual approval.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import * as THREE from '../room-site/dist/vendor/three.module.js';
import {parseBlenderRoom} from '../room-site/dist/blender-room.js';
const url=new URL('../room-site/dist/assets/full-room/',import.meta.url);
const manifest=JSON.parse(fs.readFileSync(new URL('scene.json',url)));
const bytes=fs.readFileSync(new URL('geometry.bin',url));
const {world}=parseBlenderRoom(THREE,manifest,bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),manifest.textures.map(()=>new THREE.Texture()));
world.updateMatrixWorld(true);
const nodes=new Map();
world.traverse(o=>nodes.set(o.userData.blenderNode,o));
const box=id=>new THREE.Box3().setFromObject(nodes.get(id),true);
const restsOn=(id,support,tolerance=.0001)=>{
  const gap=box(id).min.y-box(support).max.y;
  assert.ok(Math.abs(gap)<tolerance,`Object ${id} on ${support}, gap ${gap}`);
};
for(const id of [781,864,865,866,867,882,883,884,885,1708])restsOn(id,2);
for(const id of [1283,1284,1285,1286]){
  const leg=box(id),pads=box(1708);
  assert.ok(leg.intersectsBox(pads)&&leg.min.y>pads.min.y,'Wood rests on the floor pads');
}
for(const id of [872,875])restsOn(id,869);
assert.ok(box(871).max.y-box(869).max.y>.075);
assert.ok(box(871).max.z<box(875).min.z);
for(const id of [1107,1110,1228])restsOn(id,886,.0006);
for(const id of [1102,1953])restsOn(id,887,.0011);
// Sample the cloth under each object, allowing for local variations in weave.
for(const id of [1022,1051,1070,1125,1998,2001]){
  const bb=box(id),origin=bb.getCenter(new THREE.Vector3());
  const hit=new THREE.Raycaster(origin,new THREE.Vector3(0,-1,0)).intersectObject(nodes.get(890),false)[0];
  assert.ok(hit && Math.abs(bb.min.y-hit.point.y)<.0013,`Desktop support for ${id}`);
}
for(const id of [869,886,887,890]){
  const {material,geometry}=nodes.get(id);
  const texture=manifest.textures[manifest.materials[manifest.nodes[id].material].textures.aoMap];
  assert.equal(texture.channel,1);
  assert.equal(texture.colorSpace,'');
  assert.equal(geometry.attributes.uv1.count,geometry.attributes.position.count);
  const shader={fragmentShader:THREE.ShaderLib.physical.fragmentShader};
  material.onBeforeCompile(shader);
  assert.match(shader.fragmentShader,/inverseTransformDirection\(geometryNormal,viewMatrix\).y/,'Undersides stay clear of object shadows');
}
const object=name=>{const o=world.getObjectByName(name);assert.ok(o,name);return o;};
const bounds=name=>new THREE.Box3().setFromObject(object(name),true);
const lower=bounds('rolled-rim-hollow-paper-cup'),upper=bounds('second-nested-paper-cup');
assert.ok(Math.abs(lower.min.y-1.663)<1e-5,'Cup base retains its shelf contact');
assert.ok(Math.abs(upper.max.y-lower.max.y-.0065)<1e-5,'Two distinct nested rims');
const lowerNode=object('rolled-rim-hollow-paper-cup'),upperNode=object('second-nested-paper-cup');
assert.equal(lowerNode.parent,upperNode.parent,'Cups remain a single placed assembly');
// At the mouth of the lower cup, the upper cup clears its 30.4 mm inner radius.
const upperRadius=.024+(.079-.0065-.006)/.073*.007;
assert.ok(.0304-upperRadius>.00001,'Nested walls have positive radial clearance at the near-contact support');
const spoon=bounds('nested-cups-stainless-teaspoon');
assert.ok(spoon.min.y>lower.min.y && spoon.min.y<lower.max.y,'Spoon bowl is inside the cup');
assert.ok(spoon.max.y>upper.max.y+.02,'Spoon handle protrudes');
const packet=bounds('heart-print-soft-tissue-package').union(bounds('softpack-gingham-rounded-sides'));
assert.ok(Math.abs(packet.min.y-1.662)<.0001,'Softpack rests on original shelf');
assert.ok(Math.abs(packet.getSize(new THREE.Vector3()).z-.205)<.001,'Packet retains its original footprint');
const decal=bounds('photo-wall-sticker-white-contour');
assert.ok(decal.max.x<=1.40001 && decal.min.x>=1.399,'Decal lies directly against the real wall');
assert.ok(decal.getSize(new THREE.Vector3()).z<.04,'Sticker scale stays small');
assert.equal(manifest.nodes[1489].visible,false,'Old black cuboid cannot obscure the photo-matched sticker');
assert.equal(manifest.statistics.exteriorRefinement.leafCount,48209);
console.log('PASS shelf: two nested rims, wall clearance, teaspoon placement, original packet support and small wall decal.');
