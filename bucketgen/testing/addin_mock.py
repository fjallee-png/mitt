"""Extends the strict Fusion-API mock (mock_adsk) with what the BucketGen add-in uses: command definitions, toolbar
panels, command inputs (tabs, groups, spinners, drop-downs, bool/string/text inputs), events, progress dialog and design
attributes. Used by tests/test_addin.py to drive the add-in like a user: open, change inputs, Check, Build, Edit."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mock_adsk'))
import adsk.core as core          # noqa: E402
import adsk.fusion as fusion      # noqa: E402


class _Event:
    def __init__(self):
        self.handlers = []

    def add(self, h):
        self.handlers.append(h)
        return True

    def fire(self, args):
        for h in list(self.handlers):
            h.notify(args)


class _Handler:
    def __init__(self):
        pass


for name in ('CommandCreatedEventHandler', 'InputChangedEventHandler', 'CommandEventHandler'):
    setattr(core, name, type(name, (_Handler,), {}))
for name in ('CommandCreatedEventArgs', 'InputChangedEventArgs', 'CommandEventArgs'):
    setattr(core, name, type(name, (), {'cast': staticmethod(lambda o: o)}))
core.DropDownStyles = type('DropDownStyles', (), {'TextListDropDownStyle': 0})
core.doEvents = lambda: None
import adsk                        # noqa: E402
adsk.doEvents = core.doEvents


class _Input:
    def __init__(self, id_, name, **kw):
        self.id, self.name = id_, name
        self.isVisible, self.isEnabled, self.tooltip = True, True, ''
        self.__dict__.update(kw)


class _Item:
    def __init__(self, name, sel):
        self.name, self.isSelected = name, sel


class _Items(list):
    @property
    def count(self):
        return len(self)

    def item(self, i):
        return self[i]

    def add(self, name, sel, icon=''):
        it = _Item(name, sel)
        if sel:
            for o in self:
                o.isSelected = False
        self.append(it)
        return it


class _DropDown(_Input):
    def __init__(self, id_, name):
        super().__init__(id_, name)
        self.listItems = _Items()

    @property
    def selectedItem(self):
        return next((i for i in self.listItems if i.isSelected), None)

    def select(self, name):
        for i in self.listItems:
            i.isSelected = (i.name == name)


class Inputs(list):
    def _add(self, inp):
        self.append(inp)
        return inp

    def addDropDownCommandInput(self, id_, name, style):
        return self._add(_DropDown(id_, name))

    def addTabCommandInput(self, id_, name):
        return self._add(_Input(id_, name, children=Inputs()))

    def addGroupCommandInput(self, id_, name):
        return self._add(_Input(id_, name, children=Inputs(), isExpanded=True))

    def addFloatSpinnerCommandInput(self, id_, name, unit, mn, mx, step, v):
        assert unit == '', 'unitless spinners only'
        assert mn <= v <= mx, '%s: initial %s outside %s..%s' % (id_, v, mn, mx)
        return self._add(_Input(id_, name, value=float(v), minimumValue=mn, maximumValue=mx))

    def addIntegerSpinnerCommandInput(self, id_, name, mn, mx, step, v):
        return self._add(_Input(id_, name, value=int(v), minimumValue=mn, maximumValue=mx))

    def addBoolValueInput(self, id_, name, is_check, res, v):
        return self._add(_Input(id_, name, value=bool(v)))

    def addStringValueInput(self, id_, name, v):
        return self._add(_Input(id_, name, value=str(v)))

    def addTextBoxCommandInput(self, id_, name, text, rows, ro):
        return self._add(_Input(id_, name, text=text))

    def itemById(self, id_):
        for i in self:
            if i.id == id_:
                return i
            ch = getattr(i, 'children', None)
            if ch is not None:
                r = ch.itemById(id_)
                if r is not None:
                    return r
        return None


class _CreatedEvent(_Event):
    def fire(self, args):                 # a command belongs to the document active when it is created
        args.command._design = core.Application.get().activeProduct
        super().fire(args)


class _ExecuteEvent(_Event):
    def fire(self, args):                 # while execute runs, Fusion treats the command's design specially (core.CMD)
        core.CMD['design'] = getattr(args.command, '_design', None)
        try:
            super().fire(args)
        finally:
            core.CMD['design'] = None


class Command:
    def __init__(self):
        self.commandInputs = Inputs()
        self.okButtonText = 'OK'
        self.inputChanged, self.execute, self.destroy = _Event(), _ExecuteEvent(), _Event()

    def setDialogInitialSize(self, w, h):
        pass


class _CmdDef:
    def __init__(self, id_):
        self.id = id_
        self.commandCreated = _CreatedEvent()

    def deleteMe(self):
        pass


class _CmdDefs(dict):
    def itemById(self, id_):
        return self.get(id_)

    def addButtonDefinition(self, id_, name, tip, res=''):
        d = _CmdDef(id_)
        self[id_] = d
        return d


class _Controls(dict):
    def itemById(self, id_):
        return self.get(id_)

    def addCommand(self, cd):
        c = _Input(cd.id, cd.id, isPromoted=False)
        c.deleteMe = lambda: None
        self[cd.id] = c
        return c


class _Panels:
    def __init__(self):
        self.p = {}

    def itemById(self, id_):
        return self.p.setdefault(id_, _Input(id_, id_, controls=_Controls()))


class _Prog:
    def __init__(self):
        self.progressValue, self.message, self.isCancelButtonShown, self.wasCancelled = 0, '', False, False

    def show(self, *a):
        return True

    def hide(self):
        return True


class _Attrs(dict):
    def add(self, g, n, v):
        self[(g, n)] = _Input(n, n, value=v)
        return self[(g, n)]

    def itemByName(self, g, n):
        return self.get((g, n))


def install():
    ui = core.Application.get().userInterface
    ui.commandDefinitions = _CmdDefs()
    ui.allToolbarPanels = _Panels()
    ui.createProgressDialog = lambda: _Prog()
    msgs = core.MSG
    ui.messageBox = lambda m, title='': (msgs.append(m), print('MESSAGEBOX [%s]:\n%s' % (title, m)))[0]
    app = core.Application.get()
    app.activeProduct.attributes = _Attrs()
    app.documents_added = []

    def add_doc(t):                     # like Fusion: a new document with an empty design becomes the active one
        d = fusion._Design()
        d.attributes = _Attrs()
        doc = core._E(name='', _closed=False, _design=d)

        def activate(doc=doc):
            assert not doc._closed, 'activating a closed document'
            app.activeProduct = doc._design
            return True

        def close(save, doc=doc):
            assert save is False, 'a scratch document is closed unsaved'
            doc._closed = True
            if app.activeProduct is doc._design:
                app.activeProduct = core._E()      # some other document; the add-in must activate the one it wants
            return True
        doc.activate, doc.close = activate, close
        d.parentDocument = doc
        app.activeProduct = d
        app.documents_added.append(d)
        return doc
    app.documents = core._E(add=add_doc)
    return ui
