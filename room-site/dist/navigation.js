import {bayWindow as bay} from './room-layout.js?v=blender18';

// The GSX and tree branches are static collision surfaces. Keep the render
// buffers intact and reject short runs of nearby triangles as a unit. This
// avoids raycasting the entire vehicle on every step beside the fairing.
function staticSweep(THREE,object){
  const {index,attributes:{position}}=object.geometry;
  if(!index||index.count<3000)return null;
  const inverse=object.matrixWorld.clone().invert(),blocks=[];
  const a=new THREE.Vector3(),b=new THREE.Vector3(),c=new THREE.Vector3(),hit=new THREE.Vector3();
  const localRay=new THREE.Ray(),travel=new THREE.Box3(),last=new THREE.Vector3();
  const read=(v,i)=>v.fromBufferAttribute(position,index.getX(i));
  const stride=3*64;
  for(let i=0;i<index.count;i+=stride){
    const box=new THREE.Box3();
    for(let j=i;j<Math.min(i+stride,index.count);j++)box.expandByPoint(read(a,j));
    blocks.push(box);
  }
  return (from,end)=>{
    localRay.origin.copy(from).applyMatrix4(inverse);
    last.copy(end).applyMatrix4(inverse);
    const limit=localRay.origin.distanceToSquared(last);
    localRay.direction.subVectors(last,localRay.origin).normalize();
    travel.makeEmpty().expandByPoint(localRay.origin).expandByPoint(last);
    for(let k=0;k<blocks.length;k++){
      if(!travel.intersectsBox(blocks[k]))continue;
      for(let j=k*stride;j<Math.min((k+1)*stride,index.count);j+=3){
        if(localRay.intersectTriangle(read(a,j),read(b,j+1),read(c,j+2),false,hit)&&
           hit.distanceToSquared(localRay.origin)<=limit)return true;
      }
    }
    return false;
  };
}
// The only passage is around the free (left) edge of the inward-opening
// upper sash. Work in the sash's own axes so its tilt and the gap survive.
// Build invisible collision bounds once, before static mesh batching.
function bayGlazing(THREE,world,clearance){
  const frame=world.getObjectByName('bay-fixed-white-window-frame');
  const sash=world.getObjectByName('inward-opening-window-sash');
  const pane=sash?.children.find(o=>o.isMesh&&o.material.transparent);
  const lower=frame?.getObjectByName('bay-lower-right-fixed-glass');
  const left=frame?.getObjectByName('bay-left-fixed-glass');
  if(!pane||!lower||!left)return null;

  const fixed=[left,lower].map(o=>new THREE.Box3().setFromObject(o,true).expandByScalar(clearance));
  const frameZ=fixed[0].min.z;
  const toLocal=sash.matrixWorld.clone().invert();
  pane.geometry.computeBoundingBox();
  const glass=pane.geometry.boundingBox.clone().applyMatrix4(pane.matrix);
  // Overlap the glazing bead slightly. The rendered sash leaves a 2.5 mm
  // gap at the glass edge, which must not become a second flight route.
  glass.expandByScalar(.003);
  const leaf=new THREE.Box3().setFromObject(sash,true);
  const back=new THREE.Vector3(leaf.min.x,0,frameZ).applyMatrix4(toLocal).z;
  const {min,max}=glass;
  const freeEdge=Math.min(...sash.children.filter(o=>o.isMesh).map(o=>{
    o.geometry.computeBoundingBox();
    return o.geometry.boundingBox.clone().applyMatrix4(o.matrix).min.x;
  }));
  // Bridge the head, bottom rail and hinge to the fixed frame. Leave the
  // handle side open between the sash and the mullion.
  const barriers=[glass,
    new THREE.Box3(new THREE.Vector3(freeEdge,max.y,back),max.clone()),
    new THREE.Box3(new THREE.Vector3(freeEdge,min.y,back),new THREE.Vector3(max.x,min.y,max.z)),
    new THREE.Box3(new THREE.Vector3(max.x,min.y,back),max.clone())];
  const area=new THREE.Box3(new THREE.Vector3(bay.left,bay.bottom,bay.backZ),
                            new THREE.Vector3(bay.right,bay.top,leaf.max.z)).expandByScalar(clearance);
  const localRay=new THREE.Ray(),last=new THREE.Vector3(),hit=new THREE.Vector3();
  function intersects(box,ray,limit){
    return box.containsPoint(ray.origin)||(ray.intersectBox(box,hit)!==null&&hit.distanceToSquared(ray.origin)<=limit);
  }
  return (segment,ray,end)=>{
    if(!segment.intersectsBox(area))return false;
    // Close even the hairline joints between the fixed frame and the reveal.
    if(ray.direction.z!==0&&(ray.origin.z-frameZ)*(end.z-frameZ)<=0){
      ray.at((frameZ-ray.origin.z)/ray.direction.z,hit).applyMatrix4(toLocal);
      if(hit.x<=freeEdge||hit.x>=max.x||hit.y<=min.y||hit.y>=max.y)return true;
    }
    const d2=ray.origin.distanceToSquared(end);
    for(const box of fixed)if(intersects(box,ray,d2))return true;
    localRay.origin.copy(ray.origin).applyMatrix4(toLocal);
    last.copy(end).applyMatrix4(toLocal);
    localRay.direction.subVectors(last,localRay.origin).normalize();
    const localD2=last.distanceToSquared(localRay.origin);
    for(const box of barriers)if(intersects(box,localRay,localD2))return true;
    return false;
  };
}

// A 2 mm point, swept against actual indoor surfaces. Furniture is never a full-height column.
export function createFlyNavigation(THREE,world,excluded=[],courtyard=null){
  const clearance=.002, meshes=[],dynamic=[],ray=new THREE.Raycaster(),dir=new THREE.Vector3(),end=new THREE.Vector3();
  const expanded=new THREE.Box3(),segment=new THREE.Box3(),hit=new THREE.Vector3();
  world.updateMatrixWorld(true);
  function collect(o,moving=false){
    if(!o.visible||excluded.includes(o)||o.userData.noCollision)return;
    moving=moving||!!o.userData.collisionDynamic;
    if(o.isMesh&&!o.isInstancedMesh&&!o.material.transparent&&!o.material.isShaderMaterial){
      o.geometry.computeBoundingBox();const bounds=o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld);
      if(bounds.max.y>=0&&bounds.min.y<2.7&&bounds.max.z>=bay.backZ&&bounds.min.z<3.19){const item={object:o,bounds};meshes.push(item);if(moving)dynamic.push(item);}
    }
    o.children.forEach(child=>collect(child,moving));
  }collect(world);
  const blocksWindow=courtyard&&bayGlazing(THREE,world,clearance);
  if(!blocksWindow)courtyard=null; // Missing window data must not open the whole facade.
  // Only the furnished side of the courtyard is accessible. Keep the room's
  // thin sweep and the opaque sash, sill, mullions and bars in both directions.
  const yard=new THREE.Box3(new THREE.Vector3(-3.5,-9.27,-9.76),new THREE.Vector3(10,2.64,bay.backZ-clearance));
  const exterior=[];
  if(courtyard) courtyard.traverseVisible(o=>{
    if(!o.isMesh||o.isInstancedMesh||o.userData.noCollision||o.userData.breezeKind||
       o.material.transparent||o.material.isShaderMaterial||!o.material.visible)return;
    const g=o.geometry;
    if(!g.boundingBox)g.computeBoundingBox();
    const bounds=g.boundingBox.clone().applyMatrix4(o.matrixWorld);
    if(yard.intersectsBox(bounds))exterior.push({object:o,bounds,sweep:staticSweep(THREE,o)});
  });
  // A segment can cross the facade only through the reveal, even on a
  // long input step. Glazing and the sash are checked at their actual depth.
  const crossing=new THREE.Vector3();
  function inReveal(p){
    return p.x>bay.left+clearance&&p.x<bay.right-clearance&&
           p.y>bay.bottom+.043+clearance&&p.y<bay.top-clearance;
  }
  function updateDynamic(){for(const {object,bounds}of dynamic){object.updateWorldMatrix(true,false);bounds.copy(object.geometry.boundingBox).applyMatrix4(object.matrixWorld);}}
  function canTravel(from,to){
    const out=!!courtyard&&to.z<=yard.max.z,wasOut=!!courtyard&&from.z<=yard.max.z;
    if(out){
      if(!yard.containsPoint(to))return false;
    }else{
      if(to.x<=-1.4+clearance||to.x>=1.4-clearance||to.z>=3.18-clearance||to.y<.017||to.y>2.64)return false;
      if(to.z<=bay.roomZ+clearance&&(!inReveal(to)||(!courtyard&&to.z<=bay.frameZ+.066)))return false;
    }
    if(out!==wasOut&&!inReveal(crossing.lerpVectors(from,to,(yard.max.z-from.z)/(to.z-from.z))))return false;
    dir.subVectors(to,from);const distance=dir.length();if(distance<1e-8)return true;
    dir.divideScalar(distance);end.copy(to).addScaledVector(dir,clearance);segment.setFromPoints([from,end]);segment.expandByScalar(clearance);
    ray.set(from,dir);ray.near=0;ray.far=distance+clearance;
    if(blocksWindow&&blocksWindow(segment,ray.ray,end))return false;
    if((!out||!wasOut)&&blocked(meshes))return false;
    return !(out||wasOut)||!blocked(exterior);
  }
  function blocked(list){
    for(const {object,bounds,sweep}of list){
      if(!segment.intersectsBox(bounds))continue;
      expanded.copy(bounds).expandByScalar(clearance);if(!ray.ray.intersectBox(expanded,hit))continue;
      if(sweep?sweep(ray.ray.origin,end):ray.intersectObject(object,false).length)return true;
    }return false;
  }
  return {canTravel,updateDynamic,clearance,surfaces:meshes.length,dynamicSurfaces:dynamic.length};
}

// Combine static siblings by material. Moving/interactive objects and cutaway surfaces retain identity.
export function batchStaticGeometry(THREE,root,excluded=[]){
  let removed=0;
  function visit(parent){
    if(!parent.visible||excluded.includes(parent)||parent.userData.interactive||parent.userData.dynamic)return;
    [...parent.children].filter(o=>!o.isMesh).forEach(visit);
    const sets=new Map();
    for(const o of parent.children){
      if(!o.visible||!o.isMesh||o.isInstancedMesh||o.name||excluded.includes(o)||o.userData.interactive||o.userData.dynamic||Array.isArray(o.material)||o.material.isShaderMaterial||!o.geometry.attributes.normal)continue;
      const key=`${o.material.uuid}/${o.castShadow}/${o.receiveShadow}`;if(!sets.has(key))sets.set(key,[]);sets.get(key).push(o);
    }
    for(const list of sets.values()){
      if(list.length<3)continue;
      const positions=[],normals=[],uvs=[],uv1s=[],colors=[],indices=[];let offset=0;
      const useColor=list[0].material.vertexColors,useLightMap=!!list[0].material.lightMap;
      for(const o of list){
        o.updateMatrix();const g=o.geometry.clone().applyMatrix4(o.matrix),p=g.attributes.position,n=g.attributes.normal,u=g.attributes.uv,l=g.attributes.uv1,c=g.attributes.color;
        for(let i=0;i<p.count;i++){positions.push(p.getX(i),p.getY(i),p.getZ(i));normals.push(n.getX(i),n.getY(i),n.getZ(i));uvs.push(u?u.getX(i):0,u?u.getY(i):0);if(useLightMap)uv1s.push(l?l.getX(i):0,l?l.getY(i):0);if(useColor)colors.push(c?c.getX(i):1,c?c.getY(i):1,c?c.getZ(i):1);}
        const index=g.index,count=index?index.count:p.count,flip=o.matrix.determinant()<0;
        for(let i=0;i<count;i+=3){const a=index?index.getX(i):i,b=index?index.getX(i+1):i+1,c=index?index.getX(i+2):i+2;indices.push(offset+a,offset+(flip?c:b),offset+(flip?b:c));}
        offset+=p.count;g.dispose();parent.remove(o);
      }
      const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(normals,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uvs,2));if(useLightMap)g.setAttribute('uv1',new THREE.Float32BufferAttribute(uv1s,2));if(useColor)g.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));g.setIndex(indices);g.computeBoundingSphere();
      const mesh=new THREE.Mesh(g,list[0].material);mesh.name='static-material-batch';mesh.castShadow=list[0].castShadow;mesh.receiveShadow=list[0].receiveShadow;
      if(list.every(o=>o.geometry.userData.authoring==='Blender')){g.userData.authoring='Blender';mesh.userData.authoring='Blender';}
      parent.add(mesh);removed+=list.length-1;
    }
  }visit(root);return removed;
}
