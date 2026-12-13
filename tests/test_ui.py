import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import pytest
from PySide6.QtCore import QPoint, QRect
from PySide6.QtWidgets import QApplication
from fxjpeg.app import Window


def test_titlebar_blend_survives_a_headless_window():
    '''Offscreen winId values are not NSWindow pointers; blending must skip them.'''
    from PySide6.QtWidgets import QWidget
    from fxjpeg.macapp import blend_titlebar
    QApplication.instance() or QApplication([])
    widget = QWidget()
    widget.show()
    blend_titlebar(widget, '#101014')
    widget.close()


def test_window_settings_and_queue(tmp_path):
    from PIL import Image
    app = QApplication.instance() or QApplication([])
    window = Window()
    assert not window.start.isEnabled()
    window.mode.setValue(0)
    assert not window.resize_check.isEnabled()
    window.mode.setValue(1)
    window.resize_check.setChecked(True)
    assert window.edge.isEnabled()
    window.mode.setValue(0)
    assert not window.resize_check.isChecked()
    assert not window.edge.isEnabled()
    photo = tmp_path / 'test.jpg'
    Image.new('RGB', (100, 100)).save(photo)
    window.scanned([photo])
    assert window.table.rowCount() == 1
    assert window.start.isEnabled()
    window.scanned([photo])
    assert window.table.rowCount() == 1
    window.clear_files()
    assert window.table.rowCount() == 0
    window.close()


def test_real_batch_progress_and_error(tmp_path):
    import time
    from PIL import Image
    app = QApplication.instance() or QApplication([])
    window = Window()
    good = tmp_path / 'good.jpg'
    bad = tmp_path / 'bad.jpg'
    Image.effect_noise((300, 200), 30).convert('RGB').save(good, quality=99)
    bad.write_bytes(b'broken')
    window.scanned([good, bad])
    window.start_processing()
    deadline = time.monotonic() + 15
    while window.busy and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(.01)
    assert not window.busy
    assert len(window.results) == 2
    assert window.progress.value() == window.progress.maximum()
    assert window.progress_detail.text() == '100% · 2 / 2 fotografii'
    assert 'mai mici' in window.completion.text() and 'MB' in window.saved.text()
    assert window.results[0].output.is_file()
    assert window.results[1].error
    assert 'erori: 1' in window.status.text()
    window.close()


def test_total_gb_excludes_errors_and_progress_resets(tmp_path):
    from fxjpeg.engine import Result
    app = QApplication.instance() or QApplication([])
    window = Window()
    good, bad = tmp_path / 'good.jpg', tmp_path / 'bad.jpg'
    window.scanned([good, bad])
    window.on_progress(0, .5, 'Verific pixelii')
    assert 0 < window.progress.value() < window.progress.maximum()
    window.on_result(0, Result(good, good, 3_000_000_000, 1_500_000_000, 'Optimizat'))
    window.on_result(1, Result(bad, None, 1_000_000_000, 0, 'Eroare', 'failed'))
    window.on_complete()
    assert window.saved.text() == '1,50 GB'
    assert window.completion.text() == 'Cu 50,0% mai mici · fotografii reușite: 1'
    window.clear_files()
    assert window.progress.value() == 0
    assert window.completion.isHidden()
    window.close()


def test_stopped_batch_reports_only_completed_files(tmp_path):
    from fxjpeg.engine import Result
    app = QApplication.instance() or QApplication([])
    window = Window()
    paths = [tmp_path / f'{i}.jpg' for i in range(3)]
    window.scanned(paths)
    window.on_result(0, Result(paths[0], paths[0], 10_000_000, 7_000_000, 'Optimizat'))
    window.on_complete()
    assert window.progress.value() < window.progress.maximum()
    assert window.status.text().startswith('Oprit')
    assert window.saved.text() == '3,00 MB' and 'Cu 30,0% mai mici' in window.completion.text()
    window.close()


def test_close_during_batch_cancels_and_closes(tmp_path, monkeypatch):
    import time as clock
    import fxjpeg.app as app_module
    from fxjpeg.engine import Cancelled
    app = QApplication.instance() or QApplication([])
    window = Window()
    window.scanned([tmp_path / 'a.jpg', tmp_path / 'b.jpg'])
    entered = []
    def slow(path, options, progress=None, cancelled=None):
        entered.append(path)
        for _ in range(2000):
            if cancelled and cancelled():
                raise Cancelled('oprit')
            clock.sleep(.01)
        raise AssertionError('fotografia nu a fost oprită')
    monkeypatch.setattr(app_module, 'process', slow)
    window.start_processing()
    deadline = clock.monotonic() + 10
    while not entered and clock.monotonic() < deadline:
        app.processEvents()
        clock.sleep(.01)
    assert entered, 'the batch never started'
    assert window.close() is True
    assert not window.worker.isRunning()
    assert window.results == {}


def test_four_levels_with_visual_as_default():
    app = QApplication.instance() or QApplication([])
    window = Window()
    assert window.mode.maximum() == 3 and window.mode.value() == 2
    assert window.resize_check.isEnabled()
    window.mode.setValue(1)
    assert window.mode.text() == 'Perfect' and window.resize_check.isEnabled()
    assert window.mode.accessibleDescription() == 'Perfect, ~60%'
    window.mode.setValue(3)
    assert window.mode.text() == 'Bun'
    window.mode.setValue(2)
    assert window.mode.text() == 'Echilibrat'
    window.mode.setValue(0)
    assert window.mode.text() == 'Lossless' and not window.resize_check.isEnabled()
    assert 'Calitate de original' in window.explanation.text()
    assert 'televizoare' in window.explanation.text()
    window.close()


@pytest.mark.parametrize('level,mode', list(enumerate(['lossless', 'imperceptible', 'visual', 'compact'])))
def test_slider_position_picks_the_matching_mode(tmp_path, monkeypatch, level, mode):
    import fxjpeg.app as app_module
    app = QApplication.instance() or QApplication([])
    window = Window()
    started = []
    monkeypatch.setattr(app_module.Worker, 'start', lambda worker: started.append(worker.options.mode))
    window.scanned([tmp_path / 'a.jpg'])
    window.mode.setValue(level)
    window.start_processing()
    assert started == [mode]
    window.worker = None
    window.close()


def test_missing_metric_warns_instead_of_failing_every_photo(tmp_path, monkeypatch):
    import fxjpeg.app as app_module
    app = QApplication.instance() or QApplication([])
    window = Window()
    warned, started = [], []
    monkeypatch.setattr(app_module, 'ssimulacra2_path', lambda: None)
    monkeypatch.setattr(app_module.QMessageBox, 'warning', lambda *args: warned.append(args))
    monkeypatch.setattr(app_module.Worker, 'start', lambda worker: started.append(worker))
    window.scanned([tmp_path / 'a.jpg'])
    window.mode.setValue(1)
    window.start_processing()
    assert warned and not started
    window.close()


def test_theme_button_menu_switches_palette_and_persists():
    app = QApplication.instance() or QApplication([])
    window = Window()
    assert [action.text() for action in window.theme_menu.actions()] == ['Automat', 'Luminos', 'Întunecat']
    assert window.theme_button.menu() is window.theme_menu
    window.choose_theme(2)
    assert window.theme_actions[2].isChecked()
    assert app.palette().window().color().name() == '#121614'
    assert '#E8EEEA' in app.styleSheet()
    window.choose_theme(1)
    assert app.palette().window().color().name() == '#f4f6f3'
    assert '#111C18' in app.styleSheet()
    window.choose_theme(0)
    assert app.palette().window().color().name() in ('#121614', '#f4f6f3')
    assert window.settings.value('theme', None) is not None
    window.settings.setValue('theme', 0)
    window.close()


def test_help_menu_opens_the_guide_and_names_the_version():
    import fxjpeg.app as app_module
    app = QApplication.instance() or QApplication([])
    window = Window()
    assert window.help_menu.title() == 'Ajutor'
    assert [action.text() for action in window.help_menu.actions()] == [
        'Ghid de utilizare', 'Despre FX JPEG', 'Verifică actualizările', 'Pagina de versiuni', 'Raportă un bug',
        'Deschide jurnalul de erori']
    dialog = app_module.HelpDialog(window)
    texts = [label.text() for label in dialog.findChildren(app_module.QLabel)]
    assert 'Ghid de utilizare' in texts
    assert any('Adaugă fotografii sau un folder' in text for text in texts)
    assert any(app_module.APP_VERSION in text for text in texts)
    tips = [button.toolTip() for button in dialog.findChildren(app_module.QPushButton)]
    assert any('github.com' in tip for tip in tips)
    dialog.close()
    window.choose_language('en')
    assert window.help_menu.title() == 'Help'
    assert window.help_action.text() == 'User guide'
    window.choose_language('ro')
    window.close()


def test_panel_title_reads_settings():
    app = QApplication.instance() or QApplication([])
    window = Window()
    assert window.develop_label.text() == 'Setări'
    window.choose_language('en')
    assert window.develop_label.text() == 'Settings'
    window.choose_language('ro')
    window.close()


def test_copy_destination_asks_for_folder_when_selected(tmp_path, monkeypatch):
    import fxjpeg.app as app_module
    app = QApplication.instance() or QApplication([])
    window = Window()
    chosen = tmp_path / 'copii'
    chosen.mkdir()
    asked = []

    def pick(*args, **kwargs):
        asked.append(args)
        return str(chosen)

    monkeypatch.setattr(app_module.QFileDialog, 'getExistingDirectory', staticmethod(pick))
    window.destination.setCurrentIndex(2)
    assert asked, 'selecting the copy option must open the folder dialog immediately'
    assert window.copy_folder == str(chosen)
    assert chosen.name in window.destination_note.text()
    assert window.destination_note.toolTip() == str(chosen)
    monkeypatch.setattr(app_module.QFileDialog, 'getExistingDirectory', staticmethod(lambda *a, **k: ''))
    window.destination.setCurrentIndex(0)
    window.destination.setCurrentIndex(2)
    assert window.destination.currentIndex() == 0, 'cancelling must fall back to keeping originals'
    assert window.copy_folder is None
    window.close()


def test_copy_batch_writes_into_chosen_folder(tmp_path, monkeypatch):
    import time
    from PIL import Image
    import fxjpeg.app as app_module
    app = QApplication.instance() or QApplication([])
    photo = tmp_path / 'copie.jpg'
    Image.effect_noise((300, 200), 30).convert('RGB').save(photo, quality=99)
    chosen = tmp_path / 'destinație'
    chosen.mkdir()
    monkeypatch.setattr(app_module.QFileDialog, 'getExistingDirectory',
                        staticmethod(lambda *a, **k: str(chosen)))
    window = Window()
    window.scanned([photo])
    window.destination.setCurrentIndex(2)
    window.start_processing()
    deadline = time.monotonic() + 20
    while window.busy and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(.01)
    assert not window.busy
    assert window.results and not window.results[0].error, window.results
    assert window.results[0].output.parent == chosen
    assert (chosen / 'copie.jpg').is_file()
    window.close()


def test_footer_credits_coffee_and_social_links():
    import fxjpeg.app as app_module
    app = QApplication.instance() or QApplication([])
    window = Window()
    buttons = window.findChildren(app_module.QPushButton)
    for url in (app_module.COFFEE_URL, app_module.WEBSITE_URL, *(url for _, _, url in app_module.SOCIAL_LINKS)):
        assert sum(url in button.toolTip() for button in buttons) == 1, f'{url} must be in the footer once'
    assert 'Credite: FxStudio.ro Team' in [label.text() for label in window.findChildren(app_module.QLabel)]
    assert any('cafea' in button.text() for button in buttons)
    window.choose_language('en')
    assert window.coffee.text() == app_module.t('coffee') and window.credits_label.text() == app_module.t('credits_label')
    window.choose_language('ro')
    window.close()


def test_globe_button_switches_language():
    import fxjpeg.app as app_module
    app = QApplication.instance() or QApplication([])
    window = Window()
    assert window.language_button.menu() is window.language_menu
    assert [action.text() for action in window.language_menu.actions()] == [name for _, name in app_module.LANGUAGES]
    window.choose_language('en')
    assert window.tagline.text() == 'More images. Less space!'
    assert window.add.text() == '+  Add photos'
    assert window.mode.text() == 'Balanced'
    window.mode.setValue(3)
    assert window.mode.text() == 'Good'
    window.mode.setValue(0)
    assert window.mode.text() == 'Lossless'
    assert window.table.horizontalHeaderItem(3).text() == 'STATUS'
    assert window.clear.text() == 'Clear list'
    window.choose_language('ro')
    assert window.tagline.text() == 'Imagini mai multe. Spațiu mai puțin!'
    assert window.mode.text() == 'Lossless'
    window.close()


def test_about_dialog_shows_version_description_and_links():
    import fxjpeg.app as app_module
    app = QApplication.instance() or QApplication([])
    window = Window()
    assert window.about_action.menuRole() == app_module.QAction.MenuRole.AboutRole
    window.choose_language('en')
    assert window.about_action.text() == 'About FX JPEG'
    dialog = app_module.AboutDialog(window)
    texts = [label.text() for label in dialog.findChildren(app_module.QLabel)]
    assert 'FX JPEG' in texts
    assert any(app_module.APP_VERSION in text for text in texts)
    assert any('No account, no upload' in text for text in texts)
    assert 'Credits: FxStudio.ro Team' in texts
    tips = [button.toolTip() for button in dialog.findChildren(app_module.QPushButton)]
    for url in (app_module.COFFEE_URL, app_module.WEBSITE_URL,
                *(url for _, _, url in app_module.SOCIAL_LINKS)):
        assert any(url in tip for tip in tips), f'{url} is missing from the About dialog'
    dialog.close()
    window.choose_language('ro')
    window.close()


def test_results_arriving_out_of_order_stay_on_their_rows(tmp_path):
    from fxjpeg.engine import Result
    app = QApplication.instance() or QApplication([])
    window = Window()
    paths = [tmp_path / f'{i}.jpg' for i in range(3)]
    window.scanned(paths)
    window.on_result(2, Result(paths[2], None, 10, 10, 'Eroare', 'failed'))
    assert window.results[2].error and 0 not in window.results
    assert window.table.item(2, 3).text() == 'Eroare'
    window.choose_language('en')
    assert window.table.item(2, 3).text() == 'Error' and window.table.item(0, 3).text() != 'Error'
    window.choose_language('ro')
    window.close()


def test_batch_processes_several_photos_at_once(tmp_path, monkeypatch):
    import threading
    import time as clock
    import fxjpeg.app as app_module
    from fxjpeg.engine import Result
    app = QApplication.instance() or QApplication([])
    window = Window()
    paths = [tmp_path / f'{i}.jpg' for i in range(4)]
    window.scanned(paths)
    together = threading.Barrier(2, timeout=5)

    def paired(path, options, progress=None, cancelled=None):
        together.wait()  # only returns when a second photo is being processed too
        return Result(path, path, 10, 5, 'Optimizat')

    monkeypatch.setattr(app_module, 'process', paired)
    monkeypatch.setattr(app_module, 'worker_count', lambda: 2)
    window.start_processing()
    deadline = clock.monotonic() + 15
    while window.busy and clock.monotonic() < deadline:
        app.processEvents()
        clock.sleep(.01)
    assert not window.busy
    assert {row: result.source for row, result in window.results.items()} == dict(enumerate(paths))
    assert window.progress.value() == window.progress.maximum()
    window.close()


@pytest.mark.parametrize('cores,expected', [(1, 1), (2, 1), (4, 2), (11, 6), (64, 6), (None, 1)])
def test_worker_count_leaves_room_for_the_interface(monkeypatch, cores, expected):
    import fxjpeg.app as app_module
    monkeypatch.setattr(app_module.os, 'cpu_count', lambda: cores)
    assert app_module.worker_count() == expected


@pytest.mark.parametrize('found,warnings', [(['visual: lipsește motorul'], 1), ([], 0)])
def test_launch_check_warns_only_about_a_broken_installation(monkeypatch, found, warnings):
    import time as clock
    import fxjpeg.app as app_module
    app = QApplication.instance() or QApplication([])
    window = Window()
    shown = []
    monkeypatch.setattr(app_module.selftest, 'problems', lambda: found)
    monkeypatch.setattr(app_module.QMessageBox, 'warning', lambda *args: shown.append(args))
    window.check_installation_on_launch()
    deadline = clock.monotonic() + 10
    while (window.self_check.isRunning() or len(shown) < warnings) and clock.monotonic() < deadline:
        app.processEvents()
        clock.sleep(.01)
    app.processEvents()
    assert len(shown) == warnings
    if warnings:
        assert 'visual: lipsește motorul' in shown[0][2]
    window.close()


@pytest.mark.parametrize('style', [None, 'Fusion'])
def test_window_fits_a_small_laptop_screen(tmp_path, style):
    app = QApplication.instance() or QApplication([])
    previous = app.style().objectName()
    if style:
        app.setStyle(style)
    window = Window()
    window.scanned([tmp_path / f'{i}.jpg' for i in range(30)])
    window.stop.show()
    window.show()
    window.resize(900, 600)
    app.processEvents()
    assert window.width() <= 900 and window.height() <= 600, window.size()
    for button in (window.start, window.stop):
        area = QRect(button.mapTo(window, QPoint(0, 0)), button.size())
        assert window.rect().contains(area), (area, window.rect())
    window.close()
    app.setStyle(previous)


def test_choices_are_remembered_for_the_next_launch(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr('fxjpeg.app.QFileDialog.getExistingDirectory', lambda *args: str(tmp_path))
    first = Window()
    first.mode.setValue(1)
    first.resize_check.setChecked(True)
    first.edge.setValue(3840)
    first.destination.setCurrentIndex(2)
    first.close()
    asked = []
    monkeypatch.setattr('fxjpeg.app.QFileDialog.getExistingDirectory', lambda *args: asked.append(1) or '')
    second = Window()
    assert second.mode.value() == 1 and second.resize_check.isChecked() and second.edge.value() == 3840
    assert second.destination.currentIndex() == 2 and second.copy_folder == str(tmp_path)
    assert not asked, 'restoring must not open a folder dialog'
    second.close()


def test_replacing_originals_is_never_restored(private_preferences):
    app = QApplication.instance() or QApplication([])
    first = Window()
    first.destination.setCurrentIndex(1)
    first.close()
    second = Window()
    assert second.destination.currentIndex() == 0
    second.close()


def test_unusable_saved_choices_fall_back_to_the_defaults(private_preferences, tmp_path):
    app = QApplication.instance() or QApplication([])
    store = private_preferences()
    for key, value in (('mode', 'abc'), ('destination', 2), ('copyFolder', str(tmp_path / 'gone')),
                       ('resize', 'perhaps'), ('edge', 999999)):
        store.setValue(key, value)
    store.sync()
    window = Window()
    assert window.mode.value() == 2 and window.destination.currentIndex() == 0 and window.copy_folder is None
    assert not window.resize_check.isChecked() and window.edge.value() == 2560
    window.close()


def test_a_photo_being_processed_says_so_in_its_row(tmp_path):
    from fxjpeg.engine import Result
    app = QApplication.instance() or QApplication([])
    window = Window()
    paths = [tmp_path / f'{i}.jpg' for i in range(2)]
    window.scanned(paths)
    window.on_progress(1, 0.3, 'Caut calitatea')
    assert window.table.item(1, 3).text() == 'Caut calitatea' and window.table.item(0, 3).text() == 'În așteptare'
    window.choose_language('en')
    assert window.table.item(1, 3).text() == 'Searching for quality'
    window.choose_language('ro')
    window.on_result(1, Result(paths[1], paths[1], 1_000_000, 560_000, 'Optimizat'))
    assert window.table.item(1, 3).text() == 'Optimizat'
    assert window.table.item(1, 2).text() == '560,0 KB · −44%'
    window.on_progress(1, 0.9, 'Salvez rezultatul verificat')  # a late signal changes nothing
    assert window.table.item(1, 3).text() == 'Optimizat'
    window.close()


@pytest.mark.parametrize('elapsed,fraction,expected', [
    (1, 0.5, ''), (10, 0.01, ''), (10, 1.0, ''), (10, 0.5, 'încă ~10 s'), (60, 0.2, 'încă ~4 min')])
def test_time_left_is_estimated_only_when_meaningful(elapsed, fraction, expected):
    from fxjpeg.app import eta_text
    assert eta_text(elapsed, fraction) == expected


def test_finishing_adds_no_height_and_signals_a_background_window(tmp_path, monkeypatch):
    from fxjpeg.engine import Result
    app = QApplication.instance() or QApplication([])
    alerted = []
    monkeypatch.setattr('fxjpeg.app.QApplication.alert', lambda *args: alerted.append(1))
    window = Window()
    window.show()
    path = tmp_path / 'a.jpg'
    window.scanned([path])
    app.processEvents()
    height = window.table.height()
    monkeypatch.setattr(window, 'isActiveWindow', lambda: False)
    window.on_result(0, Result(path, path, 1000, 500, 'Optimizat'))
    window.on_complete()
    app.processEvents()
    assert window.completion.isVisible() and window.table.height() == height
    assert alerted == [1]
    window.close()


def test_numbers_use_the_decimal_mark_of_the_language():
    from fxjpeg.app import savings_text, size_text
    from fxjpeg.i18n import set_language
    for code, expected in (('ro', '13,5 MB'), ('de', '13,5 MB'), ('en', '13.5 MB')):
        set_language(code)
        assert size_text(13_500_000) == expected
    set_language('ro')
    assert savings_text(1_500_000_000) == '1,50 GB' and size_text(6) == '6 B'


@pytest.mark.parametrize('raw,romanian,english', [
    ('Fișierul nu este un JPEG valid.', 'Nu este un JPEG valid', 'Not a valid JPEG'),
    ("cannot identify image file '/x/a.jpg'", 'Nu este un JPEG valid', 'Not a valid JPEG'),
    ('Nicio variantă nu a trecut verificarea. MozJPEG: boom', 'Rezultatul n-a trecut verificarea', 'The result failed verification'),
    ('[Errno 28] No space left on device', 'Disc plin', 'The disk is full'),
    ('something nobody expected', 'Eroare', 'Error')])
def test_errors_are_shown_in_the_chosen_language(tmp_path, monkeypatch, raw, romanian, english):
    from fxjpeg.engine import Result
    app = QApplication.instance() or QApplication([])
    window = Window()
    path = tmp_path / 'a.jpg'
    window.scanned([path])
    window.on_result(0, Result(path, None, 10, 10, 'Eroare', raw))
    assert window.table.item(0, 3).text() == romanian
    window.choose_language('en')
    assert window.table.item(0, 3).text() == english
    shown = []
    monkeypatch.setattr('fxjpeg.app.QMessageBox.warning', lambda *args: shown.append(args[2]))
    window.open_item(window.table.item(0, 3))
    assert english in shown[0] and raw in shown[0]  # the technical detail is still there
    window.choose_language('ro')
    window.close()


def test_finishing_a_lossy_batch_no_longer_claims_metadata_is_dropped(tmp_path):
    from fxjpeg.engine import Result
    app = QApplication.instance() or QApplication([])
    window = Window()
    path = tmp_path / 'a.jpg'
    window.scanned([path])
    window.on_result(0, Result(path, path, 100, 50, 'Optimizat'))
    window.on_complete()
    assert 'metadate' not in window.status.text()
    window.close()


@pytest.mark.parametrize('surface', ['canvas', 'surface'])
def test_links_are_readable_in_both_themes(surface):
    from fxjpeg.app import DARK, LIGHT

    def luminance(colour):
        parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        parts = [p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
        return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]

    for palette in (LIGHT, DARK):
        high, low = sorted((luminance(palette['link']), luminance(palette[surface])), reverse=True)
        assert (high + 0.05) / (low + 0.05) >= 4.5, palette['link']


def test_selected_photos_can_be_removed_without_losing_other_results(tmp_path):
    from PySide6.QtCore import QItemSelectionModel
    from fxjpeg.engine import Result
    app = QApplication.instance() or QApplication([])
    window = Window()
    paths = [tmp_path / f'{i}.jpg' for i in range(4)]
    window.scanned(paths)
    window.on_result(3, Result(paths[3], paths[3], 100, 40, 'Optimizat'))
    flags = QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows
    for row in (0, 2):
        window.table.selectionModel().select(window.table.model().index(row, 0), flags)
    assert window.remove_action.isEnabled()
    window.remove_action.trigger()
    assert window.files == [paths[1], paths[3]] and window.table.rowCount() == 2
    assert list(window.results) == [1] and window.table.item(1, 0).text() == '3.jpg'
    assert window.count.text() == '2'
    window.set_busy(True)
    window.table.selectRow(0)
    assert not window.remove_action.isEnabled()
    window.remove_selected()
    assert window.table.rowCount() == 2, 'the running batch refers to rows by number'
    window.set_busy(False)
    window.close()


def test_a_photo_can_be_shown_in_its_folder(tmp_path, monkeypatch):
    from pathlib import Path
    from fxjpeg.engine import Result
    app = QApplication.instance() or QApplication([])
    opened = []
    monkeypatch.setattr('fxjpeg.app.QDesktopServices.openUrl', lambda url: opened.append(url.toLocalFile()))
    window = Window()
    path = tmp_path / 'a.jpg'
    window.scanned([path])
    window.show_in_folder(0)
    window.on_result(0, Result(path, tmp_path / 'out' / 'a.jpg', 10, 5, 'Optimizat'))
    window.show_in_folder(0)
    # Qt returns forward slashes on Windows, so compare paths rather than text.
    assert [Path(p) for p in opened] == [tmp_path, tmp_path / 'out']
    window.close()


def test_every_main_command_is_in_the_menu_with_a_shortcut(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    window = Window()
    assert window.file_menu.title() == 'Fișier'
    actions = [action for action in window.file_menu.actions() if not action.isSeparator()]
    assert [action.text() for action in actions] == [
        'Adaugă fotografii', 'Alege folder', 'Optimizează', 'Oprește', 'Scoate din listă', 'Golește lista']
    assert all(action.shortcut().toString() for action in actions[:4])
    assert not window.remove_action.shortcuts(), 'a bare key in the macOS menu bar would fire while typing'
    started = []
    monkeypatch.setattr('fxjpeg.app.Worker.start', lambda worker: started.append(worker))
    assert not window.start_action.isEnabled() and not window.stop_action.isEnabled()
    window.scanned([tmp_path / 'a.jpg'])
    assert window.start_action.isEnabled()
    window.start_action.trigger()
    assert started and window.stop_action.isEnabled() and not window.start_action.isEnabled()
    window.worker = None
    window.set_busy(False)
    window.stop.hide()
    window.choose_language('en')
    assert window.file_menu.title() == 'File' and window.start_action.text() == 'Optimize'
    window.choose_language('ro')
    window.close()


def test_long_file_names_keep_their_number_visible():
    from PySide6.QtCore import Qt
    app = QApplication.instance() or QApplication([])
    window = Window()
    assert window.table.textElideMode() == Qt.TextElideMode.ElideMiddle
    window.close()


def test_delete_keys_remove_from_the_list_but_not_while_typing(tmp_path):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    app = QApplication.instance() or QApplication([])
    window = Window()
    window.show()
    window.activateWindow()
    window.scanned([tmp_path / f'{i}.jpg' for i in range(3)])
    window.resize_check.setChecked(True)
    window.table.selectRow(0)
    window.edge.setFocus()
    app.processEvents()
    for key in (Qt.Key.Key_Backspace, Qt.Key.Key_Delete):
        QTest.keyClick(window.edge, key)
    assert window.table.rowCount() == 3
    for expected, key in ((2, Qt.Key.Key_Delete), (1, Qt.Key.Key_Backspace)):
        window.table.setFocus()
        window.table.selectRow(0)
        app.processEvents()
        QTest.keyClick(window.table, key)
        assert window.table.rowCount() == expected
    window.close()


def test_first_window_leaves_room_for_the_frame_and_taskbar(monkeypatch):
    app = QApplication.instance() or QApplication([])

    class Screen:
        def availableGeometry(self):
            return QRect(0, 0, 1366, 728)

    monkeypatch.setattr('fxjpeg.app.QGuiApplication.primaryScreen', lambda: Screen())
    window = Window()
    assert window.height() <= 728 - 80 and window.width() <= 1366 - 40
    assert window.pos().x() >= 0 and window.pos().y() >= 0
    assert window.pos().y() + window.height() <= 728 - 40
    window.close()


def test_level_slider_answers_mouse_and_keys_but_not_the_wheel():
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QMouseEvent, QWheelEvent
    from PySide6.QtTest import QTest
    app = QApplication.instance() or QApplication([])
    window = Window()
    window.show()
    mode = window.mode

    def circle(index):
        return QPoint(int(mode.width() * (index + .5) / 4), 23)

    QTest.mouseClick(mode, Qt.MouseButton.LeftButton, pos=circle(3))
    assert mode.value() == 3
    QTest.mouseClick(mode, Qt.MouseButton.LeftButton, pos=circle(0))
    assert mode.value() == 0
    QTest.keyClick(mode, Qt.Key.Key_Right)
    assert mode.value() == 1
    QTest.keyClick(mode, Qt.Key.Key_Left)
    assert mode.value() == 0
    drag = QMouseEvent(QEvent.Type.MouseMove, QPointF(circle(2)), QPointF(circle(2)),
                       Qt.MouseButton.NoButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    QApplication.sendEvent(mode, drag)
    assert mode.value() == 2
    wheel = QWheelEvent(QPointF(circle(2)), QPointF(circle(2)), QPoint(), QPoint(0, 120),
                        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                        Qt.ScrollPhase.NoScrollPhase, False)
    QApplication.sendEvent(mode, wheel)
    assert mode.value() == 2
    window.close()


def test_already_optimized_hint_names_the_current_level():
    from fxjpeg.app import status_text
    QApplication.instance() or QApplication([])
    window = Window()
    assert status_text('Deja optimizat — încearcă Vizual') == 'Deja optimizat — încearcă Echilibrat'
    window.close()


def _noise_photo(path, size=(600, 400)):
    from PIL import Image
    Image.effect_noise(size, 30).convert('RGB').save(path, quality=98)
    return path


def _run_batch(app, window):
    import time
    window.start.click()
    deadline = time.monotonic() + 60
    while window.busy and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.02)
    assert not window.busy


def test_one_crashing_photo_does_not_lose_the_other_results(tmp_path, monkeypatch):
    import fxjpeg.app as app_module
    from fxjpeg.engine import Options, Result
    QApplication.instance() or QApplication([])

    def process(path, options, progress=None, cancelled=None):
        if path.name == 'a.jpg':
            raise PermissionError(1, 'Operation not permitted')
        return Result(path, path, 10, 5, 'Optimizat')

    monkeypatch.setattr(app_module, 'process', process)
    worker = app_module.Worker([tmp_path / 'a.jpg', tmp_path / 'b.jpg'], Options(mode='visual'))
    got = {}
    worker.item.connect(lambda row, result: got.__setitem__(row, result))
    worker.run()
    assert sorted(got) == [0, 1] and got[0].error and not got[1].error


def _replace_window(tmp_path, monkeypatch, names):
    from PySide6.QtWidgets import QMessageBox
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(QMessageBox, 'question', lambda *a, **k: QMessageBox.StandardButton.Yes)
    photos = [_noise_photo(tmp_path / name) for name in names]
    window = Window()
    window.destination.setCurrentIndex(1)
    window.scanned(photos)
    return app, window, photos


def test_finished_replace_batch_deletes_the_originals(tmp_path, monkeypatch):
    from fxjpeg.engine import BACKUP_FOLDER
    app, window, [first] = _replace_window(tmp_path, monkeypatch, ['a.jpg'])
    original = first.read_bytes()
    _run_batch(app, window)
    once = first.read_bytes()
    assert once != original
    assert not (tmp_path / BACKUP_FOLDER).exists() and window.undo.isHidden()

    # A second Start must not compress the replaced photo again.
    second = _noise_photo(tmp_path / 'b.jpg')
    window.scanned([second])
    _run_batch(app, window)
    assert first.read_bytes() == once
    assert window.table.item(0, 3).text() == 'Deja înlocuită'
    assert not (tmp_path / BACKUP_FOLDER).exists()
    window.close()


def test_stopped_replace_batch_keeps_the_originals_until_one_finishes(tmp_path, monkeypatch):
    import fxjpeg.app as app_module
    from fxjpeg.engine import BACKUP_FOLDER, Cancelled
    real = app_module.process

    def stop_at_b(path, options, **kwargs):
        if path.name == 'b.jpg':
            raise Cancelled('oprit')
        return real(path, options, **kwargs)

    app, window, [first, second] = _replace_window(tmp_path, monkeypatch, ['a.jpg', 'b.jpg'])
    original = first.read_bytes()
    monkeypatch.setattr(app_module, 'process', stop_at_b)
    _run_batch(app, window)
    assert (tmp_path / BACKUP_FOLDER / 'a.jpg').read_bytes() == original
    assert not window.undo.isHidden()

    window.undo_last_batch()
    assert first.read_bytes() == original and window.undo.isHidden()

    _run_batch(app, window)  # stopped again, then run to the end
    monkeypatch.setattr(app_module, 'process', real)
    _run_batch(app, window)
    assert not (tmp_path / BACKUP_FOLDER).exists() and window.undo.isHidden()
    window.close()


def test_a_batch_never_holds_more_photos_than_memory_allows(tmp_path, monkeypatch):
    import threading
    import time
    import fxjpeg.app as app_module
    from fxjpeg import lossy
    from fxjpeg.engine import Options, Result
    QApplication.instance() or QApplication([])
    photos = [_noise_photo(tmp_path / f'{n}.jpg') for n in range(4)]
    assert lossy.photo_cost(photos[0]) == 600 * 400 * lossy.PHOTO_BYTES_PER_PIXEL
    lock, running, peak = threading.Lock(), [0], [0]
    together = threading.Barrier(2, timeout=10)  # two really must run at once

    def process(path, options, **kwargs):
        with lock:
            running[0] += 1
            peak[0] = max(peak[0], running[0])
        together.wait()
        time.sleep(.05)
        with lock:
            running[0] -= 1
        return Result(path, path, 1, 1, 'Optimizat')

    monkeypatch.setattr(app_module, 'process', process)
    monkeypatch.setattr(app_module, 'worker_count', lambda: 4)
    monkeypatch.setattr(lossy, 'photo_gate', lossy.MemoryGate(lossy.photo_cost(photos[0]) * 2))
    app_module.Worker(photos, Options(mode='visual')).run()
    assert peak[0] == 2


def test_installation_is_checked_once_per_version(monkeypatch):
    import time
    import fxjpeg.app as app_module
    app = QApplication.instance() or QApplication([])
    runs = []
    monkeypatch.setattr(app_module.selftest, 'problems', lambda: runs.append(1) or [])
    for _ in range(2):
        window = Window()
        window.check_installation_on_launch()
        deadline = time.monotonic() + 10
        while window.self_check and window.self_check.isRunning() and time.monotonic() < deadline:
            time.sleep(.01)
        app.processEvents()
        window.close()
    assert runs == [1]


def test_errors_are_written_to_a_local_log(tmp_path, monkeypatch):
    import logging
    import sys
    import subprocess
    import fxjpeg.app as app_module
    from fxjpeg import engine
    QApplication.instance() or QApplication([])

    def fail(command, *args, **kwargs):
        raise subprocess.CalledProcessError(1, command, stderr='motor stricat')

    monkeypatch.setattr(engine, '_run_variant', fail)
    path = tmp_path / 'logs' / 'errors.log'
    hook = sys.excepthook
    handler = app_module.start_error_log(path)
    try:
        window = Window()
        photo = _noise_photo(tmp_path / 'a.jpg')
        engine.process(photo, engine.Options(mode='visual'))
        try:
            raise ValueError('neprinsă')
        except ValueError:
            sys.excepthook(*sys.exc_info())
        text = path.read_text(encoding='utf-8')
        assert 'a.jpg: ' in text and 'motor stricat' in text and 'ValueError: neprinsă' in text
        assert window.error_log_action.text() == 'Deschide jurnalul de erori'
        window.close()
    finally:
        sys.excepthook = hook
        logging.getLogger('fxjpeg').removeHandler(handler)
        handler.close()
