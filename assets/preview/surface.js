// Sharp surface detail for a baked scene. The baked picture gives colour and soft light; repeating maps add grain, bumps and light/dark detail,
// a roughness map says what is wet or shiny, and the sun (with the shadows from live.js) adds the shine. Leaves get a real outline, veins and sun shining through.
// "colour" lays a scan's own colours over the baked light (1 = average, stored as (x/4)^(1/2.2)); a leaf with "colour":true holds such colours itself.
// scene.surface in models.json: {"<material name>": {"tile":"concrete","size":metres per repeat,"bump":1,"shade":1,"rough":"file","mirror":true} or {"leaf":"file"} or {"leaf":""} for plain plants}
import * as T from 'three';
export const SUN={tSun:{value:null},sunM:{value:new T.Matrix4()},sun:{value:new T.Vector3(-.4,.5,-.77)},sunOn:{value:0},turn:{value:-1}};      // filled by live.js; turn is -1 outside its frames
const BLACK=new T.DataTexture(new Uint8Array([0,0,0,255]),1,1); BLACK.needsUpdate=true;
const DEPTH=new T.MeshBasicMaterial({colorWrite:false,polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:1});
const files={}, file=(n,flip,wrap)=>files[n]??=(()=>{ const t=new T.TextureLoader().load('surface/'+n,()=>file.ready?.()); t.flipY=flip; t.anisotropy=8; if(wrap)t.wrapS=t.wrapT=T.RepeatWrapping; return t; })();
const VARY='varying vec3 sP, sN; varying vec2 sUv;\n';
const HEAD=VARY+`uniform sampler2D tSun; uniform mat4 sunM; uniform vec3 sun; uniform float sunOn, full, turn;
float lit(vec3 p){ if(sunOn<.5)return .6; vec3 s=(sunM*vec4(p,1.)).xyz*.5+.5; return any(lessThan(s.xy,vec2(0.)))||any(greaterThan(s.xy,vec2(1.)))?1.:step(s.z-.0016,texture2D(tSun,s.xy).r); }
float soft(vec3 p){ if(sunOn<.5)return .6; float a=0.; for(int i=0;i<4;i++)a+=lit(p+vec3(i<2?.05:-.05,(i&1)==0?.05:-.05,0.)); return a*.25; }
vec3 untone(vec3 c){ return -log(1.-min(c,.985))/1.05; }
`;
const SOLID=HEAD+`uniform sampler2D tTile, tMoss, tRough, tMirror; uniform mat4 mirrorM; uniform float size, bump, shade, mirror;
vec3 ratio(vec3 c){ return pow(c,vec3(2.2))*4.; }
#ifdef COLOUR
uniform sampler2D tColour;
vec3 coloured(vec3 p,vec3 w){ vec4 c=vec4(0.); if(w.x>.02)c+=w.x*vec4(texture2D(tColour,p.zy).rgb,1.); if(w.y>.02)c+=w.y*vec4(texture2D(tColour,p.xz).rgb,1.); if(w.z>.02)c+=w.z*vec4(texture2D(tColour,p.xy).rgb,1.); return ratio(c.rgb/c.a); }
#define OWN 0.
#else
#define OWN 1.
#endif
vec4 tiled(sampler2D t,vec3 p,vec3 w,float far,float own){      // xyz = bump direction in the world, w = light/dark detail; each side of the world gets its own projection
  vec4 r=vec4(0.); vec3 c; float k;
  if(w.x>.02){ c=texture2D(t,p.zy).rgb-.5; k=own*c.b+far*(texture2D(t,p.zy*.231+.37).b-.5); r+=w.x*vec4(0.,c.g,c.r,k); }
  if(w.y>.02){ c=texture2D(t,p.xz).rgb-.5; k=own*c.b+far*(texture2D(t,p.xz*.231+.37).b-.5); r+=w.y*vec4(c.r,0.,c.g,k); }
  if(w.z>.02){ c=texture2D(t,p.xy).rgb-.5; k=own*c.b+far*(texture2D(t,p.xy*.231+.37).b-.5); r+=w.z*vec4(c.r,c.g,0.,k); }
  return r; }
vec3 mirrorAir(vec3 p,vec3 d,vec3 c){      // the mirror picture has no fog in it, so add the sunlit air a reflected look passes through (same numbers as live.js)
  float ph=.64/pow(1.36-1.2*dot(d,sun),1.5), q=1., j=fract(turn+52.98*fract(dot(gl_FragCoord.xy,vec2(.0671,.00584)))); vec3 h=vec3(0.);
  for(int i=0;i<8;i++){ float a=(float(i)+j)/8., e=exp(-.030*22.*2.*a/8.); vec3 s=p+d*22.*a*a; h+=q*(1.-e)*(vec3(1.,.86,.56)*ph*lit(s)*1.35+vec3(.095,.125,.095)); q*=e; }
  return c*q+h; }
`;
const PAINT=`if(full>.5){ vec3 x=untone(diffuseColor.rgb), n=normalize(sN), V=normalize(cameraPosition-sP), w=pow(abs(n),vec3(6.)); w/=w.x+w.y+w.z;
  float moss=smoothstep(1.35,2.1,x.g/(.5*(x.r+x.b)+.002)); vec4 d=vec4(0.); if(moss<.98)d=tiled(tTile,sP/size,w,.55,OWN)*vec4(vec3(bump),shade)*(1.-moss); if(moss>.02)d+=tiled(tMoss,sP/.7,w,.7,1.)*vec4(vec3(.9),.9)*moss;
  vec3 tint=vec3(1.); float grey=d.w;
  #ifdef COLOUR
  if(moss<.98){ tint=mix(coloured(sP/size,w),vec3(1.),moss); grey+=.5*log2(max(dot(tint,vec3(.33)),.05)); }
  #endif
  vec3 m=normalize(n+d.xyz*2.), a=normalize(sun+vec3(0.,.6,0.)); float s=soft(sP+n*.05), k0=.62+.38*dot(n,a)+1.5*s*max(0.,dot(n,sun)), k1=.62+.38*dot(m,a)+1.5*s*max(0.,dot(m,sun));
  float open=clamp(dot(x,vec3(.33))*7.,0.,1.); x*=tint*clamp(k1/max(k0,.2),.25,2.6)*exp2(d.w*2.);
  float r=clamp(mix(texture2D(tRough,sUv).r-grey*.22,.95,moss),.05,1.), r4=r*r*r*r+.0004; vec3 H=normalize(V+sun); float nh=max(0.,dot(m,H)), lh=max(.1,dot(V,H)), q=nh*nh*(r4-1.)+1., nv=max(.03,dot(m,V));
  x+=vec3(4.6,3.9,2.7)*s*max(0.,dot(m,sun))*r4/(3.14*q*q)*(.04+.96*pow(1.-lh,5.))/(lh*lh*(r*4.+2.));
  vec3 R=reflect(-V,m), sky=mix(vec3(.05,.07,.05),vec3(1.15,1.05,.78),smoothstep(-.2,.95,dot(R,sun))*smoothstep(-.15,.35,R.y)); float F=(.04+.96*pow(1.-nv,5.))*(1.-r)*(1.-r);
  if(mirror>.5&&n.y>.6&&r<.6){ vec3 W=normalize(mix(n,m,.03+.4*smoothstep(.12,.6,r))), Q=reflect(-V,W); nv=max(.03,dot(W,V)); vec4 u=mirrorM*vec4(sP+Q*7.,1.); vec2 g=u.xy/u.w; if(u.w>0.&&all(lessThan(abs(g-.5),vec2(.5)))){ vec3 z=vec3(0.); for(int i=-2;i<3;i++)z+=untone(texture2D(tMirror,g+vec2(0.,float(i)*r*.02)).rgb); sky=z*.2; if(turn>=0.)sky=mirrorAir(sP,Q,sky); F=(.06+.94*pow(1.-nv,3.5))*(1.-r)*(1.-r); open=1.; } }
  x+=sky*F*open; diffuseColor.rgb=1.-exp(-1.05*x); }`;
const LEAF=`{ vec3 x=untone(diffuseColor.rgb), n=normalize(sN), V=normalize(cameraPosition-sP); if(dot(n,V)<0.)n=-n;
  #ifdef CUT
  vec4 t=texture2D(tLeaf,sUv); if(t.a<.45)discard;
  #ifdef COLOUR
  vec3 q=pow(t.rgb,vec3(2.2))*4.; x*=q; float v=clamp(dot(q,vec3(.33))*.6,0.,1.);
  #else
  float v=t.r; x*=.25+1.25*v*v;
  #endif
  #define BASE .72
  #else
  float v=.25;
  #define BASE .50
  #endif
  if(full>.5){ float L=lit(sP), f=dot(n,sun), front=L*max(0.,f), thru=L*max(0.,-f); x=x*(BASE+.30*L+(.45+.4*v)*front)+x*vec3(1.75,1.65,.45)*thru*(.45+1.05*v);
  vec3 H=normalize(V+sun); x+=vec3(1.,.92,.7)*(front*pow(max(0.,dot(n,H)),28.)*.55+.035*pow(1.-max(0.,dot(n,V)),4.)); } diffuseColor.rgb=1.-exp(-1.05*x); }`;

// water = the mirror object of the scene, if any; again() is called when a picture file arrives
export function surface(group,conf,water,again){
  file.ready=again; const mirror=water?.getRenderTarget?.(), u=v=>({value:v}), M=u(new T.Matrix4());
  group.traverse(o=>{ const m=o.userData.looks?.finished, c=m&&conf[m.name]; if(!c)return;
    const own=m.userData.surface??=(()=>{ const leaf='leaf' in c, U={...SUN,full:u(1),...(leaf?(c.leaf?{tLeaf:u(file(c.leaf,false))}:{}):{tTile:u(file(c.tile+'.jpg',true,true)),tMoss:u(file('moss.jpg',true,true)),tRough:u(file(c.rough,false)),...(c.colour?{tColour:u(file(c.colour,true,true))}:{}),tMirror:u(BLACK),mirrorM:M,size:u(c.size),bump:u(c.bump??1),shade:u(c.shade??1),mirror:u(0)})};
      m.defines={...m.defines,...(leaf&&c.leaf?{CUT:''}:{}),...(c.colour?{COLOUR:''}:{})}; m.customProgramCacheKey=()=>(leaf?'leaf'+!!c.leaf:'solid')+!!c.colour;
      m.onBeforeCompile=s=>{ Object.assign(s.uniforms,U); s.vertexShader=VARY+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
          { mat4 g=modelMatrix;
          #ifdef USE_INSTANCING
          g=modelMatrix*instanceMatrix;
          #endif
          sP=(g*vec4(transformed,1.)).xyz; sN=normalize(mat3(g)*normal); sUv=uv; }`);
        s.fragmentShader=(leaf?HEAD+(c.leaf?'uniform sampler2D tLeaf;\n':''):SOLID)+s.fragmentShader.replace('#include <color_fragment>','#include <color_fragment>\n'+(leaf?LEAF:PAINT)); };
      m.needsUpdate=true; return U; })();
    if(own.tTile&&!o.userData.first){ const p=o.userData.first=new T.Mesh(o.geometry,DEPTH); p.userData.first=true; p.renderOrder=-1; o.renderOrder=1; o.add(p); }      // depth first, then leaves, then these: hidden walls never run the slow shader
    o.onBeforeRender=R=>{ const self=mirror&&R.getRenderTarget()===mirror; own.full.value=self?0:1; if(!own.tTile)return; const on=!!(c.mirror&&mirror&&!self); own.mirror.value=on?1:0; own.tMirror.value=on?mirror.texture:BLACK;      // no fine detail inside the mirror picture, and it must not read itself
      if(on)M.value.copy(water.matrixWorld).invert().premultiply(water.material.uniforms.textureMatrix.value); };
  });
}
