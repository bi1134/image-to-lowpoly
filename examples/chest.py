"""Worked example: a treasure chest with a lid that opens. about 250 triangles.
blender -b --factory-startup --python-exit-code 1 -P chest.py -- detailed.glb outdir"""
import sys,os,bpy,bmesh
from pathlib import Path   # the nearest installed copy of the skill: in this project first, then in the home folder
sys.path.insert(0,next(str(p) for d in (*Path(__file__).resolve().parents,Path.home()) for p in d.glob(".*/skills/image-to-lowpoly/scripts")))   # .claude, .agents or the folder of another agent
from lowpoly import *
src,outdir=sys.argv[sys.argv.index("--")+1:]; high=open_high(src); L=LowPoly()

# numbers were measured on the detailed chest; lid and body split at SEAM
SEAM=-.012; Y0,Y1=.355,.482; BODY,LID=0,1
def arc(half,y): return [(x,y,z) for x,z in half]+[(-x,y,z) for x,z in half[-2::-1]]
frame=[(.453,SEAM),(.456,.085),(.405,.20),(.312,.32),(.165,.415),(0,.445)]
vault=[(.424,SEAM),(.421,.085),(.377,.20),(.275,.32),(.137,.400),(0,.424)]
L.strip(arc(vault,-Y0),arc(vault,Y0),LID,1)
for s in(-1,1):
    a,b,c=arc(frame,s*Y0),arc(frame,s*Y1),arc(vault,s*Y0)
    band=L.strip(*((a,b) if s>0 else (b,a)),LID)
    for i in range(len(a)-1): L.wall([a[i],a[i+1],c[i+1],c[i]] if s>0 else [a[i+1],a[i],c[i],c[i+1]],band[i],LID)
    L.face(b if s<0 else b[::-1],LID)
def plan(z,xf,xw): return [(xf,-Y1,z),(xf,-Y0,z),(xw,-Y0,z),(xw,Y0,z),(xf,Y0,z),(xf,Y1,z),(-xf,Y1,z),(-xf,Y0,z),(-xw,Y0,z),(-xw,-Y0,z),(-xf,-Y0,z),(-xf,-Y1,z)]
lo,hi=plan(-.452,.435,.418),plan(SEAM,.453,.424); sides={}
for i in(0,2,4,5,6,8,10,11):
    j=(i+1)%12; sides[i]=L.face([lo[i],lo[j],hi[j],hi[i]],BODY,2 if i==8 else 0)
for i,like in((1,0),(3,4),(7,6),(9,10)):   # shared edge first: at corner i when the band comes before the wall, else at i+1
    P=[lo[i],lo[i+1],hi[i+1],hi[i]]; L.wall([P[3],P[0],P[1],P[2]] if like<i else [P[1],P[2],P[3],P[0]],sides[like],BODY)
L.face(lo[::-1],BODY,k=.35)   # bottom is rarely seen: fewer pixels
L.boss([(-.103,-.174),(.103,-.174),(.103,SEAM),(-.103,SEAM)],.40,.447,BODY,(2,))
L.boss([(-.103,SEAM),(.103,SEAM),(.103,.093),(.053,.146),(0,.166),(-.053,.146),(-.103,.093)],.38,.450,LID,(0,))
L.boss([(-.046,-.028),(.046,-.028),(.046,.106),(-.046,.106)],.44,.486,LID)
low=L.build(high); mat=bake(high,low,outdir,"chest",comb=45)

# ---- inside faces, added after the bake; they reuse the back wall's wood texture
bm=bmesh.new(); bm.from_mesh(low.data); part=bm.faces.layers.int["part"]; tag=bm.faces.layers.int["tag"]; uv=bm.loops.layers.uv.active
back=next(f for f in bm.faces if f[tag]==2); q={(l.vert.co.y>0,l.vert.co.z>-.2):l[uv].uv.copy() for l in back.loops}
def wuv(s,t): s=.06+.88*s; t=.06+.88*t; return (q[0,0]*(1-s)+q[1,0]*s)*(1-t)+(q[0,1]*(1-s)+q[1,1]*s)*t
def inner(pts,p,st):
    f=bm.faces.new([bm.verts.new(v) for v in pts]); f[part]=p; f.smooth=False
    for l,c in zip(f.loops,st): l[uv].uv=wuv(*c)
Q=[(0,0),(1,0),(1,1),(0,1)]; X,Y,F=.365,.435,-.41
for A,B in(((X,-Y),(X,Y)),((X,Y),(-X,Y)),((-X,Y),(-X,-Y)),((-X,-Y),(X,-Y))): inner([(*B,F),(*A,F),(*A,SEAM),(*B,SEAM)],BODY,Q)
inner([(X,-Y,F),(X,Y,F),(-X,Y,F),(-X,-Y,F)],BODY,Q)
C=[(X,SEAM),(.33,.19),(.13,.355),(-.13,.355),(-.33,.19),(-X,SEAM)]
for i in range(5): inner([(C[i][0],Y,C[i][1]),(C[i][0],-Y,C[i][1]),(C[i+1][0],-Y,C[i+1][1]),(C[i+1][0],Y,C[i+1][1])],LID,Q)
for s in(-1,1):
    P=[(x,s*Y,z) for x,z in C]; P=P if s>0 else P[::-1]; inner(P,LID,[((x/X+1)/2,(z-SEAM)/.37) for x,_,z in P])
def rim(p,xf,xw,up):
    O=plan(SEAM,xf,xw); I=[(X,-Y,SEAM),(X,Y,SEAM),(-X,Y,SEAM),(-X,-Y,SEAM)]
    polys=[[O[0],O[1],O[2],I[0]],[I[0],O[2],O[3],I[1]],[I[1],O[3],O[4],O[5]],[O[5],O[6],I[2],I[1]],[I[2],O[6],O[7],O[8]],[I[2],O[8],O[9],I[3]],[I[3],O[9],O[10],O[11]],[O[11],O[0],I[0],I[3]]]
    for P in polys: P=P if up else P[::-1]; inner(P,p,[((y/Y1+1)/2,(x/xf+1)*.1) for x,y,_ in P])
rim(BODY,.453,.424,True); rim(LID,.453,.424,False)
bm.to_mesh(low.data); bm.free()
export(high,low,mat,outdir,"chest",[("chest_body",None),("chest_lid",(-.418,0,SEAM))])
