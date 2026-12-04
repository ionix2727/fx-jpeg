"""Mobile JPEG Gallery Optimizer - Android & iOS app
A KivyMD application for browsing, optimizing, and reducing
photo file sizes in the device gallery.
"""

import os
import threading
import math
from pathlib import Path
from io import BytesIO

from kivy.core.image import Image as CoreImage
from kivy.core.window import Window
from kivy.logger import Logger
from kivy.metrics import dp
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.image import Image as KivyImage
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserIconView
from kivy.uix.popup import Popup
from kivy.uix.progressbar import ProgressBar
from kivy.uix.spinner import Spinner

from kivymd.app import MDApp
from kivymd.uix.card import MDCard
from kivymd.uix.button import MDButton


# Simple toast function - works on both desktop and mobile
toast = lambda msg: print(f"TOAST: {msg}")


class OptimizerApp(MDApp):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.original_images = []
        self.optimized_images = []
        self.current_index = 0
        self.selected_quality = "visual"
        self.max_edge = 2048
        self.dialog = None
        self.file_manager = None
        self.is_processing = False

    def build(self):
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Teal"
        Window.clearcolor = (0.1, 0.1, 0.1, 1)
        return self._build_layout()

    def _build_layout(self):
        """Build the user interface layout."""
        main_layout = BoxLayout(orientation='vertical')

        # Content area
        content = BoxLayout(orientation='vertical', spacing=dp(10), padding=dp(10))

        # Stats row
        stats = BoxLayout(size_hint_y=None, height=dp(40))
        self.original_count = Label(text="0 photos", halign='left', font_size=14)
        self.saved_space = Label(text="0 MB saved", halign='right', font_size=14)
        stats.add_widget(self.original_count)
        stats.add_widget(Label(size_hint_x=1))  # spacer
        stats.add_widget(self.saved_space)
        content.add_widget(stats)

        # Mode selection
        mode_layout = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(5))
        self.mode_visual = MDButton()
        self.mode_visual.bind(on_press=lambda x: self.set_mode("visual"))
        self.mode_compact = MDButton()
        self.mode_compact.bind(on_press=lambda x: self.set_mode("compact"))
        # Set text after creation
        self.mode_visual.text = "Mod Vizual"
        self.mode_compact.text = "Mod Compact"
        mode_layout.add_widget(self.mode_visual)
        mode_layout.add_widget(self.mode_compact)
        content.add_widget(mode_layout)

        # Max edge selector
        edge_layout = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(5))
        self.edge_spinner = Spinner(
            text="Marime max: " + str(self.max_edge) + "px",
            values=["256", "512", "1024", "2048", "3000"],
            size_hint_x=0.6,
        )
        self.edge_value = Label(text=str(self.max_edge) + "px", size_hint_x=0.4)
        edge_layout.add_widget(self.edge_spinner)
        edge_layout.add_widget(self.edge_value)
        content.add_widget(edge_layout)

        # Gallery scroll view
        self.scroll = ScrollView()
        self.gallery = GridLayout(cols=3, spacing=dp(5), padding=dp(5), size_hint_y=None)
        self.gallery.bind(minimum_height=self.gallery.setter('height'))
        self.scroll.add_widget(self.gallery)
        content.add_widget(self.scroll, 1)

        # Progress bar
        self.progress = ProgressBar(value=0, size_hint_y=None, height=dp(8))
        content.add_widget(self.progress)

        # Action buttons
        actions = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(5))
        self.optimize_btn = MDButton()
        self.optimize_btn.bind(on_press=self.start_optimization)
        self.optimize_btn.text = "Optimize Selected"
        self.undo_btn = MDButton()
        self.undo_btn.bind(on_press=self.undo_last)
        self.undo_btn.disabled = True
        self.undo_btn.text = "Undo Last"
        actions.add_widget(self.optimize_btn)
        actions.add_widget(self.undo_btn)
        content.add_widget(actions)

        main_layout.add_widget(content, 1)
        return main_layout

    def set_mode(self, mode):
        self.selected_quality = mode
        # Update button text to show selection
        if mode == "visual":
            self.mode_visual.text = "Mod Vizual (selectat)"
            self.mode_compact.text = "Mod Compact"
        else:
            self.mode_visual.text = "Mod Vizual"
            self.mode_compact.text = "Mod Compact (selectat)"

    def open_file_manager(self):
        if self.is_processing:
            toast("Asteapta procesul actual sa se termine!")
            return
        # Simple file dialog approach - list current directory
        self.load_images(os.path.expanduser("~"))

    def load_images(self, directory):
        self.original_images = []
        self.optimized_images = []
        self.current_index = 0
        self.gallery.clear_widgets()

        ext = ('.jpg', '.jpeg', '.png', '.heic')
        try:
            files = sorted([
                f for f in os.listdir(directory)
                if f.lower().endswith(ext)
            ])
        except Exception as e:
            toast("Eroare la citirea folderului: " + str(e))
            return

        self.original_count.text = str(len(files)) + " photos"

        for filename in files:
            filepath = os.path.join(directory, filename)
            self.original_images.append(filepath)
            # Thumbnail
            btn = MDCard(
                size_hint=(None, None), size=(dp(120), dp(120)),
                radius=[dp(8)],
                md_bg_color=(0.2, 0.2, 0.2, 1),
            )

            # Load and resize thumbnail
            try:
                from PIL import Image
                img = Image.open(filepath)
                img.thumbnail((100, 100))
                from io import BytesIO
                buf = BytesIO()
                img.save(buf, format='JPEG', quality=85)
                buf.seek(0)
                from kivy.core.image import Image as CoreImage
                core_img = CoreImage(buf)
                texture = core_img.texture
                img_widget = KivyImage(texture=texture, keep_ratio=True)
                btn.add_widget(img_widget)
            except Exception:
                # Placeholder if image can't load
                pass

            # Tap to select
            btn.bind(on_press=lambda x, fp=filepath: self.select_image(fp))
            self.gallery.add_widget(btn)

        # Add empty placeholder if no images
        if not self.original_images:
            empty = Label(text="No JPEG images found", halign='center', color=(0.6, 0.6, 0.6, 1))
            self.gallery.add_widget(empty)

    def select_image(self, filepath):
        self.current_index = self.original_images.index(filepath)
        # Show preview with info
        toast("Ati selectat: " + os.path.basename(filepath))

    def start_optimization(self):
        if self.is_processing:
            return

        if not self.original_images:
            toast("Nu exista imagini incarcate!")
            return

        self.is_processing = True
        self.progress.value = 0
        self.optimize_btn.disabled = True
        self.undo_btn.disabled = True

        # Run optimization in background thread
        threading.Thread(target=self.optimize_all, daemon=True).start()

    def optimize_all(self):
        total = len(self.original_images)
        saved_total = 0

        for i, filepath in enumerate(self.original_images):
            try:
                result = self.optimize_single(filepath)
                if result:
                    saved_total += result['saved']
                    self.optimized_images.append({
                        'original': filepath,
                        'optimized': result['output'],
                    })

                # Update progress on main thread
                Clock.schedule_once(
                    lambda dt, i=i: setattr(self.progress, 'value', int((i+1)/total*100)), 0
                )
            except Exception as e:
                Logger.error("Optimization error: " + str(e))

        # Switch to optimized view
        Clock.schedule_once(self.show_optimization_results, 0)

    def _compute_psnr(self, img_orig, img_check):
        """Compute approximate PSNR between two PIL Images using ImageChops/ImageStat."""
        from PIL import ImageChops, ImageStat
        diff = ImageChops.difference(img_orig, img_check.convert('RGB'))
        stat = ImageStat.Stat(diff)
        # Mean squared error from pixel differences
        mse = sum(stat.rms) / 3  # average RMS across channels
        return 10 * math.log10(255**2 / mse) if mse > 0 else 99

    def optimize_single(self, filepath):
        from PIL import Image
        from io import BytesIO

        try:
            img = Image.open(filepath)
            original_size = os.path.getsize(filepath)

            # Apply selected mode
            mode = self.selected_quality

            # Mode configuration
            if mode == "visual":
                qualities = [70, 74, 78, 82, 86, 90, 95]
                floor_psnr = 40.0
            else:  # compact
                qualities = [52, 58, 65, 72, 80, 88, 95]
                floor_psnr = 33.0

            best_data = None
            # Find best quality that meets PSNR floor
            for q in qualities:
                buf = BytesIO()
                img.save(buf, 'JPEG', quality=q, optimize=True, progressive=True)
                buf.seek(0)
                with Image.open(buf) as check:
                    psnr = self._compute_psnr(img, check)
                    if psnr >= floor_psnr:
                        best_data = buf.getvalue()
                        break

            # Fallback: use best quality if none met the floor
            if best_data is None:
                buf = BytesIO()
                img.save(buf, 'JPEG', quality=95, optimize=True, progressive=True)
                best_data = buf.getvalue()

            output_name = os.path.splitext(os.path.basename(filepath))[0] + "_opt.jpg"
            output_path = os.path.join(os.path.dirname(filepath), output_name)
            with open(output_path, 'wb') as f:
                f.write(best_data)

            after_size = os.path.getsize(output_path)
            saved = original_size - after_size

            return {
                'output': output_path,
                'saved': saved,
                'original_size': original_size,
                'after_size': after_size,
            }

        except Exception as e:
            Logger.error("Single optimize error: " + str(e))
            return None

    def show_optimization_results(self, dt):
        self.is_processing = False
        self.optimize_btn.disabled = False
        self.undo_btn.disabled = False

        if not self.optimized_images:
            toast("Nu s-a putut optimiza nicio imagine!")
            return

        # Show summary
        total_original = sum(os.path.getsize(f['original']) for f in self.optimized_images)
        total_optimized = sum(os.path.getsize(f['optimized']) for f in self.optimized_images)
        saved_mb = (total_original - total_optimized) / (1024 * 1024)

        self.saved_space.text = "{:.1f} MB saved".format(saved_mb)

        # Show optimized gallery
        self.gallery.clear_widgets()
        for i, item in enumerate(self.optimized_images):
            btn = MDCard(
                size_hint=(None, None), size=(dp(120), dp(120)),
                radius=[dp(8)],
                md_bg_color=(0.1, 0.5, 0.3, 1),
            )

            try:
                from PIL import Image
                img = Image.open(item['optimized'])
                img.thumbnail((100, 100))
                from io import BytesIO
                buf = BytesIO()
                img.save(buf, format='JPEG', quality=85)
                buf.seek(0)
                from kivy.core.image import Image as CoreImage
                core_img = CoreImage(buf)
                texture = core_img.texture
                kivy_img = KivyImage(texture=texture, keep_ratio=True)
                btn.add_widget(kivy_img)
            except Exception:
                pass

            # Save button
            save_btn = MDButton()
            save_btn.bind(on_press=lambda x, path=item['optimized']: self.save_optimized(path))
            save_btn.text = "Salveaza"
            btn.add_widget(save_btn)

            self.gallery.add_widget(btn)

        # Switch to optimized view
        self.mode_visual.text = "Mod Vizual (Optimizat)"
        self.mode_compact.text = "Mod Compact (Optimizat)"

    def save_optimized(self, filepath):
        import shutil
        dest = filepath + ".saved"
        try:
            shutil.copy2(filepath, dest)
            toast("Imagine salvata: " + os.path.basename(dest))
        except Exception as e:
            toast("Eroare la salvat: " + str(e))

    def undo_last(self):
        if self.optimized_images:
            last = self.optimized_images.pop()
            original = last['original']
            # Remove optimized version
            if os.path.exists(last['optimized']):
                os.remove(last['optimized'])
            toast("Undo: " + os.path.basename(original) + " respectat")
            self.load_images(os.path.dirname(original))


if __name__ == '__main__':
    OptimizerApp().run()