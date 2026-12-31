"""Worked example: a closed barrel of 16 boards, about 220 triangles.
blender -b --factory-startup --python-exit-code 1 -P barrel.py -- detailed.glb outdir
Every board is one upright strip, so the grain runs on behind the hoops and the texture seams hide in the gaps between boards."""
import sys,os,math
from pathlib import Path   # the nearest installed copy of the skill: in this project first, then in the home folder
sys.path.insert(0,next(str(p) for d in (*Path(__file__).resolve().parents,Path.home()) for p in d.glob(".*/skills/image-to-lowpoly/scripts")))   # .claude, .agents or the folder of another agent
from lowpoly import *
src,outdir=sys.argv[sys.argv.index("--")+1:]; high=open_high(src); L=LowPoly(); N=16; C=-.004
# height and radius, measured on the detailed barrel; hoops and rivets come from the normal map
SIDE=[(-.476,.431),(-.28,.455),(0,.468),(.22,.458),(.496,.398)]; RIM,LID=.345,.474
at=lambda r,z,i:(C+r*math.cos(2*math.pi*i/N),C+r*math.sin(2*math.pi*i/N),z)
for i in range(N):
    L.strip([at(r,z,i) for z,r in SIDE],[at(r,z,i+1) for z,r in SIDE])
    z,r=SIDE[-1]; top=L.face([at(r,z,i),at(r,z,i+1),at(RIM,z,i+1),at(RIM,z,i)]); L.wall([at(RIM,z,i),at(RIM,z,i+1),at(RIM,LID,i+1),at(RIM,LID,i)],top)
L.face([at(RIM,LID,i) for i in range(N)]); L.face([at(SIDE[0][1],SIDE[0][0],-i) for i in range(N)],k=.3)
low=L.build(high)
for e in low.data.edges:   # upright edges soft, so the side shades round although every board is its own piece
    a,b=(low.data.vertices[v].co for v in e.vertices)
    if abs(a.z-b.z)>.1: e.use_edge_sharp=False
mat=bake(high,low,outdir,"barrel"); export(high,low,mat,outdir,"barrel",[("barrel",None)])
