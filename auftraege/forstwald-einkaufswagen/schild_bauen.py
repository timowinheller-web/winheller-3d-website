import bpy, bmesh, math, zipfile, sys
from mathutils import Vector
OUT='/home/user/winheller-3d-website/auftraege/forstwald-einkaufswagen/'
SVG='/home/user/winheller-3d-website/img/referenzen/forstwald-logo.svg'
PLATE_W,PLATE_H,PLATE_T,RAD=70.0,20.0,2.0,2.5   # mm
LOGO_W,LOGO_T=63.0,0.8
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_curve.svg(filepath=SVG)
curves=[o for o in bpy.data.objects if o.type=='CURVE']
groups={'gruen':[], 'grau':[]}
for o in curves:
    c=o.data.materials[0].diffuse_color
    groups['gruen' if c[1]>c[0]*1.5 else 'grau'].append(o)
    o.data.dimensions='2D'; o.data.fill_mode='BOTH'; o.data.extrude=0.5; o.data.resolution_u=16
def join(objs,name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active; o.name=name
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    return o
parts={k:join(v,k) for k,v in groups.items()}
# gemeinsame Skalierung/Zentrierung
allv=[o.matrix_world@v.co for o in parts.values() for v in o.data.vertices]
mn=Vector((min(v.x for v in allv),min(v.y for v in allv),min(v.z for v in allv)))
mx=Vector((max(v.x for v in allv),max(v.y for v in allv),max(v.z for v in allv)))
s=LOGO_W/(mx.x-mn.x); cx=(mn.x+mx.x)/2; cy=(mn.y+mx.y)/2
for o in parts.values():
    for v in o.data.vertices:
        v.co.x=(v.co.x-cx)*s; v.co.y=(v.co.y-cy)*s
        v.co.z=PLATE_T+(v.co.z-mn.z)/(mx.z-mn.z)*LOGO_T
    bm=bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=0.003)
    bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=1e-4)
    bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if len(e.link_faces)==1],sides=0)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bmesh.ops.triangulate(bm,faces=bm.faces)
    bm.to_mesh(o.data); bm.free()
# Platte
bm=bmesh.new(); pts=[]
for cxs,cys,a0 in [(1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)]:
    for i in range(13):
        a=math.radians(a0+i*7.5)
        pts.append((cxs*(PLATE_W/2-RAD)+RAD*math.cos(a), cys*(PLATE_H/2-RAD)+RAD*math.sin(a)))
vs=[bm.verts.new((x,y,0)) for x,y in pts]
f=bm.faces.new(vs)
r=bmesh.ops.extrude_face_region(bm,geom=[f])
bmesh.ops.translate(bm,verts=[e for e in r['geom'] if isinstance(e,bmesh.types.BMVert)],vec=(0,0,PLATE_T))
bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bmesh.ops.triangulate(bm,faces=bm.faces)
me=bpy.data.meshes.new('platte'); bm.to_mesh(me); bm.free()
pl=bpy.data.objects.new('platte',me); bpy.context.scene.collection.objects.link(pl)
parts['platte']=pl
COL={'platte':'#FFFFFF','gruen':'#003300','grau':'#707871'}
# Prüfung + 3MF
objs_xml='';items=''
for i,(k,o) in enumerate(parts.items(),1):
    bm=bmesh.new(); bm.from_mesh(o.data)
    bad=[e for e in bm.edges if len(e.link_faces)!=2]
    for e in bad[:8]: print('   bad',len(e.link_faces),['%.2f,%.2f,%.2f'%tuple(v.co) for v in e.verts])
    zs=[v.co.z for v in bm.verts]; xs=[v.co.x for v in bm.verts]; ys=[v.co.y for v in bm.verts]
    print(k,'verts',len(bm.verts),'tris',len(bm.faces),'nicht-dichte Kanten',len(bad),'vol %.1f'%bm.calc_volume(),
          'bbox %.1f x %.1f, z %.2f..%.2f'%(max(xs)-min(xs),max(ys)-min(ys),min(zs),max(zs)))
    v=''.join('<vertex x="%.4f" y="%.4f" z="%.4f"/>'%tuple(x.co) for x in bm.verts)
    t=''.join('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(x.index for x in f.verts) for f in bm.faces)
    objs_xml+='<object id="%d" name="%s" type="model" pid="100" pindex="%d"><mesh><vertices>%s</vertices><triangles>%s</triangles></mesh></object>'%(i,k,i-1,v,t)
    items+='<component objectid="%d"/>'%i
    bm.free()
mats=''.join('<base name="%s" displaycolor="%s"/>'%(k,COL[k]) for k in parts)
model=('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="de" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
 '<resources><basematerials id="100">%s</basematerials>%s<object id="10" name="Forstwald-Schild" type="model"><components>%s</components></object></resources>'
 '<build><item objectid="10"/></build></model>')%(mats,objs_xml,items)
with zipfile.ZipFile(OUT+'forstwald-schild-70x20.3mf','w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml','<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    z.writestr('_rels/.rels','<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    z.writestr('3D/3dmodel.model',model)
# Vorschau
for k,o in parts.items():
    m=bpy.data.materials.new(k); h=COL[k].lstrip('#')
    rgb=[ (int(h[j:j+2],16)/255)**2.2 for j in (0,2,4)]
    m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*rgb,1); b.inputs['Roughness'].default_value=0.5
    o.data.materials.clear(); o.data.materials.append(m)
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=48; sc.cycles.device='CPU'; sc.cycles.use_denoising=False
sc.render.resolution_x=1600; sc.render.resolution_y=700
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.75,0.75,0.75,1)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam
cam.location=(0,-70,115); cam.rotation_euler=(math.radians(31),0,0); cam.data.lens=60
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sun.data.energy=3; sun.rotation_euler=(math.radians(50),0,math.radians(30)); sc.collection.objects.link(sun)
sc.render.filepath=OUT+'vorschau.png'; bpy.ops.render.render(write_still=True)
