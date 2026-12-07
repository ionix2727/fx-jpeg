import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
from fxjpeg.app import Window


@pytest.fixture(autouse=True)
def romanian_interface():
    '''Persisted preferences are real; tests always start in the source language.'''
    QSettings('FXStudio', 'FX JPEG').setValue('language', 'ro')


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
    assert window.completion.text().startswith('Total economisit:')
    assert 'MB' in window.completion.text()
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
    assert window.saved.text() == '1.50 GB'
    assert window.completion.text() == 'Total economisit: 1.50 GB · 50.0% · fotografii reușite: 1'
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
    assert '3.00 MB' in window.completion.text()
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
    assert 'Imperceptibil' in window.mode_label.text() and window.resize_check.isEnabled()
    window.mode.setValue(3)
    assert 'fișier mic' in window.mode_label.text()
    window.mode.setValue(0)
    assert window.mode_label.text() == 'Fără pierderi' and not window.resize_check.isEnabled()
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
        'Ghid de utilizare', 'Despre FX JPEG', 'Verifică actualizările', 'Pagina de versiuni', 'Raportă un bug']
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


def test_footer_credits_and_social_links():
    import fxjpeg.app as app_module
    app = QApplication.instance() or QApplication([])
    window = Window()
    tips, texts = [], []
    for button in window.findChildren(app_module.QPushButton):
        texts.append(button.text())
        tips.append(button.toolTip())
    assert 'Credite: FxStudio.ro Team' in [label.text() for label in window.findChildren(app_module.QLabel)]
    for url in (app_module.COFFEE_URL, app_module.WEBSITE_URL,
                *(url for _, _, url in app_module.SOCIAL_LINKS)):
        assert any(url in tip for tip in tips), f'{url} is missing from the credits row'
    assert any('cafea' in text for text in texts)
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
    assert window.mode_label.text() == 'Visual quality · automatic'
    window.mode.setValue(3)
    assert 'small file' in window.mode_label.text()
    window.mode.setValue(0)
    assert window.mode_label.text() == 'Lossless'
    assert window.table.horizontalHeaderItem(3).text() == 'STATUS'
    assert window.clear.text() == 'Clear list'
    window.choose_language('ro')
    assert window.tagline.text() == 'Imagini mai multe. Spațiu mai puțin!'
    assert window.mode_label.text() == 'Fără pierderi'
    window.close()


def test_intro_block_removed_and_credits_bar_separate():
    import fxjpeg.app as app_module
    app = QApplication.instance() or QApplication([])
    window = Window()
    texts = [label.text() for label in window.findChildren(app_module.QLabel)]
    assert not any('Fotografii mari' in text for text in texts)
    assert not any('în câțiva pași' in text for text in texts)
    bars = [frame for frame in window.findChildren(app_module.QFrame)
            if frame.objectName() == 'creditsBar']
    assert len(bars) == 1
    footer = [frame for frame in window.findChildren(app_module.QFrame)
              if frame.objectName() == 'footer'][0]
    assert not footer.isAncestorOf(window.credits_label)
    assert bars[0].isAncestorOf(window.credits_label)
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


def test_replace_batch_can_be_undone(tmp_path, monkeypatch):
    import time
    from PIL import Image, ImageDraw
    import fxjpeg.app as app_module
    app = QApplication.instance() or QApplication([])

    class FakeBox:
        StandardButton = app_module.QMessageBox.StandardButton

        @staticmethod
        def question(*args, **kwargs):
            return FakeBox.StandardButton.Yes

    monkeypatch.setattr(app_module, 'QMessageBox', FakeBox)
    path = tmp_path / 'amintire.jpg'
    image = Image.new('RGB', (900, 600))
    draw = ImageDraw.Draw(image)
    for y in range(600):
        draw.line([(0, y), (900, y)], fill=(40 + y % 180, 90 + y % 60, 160 - y % 110))
    image.save(path, quality=97)
    original = path.read_bytes()
    window = Window()
    window.scanned([path])
    window.destination.setCurrentIndex(1)
    window.start_processing()
    deadline = time.monotonic() + 30
    while window.busy and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(.01)
    assert not window.busy
    assert window.results and window.results[0].backup, window.results
    assert not window.undo.isHidden(), 'replace batches must offer undo'
    assert path.read_bytes() != original
    window.undo_last_batch()
    assert path.read_bytes() == original
    assert window.undo.isHidden()
    assert '1 originale readuse' in window.status.text()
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
