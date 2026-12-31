import bpy,bmesh,sys,math,json
from mathutils import Matrix,Vector
src,out=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
ms=[o for o in bpy.data.objects if o.type=="MESH"]; info={"objects":len(ms)}
bpy.context.view_layer.update()
P=[o.matrix_world@v.co for o in ms for v in o.data.vertices]
lo=Vector(map(min,zip(*P))); hi=Vector(map(max,zip(*P))); mid=(lo+hi)/2; info["size"]=[round(x,3) for x in hi-lo]
for o in ms:
    b=bmesh.new(); b.from_mesh(o.data); n=len(b.verts); bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-6)
    seen=set(); parts=[]
    for v in b.verts:
        if v in seen: continue
        st=[v]; seen.add(v); c=0
        while st:
            x=st.pop(); c+=1
            for e in x.link_edges:
                y=e.other_vert(x)
                if y not in seen: seen.add(y); st.append(y)
        parts.append(c)
    info[o.name]={"tris":sum(len(f.verts)-2 for f in b.faces),"verts_file":n,"verts_welded":len(b.verts),"open_edges":sum(e.is_boundary for e in b.edges),"bad_edges":sum(len(e.link_faces)>2 for e in b.edges),"parts":len(parts),"biggest":sorted(parts)[-3:],"uv":len(o.data.uv_layers)}; b.free()
info["textures"]=[[i.name,*i.size] for i in bpy.data.images if i.size[0]]
print("INFO",json.dumps(info))
rx=lambda a:Matrix.Rotation(math.radians(a),4,"X"); rz=lambda a:Matrix.Rotation(math.radians(a),4,"Z")
views=[rz(0),rz(90),rz(180),rz(270),rx(90),rx(-90)]; step=(hi-lo).length*1.0
col=bpy.context.scene.collection
for i,R in enumerate(views):
    T=Matrix.Translation(((i%3-1)*step,0,(0.5-i//3)*step))@R@Matrix.Translation(-mid)
    for o in ms:
        d=bpy.data.objects.new(f"v{i}",o.data); col.objects.link(d); d.matrix_world=T@o.matrix_world
for o in ms: o.hide_render=True
s=bpy.context.scene; c=bpy.data.objects.new("c",bpy.data.cameras.new("c")); col.objects.link(c); s.camera=c
c.data.type="ORTHO"; c.data.ortho_scale=step*3; c.location=(0,-20,0); c.rotation_euler=(math.pi/2,0,0)
for r,e in (((50,0,35),3),((60,0,-40),1.5)):
    l=bpy.data.objects.new("l",bpy.data.lights.new("l","SUN")); l.data.energy=e; l.rotation_euler=[math.radians(a) for a in r]; col.objects.link(l)
w=bpy.data.worlds.new("w"); s.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(.45,.45,.47,1)
s.render.engine=next(e for e in("BLENDER_EEVEE","BLENDER_EEVEE_NEXT") if e in s.render.bl_rna.properties["engine"].enum_items.keys())
s.view_settings.view_transform="Standard"; s.render.resolution_x=1500; s.render.resolution_y=1000; s.render.filepath=out; bpy.ops.render.render(write_still=True)
