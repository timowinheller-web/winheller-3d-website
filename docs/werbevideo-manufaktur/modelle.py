"""Wandelt die GLB-Modelle der Website in Netze mit Punktfarben um (für den Schichtaufbau im Film).
Aufruf: blender -b -P modelle.py -- <zielordner>"""
import bpy,sys,os,numpy as np
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));ZIEL=sys.argv[sys.argv.index('--')+1];os.makedirs(ZIEL,exist_ok=True)
for n,datei,hoehe,rz,teilen in(('figur','handwerker-farbe',1.05,0,1),('drache','drache',.80,0,0)):
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=f'{ROOT}/models/{datei}.glb')
    o=[x for x in bpy.data.objects if x.type=='MESH'][0];bpy.context.view_layer.objects.active=o;o.select_set(True)
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM');bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.quads_convert_to_tris()
    if teilen:bpy.ops.mesh.subdivide(number_cuts=1)
    bpy.ops.mesh.quads_convert_to_tris();bpy.ops.object.mode_set(mode='OBJECT')
    me=o.data;nv=len(me.vertices);v=np.zeros(nv*3,'f');me.vertices.foreach_get('co',v);v=v.reshape(-1,3)
    nl=len(me.loops);li=np.zeros(nl,'i');me.loops.foreach_get('vertex_index',li);uv=np.zeros(nl*2,'f');me.uv_layers[0].data.foreach_get('uv',uv);uv=uv.reshape(-1,2)
    f=li.reshape(-1,3);mi=np.zeros(len(f),'i');me.polygons.foreach_get('material_index',mi);lm=np.repeat(mi,3)
    cl=np.zeros((nl,3),'f')
    for k,m in enumerate(me.materials):
        b=m.node_tree.nodes['Principled BSDF'];tn=b.inputs['Base Color'].links[0].from_node;im=tn.image;w,h=im.size;mp=tn.inputs[0].links[0].from_node   # Mapping-Knoten: UV sind gestaucht gespeichert
        sk=np.array(mp.inputs['Scale'].default_value[:2]);vs=np.array(mp.inputs['Location'].default_value[:2])
        px=np.array(im.pixels[:],'f').reshape(h,w,-1)[...,:3];s=lm==k
        q=uv[s]*sk+vs;x=np.clip((q[:,0]%1*w).astype(int),0,w-1);y=np.clip((q[:,1]%1*h).astype(int),0,h-1);c=px[y,x]
        cl[s]=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)   # sRGB -> linear
    c=np.zeros((nv,3));z=np.zeros(nv);np.add.at(c,li,cl);np.add.at(z,li,1);c/=np.maximum(z,1)[:,None]
    a=np.radians(rz);R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]);v=v@R.T
    v-=[(v[:,0].min()+v[:,0].max())/2,(v[:,1].min()+v[:,1].max())/2,v[:,2].min()];v*=hoehe/v[:,2].max()
    np.savez_compressed(f'{ZIEL}/{n}.npz',v=v.astype('f'),f=f,c=c.astype('f'));print(n,nv,len(f),v.min(0),v.max(0))
