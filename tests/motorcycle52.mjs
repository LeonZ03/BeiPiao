// Courtyard GSX replacement: scoped geometry/material/runtime contract.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createFlyNavigation,batchStaticGeometry} from '../room-site/dist/navigation.js';
import * as THREE from '../room-site/dist/vendor/three.module.js';
import {parseBlenderRoom} from '../room-site/dist/blender-room.js';

const base=new URL('../room-site/dist/assets/full-room/',import.meta.url);
const manifest=JSON.parse(fs.readFileSync(new URL('scene.json',base)));
const metadata=JSON.parse(fs.readFileSync(new URL('../rooms/yongwang-jiayuan/assets/motorcycle/gsx53-source.json',import.meta.url)));
const bytes=fs.readFileSync(new URL('geometry.bin',base));
assert.ok(bytes.length<100*1024*1024,'Keep the tracked binary below the hosting limit');
assert.equal(manifest.statistics.motorcycle63Delivery.liveArraysByteIdentical,true);
assert.equal(manifest.statistics.motorcycle63Delivery.stableGeometryIds,true);
assert.equal(manifest.statistics.motorcycle63Delivery.compactBytes,bytes.length);
const pack=parseBlenderRoom(THREE,manifest,bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),manifest.textures.map(()=>new THREE.Texture()));
pack.world.updateMatrixWorld(true);
const nodes=new Map();
pack.world.traverse(o=>nodes.set(o.userData.blenderNode,o));
const parts=manifest.nodes.filter(n=>n.userData?.motorcycle53);
assert.equal(parts.length,manifest.statistics.exteriorRefinement.motorcycle53.batches);
assert.ok(parts.length<=24,'Do not expand the source parts into individual draws');
assert.ok(metadata.sourceRemeshPreserved,'Preserve thin source fairings before mesh reduction');
assert.ok(metadata.triangles<=320000);
let triangles=0,vertices=0;
const bounds=new THREE.Box3();
for(const desc of parts){
  assert.equal(desc.parent,750,'Keep the existing parking root');
  const obj=nodes.get(desc.id),g=obj.geometry,m=obj.material;
  assert.ok(g.attributes.uv&&g.attributes.uv1);
  assert.equal(g.index.count%3,0);
  triangles+=g.index.count/3;vertices+=g.attributes.position.count;
  bounds.union(new THREE.Box3().setFromObject(obj,true));
  const normal=g.attributes.normal;
  for(let i=0;i<normal.count;i++)assert.ok(Math.abs(new THREE.Vector3().fromBufferAttribute(normal,i).length()-1)<.01,'Unit normals survive export');
  const uv=g.attributes.uv.array;
  for(const v of uv)assert.ok(v>=-.001&&v<=1.001,'Atlas UVs remain within the baked image');
  assert.ok(m.map&&m.metalnessMap);
  assert.ok(m.roughness>=.03&&m.roughness<=1);
}
assert.equal(triangles,metadata.triangles);
assert.ok(vertices<triangles*2,'Use indexed geometry with shared vertices');
const parking=nodes.get(750),local=new THREE.Box3();
const invert=parking.matrixWorld.clone().invert();
const low=[Infinity,Infinity,Infinity],point=new THREE.Vector3();
for(const part of parking.children){
  const a=part.geometry.attributes.position;
  for(let i=0;i<a.count;i++){
    point.fromBufferAttribute(a,i).applyMatrix4(part.matrixWorld).applyMatrix4(invert);
    local.expandByPoint(point);
    if(point.y>.14)continue;
    const j=point.z<-.4?0:point.z>.4?1:2;
    if(j===2&&point.x>-.24)continue;
    point.applyMatrix4(parking.matrixWorld);
    low[j]=Math.min(low[j],point.y);
  }
}
const size=local.getSize(new THREE.Vector3());
assert.ok(size.x>.5&&size.x<1.1&&size.z>1.8&&size.z<2.4,'Keep real motorcycle proportions');
assert.ok(bounds.min.y>-9.40&&bounds.min.y<-9.30,'Tyres remain on the courtyard paving');

assert.equal(manifest.revision,'moto63');
assert.equal(metadata.sourceSha256,'a3893ce4f44d18248e672629671ba22d36bb562704643583d7b88ab615f199c8');
assert.equal(metadata.sourceScene,'GSX250R_Owner_r74');
assert.equal(metadata.sourceParts,1593);
const bike=manifest.statistics.exteriorRefinement.motorcycle53;
for(const [key,value] of Object.entries(metadata))assert.deepEqual(bike[key],value,key);
const optics=new Map(parking.children.filter(o=>o.material.userData.gsxOptic)
  .map(o=>[o.material.userData.gsxOptic,o]));
for(const role of ['headlight','frontSignal','rearSignal','screen']){
  const part=optics.get(role),m=part.material;
  assert.ok(m.transparent&&!m.depthWrite&&m.depthTest&&!part.castShadow,role);
  assert.equal(m.side,THREE.FrontSide,'Avoid stacking the two sides of a solid lens');
  assert.ok(m.opacity>0&&m.opacity<=.25);
}
const {headlight,reflector}=Object.fromEntries(optics);
assert.ok(headlight.material.opacity<.1&&headlight.material.ior===1.46);
assert.ok(!reflector.material.transparent&&reflector.material.depthWrite);
assert.equal(metadata.windscreenInk,'metalnessMap.g');
assert.equal(optics.get('ruby').material.transparent,false);
assert.ok(optics.get('ruby').material.clearcoat>0);
assert.equal(new Set([...optics.values()].map(o=>o.material.customProgramCacheKey())).size,optics.size);
for(const [role,part] of optics){
  const shader={uniforms:{},...THREE.ShaderLib.physical};
  part.material.onBeforeCompile(shader);
  const code=shader.fragmentShader;
  assert.ok(shader.uniforms.yardShadow&&code.includes('courtyardHaze'));
  if(role==='reflector')assert.ok(code.includes('lampForward')&&shader.vertexShader.includes('lampForward'));
  else if(role==='screen')assert.ok(code.includes('texelMetalness.g'));
  else if(role!=='ruby')assert.ok(code.includes('diffuseColor.a=coverage'));
}
assert.equal(metadata.optics.Headlight_Reflector,5196);
assert.ok(metadata.optics.R71_UpperFlutes>900&&metadata.optics.Headlight_Lens>3500);
for(const [part,names] of [
  [headlight,['Headlight_Lens','Headlight_PositionLens_L','Headlight_PositionLens_R','Headlight_Bulb']],
  [optics.get('rearSignal'),['Indicator_Rear_Lens_L','Indicator_Rear_Lens_R']],
  [optics.get('frontSignal'),['Indicator_L','Indicator_R']]
])assert.equal(part.geometry.index.count/3,names.reduce((sum,key)=>sum+metadata.optics[key],0));
assert.ok(metadata.isolatedLivery);
assert.deepEqual(metadata.seatPanels,manifest.statistics.exteriorRefinement.motorcycle53.seatPanels);
for(const [side,panel] of Object.entries(metadata.seatPanels)){
  const [x,y,w,h]=panel.rect, {geometry}=nodes.get(760);
  const uv=geometry.attributes.uv, p=geometry.attributes.position;
  let count=0;
  for(const i of geometry.index.array){
    const u=uv.getX(i)*3072,v=uv.getY(i)*3072;
    if(u<x||u>x+w||v<y||v>y+h)continue;
    assert.equal(p.getX(i)>0,side==='RightUZ');
    assert.ok(Math.abs(u-x-9-(-p.getZ(i)+.491)*(w-18)/.646)<.15);
    assert.ok(Math.abs(v-y-9-(p.getY(i)-.599)*(h-18)/.201)<.15);
    count++;
  }
  assert.equal(count,3*panel.triangles);
  assert.ok((w-18)/.646>=1300 && (h-18)/.201>=(side==='RightUZ'?1050:550));
}
assert.equal(parts.length,22);
const up=new THREE.Vector3(0,1,0).transformDirection(parking.matrixWorld);
const left=new THREE.Vector3(-1,0,0).applyAxisAngle(new THREE.Vector3(0,1,0),THREE.MathUtils.degToRad(24));
assert.ok(up.dot(left)>.18&&up.dot(left)<.2,'Park leaning to rider left');
const {paving,pavingNode}=manifest.statistics.exteriorRefinement.motorcycle53;
for(const [i,p] of Object.values(metadata.parking.contacts).entries()){
  const ray=new THREE.Raycaster(new THREE.Vector3(p[0],.1,-p[1])
    .applyAxisAngle(new THREE.Vector3(0,1,0),THREE.MathUtils.degToRad(24))
    .add(new THREE.Vector3(6.65,paving,-7.73)),new THREE.Vector3(0,-1,0));
  const pavement=ray.intersectObjects([nodes.get(195),nodes.get(pavingNode)],false)[0];
  assert.ok(pavement&&Math.abs(low[i]-pavement.point.y)<.0001,'Contact on solid pavement, excluding the transparent shadow');
}
const {outside,curtain,ceilings,cutaway}=pack.refs;
const nav=createFlyNavigation(THREE,pack.world,[outside,curtain],outside);
batchStaticGeometry(THREE,pack.world,[curtain,...ceilings,...cutaway]);
const travel=(a,b)=>nav.canTravel(new THREE.Vector3(...a),new THREE.Vector3(...b));
// Walk up to the mullion, sidestep behind the tilted sash, then pass between bars.
const route=[[-.11,1.56,-1.27],[-.11,1.56,-2.21],[.135,1.56,-2.21],[.135,1.56,-5],[6.65,1.56,-5],[6.65,-8.6,-5],[6.65,-8.6,-6.45]];
for(const path of [route,[...route].reverse()]){
  for(let i=1;i<path.length;i++){
    const a=new THREE.Vector3(...path[i-1]),b=new THREE.Vector3(...path[i]);
    const count=Math.ceil(a.distanceTo(b)/.025);
    for(let n=0;n<count;n++)assert.ok(nav.canTravel(a.clone().lerp(b,n/count),a.clone().lerp(b,(n+1)/count)),'Fly to GSX and return through the handle-side gap');
  }
}
// Fixed glazing, tilted leaf, hairline frame joints, hinge and rails block
// both directions. A short sprint step must not tunnel through thin glass.
function blockedBothWays(a,b){
  assert.equal(travel(a,b),false,`Window leak from ${a} to ${b}`);
  assert.equal(travel(b,a),false,`Window leak from ${b} to ${a}`);
}
for(const [a,b] of [
  [[-.32,1.56,-2.28],[-.32,1.56,-2.33]],
  [[.4,.95,-2.28],[.4,.95,-2.33]],
  [[.14,1.56,-2.14],[.14,1.56,-2.19]],
  [[.65,1.56,-2.2],[.65,1.56,-2.25]],
  [[-.7,1.9,-1.98],[-.25,1.55,-2.64]],
  [[.19,1.38,-1.93],[.5,1.76,-2.67]],
  [[.2,1.56,-2.21],[.2,1.1,-2.21]],
  [[.2,1.56,-2.21],[.2,2.29,-2.21]],
  [[.65,1.56,-2.28],[.77,1.56,-2.28]],
  [[.135,1.49,-2.21],[.135,1.49,-2.6]],
])blockedBothWays(a,b);
for(let x=-.85;x<.78;x+=.025){
  for(const y of [.89,1.21,1.56,1.95,2.223,2.297]){
    blockedBothWays([x,y,-2.06],[x,y,-2.5]);
  }
}
for(const z of [-2.19,-2.21,-2.23]){
  assert.ok(travel([-.11,1.56,z],[.135,1.56,z]),'Do not seal the real gap');
}
for(const [a,b] of [
  [[-.32,.5,-1.3],[-.32,.5,-3]],[[.95,1.5,-1.4],[.95,1.5,-3]],
  [[0,1.56,-2],[0,1.56,-3]],[[6.6,-8,-4],[6.6,-10,-4]],
  [[6.65,-8.6,-6.45],[6.65,-8.6,-7.8]],[[6,-8.2,-4],[6,-8.2,-2]],
])assert.equal(travel(a,b),false,'Wall, sill, frame, ground and bike remain solid');
for(const file of ['gsx53-albedo.png','gsx53-metalness.png','gsx53-contact.png']){
  const texture=manifest.textures.find(t=>t.webPath.endsWith(file));
  assert.ok(texture);assert.equal(texture.flipY,true);
  if(!file.includes('contact')){
    assert.equal(texture.revision,metadata.revision.replace('gsx','moto'));
    const source=new URL('../rooms/yongwang-jiayuan/assets/motorcycle/textures/'+file,import.meta.url);
    assert.ok(fs.readFileSync(new URL(file,base)).equals(fs.readFileSync(source)));
  }
  assert.equal(texture.colorSpace,file.includes('metalness')?'':'srgb');
}
console.log(`PASS moto63: ${triangles} triangles, ${parts.length} material batches, ${vertices} indexed vertices; r74 optics, left lean and three solid contacts; courtyard round trip.`);
