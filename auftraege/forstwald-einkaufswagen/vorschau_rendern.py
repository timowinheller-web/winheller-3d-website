import bpy, numpy as np, math
from mathutils import Vector
D='/home/user/winheller-3d-website/auftraege/forstwald-einkaufswagen/'
COL={'silber':'#B8BCC0','schwarz':'#1A1A1A','gruen':'#0B4A16','weiss':'#FFFFFF','grau':'#707871'}
bpy.ops.wm.read_factory_settings(use_empty=True)
z=np.load(D+'_vorschau.npz'); sc=bpy.context.scene
mats={}
for k,h in COL.items():
    m=bpy.data.materials.new(k); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*[(int(h[j:j+2],16)/255)**2.2 for j in (1,3,5)],1)
    b.inputs['Roughness'].default_value=0.35 if k=='silber' else 0.5
    b.inputs['Metallic'].default_value=0.6 if k=='silber' else 0
    mats[k]=m
for key in sorted(set(n[:-2] for n in z.files)):
    me=bpy.data.meshes.new(key); me.from_pydata(z[key+'_v'].tolist(),[],z[key+'_f'].tolist()); me.update()
    o=bpy.data.objects.new(key,me); sc.collection.objects.link(o); me.materials.append(mats[key.split('_')[1]])
bpy.ops.mesh.primitive_plane_add(size=2000); bpy.context.object.data.materials.append(mats['weiss'])
sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.device='CPU'; sc.cycles.use_denoising=False
sc.render.resolution_x=1400; sc.render.resolution_y=1100
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.9,0.9,0.9,1)
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sun.data.energy=2.5; sun.data.angle=0.3; sun.rotation_euler=(math.radians(45),0,math.radians(60)); sc.collection.objects.link(sun)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=70
def shot(pos,name):
    cam.location=pos; t=Vector((62,0,52)); cam.rotation_euler=(t-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=D+name; bpy.ops.render.render(write_still=True)
shot((330,-190,150),'vorschau-wagen.png')
shot((-230,-300,170),'vorschau-wagen-hinten.png')
