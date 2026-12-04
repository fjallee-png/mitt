import numpy as np, math
from OCP.STEPControl import STEPControl_Reader
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID, TopAbs_FACE
from OCP.TopoDS import TopoDS
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
import contextlib, os, shutil


@contextlib.contextmanager
def occ_path(fn, write):
    """An ASCII path OpenCascade can open for `fn` (bucketgen/textsafe.py): OCCT takes a narrow string, so a folder with
    å ä ö (a Swedish Windows profile) is entered as the working directory and the file named in ASCII there."""
    fn = os.path.abspath(fn)
    if fn.isascii():
        yield fn
        return
    d, base = os.path.split(fn)
    tmp = '_bg_occ_%d%s' % (os.getpid(), os.path.splitext(base)[1])
    cwd = os.getcwd()
    os.chdir(d)
    try:
        if not write:
            shutil.copyfile(base, tmp)
        yield tmp
        if write:
            os.replace(tmp, base)
    finally:
        if os.path.exists(os.path.join(d, tmp)):
            os.remove(os.path.join(d, tmp))
        os.chdir(cwd)


def read_step(p):
    with occ_path(p, write=False) as q:
        r=STEPControl_Reader(); r.ReadFile(q); r.TransferRoots(); return r.OneShape()
def solids(s):
    out=[]; ex=TopExp_Explorer(s,TopAbs_SOLID)
    while ex.More(): out.append(TopoDS.Solid(ex.Current())); ex.Next()
    return out
def tris(shape, defl=1.0):
    BRepMesh_IncrementalMesh(shape, defl, False, 0.3, True)
    out=[]; ex=TopExp_Explorer(shape,TopAbs_FACE)
    while ex.More():
        f=TopoDS.Face(ex.Current()); loc=TopLoc_Location(); T=BRep_Tool.Triangulation_s(f,loc)
        if T is not None:
            tr=loc.Transformation()
            P=[T.Node(i).Transformed(tr) for i in range(1,T.NbNodes()+1)]
            P=np.array([[p.X(),p.Y(),p.Z()] for p in P])
            for i in range(1,T.NbTriangles()+1):
                a,b,c=T.Triangle(i).Get(); out.append(P[[a-1,b-1,c-1]])
        ex.Next()
    return np.array(out)
def render(parts, fname, views, title='', size=(16,10)):
    """parts: list of (tris, color); views: list of (elev, azim, label)"""
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    allp=np.concatenate([t.reshape(-1,3) for t,_ in parts]); lo,hi=allp.min(0),allp.max(0); c=(lo+hi)/2; r=(hi-lo).max()/2
    n=len(views); cols=min(n,2); rows=math.ceil(n/cols)
    fig=plt.figure(figsize=size,dpi=90)
    light=np.array([0.4,-0.5,0.8]); light/=np.linalg.norm(light)
    for i,(el,az,lab) in enumerate(views):
        ax=fig.add_subplot(rows,cols,i+1,projection='3d')
        for t,col in parts:
            nrm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); ln=np.linalg.norm(nrm,axis=1,keepdims=True); ln[ln==0]=1; nrm/=ln
            sh=0.35+0.65*np.abs(nrm@light)
            base=np.array(matplotlib.colors.to_rgb(col))
            fc=np.clip(base[None,:]*sh[:,None],0,1)
            pc=Poly3DCollection(t,facecolors=fc,edgecolors='none',linewidths=0); ax.add_collection3d(pc)
        ax.set_xlim(c[0]-r,c[0]+r); ax.set_ylim(c[1]-r,c[1]+r); ax.set_zlim(c[2]-r,c[2]+r)
        ax.view_init(elev=el,azim=az); ax.set_box_aspect((1,1,1)); ax.set_title(lab,fontsize=10)
        ax.set_xlabel('X'); ax.set_ylabel('Y'); ax.set_zlabel('Z')
    if title: fig.suptitle(title)
    fig.tight_layout(); fig.savefig(fname,facecolor='white'); plt.close(fig)

def tris_faces(shape, defl=1.0):
    """triangles plus the index of the B-rep face each belongs to"""
    BRepMesh_IncrementalMesh(shape, defl, False, 0.3, True)
    out=[]; fid=[]; ex=TopExp_Explorer(shape,TopAbs_FACE); k=0
    while ex.More():
        f=TopoDS.Face(ex.Current()); loc=TopLoc_Location(); T=BRep_Tool.Triangulation_s(f,loc)
        if T is not None:
            tr=loc.Transformation()
            P=[T.Node(i).Transformed(tr) for i in range(1,T.NbNodes()+1)]
            P=np.array([[p.X(),p.Y(),p.Z()] for p in P])
            for i in range(1,T.NbTriangles()+1):
                a,b,c=T.Triangle(i).Get(); out.append(P[[a-1,b-1,c-1]]); fid.append(k)
        k+=1; ex.Next()
    return np.array(out), np.array(fid)


def vertices(shape):
    """The shape's vertices as 3D points."""
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_VERTEX
    from OCP.TopoDS import TopoDS
    from OCP.BRep import BRep_Tool
    out, ex = [], TopExp_Explorer(shape, TopAbs_VERTEX)
    while ex.More():
        p = BRep_Tool.Pnt_s(TopoDS.Vertex(ex.Current()))
        out.append(np.array([p.X(), p.Y(), p.Z()]))
        ex.Next()
    return out
