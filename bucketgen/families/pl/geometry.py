"""PL grading buckets ('utan rör' construction): one parameter-driven geometry for every PL template set.

Unifies toolkit r2's plb_build.py (PL1600) and pl1800_build.py (PL1800). All template-derived numbers come from the
template asset (families/pl/data/<MODEL>.json, extracted once by tools/make_pl_templates.py); every rule value comes from
the resolved spec. Construction order and tolerances follow r2, so a build at the r2 parameters reproduces r2.

Frame during construction: GA side-view coordinates, Y = GA x (towards the back), Z = GA y (up), X = lateral (+ right).
The final frame (exports) has the floor horizontal and the origin at the cutter's front-bottom centre.

Joint rules (Filip, PL1600 2026-11, carried over to PL1800):
  * sides stand on the sweep's inner surface, outer face LEDGE inboard of the sweep edge (corner weld)
  * half-moon: bent from the side plate (R25 punch, Ri = punch for Hardox), flange standing on the sweep with the same ledge
  * sidoslit: in the side plane, inner face flush with the side, proud outside, standing on the cutter
  * roof on the walls' top edges, flush with their outer faces, notched around the sidoslit tops, 90 deg flange
  * Det 5 between the side plates' inner faces; cutter butt to the lip, top flush with the floor's inner surface
"""
import json
import math
import os

import numpy as np
from OCP.gp import gp_Trsf, gp_Ax1, gp_GTrsf, gp_Mat, gp_XYZ, gp_Ax2, gp_Pnt, gp_Dir, gp_Vec
from OCP.BRepBuilderAPI import BRepBuilderAPI_GTransform
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain

from ...geom.cad import (face, prism, common, cut, fuse, halfspace, slab, transform, mirror_x, poly_segs, centroid, bbox,
                         volume)
from ...geom.occ_util import read_step, solids
from ...geom.bend import bent_strip, din6935_k

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')


def wall_angles_ga(spec, a_floor_deg):
    """(plan, lean) in degrees in the GA frame, where the side plane is x = X0 + b*(Y - Yv) + c*(Z - Zv), b = -tan(plan),
    c = tan(lean). wall_ref 'ga' (default; the templates' fit): the spec's angles are those. wall_ref 'floor' (profile
    buckets, round 31): the spec's angles are taken from the floor, as the shop sees the bucket standing on it - lean in
    the section square to the floor, plan seen square to the floor - so plan 0 puts the floor direction in the side plane
    and the whole front edge cuts the same ditch slope."""
    p, l = float(spec['plan_deg']), float(spec['lean_deg'])
    if (spec.get('wall_ref') or 'ga') != 'floor':
        return p, l
    phi = math.radians(a_floor_deg)
    bf, cf = -math.tan(math.radians(p)), math.tan(math.radians(l))
    b = bf * math.cos(phi) - cf * math.sin(phi)          # floor frame (along / square to the floor) -> GA
    c = bf * math.sin(phi) + cf * math.cos(phi)
    return math.degrees(math.atan(-b)), math.degrees(math.atan(c))


def load_template(model):
    with open(os.path.join(DATA, f'{model}.json'), encoding='utf-8') as fh:
        return json.load(fh)


def _A(v):
    return np.asarray(v, float)


def _lines(pts, closed=True):
    out = []
    n = len(pts)
    for i in range(n if closed else n - 1):
        a_, b_ = np.asarray(pts[i], float), np.asarray(pts[(i + 1) % n], float)
        if np.linalg.norm(a_ - b_) > 1e-6:
            out.append(('L', a_, b_))
    return out


def yz(y, z, x=0.0):
    return np.array([x, y, z], float)


def mir(v):
    v = np.array(v, float)
    v[0] = -v[0]
    return v


def unify(s_):
    u_ = ShapeUpgrade_UnifySameDomain(s_, True, True, False)
    u_.Build()
    return u_.Shape()


def xshift(s, dx):
    t_ = gp_Trsf()
    t_.SetTranslation(gp_Vec(dx, 0, 0))
    return transform(s, t_)


KEPS_NOT_OFFERED = ('S30',)          # Filip round 14: keps is not needed below S40


def _no_empty_parts(parts):
    """A plate that comes out empty (an outline that crossed itself for these inputs) would only crash later in the flats:
    say which part and stop (away fuzz)."""
    from ...geom.cad import volume
    from ...registry import SpecError
    empty = [n for n, sh in parts.items() if sh is not None and volume(sh) < 1.0]
    if empty:
        raise SpecError('%s come(s) out empty for these inputs: the outline does not close into a plate. Change the profile '
                        'inputs (radius, floor, roof) or give the part its own dimensions.' % ', '.join(empty))


class PLGeometry:
    """Builds every PL part from a resolved spec. Attributes mirror r2's module globals so the flat routines port 1:1."""

    def __init__(self, spec):
        self.spec = spec
        if spec.get('profile'):                       # Filip 2026-11-27: profile from parameters (presets = input sets)
            from .profile import make_template
            self.tpl = make_template(spec)
        else:
            self.tpl = load_template(spec['template'])
        th = spec['thickness']
        self.T_SWEEP, self.T_SIDE, self.T_SLIT = th['svep'], th['sida'], th['slit']
        self.T_TAK, self.T_TAKF, self.T_SKAR = th['tak'], th['takf'], th['skar']
        self.W_SKAR = spec['skar_w']
        self.T_MONE = self.T_SIDE
        self.LEDGE = spec['ledge']
        tn = list(self.tpl.get('notes') or [])
        self.notes = [n for n in tn if not n.startswith('WARNING: ')]
        self.warnings = [n[len('WARNING: '):] for n in tn if n.startswith('WARNING: ')]
        self._profile()
        self._side_template()
        self._walls()
        self._regions()
        self._svep()
        self._side_and_slit()
        self._halfmoon()
        self._roof_and_det5()
        self._cutter()
        if self.W_CUT < 600.0 and self.LEAN <= 5.0:
            self.warnings.append('A straight-sided PL %.0f wide is below the shop range (600+): check the ears and keps fit '
                                 '(narrow buckets are profile buckets with leaning sides).' % self.W_CUT)
        self._coupler_and_keps()
        self._extras()
        self._assemble()
        _no_empty_parts(self.parts_ga)

    # ------------------------------------------------------------------ sweep profile (mid-surface)
    def _profile(self):
        P = self.tpl['profile']
        self.lip_mid = _A(P['lip_mid'])
        self.a12 = math.radians(P['a_floor_deg'])
        self.uf = np.array([math.cos(self.a12), math.sin(self.a12)])
        self.Lf, self.ARC_C, self.Rm, self.Lb_tpl = P['Lf'], _A(P['C']), P['Rm'], P['Lb']
        self.th0, self.dth = P['th0_deg'], P['dth_deg']
        self.thm, self.th1 = self.th0 + self.dth / 2, self.th0 + self.dth
        self.La = self.Rm * math.radians(self.dth)
        self.nf = np.array([-math.sin(self.a12), math.cos(self.a12)])          # floor interior normal (YZ)
        t = self.T_SWEEP
        self.lip_in = self.lip_mid + self.nf * t / 2
        self.lip_out = self.lip_mid - self.nf * t / 2
        self.Yb_mid = self.ARC_C[0] + self.Rm
        self.Yb_in, self.Yb_out = self.Yb_mid - t / 2, self.Yb_mid + t / 2
        self.V_in = np.array([self.Yb_in, self.lip_in[1] + (self.Yb_in - self.lip_in[0]) * math.tan(self.a12)])
        self.R_in, self.R_out = self.Rm - t / 2, self.Rm + t / 2
        self.T_in, self.T_out = self.arcpt(self.R_in, self.th0), self.arcpt(self.R_out, self.th0)
        self.Bk_in, self.Bk_out = self.arcpt(self.R_in, self.th1), self.arcpt(self.R_out, self.th1)
        self.front_top = self.lip_in - self.W_SKAR * self.uf

    def arcpt(self, R, deg):
        return self.ARC_C + R * np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])

    def prof(self, s):
        """mid-surface point and unit tangent at mid-surface arclength s from the lip"""
        if s <= self.Lf:
            return self.lip_mid + self.uf * s, self.uf
        if s <= self.Lf + self.La:
            th = math.radians(self.th0) + (s - self.Lf) / self.Rm
            return self.ARC_C + self.Rm * np.array([math.cos(th), math.sin(th)]), np.array([-math.sin(th), math.cos(th)])
        p0 = np.array([self.ARC_C[0] + self.Rm, self.ARC_C[1]])
        return p0 + np.array([0, 1.0]) * (s - self.Lf - self.La), np.array([0, 1.0])

    def outer_prof(self, s):
        P_, tng = self.prof(s)
        return P_ + np.array([tng[1], -tng[0]]) * self.T_SWEEP / 2

    def inner_prof(self, s):
        P_, tng = self.prof(s)
        return P_ - np.array([tng[1], -tng[0]]) * self.T_SWEEP / 2

    # ------------------------------------------------------------------ Det 3 template frame
    def _side_template(self):
        sp = self.tpl['side_pts']
        self.A, self.B, self.Cc, self.D, self.Ept = (_A(sp[k]) for k in ('A', 'B', 'Cc', 'D', 'Ept'))
        M = np.array([self.B - self.A, -(self.Cc - self.D)]).T
        tt = np.linalg.solve(M, self.D - self.A)
        self.Vf = self.A + tt[0] * (self.B - self.A)
        self.FA = (self.A - self.Vf) / np.linalg.norm(self.A - self.Vf)
        GA_ = np.array([-self.FA[1], self.FA[0]])
        self.GA_ = -GA_ if GA_ @ (self.D - self.Vf) < 0 else GA_
        self.flat_ang = math.degrees(math.acos(((self.A - self.Vf) @ (self.D - self.Vf)) /
                                               np.linalg.norm(self.A - self.Vf) / np.linalg.norm(self.D - self.Vf)))
        self.tipB = _A(self.tpl['sidoslit']['tipB'])

    def side_planes(self, p):
        b, c, X0 = p
        n = np.array([1.0, -b, -c])
        n /= np.linalg.norm(n)
        return n, np.array([X0, self.V_in[0], self.V_in[1]])

    def Xface(self, p, Y, Z, offset_in=0.0):
        """X of the outer face at (Y, Z); offset_in > 0 moves inward along the normal"""
        b, c, X0 = p
        n, _ = self.side_planes(p)
        return X0 + b * (Y - self.V_in[0]) + c * (Z - self.V_in[1]) - offset_in / n[0]

    def side_frame(self, p):
        """frame in the side plate's INNER face, origin at the virtual corner on the sweep inner surfaces"""
        b, c, X0 = p
        n, _ = self.side_planes(p)
        V = np.array([self.Xface(p, *self.V_in, self.T_SIDE), self.V_in[0], self.V_in[1]])
        dY, dZ = -math.cos(self.a12), -math.sin(self.a12)
        f = np.array([b * dY + c * dZ, dY, dZ])
        f /= np.linalg.norm(f)
        k = np.array([c, 0, 1.0])
        k /= np.linalg.norm(k)
        g = np.cross(n, f)
        g /= np.linalg.norm(g)
        if g @ k < 0:
            g = -g
        return V, f, g, k, n

    def det3_to3d(self, Q, p=None):
        V, f, g, k, n = self.side_frame(self.p if p is None else p)
        q = np.asarray(Q) - self.Vf
        return V + (q @ self.FA) * f + (q @ self.GA_) * g

    def flat3d(self, q):
        return self.det3_to3d(q, self.p)

    # ------------------------------------------------------------------ walls + width rule
    def _walls(self):
        s, w = self.spec, self.tpl['wall']
        self.PLAN, self.LEAN = wall_angles_ga(s, self.tpl['profile']['a_floor_deg'])
        if (s.get('wall_ref') or 'ga') == 'floor':
            self.notes.append('Walls from the floor: plan %.2f° / lean %.2f° as given, GA plan %.2f° / lean %.2f°.'
                              % (s['plan_deg'], s['lean_deg'], self.PLAN, self.LEAN))
        self.b, self.c = -math.tan(math.radians(self.PLAN)), math.tan(math.radians(self.LEAN))
        self.X0_REF = w['X0']
        if abs(self.PLAN - w['plan_deg']) > 1e-9 or abs(self.LEAN - w['lean_deg']) > 1e-9:
            self.notes.append('Wall plan %.2f° / lean %.2f° differ from the template fit (%.2f° / %.2f°): walls rotated about '
                              'the virtual floor corner; no re-fit.' % (self.PLAN, self.LEAN, w['plan_deg'], w['lean_deg']))
        defn, val = s['width_def'], s['width']
        f_at = self.width_funcs()
        if val is None:
            self.DX = 0.0
        else:
            self.DX = (val - f_at[defn](self.X0_REF)) / 2           # every width is 2 * (X0 + const)
        self.p = (self.b, self.c, self.X0_REF + self.DX)
        self.W_CUT = f_at['cutting'](self.p[2])
        self.CLEAR_TIPS = f_at['clear_tips'](self.p[2])
        self.CLEAR_LIP = f_at['clear_lip'](self.p[2])
        self.FC = _A(self.tpl['facet']['FC']) + np.array([self.DX, 0, 0])
        self.FN = _A(self.tpl['facet']['FN'])
        self.n_out, self.Pout = self.side_planes(self.p)
        self.P_inR = self.Pout - self.T_SIDE * self.n_out

    def width_funcs(self):
        b, c = self.b, self.c
        return {
            'cutting': lambda X0: 2 * self.Xface((b, c, X0), *self.front_top, offset_in=self.T_SIDE - self.T_SLIT),
            'clear_tips': lambda X0: 2 * self.det3_to3d(self.tipB, (b, c, X0))[0],
            'clear_lip': lambda X0: 2 * self.Xface((b, c, X0), *self.lip_in, self.T_SIDE),
        }

    # ------------------------------------------------------------------ helpers
    def wall_reach(self, segs2d, margin=100.0):
        """Half-length a yz-prism of this section needs for the outer wall planes to trim both its ends: the largest X of
        the right wall's outer plane over the section's points, plus a margin (arcs bulge a little past their points).
        On a steep profilskopa the walls stand far outside the cutting width at roof height (2026-12-04: PROFIL_S45's
        roof was extruded to 550 while its walls stood at 691-824, so its ends stayed square and open)."""
        P, n = self.Pout, self.n_out
        if abs(n[0]) < 1e-9:
            return None
        pts = [p for s in segs2d for p in (s[1:3] if s[0] == 'L' else s[1:4])]
        return max(P[0] - ((y - P[1]) * n[1] + (z - P[2]) * n[2]) / n[0] for y, z in pts) + margin

    @staticmethod
    def require_trimmed(name, solid, half):
        """The wall planes must have cut both ends of a prism extruded to +-half: if the part still reaches the ends of
        its extrusion, they never met it and its end is square and open (stops the build rather than a gap in the cut
        files)."""
        b0, b1 = bbox(solid)
        if b1[0] > half - 0.5 or b0[0] < -half + 0.5:
            raise ValueError('%s does not reach the side walls (extruded to +-%.0f mm, the walls stand further out): '
                             'internal limit, report it with the inputs.' % (name, half))

    def yz_prism(self, segs2d, x0, x1):
        segs = []
        for s in segs2d:
            if s[0] == 'L':
                segs.append(('L', yz(*s[1], x=x0), yz(*s[2], x=x0)))
            else:
                segs.append(('A', yz(*s[1], x=x0), yz(*s[2], x=x0), yz(*s[3], x=x0)))
        return prism(face(segs), (x1 - x0, 0, 0))

    def facet_X(self, Y, Z):
        FC, FN = self.FC, self.FN
        return FC[0] - (FN[1] * (Y - FC[1]) + FN[2] * (Z - FC[2])) / FN[0]

    # ------------------------------------------------------------------ roof lines, sweep top, regions
    def _regions(self):
        Dp = self.det3_to3d(self.D)
        Ep = self.det3_to3d(self.Ept)
        d = (Ep - Dp)[1:]
        d /= np.linalg.norm(d)
        nu = np.array([d[1], -d[0]])
        if nu[1] < 0:
            nu = -nu
        self.Dp, self.d, self.nu, self.ub = Dp, d, nu, -d
        self.RB_bot = Dp[1:] + d * ((self.Yb_out - Dp[1]) / d[0])
        self.RB_top = self.RB_bot + self.T_TAK * nu
        rule = self.tpl['profile']['back_rule']
        self.Z_TOP_TEMPLATE = self.ARC_C[1] + self.Lb_tpl
        if rule == 'roof_underside':          # sweep back trimmed to the roof underside (Filip, PL1800)
            # the square-cut top end stands under the roof at both corners (the roof rests on the higher one, a weld
            # wedge under the other). Cut where the roof crossed the plate's mid-plane, one corner went into the roof by
            # t/2 tan(roof angle): 0.07 mm on the PL presets, 0.7 mm on PROFIL_S30's 13.6 deg (a 0.35 mm-thick overlap,
            # over the clash check's sliver limit; round 45)
            z_at = lambda y_: float(self.RB_bot[1] + (y_ - self.RB_bot[0]) * d[1] / d[0])
            self.Z_TOP = min(z_at(self.Yb_in), z_at(self.Yb_out))
        else:
            self.Z_TOP = self.Z_TOP_TEMPLATE
        self.top_in, self.top_out = np.array([self.Yb_in, self.Z_TOP]), np.array([self.Yb_out, self.Z_TOP])
        self.Lb = self.Z_TOP - self.ARC_C[1]
        self.L_SW = self.Lf + self.La + self.Lb
        bend = self.spec['bend']['roof']
        self.RI, self.KF = bend['ri'], bend['k']
        rf = self.tpl['roof']
        self.T_TPL = rf['t_template']
        # profile.scale (the shop's % variants) also scales the roof flange and Det 5's legs (sweep 2026-11-28: on an
        # S30-size bucket at scale 0.5 the template's full-size Det 5 reached into the svep)
        self.PSCALE = float((self.spec.get('profile') or {}).get('scale') or 1.0)
        # roof.box (round 48): the roof box (flange and Det 5's legs) on its own scale - a profilskopa built from absolute
        # lengths (scale empty) had the PL1600's full-size box, a closed pocket SRF's tube does not have
        self.BOX = float((self.spec.get('roof') or {}).get('box') or self.PSCALE)
        self.L_MAIN = rf['main'] + self.bd(90, self.T_TPL) / 2       # template lengths kept as outer-mould-line lengths
        fl_scale = 1.0 if (self.spec.get('roof') or {}).get('flange') is not None else self.BOX   # a given flange is absolute
        self.L_FL = rf['flange'] * fl_scale + self.bd(90, self.T_TPL) / 2
        self.P0 = self.RB_top + d * self.L_MAIN
        self.below_Dline = halfspace(yz(*self.RB_bot), np.array([0, -nu[0], -nu[1]]))
        uf = self.uf

        def interior(lip, T_, R, Bk, top):
            F0 = lip - 3000 * uf
            Yfar = F0[0] - 1500
            segs = _lines([F0, T_], False) + [('A', T_, self.arcpt(R, self.thm), Bk)] + \
                _lines([Bk, top, top + [0, 3000], [Yfar, top[1] + 3000], [Yfar, F0[1]], F0], False)
            return self.yz_prism(segs, -3000, 3000)
        self.IN_inner = interior(self.lip_in, self.T_in, self.R_in, self.Bk_in, self.top_in)
        Pout, n_out, P_inR = self.Pout, self.n_out, self.P_inR
        self.inside_out_R, self.inside_out_L = halfspace(Pout, -n_out), halfspace(mir(Pout), -mir(n_out))
        self.inside_in_R, self.inside_in_L = halfspace(P_inR, -n_out), halfspace(mir(P_inR), -mir(n_out))
        P_ledge = Pout + self.LEDGE * n_out
        self.inside_ledge_R, self.inside_ledge_L = halfspace(P_ledge, -n_out), halfspace(mir(P_ledge), -mir(n_out))
        self.facetkeep_R, self.facetkeep_L = halfspace(self.FC, self.FN), halfspace(mir(self.FC), mir(self.FN))
        self.XB = 0.5 * self.W_CUT + 700.0                          # prism half-extent; trimmed by the wall half-spaces

    def bd(self, angle_deg, t):
        a_ = math.radians(angle_deg)
        return 2 * (self.RI + t) * math.tan(a_ / 2) - a_ * (self.RI + self.KF * t)

    @property
    def halfmoon(self):
        return self.spec['side']['construction'] in ('bent_halfmoon', 'welded_halfmoon')

    # ------------------------------------------------------------------ 01 Svep
    def _svep(self):
        L = _lines
        prof_segs = L([self.lip_in, self.T_in], False) + [('A', self.T_in, self.arcpt(self.R_in, self.thm), self.Bk_in)] + \
            L([self.Bk_in, self.top_in, self.top_out, self.Bk_out], False) + \
            [('A', self.Bk_out, self.arcpt(self.R_out, self.thm), self.T_out)] + L([self.T_out, self.lip_out, self.lip_in], False)
        self.XB = max(self.XB, self.wall_reach(prof_segs) or 0.0)       # past the walls (the ribs use it too)
        svep = self.yz_prism(prof_segs, -self.XB, self.XB)
        keep = [self.inside_ledge_R, self.inside_ledge_L]
        if self.halfmoon:
            keep += [self.facetkeep_R, self.facetkeep_L]
        for h in keep:
            svep = common(svep, h)
        self.require_trimmed('01 Svep', svep, self.XB)
        self.svep = svep

    # ------------------------------------------------------------------ 03 Sida (front edge) + 06 Sidoslit
    def _side_and_slit(self):
        sf = self.tpl['side_front']
        segs = [[s[0]] + [_A(q) for q in s[1:]] for s in sf['segs']]
        A = self.A
        first_end = segs[0][-1] if segs[0][0] == 'L' else segs[0][1]
        A_ext = A + (A - first_end) / np.linalg.norm(A - first_end) * sf['ext_start']
        last = segs[-1][-1]
        prev = segs[-1][-2]
        E_ext = last + (last - prev) / np.linalg.norm(last - prev) * sf['ext_end']
        front2d = [('L', A_ext, A)] + [tuple(s) for s in segs] + [('L', last, E_ext)]
        f3 = self.flat3d
        butt_back = [(s[0],) + tuple(f3(q) for q in s[1:]) for s in front2d] + \
            [('L', f3(E_ext), f3(E_ext + [2500, 0])), ('L', f3(E_ext + [2500, 0]), f3(A_ext + [2500, 0])),
             ('L', f3(A_ext + [2500, 0]), f3(A_ext))]
        self.front2d, self.butt_back = front2d, butt_back
        n_out = self.n_out
        tr = gp_Trsf()
        tr.SetTranslation(gp_Vec(*(-20 * n_out)))
        self.behind_butt = transform(prism(face(butt_back), 60 * n_out), tr)
        trD = gp_Trsf()
        trD.SetTranslation(gp_Vec(*(-500 * n_out)))
        self.behind_butt_deep = transform(prism(face(butt_back), 560 * n_out), trD)
        # sidoslit
        ss = self.tpl['sidoslit']
        if ss['kind'] == 'segs':
            slit_f = face([(s[0],) + tuple(f3(_A(q)) for q in s[1:]) for s in ss['segs']])
        else:
            slit_f = face(poly_segs([f3(_A(q)) for q in ss['pts']]))
        tr2 = gp_Trsf()
        tr2.SetTranslation(gp_Vec(*(-2 * n_out)))
        self.sidoslit = common(transform(prism(slit_f, (self.T_SLIT + 4) * n_out), tr2), slab(self.P_inR, n_out, 0, self.T_SLIT))

    # ------------------------------------------------------------------ 03 Sida med bockad halvmåne / welded / plain
    def _halfmoon(self):
        n_out, FN, FC, P_inR = self.n_out, self.FN, self.FC, self.P_inR
        T_SIDE = self.T_SIDE
        self.M_out = FC + self.LEDGE * FN
        self.M_in = FC + (self.LEDGE + self.T_MONE) * FN                 # flange outer / inner face planes (normal FN)
        self.nf_out = nf_out = -FN
        lvec = np.cross(n_out, FN)
        self.lvec = lvec = lvec / np.linalg.norm(lvec)                 # bend axis direction
        self.theta_b = math.acos(float(np.clip(n_out @ nf_out, -1, 1)))
        hm = self.spec['bend']['halfmoon']
        self.RI_B = RI_B = hm['ri']
        self.KF_B = hm['k'] if hm.get('k') is not None else din6935_k(RI_B, T_SIDE)
        Cb = np.linalg.solve(np.array([n_out, nf_out, lvec]), np.array([n_out @ P_inR - RI_B, nf_out @ self.M_in - RI_B, lvec @ P_inR]))
        self.Cb = Cb
        self.Ts_i, self.Tf_i = Cb + RI_B * n_out, Cb + RI_B * nf_out
        self.Ts_o, self.Tf_o = Cb + (RI_B + T_SIDE) * n_out, Cb + (RI_B + T_SIDE) * nf_out
        g_s = np.cross(lvec, n_out)
        g_s /= np.linalg.norm(g_s)
        self.g_s = -g_s if g_s @ FN < 0 else g_s
        g_f = np.cross(lvec, FN)
        g_f /= np.linalg.norm(g_f)
        self.g_f = -g_f if g_f @ n_out > 0 else g_f
        self.bis = bis = (n_out + nf_out) / np.linalg.norm(n_out + nf_out)
        LB = 1600.0
        g_f = self.g_f
        bprof = [('A', self.Ts_i, Cb + RI_B * bis, self.Tf_i), ('L', self.Tf_i, self.Tf_i + LB * g_f),
                 ('L', self.Tf_i + LB * g_f, self.Tf_o + LB * g_f), ('L', self.Tf_o + LB * g_f, self.Tf_o),
                 ('A', self.Tf_o, Cb + (RI_B + T_SIDE) * bis, self.Ts_o), ('L', self.Ts_o, self.Ts_i)]
        trL = gp_Trsf()
        trL.SetTranslation(gp_Vec(*(-2000.0 * lvec)))
        bendfl = transform(prism(face(bprof), 4000.0 * lvec), trL)
        side_up = slab(self.Pout, -n_out, 0, T_SIDE)
        for h_ in (self.IN_inner, self.below_Dline, self.behind_butt, halfspace(self.Ts_i, self.g_s)):
            side_up = common(side_up, h_)
        for h_ in (self.IN_inner, self.below_Dline, self.behind_butt_deep):
            bendfl = common(bendfl, h_)
        self.sidab = fuse(side_up, bendfl)
        # welded equivalents under the same rule
        sida_w = slab(self.Pout, -n_out, 0, T_SIDE)
        for h_ in (self.IN_inner, self.below_Dline, self.behind_butt, halfspace(self.M_in, FN)):
            sida_w = common(sida_w, h_)
        self.sida_w = sida_w
        mone_w = common(common(common(halfspace(self.M_out, FN), halfspace(self.M_in, -FN)), self.IN_inner), self.inside_out_R)
        self.mone_w = common(mone_w, self.behind_butt_deep)
        if self.LEAN > 5.0:
            # a steep side meets the welded half-moon at an angle: its edges on the svep and on the side would be bevelled,
            # which a flat plasma cut cannot make (Fusion mock 1.5 mm off at 27 deg, away fuzz): the largest square-edged
            # plate inside it, as the VA plates (geom.flats.square_edged)
            from ...geom.flats import square_edged
            self.mone_w = square_edged(self.mone_w, self.M_out, self.M_in, FN)
        # plain side (no half-moon): stands on the sweep along the whole curve
        sida_p = slab(self.Pout, -n_out, 0, T_SIDE)
        for h_ in (self.IN_inner, self.below_Dline, self.behind_butt):
            sida_p = common(sida_p, h_)
        self.sida_plain = sida_p

    # ------------------------------------------------------------------ 02 Tak + 05 Takförstärkning
    def _roof_and_det5(self):
        P0, nu, d, ub, RI = self.P0, self.nu, self.d, self.ub, self.RI
        T_TAK, T_TAKF = self.T_TAK, self.T_TAKF
        self.CR = CR = P0 - (RI + T_TAK) * nu - (RI + T_TAK) * d
        b45 = (nu + d) / np.linalg.norm(nu + d)
        T_top, T_fo = P0 - (RI + T_TAK) * d, P0 - (RI + T_TAK) * nu       # outer tangents (roof top / flange front)
        T_fi, T_bi = CR + RI * d, CR + RI * nu                           # inner tangents (flange back / roof underside)
        L = _lines
        roof_segs = L([self.RB_top, T_top], False) + [('A', T_top, CR + (RI + T_TAK) * b45, T_fo)] + \
            L([T_fo, P0 - self.L_FL * nu, P0 - self.L_FL * nu + T_TAK * ub, T_fi], False) + [('A', T_fi, CR + RI * b45, T_bi)] + \
            L([T_bi, self.RB_top - T_TAK * nu, self.RB_top], False)
        XR = max(0.5 * self.W_CUT + 400.0, self.wall_reach(roof_segs) or 0.0)     # past the walls, which trim it
        tak = self.yz_prism(roof_segs, -XR, XR)
        for h_ in (self.inside_out_R, self.inside_out_L):
            tak = common(tak, h_)
        self.require_trimmed('02 Tak', tak, XR)
        self.tak = cut(cut(tak, self.sidoslit), mirror_x(self.sidoslit))
        self.ROOF_SLOTS = self.roof_slot_loops()
        for lp in self.ROOF_SLOTS:                           # round 49: SRF's roof slots, cut square through the plate
            pts = [self.roof_top3(x, u) + 1.0 * self.nu3 for x, u in lp]
            self.tak = cut(self.tak, prism(face(poly_segs(pts)), tuple(-(self.T_TAK + 2.0) * self.nu3)))
        d5 = self.tpl['det5']
        self.DET5_DEG = DEG = self.spec['det5_deg']
        self.det5_legs = (d5['leg_hi'] * self.BOX, d5['leg_lo'] * self.BOX)

        def leg_mid(flat):                       # template flat leg (to the bend line, drawn for t_template) -> mid-line leg
            return flat + self.bd(DEG, d5['t_template']) / 2 - (T_TAKF / 2) * math.tan(math.radians(DEG / 2))
        self.L1, self.L2 = L1, L2 = leg_mid(self.det5_legs[0]), leg_mid(self.det5_legs[1])
        # Filip round 26: Det 5 is trimmed by hand at assembly today; the model places the square-cut plate by contact
        # (geom.bend.contact_strip, as the tandskopa stiffener) so it fits as cut. The flat (the template's legs) is unchanged.
        from ...geom.bend import contact_strip
        P_ol = P0 - self.L_FL * nu                                          # the flange's outer lower corner
        lo, hi = d5['th1_bracket_deg']
        cs = contact_strip(P_ol, ub, nu, T_TAK, T_TAKF, L1, L2, DEG, self.RB_top - T_TAK * nu, lo, hi)
        if cs is None:
            raise ValueError('Det 5: legs %.1f / %.1f at %g deg cannot reach the roof underside' % (L1, L2, DEG))
        self.th1 = th1 = cs['th1']
        self.Q1, self.Q2, self.Q3, self.s1_, self.s2 = cs['S'], cs['V'], cs['E'], cs['s1'], cs['s2']
        self.DET5_FIT = dict(flange_gap=cs['flange_gap'], roof_angle=cs['roof_angle'], roof_wedge=cs['roof_wedge'], t_end=L2)
        takf_segs, self.C5 = bent_strip(self.Q1, self.s1_, L1, self.Q3, self.s2, T_TAKF, RI, ext_end=0.0)
        X5 = max(XR, self.wall_reach(takf_segs) or 0.0)
        takf = self.yz_prism(takf_segs, -X5, X5)
        self.below_roof_bot = halfspace(yz(*(self.RB_top - T_TAK * nu)), np.array([0, -nu[0], -nu[1]]))
        for h_ in (self.inside_in_R, self.inside_in_L):
            takf = common(takf, h_)
        self.require_trimmed('05 Takförstärkning', takf, X5)
        over = volume(common(takf, self.tak))
        if over > 1.0:
            self.warnings.append('Det 5 overlaps the roof by %.0f mm3: check its placement.' % over)
        self.takf = takf
        self.notes.append('Det 5 placed by contact so it fits as cut (Filip round 26): the flange rests on the short leg '
                          '(%.1f mm gap at the other flange corner), the long leg meets the roof at %.1f deg with its end '
                          'corner touching and a %.1f mm weld wedge; first leg %.1f deg from the roof line.'
                          % (cs['flange_gap'], cs['roof_angle'], cs['roof_wedge'], math.degrees(th1)))

    # ------------------------------------------------------------------ 07 Skär
    def _cutter(self):
        nf = self.nf
        self.skar = self.yz_prism(_lines([self.lip_in, self.front_top, self.front_top - self.T_SKAR * nf, self.lip_in - self.T_SKAR * nf]),
                                  -self.W_CUT / 2, self.W_CUT / 2)
        # the skär crosses the sidoslit; on the template's 3 deg lean the cut is square within 0.5 cm3, on a steeper
        # (conical) side it would be a bevel a flat-cut plate cannot have: cut it square through the plate instead
        from ...geom.cad import square_cut
        from ...geom.cad import square_cut_swept
        self.sidoslit, ov = square_cut_swept(self.sidoslit, self.svep, self.P_inR, self.n_out, self.T_SLIT)
        if ov >= 500.0:
            self.notes.append('Sidoslit cut square along the svep (the %.1f deg side would let a plain cut overlap the svep '
                              'by %.1f cm3): straight plasma edge, weld gap on the outer face.' % (self.LEAN, ov / 1000.0))
        sq, extra = square_cut(self.sidoslit, self.skar, self.P_inR, self.n_out, self.T_SLIT)
        # the plan taper (10.5 deg) already bevels the cut 2-3 mm on every preset, as on r2/r3 and the shop's buckets; the
        # square cut is for sides leaning further than the templates' 3 deg (conical / profile buckets, away work)
        if self.LEAN > 5.0 and extra > 0.0:
            self.sidoslit = sq
            self.notes.append('Sidoslit cut square to its faces round the skär (%.1f cm3 more than the bevel a %.1f deg side '
                              'would give; plasma-cut plates have square edges).' % (extra / 1000.0, self.LEAN))
        else:
            self.sidoslit = cut(self.sidoslit, self.skar)
        if self.tpl['sidoslit'].get('cutter'):
            # Filip round 49 ("match SRF's drawing"): the cutter's tip cut level across its thickness at the outer top
            # corner's height (the drawn tip height): the square-cut plate's inner corner, t sin(lean) higher, comes off.
            # The flat stays the square plasma outline of the outer face; the shop bevels or grinds that corner
            from ...geom.occ_util import vertices
            up = np.array([0.0, self.nf[0], self.nf[1]])                   # square to the floor (the output frame's z)
            outer = [v for v in vertices(self.sidoslit)
                     if abs(float((v - self.P_inR) @ self.n_out) - self.T_SLIT) < 0.05]
            if not outer:
                raise ValueError('cutter: its outer face was not found to cut the tip level (internal limit, report it with '
                                 'the inputs)')
            top = max(outer, key=lambda v: float(v @ up))
            # lean_deg is the lean from the floor here: the cutter needs wall_ref floor (every cutter preset has it)
            self.sidoslit = common(self.sidoslit, halfspace(top, -up))
            self.CUTTER_BEVEL_DEG = 90.0 - float(self.spec['lean_deg'])
        self.SLIT_TIP_BEHIND_FRONT = float((self.det3_to3d(self.tipB)[1:] - self.front_top) @ self.uf)

    # ------------------------------------------------------------------ 08 öron, 09 keps, 10 stag
    def class_number(self):
        """The coupler class as a number (S45 -> 45; S30/180 -> 30); a pin-on bucket by its pin diameter."""
        cp = self.spec['coupler']
        t = cp['type']
        if t == 'S_GRIND':
            return int(''.join(c for c in str(cp.get('size') or 'S45').split('/')[0] if c.isdigit()) or 45)
        if t == 'PIN_ON':
            return int(float(cp.get('pin_d') or 0))
        digits = ''.join(c for c in t.split('_')[0] if c.isdigit())
        return int(digits or 0)

    def _coupler_and_keps(self):
        from .keps import build_keps, V2
        cp = self.spec['coupler']
        nu, ub, P0 = self.nu, self.ub, self.P0
        K = solids(read_step(os.path.join(DATA, 'keps_v2.step')))   # 0,3 outer gussets; 1,2 ear gussets; 4,5 end plates; 6,7 ears; 8 keps
        self.K = K
        e_x = np.array([0, -nu[0], -nu[1]])
        e_y = np.array([0, ub[0], ub[1]])
        e_z = np.array([1.0, 0, 0])
        o_ = yz(*P0) - 5 * e_x - 83 * e_y - 192.5 * e_z               # V2 frame anchored at the roof's front-top corner
        TS = gp_Trsf()
        TS.SetValues(e_x[0], e_y[0], e_z[0], o_[0], e_x[1], e_y[1], e_z[1], o_[1], e_x[2], e_y[2], e_z[2], o_[2])
        self.TS, self.e_x, self.e_y, self.e_z, self.o_ = TS, e_x, e_y, e_z, o_
        att = o_ + 25.0 * e_x + 85.0 * e_y + 192.5 * e_z              # keps attachment at the box front (V2 point)
        self.L_KEPS = 2 * self.Xface(self.p, att[1], att[2]) - self.spec['keps']['len_clearance']
        self.coupler = cp['type']
        if cp['type'] == 'S60_V2':
            self._s60_v2(K, TS)
        elif cp['type'] == 'S70_P1800':
            self._s70_p1800(K, TS)
        elif cp['type'] in ('S_GRIND', 'PIN_ON'):
            self._s_grind()
        else:
            raise ValueError('PL: coupler %r has no builder yet' % cp['type'])
        if cp['type'] not in ('S_GRIND', 'PIN_ON'):                  # the S plates were fitted in _s_grind (round 35)
            self._trim_ear_tails(yz(*P0), np.array([0.0, *ub]))
        self._ear_on_roof(yz(*P0), np.array([0.0, *ub]))
        kp = self.spec['keps']
        self.TS_KEPS, self.keps_taper = TS, self.stag_outer_local
        on = kp.get('enabled', True)
        if on and cp['type'] == 'PIN_ON':
            self.notes.append('Pin-on bucket: no keps (it belongs to the S coupler).')
            on = False
        if on and cp['type'] == 'S_GRIND':
            if self.coupler_std['size'].split('/')[0] in KEPS_NOT_OFFERED:
                self.warnings.append('Keps is not offered below S40 (Filip round 14): built without it.')
                on = False
            else:
                self._keps_frame_level()
        self._keps_plate()
        if on:
            if kp.get('method', 'rule') == 'v2_scaled':        # r2 behaviour, kept only for regression diagnostics
                kf = self.L_KEPS / V2['length']
                if abs(kf - 1) > 1e-4:
                    g_ = gp_GTrsf()
                    g_.SetVectorialPart(gp_Mat(1, 0, 0, 0, 1, 0, 0, 0, kf))
                    g_.SetTranslationPart(gp_XYZ(0, 0, 192.5 * (1 - kf)))
                    keps = transform(BRepBuilderAPI_GTransform(K[8], g_, True).Shape(), TS)
                else:
                    keps = transform(K[8], TS)
                self.keps_info = dict(method='v2_scaled', scale=kf)
                self.warnings.append('Keps built by the legacy r2 method (V2 STEP scaled along its length).')
            else:
                keps, self.keps_info = build_keps(self, K)
            self.keps_rule = keps                              # before the ear/roof/sidoslit cuts (the flat needs both)
            for e_ in self.ears:
                keps = cut(keps, e_)
            keps = cut(keps, self.tak)
            # notched around the sidoslit tops (r3 PL1800 behaviour, applied to every model; removes r2's
            # 0.08 cm3 keps/sidoslit contact sliver on PL1600)
            self.keps = cut(cut(keps, self.sidoslit), mirror_x(self.sidoslit))
        else:
            self.keps, self.keps_info = None, dict(method='none')
            if self.gussets:                                   # the stags brace the keps to the roof: none without it
                self.notes.append('No keps: its %d stags left out too (they brace the keps; 2026-12-04 sweep: built '
                                  'without it, one stood 78 mm off the roof).' % len(self.gussets))
                self.gussets, self.gusset_flat_src = [], {}

    def _keps_plate(self):
        """Keps thickness, section reference and bend tooling. keps.t empty: by class (library couplers.json ear_classes
        'keps_t': S40 6 S355, Filip round 25), else V2's 10. A class thickness other than V2's brings the class's tooling
        ('keps_bend'): a preset's keps.bend is a t10 pair. The plain-ear keps keeps leg 1's upper face (the ears' seat)."""
        from ...registry import _lib
        kp = self.spec['keps']
        std = getattr(self, 'coupler_std', None)
        cls = std['size'].split('/')[0] if (std and self.coupler == 'S_GRIND') else None
        ec = (_lib('couplers.json')['ear_classes'].get(cls) or {}) if cls else {}
        t_in = kp.get('t')
        self.KEPS_T = float(t_in if t_in is not None else ec.get('keps_t', 10.0))
        self.KEPS_KEEP = 'inner' if getattr(self, 'keps_level', False) else 'outer'
        self.KEPS_BEND = dict(kp.get('bend') or {})
        if t_in is None and ec.get('keps_bend') and abs(self.KEPS_T - 10.0) > 1e-9:
            self.KEPS_BEND = dict(ec['keps_bend'])
            if kp.get('enabled', True):
                self.notes.append('Keps t%g by the %s class (Filip round 25), bent %s/%s with Ri %g, K %g (%s).'
                                  % (self.KEPS_T, cls, self.KEPS_BEND['punch'], self.KEPS_BEND['die'], self.KEPS_BEND['ri'],
                                     self.KEPS_BEND['k'], self.KEPS_BEND.get('status', 'provisional')))

    def _trim_ear_tails(self, origin, along, margin=10.0):
        """Filip round 27: an ear plate never goes past the roof's back end. Where only its load-spreading tail does (behind
        the rear pin's boss), the tail is cut `margin` before the rear, square across the plate. Where the rear pin's boss
        itself would be cut, nothing is trimmed and the warning stands: the bucket must grow (PL1800, round 27)."""
        from OCP.BRepAdaptor import BRepAdaptor_Surface
        from OCP.GeomAbs import GeomAbs_Cylinder
        from OCP.TopAbs import TopAbs_FACE
        from OCP.TopExp import TopExp_Explorer
        from OCP.TopoDS import TopoDS
        from ...geom.cad import reach
        from ...registry import _lib
        limit = reach(self.tak, origin, along) - margin
        right = self.ears[1]
        if reach(right, origin, along) <= limit + 1e-6:
            return
        # the ear's own hole and boss (the class table is keyed 'S30/180' where the ear is named 'S30-180'; pin-on ears
        # have no class at all): the earlier lookup by name found no pins for those and never trimmed
        std = _lib('couplers.json')['sizes'].get(self.coupler_name.replace('-', '/'), {})
        hole_r = float(getattr(self, 'EAR_R', None) or (float(std.get('M1', 60.0)) / 2 + 0.25))
        boss = float(getattr(self, 'EAR_BOSS', None) or std.get('M2') or 2 * hole_r)
        pins = []                                                         # the pin holes' axes, along the roof
        ex = TopExp_Explorer(right, TopAbs_FACE)
        while ex.More():
            srf = BRepAdaptor_Surface(TopoDS.Face(ex.Current()))
            if srf.GetType() == GeomAbs_Cylinder and abs(srf.Cylinder().Radius() - hole_r) < 1.0:
                c = srf.Cylinder().Location()
                pins.append(float((np.array([c.X(), c.Y(), c.Z()]) - origin) @ along))
            ex.Next()
        if not pins or limit < max(pins) + boss:
            return                                                        # the boss would be cut: _ear_on_roof warns
        cutter = halfspace(origin + limit * along, along)
        old = list(self.ears)
        self.ears = [cut(e, cutter) for e in old]
        self.ear_names = {k: self.ears[old.index(v)] if any(v is o for o in old) else v for k, v in self.ear_names.items()}
        self.ear_flat_src = self.ears[1]
        self.notes.append('The %s ear plates\' tail trimmed %.0f mm before the roof\'s back end (it reached %.0f mm past it; '
                          'rear pin boss clear by %.0f mm; Filip round 27).'
                          % (self.coupler_name, margin, reach(right, origin, along) - limit - margin, limit - max(pins) - boss))

    def _ear_on_roof(self, origin, along):
        """How far the ear plate's rear end stays inside the roof's back end (EAR_INSIDE_ROOF; negative = overhang, a
        warning: Filip round 26, ear plates never go past the roof)."""
        from ..s_ears import roof_support
        self.EAR_INSIDE_ROOF = roof_support(self.ears[1], self.tak, origin, along)
        if self.EAR_INSIDE_ROOF < -0.5:                 # Filip round 26: ear plates never go past the roof
            self.warnings.append('The %s ear plate reaches %.0f mm past the roof\'s back end. Ear plates never go past the '
                                 'roof (Filip round 26): the bucket is too small for this coupler class.'
                                 % (self.coupler_name, -self.EAR_INSIDE_ROOF))

    def _keps_frame_level(self):
        """Keps on plain (legless) ears, Filip round 14: no slots. V2's section turned so leg 1 lies level, its upper face
        in the roof's top plane and its free edge against the roof flange's front face; the ears' seats, which overhang
        the roof front (about 35 and 40 mm on S40 and S45/S50), rest on it. V2's 55 deg bend, t10 and R15 rounds are kept. No stag: the
        taper's virtual corner sits midway between the ear mid-plane and the keps end."""
        from .keps import V2
        l1i, l1o = (np.array(V2[k], float) for k in ('leg1_inner', 'leg1_outer'))
        d1 = (l1i[1] - l1i[0]) / np.linalg.norm(l1i[1] - l1i[0])         # along leg 1 towards its free edge
        b = np.array([-d1[1], d1[0]])
        if b @ (l1o[0] - l1i[0]) > 0:                                     # b: from the outer to the inner (upper) face
            b = -b
        ub3, nu3 = np.array([0, *self.ub]), np.array([0, *self.nu])
        ex_img = d1[0] * ub3 + b[0] * nu3                                  # local x, y in the (d1, b) basis -> (ub, nu)
        ey_img = d1[1] * ub3 + b[1] * nu3
        ez_img = np.array([1.0, 0, 0])
        if np.linalg.det(np.c_[ex_img, ey_img, ez_img]) < 0:                # keep the transform proper (the keps is symmetric)
            ez_img = -ez_img
        F1 = np.array([l1i[1][0], l1i[1][1], V2['z_mid']])
        Rm = np.c_[ex_img, ey_img, ez_img]
        o_ = yz(*self.P0) - Rm @ F1
        TS = gp_Trsf()
        TS.SetValues(ex_img[0], ey_img[0], ez_img[0], o_[0], ex_img[1], ey_img[1], ez_img[1], o_[1],
                     ex_img[2], ey_img[2], ez_img[2], o_[2])
        self.TS_KEPS = TS
        mid = self.P0 - 60.0 * self.ub - 5.0 * self.nu                     # leg 1's middle, mid-thickness
        self.L_KEPS = 2 * self.Xface(self.p, mid[0], mid[1]) - self.spec['keps']['len_clearance']
        self.keps_taper = (self.X_EAR_MID + self.L_KEPS / 2) / 2
        self.keps_level = True
        self.notes.append('Keps on the plain %s ears (Filip round 14): no slots, leg 1 level with the roof top against the '
                          'flange front, the ears seated on it; taper corner x = +-%.1f (midway ear mid-plane to keps end), '
                          'no stag. UTKAST.' % (self.coupler_std['size'], self.keps_taper))

    def _s60_v2(self, K, TS):
        """S60 from Filip's 'Overfill protection and Coupler V2.step'; pin centres corrected 480.53 -> 480.00."""
        cc = self.spec['coupler'].get('pin_cc', 480.0)

        def fix_holes(ear):
            z0, z1 = round(bbox(ear)[0][2], 3), round(bbox(ear)[1][2], 3)    # exact plate faces (bbox carries a tolerance gap)
            ear = fuse(ear, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(-96.107, 533.523, z0), gp_Dir(0, 0, 1)), 30.30, z1 - z0).Shape())
            ear = unify(ear)                     # merge the fill's end faces into the plate faces (else the flat keeps the old hole)
            newc = np.array([-96.058, 52.988]) + cc * np.array([-0.049, 480.535]) / np.linalg.norm([-0.049, 480.535])
            return unify(cut(ear, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(newc[0], newc[1], z0 - 1), gp_Dir(0, 0, 1)), 30.25, z1 - z0 + 2).Shape()))
        self.ear_local = fix_holes(K[7])
        # Filip 2026-11-27 (round 12): 342 inside, the S-standard's I (the V2 STEP has 345): each ear 1.5 mm inwards
        ear_in = float(self.spec['coupler'].get('ear_inside') or 345.0)
        dlt = (345.0 - ear_in) / 2
        self.EAR_IN = ear_in
        ears = [xshift(transform(fix_holes(K[6]), TS), dlt), xshift(transform(fix_holes(K[7]), TS), -dlt)]
        if abs(dlt) > 1e-9:
            self.notes.append('S60 bracket %.1f inside (V2 STEP 345): ears and their gussets %.2f mm inwards each.' % (ear_in, dlt))
        self.ears = ears
        self.ear_names = {'08 S60 öra H': ears[1], '08 S60 öra V': ears[0]}
        self.ear_flat_src = self.ear_local
        self.ear_t = 20.0
        self.EAR_CC = cc
        self.ear_planes_local = [(dlt, 20.0 + dlt), (365.0 - dlt, 385.0 - dlt)]   # V2 local z of the two ears (keps slots)
        self.X_EAR_MID = ear_in / 2 + 10.0                                 # V2 ears t20
        g_out = self._outer_stag([transform(K[0], TS), transform(K[3], TS)])
        self.gussets = [g_out[0], xshift(transform(K[1], TS), dlt), xshift(transform(K[2], TS), -dlt), g_out[1]]
        self.gusset_flat_src = {'yttre': K[3], 'inre': K[1]}         # flats: shapes unchanged by the shift
        self.coupler_name = 'S60'
        self.notes.append('S60 outer stag at x = +-%.1f, midway between the ear (+-%.1f) and side (+-%.1f) mid-planes '
                          '(Filip round 25, every width; the V2 STEP has +-467.5). The keps taper corner follows it.'
                          % (self.X_GUSSET_OUT, self.X_EAR_MID, self.X_SIDE_MID))

    def _outer_stag(self, g_out_raw):
        """The outer stag pair midway between the ear and side mid-planes, at the gusset's own height (Filip round 25:
        every width, S60 and S70 alike). g_out_raw: V2's outer gussets (left, right) placed, at -/+467.5. Sets
        X_SIDE_MID, X_GUSSET_OUT and stag_outer_local (the keps taper corner follows the stag)."""
        cen_go = centroid(g_out_raw[1])
        self.X_SIDE_MID = self.Xface(self.p, cen_go[1], cen_go[2], self.T_SIDE / 2)
        self.X_GUSSET_OUT = X_GO = (self.X_EAR_MID + self.X_SIDE_MID) / 2
        self.stag_outer_local = X_GO
        return [xshift(g_out_raw[0], -(X_GO - 467.5)), xshift(g_out_raw[1], X_GO - 467.5)]

    def _s70_p1800(self, K, TS):
        """S70 ears from 'Nest Plans Databas/P1800 30mm S70 Grindar': seat on the roof top, hook against the flange face."""
        cp = self.spec['coupler']
        tpl = self.tpl['ear_s70']
        self.EAR_IN = EAR_IN = cp['ear_inside']
        self.T_EAR = T_EAR = cp.get('ear_t', tpl['t'])
        EO = np.array(tpl['outline'])
        self.EAR_CC, self.EAR_R, self.V_SEAT = float(cp.get('pin_cc') or tpl['cc']), tpl['hole_r'], tpl['seat_v']
        if abs(self.EAR_CC - tpl['cc']) > 1e-9:
            self.notes.append('S70 pin centres %.2f (template %.2f): the rear hole moves along the ear, its boss stays.'
                              % (self.EAR_CC, tpl['cc']))
        _face = EO[(EO[:, 1] > self.V_SEAT + 10) & (np.abs(EO[:, 0]) < 3)]
        self.U_FACE = float(np.median(_face[:, 0])) if len(_face) else 0.0
        P0, ub, nu = self.P0, self.ub, self.nu

        def ear_pt(u, v, x):
            return np.array([x, *(P0 + (u - self.U_FACE) * ub + (self.V_SEAT - v) * nu)])
        self.ear_pt = ear_pt

        def ear_solid(x_in):
            pts = [ear_pt(u, v, x_in) for u, v in EO[:-1]]
            sol = prism(face(poly_segs(pts)), (T_EAR, 0, 0))
            for uc in (0.0, self.EAR_CC):
                cc_ = ear_pt(uc, 0.0, x_in - 1)
                sol = cut(sol, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*cc_), gp_Dir(1, 0, 0)), self.EAR_R, T_EAR + 2).Shape())
            return sol
        ear_R = unify(ear_solid(EAR_IN / 2))
        ear_L = mirror_x(ear_R)
        self.ears = [ear_L, ear_R]
        self.ear_names = {'08 S70 öra H': ear_R, '08 S70 öra V': ear_L}
        self.ear_flat_src = ear_R
        self.ear_t = T_EAR
        self.PIN_FRONT, self.PIN_REAR = ear_pt(0, 0, 0)[1:], ear_pt(self.EAR_CC, 0, 0)[1:]
        self.X_EAR_MID = X_EAR_MID = EAR_IN / 2 + T_EAR / 2
        g_in = [transform(K[i], TS) for i in (1, 2)]                        # V2 ear-plane gussets at -/+182.5
        g_in = [xshift(g_in[0], -(X_EAR_MID - 182.5)), xshift(g_in[1], X_EAR_MID - 182.5)]
        g_in = [cut(g_in[0], ear_L), cut(g_in[1], ear_R)]
        g_out = self._outer_stag([transform(K[i], TS) for i in (0, 3)])
        self.gussets = [g_out[0], g_in[0], g_in[1], g_out[1]]
        self.gusset_flat_src = {'yttre': g_out[1], 'inre': g_in[1]}
        self.coupler_name = 'S70'

    def _s_grind(self):
        """Plain S-class ear plates (families/s_ears.py). No stag: they belong to the keps option."""
        from ..s_ears import fit_ears
        # Filip round 35: centred on the flange; a plate that does not fit on the roof gets its tail trimmed (down to a
        # symmetrical standard ear), then the coupler moves ahead of the front (at most 2 x the pin)
        R = fit_ears(self.spec['coupler'], self.P0, self.ub, self.nu, self.T_TAK, self.tak)
        self.EAR_FIT = R.FIT                                        # (tail trimmed, moved ahead) mm
        self.notes += R.notes
        self.warnings += R.warnings
        for k in ('T_EAR', 'EAR_IN', 'EAR_CC', 'EAR_R', 'V_SEAT', 'U_FACE', 'ear_pt', 'ears', 'ear_names', 'ear_flat_src',
                  'PIN_FRONT', 'PIN_REAR', 'X_EAR_MID', 'EAR_BOSS'):
            setattr(self, k, getattr(R, k))
        self.ear_t = R.T_EAR
        self.gussets, self.gusset_flat_src, self.stag_outer_local = [], {}, None
        self.coupler_name = R.tag
        self.coupler_std = dict(size=R.size, std=R.std)

    # ------------------------------------------------------------------ 13 Slitlist, 11 teeth (away work 2026-11-29)
    def out_pt(self, s, r=0.0):
        """Point (Y, Z) on the svep's outer surface at developed length s from the lip (on the outer surface), moved r
        outwards (down on the floor, out on the radius)."""
        Lfo = self.Lf
        if s <= Lfo:
            return self.lip_out + s * self.uf - r * self.nf
        ph = math.degrees((s - Lfo) / self.R_out)
        return self.arcpt(self.R_out + r, self.th0 + ph)

    def _rib_segs(self, sa, sb):
        t, Lfo = self.T_RIB, self.Lf

        def path(r, a, b):
            out = []
            cuts = [a] + ([Lfo] if a < Lfo < b else []) + [b]
            for u, v in zip(cuts, cuts[1:]):
                if v <= Lfo + 1e-9:
                    out.append(('L', self.out_pt(u, r), self.out_pt(v, r)))
                else:
                    out.append(('A', self.out_pt(u, r), self.out_pt((u + v) / 2, r), self.out_pt(v, r)))
            return out
        inner = path(0.0, sa, sb)
        outer = [(q[0],) + tuple(q[1:][::-1]) for q in path(t, sa, sb)[::-1]]
        return inner + [('L', self.out_pt(sb, 0.0), self.out_pt(sb, t))] + outer + [('L', self.out_pt(sa, t), self.out_pt(sa, 0.0))]

    def rib_length(self, s, r=0.0):
        """Rib length across the bucket at developed length s: between the side plates' outer planes."""
        P = self.out_pt(s, r)
        return 2 * self.Xface(self.p, P[0], P[1])

    def _extras(self):
        """PL extras by the VA rules (custom list point 4, away work 2026-11-29; UTKAST until Filip confirms them on a PL):
        13 Slitlist: cross wear ribs under the svep, the first `first_gap` behind the skär (the lip), then `gap` apart, to
        the end of the radius, between the side plates' outer planes; thickness = skär - svep, so the ribs are flush with
        the skär's underside (the VA rule, round 5), width by the shop rule (t10-t20: 80, t30: 100).
        11 Tänder: CAT J two-strap adapters on the skär, evenly spaced; the outermost clear of the side plates and the
        sidoslit (a PL's sidoslit reaches onto the skär), count by the system's largest spacing."""
        from ..va.geometry import _rib_width
        sp = self.spec
        wr = sp.get('wear_ribs') or {}
        self.ribs, self.rib_s, self.rib_w = [], [], None
        self.RIB_KIND = wr.get('kind') or 'ribs'
        self.T_RIB = float(sp['thickness'].get('slitlist') or (self.T_SKAR - self.T_SWEEP))
        enabled = wr.get('enabled')
        if enabled is None:                                            # Filip round 31: cross ribs on a PL from S40 up
            enabled = self.class_number() >= 40
            if enabled:
                self.notes.append('Wear ribs (13): on by the class rule (S40 and up, Filip round 31).')
        self.RIBS_ON = bool(enabled)
        if enabled:
            if self.T_RIB <= 0:
                self.warnings.append('Wear ribs need a skär thicker than the svep (rib = skär - svep): none built.')
            else:
                w = wr.get('width')
                if not w and self.RIB_KIND != 'plate':
                    try:
                        w = _rib_width(self.T_RIB)
                    except ValueError:                             # a rib thickness the shop rule does not list (PL: skär - svep)
                        import json as _json
                        from ...registry import LIB as _LIB
                        with open(os.path.join(_LIB, 'wear_parts.json'), encoding='utf-8') as fh:
                            table = {float(k): v for k, v in _json.load(fh)['rib_width_by_t'].items()}
                        near = min(table, key=lambda k: abs(k - self.T_RIB))
                        w = table[near]
                        self.warnings.append('Wear ribs t%g: no shop width for that thickness; the t%g width %g used '
                                             '(give wear_ribs.width).' % (self.T_RIB, float(near), w))
                w = float(w or 0.0)
                g0, g = float(wr.get('first_gap') or 100.0), float(wr.get('gap') or 60.0)
                s_end = self.Lf + self.R_out * math.radians(self.dth)
                s_ = g0
                if self.RIB_KIND == 'plate':                           # double bottom: one plate over the same span
                    w = s_end - g0
                while s_ + w <= s_end + 1e-6:
                    self.rib_s.append((s_, s_ + w))
                    s_ += w + g
                keep = [self.inside_out_R, self.inside_out_L] + ([self.facetkeep_R, self.facetkeep_L] if self.halfmoon else [])
                for sa, sb in self.rib_s:
                    r_ = self.yz_prism(self._rib_segs(sa, sb), -self.XB, self.XB)
                    for h in keep:
                        r_ = common(r_, h)
                    self.ribs.append(r_)
                lost = [i + 1 for i, r_ in enumerate(self.ribs) if volume(r_) < 1.0]
                if lost and self.halfmoon and self.LEAN > 5.0:
                    # round 31 fuzz: a half-moon side on steeply leaning walls (a profile bucket) - the half-moon facets
                    # leave no room for the ribs on the radius; the generic 'outline does not close' message misled
                    from ...registry import SpecError
                    raise SpecError('Wear ribs %s fall outside the half-moon facets at a %.1f° wall lean: a half-moon side '
                                    'on leaning walls leaves them no room on the radius. Use plain sides (as a profile '
                                    'bucket) or leave the wear ribs off.' % (', '.join('%02d' % i for i in lost), self.LEAN))
                self.rib_w = w
                self.RIB_FLOOR = self.Lf
                self.notes.append('Wear ribs (UTKAST on a PL): %d x %gx%g under the svep, the first %g behind the lip, %g apart, '
                                  'to the end of the radius (the VA rule, Filip rounds 5-7).' % (len(self.ribs), self.T_RIB, w, g0, g))
        self.teeth = None
        tp = sp.get('teeth') or {}
        if tp.get('enabled'):
            self.teeth = self._pl_teeth(tp)
            self.notes += self.teeth['notes']
            self.warnings += self.teeth['warnings']

    def _pl_teeth(self, tp):
        from ..va.teeth import load_lib
        lib = load_lib()
        std = getattr(self, 'coupler_std', None)
        size = (std['size'].split('/')[0] if std and std.get('size') else self.coupler_name)
        notes, warnings = [], []
        sysname = tp.get('system') or lib['by_class'].get(size)
        fallback = not sysname                                   # no class to pick by (pin-on, S80/S90)
        if fallback:
            sysname = max(lib['systems'], key=lambda k: int(''.join(ch for ch in k if ch.isdigit()) or 0))
        t_ = self.T_SKAR
        fits = lambda k: lib['systems'][k]['adapter']['lip_t'][0] - 1.0 <= t_ <= lib['systems'][k]['adapter']['lip_t'][1] + 1.0
        if not tp.get('system') and not fits(sysname):
            ok = [k for k in lib['systems'] if fits(k)]
            if ok:                                               # a PL's skär is a flat bar: the adapter must fit its thickness
                alt = max(ok, key=lambda k: int(''.join(ch for ch in k if ch.isdigit()) or 0))
                if not fallback:
                    notes.append('%s (the %s class system) takes a %g-%g mm lip; the skär is t%g: %s used instead.'
                                 % (sysname, size, *lib['systems'][sysname]['adapter']['lip_t'], t_, alt))
                sysname = alt
        if fallback:                                             # named after the choice above: the system actually built
            warnings.append('No tooth system for %s in library/teeth.json: %s used (the largest that takes the t%g skär); '
                            'choose one per order (teeth.system).' % (size, sysname, t_))
        S = lib['systems'][sysname]
        A, T = S['adapter'], S['tip']
        t = self.T_SKAR
        lo, hi = A['lip_t']
        if not (lo - 1.0 <= t <= hi + 1.0):
            warnings.append('Skär t%g is outside the %s adapter range %g-%g mm.' % (t, sysname, lo, hi))
        st, Lt, Lb = A['strap_t'], A['top_strap'], A['bottom_strap']
        Ln, Hn, w = A['length'] - Lb, A['nose_h'], A['width']
        if Lb > self.W_SKAR + 1.0:
            warnings.append('The %s bottom strap (%g) is longer than the skär is wide (%g): it reaches under the svep.'
                            % (sysname, Lb, self.W_SKAR))
        ch = min(10.0, st)
        Zm = -t / 2
        # VA's adapter section (teeth.py) in the floor frame: a along the floor (back), b along its normal (up)
        prof = [(Lt, 0.0), (Lt - ch, st), (0.0, st), (-Ln, Zm + Hn / 2), (-Ln, Zm - Hn / 2), (0.0, -t - st), (Lb - ch, -t - st),
                (Lb, -t), (0.0, -t), (0.0, 0.0)]
        Lp, wt, e = T['length'], T['width'], T['edge_t']
        tip = [(-Ln, Zm + Hn / 2), (-Ln - Lp, Zm + e / 2), (-Ln - Lp, Zm - e / 2), (-Ln, Zm - Hn / 2)]
        P = lambda a, b: self.front_top + a * self.uf + b * self.nf
        segs = lambda pts: _lines([P(a, b) for a, b in pts])
        # outermost: its outer face 5 mm inside the side plates' (and the sidoslit's) inner face over the whole adapter
        # footprint (the sides converge towards the back, 10.5 deg on the templates)
        foot = [P(a, b) for a in (-Ln - Lp, 0.0, Lt, Lb) for b in (st, -t - st)]
        Xc = min(self.Xface(self.p, q[0], q[1], self.T_SIDE) for q in foot) - 5.0 - w / 2
        n = tp.get('count')
        smax = float(tp.get('max_spacing') or S['max_spacing'])
        if not n:
            n = max(2, int(math.ceil(2 * Xc / smax - 1e-9)) + 1)
        n = int(n)
        xs = np.linspace(-Xc, Xc, n)
        spacing = float(2 * Xc / (n - 1)) if n > 1 else 0.0
        adapters = [self.yz_prism(segs(prof), x - w / 2, x + w / 2) for x in xs]
        tips = [self.yz_prism(segs(tip), x - wt / 2, x + wt / 2) for x in xs]
        notes.append('Teeth (UTKAST on a PL): %d x %s two-strap adapters on the t%g skär, the outermost 5 mm inside the side '
                     'plates (x = +-%.1f; a PL sidoslit reaches onto the skär), spacing %.1f; adapter and tip dimensions partly '
                     'estimated (library/teeth.json).' % (n, sysname, t, Xc, spacing))
        return dict(system=sysname, adapter=A, tip=T, n=n, xs=[float(x) for x in xs], spacing=spacing, adapters=adapters,
                    tips=tips, Xc=float(Xc), reach=float(Ln + Lp), notes=notes, warnings=warnings)

    # ------------------------------------------------------------------ final frame
    def _assemble(self):
        side_kind = self.spec['side']['construction']
        if side_kind == 'bent_halfmoon':
            side = self.sidab
        elif side_kind == 'welded_halfmoon':
            side = self.sida_w
        else:
            side = self.sida_plain
        cn = self.coupler_name
        parts = {'01 Svep': self.svep, '02 Tak': self.tak, '03 Sida H': side, '03 Sida V': mirror_x(side),
                 '05 Takförstärkning': self.takf, '06 Sidoslit H': self.sidoslit, '06 Sidoslit V': mirror_x(self.sidoslit),
                 '07 Skär': self.skar}
        if side_kind == 'welded_halfmoon':
            parts['04 Halvmåne H'] = self.mone_w
            parts['04 Halvmåne V'] = mirror_x(self.mone_w)
        parts.update(self.ear_names)
        if self.keps is not None:
            parts['09 Keps'] = self.keps
        for i, gs in enumerate(self.gussets):
            parts[f'10 {cn} stag {i + 1}'] = gs
        for i, r_ in enumerate(self.ribs):
            parts['14 Slitplåt botten' if self.RIB_KIND == 'plate' else '13 Slitlist %02d' % (i + 1)] = r_
        if self.teeth:
            for i, (a_, t_) in enumerate(zip(self.teeth['adapters'], self.teeth['tips'])):
                parts['11 Tandhållare %02d' % (i + 1)] = a_
                parts['11 Tand %02d' % (i + 1)] = t_
        self.parts_ga = parts
        fb = self.front_top - self.T_SKAR * self.nf
        rotT = gp_Trsf()
        rotT.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0)), -self.a12)
        ca, sa = math.cos(-self.a12), math.sin(-self.a12)
        self.ca, self.sa = ca, sa
        self.fb_r = fb_r = np.array([fb[0] * ca - fb[1] * sa, fb[0] * sa + fb[1] * ca])
        trn = gp_Trsf()
        trn.SetTranslation(gp_Vec(0, -fb_r[0], -fb_r[1]))
        self.FINAL = trn.Multiplied(rotT)

    def to_final_pt(self, q):
        q = np.asarray(q, float)
        ca, sa, fb_r = self.ca, self.sa, self.fb_r
        return np.array([q[0], q[1] * ca - q[2] * sa - fb_r[0], q[1] * sa + q[2] * ca - fb_r[1]])

    def to_final_vec(self, v):
        v = np.asarray(v, float)
        ca, sa = self.ca, self.sa
        return np.array([v[0], v[1] * ca - v[2] * sa, v[1] * sa + v[2] * ca])

    def final(self, shape):
        return transform(shape, self.FINAL)

    @property
    def nu3(self):
        """The roof's outward normal in 3D."""
        return np.array([0.0, self.nu[0], self.nu[1]])

    def roof_top3(self, x, u):
        """A point on the roof's top surface, u along the roof from its back top corner (as the roof flat's u), x across."""
        q = self.RB_top + u * self.d
        return np.array([float(x), q[0], q[1]])

    def roof_slot_loops(self):
        """roof.slots (Filip round 49, SRF's profilskopor): a slot each side in the roof, a trapezoid with rounded corners
        in the roof plane: from_back (u from the roof's back top corner), length up the roof, w_back / w_front across, r the
        corner radius, x its centre from the bucket's centre line. Returns closed loops [(x, u), ...] in the flat's frame."""
        sl = (self.spec.get('roof') or {}).get('slots') or {}
        if not sl or not sl.get('length'):
            return []
        from shapely.geometry import Polygon
        u0, L, wb, wf = float(sl['from_back']), float(sl['length']), float(sl['w_back']), float(sl['w_front'])
        r, xc = float(sl.get('r') or 0.0), float(sl['x'])
        loops = []
        for s_ in (1.0, -1.0):
            P = Polygon([(s_ * xc - wb / 2, u0), (s_ * xc + wb / 2, u0), (s_ * xc + wf / 2, u0 + L), (s_ * xc - wf / 2, u0 + L)])
            if r > 0:
                P = P.buffer(-r, quad_segs=8).buffer(r, quad_segs=8)
            loops.append(np.array(P.exterior.coords)[:-1])
        return loops

    def meta(self):
        m = dict(W_cut=self.W_CUT, clear_tips=self.CLEAR_TIPS, clear_lip=self.CLEAR_LIP, DX=self.DX, plan=self.PLAN, lean=self.LEAN,
                 ledge=self.LEDGE, X0=self.p[2],
                 sweep_lip=2 * (self.Xface(self.p, *self.lip_mid) + self.LEDGE / self.n_out[0]),
                 sweep_top=2 * (self.Xface(self.p, self.ARC_C[0] + self.Rm, self.Z_TOP) + self.LEDGE / self.n_out[0]),
                 roof_back=2 * self.Xface(self.p, *self.RB_bot), roof_bend=2 * self.Xface(self.p, *(self.P0 - self.T_TAK * self.nu)),
                 keps_len=self.L_KEPS, det5_th1=math.degrees(self.th1), det5_deg=self.DET5_DEG, bend_deg=math.degrees(self.theta_b),
                 flange_ledge=self.LEDGE, slit_tip_behind_cutter_front=self.SLIT_TIP_BEHIND_FRONT,
                 sweep_top_trim=self.Z_TOP_TEMPLATE - self.Z_TOP)
        m['ear_rear_inside_roof'] = self.EAR_INSIDE_ROOF
        if self.coupler in ('S60_V2', 'S70_P1800'):
            m.update(ear_inside=self.EAR_IN, ear_mid_x=self.X_EAR_MID, gusset_out_x=self.X_GUSSET_OUT,
                     side_mid_x_at_gusset=self.X_SIDE_MID)
        if self.coupler == 'S70_P1800':
            m.update(
                     pin_front_above_roof=float((self.PIN_FRONT - self.P0) @ self.nu),
                     pin_front_ahead_of_face=float(-(self.PIN_FRONT - self.P0) @ self.ub))
        if self.coupler in ('S_GRIND', 'PIN_ON'):
            m.update(ear_inside=self.EAR_IN, ear_mid_x=self.X_EAR_MID, ear_cc=self.EAR_CC, ear_t=self.T_EAR,
                     pin_front_above_roof=float((self.PIN_FRONT - self.P0) @ self.nu),
                     pin_front_behind_roof_front=float((self.PIN_FRONT - self.P0) @ self.ub),
                     pin_front_off_flange_mid=float((self.PIN_FRONT - self.P0) @ self.ub - self.T_TAK / 2))
        for k, v in (self.keps_info or {}).items():
            if isinstance(v, (int, float)):
                m['keps_' + k] = v
        return m
