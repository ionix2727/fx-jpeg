'''macOS window dressing that Qt does not expose: the process name, the native
appearance native controls draw with, and a title bar that blends into the
window background.  All of it is cosmetic, so every call swallows its failure
and leaves the plain Qt window in place.'''
import ctypes
import ctypes.util
import sys

_POINTER = ctypes.c_void_p
_library = None


def _load():
    global _library
    if _library is None:
        try:
            library = ctypes.CDLL(ctypes.util.find_library('objc')) if sys.platform == 'darwin' else None
        except OSError:
            library = None
        if library is None:
            _library = False
        else:
            library.objc_getClass.restype = _POINTER
            library.objc_getClass.argtypes = [ctypes.c_char_p]
            library.sel_registerName.restype = _POINTER
            library.sel_registerName.argtypes = [ctypes.c_char_p]
            _library = library
    return _library or None


def _send(library, receiver, selector, *arguments, result=_POINTER):
    '''One objc_msgSend call; argtypes must be set before every call or the
    runtime reads the arguments with the previous signature (and crashes).'''
    kinds = []
    for argument in arguments:
        if isinstance(argument, bool):
            kinds.append(ctypes.c_bool)
        elif isinstance(argument, float):
            kinds.append(ctypes.c_double)
        elif isinstance(argument, (bytes, bytearray)):
            kinds.append(ctypes.c_char_p)
        else:
            kinds.append(_POINTER)
    library.objc_msgSend.restype = result
    library.objc_msgSend.argtypes = [_POINTER, _POINTER, *kinds]
    return library.objc_msgSend(receiver, library.sel_registerName(selector.encode()), *arguments)


def _native_window():
    '''Qt can run without a cocoa window (offscreen, minimal); those winId values
    are not NSWindow pointers, and AppKit calls on them crash the process.'''
    from PySide6.QtGui import QGuiApplication
    app = QGuiApplication.instance()
    return app is not None and app.platformName() == 'cocoa'


def _class(library, name):
    return library.objc_getClass(name.encode())


def _string(library, text):
    return _send(library, _class(library, 'NSString'), 'stringWithUTF8String:', text.encode('utf-8'))


def set_bundle_info(name, version, copyright_text=''):
    '''macOS names the application menu, and fills its About panel, from the main
    bundle: running through Python.app would say "Python" and show Python's
    version.  That info dictionary is mutable, so the values can be corrected
    before Qt builds the menu.'''
    library = _load()
    if library is None:
        return
    entries = [('CFBundleName', name), ('CFBundleDisplayName', name),
               ('CFBundleShortVersionString', version), ('CFBundleVersion', version),
               ('NSHumanReadableCopyright', copyright_text)]
    try:
        bundle = _send(library, _class(library, 'NSBundle'), 'mainBundle')
        info = _send(library, bundle, 'infoDictionary')
        if not info:
            return
        if not _send(library, info, 'respondsToSelector:',
                     library.sel_registerName(b'setObject:forKey:'), result=ctypes.c_bool):
            return
        for key, value in entries:
            if value:
                _send(library, info, 'setObject:forKey:', _string(library, value),
                      _string(library, key), result=None)
    except Exception:
        pass


def set_app_name(name):
    '''A Python process shows its own name in the macOS menu bar; rename it.

    The packaged bundle already carries CFBundleName; this only helps the
    source run.'''
    library = _load()
    if library is None:
        return
    try:
        info = _send(library, _class(library, 'NSProcessInfo'), 'processInfo')
        text = _string(library, name)
        if info and text:
            _send(library, info, 'setProcessName:', text, result=None)
    except Exception:
        pass


def set_dark_appearance(dark):
    '''Tell AppKit which appearance native controls should draw with, so combo
    boxes, steppers and the title bar match the theme chosen in the app.'''
    library = _load()
    if library is None:
        return
    try:
        app = _send(library, _class(library, 'NSApplication'), 'sharedApplication')
        wanted = 'NSAppearanceNameDarkAqua' if dark else 'NSAppearanceNameAqua'
        appearance = _send(library, _class(library, 'NSAppearance'), 'appearanceNamed:',
                           _string(library, wanted))
        if app and appearance:
            _send(library, app, 'setAppearance:', appearance, result=None)
    except Exception:
        pass


def blend_titlebar(widget, color):
    '''Transparent title bar painted with the window color, so the traffic
    lights sit on the app canvas instead of a grey system strip.'''
    library = _load()
    if library is None or not _native_window():
        return
    try:
        window = _send(library, _POINTER(int(widget.winId())), 'window')
        if window:
            _send(library, window, 'setTitlebarAppearsTransparent:', True, result=None)
            value = color.lstrip('#')
            red, green, blue = (int(value[index:index + 2], 16) / 255 for index in (0, 2, 4))
            background = _send(library, _class(library, 'NSColor'),
                               'colorWithSRGBRed:green:blue:alpha:', red, green, blue, 1.0)
            if background:
                _send(library, window, 'setBackgroundColor:', background, result=None)
    except Exception:
        pass
