"""
Simple Mobile JPEG Gallery Optimizer Demo
Demonstrates the UI structure for Android/iOS mobile gallery
"""

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image as KivyImage
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp


class GalleryCard(BoxLayout):
    """Card displaying a thumbnail image"""
    def __init__(self, image_source, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.size_hint = (None, None)
        self.size = (dp(120), dp(120))
        self.radius = [dp(8)]
        self.md_bg_color = (0.2, 0.2, 0.2, 1)
        
        with self.canvas:
            Color(0.8, 0.8, 0.8)
            self.rect = Rectangle(pos=self.pos, size=self.size)
        
        # Image widget
        self.image = KivyImage(
            source=image_source,
            keep_ratio=True,
            allow_stretch=True
        )
        self.add_widget(self.image)
        
        # Bind to update rectangle position
        self.bind(pos=self._update_rect, size=self._update_rect)
    
    def _update_rect(self, instance, value):
        self.rect.pos = instance.pos
        self.rect.size = instance.size


class OptimizerDemoApp(App):
    def build(self):
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Teal"
        
        # Main layout
        main_layout = BoxLayout(orientation='vertical')
        
        # Toolbar
        from kivymd.uix.toolbar import MDTopAppBar
        toolbar = MDTopAppBar(
            title="FX JPEG Gallery",
            left_action_items=[["menu", lambda x: None]],
            right_action_items=[["camera", lambda x: None]],
        )
        main_layout.add_widget(toolbar)
        
        # Content
        content = BoxLayout(orientation='vertical', spacing=dp(10), padding=dp(10))
        
        # Stats
        stats = BoxLayout(size_hint_y=None, height=dp(40))
        stats.add_widget(Label(text="0 photos", halign='left', font_size=14))
        stats.add_widget(Label(text="0 MB saved", halign='right', font_size=14))
        content.add_widget(stats)
        
        # Mode selection
        mode_layout = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(5))
        btn_visual = Button(text="Mod Vizual", size_hint_x=0.5)
        btn_compact = Button(text="Mod Compact", size_hint_x=0.5)
        mode_layout.add_widget(btn_visual)
        mode_layout.add_widget(btn_compact)
        content.add_widget(mode_layout)
        
        # Gallery area
        scroll = ScrollView()
        gallery = GridLayout(cols=3, spacing=dp(5), padding=dp(5), size_hint_y=None)
        gallery.bind(minimum_height=gallery.setter('height'))
        
        # Add sample images (placeholders)
        for i in range(9):
            card = GalleryCard(image_source="")  # Empty placeholder
            gallery.add_widget(card)
        
        scroll.add_widget(gallery)
        content.add_widget(scroll, 1)
        
        # Progress
        progress = Button(text="Progress: 0%", size_hint_y=None, height=dp(8))
        content.add_widget(progress)
        
        # Action buttons
        actions = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(5))
        btn_optimize = Button(text="Optimize Selected")
        btn_undo = Button(text="Undo Last", disabled=True)
        actions.add_widget(btn_optimize)
        actions.add_widget(btn_undo)
        content.add_widget(actions)
        
        main_layout.add_widget(content, 1)
        return main_layout


if __name__ == '__main__':
    OptimizerDemoApp().run()