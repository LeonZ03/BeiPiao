"""Place the r73 side stand and solve the parking attitude in bike coordinates."""
import math
from mathutils import Vector, Matrix


def park(vehicle):
    # R73 is authored upright, +Y forward. Keep the bracket and upper spring
    # pin fixed. The foot rests flat, instead of touching by just one corner.
    groups = {g.name: [] for g in vehicle.vertex_groups}
    for v in vehicle.data.vertices:
        for g in v.groups:
            if g.weight > .5:
                groups[vehicle.vertex_groups[g.group].name].append(v)
    pivot = Vector((-.145, -.00586, .25374))
    base = Vector((-.227, .022, .009))
    pin1 = Vector((-.178, .023, .220))
    pin2 = Vector((-.217, .028, .108))
    def rotation(angle, axis):
        return Matrix.Rotation(math.radians(angle), 3, axis)

    def bisect(f, lo, hi):
        assert f(lo) * f(hi) <= 0, (lo, hi, f(lo), f(hi))
        negative = f(lo) < 0
        for _ in range(27):
            mid = (lo + hi) / 2
            if (f(mid) < 0) == negative:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    # Estimated parked lean. Fit both actual tyre profiles after simplification.
    lean = 11.0
    roll = rotation(-lean, 'Y')
    def bottom(group, r):
        return min((r @ v.co).z for v in groups[group])
    def level(pitch):
        r = rotation(pitch, 'X') @ roll
        return bottom('Tire_Front', r) - bottom('Tire_Rear', r)
    pitch = bisect(level, -2, 2)
    pose = rotation(pitch, 'X') @ roll
    ground = bottom('Tire_Rear', pose)
    plate = groups['SideStand_Foot']
    offset = min(v.co.z for v in plate) - base.z
    # Swing towards the front and outboard at the original pivot.
    def swing(splay):
        return rotation(13, 'X') @ rotation(splay, 'Y')
    def gap(splay):
        foot = pivot + swing(splay) @ (base - pivot)
        return (pose @ foot).z + offset - ground
    angle = bisect(gap, 0, 36)
    hinge = swing(angle)
    def deploy(p):
        return pivot + hinge @ (p - pivot)
    for name in ['SideStand', 'SideStand_DeployTab', 'SideStand_SpringHook_Lower', 'R70_StandPin_Lower']:
        for v in groups[name]:
            v.co = deploy(v.co)
    for v in plate:
        v.co = deploy(base) + pose.transposed() @ (v.co - base)
    # Reorient the spring about the fixed pin and stretch only along its axis.
    old, new = pin2 - pin1, deploy(pin2) - pin1
    rotate = old.rotation_difference(new)
    for v in groups['R70_StandReturnSpring']:
        p = v.co - pin1
        v.co = pin1 + rotate @ (p + p.project(old) * (new.length / old.length - 1))
    vehicle.data.update()
    contacts = {}
    for name in ['Tire_Front','Tire_Rear','SideStand_Foot']:
        point = min((pose @ v.co for v in groups[name]), key=lambda p: p.z)
        assert abs(point.z - ground) < .00002
        contacts[name] = [point.x, point.y, point.z - ground]
    assert min((pose @ v.co).z for v in vehicle.data.vertices) >= ground - .0002
    return dict(leanLeft=lean, pitch=pitch, standOutward=angle, standForward=13,
                ground=ground, contacts=contacts)
