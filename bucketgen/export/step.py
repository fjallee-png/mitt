"""STEP output: AP214 assembly with part names and colours (XCAF), and single bodies for the Fusion package."""
import contextlib
import os
import sys

from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.TDataStd import TDataStd_Name
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
from ..geom.occ_util import occ_path
from OCP.Quantity import Quantity_Color, Quantity_TypeOfColor
from OCP.Interface import Interface_Static
from OCP.TopLoc import TopLoc_Location

from ..model import DET

ASCII = str.maketrans({'å': 'a', 'ä': 'a', 'ö': 'o', 'Å': 'A', 'Ä': 'A', 'Ö': 'O'})


def colour(det):
    return DET.get(det, ('', '#888888'))[1]


@contextlib.contextmanager
def quiet():
    """OCCT's STEP writer prints transfer statistics straight to file descriptor 1; send them to /dev/null."""
    sys.stdout.flush()
    saved = os.dup(1)
    null = os.open(os.devnull, os.O_WRONLY)
    try:
        os.dup2(null, 1)
        yield
    finally:
        os.dup2(saved, 1)
        os.close(null)
        os.close(saved)


def write_assembly(fn, named):
    """named: name -> shape (final frame). Each part becomes a named, coloured component of one assembly."""
    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    asm = st.NewShape()
    TDataStd_Name.Set_s(asm, TCollection_ExtendedString(os.path.basename(fn)[:-5]))
    for nm, sh in named.items():
        lab = st.AddShape(sh, False)
        TDataStd_Name.Set_s(lab, TCollection_ExtendedString(nm.translate(ASCII)))
        h = colour(nm[:2]).lstrip('#')
        r_, g_, b2 = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        ct.SetColor(lab, Quantity_Color(r_, g_, b2, Quantity_TypeOfColor.Quantity_TOC_RGB), XCAFDoc_ColorType.XCAFDoc_ColorGen)
        st.AddComponent(asm, lab, TopLoc_Location())
    st.UpdateAssemblies()
    Interface_Static.SetCVal_s("write.step.unit", "MM")
    Interface_Static.SetCVal_s("write.step.schema", "AP214IS")
    with quiet():
        w = STEPCAFControl_Writer()
        w.SetNameMode(True)
        w.SetColorMode(True)
        w.Transfer(doc, STEPControl_AsIs)
        with occ_path(fn, write=True) as q:
            w.Write(q)


def write_body(fn, shape):
    with quiet():
        w = STEPControl_Writer()
        Interface_Static.SetCVal_s("write.step.unit", "MM")
        w.Transfer(shape, STEPControl_AsIs)
        with occ_path(fn, write=True) as q:
            w.Write(q)
