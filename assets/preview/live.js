// Live air for a baked scene: fog lit through the scene's own sun shadows, light beams, dust, glow and colour grade.
// The scene (slow) is redrawn only when `changed`; the air (cheap, half size) can then run every frame.
// scene.live in models.json: {"sun":[x,y,z] towards the sun, "centre":[x,y,z], "size": half width in metres that casts shadows, "density", "beams":[[x,z,strength,tan of half angle]] at most 4}
import * as T from 'three';
import {SUN} from './surface.js';
const VS='varying vec2 u; void main(){ u=position.xy*.5+.5; gl_Position=vec4(position.xy,0.,1.); }';
const WORLD='uniform sampler2D tDepth; uniform mat4 inv; uniform vec3 eye; vec3 world(vec2 q){ vec4 w=inv*vec4(vec3(q,texture2D(tDepth,q).r)*2.-1.,1.); return w.xyz/w.w; }\n';
const LIT=`uniform sampler2D tSun; uniform mat4 sunM; uniform vec3 sun; uniform vec4 beam[4];
float lit(vec3 p){ vec3 s=(sunM*vec4(p,1.)).xyz*.5+.5; return any(lessThan(s.xy,vec2(0.)))||any(greaterThan(s.xy,vec2(1.)))?1.:step(s.z-.002,texture2D(tSun,s.xy).r); }
float shaft(vec3 p){ float b=0.; for(int i=0;i<4;i++){ vec3 v=p-vec3(beam[i].x,0.,beam[i].y); float s=dot(v,sun), r=beam[i].w*max(2.,22.-s); b+=beam[i].z*exp(-2.*(dot(v,v)-s*s)/(r*r)); } return b; }
`;
const MARCH=WORLD+LIT+`const vec3 SKY=vec3(.095,.125,.095);
varying vec2 u; uniform float density, water, turn; uniform mat4 VP;
float phase(vec3 d){ return .64/pow(1.36-1.2*dot(d,sun),1.5); }
void main(){ vec3 d=world(u)-eye; float L=min(length(d),95.), sum=0.; d=normalize(d); vec2 c=mod(floor(gl_FragCoord.xy),4.); float j=mod(c.x*5.+c.y*7.+mod(c.x*c.y,3.)*3.,16.)/16.; j=fract(j+turn)*.94+.03;
  float ph=phase(d), tr=1.; vec3 s=vec3(0.);
  for(int i=0;i<36;i++){ float a=(float(i)+j)/36., t=L*a*a, dt=L*2.*a/36.; vec3 p=eye+d*t; float k=density*mix(.22,1.,smoothstep(12.,34.,t))*exp(-max(0.,p.y)*.045), e=exp(-k*dt);
    s+=tr*(1.-e)*(vec3(1.,.86,.56)*(ph*lit(p)*1.35+shaft(p)*(1.1+ph*.5))+SKY); tr*=e; }
  vec3 w=eye+d*L; if(abs(w.y-water)<.03){ float f=.04+.46*pow(1.-abs(d.y),2.5), q=1.; vec3 m=vec3(d.x,-d.y,d.z), h=vec3(0.); float pm=phase(m);      // the water also mirrors the lit air above it
    for(int i=0;i<16;i++){ float a=(float(i)+j)/16., dt=45.*2.*a/16.; vec3 p=w+m*45.*a*a; vec4 g=VP*vec4(p,1.); vec2 z=g.xy/g.w*.5+.5; float o=distance(world(z),eye); if(all(lessThan(abs(z-.5),vec2(.5)))&&o<distance(p,eye)-.4&&o>L)break; float e=exp(-density*1.2*exp(-max(0.,p.y)*.045)*dt); h+=q*(1.-e)*(vec3(1.,.86,.56)*(pm*lit(p)*1.35+shaft(p)*(1.1+pm*.5))+SKY); q*=e; } s+=tr*f*h; }
  gl_FragColor=vec4(s,tr); }`;
const SOFT=WORLD+`varying vec2 u; uniform sampler2D tAir; uniform vec2 px;
void main(){ float d=distance(world(u),eye), n=0.; vec4 s=vec4(0.); for(int x=-2;x<2;x++)for(int y=-2;y<2;y++){ vec2 q=u+vec2(x,y)*px; float w=exp(-abs(distance(world(q),eye)-d)/(.06*d+.05))+1e-4; s+=texture2D(tAir,q)*w; n+=w; } gl_FragColor=s/n; }`;
const FOG=WORLD+`varying vec2 u; uniform sampler2D tScene, tAir; uniform vec2 px; uniform float mixIn;
void main(){ float d=distance(world(u),eye), n=0.; vec4 a=vec4(0.); for(int x=0;x<2;x++)for(int y=0;y<2;y++){ vec2 g=u+(vec2(x,y)-.5)*px; float w=exp(-abs(distance(world(g),eye)-d)/(.04*d+.03))+1e-4; a+=texture2D(tAir,g)*w; n+=w; } a/=n;
  vec3 c=-log(1.-min(texture2D(tScene,u).rgb,.985))/1.05*.82; c=1.-exp(-1.05*(c*a.a+a.rgb)); gl_FragColor=vec4(mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c)),mixIn); }`;
const RIPPLE=WORLD+`varying vec2 u; uniform sampler2D t; uniform float water, time;
void main(){ vec2 q=u; vec3 P=world(u); if(abs(P.y-water)<.03){ float s=time*1.1; vec2 r=u+vec2(sin(P.x*7.+sin(P.z*4.-s*1.7)*1.5+s)+sin(P.z*11.-s*2.6),sin(P.z*8.-s*2.1+P.x*3.)+sin(P.x*13.+s*1.4))*.0022*min(1.,7./distance(P,eye)); if(abs(world(r).y-water)<.03)q=r; } gl_FragColor=texture2D(t,q); }`;
const HOT=`varying vec2 u; uniform sampler2D t; uniform vec2 px; uniform float cut; void main(){ vec3 s=vec3(0.); for(int x=0;x<4;x++)for(int y=0;y<4;y++){ vec3 a=min(texture2D(t,u+(vec2(x,y)-1.5)*.25*px).rgb,1.); s+=cut>0.?clamp((a-cut)/(1.-cut),0.,1.)*a:a; } gl_FragColor=vec4(s/16.,1.); }`;
const BLUR=`varying vec2 u; uniform sampler2D t; uniform vec2 px; void main(){ vec3 s=vec3(0.); float n=0.; for(int i=-5;i<6;i++){ float w=exp(-float(i*i)/6.5); s+=texture2D(t,u+px*float(i)).rgb*w; n+=w; } gl_FragColor=vec4(s/n,1.); }`;
const GRADE=`varying vec2 u; uniform sampler2D t, g1, g2; float lum(vec3 c){ return dot(c,vec3(.2126,.7152,.0722)); }
void main(){ vec3 a=clamp(texture2D(t,u).rgb,0.,1.); a=1.-(1.-a)*(1.-.20*texture2D(g1,u).rgb*vec3(1.,.95,.82))*(1.-.16*texture2D(g2,u).rgb*vec3(1.,.9,.68));
  a=pow(clamp((a-.018)/.982,0.,1.),vec3(.96)); a+=.48*a*(1.-a)*(2.*a-1.); float l=lum(a), s=pow(1.-l,3.), h=l*l; a=a*(1.+s*vec3(-.10,.02,.06)+h*vec3(.045,.012,-.075))+s*vec3(-.002,.003,.006);
  l=lum(a); a=l+(a-l)*1.12; vec2 e=(u-vec2(.47,.5))/vec2(.62,.66); a*=1.-.30*pow(clamp(dot(e,e)-.25,0.,1.2),1.3); gl_FragColor=vec4(a+(fract(sin(dot(gl_FragCoord.xy,vec2(12.99,78.23)))*43758.5)-.5)/255.,1.); }`;   // same grade as env/grade.py
const DUST_V=LIT+`uniform mat4 VP; uniform vec3 eye; uniform float time, high; attribute vec4 seed; varying float b;
void main(){ vec3 p=position+vec3(sin(time*.21*seed.x+seed.y*6.3)*.35+time*.03,sin(time*.17*seed.y+seed.z*6.3)*.30,sin(time*.19*seed.z+seed.x*6.3)*.35); p.x=mod(p.x+12.,24.)-12.; gl_Position=VP*vec4(p,1.);
  float s=(.004+.012*pow(seed.w,3.))*high/max(gl_Position.w,.01); gl_PointSize=clamp(s,1.6,6.); b=min(1.,s/1.6)*(.10+.55*lit(p)+.8*min(1.,shaft(p)))*smoothstep(1.2,3.,distance(p,eye))*(.4+.6*seed.y); }`;
const DUST_F='uniform sampler2D tDepth; uniform vec2 size; varying float b; void main(){ if(gl_FragCoord.z>texture2D(tDepth,gl_FragCoord.xy/size).r)discard; float r=length(gl_PointCoord-.5)*2.; gl_FragColor=vec4(vec3(1.,.93,.74)*b*(1.-smoothstep(.35,1.,r)),1.); }';

const SMOOTH=12;
export const canLive=R=>R.extensions.has('EXT_color_buffer_float')||R.extensions.has('EXT_color_buffer_half_float');
export function live(R,scene,cam,o,waterY){
  const V=a=>new T.Vector3(...a), sun=V(o.sun).normalize(), inv=new T.Matrix4(), VP=new T.Matrix4(), size=new T.Vector2(), u=v=>({value:v});
  const rt=(depth,opt)=>{ const r=new T.WebGLRenderTarget(4,4,{type:T.HalfFloatType,depthBuffer:!!depth,...opt}); if(depth){r.depthTexture=new T.DepthTexture(4,4,T.UnsignedIntType);} return r; };
  const A=rt(1,{samples:4}), shadow=rt(1,{type:T.UnsignedByteType}), air=[rt(),rt()], sum=rt(), all=rt(), g1=[rt(),rt()], g2=[rt(),rt()], every=[A,shadow,...air,sum,all,...g1,...g2];
  const eye=new T.Vector3(), sc=new T.OrthographicCamera(-o.size,o.size,o.size,-o.size,1,220), c=V(o.centre); sc.position.copy(c).addScaledVector(sun,110); sc.lookAt(c); sc.updateMatrixWorld(); sc.updateProjectionMatrix();
  const base={tDepth:u(A.depthTexture),inv:u(inv),eye:u(eye)}, beams=[0,1,2,3].map(i=>new T.Vector4(...(o.beams?.[i]||[0,0,0,1]))), sl={tSun:SUN.tSun,sunM:SUN.sunM,sun:SUN.sun,beam:u(beams)}, time=u(0);
  const tri=new T.BufferGeometry().setAttribute('position',new T.BufferAttribute(new Float32Array([-1,-1,0,3,-1,0,-1,3,0]),3)), full=new T.Mesh(tri), fs=new T.Scene(), none=new T.Camera(); full.frustumCulled=false; fs.add(full);
  const mat=(f,un)=>new T.ShaderMaterial({vertexShader:VS,fragmentShader:f,uniforms:un,depthTest:false,depthWrite:false});
  const M={march:mat(MARCH,{...base,...sl,density:u(o.density),water:u(waterY??-1e4),turn:SUN.turn,VP:u(VP)}),soft:mat(SOFT,{...base,tAir:u(air[0].texture),px:u(new T.Vector2())}),fog:mat(FOG,{...base,tScene:u(A.texture),tAir:u(air[1].texture),px:u(new T.Vector2()),mixIn:u(1)}),ripple:mat(RIPPLE,{...base,t:u(sum.texture),water:u(waterY??-1e4),time}),
    hot:mat(HOT,{t:u(null),px:u(new T.Vector2()),cut:u(0)}),blur:mat(BLUR,{t:u(null),px:u(new T.Vector2())}),grade:mat(GRADE,{t:u(all.texture),g1:u(g1[0].texture),g2:u(g2[0].texture)})};
  M.fog.transparent=true; M.fog.blending=T.CustomBlending; M.fog.blendSrc=T.SrcAlphaFactor; M.fog.blendDst=T.OneMinusSrcAlphaFactor;
  const pass=(m,to)=>{ full.material=m; R.setRenderTarget(to); R.render(fs,none); };
  const n=1500, P=new Float32Array(n*3), S=new Float32Array(n*4).map(()=>Math.random()); for(let i=0;i<n;i++){ const z=2+22*Math.random()**1.2; P.set([(Math.random()-.55)*24,.2+Math.random()*(1.5+z*.35),-z],i*3); }
  const dust=new T.Points(new T.BufferGeometry().setAttribute('position',new T.BufferAttribute(P,3)).setAttribute('seed',new T.BufferAttribute(S,4)),new T.ShaderMaterial({vertexShader:DUST_V,fragmentShader:DUST_F,uniforms:{...sl,tDepth:base.tDepth,VP:u(VP),eye:base.eye,time,high:u(1),size:u(size)},transparent:true,blending:T.AdditiveBlending,depthTest:false,depthWrite:false})), ds=new T.Scene(); dust.frustumCulled=false; ds.add(dust);
  const flat=new T.MeshBasicMaterial({side:T.DoubleSide}); let ready=false, k=0; SUN.sunM.value.multiplyMatrices(sc.projectionMatrix,sc.matrixWorldInverse); SUN.sun.value.copy(sun);
  const glow=(from,[a,b],cut)=>{ const p=M.blur.uniforms, h=M.hot.uniforms; h.t.value=from.texture; h.cut.value=cut; h.px.value.set(1/a.width,1/a.height); pass(M.hot,a); p.t.value=a.texture; p.px.value.set(1/a.width,0); pass(M.blur,b); p.t.value=b.texture; p.px.value.set(0,1/a.height); pass(M.blur,a); };
  return {
    // hide = objects that cast no shadow (water, light-beam sheets)
    render(changed,seconds,hide){      // returns true while it still wants more frames for smooth edges
      const w=R.getDrawingBufferSize(new T.Vector2()), old=R.autoClear; time.value=seconds;
      if(!ready){ ready=true; shadow.setSize(2048,2048); const was=hide.map(h=>h.visible), bg=scene.background; hide.forEach(h=>h.visible=false); scene.overrideMaterial=flat; scene.background=null; R.setRenderTarget(shadow); R.render(scene,sc); scene.overrideMaterial=null; scene.background=bg; hide.forEach((h,i)=>h.visible=was[i]); SUN.tSun.value=shadow.depthTexture; SUN.sunOn.value=1; changed=true; }
      if(!size.equals(w)){ size.copy(w); const s=(r,k)=>r.setSize(Math.max(1,Math.ceil(w.x/k)),Math.max(1,Math.ceil(w.y/k))); s(A,1); s(all,1); s(sum,1); air.forEach(r=>s(r,2)); g1.forEach(r=>s(r,8)); g2.forEach(r=>s(r,32)); for(const m of[M.soft,M.fog])m.uniforms.px.value.set(1/air[0].width,1/air[0].height); changed=true; }
      if(changed)k=0;
      if(k<SMOOTH){   // a still view is redrawn a few times with tiny shifts and averaged: smooth edges, no grain
        if(k){ const h=(b,i)=>{ let f=1,v=0; for(;i;i=Math.floor(i/b)){f/=b; v+=f*(i%b);} return v-.5; }; cam.setViewOffset(w.x,w.y,h(2,k),h(3,k),w.x,w.y); }
        SUN.turn.value=k*.618%1; R.setRenderTarget(A); R.render(scene,cam); eye.setFromMatrixPosition(cam.matrixWorld); VP.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse); inv.copy(VP).invert(); if(k)cam.clearViewOffset();
        dust.material.uniforms.high.value=w.y/Math.tan(cam.fov*Math.PI/360)/2; M.march.uniforms.density.value=o.density*Math.min(1,7/Math.max(1,eye.y)); M.fog.uniforms.mixIn.value=1/(k+1); pass(M.march,air[0]); SUN.turn.value=-1; pass(M.soft,air[1]); R.autoClear=false; pass(M.fog,sum); R.autoClear=old; k++;
      }
      pass(M.ripple,all); R.autoClear=false; R.render(ds,none); R.autoClear=old; glow(all,g1,.62); glow(g1[0],g2,0); pass(M.grade,null); return k<SMOOTH;
    },
    dispose(){ SUN.sunOn.value=0; SUN.tSun.value=null; every.forEach(r=>{r.depthTexture?.dispose(); r.dispose();}); Object.values(M).forEach(m=>m.dispose()); tri.dispose(); dust.geometry.dispose(); dust.material.dispose(); flat.dispose(); }
  };
}
