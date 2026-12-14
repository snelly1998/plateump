# Pose helpers: everything is set in the batter frame (world == armature space; the armature sits at the origin).
import bpy, math
from mathutils import Vector, Matrix, Quaternion, Euler

D = math.pi / 180
def R(yaw=0, side=0, fwd=0):
    """World rotation of a body segment from its rest (upright, facing the plate):
    fwd tips it toward the plate (+X), side tips the top toward the catcher (-Y), yaw turns it to face the pitcher (+Y)."""
    return (Matrix.Rotation(yaw * D, 4, 'Z') @ Matrix.Rotation(side * D, 4, 'X') @ Matrix.Rotation(fwd * D, 4, 'Y'))

def look_quat(direction, up_hint=Vector((0, 0, 1))):
    """Rotation taking +Z (bone rest axis of the bat/ctl bones) to direction."""
    d = Vector(direction).normalized()
    return Vector((0, 0, 1)).rotation_difference(d)

class Poser:
    def __init__(self, ob, rest):
        self.ob = ob; self.P = ob.pose.bones; self.rest = rest
        self.restM = {b.name: b.bone.matrix_local.copy() for b in self.P}
    def upd(self): bpy.context.view_layer.update()
    def set_world(self, name, Mw):
        """Set a pose bone so its armature-space matrix is Mw."""
        pb = self.P[name]; pb.matrix = Mw; self.upd()
    def seg(self, name, rot, loc=None):
        """Orient a torso/head segment by a world rotation from rest; it stays attached to its parent unless loc is given."""
        r0 = self.restM[name]; pb = self.P[name]
        head = Vector(loc) if loc is not None else (pb.parent.matrix @ (pb.parent.bone.matrix_local.inverted() @ r0)).to_translation()
        M = rot @ Matrix(r0.to_3x3()).to_4x4(); M.translation = head
        self.set_world(name, M)
    def ctl(self, name, loc, quat=None):
        r0 = self.restM[name]; q = quat if quat is not None else Quaternion()
        M = q.to_matrix().to_4x4() @ Matrix(r0.to_3x3()).to_4x4(); M.translation = Vector(loc)
        self.set_world(name, M)
    def key(self, frame, names):
        for n in names:
            pb = self.P[n]; pb.keyframe_insert('location', frame=frame); pb.keyframe_insert('rotation_quaternion', frame=frame)
    def wpos(self, name, tail=False):
        pb = self.P[name]; return (pb.tail if tail else pb.head).copy()
