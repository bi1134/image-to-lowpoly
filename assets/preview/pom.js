// Parallax occlusion mapping: walks the view ray through a height map and shifts every texture to the point it hits. No vertex moves, so the outline cannot change.
// pom(material, picture, [lowest, highest]) - the heights in metres that black and white stand for; 0 is the surface of the mesh.
import * as T from 'three';
const CHUNKS={map_fragment:'Map',normal_fragment_maps:'NormalMap',roughnessmap_fragment:'RoughnessMap',metalnessmap_fragment:'MetalnessMap',aomap_fragment:'AoMap'};
export function pom(m,url,[lo,hi],done){
  const h=new T.TextureLoader().load(url,done); h.flipY=false; h.anisotropy=4;
  m.onBeforeCompile=s=>{ Object.assign(s.uniforms,{pomMap:{value:h},pomLo:{value:lo},pomHi:{value:hi}}); let f=s.fragmentShader;
    f=f.replace('void main() {',`uniform sampler2D pomMap; uniform float pomLo, pomHi;
      vec2 pomWalk(vec2 uv,vec2 ux,vec2 uy){   // metres to texture steps from the screen derivatives, so any texture layout works
        vec3 px=dFdx(-vViewPosition), py=dFdy(-vViewPosition), n=normalize(cross(px,py)), r1=cross(py,n), r2=cross(n,px), v=normalize(vViewPosition); float det=dot(px,r1);
        vec2 slide=-(ux*dot(r1,v)+uy*dot(r2,v))/det/max(dot(n,v),.55);  // texture step for each metre further in; limited at flat angles, where it would smear
        // Every pixel takes the same steps and nothing stops early: phone chips drew dotted rings where neighbouring pixels stopped at different steps.
        const int N=18; float d=(pomHi-pomLo)/float(N), above=0., go=1.; vec2 p=uv-slide*pomHi;
        for(int i=1;i<=N;i++){ float t=float(i)*d; go*=step(t,pomHi-mix(pomLo,pomHi,textureLod(pomMap,p+slide*t,0.).r)); above=mix(above,t,go); }   // the last step before the first hit
        for(int i=0;i<5;i++){ d*=.5; float t=above+d; above=mix(above,t,step(t,pomHi-mix(pomLo,pomHi,textureLod(pomMap,p+slide*t,0.).r))); }   // then halve the gap five times
        return p+slide*(above+d*.5); }
      void main() { vec2 pomX=dFdx(vMapUv), pomY=dFdy(vMapUv), pomUv=pomWalk(vMapUv,pomX,pomY);`);
    for(const [c,k] of Object.entries(CHUNKS))f=f.replace(`#include <${c}>`,T.ShaderChunk[c].replace(new RegExp(`texture2D\\(\\s*(\\w+),\\s*v${k}Uv\\s*\\)`,'g'),'textureGrad( $1, pomUv, pomX, pomY )'));
    s.fragmentShader=f; }; m.customProgramCacheKey=()=>'pom'; m.needsUpdate=true;
}
