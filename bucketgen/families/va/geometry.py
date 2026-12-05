"""VA (smal-) bucket geometry, rule based on the VA900 stor shop files (template data/VA900_stor.json).

GA frame: X width, Y back, Z up; origin at the side plates' front tip on the svep's inner floor. The final frame (exports)
moves the origin to the cutting edge's front-bottom centre.

Rules (Filip 2026-11-27, docs/families/va.md):
  * side plates are flat and tilted: outer face X = X0 + b*Y + c*Z. b from the floor taper, c from the roof taper along
    the roof line (both measured on the shop's svep and roof flats: "the taper is set by dimensioning")
  * the sides sit on the svep, flush outside; the svep's top is trimmed to the roof underside
  * sidoskär in the side's plane, flush inside, the side's own front edge; sidoslit on the side's outside, proud of the svep
    by the wear-rib thickness; wear ribs under the svep; skär (Hardox 500) t = svep + rib, flush with the floor on top and
    the ribs underneath, under the sidoskär noses, flush with their outsides
  * roof (S355) on the sides' top edges, flush outside, bent 90 deg down; notched around the sidoskär tops
  * S70 ears (S355) on the roof, the front leg against the roof flange
  * width = over the sidoskär at the svep's front edge
"""
import json
import math
import os

import numpy as np

from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir, gp_Trsf, gp_Vec

from ...geom.cad import face, prism, common, cut, fuse, halfspace, mirror_x, poly_segs, transform, volume

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
_A = lambda p: np.asarray(p, float)


def load_template(name):
    with open(os.path.join(DATA, f'{name}.json'), encoding='utf-8') as fh:
        return json.load(fh)


def _rib_width(t, warnings=None):
    """Shop rule (Filip 2026-11-27): ribs t10, t15 and t20 are 80 wide, t30 is 100 (library/wear_parts.json). Off the table
    the nearest thickness's width, with a warning, as the PL does (round 54, open question 5 decided by extrapolation: the
    table's own rule, 80 from t10 to t20, carried to its neighbours; filler 3 had made it a refusal)."""
    lib = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'library', 'wear_parts.json')
    with open(lib, encoding='utf-8') as fh:
        table = {float(k): v for k, v in json.load(fh)['rib_width_by_t'].items()}
    if t in table:
        return table[t]
    near = min(table, key=lambda k: abs(k - t))
    if warnings is not None:
        warnings.append('Wear ribs t%g: no shop width for that thickness; the t%g width %g used (give wear_ribs.width).'
                        % (t, near, table[near]))
    return table[near]


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def _no_empty_parts(parts):
    """A plate that comes out empty (an outline that crossed itself for these inputs) would only crash later in the flats:
    say which part and stop (away fuzz)."""
    from ...geom.cad import volume
    from ...registry import SpecError
    empty = [n for n, sh in parts.items() if sh is not None and volume(sh) < 1.0]
    if empty:
        raise SpecError('%s come(s) out empty for these inputs: the outline does not close into a plate. Change the profile '
                        '(the svep radius, the floor length, the roof height or back straight) on the Profile tab, or give the '
                        'part its own dimensions.' % ', '.join(empty))


class VAGeometry:
    def __init__(self, spec):
        self.spec = spec
        tpl = load_template(spec['template'])
        if spec.get('profile'):                                           # profile from inputs (families/va/profile.py)
            from .profile import make_template
            tpl = make_template(spec, base=tpl)
        self.tpl = tpl
        self.notes, self.warnings = list(tpl.get("notes") or []), []
        th = spec['thickness']
        self.T_SV, self.T_SIDE, self.T_TAK = th['svep'], th['sida'], th['tak']
        self.T_SL, self.T_SK, self.T_SKAR, self.T_RIB = th['sidoslit'], th['sidoskar'], th['skar'], th['slitlist']
        if abs(self.T_SKAR - (self.T_SV + self.T_RIB)) > 1e-6:
            msg = ('Skär t%g is not svep t%g + wear rib t%g: it is not flush with both the floor and the ribs'
                   % (self.T_SKAR, self.T_SV, self.T_RIB))
            if (spec.get('accepted') or {}).get('skar_not_flush'):      # Filip round 51: the S60 drafts' thin strips, as drawn
                self.notes.append(msg + ' (the skär stands %g below the ribs; accepted by Filip)'
                                  % (self.T_SKAR - self.T_SV - self.T_RIB))
            else:
                self.warnings.append(msg)
        if abs(self.T_SK - (self.T_SIDE + self.T_SL)) > 1e-6:
            self.notes.append('Sidoskär t%g is not sida + sidoslit (%g): their outsides are not flush.'
                              % (self.T_SK, self.T_SIDE + self.T_SL))
        if abs(tpl['sidoslit_proud'] - self.T_RIB) > 0.05:
            self.warnings.append('Sidoslit template stands %.1f mm proud of the svep, wear ribs are t%g: not flush'
                                 % (tpl['sidoslit_proud'], self.T_RIB))
        # svep front ahead of the side tip (tandskopa 5 tonni: 101; VA: 0) - the skär/cutter plate runs from the noses to it
        self.Y0 = -float((spec.get('profile') or {}).get('svep_ahead') or 0.0)
        self.SCREEN = (spec.get('sweep') or {}).get('kind') == 'bars'
        _sc = spec.get('screen') or {}
        # a kamprofil bottom seated flush with the cutter (round 35): the side band is the bucket's outline, up the back too
        self.SCREEN_FLUSH = (self.SCREEN and (_sc.get('bar') or 'kamprofil') == 'kamprofil'
                             and (_sc.get('bar_seat') or 'flush') == 'flush')
        self.RIB_KIND = (spec.get('wear_ribs') or {}).get('kind') or 'ribs'
        self._planes()
        self._profile()
        self._parts()

    # ------------------------------------------------------------------ side planes
    def _planes(self):
        s, tpl = self.spec, self.tpl
        pr = tpl['profile']
        self.roof_back, self.roof_front = _A(pr['roof_back']), _A(pr['roof_front'])
        self.d = unit(self.roof_front - self.roof_back)                 # roof line, forward-up (Y, Z)
        self.nu = np.array([self.d[1], -self.d[0]])                     # roof normal, up
        if self.nu[1] < 0:
            self.nu = -self.nu
        tp = s['taper']
        self.b = -math.tan(math.radians(tp['floor_deg']))
        roof_t = math.tan(math.radians(tp['roof_deg']))
        self.c = (roof_t - self.b * self.d[0]) / self.d[1]
        self.kn = math.sqrt(1 + self.b ** 2 + self.c ** 2)
        self.n_out = np.array([1.0, -self.b, -self.c]) / self.kn         # outward normal of the +X side
        self.tilt_deg = math.degrees(math.atan(math.hypot(self.b, self.c)))
        t0 = tpl.get('tilt')
        if t0 and (abs(self.b - t0['b']) > 1e-6 or abs(self.c - t0['c']) > 1e-6):
            self.notes.append('Side tilt %.3f deg (b %.5f, c %.5f) differs from the template fit (b %.5f, c %.5f): side outlines '
                              'are kept in the side view, so their true shapes change slightly.' % (self.tilt_deg, self.b, self.c, t0['b'], t0['c']))
        self.W = float(s['width'])
        # Filip round 35: a sållskopa has no sidoskär band - the sides alone (Hardox 450) carry its outline to the front
        self.HAS_SIDOSKAR = (s.get('sidoskar') or {}).get('enabled', True) is not False
        if s['width_def'] == 'over_sidoskar_front':
            # outer face half-width at Y = Z = 0; the width is measured over the sidoskär (without one: over the sides) at
            # the svep's front edge (Y0, Z 0)
            self.X0 = self.W / 2 - ((self.T_SK - self.T_SIDE) if self.HAS_SIDOSKAR else 0.0) * self.kn - self.b * self.Y0
        elif s['width_def'] == 'clear_sidoslit_tips':
            # Filip round 51 ("1200 between sidoslit tips"), as the PL's clear_tips (round 1): clear between the sidoslits'
            # inner faces at their front tips. The VA sidoslit lies on the side's outside, so its inner face is the side's
            # outer face there
            kamprofil = self.SCREEN and ((s.get('screen') or {}).get('bar') or 'kamprofil') == 'kamprofil'
            if (s.get('sidoslit') or {}).get('enabled', True) is False or kamprofil:
                from ...registry import SpecError
                raise SpecError('This bucket has no sidoslits (%s), so its width cannot be measured between them: set Width '
                                'definition to "Over the sidoskär at the svep\'s front edge" [width_def over_sidoskar_front]'
                                % ('a kamprofil bottom has none' if kamprofil else 'they are switched off'))
            Yt, Zt = self.sidoslit_tip()
            self.X0 = self.W / 2 - self.b * Yt - self.c * Zt
        else:
            raise ValueError('VA width_def: over_sidoskar_front or clear_sidoslit_tips')
        # filler 3 fuzz: a plan taper with a level roof taper leans the sides in with height (c); on a narrow, tall bucket
        # they crossed below the roof, the roof came out a sliver (or empty: a crash) and the build still said OK
        rb, rf_ = self.roof_back, self.roof_front
        pts = {"the roof's back end": rb, "the roof's front end": rf_, 'the back at the floor': (rb[0], 0.0)}
        name, q = min(pts.items(), key=lambda kv: self.Xout(kv[1][0], kv[1][1], -self.T_SIDE))
        inside = 2 * self.Xout(q[0], q[1], -self.T_SIDE)
        if inside <= 0.0:
            from ...registry import SpecError
            raise SpecError('The side taper closes the bucket: the sides would cross at %s (inside width %.0f mm). Plan '
                            'taper %g° with %g° along the roof leans the sides %.1f° %s with height. Use a smaller '
                            'taper.floor_deg, a taper.roof_deg nearer it, or a wider bucket.'
                            % (name, inside, s['taper']['floor_deg'], s['taper']['roof_deg'],
                               abs(math.degrees(math.atan(self.c))), 'in' if self.c < 0 else 'out'))

    def sidoslit_tip(self):
        """The sidoslit's front tip (its front-bottom corner) in the side view (Y, Z)."""
        P = np.asarray(self.tpl['sidoslit'], float)
        front = P[P[:, 0] < P[:, 0].min() + 0.5]
        q = front[np.argmin(front[:, 1])]
        return float(q[0]), float(q[1])

    def Xout(self, Y, Z, off=0.0):
        """X of the +X side's outer face (off > 0 outwards, perpendicular mm) at (Y, Z)."""
        return self.X0 + self.b * Y + self.c * Z + off * self.kn

    def slab(self, off0, off1):
        """Region between the planes parallel to the +X side's outer face at perpendicular offsets off0 < off1."""
        p0 = np.array([self.Xout(0, 0, off0), 0, 0])
        p1 = np.array([self.Xout(0, 0, off1), 0, 0])
        return common(halfspace(p0, self.n_out), halfspace(p1, -self.n_out))

    def between(self, off):
        """Region between the two side planes at offset off (both sides), i.e. |X| inside."""
        p = np.array([self.Xout(0, 0, off), 0, 0])
        r = halfspace(p, -self.n_out)
        return common(r, mirror_x(r))

    # ------------------------------------------------------------------ profile: svep, roof line
    def _profile(self):
        pr = self.tpl['profile']
        self.Ri = pr['Ri']
        self.C = _A(pr['C'])
        self.Yc, self.Zc = self.C
        self.Y_back = pr['Y_back']
        self.Rm = self.Ri + self.T_SV / 2
        self.Lf = self.Yc - self.Y0                                       # floor (mid-surface) length from the svep front
        self.La = self.Rm * math.pi / 2
        # roof underside line through roof_back with direction d; svep mid-surface top where Y = Y_back + T/2 meets it
        self.Z_top_in = self._roof_Z(self.Y_back)
        self.Z_top_mid = self._roof_Z(self.Y_back + self.T_SV / 2)
        self.Lb = self.Z_top_mid - self.Zc
        self.L_SW = self.Lf + self.La + self.Lb
        sk = np.array(self.tpl['sidoskar'])
        self.L_NOSE = -sk[:, 0].min()                                    # sidoskär noses ahead of the side tip

    def _roof_Z(self, Y):
        return float(self.roof_back[1] + (Y - self.roof_back[0]) * self.d[1] / self.d[0])

    def prof(self, s):
        """svep mid-surface point (Y, Z) and unit tangent at developed length s from the front edge"""
        t2 = self.T_SV / 2
        if s <= self.Lf:
            return np.array([self.Y0 + s, -t2]), np.array([1.0, 0.0])
        if s <= self.Lf + self.La:
            ph = (s - self.Lf) / self.Rm
            return self.C + self.Rm * np.array([math.sin(ph), -math.cos(ph)]), np.array([math.cos(ph), math.sin(ph)])
        return np.array([self.Y_back + t2, self.Zc + (s - self.Lf - self.La)]), np.array([0.0, 1.0])

    def inner_prof(self, s):
        P, t = self.prof(s)
        return P + np.array([-t[1], t[0]]) * self.T_SV / 2

    def outer_prof(self, s):
        P, t = self.prof(s)
        return P - np.array([-t[1], t[0]]) * self.T_SV / 2

    # ------------------------------------------------------------------ solids
    def yz_prism(self, pts2d, x0=-1600.0, x1=1600.0):
        return prism(face(poly_segs([np.array([x0, p[0], p[1]]) for p in pts2d])), (x1 - x0, 0, 0))

    def yz_prism_segs(self, segs2d, x0=-1600.0, x1=1600.0):
        yz = lambda p: np.array([x0, p[0], p[1]])
        segs = [(s[0],) + tuple(yz(q) for q in s[1:]) for s in segs2d]
        return prism(face(segs), (x1 - x0, 0, 0))

    def _arc_pts(self, R, ph0, ph1, n=60):
        return [self.C + R * np.array([math.sin(p), -math.cos(p)]) for p in np.linspace(ph0, ph1, n)]

    def _screen_bars(self):
        """Sållskopa (HR 's40 sållskopa VAmodell', Drive): round bars across the width instead of the svep plate, each in a
        half-round notch in the side plates' svep edge (shop: R15.5 for Ø30, 90 mm pitch along the floor and round the
        radius), the bar's centre on that edge, its ends flush with the sides' outer faces. The first bar `first` behind the
        side's tip (default pitch - Ø/2: 75; the shop 76), the last one Ø/2 + 10 below the roof's underside. UTKAST: the bar
        grade and the 450 l set's flat-bar construction (längor on edge) are questions for Filip."""
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
        from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
        sc = self.spec.get('screen') or {}
        self.BAR_KIND = sc.get('bar') or 'kamprofil'   # the shop's construction (Filip round 30-31)
        if self.BAR_KIND == 'kamprofil':
            return self._screen_kamprofil(sc)
        d, p = float(sc.get('bar_d') or 30.0), float(sc.get('pitch') or 90.0)
        clear = float(sc.get('notch_clear', 0.5))
        s = -self.Y0 + float(sc.get('first') or (p - d / 2))          # from the side tip (the shop: 76)
        L_end = self.Lf + self.La + (self.Z_top_in - self.Zc)
        cyl = lambda c, r: BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(-1600.0, float(c[0]), float(c[1])), gp_Dir(1, 0, 0)), r, 3200.0).Shape()
        roof_ok = lambda c: float((c - self.roof_back) @ self.nu) < -(d / 2 + 10.0) or float(c[1]) < self.Zc
        notch = None
        while s <= L_end:
            c = self.inner_prof(s)
            if not roof_ok(c):
                break
            bar = common(cyl(c, d / 2), self.between(0.0))
            self.bars.append((bar, s, float(2 * self.Xout(c[0], c[1]))))
            nc = cyl(c, d / 2 + clear)
            notch = nc if notch is None else fuse(notch, nc)
            s += p
        if notch is not None:
            self.side = cut(self.side, notch)
            if self.sidoskar is not None:
                self.sidoskar = cut(self.sidoskar, notch)
                self.sidoskar_both = [self.sidoskar, mirror_x(self.sidoskar)]
            self.skar = cut(self.skar, notch)
        self.BAR_D, self.BAR_P = d, p
        self.notes.append('Sållskopa (UTKAST): %d round bars Ø%g at %g pitch along the svep line in R%g notches in the sides '
                          '(the shop\'s S40 VA-model: Ø30, R15.5, 90), ends flush with the sides\' outer faces; gaps %g mm.'
                          % (len(self.bars), d, p, d / 2 + clear, p - d))

    def _bar_frame(self, s):
        """Bar line point (on the svep's inner line), unit tangent and unit outward normal at developed length s."""
        c = self.inner_prof(s)
        _, t = self.prof(s)
        return c, t, np.array([t[1], -t[0]])

    @staticmethod
    def _offset_convex(poly, d):
        """Offset a convex polygon (CCW or CW) outward by d, mitred corners (a plasma slot round a bar section)."""
        P = [np.array(p, float) for p in poly]
        n = len(P)
        area = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n)) / 2
        sgn = 1.0 if area > 0 else -1.0
        lines = []
        for i in range(n):
            a, b = P[i], P[(i + 1) % n]
            e = (b - a) / np.linalg.norm(b - a)
            nrm = sgn * np.array([e[1], -e[0]])                        # outward for either orientation
            lines.append((a + d * nrm, e))
        out = []
        for i in range(n):
            (p1, e1), (p2, e2) = lines[i - 1], lines[i]
            A = np.array([[e1[0], -e2[0]], [e1[1], -e2[1]]])
            t_ = np.linalg.solve(A, p2 - p1)
            out.append(p1 + t_[0] * e1)
        return out

    def _side_closes_box(self):
        """Filip round 36: without a sidoskär the side plate closes the end of the box under the roof front - the space
        bounded by the roof's flat, bend and flange (inner faces) and Det 5 - which the band's outline left open. The side
        takes that region (Det 5 then runs between the sides) and stays inside the roof's inner faces."""
        from shapely.geometry import Polygon, MultiPoint
        d, nu = np.asarray(self.d, float), np.asarray(self.nu, float)
        Cb, RI = np.asarray(self.Cb, float), self.RI
        P1, P2, P3 = (np.asarray(q, float) for q in (self.P1, self.P2, self.P3))
        a0 = math.atan2(*(P1 - Cb)[::-1]); a1 = math.atan2(*(P2 - Cb)[::-1])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        arc = [Cb + RI * np.array([math.cos(a0 + da * k / 8), math.sin(a0 + da * k / 8)]) for k in range(9)]
        Pb = np.asarray(self.P_back, float)
        inside = Polygon([Pb, P1] + arc + [P2, P3, P3 - 600 * nu, Pb - 600 * nu])   # under the flat, behind the flange
        pts = [P1, P2, P3] + arc
        if self.takf is not None:
            from ...geom.occ_util import tris
            T = tris(self.takf, 0.5).reshape(-1, 3)
            pts += [q[1:] for q in T]
            # the long leg's end on the roof's underside: back to there along the underside
            E = max(pts, key=lambda q: float((np.asarray(q) - P1) @ (-d)) if abs(float((np.asarray(q) - Pb) @ nu)) < 15 else -1e9)
            pts.append(np.asarray(E))
        hull = MultiPoint([tuple(map(float, q)) for q in pts]).convex_hull.buffer(0.5, join_style=2)
        fill = hull.intersection(inside)
        if fill.is_empty or fill.area < 1.0:
            return
        if fill.geom_type != 'Polygon':
            fill = max(fill.geoms, key=lambda g: g.area)
        pts2 = [tuple(q) for q in list(fill.exterior.coords)[:-1]]
        add = common(self.yz_prism(pts2, 0.0, 1600.0), self.slab(-self.T_SIDE, 0.0))
        from ..s_ears import _unify
        self.side = _unify(fuse(self.side, add))
        if self.takf is not None:                                      # Det 5 between the sides
            for sh in (self.side, mirror_x(self.side)):
                self.takf = cut(self.takf, sh)
        self.notes.append('No sidoskär: the side plate closes the end of the box under the roof front (roof flat, bend, '
                          'flange and Det 5), inside the roof\'s inner faces (round 36).')

    def _next_bar_s(self, s, p, v_sh):
        """The next bar along the svep line, placed so the shoulders (v_sh off the svep line) are p apart straight across:
        the gap at the shoulders stays the same on the radius when the bars sit off the svep line (round 35)."""
        sh = lambda x: self._bar_frame(x)[0] + v_sh * self._bar_frame(x)[2]
        a = sh(s)
        lo, hi = 0.2 * p, 3.0 * p
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if np.linalg.norm(sh(s + mid) - a) < p else (lo, mid)
        return s + 0.5 * (lo + hi)

    @staticmethod
    def _kamprofil_section(H, W, W1, W2, hc, n=24):
        """Kamprofil section as Borox draws it (profiles 46-110): a flat foot W1, chamfers out to the full width W at the
        shoulder hc above the foot, flanks narrowing to W2, and a rounded top. Returned with the top's apex at v = 0 and the
        foot at v = H, CCW in (u, v), plus the top radius R and its height a. The top is the arc through the apex that is
        tangent to the flanks where they are W2 apart (profile 92: R 10.5 against the table's R10, which cannot span 21)."""
        h2, d = W2 / 2.0, (W - W2) / 2.0
        if d < -1e-9:
            raise ValueError('kamprofil: W2 (%g) wider than W (%g) is not a profile this engine draws' % (W2, W))
        vs = H - hc                                                     # shoulder, from the apex
        R_of = lambda a: (a * a + h2 * h2) / (2.0 * a)
        f = lambda a: h2 * d + (a - R_of(a)) * (vs - a)                 # radius at the tangent point _|_ the flank
        lo, hi = 1e-6, h2
        if f(hi) < 0:
            raise ValueError('kamprofil: no rounded top fits W2 %g on flanks from W %g' % (W2, W))
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
        a = 0.5 * (lo + hi)
        R = R_of(a)
        phi = math.asin(min(h2 / R, 1.0))
        arc = [(R * math.sin(t), R - R * math.cos(t)) for t in np.linspace(-phi, phi, n + 1)]
        return [(-W1 / 2, H), (-W / 2, vs)] + arc + [(W / 2, vs), (W1 / 2, H)], R, a

    def _screen_kamprofil(self, sc):
        """Gallerskopa (Filip rounds 30-31): kamprofil bars (profile 92, 50 x 27, 500 HBW; SB Gallerskopa S45 as the
        reference) through slots in the side plates, welded from the outside. The section is Borox's drawing (H 50, W 27 at
        the shoulder, foot W1 7 with 45 deg chamfers, W2 21 under the rounded top, R10). Filip round 33: the rounded top
        outwards, so stones do not jam - the chamfered foot on the svep line (the floor surface), the narrowest gap at the
        shoulders 10 out from it, opening outwards from there (screen.bar_dome: in turns it over). The sides get a band below
        the bar line (bar height + `edge`) to carry the closed slots, rising from the skär's underside at the tip. Wide
        buckets get a banana plate (17 Mittplåt) on the centre line, along the bar line, the bars through it too."""
        H, W = float(sc.get('bar_h') or 50.0), float(sc.get('bar_w') or 27.0)
        W1, W2 = float(sc.get('bar_w1') or 7.0), float(sc.get('bar_w2') or 21.0)
        hc = float(sc.get('bar_chamfer_h') or (W - W1) / 2.0)            # 45 deg chamfers as drawn
        dome_in = (sc.get('bar_dome') or 'out') == 'in'                 # Filip round 33: rounded top outwards
        gap = float(sc.get('gap') or 60.0)
        p = float(sc.get('pitch') or (gap + W))
        gap = p - W
        clear, edge = float(sc.get('slot_clear', 1.0)), float(sc.get('edge') or 20.0)
        stick = float(sc.get('stick_out') if sc.get('stick_out') is not None else 10.0)   # Filip round 34: out 10, welded
        sec, R_top, a_top = self._kamprofil_section(H, W, W1, W2, hc)
        if not dome_in:                                                  # foot on the svep line, the top outwards
            sec = [(u, H - v) for u, v in reversed(sec)]
        seat = sc.get('bar_seat') or 'flush'
        if seat == 'flush':
            # Filip round 35, "more flush with the cutter": the sides' lower edge on the cutter's underside plane, the bars
            # inside it with `edge` of side below their slots - nothing hangs below the cutter
            shift = (self.T_SKAR - edge - clear) - max(v for u, v in sec)
            sec = [(u, v + shift) for u, v in sec]
        slot_sec = self._offset_convex(sec, clear)
        v_min = min(v for u, v in slot_sec)
        v_sh = float(np.mean([v for u, v in sec if abs(abs(u) - W / 2) < 1e-6]))   # the shoulders: the narrowest gap
        n_ = len(sec)
        self.BAR_SECTION = sec
        self.BAR_AREA = abs(sum(sec[i][0] * sec[(i + 1) % n_][1] - sec[(i + 1) % n_][0] * sec[i][1] for i in range(n_))) / 2
        self.BAR_DOME, self.BAR_R, self.BAR_W1, self.BAR_W2 = ('in' if dome_in else 'out'), R_top, W1, W2
        to_yz = lambda s, pts: [self._bar_frame(s)[0] + u * self._bar_frame(s)[1] + v * self._bar_frame(s)[2] for u, v in pts]
        s = -self.Y0 + float(sc.get('first') or (p - W / 2))
        L_end = self.Lf + self.La + (self.Z_top_in - self.Zc)
        # the last bar: its inner part (the svep-line side, as before round 31's section) 10 below the roof's underside;
        # the outer part runs behind the back, where the roof line's extension has no plate (the clash check guards it)
        inner_pts = [q for q in slot_sec if q[1] <= v_min + 0.4 * H]
        roof_ok = lambda s_: all(float((q - self.roof_back) @ self.nu) < -10.0 or float(q[1]) < self.Zc
                                 for q in to_yz(s_, inner_pts))
        slots, ss = None, []
        while s <= L_end and roof_ok(s):
            pts = to_yz(s, sec)
            # square-cut ends standing `stick` out of the sides' outer faces at the bar's shortest point (leaning sides)
            x_end = max(self.Xout(q[0], q[1]) for q in pts) + stick
            bar = self.yz_prism(pts, -x_end, x_end)
            self.bars.append((bar, s, float(2 * x_end)))
            sl = self.yz_prism(to_yz(s, slot_sec))
            slots = sl if slots is None else fuse(slots, sl)
            ss.append(s)
            s = self._next_bar_s(s, p, v_sh)
        if not ss:
            raise ValueError('Gallerskopa: no bar fits below the roof')
        # side band: from the tip (skär underside) to the last bar + edge, then back to the bar line at 45 deg
        e_full = max(v for u, v in slot_sec) + edge                     # the band's outer edge (flush: the cutter's underside)
        s0f = max(ss[0] - W / 2 - edge, 1.0)
        s1 = ss[-1] + W / 2 + edge
        sN = min(s1 + e_full, L_end)
        if seat == 'flush':
            sN, s1 = L_end + 2 * e_full, L_end + 2 * e_full          # round 36: full depth up to the roof (clipped by it)
        def depth(s_):
            if s_ <= s0f:
                return self.T_SKAR + (e_full - self.T_SKAR) * s_ / s0f
            if s_ <= s1:
                return e_full
            return max(e_full * (1 - (s_ - s1) / max(sN - s1, 1e-6)), 0.0)
        sv = sorted(set(np.r_[np.linspace(0.0, sN, 160), [s0f, s1, self.Lf, self.Lf + self.La]].tolist()))
        sv = [x for x in sv if x <= sN]
        # overlap the side by 3 mm so the fuse merges (its svep edge is a polyline, the floor may rise a few hundredths);
        # ramped in from the tip so nothing stands ahead of the side's front edge
        lap = lambda x: 3.0 * min(x / 8.0, 1.0)
        inner = [self._bar_frame(x)[0] - lap(x) * self._bar_frame(x)[2] for x in sv]
        outer = [self._bar_frame(x)[0] + depth(x) * self._bar_frame(x)[2] for x in sv]
        band = common(self.yz_prism(inner + outer[::-1], 0.0, 1600.0), self.slab(-self.T_SIDE, 0.0))
        from ..s_ears import _unify
        band = common(band, self.roof_under)                        # nothing above the roof's underside (round 36)
        for sh in (self.tak, self.takf):                            # the band stops at the roof (bars seated inside, round 35)
            if sh is not None:
                band = cut(band, sh)
        if self.sidoskar is not None:
            # filler 3 fuzz: on a svep ahead of the side tip (TAND1200_S60: 45) the band started inside the sidoskär's nose
            # and overlapped it (1.0 cm3 a side); the sidoskär wins, as the roof does
            band = cut(band, self.sidoskar)
        self.side = _unify(cut(fuse(self.side, band), slots))      # one face per side of the plate (the flat is its outline)
        self.BAR_P, self.BAR_GAP, self.BAR_H, self.BAR_W, self.BAR_D = p, gap, H, W, W
        self.SLOT_CLEAR, self.SLOT_EDGE, self.BAR_STICK = clear, edge, stick
        self.BAR_SEAT, self.BAR_INSET, self.BAR_V_SH = seat, max(-v_min, 0.0), v_sh
        # the deck under the bars' inner faces is not bucket volume (ISO 7451 to the bars, where the load rests)
        self.SCREEN_DECK = None
        if v_min < -1.0:
            sv_ = np.linspace(0.0, ss[-1] + W / 2, 160)
            d_in = [self._bar_frame(x)[0] + v_min * self._bar_frame(x)[2] for x in sv_]
            d_out = [self._bar_frame(x)[0] + 2.0 * self._bar_frame(x)[2] for x in sv_]
            self.SCREEN_DECK = common(self.yz_prism(d_in + d_out[::-1]), self.between(-self.T_SIDE))
        # 17 Mittplåt (banana): auto from an inner width of 900 (UTKAST)
        bn = sc.get('banana') or {}
        w_in = 2 * self.Xout(0.0, 0.0, -self.T_SIDE)
        on = bn.get('enabled')
        if on is None:
            on = w_in > float(bn.get('auto_from') or 900.0)
        self.banana = None
        if on:
            tb = float(bn.get('t') or self.T_SIDE)
            b_in = float(bn.get('inner') if bn.get('inner') is not None else 15.0)
            a0, a1 = ss[0] - W / 2 - edge, ss[-1] + W / 2 + edge
            sv = np.linspace(max(a0, 0.0), a1, 120)
            inner = [self._bar_frame(x)[0] + (v_min - b_in) * self._bar_frame(x)[2] for x in sv]
            outer = [self._bar_frame(x)[0] + e_full * self._bar_frame(x)[2] for x in sv]
            ban = self.yz_prism(inner + outer[::-1], -tb / 2, tb / 2)
            ban = common(ban, self.roof_under)                      # nothing above the roof's underside (round 36)
            for sh in (self.tak, self.takf):                        # it stops at the roof and Det 5
                if sh is not None:
                    ban = cut(ban, sh)
            self.banana = cut(ban, slots)
            self.BANANA = dict(t=tb, inner=b_in, outer=e_full, s0=float(a0), s1=float(a1))
        seat_txt = ('seated flush with the cutter (the sides\' lower edge on its underside, the bars %.0f inside the svep '
                    'line)' % self.BAR_INSET) if seat == 'flush' else 'on the svep line'
        ban_txt = ('; banana plate t%g on the centre line, %g inside the bars to the sides\' lower edge'
                   % (self.BANANA['t'], self.BANANA['inner'])) if self.banana is not None else ''
        self.notes.append('Gallerskopa (UTKAST): %d kamprofil bars %gx%g (Borox profile: foot %g, top %g, R %.1f; %s) at %.0f '
                          'pitch, gaps %.0f at the shoulders; %.0f mm2 = %.2f kg/m; %s; through slots (%.1f clearance) in the '
                          'sides, %.0f of side below the slots; square-cut ends %g out of the sides\' outer faces, welded round '
                          'from outside (Filip round 34)%s.'
                          % (len(self.bars), H, W, W1, W2, R_top,
                             'rounded top inwards, chamfered foot outwards' if dome_in else 'chamfered foot inwards, rounded top outwards',
                             p, gap, self.BAR_AREA, self.BAR_AREA * 7.85e-3, seat_txt, clear, edge, stick, ban_txt))

    def _parts(self):
        T, Ri, C = self.T_SV, self.Ri, self.C
        tpl = self.tpl
        P = {}
        # 03 Sida, 12 Sidoskär, 06 Sidoslit (+X side; mirrored at the end)
        if self.HAS_SIDOSKAR:
            self.side = common(self.yz_prism(tpl['side'], 0.0, 1600.0), self.slab(-self.T_SIDE, 0.0))
            self.sidoskar = common(self.yz_prism(tpl['sidoskar'], 0.0, 1600.0), self.slab(-self.T_SIDE, -self.T_SIDE + self.T_SK))
        else:
            # one side plate over the band's outline as well (Filip round 35), its own thickness, flush with the cutter
            from shapely.geometry import Polygon
            u_ = Polygon(tpl['side']).buffer(0.05, join_style=2).union(Polygon(tpl['sidoskar']).buffer(0.05, join_style=2))
            u_ = u_.buffer(-0.05, join_style=2)
            # round 36: nothing above the roof's underside (the band stood 0.7 above it and notched the roof)
            r0, dd, nn = np.asarray(self.roof_back, float), np.asarray(self.d, float), np.asarray(self.nu, float)
            below = Polygon([r0 - 3000 * dd, r0 + 3000 * dd, r0 + 3000 * dd - 3000 * nn, r0 - 3000 * dd - 3000 * nn])
            u_ = u_.intersection(below)
            if u_.geom_type != 'Polygon':
                u_ = max(u_.geoms, key=lambda g: g.area)
            self.SIDE_OUTLINE = [list(q) for q in list(u_.exterior.coords)[:-1]]
            self.side = common(self.yz_prism(self.SIDE_OUTLINE, 0.0, 1600.0), self.slab(-self.T_SIDE, 0.0))
            self.sidoskar = None
            self.notes.append('No 12 sidoskär (Filip round 35: not on a sållskopa): the side plate takes the band\'s outline to '
                              'the front, t%g %s; the cutter ends flush with the sides\' outer faces.'
                              % (self.T_SIDE, self.spec['materials'].get('03', '')))
        self.sidoslit = common(self.yz_prism(tpl['sidoslit'], 0.0, 1600.0), self.slab(0.0, self.T_SL))
        # The outlines are side views, so the plate edges come out cut along X: bevelled by the side tilt against the plate.
        # A plasma cut is square. When the bevel over the side's thickness exceeds 0.5 mm (VA500's ~15 deg sides: 2.6;
        # VA900's 1.8 deg: 0.3, its shop flats are the side-view outlines), each plate becomes the largest square-edged plate inside its mating geometry: no edge
        # overlaps a neighbour, the wedge gaps (up to t x tan(tilt)) are welded.
        bevel = self.T_SIDE * math.tan(math.radians(self.tilt_deg))
        self.square_edges = bevel > 0.5
        if self.square_edges:
            from ...geom.flats import square_edged
            pl = lambda off: np.array([self.Xout(0, 0, off), 0, 0])
            self.side = square_edged(self.side, pl(-self.T_SIDE), pl(0.0), self.n_out)
            if self.sidoskar is not None:
                self.sidoskar = square_edged(self.sidoskar, pl(-self.T_SIDE), pl(-self.T_SIDE + self.T_SK), self.n_out)
            self.sidoslit = square_edged(self.sidoslit, pl(0.0), pl(self.T_SL), self.n_out)
            self.notes.append('Sides lean %.1f deg: the side, sidoskär and sidoslit are square-edged plates inside their mating '
                              'geometry; wedge gaps up to %.1f mm (t%g) at their edges are welded.'
                              % (self.tilt_deg, self.T_SK * math.tan(math.radians(self.tilt_deg)), self.T_SK))
        # 01 Svep: floor, arc, back straight up past the roof; sides flush outside; top to the roof underside
        top = self.Z_top_in + 60.0
        ap = lambda R, ph: C + R * np.array([math.sin(ph), -math.cos(ph)])
        q = math.pi / 4
        Y0 = self.Y0
        segs = [('L', np.array([Y0, 0.0]), ap(Ri, 0)), ('A', ap(Ri, 0), ap(Ri, q), ap(Ri, 2 * q)),
                ('L', ap(Ri, 2 * q), np.array([self.Y_back, top])), ('L', np.array([self.Y_back, top]), np.array([self.Y_back + T, top])),
                ('L', np.array([self.Y_back + T, top]), ap(Ri + T, 2 * q)), ('A', ap(Ri + T, 2 * q), ap(Ri + T, q), ap(Ri + T, 0)),
                ('L', ap(Ri + T, 0), np.array([Y0, -T])), ('L', np.array([Y0, -T]), np.array([Y0, 0.0]))]
        sv = common(self.yz_prism_segs(segs), self.between(0.0))
        self.roof_under = halfspace(np.array([0.0, *self.roof_back]), np.array([0.0, *(-self.nu)]))
        self.svep = common(sv, self.roof_under)
        # 02 Tak: bent plate on the roof line from the svep's outside, flat / 90 deg bend / flange (developed lengths)
        rf = self.spec['roof']
        bd = rf['bend']
        self.RI, self.KF = bd['ri'], bd['k']
        self.BA = math.pi / 2 * (self.RI + self.KF * self.T_TAK)
        d, nu, Tt, RI = self.d, self.nu, self.T_TAK, self.RI
        s0 = (self.Y_back + T - self.roof_back[0]) / d[0]
        ext = 0.0
        if self.SCREEN_FLUSH:
            # Filip round 36: no svep - the roof's back end flush with the side band's outer line (the cutter's underside
            # depth outside the svep line), the flat longer by the difference so the bend and flange stay where they were
            s0_flush = (self.Y_back + self.T_SKAR - self.roof_back[0]) / d[0]
            ext = s0 - s0_flush
            s0 = s0_flush
        self.P_back = self.roof_back + s0 * d
        ftb, length = rf.get('flat_to_bend'), rf.get('length')
        if ext and ftb is not None:
            ftb, length = float(ftb) + ext, (float(length) + ext if length is not None else None)
            self.notes.append('Roof back end flush with the sides\' back edge (no svep): the flat %.1f longer (round 36).' % ext)
        if ftb is None:
            # rule (profile inputs): the flange's inner face `flange_behind_face` behind the sidoskär's face (perpendicular to
            # the roof); VA900 stor: 770 from the back end puts it 34.5 behind, so the sidoskär tops stand 24.5 proud of the
            # 10 mm flange
            fc = self.tpl.get('face')
            if not fc:
                raise ValueError('VA roof.flat_to_bend is empty and the template has no sidoskär face')
            fp, fd = _A(fc['point']), _A(fc['dir'])
            M = np.array([[d[0], -fd[0]], [d[1], -fd[1]]])
            s_face = float(np.linalg.solve(M, fp - self.P_back)[0])
            back = float(rf.get('flange_behind_face', 34.5))
            ftb = s_face - back - RI + self.BA / 2
            self.notes.append('Roof bend line %.1f from the back end (developed): the flange inside %.1f behind the sidoskär face.'
                              % (ftb, back))
        if length is None:
            length = ftb + float(rf.get('flange') or 140.0)
        if rf.get('length') is not None and 'roof_front' in self.__dict__ and self.tpl.get('face'):
            # a fixed roof length (the shop's flat) on a longer floor leaves the flange behind the side's top-front corner,
            # where it cuts through the side plates (tandskopa 5 t at floor 500: 5.3 cm3, away fuzz). Lengthen the roof's
            # flat part so the flange's inner face stands T_SK ahead of that corner, and say so.
            s_corner = float((self.roof_front - self.P_back) @ d)
            s_flange_in = float(ftb) - self.BA / 2 + RI          # the flange's inner face along the roof, from the back end
            need = s_corner + self.T_SK - s_flange_in
            if need > 0.5:
                ftb, length = float(ftb) + need, float(length) + need
                self.warnings.append('Roof lengthened %.1f (flat to bend %.1f, length %.1f): at roof.length %.1f the flange '
                                     'stood behind the side\'s front and cut through the side plates. Set roof.length and '
                                     'roof.flat_to_bend for this floor.' % (need, ftb, length, float(rf['length'])))
        self.ROOF_FTB, self.ROOF_LEN = float(ftb), float(length)
        self.L1 = ftb - self.BA / 2                                    # straight part, inner face
        self.L2 = length - ftb - self.BA / 2                           # flange straight
        P1 = self.P_back + self.L1 * d
        self.Cb = Cb = P1 - RI * nu
        P2 = Cb + RI * d
        P3 = P2 - self.L2 * nu
        mid_dir = unit(nu + d)
        self.P1, self.P2, self.P3 = P1, P2, P3
        segs = [('L', self.P_back, P1), ('A', P1, Cb + RI * mid_dir, P2), ('L', P2, P3), ('L', P3, P3 + Tt * d),
                ('L', P3 + Tt * d, P2 + Tt * d), ('A', P2 + Tt * d, Cb + (RI + Tt) * mid_dir, P1 + Tt * nu),
                ('L', P1 + Tt * nu, self.P_back + Tt * nu), ('L', self.P_back + Tt * nu, self.P_back)]
        tak = common(self.yz_prism_segs(segs), self.between(0.0))
        clear = float(rf.get('notch_clear', 0.0))
        self.sidoskar_both = [self.sidoskar, mirror_x(self.sidoskar)] if self.sidoskar is not None else []
        for sk in self.sidoskar_both:                                  # no sidoskär: the side stays under the roof (round 36)
            tak = cut(tak, sk)
        self.tak = tak
        _no_empty_parts({'02 Tak': tak})                   # filler 3 fuzz: an empty roof crashed the ears' fit below
        if clear:
            self.warnings.append('Roof notch clearance %.1f mm is not applied yet: the notch is the sidoskär itself.' % clear)
        # 05 Takförstärkning (tandskopa, the PL Det 5 rule): a bent plate whose short leg meets the roof flange's lower edge
        # edge to edge and whose long leg runs up to the roof's underside - a closed box under the roof front
        self.takf = None
        stf = rf.get('stiffener') or {}
        if stf.get('enabled') is not False:                            # Filip round 31: always, it closes the box (empty = on)
            self._roof_stiffener(stf)
        if self.sidoskar is None:
            self._side_closes_box()
        # 07 Skär: under the sidoskär noses, top flush with the floor, flush with the sidoskär outsides (without a sidoskär:
        # with the sides' outsides, Filip round 35)
        sk_pts = [(-self.L_NOSE, 0.0), (self.Y0, 0.0), (self.Y0, -self.T_SKAR), (-self.L_NOSE, -self.T_SKAR)]
        self.skar = common(self.yz_prism(sk_pts), self.between((-self.T_SIDE + self.T_SK) if self.HAS_SIDOSKAR else 0.0))
        # 11 Teeth on the cutter plate (tandskopa, Filip round 19)
        self.teeth = None
        tp = self.spec.get('teeth') or {}
        if tp.get('enabled'):
            self._teeth_pending = tp
        # 13 Slitlist: cross ribs under the svep (Filip 2026-11-27): Hardox 500, the first `first_gap` behind the skär, then
        # `gap` between ribs, along the floor and round the radius until it ends ("until the sweep radius tangents out ish")
        wr = self.spec['wear_ribs']
        self.ribs, self.rib_s = [], []
        if wr.get('enabled', True) and self.SCREEN:
            self.notes.append('Sållskopa: no wear ribs (there is no svep plate under the bars).')
        if wr.get('enabled', True) and not self.SCREEN:
            w = wr.get('width')
            if w in (None, 0):
                w = _rib_width(self.T_RIB, self.warnings)
            w, g0, g = float(w), float(wr['first_gap']), float(wr['gap'])
            Ro = Ri + T
            s_end = self.Yc - self.Y0 + Ro * math.pi / 2               # end of the radius on the svep's outside
            if self.RIB_KIND == 'plate':                               # double bottom: one plate over the same span
                w = s_end - g0
                self.rib_s.append((g0, s_end))
            s = g0 if self.RIB_KIND != 'plate' else s_end + 1.0
            while s + w <= s_end + 1e-6:
                self.rib_s.append((s, s + w))
                s += w + g
            for sa, sb in self.rib_s:
                self.ribs.append(common(self.yz_prism_segs(self._rib_segs(sa, sb)), self.between(0.0)))
            self.rib_w = w
        # 08 Ears (S70 for the bent roof): the front leg against the flange's outer face, the base on the roof's top
        cp = self.spec['coupler']
        self.Q0 = self.P_back + Tt * nu + (self.L1 + RI + Tt) * d     # roof top face line meets the flange outer face
        if cp['type'] in ('S_GRIND', 'PIN_ON'):
            # plain S-class ears (families/s_ears.py, Filip rounds 11-14): seat on the roof top, front pin centred on the
            # roof's front flange
            leg = None
            if cp.get('leg', True):
                # Filip round 16: a leg down the flange's front face, the flange minus `leg_short` (15): the flange's outer
                # face reaches Tt + RI + L2 below the roof's top face
                leg = Tt + RI + self.L2 - float(cp.get('leg_short', 15.0))
            # Filip rounds 26-27, 34-35: centred on the flange; if the plate does not fit on the roof, its tail is trimmed
            # (down to a symmetrical standard ear), then the coupler moves ahead of the front (at most 2 x the pin)
            from ..s_ears import fit_ears
            R = fit_ears(cp, self.Q0, -d, nu, Tt, self.tak, leg_depth=leg, leg_tip=float(cp.get('leg_tip', 15.0)))
            self.EAR_FIT = R.FIT                                   # (tail trimmed, moved ahead) mm
            self.notes += R.notes
            self.warnings += R.warnings
            self.ear, self.EAR_IN, self.EAR_T, self.EAR_CC = R.ears[1], R.EAR_IN, R.T_EAR, R.EAR_CC
            self.ear_holes = [(R.PIN_FRONT, 2 * R.EAR_R), (R.PIN_REAR, 2 * R.EAR_R)]
            self.coupler_name = R.tag
            self.coupler_std = dict(size=R.size, std=R.std)
        elif cp['type'] == 'S70_VA_BENT_ROOF':
            self._ear_s70_template(cp, d, nu, Tt)
        else:
            raise ValueError('VA: coupler %r has no builder' % cp['type'])
        from ..s_ears import roof_support
        self.EAR_INSIDE_ROOF = roof_support(self.ear, self.tak, np.array([0.0, *self.Q0]), np.array([0.0, *(-d)]))
        if self.EAR_INSIDE_ROOF < -0.5:                 # Filip round 26: ear plates never go past the roof
            self.warnings.append('The %s ear plate reaches %.0f mm past the roof\'s back end. Ear plates never go past the '
                                 'roof (Filip round 26): the bucket is too small for this coupler class.'
                                 % (self.coupler_name, -self.EAR_INSIDE_ROOF))
        if getattr(self, '_teeth_pending', None):
            from .teeth import build_teeth
            self.teeth = build_teeth(self, self._teeth_pending)
            self.notes += self.teeth['notes']
            self.warnings += self.teeth['warnings']
            if self.sidoskar is None:                                  # no sidoskär: the notch comes out of the side
                self.side = cut(self.side, self.teeth['notch'])
            else:
                self.sidoskar = cut(self.sidoskar, self.teeth['notch'])
            if self.square_edges and self.sidoskar is not None:
                # the notch is cut along X; on leaning sides that bevels its edges (VA500 with J300: Fusion mock 1.2 mm
                # off, away fuzz): square-edge the plate again, as above
                from ...geom.flats import square_edged
                pl_ = lambda off: np.array([self.Xout(0, 0, off), 0, 0])
                self.sidoskar = square_edged(self.sidoskar, pl_(-self.T_SIDE), pl_(-self.T_SIDE + self.T_SK), self.n_out)
            self.sidoskar_both = [self.sidoskar, mirror_x(self.sidoskar)] if self.sidoskar is not None else []
            over = self.teeth['over_end']
            if over > 0.5 and self._teeth_pending.get('extend_lip', True):
                # Filip round 21: the outer teeth stay centred on the sidoslit; the cutter plate grows at each end so it
                # fills the outer adapters (its ends stay parallel to the sides)
                off = (self.T_SK - self.T_SIDE) + over / self.kn
                sk_pts = [(-self.L_NOSE, 0.0), (self.Y0, 0.0), (self.Y0, -self.T_SKAR), (-self.L_NOSE, -self.T_SKAR)]
                self.skar = common(self.yz_prism(sk_pts), self.between(off))     # off: from the side's outer face
                self.notes.append('Cutter plate %.1f longer at each end: it fills the outer adapters (round 21).' % over)
        # 16 Sållstänger: a screen bucket (sållskopa) has round bars instead of the svep plate (away work 2026-11-29)
        self.bars, self.banana = [], None
        if self.SCREEN:
            self._screen_bars()
            if self.square_edges and self.BAR_KIND == 'kamprofil':
                # the slots and the band are cut along X; on leaning sides (VA500: 14.8 deg) that bevels them (Fusion mock
                # 1.0 mm off, round 31 sweep): square-edge the side again, as above. A slot then takes the union of its
                # outlines on both faces, which a square-cut slot needs to pass the bar along X. Not on the round bars'
                # edge notches: the boolean of the two face prisms comes out empty there (elliptic notch edges), and they
                # keep the bevel they have had since the away work (2.6 mm on VA500; the mock stays within 1 mm)
                from ...geom.flats import square_edged
                from ..s_ears import _unify
                pl_ = lambda off: np.array([self.Xout(0, 0, off), 0, 0])
                self.side = _unify(square_edged(_unify(self.side), pl_(-self.T_SIDE), pl_(0.0), self.n_out))
        # assembly (GA frame)
        if not self.SCREEN:
            P['01 Svep'] = self.svep
        P['02 Tak'] = self.tak
        if self.takf is not None:
            P['05 Takförstärkning'] = self.takf
        P['03 Sida H'], P['03 Sida V'] = self.side, mirror_x(self.side)
        self.HAS_SIDOSLIT = (self.spec.get('sidoslit') or {}).get('enabled', True) is not False
        if self.HAS_SIDOSLIT and self.SCREEN and getattr(self, 'BAR_KIND', None) == 'kamprofil':
            # the kamprofil bars run through the sides and stand out of them to be welded (Filip round 34): no wear plate on
            # the sides' outsides there, as the shop's own sållskopa (SALL_S40) has none (round 34 sweep: VA500 with bars)
            self.HAS_SIDOSLIT = False
            self.notes.append('No 06 sidoslit on a kamprofil bottom: the bars run through the sides and stand out of them to be '
                              'welded round (the shop\'s sållskopa has none either).')
        elif self.HAS_SIDOSLIT:
            P['06 Sidoslit H'], P['06 Sidoslit V'] = self.sidoslit, mirror_x(self.sidoslit)
        else:
            self.notes.append('No 06 sidoslit (sidoslit.enabled: false; the shop\'s S40 sållskopa has the front band only).')
        P['07 Skär'] = self.skar
        P['08 Öra H'], P['08 Öra V'] = self.ear, mirror_x(self.ear)
        if self.sidoskar_both:
            P['12 Sidoskär H'], P['12 Sidoskär V'] = self.sidoskar_both
        for i, r in enumerate(self.ribs):
            P['14 Slitplåt botten' if self.RIB_KIND == 'plate' else '13 Slitlist %02d' % (i + 1)] = r
        for i, (b_, _, _) in enumerate(self.bars):
            P['16 Sållstång %02d' % (i + 1)] = b_
        if getattr(self, 'banana', None) is not None:
            P['17 Mittplåt'] = self.banana
        if self.teeth:
            for i, (a_, t_) in enumerate(zip(self.teeth['adapters'], self.teeth['tips'])):
                P['11 Tandhållare %02d' % (i + 1)] = a_
                P['11 Tand %02d' % (i + 1)] = t_
        self.parts_ga = P
        _no_empty_parts(P)
        # final frame: origin at the cutting edge's front-bottom centre
        self.FINAL = gp_Trsf()
        self.FINAL.SetTranslation(gp_Vec(0.0, self.L_NOSE, self.T_SKAR))

    def _roof_stiffener(self, stf):
        """05 Takförstärkning, built as the square-cut bent plate it is (Filip round 25: the shop's flat was cut long and
        trimmed at fit-up; it must fit as cut). Legs as on the shop's flat (to the bend line), bend `deg` (PL Det 5: 42).
        Placed by contact, so the plate as cut from its flat seats without overlap:
          - the flange's lower end rests on the short leg's upper face, the leg's front end flush with the flange's outer
            face (outside corner joint);
          - the first leg's direction is solved so the long leg's inner corner touches the roof's underside, leaving a
            wedge on the outside for the weld.
        Full width between the side planes, then cut by the sides and the sidoskär (their inner faces are its ends)."""
        from ...geom.bend import bent_strip
        flange = self.ROOF_LEN - self.ROOF_FTB                         # the roof flange, developed from its bend line
        stf = dict(stf)
        ruled = [k for k in ('leg_flange', 'leg_roof') if stf.get(k) is None]
        if ruled:                                                     # round 31 draft rule (UTKAST): the tandskopa's 90 / 161 on its 80 flange
            stf.setdefault('leg_flange', None)
            stf.setdefault('leg_roof', None)
            stf['leg_flange'] = stf['leg_flange'] if stf['leg_flange'] is not None else round(flange + 10.0, 1)
            stf['leg_roof'] = stf['leg_roof'] if stf['leg_roof'] is not None else round(2.0 * flange, 1)
            self.notes.append('Roof stiffener legs by the draft rule (UTKAST, round 31): short = flange + 10 = %g, long = '
                              '2 x flange = %g (the tandskopa 5 t: 90 / 161 on its 80 flange).' % (stf['leg_flange'], stf['leg_roof']))
        d, nu, Tt = self.d, self.nu, self.T_TAK
        T5 = float(stf.get('t') or Tt)
        DEG = float(stf.get('deg', 42.0))
        bd = stf.get('bend') or self.spec['roof']['bend']
        ri, kf = float(bd['ri']), float(bd['k'])
        th = math.radians(DEG)
        BA = th * (ri + kf * T5)
        leg_mid = lambda flat: float(flat) - BA / 2 + (ri + T5 / 2) * math.tan(th / 2)
        L1, L2 = leg_mid(stf['leg_flange']), leg_mid(stf['leg_roof'])
        ub = -d
        P_ol = self.P3 + Tt * d                                       # the flange's outer lower corner
        from ...geom.bend import contact_strip
        cs = contact_strip(P_ol, ub, nu, Tt, T5, L1, L2, DEG, self.roof_back)
        if cs is None:
            self.warnings.append('Roof stiffener: legs %g / %g at %g deg cannot reach the roof underside: not built. Give '
                                 'longer legs [roof.stiffener.leg_flange, leg_roof] or leave them empty for the rule.'
                                 % (stf['leg_flange'], stf['leg_roof'], DEG))
            return
        th1, s1, s2, S, V, E = cs['th1'], cs['s1'], cs['s2'], cs['S'], cs['V'], cs['E']
        segs, C5 = bent_strip(S, s1, L1, E, s2, T5, ri, ext_end=0.0)
        takf = common(self.yz_prism_segs(segs), self.between(0.0))
        for sh in [self.side, mirror_x(self.side)] + list(self.sidoskar_both):
            takf = cut(takf, sh)
        over = volume(common(takf, self.tak))
        if over > 1.0:
            self.warnings.append('Roof stiffener overlaps the roof by %.0f mm3: check its placement.' % over)
        a_roof, wedge = cs['roof_angle'], cs['roof_wedge']
        self.takf = takf
        self.TAKF = dict(t=T5, deg=DEG, ri=ri, k=kf, L1=L1, L2=L2, th1=math.degrees(th1), Q1=S, Q2=V, Q3=E, s1=s1, s2=s2,
                         C5=C5, BA=BA, legs=(float(stf['leg_flange']), float(stf['leg_roof'])), bend=bd, t_end=L2,
                         roof_angle=a_roof, roof_wedge=wedge, flange_gap=cs['flange_gap'], overlap_mm3=over)
        self.notes.append('Roof stiffener (05): legs %g / %g, bend %g deg (the PL Det 5 bend; Filip round 25: free to fit). '
                          'Square-cut and placed by contact: the flange rests on the short leg, its front flush with the '
                          'flange\'s outside (%.1f mm under the flange\'s inner corner); the long leg meets the roof at %.1f deg, '
                          'its inner corner touching, a %.1f mm wedge outside for the weld. Between the side planes, cut round '
                          'the sides and the sidoskär.' % (stf['leg_flange'], stf['leg_roof'], DEG, Tt * math.tan(abs(th1)),
                                                          a_roof, wedge))

    def _ear_s70_template(self, cp, d, nu, Tt):
        """S70 'VA-planer stor bockat tak' ear from the template: the front leg against the flange's outer face, the base on
        the roof's top."""
        self.EAR_IN, self.EAR_T = float(cp['ear_inside']), float(cp['ear_t'])
        ear = self.tpl['ear']
        e2 = lambda p: self.Q0 + (p[0] - ear['leg_x']) * (-d) + (p[1] - ear['base_y']) * nu
        x0, x1 = self.EAR_IN / 2, self.EAR_IN / 2 + self.EAR_T
        body = prism(face(poly_segs([np.array([x0, *e2(p)]) for p in ear['outline']])), (x1 - x0, 0, 0))
        self.ear_holes = []
        holes = sorted(ear['holes'], key=lambda h: h[0])                  # front hole first (DXF x runs backwards)
        cc_want = cp.get('pin_cc')
        if cc_want and len(holes) == 2:
            f_, r_ = np.array(holes[0][:2]), np.array(holes[1][:2])
            r_new = f_ + unit(r_ - f_) * float(cc_want)
            if np.linalg.norm(r_new - r_) > 1e-9:
                self.notes.append('S70 pin centres %.2f (template %.2f): the rear hole moves along the ear, its boss stays.'
                                  % (float(cc_want), float(np.linalg.norm(r_ - f_))))
            holes = [holes[0], [r_new[0], r_new[1], holes[1][2]]]
        for hx, hy, hd in holes:
            c = e2((hx, hy))
            cyl = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x0 - 5, float(c[0]), float(c[1])), gp_Dir(1, 0, 0)), hd / 2, self.EAR_T + 10).Shape()
            body = cut(body, cyl)
            self.ear_holes.append((c, hd))
        self.ear = body
        hc = [h[0] for h in self.ear_holes]
        self.EAR_CC = float(np.linalg.norm(hc[0] - hc[1])) if len(hc) == 2 else 0.0
        self.coupler_name = 'S70'

    def out_pt(self, s, r=0.0):
        """Point on the svep's outer surface at developed length s (measured on the outer surface from the front edge),
        moved r outwards along the normal."""
        T, Ro = self.T_SV, self.Ri + self.T_SV
        Lfo = self.Yc - self.Y0                                          # floor length on the outside
        if s <= Lfo:
            return np.array([self.Y0 + s, -T - r])
        ph = (s - Lfo) / Ro
        return self.C + (Ro + r) * np.array([math.sin(ph), -math.cos(ph)])

    def _rib_segs(self, sa, sb):
        """Closed section of a cross rib between sa and sb on the svep's outside, thickness T_RIB (lines on the floor,
        arcs on the radius)."""
        t, Yc = self.T_RIB, self.Yc - self.Y0                            # Yc here: the floor's developed length

        def path(r, a, b):
            out = []
            cuts = [a] + ([Yc] if a < Yc < b else []) + [b]
            for u, v in zip(cuts, cuts[1:]):
                if v <= Yc + 1e-9:
                    out.append(('L', self.out_pt(u, r), self.out_pt(v, r)))
                else:
                    out.append(('A', self.out_pt(u, r), self.out_pt((u + v) / 2, r), self.out_pt(v, r)))
            return out
        inner = path(0.0, sa, sb)
        outer = [(q[0],) + tuple(q[1:][::-1]) for q in path(t, sa, sb)[::-1]]
        return inner + [('L', self.out_pt(sb, 0.0), self.out_pt(sb, t))] + outer + [('L', self.out_pt(sa, t), self.out_pt(sa, 0.0))]

    def rib_length(self, s, r=0.0):
        """Rib length across the bucket at developed length s (between the sides' outer planes, at offset r)."""
        P = self.out_pt(s, r)
        return 2 * self.Xout(P[0], P[1])

    def final(self, shape):
        return transform(shape, self.FINAL)

    # ------------------------------------------------------------------ report
    def widths(self):
        x_in = lambda Y, Z: self.Xout(Y, Z, -self.T_SIDE)
        sk_out = lambda Y, Z: self.Xout(Y, Z, (-self.T_SIDE + self.T_SK) if self.HAS_SIDOSKAR else 0.0)
        Y0 = self.Y0
        return dict(over_sidoskar_front=2 * sk_out(Y0, 0), over_sidoskar_nose=2 * sk_out(-self.L_NOSE, 0),
                    inner_front=2 * x_in(Y0, 0), inner_nose=2 * x_in(-self.L_NOSE, 0),
                    inner_top_front=2 * x_in(*self.roof_front), svep_front=2 * self.Xout(Y0, -self.T_SV / 2),
                    svep_top=2 * self.Xout(self.Y_back + self.T_SV / 2, self.Z_top_mid),
                    outer_back_top=2 * self.Xout(*self.roof_back),
                    **(dict(clear_sidoslit_tips=2 * self.Xout(*self.sidoslit_tip()),
                            over_sidoslit_tips=2 * self.Xout(*self.sidoslit_tip(), self.T_SL))
                       if getattr(self, 'HAS_SIDOSLIT', True) else {}))

    def meta(self):
        w = self.widths()
        m = dict(width=self.W, X0=self.X0, tilt_deg=self.tilt_deg, b=self.b, c=self.c, Ri=self.Ri, L_svep=self.L_SW,
                 ear_rear_inside_roof=self.EAR_INSIDE_ROOF,
                 roll_deg=90.0, L_nose=self.L_NOSE, roof_L1=self.L1, roof_L2=self.L2, roof_BA=self.BA,
                 ear_inside=self.EAR_IN, ear_cc=self.EAR_CC,
                 sidoskar=1.0 if self.HAS_SIDOSKAR else 0.0)          # filler 4: the widths' labels say over what
        m.update(w)
        return m
