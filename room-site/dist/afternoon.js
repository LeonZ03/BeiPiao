import {Reflector} from './vendor/Reflector.js';
import {guardRoomReflection} from './wardrobe.js?v=wardrobe30';

// A closed summer curtain acts as a large source. Evaluate its transmission
// in the fabric's UVs and its reflected light on the adjacent plaster in room
// coordinates. Both stay attached to the window as the camera moves.
const transmission=`
  #if defined(USE_MAP) && defined(USE_EMISSIVEMAP)
    vec2 cloth=vEmissiveMapUv;
    float rightPane=smoothstep(.22,.95,cloth.x);
    float skyFill=(1.-smoothstep(.18,.59,cloth.x))*(1.-smoothstep(.53,.97,cloth.y));
    float header=smoothstep(.61,.99,cloth.y);
    float binding=max(smoothstep(.965,.973,cloth.y),1.-smoothstep(.018,.026,cloth.y));
    vec3 lightThrough=mix(vec3(.64,.65,.70),vec3(1.03,1.,.99),rightPane);
    lightThrough+=skyFill*vec3(-.14,-.06,.16);
    lightThrough*=1.-header*vec3(.12,.28,.29);
    // The sunlit lower-right pane falls below the horizontal window bar.
    // The transport map already carries the soft edges and jacquard detail.
    float afternoon=smoothstep(.66,.91,cloth.x)*smoothstep(.026,.18,cloth.y)*(1.-smoothstep(.64,.72,cloth.y));
    // The two sides of a fold receive the sun at different angles.
    float fold=inverseTransformDirection(normal,viewMatrix).x;
    lightThrough+=afternoon*vec3(1.10,.34,.10);
    lightThrough*=1.-fold*(.18+.34*afternoon);
    lightThrough=mix(lightThrough,vec3(1.64,.80,.24),binding);
    totalEmissiveRadiance*=mix(vec3(1.),lightThrough,shadedWindow);
  #endif`;

const reflectedWindow=`
  #if defined(RE_IndirectDiffuse)
    vec3 roomPoint=cameraPosition-vViewPosition*mat3(viewMatrix);
    float height=roomPoint.y-1.36;
    float along=roomPoint.z+1.8;
    float edge=abs(roomPoint.x)-.79;
    // A soft, extended return at the edge of the recess and a broader
    // wash across the side wall, attenuated below the sill and at the ceiling.
    float nearEdge=1./(1.+42.*edge*edge+3.5*height*height+7.*along*along);
    float spread=1./(1.+.55*height*height+.060*along*along);
    float side=abs(inverseTransformDirection(geometryNormal,viewMatrix).x);
    vec3 plasterLight=spread*mix(vec3(.77,.33,.078),vec3(1.53,.99,.40),side)
                     +nearEdge*vec3(1.78,1.58,1.08);
    #ifdef USE_AOMAP
      // The shelf contact chart also occludes a softer, slightly offset
      // portion of the light returned by the plaster.
      plasterLight*=texture2D(aoMap,vAoMapUv-vec2(.009,-.004),2.).r;
    #endif
    float lowerShade=.5+.5*smoothstep(.10,.94,roomPoint.y);
    irradiance+=shadedWindow*plasterLight*lowerShade*(1.-smoothstep(1.65,3.45,along));
  #endif`;

// Thin deposits pick up the afternoon light, especially next to the beads.
// A single linear, mipmapped noise field stays fixed to the three panes while
// the trees move behind them. No depth pass, extra sheet or per-frame upload.
function lightOnGlass(THREE,glass){
  if(!glass)return;
  const size=512,values=new Uint8Array(size*size);
  let seed=61;
  for(let i=0;i<values.length;i++){
    seed=(Math.imul(1664525,seed)+1013904223)>>>0;
    values[i]=seed>>>24;
  }
  const field=new THREE.DataTexture(values,size,size,THREE.RedFormat);
  field.wrapS=field.wrapT=THREE.RepeatWrapping;
  field.magFilter=THREE.LinearFilter;
  field.minFilter=THREE.LinearMipmapLinearFilter;
  field.generateMipmaps=true;
  field.needsUpdate=true;
  const previous=glass.onBeforeCompile,key=glass.customProgramCacheKey();
  glass.onBeforeCompile=(shader,renderer)=>{
    previous.call(glass,shader,renderer);
    shader.uniforms.paneNoise={value:field};
    const varyings='varying vec2 paneUv; varying vec3 paneLocal;\n';
    shader.vertexShader=varyings+shader.vertexShader.replace('#include <uv_vertex>',`#include <uv_vertex>
      // All three panels are vertically centred, with full-face UVs. The
      // reverse face mirrors U, so sample the grain in local metres instead.
      paneUv=uv;
      paneLocal=vec3(position.xy,2.*abs(position.y*normal.z));
    `);
    shader.fragmentShader=varyings+'uniform sampler2D paneNoise;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',`
      float height=paneLocal.z;
      vec2 p=paneLocal.xy+height*vec2(.47,1.13);
      float patchiness=texture2D(paneNoise,p*vec2(.024,.016)).r;
      float residue=texture2D(paneNoise,p*.21).r;
      float grains=texture2D(paneNoise,p*1.6).r;
      float side=.72*min(paneUv.x,1.-paneUv.x);
      float rail=height*min(paneUv.y*.90,(1.-paneUv.y)*1.3);
      float edge=exp2(-min(side,rail)*(18.+19.*patchiness));
      // Light returned by the two reveals and the sill is much softer
      // than the narrow dusty margin along the glazing beads.
      vec3 roomPoint=cameraPosition-vViewPosition*mat3(viewMatrix);
      float reveal=min(min(roomPoint.x+.80,.45*(.72-roomPoint.x)),roomPoint.y-.74);
      float bounce=exp2(-21.*max(0.,reveal));
      // The latch edge tips into the room. The opposite jamb receives
      // a broad, warm return from the sunlit side of the recess.
      float shelter=smoothstep(-2.30,-2.15,roomPoint.z);
      float margin=mix(.083,.036,shelter)*edge;
      float deposit=(.0065+margin+.037*bounce)*(.49+.56*patchiness+.46*residue)*(.24+1.52*grains);
      deposit+=.032*smoothstep(.18,.72,roomPoint.x);
      // Sparse mineral rims and fine, interrupted paths left by runoff.
      // Their horizontal displacement follows the broader deposits. Mip
      // filtering dissolves the narrow traces when viewed across the room.
      float tideMark=(1.-smoothstep(.01,.11,abs(residue-.80)))*smoothstep(.39,.70,patchiness);
      float drift=.004*(patchiness-.5)+.0007*(residue-.5);
      float runoff=texture2D(paneNoise,(p+vec2(drift,0.))*vec2(.76,.0057)).r;
      deposit+=(.026+.055*edge)*(smoothstep(.73,.94,grains)*residue+tideMark*grains);
      deposit+=.041*smoothstep(.88,.99,runoff)*(.28+grains);
      float grazing=1.-abs(dot(normal,geometryViewDir));
      float scatter=step(.01,height)*min(.16,deposit*(1.+.65*grazing)+.035*grazing*grazing);
      vec3 daylight=vec3(.18,.17,.15);
      #if NUM_DIR_LIGHTS > 0
        float facing=abs(dot(normal,directionalLights[0].direction));
        daylight+=directionalLights[0].color*(.092*facing);
      #endif
      // Straight-alpha composition in linear light, before tone mapping.
      diffuseColor.a+=scatter*(1.-diffuseColor.a);
      outgoingLight=mix(outgoingLight,daylight,scatter/max(diffuseColor.a,.0001));
      #include <opaque_fragment>
    `);
  };
  glass.customProgramCacheKey=()=>key+'-pane-scatter62';
}

function lightThroughWindow(materials,shadedWindow){
  const plaster=materials.find(m=>m.userData.bakedIndirect==='right')?.map;
  for(const material of materials){
    const cloth=material.userData.multiplyCurtainAlbedo;
    if(!cloth&&(!plaster||material.map!==plaster))continue;
    const previous=material.onBeforeCompile,key=material.customProgramCacheKey();
    const hook=cloth?'#include <lights_physical_fragment>':'#include <lights_fragment_end>';
    material.onBeforeCompile=(shader,renderer)=>{
      previous.call(material,shader,renderer);
      shader.uniforms.shadedWindow=shadedWindow;
      shader.fragmentShader='uniform float shadedWindow;\n'+shader.fragmentShader.replace(hook,(cloth?transmission:reflectedWindow)+'\n'+hook);
    };
    material.customProgramCacheKey=()=>key+(cloth?'-summer-transmission':'-summer-reflection');
  }
}

// Bright early-afternoon ambience; retain the approved sun direction and patches.
export function createAfternoon({THREE,scene,renderer,world,materials=[]}){
  const shadedWindow={value:1};
  lightThroughWindow(materials,shadedWindow);
  lightOnGlass(THREE,materials.find(m=>m.userData.thinWindowGlazing));
  scene.background=new THREE.Color('#e5ebe5');
  renderer.toneMappingExposure=1.01;
  scene.environmentIntensity=.25;
  scene.fog=new THREE.Fog('#eee8d9',8,49);
  if(renderer.isWebGLRenderer){
    const studio=new THREE.Scene();studio.background=new THREE.Color('#d8d4c9');
    const enclosure=new THREE.Mesh(new THREE.BoxGeometry(12,9,12),new THREE.MeshBasicMaterial({color:'#cec8bb',side:THREE.BackSide}));studio.add(enclosure);
    function panel(w,h,x,y,z,color,intensity,rx=0,ry=0){const m=new THREE.Mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({color:new THREE.Color(color).multiplyScalar(intensity),side:THREE.DoubleSide}));m.position.set(x,y,z);m.rotation.set(rx,ry,0);studio.add(m);}
    panel(3.0,4.6,0,1,-5.5,'#fff0d8',4.0);
    panel(7,6,0,4.3,0,'#fffaf1',1.25,Math.PI/2);
    panel(4,4,-5.7,.5,0,'#f0f0e8',1.35,0,Math.PI/2);
    panel(4,3,5.7,0,0,'#ebd6be',.95,0,Math.PI/2);
    const generator=new THREE.PMREMGenerator(renderer),environment=generator.fromScene(studio,.025,.1,30);
    scene.environment=environment.texture;generator.dispose();
    studio.traverse(o=>{o.geometry?.dispose();o.material?.dispose();});
  }
  const sky=new THREE.HemisphereLight('#fff8e9','#e1c5a0',.41);scene.add(sky);
  const sun=new THREE.DirectionalLight('#ffe0a8',5.8);
  sun.name='warm-afternoon-sun';sun.position.set(2.7,5.8,-8);sun.target.position.set(.10,.10,1.0);sun.castShadow=true;
  sun.shadow.mapSize.set(2048,2048);Object.assign(sun.shadow.camera,{left:-2.6,right:2.6,top:3.3,bottom:-3.1,near:.1,far:22});
  sun.shadow.bias=-.00008;sun.shadow.normalBias=.004;sun.shadow.radius=3;sun.shadow.camera.updateProjectionMatrix();scene.add(sun,sun.target);
  const windowLight=new THREE.PointLight('#fff4df',1.60,7,2);windowLight.position.set(.12,1.85,-1.38);scene.add(windowLight);
  const bounce=new THREE.PointLight('#ffe4b8',.65,7,1);bounce.position.set(-.35,.84,.75);scene.add(bounce);
  const ceilingBounce=new THREE.PointLight('#fff1de',.44,8,1);ceilingBounce.position.set(.7,2.22,1.45);scene.add(ceilingBounce);
  if(renderer.isWebGLRenderer){
    const shader={
      uniforms:{color:{value:new THREE.Color(0xffffff)},tDiffuse:{value:null},textureMatrix:{value:new THREE.Matrix4()}},
      vertexShader:`uniform mat4 textureMatrix;varying vec4 reflectedUv;varying vec3 floorPosition;
        #include <common>
        #include <logdepthbuf_pars_vertex>
        void main(){reflectedUv=textureMatrix*vec4(position,1.0);floorPosition=(modelMatrix*vec4(position,1.0)).xyz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);
        #include <logdepthbuf_vertex>
        }`,
      fragmentShader:`uniform sampler2D tDiffuse;uniform vec3 color;varying vec4 reflectedUv;varying vec3 floorPosition;
        #include <logdepthbuf_pars_fragment>
        void main(){
          #include <logdepthbuf_fragment>
          if(floorPosition.z>1.80&&floorPosition.x<.25)discard;
          vec2 uv=reflectedUv.xy/reflectedUv.w;
          vec2 stepUv=vec2(.0034,.0055);
          vec3 reflected=texture2D(tDiffuse,uv).rgb*.28;
          reflected+=(texture2D(tDiffuse,uv+vec2(stepUv.x,0.)).rgb+texture2D(tDiffuse,uv-vec2(stepUv.x,0.)).rgb+texture2D(tDiffuse,uv+vec2(0.,stepUv.y)).rgb+texture2D(tDiffuse,uv-vec2(0.,stepUv.y)).rgb)*.12;
          reflected+=(texture2D(tDiffuse,uv+stepUv).rgb+texture2D(tDiffuse,uv-stepUv).rgb+texture2D(tDiffuse,uv+vec2(stepUv.x,-stepUv.y)).rgb+texture2D(tDiffuse,uv+vec2(-stepUv.x,stepUv.y)).rgb)*.06;
          float grazing=1.-clamp(normalize(cameraPosition-floorPosition).y,0.,1.);
          // Same uninterrupted grid and 1.4 mm joints as the Blender ceramic.
          // Screen-space filtering keeps the fine grout stable when walking.
          vec2 cell=fract((floorPosition.xz+vec2(1.4,1.8))/.6);
          vec2 toJoint=min(cell,1.-cell)*.6;
          float jointDistance=min(toJoint.x,toJoint.y);
          float aa=max(fwidth(jointDistance)*.5,.00005);
          float joint=smoothstep(.0007-aa,.0007+aa,jointDistance);
          gl_FragColor=vec4(reflected*color,(.14+.17*pow(grazing,3.))*joint);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`
    };
    const reflection=new Reflector(new THREE.PlaneGeometry(2.8,4.98),{textureWidth:512,textureHeight:512,multisample:0,clipBias:.002,color:0xffffff,shader});
    reflection.name='polished-ceramic-floor-reflection';reflection.rotation.x=-Math.PI/2;reflection.position.set(0,.013,.69);reflection.material.transparent=true;reflection.material.depthWrite=false;reflection.renderOrder=1;world.add(reflection);
    guardRoomReflection({THREE,world,reflection,interval:33});
  }
  // Closed curtains convert direct summer sun into a smaller, warm diffuse source.
  // At a=1 every value is exactly the previously approved open-curtain lighting.
  const openSky=new THREE.Color('#fff8e9'),closedSky=new THREE.Color('#ffb6ad');
  const openGround=new THREE.Color('#e1c5a0'),closedGround=new THREE.Color('#efdecf');
  const openWindow=new THREE.Color('#fff4df'),closedWindow=new THREE.Color('#ffe8d5');
  const openBounce=new THREE.Color('#ffe4b8'),closedBounce=new THREE.Color('#ffad88');
  const openCeiling=new THREE.Color('#fff1de'),closedCeiling=new THREE.Color('#ffdfc9');
  function setCurtainLight(openness){
    const a=Math.max(0,Math.min(1,openness));
    shadedWindow.value=1-a;
    renderer.toneMappingExposure=1+.01*a;
    scene.environmentIntensity=.080+.170*a;
    sky.intensity=.146+.264*a;sky.color.copy(closedSky).lerp(openSky,a);sky.groundColor.copy(closedGround).lerp(openGround,a);
    windowLight.intensity=1.78-.18*a;windowLight.color.copy(closedWindow).lerp(openWindow,a);
    // The diffuse source is behind the shut cloth, avoiding a bright point-light
    // hotspot on its room-facing surface. Restore the approved open position.
    windowLight.position.set(.36-.24*a,1.57+.28*a,-1.96+.58*a);
    bounce.intensity=.009+.641*a;bounce.color.copy(closedBounce).lerp(openBounce,a);
    // With the curtain closed the pink wall beside the desk supplies more
    // reflected light than the ceiling. Keep the source clear of the table.
    ceilingBounce.position.set(1.02-.32*a,1.02+1.20*a,.93+.52*a);
    ceilingBounce.color.copy(closedCeiling).lerp(openCeiling,a);
    ceilingBounce.intensity=.43+.01*a;
    sun.intensity=.045+5.755*a;
  }
  return {windowLight,sun,setCurtainLight};
}
