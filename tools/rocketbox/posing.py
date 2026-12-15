import bpy, math
from mathutils import Vector, Matrix, Quaternion
def rot(axis,deg): return Matrix.Rotation(math.radians(deg),3,Vector(axis))
def nrm(v): v=Vector(v); return v.normalized()
def orth(v,a): v=Vector(v); a=nrm(a); return (v-a*v.dot(a)).normalized()
def frame(a,s):
  a=nrm(a); s=orth(s,a); t=a.cross(s); return Matrix((a,s,t)).transposed()
class Poser:
  def __init__(s,arm):
    s.arm=arm; s.A=arm.matrix_world.copy(); s.Ra=s.A.to_3x3().normalized(); s.Rai=s.Ra.inverted()
    s.rest={b.name:(s.A@b.head_local) for b in arm.data.bones}
    s.D={}
  def B(s,n): return 'Bip01 '+n
  def rw(s,n): return s.rest[s.B(n)].copy()
  def head(s,n):  # current posed head, world
    bpy.context.view_layer.update(); return s.A@s.arm.pose.bones[s.B(n)].head
  def set(s,n,Dw,loc=None):
    pb=s.arm.pose.bones[s.B(n)]; b=pb.bone
    Da=s.Rai@Dw@s.Ra
    h=pb.head.copy() if loc is None else s.A.inverted()@Vector(loc)
    if loc is None:
      bpy.context.view_layer.update(); h=pb.head.copy()
    R=Da@b.matrix_local.to_3x3()
    M=R.to_4x4(); M.translation=h; pb.matrix=M; s.D[n]=Dw
    bpy.context.view_layer.update()
  def aim(s,n,child,a1,s0,s1,loc=None):
    a0=s.rw(child)-s.rw(n); Dw=frame(a1,s1)@frame(a0,s0).inverted(); s.set(n,Dw,loc); return Dw
  def ik2(s,root,mid,end,target,pole):
    S=s.head(root); L1=(s.rw(mid)-s.rw(root)).length; L2=(s.rw(end)-s.rw(mid)).length
    d=Vector(target)-S; D=min(d.length,(L1+L2)*.999); u=d.normalized()
    ca=(L1*L1+D*D-L2*L2)/(2*L1*D); sa=math.sqrt(max(0,1-ca*ca))
    p=orth(pole,u); E=S+u*(L1*ca)+p*(L1*sa); W=S+u*D
    return S,E,W
