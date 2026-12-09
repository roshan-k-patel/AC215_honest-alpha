"""Original brand still: separated research and reserved evidence. Blender 4+/5+."""
import bpy, math, random
from mathutils import Vector
from pathlib import Path
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.render.engine='CYCLES'; scene.cycles.samples=48
scene.cycles.use_denoising=True
scene.render.resolution_x=1400; scene.render.resolution_y=1000; scene.render.resolution_percentage=100
scene.world.color=(.22,.25,.3)
def mat(name,color,metal=0,rough=.35,trans=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;p.inputs['Transmission Weight'].default_value=trans;return m
steel=mat('Brushed titanium',(.24,.32,.38),.8,.26)
glass=mat('Optical blue glass',(.36,.64,.77),.12,.13,.8)
white=mat('Porcelain',(.65,.72,.73),.05,.32)
bronze=mat('Warm brass',(.42,.24,.09),.8,.25)
floor=mat('Slate',(.065,.10,.14),.2,.42)
def cube(name,loc,scale,material,bevel=.06):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material)
 mod=o.modifiers.new('Machined edges','BEVEL');mod.width=bevel;mod.segments=4;o.modifiers.new('Normals','WEIGHTED_NORMAL');return o
cube('Ground',(0,0,-.4),(200,200,.2),floor)
for j,y in enumerate([-1.6,0,1.6]):
 cube('Evidence plate',(.3,y,.15+j*.28),(4.8,1.28,.15),glass)
 for x in [-1.9,2.5]:cube('Plate support',(x,y,-.05+j*.14),(.18,1.1,.4+j*.28),steel)
 random.seed(9)
 for i in range(18):
  h=.13+random.random()*.7+.4*math.sin(i*.55)**2
  cube('Evidence specimen',(-1.65+i*.22,y,.28+j*.28+h/2),(.09,.65,h),bronze if j==2 else white,.022)
# Large optical ring: inspecting, not generating, the evidence.
bpy.ops.mesh.primitive_torus_add(major_radius=1.63,minor_radius=.07,major_segments=100,minor_segments=16,location=(.3,.1,2.4),rotation=(math.radians(65),0,math.radians(-12)))
bpy.context.object.data.materials.append(steel)
for name,loc,power,color,size in [('Softbox',(-3,-4,8),1600,(.72,.85,1),6),('Rim',(4,3,6),2200,(1,.76,.47),4),('Fill',(-4,4,3),900,(.5,.72,1),3)]:
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.color=color;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector((0,0,1))-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(8,-10,8));o=bpy.context.object;o.rotation_euler=(Vector((.3,0,.9))-o.location).to_track_quat('-Z','Y').to_euler();o.data.type='ORTHO';o.data.ortho_scale=8.5;scene.camera=o
scene.render.image_settings.file_format='WEBP';scene.render.image_settings.quality=88
scene.render.filepath=str(Path(__file__).resolve().parents[2]/'src/api/api/static/art/evidence.webp')
bpy.ops.render.render(write_still=True)
