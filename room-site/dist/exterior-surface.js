// Shader additions apply only to Blender-tagged exterior materials. The approved
// room fog, exposure, light positions and static sun-shadow proxies are untouched.
export function installExteriorSurface(material,yard,textures,vehicle=false){
  const surface=vehicle?'vehicle':material.userData.yardSurface;
  if(!material.userData.exteriorSurface&&!vehicle)return;
  const optic=material.userData.gsxOptic;
  const previous=material.onBeforeCompile,priorKey=material.customProgramCacheKey();
  material.onBeforeCompile=(shader,renderer)=>{
    previous.call(material,shader,renderer);
    shader.fragmentShader=shader.fragmentShader.replace('#include <fog_fragment>',`
      #ifdef USE_FOG
        float courtyardHaze=smoothstep(18.,90.,vFogDepth)*.55;
        gl_FragColor.rgb=mix(gl_FragColor.rgb,fogColor,courtyardHaze);
      #endif
    `);
    if(yard&&surface)installParkingLight(shader,surface,yard,textures[yard.shade]);
    if(yard&&vehicle&&optic)installBikeOptics(shader,optic);
    if(material.userData.leafSurface){
      // Thin leaf transmission follows the existing sun. A bounded diffuse term,
      // not additive glow or transparent cards; all geometry stays depth-writing.
      shader.fragmentShader=shader.fragmentShader.replace('#include <lights_fragment_end>',`#include <lights_fragment_end>
        #if NUM_DIR_LIGHTS > 0
          float leafBacklight=pow(max(0.,dot(-normal,directionalLights[0].direction)),2.);
          reflectedLight.directDiffuse+=diffuseColor.rgb*directionalLights[0].color*(.20*leafBacklight);
        #endif
      `);
    }
  };
  material.customProgramCacheKey=()=>priorKey+'-yard56-'+(optic||surface||(material.userData.leafSurface?'leaf':'surface'));
}

// All sampled distances are in metres, including across separately exported slabs.
// R is filtered sky visibility loss, G is cast shadow, B near-ground occlusion.
function installParkingLight(shader,surface,yard,mask){
  shader.uniforms.yardShadow={value:mask};
  shader.uniforms.yardRect={value:yard.bounds};
  const tile=!['vehicle','paint'].includes(surface);
  const planar=surface==='bark'?'vec2(.81*yardP.x+.62*yardP.z,yardP.y*.64)':
    surface==='render'?'vec2(yardP.x+yardP.z,yardP.y)':surface==='edging'?
    'vec2(yardP.x+.72*yardP.z,yardP.y+.58*yardP.z)':'yardP.xz';
  shader.vertexShader='varying vec3 yardP;\n'+shader.vertexShader.replace('#include <uv_vertex>',`
    #include <uv_vertex>
    yardP=(modelMatrix*vec4(position,1.)).xyz;
    ${tile?`vMapUv=${planar}*.63; vBumpMapUv=vMapUv*1.72;`:''}
  `);
  if(surface==='bark'){
    shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>', `
      vec3 weights=pow(abs(normalize(cross(dFdx(yardP),dFdy(yardP)))),vec3(4.));
      weights/=dot(weights,vec3(1.));
      vec3 trunk=texture2D(map,yardP.zy*vec2(1.3,.81)).rgb*weights.x
                +texture2D(map,yardP.xz*1.3).rgb*weights.y
                +texture2D(map,yardP.xy*vec2(1.3,.81)).rgb*weights.z;
      diffuseColor.rgb*=trunk;
    `);
  }
  if(['paving','render','lane','edging'].includes(surface)){
    shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>',`
      diffuseColor.rgb*=mix(vec3(.658),texture2D(map,vMapUv).rgb,.53);
    `);
  }
  shader.fragmentShader=`uniform sampler2D yardShadow;
    uniform vec4 yardRect;
    varying vec3 yardP;
    float yardEdge(vec2 uv){
      vec2 d=min(uv,1.-uv)*yardRect.zw;
      return smoothstep(0.,.64,min(d.x,d.y));
    }
    `+shader.fragmentShader.replace('#include <opaque_fragment>',`
    float altitude=max(0.,yardP.y+9.3825);
    vec2 onGround=(yardP.xz-yardRect.xy)/yardRect.zw;
    vec2 projection=onGround-altitude*vec2(.34,.76)/yardRect.zw;
    float canopy=texture2D(yardShadow,projection).r*yardEdge(projection);
    float farShade=texture2D(yardShadow,fract((yardP.xz-altitude*vec2(.49,.32))/vec2(14.,7.))*.73+.11).r;
    canopy=mix(farShade,canopy,yardEdge(projection));
    float sky=1.-smoothstep(3.8,7.1,altitude);
    vec3 noon=mix(vec3(1.25,1.42,1.58),vec3(.49,.69,.94),canopy);
    ${['paving','lane','soil','edging'].includes(surface)?`
      vec2 under=texture2D(yardShadow,onGround).gb*yardEdge(onGround)*(1.-smoothstep(.05,.195,altitude));
      noon*=mix(vec3(1.),vec3(.43,.48,.56),under.x*(1.-.49*canopy))*(1.-.78*under.y);
      float foundation=min(abs(yardP.z+10.1),abs(yardP.z+8.22)*(1.+smoothstep(1.21,1.52,yardP.x)*10.)+step(1.3,yardP.x));
      noon*=1.-.35*exp(-6.8*foundation);
    `:''}
    ${surface==='paving'?`
      vec2 tileP=(yardP.xz+vec2(.11,.175))/vec2(.71,.527);
      vec2 seam=abs(fract(tileP+.5)-.5)*vec2(.71,.527);
      vec2 width=clamp(fwidth(yardP.xz),vec2(.001),vec2(.09));
      vec2 line=(1.-smoothstep(vec2(.001),width+.002,seam))*min(vec2(1.),.006/width);
      float shade=fract(sin(dot(floor(tileP),vec2(45.17,7.49)))*256.181);
      noon*=(.91+shade*.148)*(1.-.54*max(line.x,line.y));
    `:''}
    ${surface==='render'?`
      float foot=exp(-altitude*1.8);
      float drip=texture2D(map,vec2(yardP.x*1.6,yardP.y*.069)).r;
      float sill=0.;
      for(int i=0;i<4;i++){
        float x=i==0?2.6:i==1?6.6:i==2?10.:13.2;
        sill+=1.-smoothstep(.51,.66,abs(yardP.x-x));
      }
      float below=1.54-altitude;
      float streak=sill*step(0.,below)*exp(-below*3.);
      noon*=1.-foot*.47-(1.-drip)*(.24+.85*streak+.73*foot)-.27*streak;
      noon*=.97+.059*texture2D(map,vMapUv*.23).r;
    `:''}
    ${surface==='vehicle'?`
      // Glints from sky openings only affect glossy, upward-facing paint.
      vec3 refl=reflect(-normalize(vViewPosition),normal);
      vec3 dir=inverseTransformDirection(refl,viewMatrix);
      float gap=texture2D(yardShadow,fract(onGround+dir.xz*.44)*.74+.13,3.).r;
      outgoingLight+=vec3(.24,.33,.41)*smoothstep(.02,.86,dir.y)*(1.-gap)*pow(1.-roughnessFactor,3.);
    `:''}
    outgoingLight*=mix(vec3(1.),noon,sky);
    ${surface==='paint'||surface==='edging'||surface==='vehicle'||surface==='render'?`
      // Outdoor-facing sky bounce keeps coated metal legible in shade.
      outgoingLight+=sky*diffuseColor.rgb*vec3(.094,.131,.174)*(.68+.32*(1.-canopy));
    `:''}
    #include <opaque_fragment>
    `);
}

// The parking level uses daylight, with the headlamp switched off. Evaluate the
// existing reflector facets in their own housing, then blend the front skin
// once over the result. No transmission render pass or screen-space blur.
function installBikeOptics(shader,optic){
  if(optic==='ruby'){
    // Daylight enters the moulded ruby lens and returns through its ribs.
    // Keep the unlit taillight opaque, as in the owner's daytime material.
    shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',`
      float facing=abs(dot(normal,normalize(vViewPosition)));
      vec3 daylight=mix(vec3(.62,.73,.88),vec3(1.12),1.-canopy);
      outgoingLight+=diffuseColor.rgb*daylight*(.65+.87*facing*facing)
        +vec3(.21,.24,.29)*smoothstep(.16,.76,dir.y)*(1.-gap)*pow(1.-facing,2.);
      #include <opaque_fragment>
    `);
    return;
  }
  if(optic==='reflector'){
    // The recess blocks rays directed into its black surround. The exterior
    // opening sees cool skylight between branches and a darker ground return.
    shader.vertexShader='varying vec3 lampForward;\n'+shader.vertexShader.replace(
      '#include <uv_vertex>', '#include <uv_vertex>\n lampForward=-modelMatrix[2].xyz;');
    shader.fragmentShader='varying vec3 lampForward;\n'+shader.fragmentShader.replace(
      '#include <opaque_fragment>',`
      float opening=smoothstep(-.115,.72,dot(dir,normalize(lampForward)));
      float skylight=smoothstep(-.04,.32,dir.y)*(1.-.65*gap);
      vec3 daylight=mix(vec3(.095,.099,.108),vec3(1.10,1.26,1.48),skylight);
      outgoingLight=outgoingLight*(.072+.55*opening)
        +daylight*opening*sqrt(diffuseColor.rgb)*(.86+.58*skylight);
      #include <opaque_fragment>
    `);
    return;
  }
  // Keep the specular layer legible at a grazing angle without lighting a
  // white diffuse layer across the lens. The orange bulbs are separate meshes.
  shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',`
    float grazing=pow(1.-clamp(dot(normal,normalize(vViewPosition)),0.,1.),4.);
    float coverage=mix(diffuseColor.a,.86,grazing);
    vec3 skyGlint=vec3(.48,.65,.84)*smoothstep(-.22,.76,dir.y)*(1.-.81*gap);
    vec3 highlight=reflectedLight.directSpecular+reflectedLight.indirectSpecular;
    outgoingLight=.10*outgoingLight+skyGlint+min(vec3(2.),highlight*.35/coverage);
    ${optic==='rearSignal'||optic==='frontSignal'?`
      outgoingLight+=vec3(.33,.36,.38)*(.72+.28*dir.y);
    `:''}
    diffuseColor.a=coverage;
    ${optic==='screen'?`
      // Source ink alpha shares the metallic lookup. Metallic uses blue.
      float ink=texelMetalness.g;
      outgoingLight=mix(outgoingLight,diffuseColor.rgb*noon,ink);
      diffuseColor.a=mix(coverage,1.,ink);
    `:''}
    #include <opaque_fragment>
  `);
}
