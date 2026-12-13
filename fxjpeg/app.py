import logging
import os
import platform
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from logging.handlers import RotatingFileHandler
from math import ceil, cos, pi, sin
from pathlib import Path
from PySide6.QtCore import (Qt, QThread, QTimer, Signal, QUrl, QSettings, QPointF, QRectF, QSize,
    QStandardPaths, QVariantAnimation)
from PySide6.QtGui import (QAction, QColor, QDesktopServices, QFont, QFontMetricsF, QGuiApplication, QIcon,
    QKeySequence, QShortcut, QPainter, QPainterPath, QPalette, QPen, QPixmap, QPolygonF)
from PySide6.QtWidgets import (QSlider, QApplication, QDialog, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QToolButton, QFileDialog, QComboBox, QCheckBox, QSpinBox, QScrollArea, QTableWidget,
    QTableWidgetItem, QHeaderView, QProgressBar, QMenu, QMessageBox, QFrame, QAbstractItemView,
    QSizePolicy)
from . import APP_NAME, APP_VERSION, COPYRIGHT, RELEASES_URL, REPO
from . import lossy, selftest, updater
from .engine import (Options, Result, Cancelled, discover, process, lossless_variants, undo_batch, cjpegli_path,
                     ssimulacra2_path, file_stamp,
                     discard_backups)
from .i18n import LANGUAGES, language, set_language, t
from .macapp import blend_titlebar, set_app_name, set_bundle_info, set_dark_appearance


log = logging.getLogger('fxjpeg')


def error_log_path():
    return Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)) / 'errors.log'


def start_error_log(path):
    """Errors stay in a small local file: a windowed app has nowhere else to say them."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(path, maxBytes=500_000, backupCount=1, encoding='utf-8', delay=True)
    handler.setFormatter(logging.Formatter(f'%(asctime)s {APP_VERSION} %(message)s'))
    log.addHandler(handler)
    previous = sys.excepthook

    def unhandled(kind, value, trace):
        log.error('Unhandled error', exc_info=(kind, value, trace))
        previous(kind, value, trace)

    sys.excepthook = unhandled
    return handler


def number(value, digits):
    """The decimal mark of the interface language: only English uses a point."""
    text = f'{value:.{digits}f}'
    return text if language() == 'en' else text.replace('.', ',')


def size_text(value):
    sign = '−' if value < 0 else ''
    value = abs(value)
    for unit in ('B', 'KB', 'MB', 'GB'):
        if value < 1000 or unit == 'GB':
            return f'{sign}{number(value, 1)} {unit}' if unit != 'B' else f'{sign}{value} B'
        value /= 1000


def savings_text(value):
    sign = '−' if value < 0 else ''
    amount = abs(value)
    if amount >= 1_000_000_000:
        return f'{sign}{number(amount / 1_000_000_000, 2)} GB'
    if 0 < amount < 10_000:
        return f'{sign}{amount / 1_000_000:.4f} MB'
    return f'{sign}{number(amount / 1_000_000, 2)} MB'


WEBSITE_URL = 'https://www.fxstudio.ro'
COFFEE_URL = 'https://buymeacoffee.com/fxstudio.ro'
SOCIAL_LINKS = (
    ('youtube', 'YouTube', 'https://www.youtube.com/@fxstudioro'),
    ('instagram', 'Instagram', 'https://www.instagram.com/fxstudio.ro/'),
    ('facebook', 'Facebook', 'https://www.facebook.com/FxStudioRomania/'),
)

# The engine reports its own Romanian labels; the window shows them translated.
WORK_KEYS = {
    'Citesc fotografia': 'work_reading',
    'Redimensionez și recodez': 'work_resizing',
    'Caut calitatea': 'work_searching',
    'Verific rezultatul final': 'work_verifying',
    'Salvez rezultatul verificat': 'work_saving',
}
RESULT_KEYS = {
    'Optimizat': 'state_optimized',
    'Redimensionat': 'state_resized',
    'Copie identică': 'state_same',
    'Deja optimizat': 'state_already',
    'Deja înlocuită': 'state_replaced_before',
    'Deja optimizat — încearcă Vizual': 'state_try_visual',
    'Eroare': 'state_error',
}


# The engine and the libraries under it report in Romanian or English.
ERROR_KEYS = (
    ('Fișierul nu este un JPEG valid', 'err_not_jpeg'),
    ('cannot identify image file', 'err_not_jpeg'),
    ('image file is truncated', 'err_not_jpeg'),
    ('Nicio variantă', 'err_verify'),
    ('Pixelii sau metadatele', 'err_verify'),
    ('Verificarea rezultatului', 'err_verify'),
    ('Rezultatul final nu este identic', 'err_verify'),
    ('Originalul a fost modificat', 'err_changed'),
    ('fotografia a fost modificată', 'err_changed'),
    ('Copia de siguranță', 'err_backup'),
    ('copia de siguranță', 'err_backup'),
    ('Lipsește motorul', 'err_engine'),
    ('Latura maximă', 'err_edge'),
    ('Redimensionarea necesită', 'err_edge'),
    ('Metadatele fotografiei', 'err_metadata'),
    ('Nu am putut rezerva', 'err_name'),
    ('Legăturile simbolice', 'err_symlink'),
    ('[Errno 28]', 'err_disk_full'),
    ('[Errno 13]', 'err_permission'),
    ('[Errno 1]', 'err_permission'),
    ('[WinError 5]', 'err_permission'),
    ('[Errno 2]', 'err_missing'),
)


def error_text(message):
    """A short reason in the interface language; unknown messages are just 'Error'."""
    for start, key in ERROR_KEYS:
        if message.startswith(start):
            return t(key)
    return t('state_error')


def status_text(status):
    key = RESULT_KEYS.get(status)
    return t(key) if key else status


def work_text(label):
    '''Engine progress labels in the current language.'''
    if label in WORK_KEYS:
        return t(WORK_KEYS[label])
    if label.startswith('Compar '):
        name, _, counts = label[len('Compar '):].rpartition(' · ')
        return t('work_compare', label=name, counts=counts)
    if label.startswith('Verific pixelii · '):
        return t('work_pixels', label=label[len('Verific pixelii · '):])
    return label


def eta_text(elapsed, fraction):
    """Time left, once there is enough of the batch behind to judge from."""
    if elapsed < 3 or not 0.05 <= fraction < 1:
        return ''
    remaining = elapsed * (1 - fraction) / fraction
    if remaining < 60:
        return t('eta_seconds', n=round(remaining))
    return t('eta_minutes', n=ceil(remaining / 60))


def social_icon(kind, size=18):
    '''Brand badge for a social button; painted at 2x so it stays sharp on Retina.'''
    ratio = 2
    pixmap = QPixmap(size * ratio, size * ratio)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(ratio, ratio)
    badge = {'youtube': '#FF0033', 'instagram': '#D6246E', 'facebook': '#1877F2'}[kind]
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(badge))
    painter.drawEllipse(QRectF(0.5, 0.5, size - 1, size - 1))
    white = QColor('#FFFFFF')
    if kind == 'youtube':
        painter.setBrush(white)
        painter.drawPolygon(QPolygonF([QPointF(size * .40, size * .30), QPointF(size * .40, size * .70),
                                       QPointF(size * .72, size * .50)]))
    elif kind == 'instagram':
        pen = QPen(white, 1.5)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(QRectF(size * .29, size * .29, size * .42, size * .42), size * .13, size * .13)
        painter.drawEllipse(QRectF(size * .41, size * .41, size * .18, size * .18))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(white)
        painter.drawEllipse(QRectF(size * .62, size * .32, size * .07, size * .07))
    else:
        font = QFont()
        font.setBold(True)
        font.setPixelSize(round(size * .74))
        painter.setFont(font)
        painter.setPen(white)
        painter.drawText(QRectF(0, -size * .02, size, size), Qt.AlignmentFlag.AlignCenter, 'f')
    painter.end()
    return QIcon(pixmap)


def globe_icon(color, size=18):
    '''A thin globe for the language button, painted at 2x for Retina screens.'''
    ratio = 2
    pixmap = QPixmap(size * ratio, size * ratio)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(ratio, ratio)
    pen = QPen(QColor(color), 1.3)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawEllipse(QRectF(1.6, 1.6, size - 3.2, size - 3.2))
    painter.drawEllipse(QRectF(size * .30, 1.6, size * .40, size - 3.2))
    for fraction in (.32, .50, .68):
        painter.drawLine(QPointF(size * .13, size * fraction), QPointF(size * .87, size * fraction))
    painter.end()
    return QIcon(pixmap)


THEME_KINDS = ('auto', 'light', 'dark')
THEME_KEYS = ('theme_auto', 'theme_light', 'theme_dark')
MODE_KEYS = ('mode_lossless', 'mode_imperceptible', 'mode_visual', 'mode_compact')
WHY_KEYS = ('why_lossless', 'why_imperceptible', 'why_visual', 'why_compact')
MODES = ('lossless', 'imperceptible', 'visual', 'compact')
# Space saved per level, rounded from the two measured sets of 20 photos (README).
SAVINGS = ('<5%', '~60%', '~75%', '~80%')


def theme_icon(kind, color, size=18):
    '''Half-lit disc, sun or crescent for the appearance button and its menu.'''
    ratio = 2
    pixmap = QPixmap(size * ratio, size * ratio)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(ratio, ratio)
    ink = QColor(color)
    pen = QPen(ink, 1.3)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    centre = QPointF(size / 2, size / 2)
    radius = size * .30
    if kind == 'light':
        painter.drawEllipse(centre, size * .20, size * .20)
        for step in range(8):
            angle = step * pi / 4
            painter.drawLine(QPointF(centre.x() + cos(angle) * size * .30,
                                     centre.y() + sin(angle) * size * .30),
                             QPointF(centre.x() + cos(angle) * size * .41,
                                     centre.y() + sin(angle) * size * .41))
    elif kind == 'dark':
        disc = QPainterPath()
        disc.addEllipse(centre, radius, radius)
        bite = QPainterPath()
        bite.addEllipse(QPointF(centre.x() + radius * .62, centre.y() - radius * .48),
                        radius * .92, radius * .92)
        painter.fillPath(disc.subtracted(bite), ink)
    else:
        box = QRectF(centre.x() - radius, centre.y() - radius, radius * 2, radius * 2)
        half = QPainterPath()
        half.arcMoveTo(box, 90)
        half.arcTo(box, 90, -180)
        half.closeSubpath()
        painter.fillPath(half, ink)
        painter.drawEllipse(centre, radius, radius)
    painter.end()
    return QIcon(pixmap)


def make_label(text, name):
    label = QLabel(text)
    label.setObjectName(name)
    return label


def make_rule():
    line = QFrame()
    line.setObjectName('rule')
    line.setFixedHeight(1)
    return line


def link_button(text, url, name='link'):
    button = QPushButton(text)
    button.setObjectName(name)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setToolTip(url)
    button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(url)))
    return button


def icon_button(kind, title, url):
    button = QPushButton()
    button.setObjectName('social')
    button.setAccessibleName(title)
    button.setIcon(social_icon(kind))
    button.setIconSize(QSize(18, 18))
    button.setFixedSize(26, 26)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setToolTip(f'{title} · {url}')
    button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(url)))
    return button


class ElidedLabel(QLabel):
    '''Single-line label that shortens its display instead of clipping, and keeps
    the full message in the tooltip. text() still returns the whole message.'''

    def __init__(self, text='', parent=None):
        super().__init__(parent)
        self._full = ''
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setText(text)

    def setText(self, text):
        self._full = text
        self._elide()

    def text(self):
        return self._full

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._elide()

    def _elide(self):
        width = self.contentsRect().width()
        if width <= 0:
            QLabel.setText(self, self._full)
            return
        shown = self.fontMetrics().elidedText(self._full, Qt.TextElideMode.ElideRight, width)
        QLabel.setText(self, shown)
        self.setToolTip(self._full if shown != self._full else '')


class ModeSelector(QSlider):
    """The four levels as stops of a discrete slider: click, drag or use the arrow keys."""

    def __init__(self, keys):
        super().__init__(Qt.Orientation.Horizontal)
        self.keys = keys
        self.setRange(0, len(keys) - 1)
        self.setPageStep(1)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(96)
        self._knob = 0.0
        self._slide = QVariantAnimation(self)
        self._slide.setDuration(150)
        self._slide.valueChanged.connect(self._place)
        self.valueChanged.connect(self._chosen)

    def _place(self, position):
        self._knob = float(position)
        self.update()

    def _chosen(self, index):
        self._slide.stop()
        if self.isVisible():
            self._slide.setStartValue(self._knob)
            self._slide.setEndValue(float(index))
            self._slide.start()
        else:
            self._place(index)
        self._describe()

    def _describe(self):
        self.setAccessibleDescription(f'{self.text()}, {SAVINGS[self.value()]}')

    def text(self):
        return t(self.keys[self.value()])

    def retranslate(self):
        self._describe()
        self.update()

    def _pick(self, event):
        step = self.width() / len(self.keys)
        self.setValue(int(event.position().x() // step))  # setValue clamps to the range

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self._pick(event)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._pick(event)

    def wheelEvent(self, event):
        event.ignore()  # scrolling the settings panel must not change the level

    def _label(self, painter, rect, text, size, color, bold=False):
        font = QFont(self.font())
        font.setBold(bold)
        font.setPixelSize(size)
        # Fallback fonts differ per system; shrink rather than run into the neighbour.
        while size > 8 and QFontMetricsF(font).horizontalAdvance(text) > rect.width():
            size -= 1
            font.setPixelSize(size)
        painter.setFont(font)
        painter.setPen(QColor(color))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)

    def paintEvent(self, event):
        enabled, chosen = self.isEnabled(), self.value()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        step = self.width() / len(self.keys)
        centers = [QPointF(step * (i + .5), 23) for i in range(len(self.keys))]
        track = QPainterPath()
        for a, b in zip(centers, centers[1:], strict=False):
            neck, middle = QPainterPath(), (a.x() + b.x()) / 2
            neck.moveTo(a.x() + 12.7, 10.3)
            neck.quadTo(middle, 23, b.x() - 12.7, 10.3)
            neck.lineTo(b.x() - 12.7, 35.7)
            neck.quadTo(middle, 23, a.x() + 12.7, 35.7)
            track = track.united(neck)
        for center in centers:
            circle = QPainterPath()
            circle.addEllipse(center, 18, 18)
            track = track.united(circle)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(PALETTE['track']))
        painter.drawPath(track)
        for i, center in enumerate(centers):
            self._label(painter, QRectF(center.x() - 18, 5, 36, 36), str(i + 1), 15, PALETTE['muted'], True)

        knob = QPointF(step * (self._knob + .5), 23)
        fill = QColor(PALETTE['primary' if enabled else 'primary_off'])
        halo = QColor(fill)
        halo.setAlpha(60)
        painter.setPen(QPen(QColor(PALETTE['primary']), 1.5) if self.hasFocus() else Qt.PenStyle.NoPen)
        painter.setBrush(halo)
        painter.drawEllipse(knob, 22, 22)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(fill)
        painter.drawEllipse(knob, 18, 18)
        self._label(painter, QRectF(knob.x() - 18, 5, 36, 36), str(round(self._knob) + 1), 15,
                    '#FFFFFF' if enabled else PALETTE['primary_off_text'], True)

        for i, key in enumerate(self.keys):
            here = i == chosen
            ink = PALETTE['ink' if here and enabled else 'muted']
            self._label(painter, QRectF(step * i + 1, 47, step - 2, 15), t(key), 11, ink, here)
            self._label(painter, QRectF(step * i + 1, 62, step - 2, 14), SAVINGS[i], 11, PALETTE['muted'])
        self._label(painter, QRectF(0, 80, self.width(), 14), t('savings_caption'), 10, PALETTE['muted'])


def settings_store():
    """Where the preferences live; tests point it somewhere else."""
    return QSettings('FXStudio', 'FX JPEG')


def worker_count():
    """Photos processed at once: two cores stay free, and six already saturate a disk."""
    return min(max((os.cpu_count() or 1) - 2, 1), 6)


class Worker(QThread):
    item = Signal(int, object)
    progress = Signal(int, float, str)

    def __init__(self, files, options, done=frozenset()):
        super().__init__()
        # done: photos this session already replaced; compressing them again only loses quality.
        self.files, self.options, self.done = files, options, done

    def run(self):
        def work(index, path):
            def report(fraction, label):
                self.progress.emit(index, fraction, label)
            if path in self.done:
                size = path.stat().st_size
                return Result(path, path, size, size, 'Deja înlocuită')
            # Large photos take turns, so a batch fits in memory whatever the core count.
            with lossy.photo_gate.hold(lossy.photo_cost(path)):
                # After a stop, queued photos end here at once: process() checks first.
                return process(path, self.options, progress=report, cancelled=self.isInterruptionRequested)

        with ThreadPoolExecutor(worker_count()) as pool:
            jobs = {pool.submit(work, index, path): index for index, path in enumerate(self.files)}
            for job in as_completed(jobs):
                try:
                    result = job.result()
                except Cancelled:
                    continue  # stopped mid-photo: it has no result to show
                except Exception as error:  # one photo must never cost the others their results
                    log.error('%s: %s', self.files[jobs[job]].name, error, exc_info=error)
                    result = Result(self.files[jobs[job]], None, 0, 0, 'Eroare', str(error))
                self.item.emit(jobs[job], result)


class SelfCheck(QThread):
    """The disk image has no installer step, so a new version confirms once that its package works."""
    broken = Signal(list)
    passed = Signal()

    def run(self):
        found = selftest.problems()
        if found:
            self.broken.emit(found)
        else:
            self.passed.emit()


class Scanner(QThread):
    found = Signal(list)
    failed = Signal(str)

    def __init__(self, paths, recursive):
        super().__init__()
        self.paths, self.recursive = paths, recursive

    def run(self):
        try:
            self.found.emit(discover(self.paths, self.recursive))
        except Exception as error:
            self.failed.emit(str(error))


# Semantic tokens (UI/UX Pro Max: Minimalism & Swiss, dense desktop tool).
# Text pairs meet 4.5:1 on their surface; borders are non-text only.
LIGHT = {
    'canvas': '#F4F6F3',
    'surface': '#FFFFFF',
    'soft': '#F7F9F6',
    'ink': '#111C18',
    'ink_soft': '#3D4A44',
    'muted': '#5F6D64',
    'line': '#E2E7E2',
    'line_strong': '#CFD7CF',
    'primary': '#0F766E',
    'primary_hover': '#0C5F58',
    'primary_soft': '#E3F1EF',
    'accent': '#C2410C',
    'ok': '#0B635C',
    'danger': '#B42318',
    'disabled': '#9AA69E',
    'primary_off': '#B9C7C2',
    'primary_off_text': '#F2F6F4',
    'tip_bg': '#111C18',
    'tip_text': '#FFFFFF',
    'link': '#0F766E',
    'track': '#E7EBE7',
    'scroll_hover': '#AEB9B1',
}

DARK = {
    'canvas': '#121614',
    'surface': '#181D1A',
    'soft': '#1F2521',
    'ink': '#ECF1ED',
    'ink_soft': '#C9D3CC',
    'muted': '#9AAAA1',
    'line': '#2A322D',
    'line_strong': '#3A443D',
    'primary': '#0F766E',
    'primary_hover': '#0B5F58',
    'primary_soft': '#122C29',
    'accent': '#FB923C',
    'ok': '#5EEAD4',
    'danger': '#FDA29B',
    'disabled': '#6E7D75',
    'primary_off': '#2C3A34',
    'primary_off_text': '#84938B',
    'tip_bg': '#E8EEEA',
    'tip_text': '#111C18',
    'link': '#2DD4BF',
    'track': '#28312C',
    'scroll_hover': '#54635B',
}

# The palette the window currently paints with; status colors read from it.
PALETTE = dict(LIGHT)


def build_style(t):
    return '''
/* No background here: it would flatten the native combo boxes and steppers.
   The window paints the canvas through the palette instead. */
QWidget {{ color: {ink}; font-family: 'Inter', 'Avenir Next', 'Segoe UI', sans-serif; font-size: 13px; }}
QLabel {{ background: transparent; }}
QFrame#rule {{ background: {line}; border: 0; }}
QLabel#brand {{ font-size: 21px; font-weight: 800; color: {ink}; font-family: 'Avenir Next', 'Segoe UI', sans-serif; }}
QLabel#brandTag {{ color: {muted}; font-size: 13px; font-weight: 500; font-family: 'Avenir Next', 'Segoe UI', sans-serif; }}
QLabel#title {{ font-size: 26px; font-weight: 600; color: {ink}; }}
QLabel#subtitle {{ color: {muted}; font-size: 13px; }}
QLabel#muted {{ color: {muted}; font-size: 12px; }}
QLabel#micro {{ color: {muted}; font-size: 11px; }}
QLabel#group {{ color: {muted}; font-size: 10px; font-weight: 700; }}
QLabel#section {{ font-size: 15px; font-weight: 600; color: {ink}; }}
QLabel#cardTitle {{ font-size: 12px; font-weight: 600; color: {ink_soft}; }}
QLabel#metricTitle {{ color: {muted}; font-size: 10px; font-weight: 700; }}
QLabel#metric {{ font-size: 22px; font-weight: 600; color: {ink}; }}
QLabel#metricAccent {{ font-size: 22px; font-weight: 600; color: {accent}; }}
QLabel#aboutName {{ font-size: 24px; font-weight: 800; color: {ink}; }}
QFrame#card, QFrame#panel, QFrame#footer {{ background: {surface}; border: 1px solid {line}; border-radius: 12; }}
QScrollArea#panelScroll, QWidget#panelBody {{ background: transparent; border: 0; }}
QFrame#creditsBar {{ background: transparent; border: 0; border-top: 1px solid {line}; }}
QPushButton {{ background: {surface}; border: 1px solid {line}; border-radius: 8px; padding: 8px 14px; font-weight: 600; color: {ink}; }}
QPushButton:hover {{ background: {soft}; border-color: {primary}; color: {ink}; }}
QPushButton:focus {{ border-color: {primary}; }}
QPushButton:pressed {{ background: {primary_soft}; }}
QPushButton:disabled {{ color: {disabled}; background: {soft}; border-color: {line}; }}
QPushButton#primary {{ background: {primary}; border: 1px solid {primary}; color: #FFFFFF; padding: 9px 18px; font-weight: 600; }}
QPushButton#primary:hover {{ background: {primary_hover}; border-color: {primary_hover}; }}
QPushButton#primary:focus {{ border: 1px solid {primary}; }}
QPushButton#primary:disabled {{ background: {primary_off}; border-color: {primary_off}; color: {primary_off_text}; }}
QPushButton#quiet {{ background: transparent; border: none; color: {muted}; padding: 7px 10px; }}
QPushButton#quiet:hover {{ color: {primary}; background: {primary_soft}; }}
QPushButton#quiet:focus {{ border: 1px solid {primary}; }}
QPushButton#quiet:disabled {{ color: {disabled}; background: transparent; }}
/* Combo boxes and steppers are left unstyled on purpose: the macOS style draws
   them natively, arrows and all, using the appearance set from the theme. */
QTableWidget {{ background: {surface}; border: 1px solid transparent; border-radius: 0; gridline-color: {line}; selection-background-color: {primary_soft}; selection-color: {ink}; }}
QTableWidget:focus {{ border: 1px solid {primary}; }}
QTableWidget::item {{ padding: 8px 10px; border-bottom: 1px solid {line}; }}
QHeaderView::section {{ background: {surface}; color: {muted}; border: 0; border-bottom: 1px solid {line}; padding: 8px 10px; font-size: 10px; font-weight: 700; }}
QProgressBar {{ border: 0; background: {track}; border-radius: 3px; min-height: 6px; max-height: 6px; }}
QProgressBar::chunk {{ background: {primary}; border-radius: 3px; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {line_strong}; border-radius: 4px; min-height: 28px; }}
QScrollBar::handle:vertical:hover {{ background: {scroll_hover}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QPushButton#link {{ background: transparent; border: 0; color: {link}; padding: 2px 3px; font-size: 11px; font-weight: 600; }}
QPushButton#link:hover {{ color: {ink}; }}
QPushButton#link:focus {{ border: 1px solid {primary}; border-radius: 4px; }}
QPushButton#coffee {{ background: {surface}; border: 1px solid {line_strong}; border-radius: 7px; color: {ink_soft}; padding: 4px 10px; font-size: 11px; font-weight: 600; }}
QPushButton#coffee:hover {{ border-color: {primary}; background: {soft}; color: {ink}; }}
QPushButton#social {{ background: transparent; border: 0; padding: 0; }}
QPushButton#social:hover {{ background: {primary_soft}; border-radius: 13px; }}
QToolButton#globe {{ background: transparent; border: 1px solid transparent; border-radius: 9px; padding: 0; }}
QToolButton#globe:hover {{ background: {primary_soft}; border-color: {line_strong}; }}
QToolButton#globe:pressed {{ background: {primary_soft}; }}
QToolButton#globe::menu-indicator {{ image: none; width: 0px; }}
QMenu {{ background: {surface}; border: 1px solid {line_strong}; border-radius: 9px; padding: 5px; }}
QMenu::item {{ padding: 6px 18px 6px 12px; border-radius: 6px; color: {ink}; }}
QMenu::item:selected {{ background: {primary_soft}; color: {ink}; }}
QMenu::separator {{ height: 1px; background: {line}; margin: 4px 6px; }}
QToolTip {{ background: {tip_bg}; color: {tip_text}; border: 0; padding: 7px 9px; font-size: 12px; }}
'''.format(**t)


def build_palette(t):
    '''Native parts (check marks, spin and combo arrows) follow the theme.'''
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(t['canvas']))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(t['ink']))
    palette.setColor(QPalette.ColorRole.Base, QColor(t['surface']))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(t['soft']))
    palette.setColor(QPalette.ColorRole.Text, QColor(t['ink']))
    palette.setColor(QPalette.ColorRole.Button, QColor(t['surface']))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(t['ink_soft']))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(t['tip_bg']))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(t['tip_text']))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(t['primary_soft']))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(t['ink']))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(t['muted']))
    palette.setColor(QPalette.ColorRole.Mid, QColor(t['line_strong']))
    palette.setColor(QPalette.ColorRole.Dark, QColor(t['line']))
    # Without these the derived dark palette leaves disabled boxes almost invisible.
    for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(t['disabled']))
    return palette


class AboutDialog(QDialog):
    '''Version, a short description and the team's links — the macOS About item.'''

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(t('about_title'))
        self.setModal(True)
        self.setMinimumWidth(420)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 20)
        layout.setSpacing(10)

        layout.addWidget(make_label(APP_NAME, 'aboutName'))
        layout.addWidget(make_label(t('about_version', version=APP_VERSION), 'micro'))
        description = make_label(t('about_description'), 'muted')
        description.setWordWrap(True)
        description.setFixedWidth(380)
        layout.addWidget(description)
        layout.addSpacing(2)
        layout.addWidget(make_rule())

        credits = QHBoxLayout()
        credits.setSpacing(6)
        credits.addWidget(make_label(t('credits_label'), 'micro'))
        credits.addWidget(link_button('fxstudio.ro', WEBSITE_URL))
        credits.addStretch()
        layout.addLayout(credits)

        actions = QHBoxLayout()
        actions.setSpacing(6)
        actions.addWidget(link_button(t('coffee'), COFFEE_URL, 'coffee'))
        actions.addSpacing(4)
        for kind, title, url in SOCIAL_LINKS:
            actions.addWidget(icon_button(kind, title, url))
        actions.addStretch()
        close = QPushButton(t('about_close'))
        close.clicked.connect(self.accept)
        actions.addWidget(close)
        layout.addLayout(actions)


class HelpDialog(QDialog):
    '''The user guide plus where the version and its updates live.'''

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(t('help_guide'))
        self.setModal(True)
        self.setMinimumWidth(460)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 20)
        layout.setSpacing(10)
        layout.addWidget(make_label(t('help_guide'), 'aboutName'))
        for key in ('help_intro', 'help_steps'):
            text = make_label(t(key), 'muted')
            text.setWordWrap(True)
            text.setFixedWidth(410)
            layout.addWidget(text)
        layout.addSpacing(2)
        layout.addWidget(make_rule())
        layout.addWidget(make_label(t('help_version_title'), 'group'))
        layout.addWidget(make_label(t('about_version', version=APP_VERSION), 'cardTitle'))
        updates = make_label(t('help_updates_body'), 'muted')
        updates.setWordWrap(True)
        updates.setFixedWidth(410)
        layout.addWidget(updates)
        actions = QHBoxLayout()
        actions.setSpacing(8)
        actions.addWidget(link_button(t('help_updates'), RELEASES_URL, 'coffee'))
        actions.addStretch()
        close = QPushButton(t('about_close'))
        close.clicked.connect(self.accept)
        actions.addWidget(close)
        layout.addLayout(actions)


class UpdateCheck(QThread):
    '''One GitHub request, kept off the UI thread.'''
    found = Signal(object)
    failed = Signal(str)

    def run(self):
        try:
            self.found.emit(updater.fetch_latest())
        except Exception as error:  # no network, odd payload: never kill the app
            self.failed.emit(str(error))


class UpdateDownload(QThread):
    progress = Signal(int, int, int)  # percent, speed_kbps, eta_sec
    ready = Signal(str)
    failed = Signal(str)

    def __init__(self, release, folder):
        super().__init__()
        self.release, self.folder = release, folder

    def run(self):
        try:
            path = updater.download(self.release, self.folder,
                                    progress=lambda p, s, e: self.progress.emit(p, s, e),
                                    cancelled=self.isInterruptionRequested)
        except Exception as error:  # disk, network or verification failure
            if not self.isInterruptionRequested():
                self.failed.emit(str(error))
            return
        self.ready.emit(str(path))


class UpdateDialog(QDialog):
    '''The published version, its notes, and its installer for this system.'''

    def __init__(self, release, parent=None, autostart=False):
        super().__init__(parent)
        self.release, self.worker = release, None
        self.setWindowTitle(t('update_title'))
        self.setModal(True)
        self.setMinimumWidth(520)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 20)
        layout.setSpacing(8)

        # Title and version
        layout.addWidget(make_label(t('update_title'), 'aboutName'))
        layout.addWidget(make_label(t('update_current', current=APP_VERSION), 'micro'))
        available = make_label(t('update_available', version=release.version), 'cardTitle')
        available.setWordWrap(True)
        layout.addWidget(available)

        # Release notes (better formatted)
        if release.notes:
            layout.addWidget(make_label(t('update_notes'), 'group'))
            notes = make_label(release.notes[:2000], 'muted')
            notes.setWordWrap(True)
            notes.setFixedWidth(460)
            notes.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            layout.addWidget(notes)

        # Progress area
        progress_row = QHBoxLayout()
        progress_row.setSpacing(6)
        self.progress = QProgressBar()
        self.progress.setAccessibleName(t('progress', pct='0', done='0', total='0'))
        self.progress.setTextVisible(True)
        self.progress.setMinimum(0)
        self.progress.setMaximum(100)
        self.progress.setValue(0)
        progress_row.addWidget(self.progress, 1)
        self.speed_label = make_label('', 'muted')
        progress_row.addWidget(self.speed_label)
        self.eta_label = make_label('', 'muted')
        progress_row.addWidget(self.eta_label)
        layout.addLayout(progress_row)

        # Status
        self.status = make_label('', 'micro')
        self.status.setWordWrap(True)
        self.status.setFixedWidth(460)
        layout.addWidget(self.status)

        # Actions
        actions = QHBoxLayout()
        actions.setSpacing(8)
        self.download_button = QPushButton(t('update_download'))
        self.download_button.setObjectName('primary')
        self.download_button.setEnabled(release.has_asset)
        self.download_button.clicked.connect(self.start_download)
        actions.addWidget(self.download_button)
        self.cancel_button = QPushButton(t('update_cancel'))
        self.cancel_button.setEnabled(False)
        self.cancel_button.clicked.connect(self.cancel_download)
        actions.addWidget(self.cancel_button)
        if release.page:
            actions.addWidget(link_button(t('update_page'), release.page, 'coffee'))
        actions.addStretch()
        close = QPushButton(t('about_close'))
        close.clicked.connect(self.reject)
        actions.addWidget(close)
        layout.addLayout(actions)

        if not release.has_asset:
            self.status.setText(t('update_no_asset', version=release.version))
        elif autostart:
            # The launch prompt already asked; opening the dialog is the answer.
            self.start_download()

    def start_download(self):
        if self.worker is not None and self.worker.isRunning():
            return
        self.download_button.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.status.setText(t('update_downloading', percent=0))
        self.worker = UpdateDownload(self.release, updater.downloads_folder())
        self.worker.progress.connect(self.show_progress)
        self.worker.ready.connect(self.downloaded)
        self.worker.failed.connect(self.download_failed)
        self.worker.start()

    def cancel_download(self):
        if self.worker is not None and self.worker.isRunning():
            self.worker.requestInterruption()
            self.status.setText(t('update_cancelling'))
            self.cancel_button.setEnabled(False)

    def show_progress(self, percent, speed_kbps, eta_sec):
        self.progress.setValue(percent)
        self.speed_label.setText(t('update_speed', speed=max(0, speed_kbps)))
        self.eta_label.setText(t('update_eta', eta=max(0, eta_sec)))
        self.status.setText(t('update_downloading', percent=percent))

    def downloaded(self, path):
        try:
            result = updater.install_update(path)
        except Exception as error:  # a broken archive must never kill the app
            self.download_failed(str(error))
            return
        if result.kind == 'installed':
            self.status.setText(t('update_installed', version=self.release.version))
        elif result.kind == 'launched':
            self.status.setText(t('update_launching'))
            window = self.parent()
            if window is not None and getattr(window, 'busy', False):
                # A running batch keeps the files open; the installer waits.
                self.status.setText(t('update_close_manual'))
            else:
                # The installer replaces the executable, so this process has to go.
                QTimer.singleShot(2500, QApplication.instance().quit)
        elif result.kind == 'extracted':
            self.status.setText(t('update_extracted', folder=str(result.target)))
            QDesktopServices.openUrl(QUrl.fromLocalFile(result.target))
        else:
            self.status.setText(t('update_ready', folder=str(result.target.parent)))
            QDesktopServices.openUrl(QUrl.fromLocalFile(result.target))
        self.download_button.setEnabled(True)
        self.cancel_button.setEnabled(False)

    def download_failed(self, error):
        log.error('Update: %s', error)
        self.status.setText(t('update_failed', error=error))
        self.download_button.setEnabled(True)
        self.cancel_button.setEnabled(False)

    def closeEvent(self, event):
        if self.worker is not None and self.worker.isRunning():
            self.worker.requestInterruption()
            # A read already in flight can take a while; do not destroy the
            # dialog (and the running QThread with it) before it returns.
            if not self.worker.wait(30000):
                self.status.setText(t('update_cancelling'))
                event.ignore()
                return
        super().closeEvent(event)


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.files, self.undoable = [], []
        self.replaced = {}  # path -> stamp of the photos this session already replaced
        # By table row: photos finish in any order.
        self.results, self.fractions = {}, {}
        self.working = {}  # row -> engine label of a photo being processed
        self.started, self.eta, self.eta_at = None, '', 0.0
        self.worker = self.scanner = None
        self.busy = False
        self.update_check = None
        self.self_check = None
        self.copy_folder = None
        self.choosing_folder = False
        self._status = ('status_ready', {}, None)
        self.settings = settings_store()
        saved_language = self.settings.value('language', LANGUAGES[0][0])
        set_language(saved_language if isinstance(saved_language, str) else LANGUAGES[0][0])
        self.setWindowTitle(t('window_title'))
        # Fits a 1366×768 laptop and Full HD scaled to 150%; the settings panel scrolls.
        self.setMinimumSize(900, 600)
        screen = QGuiApplication.primaryScreen()
        area = screen.availableGeometry() if screen else None
        if area is None:
            self.resize(1180, 840)
        else:
            # resize() excludes the title bar: leave room for it and centre the window.
            self.resize(min(1180, area.width() - 40), min(840, area.height() - 80))
            self.move(area.x() + max(0, (area.width() - self.width()) // 2),
                      area.y() + max(0, (area.height() - self.height() - 40) // 2))
        self.setAcceptDrops(True)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 12, 24, 12)
        layout.setSpacing(10)

        self.build_menu()

        # Header: identity on the left, language and appearance on the right.
        top = QHBoxLayout()
        top.setSpacing(10)
        self.brand = make_label(APP_NAME, 'brand')
        self.tagline = make_label(t('tagline'), 'brandTag')
        top.addWidget(self.brand)
        top.addWidget(self.tagline, 0, Qt.AlignmentFlag.AlignBottom)
        top.addStretch()
        try:
            saved_theme = int(self.settings.value('theme', 0))
        except (TypeError, ValueError):
            saved_theme = 0
        self.theme_index = saved_theme if 0 <= saved_theme <= 2 else 0
        top.addWidget(self.build_theme_button())
        top.addWidget(self.build_language_button())
        layout.addLayout(top)
        hints = QGuiApplication.styleHints()
        if hasattr(hints, 'colorSchemeChanged'):
            hints.colorSchemeChanged.connect(self.system_scheme_changed)

        # One toolbar row for everything that touches the file list.
        self.add = QPushButton(t('add'))
        self.add.setObjectName('primary')
        self.add.setToolTip(t('add_tip'))
        self.add.clicked.connect(self.add_files)
        self.folder = QPushButton(t('folder'))
        self.folder.setToolTip(t('folder_tip'))
        self.folder.clicked.connect(self.add_folder)
        self.recursive = QCheckBox(t('recursive'))
        self.recursive.setChecked(True)
        self.recursive.setToolTip(t('recursive_tip'))
        self.clear = QPushButton(t('clear'))
        self.clear.setObjectName('quiet')
        self.clear.clicked.connect(self.clear_files)
        controls = QHBoxLayout()
        controls.setSpacing(10)
        for widget in (self.add, self.folder, self.recursive):
            controls.addWidget(widget)
        controls.addStretch()
        controls.addWidget(self.clear)
        layout.addLayout(controls)

        middle = QHBoxLayout()
        middle.setSpacing(16)

        # Queue: the one region that grows with the batch.
        table_card = QFrame()
        table_card.setObjectName('card')
        table_layout = QVBoxLayout(table_card)
        # Inset so the square table never pokes out of the card's rounded corners.
        table_layout.setContentsMargins(1, 1, 1, 10)
        table_layout.setSpacing(0)
        table_head = QHBoxLayout()
        table_head.setContentsMargins(16, 13, 16, 11)
        self.queue_label = make_label(t('queue', n=0), 'cardTitle')
        table_head.addWidget(self.queue_label)
        table_head.addStretch()
        self.open_hint = make_label(t('open_hint'), 'micro')
        table_head.addWidget(self.open_hint)
        table_layout.addLayout(table_head)
        table_layout.addWidget(make_rule())
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([t('col_photo'), t('col_original'), t('col_result'), t('col_state')])
        self.table.setAccessibleName(t('col_photo'))
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column, width in ((1, 84), (2, 130), (3, 160)):
            self.table.setColumnWidth(column, width)
        self.table.horizontalHeader().setHighlightSections(False)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setShowGrid(False)
        # Camera names differ at the end, so cut them in the middle.
        self.table.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.table.setAlternatingRowColors(False)
        self.table.setFrameShape(QFrame.Shape.NoFrame)
        self.table.itemDoubleClicked.connect(self.open_item)
        for key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):  # only while the list has focus
            QShortcut(QKeySequence(key), self.table, self.remove_selected,
                      context=Qt.ShortcutContext.WidgetShortcut)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.table_menu)
        self.table.itemSelectionChanged.connect(self.update_actions)
        table_layout.addWidget(self.table, 1)

        self.empty = QWidget()
        empty_layout = QVBoxLayout(self.empty)
        empty_layout.setContentsMargins(24, 24, 24, 24)
        empty_layout.setSpacing(6)
        empty_layout.addStretch()
        self.empty_title = make_label(t('empty_title'), 'section')
        self.empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_hint = make_label(t('empty_hint'), 'muted')
        self.empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(self.empty_title)
        empty_layout.addWidget(self.empty_hint)
        empty_layout.addStretch()
        table_layout.addWidget(self.empty, 1)
        self.table.hide()
        middle.addWidget(table_card, 1)

        # Develop panel: three labelled groups, helper text only where it changes a decision.
        panel = QFrame()
        panel.setObjectName('panel')
        panel.setFixedWidth(320)
        frame = QVBoxLayout(panel)
        frame.setContentsMargins(1, 1, 1, 1)
        scroll = QScrollArea()
        scroll.setObjectName('panelScroll')
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body = QWidget()
        body.setObjectName('panelBody')
        scroll.setWidget(body)
        scroll.viewport().setAutoFillBackground(False)
        body.setAutoFillBackground(False)
        frame.addWidget(scroll)
        panel_layout = QVBoxLayout(body)
        panel_layout.setContentsMargins(19, 15, 19, 15)
        panel_layout.setSpacing(10)
        self.develop_label = make_label(t('develop'), 'section')
        panel_layout.addWidget(self.develop_label)
        panel_layout.addWidget(make_rule())

        # Four named levels, with a short explanation of the chosen one beneath.
        self.compression_label = make_label(t('compression'), 'group')
        panel_layout.addWidget(self.compression_label)
        self.mode = ModeSelector(MODE_KEYS)
        self.mode.setAccessibleName(t('compression'))
        self.mode.setValue(MODES.index('visual'))
        self.mode.valueChanged.connect(self.mode_changed)
        panel_layout.addWidget(self.mode)
        self.explanation = make_label('', 'muted')
        self.explanation.setWordWrap(True)
        self.explanation.setFixedHeight(42)
        self.explanation.setAlignment(Qt.AlignmentFlag.AlignTop)
        panel_layout.addWidget(self.explanation)

        panel_layout.addWidget(make_rule())
        self.save_label = make_label(t('save'), 'group')
        panel_layout.addWidget(self.save_label)
        self.destination = QComboBox()
        self.destination.setAccessibleName(t('save'))
        self.destination.addItems([t('dest_keep'), t('dest_replace'), t('dest_copy')])
        self.destination.currentIndexChanged.connect(self.destination_changed)
        panel_layout.addWidget(self.destination)
        self.destination_note = make_label('', 'muted')
        self.destination_note.setWordWrap(True)
        self.destination_note.setFixedHeight(54)
        self.destination_note.setAlignment(Qt.AlignmentFlag.AlignTop)
        panel_layout.addWidget(self.destination_note)

        panel_layout.addWidget(make_rule())
        self.dimension_label = make_label(t('dimensions'), 'group')
        panel_layout.addWidget(self.dimension_label)
        resize_row = QHBoxLayout()
        resize_row.setSpacing(8)
        self.resize_check = QCheckBox(t('resize'))
        self.resize_check.setToolTip(t('resize_tip'))
        self.resize_check.toggled.connect(self.resize_changed)
        self.edge = QSpinBox()
        self.edge.setAccessibleName(t('edge_name'))
        self.edge.setRange(64, 30000)
        self.edge.setValue(2560)
        self.edge.setSingleStep(100)
        self.edge.setSuffix(' px')
        self.edge.setToolTip(t('edge_tip'))
        resize_row.addWidget(self.resize_check)
        resize_row.addStretch()
        resize_row.addWidget(self.edge)
        panel_layout.addLayout(resize_row)

        panel_layout.addStretch()
        panel_layout.addWidget(make_rule())
        self.traces = make_label(t('traces'), 'micro')
        self.traces.setWordWrap(True)
        panel_layout.addWidget(self.traces)
        middle.addWidget(panel)
        layout.addLayout(middle, 1)

        # Footer: totals, progress and the single primary action.
        footer = QFrame()
        footer.setObjectName('footer')
        footer_layout = QVBoxLayout(footer)
        footer_layout.setContentsMargins(20, 12, 20, 10)
        footer_layout.setSpacing(8)

        summary = QHBoxLayout()
        summary.setSpacing(36)
        self.metric_titles = []
        for attr, key, style in (('count', 'metric_count', 'metric'),
                                 ('total', 'metric_total', 'metric'),
                                 ('saved', 'metric_saved', 'metric')):
            heading = make_label(t(key), 'metricTitle')
            self.metric_titles.append((heading, key))
            group = QVBoxLayout()
            group.setSpacing(2)
            group.addWidget(heading)
            value = make_label('0' if attr == 'count' else '—', style)
            setattr(self, attr, value)
            group.addWidget(value)
            summary.addLayout(group)
        summary.addStretch()
        self.stop = QPushButton(t('stop'))
        self.stop.setToolTip(t('stop_tip'))
        self.stop.clicked.connect(self.stop_processing)
        self.stop.hide()
        summary.addWidget(self.stop)
        self.start = QPushButton(t('start'))
        self.start.setObjectName('primary')
        self.start.setToolTip(t('start_tip'))
        self.start.clicked.connect(self.start_processing)
        self.start.setEnabled(False)
        summary.addWidget(self.start)
        footer_layout.addLayout(summary)

        progress_row = QHBoxLayout()
        progress_row.setSpacing(14)
        self.progress = QProgressBar()
        self.progress.setAccessibleName(t('progress', pct='0', done='0', total='0'))
        self.progress.setTextVisible(False)
        self.progress.setValue(0)
        progress_row.addWidget(self.progress, 1)
        self.progress_detail = make_label(t('progress', pct=0, done=0, total=0), 'micro')
        self.progress_detail.setMinimumWidth(150)
        self.progress_detail.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        progress_row.addWidget(self.progress_detail)
        footer_layout.addLayout(progress_row)

        # The result shares the status row, so finishing a batch never shrinks the list.
        bottom = QHBoxLayout()
        bottom.setSpacing(8)
        self.completion = make_label('', 'cardTitle')
        self.completion.setWordWrap(True)
        self.completion.setFixedHeight(32)
        self.completion.hide()
        bottom.addWidget(self.completion, 1)
        self.status = ElidedLabel(t('status_ready'))
        self.status.setObjectName('muted')
        self.status.setFixedHeight(32)
        bottom.addWidget(self.status, 1)
        self.undo = QPushButton(t('undo'))
        self.undo.setObjectName('quiet')
        self.undo.clicked.connect(self.undo_last_batch)
        self.undo.hide()
        bottom.addWidget(self.undo)
        self.reveal = QPushButton(t('reveal'))
        self.reveal.setObjectName('quiet')
        self.reveal.clicked.connect(self.open_results)
        self.reveal.hide()
        bottom.addWidget(self.reveal)
        for button in (self.undo, self.reveal):
            button.setFixedHeight(32)  # the same as the texts: appearing moves nothing
        footer_layout.addLayout(bottom)
        layout.addWidget(footer)

        # Credits: a slim bar of its own, divided from the batch footer by a hairline.
        credits_bar = QFrame()
        credits_bar.setObjectName('creditsBar')
        credits = QHBoxLayout(credits_bar)
        credits.setContentsMargins(20, 6, 20, 0)
        credits.setSpacing(6)
        self.credits_label = make_label(t('credits_label'), 'micro')
        credits.addWidget(self.credits_label)
        credits.addWidget(link_button('fxstudio.ro', WEBSITE_URL))
        credits.addStretch()
        self.coffee = link_button(t('coffee'), COFFEE_URL, 'coffee')
        credits.addWidget(self.coffee)
        credits.addSpacing(6)
        for kind, title, url in SOCIAL_LINKS:
            credits.addWidget(icon_button(kind, title, url))
        layout.addWidget(credits_bar)

        self.label_actions()
        self.restore_choices()
        self.mode_changed()
        self.update_actions()
        self.update_destination_note()
        self.apply_theme()

    def stored_number(self, key, default, low, high):
        try:
            value = int(self.settings.value(key, default))
        except (TypeError, ValueError):
            return default
        return value if low <= value <= high else default

    def restore_choices(self):
        """The last run's choices. Replacing originals is deliberately not restored."""
        self.mode.setValue(self.stored_number('mode', MODES.index('visual'), 0, len(MODES) - 1))
        self.edge.setValue(self.stored_number('edge', 2560, 64, 30000))
        self.resize_check.setChecked(str(self.settings.value('resize', '')).lower() == 'true')
        folder = self.settings.value('copyFolder', '')
        if self.stored_number('destination', 0, 0, 2) == 2 and folder and Path(str(folder)).is_dir():
            self.copy_folder = str(folder)
            self.destination.blockSignals(True)  # no folder dialog at launch
            self.destination.setCurrentIndex(2)
            self.destination.blockSignals(False)

    def save_choices(self):
        self.settings.setValue('mode', self.mode.value())
        self.settings.setValue('edge', self.edge.value())
        self.settings.setValue('resize', 'true' if self.resize_check.isChecked() else 'false')
        self.settings.setValue('destination', self.destination.currentIndex())
        self.settings.setValue('copyFolder', self.copy_folder or '')

    def check_updates_on_launch(self):
        '''Quiet launch-time check, run after the window is visible.

        Only a newer release interrupts the user; a failure stays silent. The
        request runs in UpdateCheck so the window never waits on the network.
        '''
        if self.update_check is not None and self.update_check.isRunning():
            return
        self.update_check = UpdateCheck(self)
        self.update_check.found.connect(self.update_found_on_launch)
        self.update_check.failed.connect(lambda error: None)
        self.update_check.start()

    def update_found_on_launch(self, release):
        if not updater.is_newer(release.version):
            return
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Information)
        box.setWindowTitle(t('update_title'))
        box.setText(t('update_launch', version=release.version))
        now = box.addButton(t('update_now'), QMessageBox.ButtonRole.AcceptRole)
        later = box.addButton(t('update_later'), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(later)
        box.exec()
        if box.clickedButton() is now:
            UpdateDialog(release, self, autostart=True).exec()

    def build_menu(self):
        '''The macOS application menu: About carries the version and the team links.'''
        menu = self.menuBar().addMenu(APP_NAME)
        self.about_action = QAction(t('about_title'), self)
        self.about_action.setMenuRole(QAction.MenuRole.AboutRole)
        self.about_action.triggered.connect(self.show_about)
        menu.addAction(self.about_action)
        self.quit_action = QAction(t('quit'), self)
        self.quit_action.setMenuRole(QAction.MenuRole.QuitRole)
        self.quit_action.setShortcut(QKeySequence.StandardKey.Quit)
        self.quit_action.triggered.connect(self.close)
        menu.addAction(self.quit_action)

        self.build_file_menu()

        # Help: the usage guide, and where a newer version comes from.
        self.help_menu = self.menuBar().addMenu(t('help'))
        self.help_action = QAction(t('help_guide'), self)
        self.help_action.setShortcut(QKeySequence.StandardKey.HelpContents)
        self.help_action.triggered.connect(self.show_help)
        self.help_menu.addAction(self.help_action)
        self.help_about_action = QAction(t('about_title'), self)
        self.help_about_action.triggered.connect(self.show_about)
        self.help_menu.addAction(self.help_about_action)
        self.check_updates_action = QAction(t('help_check_updates'), self)
        self.check_updates_action.triggered.connect(self.check_updates)
        self.help_menu.addAction(self.check_updates_action)
        self.updates_action = QAction(t('help_updates'), self)
        self.updates_action.triggered.connect(lambda: QDesktopServices.openUrl(QUrl(RELEASES_URL)))
        self.help_menu.addAction(self.updates_action)
        self.report_bug_action = QAction(t('help_report_bug'), self)
        self.report_bug_action.triggered.connect(self.report_bug)
        self.help_menu.addAction(self.report_bug_action)
        self.error_log_action = QAction(t('help_error_log'), self)
        self.error_log_action.triggered.connect(self.open_error_log)
        self.help_menu.addAction(self.error_log_action)

    def build_file_menu(self):
        """Every command of the window, with its keyboard shortcut."""
        self.file_menu = self.menuBar().addMenu(t('menu_file'))

        def command(shortcuts, slot):
            action = QAction(self)
            action.setShortcuts([QKeySequence(s) for s in shortcuts])
            action.triggered.connect(slot)
            self.file_menu.addAction(action)
            return action

        self.add_files_action = command([QKeySequence.StandardKey.Open], lambda: self.add.click())
        self.add_folder_action = command(['Ctrl+Shift+O'], lambda: self.folder.click())
        self.file_menu.addSeparator()
        self.start_action = command(['Ctrl+Return'], lambda: self.start.click())
        self.stop_action = command(['Esc'], lambda: self.stop.click())
        self.file_menu.addSeparator()
        # No shortcut here: the macOS menu bar would take Backspace from text fields.
        self.remove_action = command([], lambda: self.remove_selected())
        self.clear_action = command([], lambda: self.clear.click())

    def label_actions(self):
        self.file_menu.setTitle(t('menu_file'))
        for action, text in ((self.add_files_action, t('add').lstrip('+ ')), (self.add_folder_action, t('folder')),
                             (self.start_action, t('start').rstrip(' →')), (self.stop_action, t('stop')),
                             (self.remove_action, t('remove')), (self.clear_action, t('clear'))):
            action.setText(text)

    def update_actions(self):
        for action in (self.add_files_action, self.add_folder_action, self.clear_action):
            action.setEnabled(not self.busy)
        self.start_action.setEnabled(not self.busy and bool(self.files))
        self.stop_action.setEnabled(self.busy)
        self.remove_action.setEnabled(not self.busy and bool(self.table.selectionModel().selectedRows()))

    def remove_selected(self):
        if self.busy:  # the running batch refers to rows by number
            return
        for row in sorted({index.row() for index in self.table.selectionModel().selectedRows()}, reverse=True):
            del self.files[row]
            self.table.removeRow(row)
            self.results = {r - (r > row): v for r, v in self.results.items() if r != row}
            self.fractions = {r - (r > row): v for r, v in self.fractions.items() if r != row}
        self.update_totals()

    def show_in_folder(self, row):
        result = self.results.get(row)
        path = result.output if result and result.output else self.files[row]
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent)))

    def table_menu(self, position):
        item = self.table.itemAt(position)
        if item is None:
            return
        if not item.isSelected():
            self.table.selectRow(item.row())
        menu = QMenu(self)
        menu.addAction(t('show_in_folder'), lambda: self.show_in_folder(item.row()))
        menu.addAction(self.remove_action)
        menu.exec(self.table.viewport().mapToGlobal(position))

    def check_updates(self):
        '''Ask GitHub for the newest release; the answer opens a dialog.'''
        if self.update_check is not None and self.update_check.isRunning():
            return
        self.check_updates_action.setEnabled(False)
        self.update_check = UpdateCheck(self)
        self.update_check.found.connect(self.updates_found)
        self.update_check.failed.connect(self.updates_failed)
        self.update_check.finished.connect(
            lambda: self.check_updates_action.setEnabled(True))
        self.update_check.start()

    def updates_found(self, release):
        if updater.is_newer(release.version):
            UpdateDialog(release, self).exec()
        else:
            QMessageBox.information(self, t('update_title'),
                                    t('update_none', current=APP_VERSION))

    def updates_failed(self, error):
        QMessageBox.warning(self, t('update_title'),
                            t('update_unreachable', error=error))

    def open_error_log(self):
        path = error_log_path()
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path if path.exists() else path.parent)))

    def report_bug(self):
        '''Open a pre-filled GitHub issue for a problem report.'''
        import urllib.parse
        title = urllib.parse.quote(f'Bug report: FX JPEG {APP_VERSION}')
        body_lines = [
            '## Environment',
            f'- Version: {APP_VERSION}',
            f'- OS: {platform.system()} {platform.release()}',
            f'- Architecture: {platform.machine()}',
            f'- Python: {platform.python_version()}',
            '',
            '## Description',
            '',
            '## Steps to reproduce',
            '1. ',
            '2. ',
            '3. ',
            '',
            '## Expected behavior',
            '',
            '## Actual behavior',
            '',
            '## Error log (optional)',
            'Help menu > Open error log. This page is public: remove file names and folders before pasting.',
            '',
        ]
        body = urllib.parse.quote('\n'.join(body_lines))
        url = f'https://github.com/{REPO}/issues/new?title={title}&body={body}'
        QDesktopServices.openUrl(QUrl(url))

    def build_theme_button(self):
        '''Appearance button: one icon, a menu with the three choices.'''
        button = QToolButton()
        button.setObjectName('globe')
        button.setAccessibleName(t('theme_name'))
        button.setToolTip(t('theme_tip'))
        button.setIconSize(QSize(18, 18))
        button.setFixedSize(30, 30)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(button)
        self.theme_actions = {}
        for index, key in enumerate(THEME_KEYS):
            action = menu.addAction(t(key))
            action.setCheckable(True)
            action.setChecked(index == self.theme_index)
            action.triggered.connect(lambda checked=False, index=index: self.choose_theme(index))
            self.theme_actions[index] = action
        button.setMenu(menu)
        self.theme_menu = menu
        self.theme_button = button
        return button

    def choose_theme(self, index):
        self.settings.setValue('theme', index)
        self.theme_index = index
        for key, action in self.theme_actions.items():
            action.setChecked(key == index)
        self.apply_theme()

    def build_language_button(self):
        '''Globe button whose menu switches the interface language.'''
        button = QToolButton()
        button.setObjectName('globe')
        button.setAccessibleName(t('lang_tooltip'))
        button.setToolTip(t('lang_tooltip'))
        button.setIconSize(QSize(18, 18))
        button.setFixedSize(30, 30)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(button)
        self.language_actions = {}
        for code, name in LANGUAGES:
            action = menu.addAction(name)
            action.setCheckable(True)
            action.setChecked(code == language())
            action.triggered.connect(lambda checked=False, code=code: self.choose_language(code))
            self.language_actions[code] = action
        button.setMenu(menu)
        self.language_button = button
        self.language_menu = menu
        return button

    def choose_language(self, code):
        set_language(code)
        self.settings.setValue('language', language())
        for key, action in self.language_actions.items():
            action.setChecked(key == language())
        self.retranslate()

    def retranslate(self):
        '''Re-apply every label after the language changes; state is untouched.'''
        self.setWindowTitle(t('window_title'))
        self.about_action.setText(t('about_title'))
        self.quit_action.setText(t('quit'))
        self.help_menu.setTitle(t('help'))
        self.help_action.setText(t('help_guide'))
        self.help_about_action.setText(t('about_title'))
        self.check_updates_action.setText(t('help_check_updates'))
        self.updates_action.setText(t('help_updates'))
        self.report_bug_action.setText(t('help_report_bug'))
        self.error_log_action.setText(t('help_error_log'))
        self.brand.setText(APP_NAME)
        self.tagline.setText(t('tagline'))
        self.language_button.setToolTip(t('lang_tooltip'))
        self.language_button.setAccessibleName(t('lang_tooltip'))
        self.theme_button.setAccessibleName(t('theme_name'))
        self.theme_button.setToolTip(t('theme_tip'))
        for index, key in enumerate(THEME_KEYS):
            self.theme_actions[index].setText(t(key))
        self.add.setText(t('add'))
        self.add.setToolTip(t('add_tip'))
        self.folder.setText(t('folder'))
        self.folder.setToolTip(t('folder_tip'))
        self.recursive.setText(t('recursive'))
        self.recursive.setToolTip(t('recursive_tip'))
        self.clear.setText(t('clear'))
        self.queue_label.setText(t('queue', n=len(self.files)))
        self.open_hint.setText(t('open_hint'))
        self.table.setHorizontalHeaderLabels([t('col_photo'), t('col_original'),
                                              t('col_result'), t('col_state')])
        self.empty_title.setText(t('empty_title'))
        self.empty_hint.setText(t('empty_hint'))
        self.develop_label.setText(t('develop'))
        self.compression_label.setText(t('compression'))
        self.mode.setAccessibleName(t('compression'))
        self.mode.retranslate()
        self.label_actions()
        self.explanation.setText(t(WHY_KEYS[self.mode.value()]))
        self.save_label.setText(t('save'))
        for index, key in enumerate(('dest_keep', 'dest_replace', 'dest_copy')):
            self.destination.setItemText(index, t(key))
        self.update_destination_note()
        self.dimension_label.setText(t('dimensions'))
        self.resize_check.setText(t('resize'))
        self.resize_check.setToolTip(t('resize_tip'))
        self.edge.setAccessibleName(t('edge_name'))
        self.edge.setToolTip(t('edge_tip'))
        self.traces.setText(t('traces'))
        for heading, key in self.metric_titles:
            heading.setText(t(key))
        self.stop.setText(t('stop'))
        self.stop.setToolTip(t('stop_tip'))
        self.start.setText(t('start'))
        self.start.setToolTip(t('start_tip'))
        self.undo.setText(t('undo'))
        self.reveal.setText(t('reveal'))
        self.credits_label.setText(t('credits_label'))
        self.coffee.setText(t('coffee'))
        self.progress_detail.setText(t('progress', pct=self.progress.value() // 10,
                                       done=len(self.results), total=len(self.files)))
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 3)
            if item is None:
                continue
            if row in self.results:
                result = self.results[row]
                item.setText(error_text(result.error) if result.error else status_text(result.status))
            elif row in self.working:
                item.setText(work_text(self.working[row]))
            else:
                item.setText(t('pending'))
        if not self.completion.isHidden():
            self.completion.setText(self.completion_text())
        self.apply_status()

    def show_about(self):
        AboutDialog(self).exec()

    def show_help(self):
        HelpDialog(self).exec()

    def apply_status(self):
        key, values, extra = self._status
        text = t(key, **values) if key else ''
        if extra:
            text += t(extra)
        self.status.setText(text)

    def set_status(self, key, extra=None, **values):
        self._status = (key, values, extra)
        self.apply_status()

    def set_saved(self, text, accent=False):
        name = 'metricAccent' if accent else 'metric'
        if self.saved.objectName() != name:
            self.saved.setObjectName(name)
            self.saved.style().unpolish(self.saved)
            self.saved.style().polish(self.saved)
        self.saved.setText(text)

    @staticmethod
    def system_dark():
        hints = QGuiApplication.styleHints()
        scheme = getattr(hints, 'colorScheme', lambda: None)()
        return scheme == Qt.ColorScheme.Dark

    def system_scheme_changed(self, scheme=None):
        if self.theme_index == 0:
            self.apply_theme()

    def apply_theme(self):
        '''Paint with the chosen appearance; Automatic follows the system live.'''
        index = self.theme_index
        tokens = DARK if index == 2 or (index == 0 and self.system_dark()) else LIGHT
        PALETTE.clear()
        PALETTE.update(tokens)
        app = QApplication.instance()
        if app is not None:
            app.setPalette(build_palette(tokens))
            app.setStyleSheet(build_style(tokens))
        self.language_button.setIcon(globe_icon(tokens['ink_soft']))
        self.theme_button.setIcon(theme_icon(THEME_KINDS[index], tokens['ink_soft']))
        for key, action in self.theme_actions.items():
            action.setIcon(theme_icon(THEME_KINDS[key], tokens['ink_soft']))
        # Native controls and the title bar follow the app's own theme, not the system's.
        set_dark_appearance(tokens is DARK)
        if self.isVisible():
            blend_titlebar(self, tokens['canvas'])
        # Rows already on screen keep the old theme's status color otherwise.
        for row, result in self.results.items():
            item = self.table.item(row, 3)
            if item is not None:
                item.setForeground(QColor(PALETTE['danger'] if result.error else PALETTE['ok']))
        for row in self.working:
            item = self.table.item(row, 3)
            if item is not None:
                item.setForeground(QColor(PALETTE['muted']))

    def mode_changed(self, value=None):
        index = self.mode.value()
        lossless = index == 0
        self.explanation.setText(t(WHY_KEYS[index]))
        if lossless:
            self.resize_check.setChecked(False)
        self.resize_check.setEnabled(not lossless)
        self.edge.setEnabled(not lossless and self.resize_check.isChecked())

    def resize_changed(self, checked):
        self.edge.setEnabled(checked)

    def update_destination_note(self):
        index = self.destination.currentIndex()
        self.destination_note.setToolTip('')
        if index == 1:
            self.destination_note.setText(t('dest_replace_note'))
        elif index == 2 and self.copy_folder:
            self.destination_note.setText(t('dest_copy_note', name=Path(self.copy_folder).name))
            self.destination_note.setToolTip(self.copy_folder)
        else:
            self.destination_note.setText(t('dest_keep_note'))

    def destination_changed(self):
        if self.destination.currentIndex() == 2:
            # Ask right away, so the folder is chosen when the option is picked
            # instead of appearing as a surprise at the start of the batch.
            self.choose_copy_folder()
        else:
            self.copy_folder = None
            self.update_destination_note()

    def choose_copy_folder(self):
        if self.choosing_folder:
            return
        self.choosing_folder = True
        try:
            start = self.settings.value('lastFolder', str(Path.home()))
            folder = QFileDialog.getExistingDirectory(self, t('dlg_copy_folder'), start)
        finally:
            self.choosing_folder = False
        if not folder:
            # Nothing was chosen: fall back to keeping the originals beside the photos.
            self.copy_folder = None
            self.destination.setCurrentIndex(0)
            return
        self.copy_folder = folder
        self.settings.setValue('lastFolder', folder)
        self.update_destination_note()

    def add_folder(self):
        path = QFileDialog.getExistingDirectory(self, t('dlg_photos_folder'), self.settings.value('lastFolder', str(Path.home())))
        if path:
            self.settings.setValue('lastFolder', path)
            self.scan([path])

    def add_files(self):
        paths, _ = QFileDialog.getOpenFileNames(self, t('dlg_add_files'), self.settings.value('lastFolder', str(Path.home())), t('filter_jpeg'))
        if paths:
            self.scan(paths)

    def scan(self, paths):
        if self.busy:
            return
        self.set_busy(True)
        self.set_status('status_scanning')
        self.scanner = Scanner(paths, self.recursive.isChecked())
        self.scanner.found.connect(self.scanned)
        self.scanner.failed.connect(self.scan_failed)
        self.scanner.finished.connect(self.scan_finished)
        self.scanner.start()

    def scan_finished(self):
        self.set_busy(False)

    def scan_failed(self, error):
        self.set_status('status_folder_error', error=error)

    def scanned(self, paths):
        existing = set(self.files)
        self.files.extend(p for p in paths if p not in existing)
        self.refresh()
        if paths:
            self.set_status('status_found', found=len(paths), listed=len(self.files))
        else:
            self.set_status('status_none')

    def refresh(self):
        self.results, self.fractions, self.working = {}, {}, {}
        self.completion.hide()
        self.reveal.hide()
        self.table.setRowCount(len(self.files))
        for row, path in enumerate(self.files):
            try:
                length = path.stat().st_size
            except OSError:
                length = 0
            for column, value in enumerate([path.name, size_text(length), '—', t('pending')]):
                item = QTableWidgetItem(value)
                item.setToolTip(str(path))
                self.table.setItem(row, column, item)
            self.table.setRowHeight(row, 38)
        self.undo.setVisible(bool(self.undoable))
        self.progress.setRange(0, 1000)
        self.update_totals()

    def update_totals(self):
        total = 0
        for path in self.files:
            try:
                total += path.stat().st_size
            except OSError:
                pass
        done = [r for r in self.results.values() if not r.error]
        self.table.setVisible(bool(self.files))
        self.empty.setVisible(not self.files)
        self.queue_label.setText(t('queue', n=len(self.files)))
        self.count.setText(str(len(self.files)))
        self.total.setText(size_text(total) if self.files else '—')
        if done:
            self.set_saved(savings_text(sum(r.before - r.after for r in done)), True)
        else:
            self.set_saved('—')
        if not self.results:
            self.completion.hide()
            self.progress.setValue(0)
            self.progress_detail.setText(t('progress', pct=0, done=0, total=len(self.files)))
        elif not self.completion.isHidden():
            self.completion.setText(self.completion_text())
        self.start.setEnabled(bool(self.files) and not self.busy)
        self.update_actions()

    def clear_files(self):
        self.files.clear()
        self.refresh()
        self.set_status('status_ready')

    def set_busy(self, busy):
        self.busy = busy
        for control in (self.add, self.folder, self.clear, self.recursive, self.mode,
                        self.destination, self.resize_check, self.edge):
            control.setEnabled(not busy)
        self.start.setEnabled(not busy and bool(self.files))
        self.undo.setEnabled(not busy)
        self.update_actions()
        if not busy:
            self.mode_changed()

    def start_processing(self):
        mode = MODES[self.mode.value()]
        dest_idx = self.destination.currentIndex()
        edge = self.edge.value() if self.resize_check.isChecked() else None
        if dest_idx == 2:
            if not self.copy_folder:
                self.choose_copy_folder()
                if not self.copy_folder:
                    return
            options = Options(False, mode, edge, copy_folder=self.copy_folder)
        elif dest_idx == 1:
            options = Options(True, mode, edge)
        else:
            options = Options(False, mode, edge)
        if mode == 'lossless':
            ready = bool(lossless_variants())
        else:
            ready = bool(cjpegli_path() and (mode != 'imperceptible' or ssimulacra2_path()))
        if not ready:
            QMessageBox.warning(self, t('msg_engine_title'), t('msg_engine_body'))
            return
        done = {path for path, stamp in self.replaced.items() if stamp == file_stamp(path)} if options.replace else set()
        pending = sum(path not in done for path in self.files)
        if options.replace and pending:
            answer = QMessageBox.question(self, t('msg_replace_title'),
                                          t('msg_replace_body', count=pending),
                                          QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                          QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
        self.save_choices()
        self.refresh()
        self.set_busy(True)
        self.progress.setRange(0, 1000)
        self.stop.show()
        self.set_status('status_starting')
        self.started, self.eta, self.eta_at = time.monotonic(), '', 0.0
        self.worker = Worker(list(self.files), options, done)
        self.worker.progress.connect(self.on_progress)
        self.worker.item.connect(self.on_result)
        self.worker.finished.connect(self.on_complete)
        self.worker.start()

    def show_progress(self, row, fraction):
        self.fractions[row] = fraction
        value = int(1000 * sum(self.fractions.values()) / max(1, len(self.files)))
        self.progress.setValue(value)
        text = t('progress', pct=value // 10, done=len(self.results), total=len(self.files))
        now = time.monotonic()
        if self.started is not None and now - self.eta_at >= 1:  # steady, not flickering
            self.eta, self.eta_at = eta_text(now - self.started, value / 1000), now
        self.progress_detail.setText(f'{text} · {self.eta}' if self.eta else text)

    def on_progress(self, row, fraction, label):
        if row in self.results:
            return
        self.working[row] = label
        item = self.table.item(row, 3)
        item.setText(work_text(label))
        item.setForeground(QColor(PALETTE['muted']))
        self.show_progress(row, fraction)
        self._status = (None, {}, None)
        self.status.setText(f'{work_text(label)} · {self.files[row].name}')

    def on_result(self, row, result):
        self.results[row] = result
        self.working.pop(row, None)
        size = '—'
        if not result.error:
            size = size_text(result.after)
            if result.before and result.after != result.before:
                change = round(100 * (result.after - result.before) / result.before)
                size += f' · {"−" if change < 0 else "+"}{abs(change)}%'
        self.table.item(row, 2).setText(size)
        item = self.table.item(row, 3)
        item.setText(error_text(result.error) if result.error else status_text(result.status))
        item.setForeground(QColor(PALETTE['danger'] if result.error else PALETTE['ok']))
        item.setToolTip(result.error or str(result.output))
        self.show_progress(row, 1.0)
        saved = sum(r.before-r.after for r in self.results.values() if not r.error)
        self.set_saved(savings_text(saved), True)
        self._status = (None, {}, None)
        self.status.setText(f'{len(self.results)} / {len(self.files)}  ·  {result.source.name}')

    def stop_processing(self):
        if self.worker:
            self.worker.requestInterruption()
            self.stop.setEnabled(False)
            self.set_status('status_stopping')

    def completion_text(self):
        successful = [r for r in self.results.values() if not r.error]
        before = sum(r.before for r in successful)
        saved = sum(r.before - r.after for r in successful)
        percent = 100 * saved / before if before else 0
        key = 'completion_saved' if saved >= 0 else 'completion_growth'
        return t(key, amount=savings_text(abs(saved)), percent=number(abs(percent), 1),
                 count=len(successful))

    def on_complete(self):
        self.set_busy(False)
        self.stop.hide()
        self.stop.setEnabled(True)
        self.started, self.eta = None, ''
        self.working = {}
        errors = sum(bool(r.error) for r in self.results.values())
        stopped = len(self.results) < len(self.files)
        self.set_saved(savings_text(sum(r.before - r.after for r in self.results.values() if not r.error)), True)
        self.completion.setText(self.completion_text())
        self.completion.show()
        self.set_status('status_stopped' if stopped else 'status_done',
                        done=len(self.results), errors=errors)
        self.reveal.setVisible(any(r.output for r in self.results.values()))
        replaced = [r for _, r in sorted(self.results.items()) if r.backup]
        if replaced:
            # Earlier batches stay undoable: their photos were not touched again.
            again = {r.source for r in replaced}
            self.undoable = [r for r in self.undoable if r.source not in again] + replaced
            self.replaced.update((r.source, r.stamp) for r in replaced)
        if self.worker and self.worker.options.replace and not stopped:
            # "Replace originals" means they go; a stopped batch keeps them so it can be undone.
            finished = [r for r in self.undoable if r.source in self.files]
            discard_backups(finished)
            self.undoable = [r for r in self.undoable if r not in finished]
        self.undo.setVisible(bool(self.undoable))
        if not self.isActiveWindow():
            QApplication.alert(self)  # dock bounce or taskbar flash after a long batch

    def undo_last_batch(self):
        if not self.undoable or self.busy:
            return
        answer = QMessageBox.question(self, t('msg_undo_title'),
                                      t('msg_undo_body', count=len(self.undoable)),
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                      QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        restored, problems = undo_batch(self.undoable)
        for result in self.undoable:
            self.replaced.pop(result.source, None)
        for problem in problems:
            log.error('Undo: %s', problem)
        self.undoable = []
        self.undo.hide()
        self.refresh()
        message = t('status_restored', restored=restored)
        if problems:
            named = (problem.partition(': ') for problem in problems)
            message += '. ' + '; '.join(f'{name}: {error_text(reason)}' for name, _, reason in named)
        self._status = (None, {}, None)
        self.status.setText(message + '.')

    def open_results(self):
        for _, result in sorted(self.results.items()):
            if result.output:
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(result.output.parent)))
                break

    def open_item(self, item):
        row = item.row()
        result = self.results.get(row)
        if result is not None:
            if result.error:
                QMessageBox.warning(self, result.source.name,
                                    f'{error_text(result.error)}\n\n{result.error}')
            elif result.output:
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(result.output)))

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() and not self.busy:
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.scan([url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()])
        event.acceptProposedAction()

    def showEvent(self, event):
        super().showEvent(event)
        # The window handle only exists once shown; blend after it does.
        blend_titlebar(self, PALETTE['canvas'])

    def check_installation_on_launch(self):
        if self.settings.value('selfCheck', '') == APP_VERSION:
            return
        self.self_check = SelfCheck()
        self.self_check.broken.connect(self.installation_broken)
        self.self_check.passed.connect(self.installation_passed)
        self.self_check.start()

    def installation_passed(self):
        self.settings.setValue('selfCheck', APP_VERSION)

    def installation_broken(self, found):
        log.error('Self-test failed: %s', '; '.join(found))
        QMessageBox.warning(self, t('msg_broken_title'), t('msg_broken_body', details='\n'.join(found)))

    def closeEvent(self, event):
        # Closing cancels the batch: the engine kills its encoder process, then the
        # threads are joined so no QThread is destroyed while still running.
        threads = (self.worker, self.scanner, self.update_check, self.self_check)
        for thread in threads:
            if thread is not None and thread.isRunning():
                thread.requestInterruption()
                thread.wait(10000)
        if any(thread is not None and thread.isRunning() for thread in threads):
            QMessageBox.information(self, t('msg_stopping_title'), t('msg_stopping_body'))
            event.ignore()
            return
        self.save_choices()
        event.accept()


def main():
    set_bundle_info(APP_NAME, APP_VERSION, COPYRIGHT)
    set_app_name(APP_NAME)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName('FXStudio')
    if sys.platform != 'darwin':
        app.setStyle('Fusion')
    icon = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent.parent)) / 'assets' / 'icon.png'
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    try:
        start_error_log(error_log_path())
    except OSError:
        pass  # a log that cannot be written must not stop the app
    window = Window()
    window.show()
    QTimer.singleShot(0, window.check_installation_on_launch)
    QTimer.singleShot(0, window.check_updates_on_launch)
    sys.exit(app.exec())
