import {createCourtyardBreeze} from './courtyard43-breeze.js?v=join43';
import {movementKey,releaseMovementKey,touchMovementKeys,walkSpeedMultiplier,verticalMovement,bindWalkWheel} from './room-input.js?v=sprint2';
import {Reflector} from './vendor/Reflector.js';
import {installDoorMirror} from './wardrobe.js?v=wheel30';
import {COURTYARD_LOOK} from './courtyard43-look.js?v=north44';
// Independent completed-room viewer. Blender owns persistent shapes/materials;
// this module owns input, sound, live lighting and reversible state animation.
import * as THREE from 'three';
import {createCourtyardReview} from './courtyard43-review.js?v=quality19';
import {OrbitControls} from './vendor/OrbitControls.js';
import {createRenderProbe} from './render-probe.js?v=finish07';
import {createCourtyardSnow,courtyardSnowShouldRun} from './courtyard43-snow.js?v=photo17';
import {createCourtyardDust,courtyardDustShouldRun} from './courtyard43-dust.js?v=dust19';
import {parseBlenderRoom} from './blender-room.js?v=cotton59';
import {loadRoomBinary} from './room-binary.js?v=pages1';
import {startRoomLoading,reportRoomLoading,finishRoomLoading,failRoomLoading} from './room-loading.js?v=viewer26';
import {createCourtyardAudio} from './courtyard43-audio.js?v=courtyard43-interior21';
import {batchCourtyardGeometry,createCourtyardNavigation,createCourtyardLighting,createCourtyardFinish,easedAmount,oppositeEndpoint,courtyardLockView,courtyardOverviewView} from './courtyard43-effects.js?v=north44';

import {createRoomSession} from './room-session.js?v=session39';
const session=createRoomSession();
const $=id=>document.getElementById(id),canvas=$('world');
let toastTimer,entered=false,disposed=false,frame=0,renderer=null;
function toast(message){$('toast').textContent=message;$('toast').classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').classList.remove('show'),2600);}
const audio=createCourtyardAudio({onChange(muted){$('soundBtn').setAttribute('aria-pressed',String(!muted));$('soundBtn').setAttribute('aria-label',muted?'开启声音':'静音');$('soundBtn').title=muted?'开启声音':'静音';}});
$('soundBtn').onclick=async()=>{if(!await audio.setMuted(!audio.muted))toast('声音暂时无法开启，请再点一次重试');};
startRoomLoading();

try{
  const response=await fetch('./assets/rooms/Courtyard43/interior/scene.json?v=courtyard43-interior45');
  if(!response.ok)throw Error(`房间清单读取失败 (${response.status})`);
  const manifest=await response.json();
  if(manifest.roomId!=='Courtyard43'||manifest.stage!=='interior'||!manifest.structureApproved)throw Error('房间资料版本不匹配');
  let geometryProgress=0,textureDone=0;
  const updateProgress=()=>reportRoomLoading(6+58*geometryProgress+23*textureDone/Math.max(1,manifest.textures.length),geometryProgress<1?'正在载入房间':'正在准备材质');
  const textureLoader=new THREE.TextureLoader();
  const [buffer,textures]=await Promise.all([
    loadRoomBinary(manifest,p=>{geometryProgress=p;updateProgress();}),
    Promise.all(manifest.textures.map(async desc=>{const t=await textureLoader.loadAsync(desc.webPath);for(const key of ['wrapS','wrapT','magFilter','minFilter','anisotropy','flipY','colorSpace','channel','rotation','premultiplyAlpha','generateMipmaps','mapping'])if(desc[key]!==undefined)t[key]=desc[key];for(const key of ['repeat','offset','center'])if(desc[key])t[key].fromArray(desc[key]);t.needsUpdate=true;textureDone++;updateProgress();return t;}))
  ]);
  const {world,refs,materials,statistics}=parseBlenderRoom(THREE,manifest,buffer,textures),review=manifest.review;
  const scene=new THREE.Scene();scene.background=new THREE.Color('#d7e0e3');scene.add(world);
  renderer=new THREE.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'});
  renderer.setPixelRatio(Math.min(devicePixelRatio,matchMedia('(pointer: coarse)').matches?1.2:1.4));
  renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=COURTYARD_LOOK.exposure;
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.shadowMap.autoUpdate=false;renderer.shadowMap.needsUpdate=true;renderer.info.autoReset=false;
  const camera=new THREE.PerspectiveCamera(64,1,.003,60);camera.rotation.order='YXZ';
  const orbit=new OrbitControls(camera,canvas);orbit.enabled=false;orbit.enableDamping=true;orbit.dampingFactor=.10;orbit.minDistance=2.5;orbit.maxDistance=13;orbit.maxPolarAngle=Math.PI*.48;
  const axes={x:new THREE.Vector3(1,0,0),y:new THREE.Vector3(0,1,0),z:new THREE.Vector3(0,0,1)};
  world.userData.geometryRevision??=0;
  const mirrorSource=world.getObjectByName('C43_WardrobeFarMirror_Reflection');
  // The 3 mm navigation near plane makes a positive oblique clip bias admit
  // the mirror's own glass backing at some angles. Clip at the real surface.
  const wardrobeMirror=installDoorMirror({THREE,world,renderer,source:mirrorSource,Reflector,clipBias:0,enabled:()=>mode==='walk'&&(byId.get('wardrobeFar')?.amount??0)>.015});
  const interactions=(manifest.interactions||[]).map(desc=>{
    const node=world.getObjectByName(manifest.nodes[desc.node].name);if(!node)throw Error(`缺少可操作物件 ${desc.id}`);
    node.userData.interactive=true;const amount=desc.defaultOpen?1:0,axis=axes[desc.axis]||axes.y,angle=['hinge','laptop'].includes(desc.kind)?desc.openAngle:desc.kind==='lock'?Math.PI/2:(desc.angle??.10);
    const base=node.quaternion.clone();if(desc.kind==='hinge'&&amount)base.multiply(new THREE.Quaternion().setFromAxisAngle(axis,-angle));
    const record={...desc,node,amount,target:amount,base,axis,angle,serial:0,blocked:false,moving:false,position:new THREE.Vector3(),meshes:[]};
    node.traverse(o=>{if(o.isMesh){record.meshes.push(o);o.userData.interactive=true;}});return record;
  });
  const byId=new Map(interactions.map(x=>[x.id,x])),byObject=new Map(interactions.map(x=>[x.node,x]));
  const laptop=byId.get('laptop');
  if(laptop){const root=laptop.node.parent;byObject.set(root,laptop);root.traverse(o=>{if(o.isMesh)o.userData.interactive=true;});}
  const curtains=interactions.filter(x=>x.kind==='curtain');
  const curtainAmounts=()=>({left:byId.get('curtain-left')?.amount??0,right:byId.get('curtain-right')?.amount??0});
  const curtainAmount=()=>curtains.reduce((sum,item)=>sum+item.amount,0)/Math.max(1,curtains.length);
  const hinges=interactions.filter(x=>x.kind==='hinge');
  for(const o of refs.lightFixture||[])o.traverse(n=>{if(!n.name.includes('Diffuser'))return;for(const m of n.isMesh?(Array.isArray(n.material)?n.material:[n.material]):[])m.userData.lightFixture=true;});
  for(const o of refs.glass||[])o.castShadow=false;
  const landmarks=new Map();world.updateMatrixWorld(true);for(const item of curtains)new THREE.Box3().setFromObject(item.node).getCenter(item.position);world.traverse(o=>{if(o.isMesh)landmarks.set(o.name,new THREE.Box3().setFromObject(o));});
  const windRoots=[];world.traverse(o=>{if(o.userData.breezeCloth||o.userData.breezeHanger)windRoots.push(o);});
  const batching=batchCourtyardGeometry(THREE,world,[...interactions.map(x=>x.node),...windRoots]);
  const navigation=createCourtyardNavigation(THREE,world,review,hinges.map(x=>x.node));
  const lighting=createCourtyardLighting(THREE,scene,renderer,materials),finish=createCourtyardFinish(THREE,renderer,scene,camera);
  const breeze=createCourtyardBreeze({THREE,world,camera});
  const pickMeshes=[];world.traverse(o=>{if(o.isMesh)pickMeshes.push(o);});
  const pickRay=new THREE.Raycaster(),pointer=new THREE.Vector2(),tmp=new THREE.Vector3(),bounds=new THREE.Box3();
  const keys=new Set();let mode='walk',yaw=0,pitch=0,drag=null,locked=false,immersive=false,dirty=true,last=performance.now(),lightOn=false,lockOn=false;
  const renderProbe=createRenderProbe();
  const reviewLook=createCourtyardReview(THREE,world,finish,invalidate);
  const extraViews={
    balconyLeft:{position:[-.63,1.48,-.34],target:[-1.79,1.08,-.68]},
    balconyRight:{position:[1.05,1.48,-.34],target:[2.04,1.02,-.67]},
    dryingRack:{position:[.1,1.55,1.10],target:[.1,2.05,-.76]},
    dryingRackSide:{position:[-.30,1.58,-.25],target:[-.77,1.97,-.76]},
    bedheadCeiling:{position:[-.50,1.69,1.92],target:[-1.87,2.62,1.40]},
    mirror:{position:[1.45,1.25,1.5],target:[1.39,1.025,.35]},
    corridor:{position:[1.58,1.48,2.65],target:[.15,.75,4.12]},
    wardrobe:{position:[.76,1.28,.86],target:[1.70,1.06,.8]},
    radiator:{position:[.49,1.13,1.18],target:[.84,.82,.14]},
    curtain:{position:[-.08,1.47,1.12],target:[.28,1.35,.07]},
    tabletop:{position:[-.76,1.14,1.13],target:[-1.25,.76,.30]},
    electronics:{position:[-1.045,1.005,.56],target:[-1.045,.80,.29]},
    electronicsSide:{position:[-.66,1.04,.52],target:[-1.045,.80,.28]},
    bedding:{position:[.69,1.03,1.98],target:[-1.15,.63,2.04]},
    accessories:{position:[.77,1.40,.88],target:[.87,1.13,.21]},
    hats:{position:[-1.22,1.61,.74],target:[-1.46,1.52,.13]},
    chair:{position:[-.78,.92,1.35],target:[-1.35,.47,.80]},
    chairFront:{position:[-1.12,1.17,.31],target:[-1.35,.69,.96]},
    power:{position:[-1.49,1.02,1.15],target:[-1.94,.74,.69]},
    curtainClose:{position:[-.26,1.82,.52],target:[-.50,1.74,.075]},
    bottle:{position:[.62,1.38,.66],target:[.56,1.17,.215]},
    bottleFront:{position:[.56,1.23,.60],target:[.56,1.17,.215]},
    bottleSide:{position:[.945,1.23,.215],target:[.56,1.17,.215]},
    bottleBack:{position:[.56,1.145,.135],target:[.56,1.13,.215]},
    bottleReverse:{position:[.175,1.23,.215],target:[.56,1.17,.215]},
    bag:{position:[1.79,1.50,2.12],target:[1.955,1.37,1.45]},
    floor:{position:[.94,.72,2.30],target:[.5,0,1.20]},
    window:{position:[-.22,1.58,-.37],target:[.28,1.45,-1.12]},
    switch:{position:[2.04,1.48,1.78],target:[(review.room.centerX??0)+review.room.width/2-.019,1.26,2.40]},
    lock:{position:[1.48,1.15,1.71],target:[1.90,1.00,2.07]},
    winterFront:{position:[.1,1.58,-.72],target:[0,1,-14]},
    winterLeft:{position:[.1,1.58,-.72],target:[-8,1,-14]},
    winterRight:{position:[.1,1.58,-.72],target:[8,1,-14]},
    winterDown:{position:[.1,1.58,-.72],target:[0,-1.6,-4.5]}
  };
  const viewNames=[...Object.keys(review.viewpoints),...Object.keys(extraViews)];
  function invalidate(shadows=false){dirty=true;if(shadows)renderer.shadowMap.needsUpdate=true;if(!frame&&session.active&&!document.hidden&&!disposed)frame=requestAnimationFrame(tick);}
  function clearInput(){keys.clear();drag=null;canvas.style.cursor='grab';document.querySelectorAll('.held').forEach(b=>b.classList.remove('held'));}
  function isVisible(o){for(let n=o;n;n=n.parent)if(!n.visible)return false;return true;}
  function owner(o){for(let n=o;n;n=n.parent){const item=byObject.get(n);if(item)return item;}return null;}
  function pick(clientX,clientY){if(mode!=='walk')return null;const rect=canvas.getBoundingClientRect();pointer.set(locked?0:(clientX-rect.left)/rect.width*2-1,locked?0:1-(clientY-rect.top)/rect.height*2);pickRay.setFromCamera(pointer,camera);pickRay.far=4;world.updateMatrixWorld(true);const hits=pickRay.intersectObjects(pickMeshes.filter(isVisible),false);for(const hit of hits){const mats=Array.isArray(hit.object.material)?hit.object.material:[hit.object.material];if(mats.every(m=>m.transparent&&m.opacity<.25))continue;return owner(hit.object);}return null;}
  function move(dx,dy,dz){let changed=false;for(const [axis,delta]of [['x',dx],['y',dy],['z',dz]]){if(!delta)continue;tmp.copy(camera.position);tmp[axis]+=delta;if(navigation.canTravel(camera.position,tmp)){camera.position.copy(tmp);changed=true;}}return changed;}
  bindWalkWheel({canvas,enabled:()=>mode==='walk'&&entered&&session.active&&!document.hidden&&!disposed&&!document.querySelector('dialog[open]'),move:delta=>{if(move(0,delta,0))invalidate();}});
  const snow=createCourtyardSnow(THREE,scene);
  const dustAnchor=curtains.reduce((sum,item)=>sum.add(item.position),new THREE.Vector3()).multiplyScalar(1/Math.max(1,curtains.length));
  const dust=createCourtyardDust(THREE,scene,dustAnchor);
  const reducedMotion=matchMedia('(prefers-reduced-motion: reduce)');let snowNextAt=0;
  function go(view){renderProbe.update(performance.now(),false);let v=review.viewpoints[view]||extraViews[view];if(!v)throw Error('Unknown viewpoint');if(view==='overview')v=courtyardOverviewView(v);if(view==='lock'){
      // The lock belongs to the moving door. Observe its current room-facing
      // side; rotating the thumbturn itself must not rotate the camera offset.
      v=courtyardLockView(THREE,byId.get('entry-door').node,byId.get('entry-lock').node,review);
    }mode=view==='overview'?'overview':'walk';clearInput();camera.near=mode==='overview'?.04:.003;camera.updateProjectionMatrix();for(const o of [...(refs.cutaway||[]),...(refs.ceilings||[])])o.visible=mode!=='overview';camera.position.fromArray(v.position);camera.lookAt(new THREE.Vector3(...v.target));yaw=camera.rotation.y;pitch=camera.rotation.x;orbit.enabled=mode==='overview';orbit.target.fromArray(v.target);if(orbit.enabled)orbit.update();$('walkBtn').classList.toggle('active',mode==='walk');$('overviewBtn').classList.toggle('active',mode==='overview');$('walkBtn').setAttribute('aria-pressed',String(mode==='walk'));$('overviewBtn').setAttribute('aria-pressed',String(mode==='overview'));$('app').classList.toggle('overview',mode==='overview');if(document.pointerLockElement)document.exitPointerLock();invalidate(true);}
  function apply(item){if(item.kind==='curtain'){for(const mesh of item.meshes)if(mesh.morphTargetInfluences)mesh.morphTargetInfluences[0]=item.amount;}else item.node.quaternion.copy(item.base).multiply(new THREE.Quaternion().setFromAxisAngle(item.axis,item.angle*item.amount));}
  function blocksViewer(item){if(mode!=='walk')return false;item.node.updateWorldMatrix(true,true);return item.meshes.some(mesh=>{if(mesh.userData.noCollision)return false;bounds.copy(mesh.geometry.boundingBox||mesh.geometry.computeBoundingBox()).applyMatrix4(mesh.matrixWorld).expandByScalar(.018);return bounds.containsPoint(camera.position);});}
  function activate(item,value){if(!item)return false;if(item.id==='entry-door'&&lockOn&&item.target<.5){toast('门已反锁');return false;}audio.setListener(camera.position,yaw);item.blocked=false;item.serial++;const target=value===undefined?oppositeEndpoint(item.target,item.amount):Number(!!value);item.target=target;
    if(item.kind==='switch'){lightOn=!!target;audio.interaction('switch',item.node.getWorldPosition(tmp).toArray());}
    else if(item.kind==='lock'){if(target&&byId.get('entry-door')?.amount>.04){item.target=0;toast('先关上房门再反锁');return false;}lockOn=!!target;audio.interaction('lock',item.node.getWorldPosition(tmp).toArray());}
    invalidate(true);return true;
  }
  function interact(id,value){
    // Kept for old review tools; actual mesh picking always owns one panel.
    if(id==='curtain'){const target=value===undefined?Number(!curtains.every(item=>item.target===1)):Number(!!value);for(const item of curtains)activate(item,target);return state();}
    const item=byId.get(id);if(!item)throw Error('Unknown object');activate(item,value);return state();
  }
  function updateInteractions(dt){let active=false,changed=false;for(const item of interactions){item.moving=false;item.speed=0;if(item.amount===item.target)continue;active=true;const old=item.amount;item.amount=easedAmount(old,item.target,dt,['hinge','laptop'].includes(item.kind)?3.1:item.kind==='curtain'?2.7:9);apply(item);if(item.kind==='hinge'&&blocksViewer(item)){item.amount=old;item.target=old;item.blocked=true;apply(item);toast('请稍微离开门边');}else{item.moving=Math.abs(item.amount-old)>1e-7;changed=changed||item.moving;}if(item.kind==='curtain')item.speed=Math.abs(item.amount-old)/Math.max(.001,dt);}
    if(changed){world.userData.geometryRevision++;navigation.updateDynamic();lighting.update(curtainAmount(),lightOn,curtainAmounts());dirty=true;}
    audio.update(dt,{curtains:curtains.map(item=>({id:item.id,speed:item.speed,position:item.position.toArray()})),doors:hinges.map(item=>({...item,position:item.node.getWorldPosition(item.position).toArray()})),position:camera.position,yaw});return active;
  }
  function resize(){const width=$('app').clientWidth,height=$('app').clientHeight;if(!width||!height)return;camera.aspect=width/height;camera.updateProjectionMatrix();renderer.setSize(width,height,false);finish.resize();$('app').classList.toggle('touch-device',matchMedia('(pointer: coarse)').matches||innerWidth<=900);invalidate(true);}
  function toggleImmersive(){immersive=!immersive;$('app').classList.toggle('immersive',immersive);$('immersiveBtn').textContent=immersive?'退出沉浸':'沉浸看房';$('immersiveBtn').setAttribute('aria-pressed',String(immersive));invalidate();}
  function tick(now){frame=0;if(disposed||!session.active||document.hidden){snow.setEnabled(false);dust.setEnabled(false);return;}const dt=Math.min(Math.max((now-last)/1000,.001),.05);last=now;let keep=false;
    if(mode==='walk'){
      const forward=Number(keys.has('KeyW'))-Number(keys.has('KeyS'));
      const side=Number(keys.has('KeyD')||keys.has('ArrowRight'))-Number(keys.has('KeyA')||keys.has('ArrowLeft'));
      const vertical=verticalMovement(keys);
      if(forward||side||vertical){
        const step=dt*walkSpeedMultiplier(keys)/(Math.hypot(forward,side)||1);
        const dx=(-Math.sin(yaw)*forward+Math.cos(yaw)*side)*step;
        const dz=(-Math.cos(yaw)*forward-Math.sin(yaw)*side)*step;
        dirty=move(dx,vertical*dt*.8,dz)||dirty;
        keep=true;
      }
      camera.rotation.set(pitch,yaw,0,'YXZ');
    }
    else if(orbit.update()){dirty=true;keep=true;}
    keep=updateInteractions(dt)||keep;if(renderProbe.update(now,mode==='walk')){dirty=true;keep=true;}
    const breezeChanged=breeze.update(dt,{active:entered&&mode==='walk'&&!document.hidden,openness:curtainAmount()});if(breezeChanged)dirty=true;keep=breeze.active||keep;
    camera.getWorldDirection(tmp);const shouldSnow=courtyardSnowShouldRun({active:entered&&!document.hidden,overview:mode==='overview',reducedMotion:reducedMotion.matches,cameraPosition:camera.position,forward:tmp,curtainAmounts:curtainAmounts()});
    if(shouldSnow!==snow.active){snow.setEnabled(shouldSnow);dirty=true;}
    if(shouldSnow){snow.update(dt,renderer.getPixelRatio());if(now>=snowNextAt){snowNextAt=now+42;dirty=true;}keep=true;}
    const shouldDust=courtyardDustShouldRun({active:entered&&!document.hidden,overview:mode==='overview',reducedMotion:reducedMotion.matches,cameraPosition:camera.position,forward:tmp});
    if(shouldDust!==dust.active){dust.setEnabled(shouldDust);dirty=true;}
    if(shouldDust){dust.update(dt,renderer.getPixelRatio(),curtainAmount(),canvas.height,curtainAmounts(),lightOn);if(now>=snowNextAt){snowNextAt=now+42;dirty=true;}keep=true;}
    if(dirty){finish.render();dirty=false;}if(keep&&!frame)frame=requestAnimationFrame(tick);
  }
  orbit.addEventListener('change',()=>invalidate());
  canvas.addEventListener('pointerdown',e=>{if(mode!=='walk'||e.button!==0)return;canvas.focus({preventScroll:true});drag={x:e.clientX,y:e.clientY,startX:e.clientX,startY:e.clientY,id:e.pointerId,moved:false};canvas.setPointerCapture(e.pointerId);canvas.style.cursor='grabbing';last=performance.now();});
  canvas.addEventListener('pointermove',e=>{if(mode!=='walk')return;if(locked){yaw-=e.movementX*.002;pitch-=e.movementY*.002;if(drag&&(Math.abs(e.movementX)+Math.abs(e.movementY)>2))drag.moved=true;dirty=true;invalidate();}else if(drag?.id===e.pointerId){const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.hypot(e.clientX-drag.startX,e.clientY-drag.startY)>5)drag.moved=true;if(drag.moved){yaw-=dx*.004;pitch-=dy*.003;invalidate();}drag.x=e.clientX;drag.y=e.clientY;}else canvas.style.cursor=pick(e.clientX,e.clientY)?'pointer':'grab';pitch=THREE.MathUtils.clamp(pitch,-1.5,1.5);});
  canvas.addEventListener('pointerup',e=>{const action=drag&&drag.id===e.pointerId&&!drag.moved;drag=null;if(action)activate(pick(e.clientX,e.clientY));canvas.style.cursor='grab';if(canvas.hasPointerCapture(e.pointerId))canvas.releasePointerCapture(e.pointerId);});
  for(const type of ['pointercancel','lostpointercapture'])canvas.addEventListener(type,()=>{drag=null;canvas.style.cursor='grab';});
  canvas.addEventListener('dblclick',()=>{if(mode==='walk')canvas.requestPointerLock?.()?.catch(()=>{});});
  document.addEventListener('pointerlockchange',()=>{locked=document.pointerLockElement===canvas;$('crosshair').hidden=!locked;drag=null;});
  window.addEventListener('keydown',e=>{if(document.querySelector('dialog[open]'))return;if(e.code==='KeyH'&&!e.repeat)toggleImmersive();if((e.code==='Enter'||e.code==='Space')&&document.activeElement===canvas&&!e.repeat){e.preventDefault();const rect=canvas.getBoundingClientRect();activate(pick(rect.left+rect.width/2,rect.top+rect.height/2));}const code=movementKey(e);if(code){e.preventDefault();keys.add(code);last=performance.now();invalidate();}});
  window.addEventListener('keyup',e=>keys.delete(releaseMovementKey(e)));window.addEventListener('blur',clearInput);
  for(const b of document.querySelectorAll('[data-move]')){const code=touchMovementKeys[b.dataset.move];b.addEventListener('pointerdown',e=>{e.preventDefault();b.setPointerCapture(e.pointerId);keys.add(code);b.classList.add('held');last=performance.now();invalidate();});for(const type of ['pointerup','pointercancel','lostpointercapture'])b.addEventListener(type,()=>{keys.delete(code);b.classList.remove('held');});}
  $('walkBtn').onclick=()=>go('entry');$('overviewBtn').onclick=()=>go('overview');$('resetBtn').onclick=()=>{go(mode==='overview'?'overview':'entry');canvas.focus({preventScroll:true});};$('immersiveBtn').onclick=toggleImmersive;
  $('fullscreenBtn').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen();}catch{toast('当前浏览器暂不支持全屏');}};
  document.addEventListener('fullscreenchange',()=>{$('fullscreenBtn').setAttribute('aria-label',document.fullscreenElement?'退出全屏':'全屏');resize();});
  $('archiveHomeBtn').onclick=async e=>{if(session.embedded)return;e.preventDefault();const href=e.currentTarget.href;entered=false;audio.setActive(false);clearInput();if(document.pointerLockElement)document.exitPointerLock();if(document.fullscreenElement)try{await document.exitFullscreen();}catch{}location.assign(href);};
  $('helpBtn').onclick=()=>{clearInput();if(document.pointerLockElement)document.exitPointerLock();$('helpDialog').showModal();};for(const b of document.querySelectorAll('#helpDialog .close,#helpDialog .close-action'))b.onclick=()=>$('helpDialog').close();
  for(const type of ['selectstart','dragstart','contextmenu'])$('app').addEventListener(type,e=>e.preventDefault());
  window.addEventListener('resize',resize);window.visualViewport?.addEventListener('resize',resize);
  document.addEventListener('visibilitychange',()=>{clearInput();last=performance.now();audio.setActive(entered&&!document.hidden);if(document.hidden){snow.setEnabled(false);dust.setEnabled(false);breeze.update(0,{active:false});renderProbe.update(performance.now(),false);cancelAnimationFrame(frame);frame=0;}else invalidate();});
  reducedMotion.addEventListener?.('change',()=>invalidate());
  const state=()=>({room:'Courtyard43',name:'43号院',active:entered,revision:manifest.revision,stage:'interior',look:COURTYARD_LOOK.version,structureApproved:true,reviewLook:reviewLook.mode,mode,position:camera.position.toArray(),yaw,pitch,immersive,fullscreen:!!document.fullscreenElement,lightOn,lockOn,curtainOpen:curtains.every(item=>item.target===1),curtainAmount:curtainAmount(),curtainAmounts:curtainAmounts(),curtains:Object.fromEntries(curtains.map(item=>[item.id.replace('curtain-',''),{amount:item.amount,target:item.target}])),breeze:breeze.state,snow:{active:snow.active,count:snow.count},dust:{active:dust.active,count:dust.count,elapsed:dust.elapsed},sound:audio.state,interactions:interactions.map(({id,kind,amount,target,blocked,openAngle,defaultOpen,node,angle})=>({id,kind,amount,target,blocked,openAngle,defaultOpen:!!defaultOpen,...(kind==='switch'?{angle,quaternion:node.quaternion.toArray()}:{} )})),rendering:{drawCalls:renderer.info.render.calls,triangles:renderer.info.render.triangles,renderCount:finish.frames,batchedMeshes:batching.removed,batches:batching.created,collisionSurfaces:navigation.surfaces,collisionRadius:navigation.radius},assetStatistics:statistics});
  window.courtyard43Diagnostics={get state(){return state();},canTravel:(a,b)=>navigation.canTravel(new THREE.Vector3(...a),new THREE.Vector3(...b)),navigate:go,interact,comparisonViews:Object.fromEntries(['entry','bed','curtain','tabletop'].map(name=>[name,structuredClone(review.viewpoints[name]||extraViews[name])])),getObjectBounds:name=>landmarks.get(name)?.clone()};
  const lifecycle=new AbortController(),register=t=>{try{Promise.resolve(document.modelContext?.registerTool(t,{signal:lifecycle.signal})).catch(()=>{});}catch{}};
  register({name:'set_courtyard43_review_look',description:'仅本次网页验收：中性灰检查形体、关闭回忆调色、恢复完整效果；不保存也不改模型。',inputSchema:{type:'object',properties:{mode:{type:'string',enum:['neutral-grey','no-grade','final']}},required:['mode'],additionalProperties:false},execute({mode}){reviewLook.set(mode);return state();}});
  register({name:'get_courtyard43_view',description:'读取43号院成品房间的视角、材质版本、门帘开关、静音与实际渲染计数。',inputSchema:{type:'object',properties:{},additionalProperties:false},annotations:{readOnlyHint:true},execute:state});
  register({name:'measure_courtyard43_rendering',description:'在当前视角缓慢左右转动5.5秒，测量实际帧间隔并恢复视角；用于同设备同视口验收。',inputSchema:{type:'object',properties:{},additionalProperties:false},execute(){if(mode!=='walk')throw Error('Use a walking viewpoint');clearInput();const result=renderProbe.start(camera);invalidate();return result;}});
  register({name:'navigate_courtyard43',description:'切换43号院入口、床边、桌面、阳台、反看、总览及物件近景。',inputSchema:{type:'object',properties:{viewpoint:{type:'string',enum:viewNames}},required:['viewpoint'],additionalProperties:false},execute({viewpoint}){go(viewpoint);return state();}});
  register({name:'walk_courtyard43',description:'沿当前视角小步移动，使用真实实体表面检查阻挡。',inputSchema:{type:'object',properties:{direction:{type:'string',enum:['forward','back','left','right','up','down']},distance:{type:'number',minimum:.01,maximum:2}},required:['direction','distance'],additionalProperties:false},execute({direction,distance}){if(mode!=='walk'||!['forward','back','left','right','up','down'].includes(direction)||!Number.isFinite(distance)||distance<.01||distance>2)throw Error('Invalid movement');const start=camera.position.clone(),f=direction==='forward'?1:direction==='back'?-1:0,s=direction==='right'?1:direction==='left'?-1:0,n=Math.ceil(distance/.02),step=distance/n;for(let i=0;i<n;i++)move((-Math.sin(yaw)*f+Math.cos(yaw)*s)*step,(direction==='up'?1:direction==='down'?-1:0)*step,(-Math.cos(yaw)*f-Math.sin(yaw)*s)*step);invalidate();return{...state(),distanceMoved:start.distanceTo(camera.position)};}});
  register({name:'interact_courtyard43',description:'通过同一状态控制器操作已建模窗帘、双柜门、房门、开关和反锁。',inputSchema:{type:'object',properties:{id:{type:'string',enum:[...new Set([...interactions.map(x=>x.id),'curtain'])]},open:{type:'boolean'}},required:['id'],additionalProperties:false},execute({id,open}){return interact(id,open);}});
  window.addEventListener('pagehide',e=>{renderProbe.update(performance.now(),false);entered=false;snow.setEnabled(false);dust.setEnabled(false);audio.setActive(false);clearInput();cancelAnimationFrame(frame);frame=0;if(!e.persisted){disposed=true;lifecycle.abort();audio.dispose();snow.dispose();dust.dispose();breeze.dispose();reviewLook.dispose();wardrobeMirror?.dispose?.();finish.dispose();lighting.dispose();orbit.dispose();renderer.dispose();} });
  window.addEventListener('pageshow',e=>{if(e.persisted){entered=session.active;void audio.setMuted(true);audio.setActive(entered&&!document.hidden);last=performance.now();resize();}});
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();cancelAnimationFrame(frame);frame=0;audio.setActive(false);failRoomLoading();$('errorDetail').textContent='图形显示暂时中断，请重新打开房间。';});
  session.subscribe(active=>{entered=active;clearInput();last=performance.now();audio.setActive(active&&!document.hidden);if(!active){snow.setEnabled(false);dust.setEnabled(false);breeze.update(0,{active:false});renderProbe.update(performance.now(),false);cancelAnimationFrame(frame);frame=0;document.querySelectorAll('dialog[open]').forEach(d=>d.close());if(document.pointerLockElement)document.exitPointerLock();}else{resize();canvas.focus({preventScroll:true});invalidate();}});
  for(const item of interactions)apply(item);navigation.updateDynamic();lighting.update(curtainAmount(),lightOn,curtainAmounts());
  go('entry');resize();reportRoomLoading(94,'正在准备光影');await renderer.compileAsync(scene,camera);finish.render();await finishRoomLoading();entered=session.active;audio.setActive(entered&&!document.hidden);last=performance.now();invalidate();
}catch(error){console.error('Courtyard43 failed',error);audio.setActive(false);failRoomLoading();$('errorDetail').textContent=error.message||'请检查连接，或使用支持 WebGL 的浏览器。';}
