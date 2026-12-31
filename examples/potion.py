"""Worked example for shapes.py: a potion bottle with a cork, a gold ring round the neck, a handle, and studs that exist only in the maps.
blender -b --factory-startup --python-exit-code 1 -P potion.py -- outdir"""
import sys
from pathlib import Path   # the nearest installed copy of the skill: in this project first, then in the home folder
sys.path.insert(0,next(str(p) for d in (*Path(__file__).resolve().parents,Path.home()) for p in d.glob(".*/skills/image-to-lowpoly/scripts")))   # .claude, .agents or the folder of another agent
from shapes import *
outdir=sys.argv[sys.argv.index("--")+1]; bpy.ops.wm.read_factory_settings(use_empty=True); P=Prop(limit=400)
GLASS=P.material("glass",(40,120,90),.25); GOLD=P.material("gold",(236,181,84),.3,1); CORK=P.material("cork",(150,104,66),.8)
BODY=[(0,-.40),(.22,-.39),(.36,-.22),(.36,-.02),(.20,.16),(.11,.22),(.11,.36)]                                    # the top stays open: the cork hides it
P.turned("body",GLASS,BODY,sides=16,soft=True)
P.turned("cork",CORK,[(.095,.34),(.10,.46),(0,.46)],sides=8)
P.turned("collar",GOLD,[(.09,.23),(.145,.24),(.145,.30),(.09,.31)],sides=12)
P.tube("handle",GOLD,[(0,.13,.27),(0,.27,.27),(0,.36,.17),(0,.31,.02)],.022,sides=5,steps=5)                      # both ends inside other parts
for i in range(8): P.turned("stud",GOLD,[(.03,-.02),(.03,.004),(0,.018)],round=.008,place=facing((.374*math.cos(i*pi/4),.374*math.sin(i*pi/4),-.12),90,i*45),on="body")
P.finish(outdir,"potion")
