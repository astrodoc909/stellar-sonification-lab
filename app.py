"""Stellar Sonification Lab 1.8.46: interactive desktop sky map."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser, font as tkfont
from pathlib import Path
import os
from stellar_lab.ui_feedback import InterfaceFeedback
from stellar_lab.project import load_project, save_project, validate_project, OPTIONS
import tempfile
import time
import threading
import queue
import shutil
from bisect import bisect_right
from stellar_lab.audio_transport import start_player, stop_player, trimmed_wav
from stellar_lab.playback import render_wav, events_for_stars, TIMBRES, synthesize_wav
from stellar_lab.mapping import PITCH_OPTIONS, VELOCITY_OPTIONS, TIME_OPTIONS

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.patches import Circle
from matplotlib.image import imread
from stellar_lab.celestial import project, earth_disk, split_depth, earth_cardinal_points, loop_disk
from matplotlib.path import Path as MarkerPath

from stellar_lab.catalog import load_catalog, prepare_catalog, filter_catalog, export_csv, identify_columns, validate_photometry
from stellar_lab.visualization import marker_size, bv_value, star_label, display_colors, AXES, axis_value, axis_bounds
from stellar_lab.sonification import write_midi, musical_details
from stellar_lab.color_filter import CATEGORIES, filter_by_color
from stellar_lab.timeline import TICK_COUNT, snap_fraction, move_region, format_timecode


class MenuChoice(ttk.Menubutton):
    """Native menu with the small selection API used by the catalog controls."""
    def __init__(self, parent, values=(), **kwargs):
        self.variable = tk.StringVar(master=parent)
        super().__init__(parent, textvariable=self.variable, **kwargs)
        self.menu = tk.Menu(self, tearoff=False, font=tkfont.nametofont('TkMenuFont'))
        self.configure(menu=self.menu)
        self['values'] = values

    def __setitem__(self, key, value):
        if key != 'values':
            return super().__setitem__(key, value)
        self.options = tuple(value)
        self.menu.delete(0, 'end')
        for option in self.options:
            self.menu.add_radiobutton(label=option, value=option, variable=self.variable,
                                      command=lambda: self.event_generate('<<ComboboxSelected>>'))

    def __getitem__(self, key):
        return self.options if key == 'values' else super().__getitem__(key)

    def get(self):
        return self.variable.get()

    def set(self, value):
        self.variable.set(value)

    def current(self, index):
        self.set(self.options[index])


class Timeline(tk.Canvas):
    """Time ruler and independently editable normalized loop interval."""
    def __init__(self, parent, app):
        super().__init__(parent, height=64, highlightthickness=0, background='#343b45')
        self.app = app
        self.value = 0.0
        self.bind('<Configure>', lambda event: self.set(self.value))
        self.bind('<Motion>', self.update_cursor)
        self.bind('<Leave>', self.clear_cursor)
        self._cursor_mode = None
        self._cursor_xy = None

    def loop_hit(self, x):
        f = self.fraction_at(x)
        a, b = self.app.loop_region
        tolerance = 12 / max(1, self.bounds()[1] - self.bounds()[0])
        if min(abs(f-a), abs(f-b)) <= tolerance:
            return 'left' if abs(f-a) <= abs(f-b) else 'right'
        return 'move' if a < f < b else 'new'

    def update_cursor(self, event):
        mode = self.loop_hit(event.x) if event.y < 27 else 'seek'
        if mode in ('left', 'right') and self.app.timeline_reversed():
            mode = 'right' if mode == 'left' else 'left'
        self._cursor_mode = mode
        self._cursor_xy = (event.x, event.y)
        self.delete('resize_cursor')
        if mode in ('left', 'right'):
            try:
                self.configure(cursor='none')
                self.draw_resize_cursor()
                return
            except tk.TclError:
                pass
        cursor = {'left': 'left_side', 'right': 'right_side',
                  'move': 'fleur', 'new': 'crosshair', 'seek': ''}[mode]
        try:
            self.configure(cursor=cursor)
        except tk.TclError:
            self.configure(cursor='sb_h_double_arrow' if mode in ('left', 'right') else '')

    def clear_cursor(self, event=None):
        self._cursor_mode = None
        self.delete('resize_cursor')
        self.configure(cursor='')

    def draw_resize_cursor(self):
        if self._cursor_mode not in ('left', 'right') or self._cursor_xy is None:
            return
        x, y = self._cursor_xy
        d = 1 if self._cursor_mode == 'left' else -1
        points = (x+7*d,y-10,x,y-10,x,y+10,x+7*d,y+10)
        for color, width in (('#20252c', 7), ('white', 4)):
            self.create_line(*points, fill=color, width=width, tags='resize_cursor')

    def bounds(self):
        width = self.winfo_width()
        if hasattr(self.app, 'ax') and not getattr(self.app, 'sphere', False):
            box = self.app.ax.get_position()
            return width * box.x0, width * box.x1
        return 9, max(10, width-9)

    def fraction_at(self, x):
        left, right = self.bounds()
        f = max(0., min(1., (x-left)/max(1, right-left)))
        return 1-f if self.app.timeline_reversed() else f

    def set(self, value):
        self.value = max(0., min(100., float(value)))
        if hasattr(self.app, 'timecode'):
            self.app.timecode.config(text=format_timecode(self.value / 100 * (self.app.play_duration or self.app.timeline_duration())))
        self.delete('all')
        left, right = self.bounds()
        def px(f):
            return left + (right-left)*(1-f if self.app.timeline_reversed() else f)
        a,b = sorted(px(f) for f in self.app.loop_region)
        enabled = self.app.loop_enabled.get()
        self.create_rectangle(a, 2, b, 24, fill='#65baf0' if enabled else '#344653',
                              outline='#a0d8ff' if enabled else '#64869e', width=2)
        for x,d in ((a,1),(b,-1)):
            self.create_line(x+7*d,5,x,5,x,21,x+7*d,21, fill='#245779' if enabled else '#64869e', width=4)
        self.create_rectangle(left, 27, right, 63, fill='#242931', outline='')
        duration = self.app.timeline_duration()
        for i in range(TICK_COUNT+1):
            x=px(i/TICK_COUNT)
            self.create_line(x, 28, x, 40 if i%5==0 else 34, fill='#b0bac7')
            if i%5==0:
                t=int(duration*i/TICK_COUNT)
                self.create_text(x, 54, text=f'{t//60}:{t%60:02}', fill='white')
        x=px(self.value/100)
        self.create_line(x, 27, x, 64, fill='#68aaff', width=2)
        self.create_polygon(x-8,27,x+8,27,x+8,36,x,44,x-8,36,fill='#68aaff',outline='')
        self.draw_resize_cursor()


EMPTY_STAR_DETAILS = 'RA: —\nDec: —\nMagnitude: —\nB−V: —'
EMPTY_MUSIC_DETAILS = 'MIDI note: —\nFrequency: —\nMIDI velocity: —'


class StellarApp:
    def __init__(self, root):
        self.root = root
        style = self._configure_window(root)
        self._initialize_state()
        ttk.Label(root, text='STELLAR SONIFICATION LAB',
                  font=(self.ui_font, 19, 'bold'), anchor='center').pack(side=tk.TOP, fill=tk.X, pady=(4, 2))
        ttk.Label(root, text='Transforming astronomical data into sound', anchor='center').pack(fill=tk.X, pady=(0, 4))
        self._build_sidebar(root, style)
        self._build_plot(root)
        self._initialize_bindings()

    def _configure_window(self, root):
        root.title('Stellar Sonification Lab 1.8.46')
        root.geometry('1280x860')
        root.minsize(950, 650)
        available_fonts = set(tkfont.families(root))
        self.ui_font = next((f for f in ('Avenir Next', 'Avenir', 'Helvetica Neue', 'Helvetica') if f in available_fonts), 'Helvetica')
        style = ttk.Style(root)
        ui_font = (self.ui_font, 15)
        for name in ('TkDefaultFont', 'TkTextFont', 'TkMenuFont'):
            tkfont.nametofont(name, root=root).configure(family=self.ui_font, size=15)
        style.configure('.', font=ui_font)
        for widget_style in ('TLabel', 'TButton', 'TRadiobutton', 'TMenubutton', 'TEntry', 'TCombobox'):
            style.configure(widget_style, font=ui_font)
        style.configure('TButton', padding=(9, 9))
        root.option_add('*TCombobox*Listbox.font', ui_font)
        return style

    def _initialize_state(self):
        self.sphere = False
        self.sphere_angles = (35., 20.)
        self.sphere_drag = None
        self._sphere_drag_render_at = 0.0
        self._sphere_geometry = None
        self.zoom_level = 1.0
        self.star_scale = 1.0
        self.view_center = (180.0, 0.0)
        self._drag_anchor = None
        self._click_origin = None
        self.uniform_color = '#66aaff'
        self.rows = []
        self.catalog_columns = []
        self.project_path = None
        self.saved_state = None
        self.selected = []
        self.focus_row = None
        self.focus_marker = None
        self.scatter = None
        self.hover_index = None
        self.hover_marker = None
        self.hover_tooltip = None
        self.player = None
        self.audio_path = None
        self.play_position = 0.0
        self.play_started = None
        self.play_events = []
        self.next_highlight = 0
        self.play_duration = 0.0
        self.audio_cache = {}
        self._closed = threading.Event()
        self._render_lock = threading.Lock()
        self._cached_bv = None
        self._cached_mapping = None
        self.play_line = None
        self.play_line_rear = None
        self.play_glow = None
        self.rendering = False
        self.render_generation = 0
        self.offset_audio_path = None
        self.tick_job = None
        self._seeking = False
        self._seek_resume = False
        self._exporting = False

    def _build_sidebar(self, root, style):
        menu_bar = ttk.Frame(root, padding=(2, 7, 8, 7))
        menu_bar.pack(side=tk.TOP, fill=tk.X)
        # Use symmetric vertical padding; compensate for Aqua's native label baseline.
        style.configure('File.TMenubutton', padding=(1, 5, 8, 1), anchor='w')
        self.file_button = ttk.Menubutton(menu_bar, text='File', style='File.TMenubutton')
        self.file_button.pack(side=tk.LEFT)
        ttk.Separator(root, orient=tk.HORIZONTAL).pack(side=tk.TOP, fill=tk.X)
        controls_container = ttk.Frame(root)
        controls_container.pack(side=tk.LEFT, fill=tk.Y)
        scroll_canvas = tk.Canvas(controls_container, width=390, highlightthickness=0,
                                  borderwidth=0, background=style.lookup("TFrame", "background") or root.cget("background"))
        self.sidebar_canvas = scroll_canvas
        scrollbar = ttk.Scrollbar(controls_container, orient=tk.VERTICAL, command=scroll_canvas.yview)
        # Reserve the scrollbar gutter in both modes so the plot never shifts.
        gutter = ttk.Frame(controls_container, width=scrollbar.winfo_reqwidth())
        gutter.pack(side=tk.RIGHT, fill=tk.Y)
        gutter.pack_propagate(False)
        scroll_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        def update_scrollbar(first, last):
            scrollbar.set(first, last)
            if float(first) <= 0 and float(last) >= 1:
                scrollbar.pack_forget()
            elif not scrollbar.winfo_manager():
                scrollbar.pack(in_=gutter, side=tk.RIGHT, fill=tk.Y)
        scroll_canvas.configure(yscrollcommand=update_scrollbar)
        controls = ttk.Frame(scroll_canvas, padding=12)
        controls_window = scroll_canvas.create_window((0, 0), window=controls, anchor='nw')
        scroll_canvas.bind('<Configure>', lambda e: scroll_canvas.itemconfigure(controls_window, width=e.width))
        controls.bind('<Configure>', lambda e: scroll_canvas.configure(scrollregion=scroll_canvas.bbox('all')))
        def sidebar_wheel(event):
            widget = root.winfo_containing(event.x_root, event.y_root)
            while widget is not None and widget != controls_container:
                widget = getattr(widget, 'master', None)
            if widget is None:
                return
            delta = getattr(event, 'delta', 0)
            if getattr(event, 'num', None) == 4:
                units = -1
            elif getattr(event, 'num', None) == 5:
                units = 1
            elif delta:
                units = -int(delta / 120) if abs(delta) >= 120 else (-1 if delta > 0 else 1)
            else:
                return
            scroll_canvas.yview_scroll(units, 'units')
            return 'break'
        for sequence in ('<MouseWheel>', '<Button-4>', '<Button-5>'):
            root.bind_all(sequence, sidebar_wheel, add='+')
        ttk.Label(controls, text='Mode').pack(anchor='w')
        self.mode = tk.StringVar(value='Basic')
        mode_bar = ttk.Frame(controls)
        mode_bar.pack(fill=tk.X, pady=(3, 34))
        for mode_name in ('Basic', 'Advanced'):
            ttk.Radiobutton(mode_bar, text=mode_name, value=mode_name, variable=self.mode,
                            command=self.update_mode).pack(side=tk.LEFT, padx=(0, 12))
        self.advanced_panel = ttk.Frame(controls)
        ttk.Separator(self.advanced_panel).pack(fill=tk.X, pady=(0, 10))
        ttk.Label(self.advanced_panel, text="ADVANCED CONFIGURATION", font=(self.ui_font, 14, "bold")).pack(anchor="w", pady=(0, 3))
        controls = self._section(self.advanced_panel, "Catalog columns")
        self.fields = {}
        for key, title in (('ra', 'RA column (degrees)'), ('dec', 'Dec column (degrees)'),
                           ('mag', 'Magnitude column'), ('bv', 'B-V column (optional)')):
            ttk.Label(controls, text=title).pack(anchor='w', pady=(7, 0))
            cb = MenuChoice(controls, width=27)
            cb.pack(fill=tk.X)
            self.fields[key] = cb
        controls = self._section(self.advanced_panel, "Astronomical filters")
        self.filters = {}
        for key, title, default in (('ra_min', 'Minimum RA (°)', '0'), ('ra_max', 'Maximum RA (°)', '360'),
                                     ('dec_min', 'Minimum Dec (°)', '-90'), ('dec_max', 'Maximum Dec (°)', '90'),
                                     ('mag_max', 'Maximum magnitude', '6')):
            self.filters[key] = self._entry(controls, title, default)
        ttk.Label(controls, text='Color category (B−V index)').pack(anchor='w', pady=(7, 0))
        self.color_filter = MenuChoice(controls, width=27, values=list(CATEGORIES))
        self.color_filter.current(0)
        self.color_filter.pack(fill=tk.X)
        self.bv_min = self._entry(controls, 'B−V minimum (custom range only)', '-0.4')
        self.bv_max = self._entry(controls, 'B−V maximum (custom range only)', '2.0')
        controls = self._section(self.advanced_panel, "Visualization")
        self.x_axis = self._combo(controls, 'X-axis', list(AXES))
        self.y_axis = self._combo(controls, 'Y-axis', list(AXES))
        self.y_axis.current(1)
        self._plot_axes = tuple(list(AXES)[:2])
        self.plot_stars = []
        self.ra_direction = self._combo(controls, 'Right ascension direction',
                                        OPTIONS['ra_direction'], 6)
        self.color_mode = self._combo(controls, 'Star colors',
                                      OPTIONS['color_mode'])
        ttk.Button(controls, text='Choose uniform color', command=self.choose_color).pack(fill=tk.X, pady=4)
        self.background_mode = self._combo(controls, 'Map background', OPTIONS['background'])
        self.size_mode = self._combo(controls, 'Marker size', OPTIONS['size_mode'])
        controls = self._section(self.advanced_panel, "Sonification mappings")
        self.duration_entry = self._entry(controls, 'Total duration (seconds)', '60', 6)
        self.mapping_controls = {}
        for key, title, options in (('pitch', 'Note pitch', PITCH_OPTIONS),
                                    ('velocity', 'Note velocity', VELOCITY_OPTIONS),
                                    ('time', 'Time distribution', TIME_OPTIONS)):
            combo = self._combo(controls, title, options)
            self.mapping_controls[key] = combo
        ttk.Label(controls, text='Mappings apply to playback and MIDI.', wraplength=350).pack(anchor='w', pady=(4, 8))
        controls = self.advanced_panel
        ttk.Button(controls, text='Export selection as CSV', command=self.export).pack(fill=tk.X)
        controls = self.advanced_panel.master
        self.advanced_separator = ttk.Separator(controls)
        self.timbre = tk.StringVar(value=TIMBRES[0])
        self.loop_region = (0., 1.)
        self.loop_enabled = tk.BooleanVar(value=False)
        self.loop_drag = None
        self._loop_press_x = None
        self._loop_moved = False
        self.star_size_panel = ttk.Frame(controls)
        ttk.Label(self.star_size_panel, text='Star marker size').pack(anchor='w')
        self.star_size_slider = ttk.Scale(self.star_size_panel, from_=0.5, to=2.5, value=1.0,
                                          command=self.change_star_size)
        self.star_size_slider.pack(fill=tk.X)
        self.reset_defaults_button = ttk.Button(controls, text='Reset to defaults', command=self.reset_settings)
        self.catalog_summary = ttk.Frame(controls)
        self.catalog_summary.pack(fill=tk.X)
        ttk.Label(self.catalog_summary, text='CATALOG SUMMARY', font=(self.ui_font, 14, 'bold')).pack(anchor='w')
        self.filename = ttk.Label(self.catalog_summary, text='No catalog loaded', wraplength=350)
        self.filename.pack(anchor='w', pady=(7, 0))
        self.status = ttk.Label(self.catalog_summary, text='Load an astronomical catalog to begin.', wraplength=350)
        self.status.pack(anchor='w', pady=(7, 5))
        ttk.Separator(controls).pack(fill=tk.X, pady=(5, 0))
        ttk.Label(controls, text='STELLAR PROPERTIES', font=(self.ui_font, 14, 'bold')).pack(anchor='w', pady=(12, 3))
        self.details_name = ttk.Label(controls, text='No star selected', font=(self.ui_font, 19, 'bold'), wraplength=350, justify=tk.LEFT)
        self.details_name.pack(anchor='w', fill=tk.X)
        self.details = ttk.Label(controls, text=EMPTY_STAR_DETAILS, wraplength=350, justify=tk.LEFT)
        self.details.pack(anchor='w')
        self.sonification_heading = ttk.Label(controls, text='SONIFICATION PARAMETERS', font=(self.ui_font, 14, 'bold'))
        self.sonification_heading.pack(anchor='w', pady=(12, 3))
        self.music_details = ttk.Label(controls, text=EMPTY_MUSIC_DETAILS, justify=tk.LEFT, wraplength=350)
        self.music_details.pack(anchor='w')
        self.temporal_summary = ttk.Label(controls, text='', justify=tk.LEFT, wraplength=350)
        self.temporal_summary.pack(anchor='w', pady=(8, 0))
        self.total_time_var = tk.StringVar(value='')
        ttk.Separator(controls).pack(fill=tk.X, pady=10)
        ttk.Label(controls, text='AUDIO & MIDI EXPORT', font=(self.ui_font, 14, 'bold')).pack(anchor='w')
        export_grid = ttk.Frame(controls)
        export_grid.pack(fill=tk.X, pady=(8, 0))
        export_grid.columnconfigure(0, weight=1)
        ttk.Style(self.root).configure("Export.TButton", anchor="center", padding=(12, 0))
        ttk.Button(export_grid, style='Export.TButton', text='Export Audio (WAV)', command=self.export_audio).grid(row=0, column=0, sticky='ew', pady=(0, 2))
        self.simple_midi_button = ttk.Button(export_grid, style='Export.TButton', text='Export MIDI File', command=self.export_midi)
        self.simple_midi_button.grid(row=1, column=0, sticky='ew', pady=(0, 2))

    def _build_plot(self, root):
        plot_frame = ttk.Frame(root, padding=(4, 4, 18, 4))
        plot_frame.pack(side=tk.RIGHT, expand=True, fill=tk.BOTH)
        view_bar = ttk.Frame(plot_frame)
        view_bar.pack(pady=4)
        self.view_mode = tk.StringVar(value="2D Stellar Map")
        for label in ("2D Stellar Map", "3D Celestial Sphere"):
            ttk.Radiobutton(view_bar, text=label, value=label, variable=self.view_mode, command=self.switch_view).pack(side=tk.LEFT, padx=8)
        zoom_bar = ttk.Frame(plot_frame)
        zoom_bar.pack(side=tk.BOTTOM, pady=4)
        ttk.Button(zoom_bar, text='−', width=4, command=lambda: self.change_zoom(1 / 1.35)).pack(side=tk.LEFT)
        self.zoom_label = ttk.Label(zoom_bar, text='100%', anchor='center')
        self.zoom_label.pack(side=tk.LEFT, padx=12)
        ttk.Button(zoom_bar, text='+', width=4, command=lambda: self.change_zoom(1.35)).pack(side=tk.LEFT)
        ttk.Button(zoom_bar, text='Reset view', command=self.reset_view).pack(side=tk.LEFT, padx=(12, 0))
        transport_panel = tk.Frame(plot_frame, bg='#aeb0b3', highlightbackground='#777b80',
                                   highlightthickness=1, padx=8, pady=7)
        transport_panel.pack(side=tk.BOTTOM, pady=(4, 2), fill=tk.X)
        def transport_button(text, command, width=5, image=None):
            button = tk.Button(transport_panel, text=text, command=command, width=width,
                               font=(self.ui_font, 14, 'bold'), bg='#c3c6ca', fg='#20252c',
                               activebackground='#d9dce0', activeforeground='#20252c',
                               relief='flat', borderwidth=0, highlightthickness=0, pady=5)
            if image is not None:
                button.configure(image=image, width=width * 12)
            button.pack(side=tk.LEFT, padx=(0, 2), expand=True, fill=tk.BOTH)
            return button
        # Single transparent icon: both shapes share identical vertical bounds.
        self.restart_icon = tk.PhotoImage(master=self.root, width=24, height=24)
        ink = '#20252c'
        self.restart_icon.put(ink, to=(4, 5, 6, 19))
        for y in range(5, 19):
            left = 9 + abs(2 * y - 23) * 10 // 13
            self.restart_icon.put(ink, to=(left, y, 20, y + 1))
        transport_button('', self.restart, 3, image=self.restart_icon)
        transport_button('−5 s', lambda: self.skip_seconds(-5), 4)
        self.transport = transport_button('▶  Play', self.toggle_playback, 8)
        transport_button('+5 s', lambda: self.skip_seconds(5), 4)
        # Antialiased rounded cycle icon (transparent PNG).
        self.loop_icon = tk.PhotoImage(master=self.root, data="iVBORw0KGgoAAAANSUhEUgAAABwAAAAYCAYAAADpnJ2CAAAABmJLR0QA/wD/AP+gvaeTAAACtElEQVRIidWWy2sTURSHv5PXaBvbklrfljRMOimtBek/0KVbhQiCgqCgiIogLhRdC4ogPnDnRhAfC/U/cOHSio/UNjrGWBVFjI9YqtMkc1xoZGhvUqsi+sHd3HPm/OZ37p25F/4yMt8HVmYynTE/vAoRlYr1rFAY+RiMp1L93QCFwujELwv29vYunia2G183IdIbCClwH/SiFaqei8fjX0pl7w1AZ5u1ZGRkpDJvwR57YLMKp4GOwFPvUUJAeyD1lSj7VLgMYIUqbfl8/tPMeqGmYun+wypc+C52T5QtvieJ4qNcovg41yFVlonIDgUXWK7CpbkMNHTYY6/JqugVAJSjRbfvCFytzcyzbduqRKMJqYbPABvq840cRkxiqdRQuy/eWQBRTjx1c4cgZ8jr766K3JNqoN1zYGxpLeJtB7qAfKLdOvizxQKM5/ODU6aA0aEoGwFU9ZRpp9UpFEYnbNteNj29sCU4PzGRKZvaD6Y1HB6OJF++nQKiNcV+7uaeNDYyf2a39GaXAk+A8eduX/FPijUhG/42/hv+6gtnw8n0wFgyPTBmEjXu0t+hx8nb6pMBPFO8iWA23N093hacicU+T7muayxUR31/HYAot02fRoN/aTacTI/lQpa+C46qLHhdP35M2LZtAXsBVLhiyjEKOs79FiDTzImJiiw4DqQQXrfG9Lwp52fX8FotVNlt1WoltzC7pUNDQ9FSefoY6B5A8WXn6Ghu0lSo6fH0HQXWh/3orQrWttWOs6IesO21Xcn0mq2lsncXdB+gKhwoug9uNCpmPJ4cx1nk+dEygKhsVOEk6A8hhUkBHwhuqpIou566OePaNXUYj8e/AB+AD4n22PXWmO+oyH7gDuALxANiDwU94nuSnkusoUNofBlaOjjY2uKxqlarRiL+whczL1H/HF8BIuoClCzwBnEAAAAASUVORK5CYII=")
        self.loop_indicator = transport_button('Loop OFF', self.toggle_transport_loop, 11)
        self.loop_indicator.configure(image=self.loop_icon, compound='left', width=132)
        display = tk.Frame(transport_panel, bg='#191e2c', padx=8)
        display.pack(side=tk.LEFT, padx=(7, 0), fill=tk.Y)
        self.timecode = tk.Label(display, text='00:00.000', width=12,
                                 font=('TkFixedFont', 20), bg='#191e2c', fg='#b4d2e8', pady=4)
        self.timecode.pack()
        tk.Label(display, textvariable=self.total_time_var, font=(self.ui_font, 11), bg='#191e2c', fg='#b4d2e8').pack()
        self.loop_enabled.trace_add('write', self._update_loop_indicator)
        self._update_loop_indicator()
        self.fig = Figure(figsize=(7, 6), dpi=100)
        self.ax = self.fig.add_subplot(111)
        timeline_frame = tk.Frame(plot_frame, bg='#20252c', highlightbackground='#9aa2ad',
                                  highlightthickness=2, padx=3, pady=3)
        timeline_frame.pack(fill=tk.X, pady=(2, 4))
        self.timeline = Timeline(timeline_frame, self)
        self.timeline.pack(fill=tk.X)
        self.timeline.bind('<ButtonPress-1>', self._seek_begin)
        self.timeline.bind('<B1-Motion>', self._seek_drag)
        self.timeline.bind('<ButtonRelease-1>', self._seek_end)
        self.canvas = FigureCanvasTkAgg(self.fig, master=plot_frame)
        self.canvas.get_tk_widget().pack(expand=True, fill=tk.BOTH)
        self._plot_background = None
        self.canvas.mpl_connect("draw_event", self._cache_plot_background)
        self.canvas.mpl_connect('scroll_event', self.on_scroll)
        self.canvas.mpl_connect('button_press_event', self.on_drag_start)
        self.canvas.mpl_connect('button_release_event', self.on_drag_end)
        self.canvas.mpl_connect('motion_notify_event', self.on_drag_move)
        self.canvas.mpl_connect('motion_notify_event', self.on_hover)
        self.canvas.mpl_connect('axes_leave_event', self.clear_hover)

    def _initialize_bindings(self):
        self.settings_widgets = {**self.filters, **self.mapping_controls,
            'color_filter': self.color_filter, 'bv_min': self.bv_min, 'bv_max': self.bv_max,
            'x_axis': self.x_axis, 'y_axis': self.y_axis, 'ra_direction': self.ra_direction, 'color_mode': self.color_mode,
            'background': self.background_mode, 'size_mode': self.size_mode,
            'duration': self.duration_entry, 'timbre': self.timbre}
        self.default_settings = self.settings_snapshot()
        self._applied_settings = self.pending_snapshot()
        self._install_auto_settings()
        self.empty_plot()
        self.update_mode()
        self._install_transport_shortcut()
        self.root.after(25, self._update_timecode)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        file_menu = tk.Menu(self.file_button, tearoff=False)
        file_menu.add_command(label='Load Astronomical Catalog…', command=self.open_catalog)
        file_menu.add_separator()
        for label, action in [('New Project', self.new_project), ('Open Project…', self.open_project),
                              ('Save Project', self.save_current_project),
                              ('Save Project As…', lambda: self.save_current_project(True))]:
            file_menu.add_command(label=label, command=action)
        self.file_button.configure(menu=file_menu)
        self.interface_feedback = InterfaceFeedback(self)

    def pending_snapshot(self):
        return (tuple((k, w.get()) for k, w in self.settings_widgets.items() if k != 'timbre'),
                tuple((k, w.get()) for k, w in self.fields.items()), self.uniform_color)

    def _install_auto_settings(self):
        for widget in (*self.settings_widgets.values(), *self.fields.values()):
            if isinstance(widget, MenuChoice):
                widget.bind('<<ComboboxSelected>>', self.commit_settings)
            elif isinstance(widget, ttk.Entry):
                widget.bind('<Return>', self.commit_settings)
                widget.bind('<FocusOut>', self.commit_settings)

    def commit_settings(self, event=None):
        if self.pending_snapshot() == self._applied_settings:
            return
        previous = self._applied_settings
        try:
            import math
            values = {k: float(w.get().replace(',', '.')) for k, w in self.filters.items()}
            if not all(math.isfinite(v) for v in values.values()):
                raise ValueError('Enter finite numbers.')
            filter_catalog([], **values)
            self._duration()
            if self.color_filter.get() == 'Custom range':
                low, high = (float(w.get().replace(',', '.')) for w in (self.bv_min, self.bv_max))
                if not math.isfinite(low) or not math.isfinite(high) or low > high:
                    raise ValueError('Invalid B−V range.')
        except ValueError as exc:
            for key, value in previous[0]:
                widget = self.settings_widgets[key]
                if isinstance(widget, ttk.Entry):
                    widget.delete(0, tk.END)
                    widget.insert(0, value)
                else:
                    widget.set(value)
            self.status.config(text=f'Invalid setting: {exc} Previous values restored.')
            return
        self.draw()

    def project_state(self):
        values, color, zoom, center, scale = self.settings_snapshot()
        return dict(columns=self.catalog_columns, rows=self.rows, catalog_name=self.filename.cget('text'),
                    fields={k: w.get() for k, w in self.fields.items()}, settings=values,
                    color=color, zoom=zoom, center=list(center), scale=scale, mode=self.mode.get(),
                    focus=self.focus_row, loop_region=list(self.loop_region), loop_enabled=self.loop_enabled.get())

    def confirm_discard(self):
        if not self.rows or self.project_state() == self.saved_state:
            return True
        answer = messagebox.askyesnocancel('Unsaved project', 'Save changes before continuing?')
        return answer is not None and (not answer or self.save_current_project())

    def project_title(self):
        name = Path(self.project_path).stem if self.project_path else 'Untitled'
        self.root.title(f'Stellar Sonification Lab 1.8.46 — {name}')

    def save_current_project(self, save_as=False):
        if not self.rows:
            messagebox.showinfo('Project', 'Import a catalog first.')
            return False
        path = self.project_path
        if save_as or not path:
            path = filedialog.asksaveasfilename(title='Save Project', defaultextension='.sslproj',
                                                filetypes=[('Stellar Lab projects', '*.sslproj')])
        if not path:
            return False
        try:
            state = self.project_state()
            validate_project(state)
            save_project(path, state)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            messagebox.showerror('Project error', str(exc))
            return False
        self.project_path = path
        self.saved_state = state
        self.project_title()
        return True

    def open_project(self):
        path = filedialog.askopenfilename(parent=self.root, title='Open Project', filetypes=[('Stellar Lab projects', '*.sslproj')])
        if not path:
            return
        try:
            data = load_project(path)
            validate_project(data)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            messagebox.showerror('Project error', str(exc))
            return
        if not self.confirm_discard():
            return
        self.stop(clear_cache=True)
        self.rows, self.catalog_columns = data['rows'], data['columns']
        self.filename.config(text=data['catalog_name'])
        for key, box in self.fields.items():
            box['values'] = ['(none)'] + self.catalog_columns if key == 'bv' else self.catalog_columns
            box.set(data['fields'][key])
        self.focus_row = data['focus']
        self.mode.set(data['mode'])
        self.update_mode()
        self.restore_settings((data['settings'], data['color'], data['zoom'], tuple(data['center']), data['scale']))
        self.loop_region = tuple(data.get('loop_region', (0.,1.)))
        self.loop_enabled.set(data.get('loop_enabled', False))
        self.timeline.set(0)
        self.project_path = path
        self.saved_state = self.project_state()
        self.project_title()

    def new_project(self):
        if self._exporting:
            messagebox.showinfo("Audio export", "Wait for the audio export to finish before starting a new project.")
            return
        if not self.confirm_discard():
            return
        self.stop(clear_cache=True)
        self.loop_region = (0.,1.)
        self.loop_enabled.set(False)
        self.timeline.set(0)
        self.rows, self.selected, self.catalog_columns = [], [], []
        self.plot_stars = []
        self.focus_row = None
        self.project_path = self.saved_state = None
        for box in self.fields.values():
            box['values'] = ()
            box.set('')
        self.filename.config(text='No catalog loaded')
        self._show_star_details(None, 'Click on a star to select it.')
        self.status.config(text='Load an astronomical catalog to begin.')
        self.mode.set('Basic')
        self.update_mode()
        for section in self.advanced_panel.winfo_children():
            for child in section.winfo_children():
                if isinstance(child, ttk.Frame) and child.winfo_manager():
                    child.pack_forget()
                    for button in section.winfo_children():
                        if isinstance(button, ttk.Button):
                            button.config(text='+ ' + button.cget('text')[2:])
        self.view_mode.set('2D Stellar Map')
        self.sphere = False
        self.sphere_angles = (35., 20.)
        self.sphere_drag = self._drag_anchor = self._click_origin = None
        self._seeking = self._seek_resume = False
        self.reset_settings()
        self.timeline.set(0)
        self.sidebar_canvas.yview_moveto(0)
        self.project_title()

    def settings_snapshot(self):
        return ({key: widget.get() for key, widget in self.settings_widgets.items()},
                self.uniform_color, self.zoom_level, self.view_center, self.star_scale)

    def restore_settings(self, settings):
        values, self.uniform_color, self.zoom_level, self.view_center, self.star_scale = settings
        for key, value in values.items():
            widget = self.settings_widgets[key]
            if isinstance(widget, (MenuChoice, tk.StringVar)):
                widget.set(TIMBRES[0] if key == 'timbre' else value)
            else:
                widget.delete(0, tk.END)
                widget.insert(0, value)
        self._plot_axes = (self.x_axis.get(), self.y_axis.get())
        self.star_size_slider.set(self.star_scale)
        self.zoom_label.config(text=f'{round(self.zoom_level * 100)}%')
        if self.rows:
            self.draw()
        else:
            self.draw()

    def reset_settings(self):
        self.restore_settings(self.default_settings)

    @staticmethod
    def _section(parent, title):
        section = ttk.Frame(parent)
        section.pack(fill=tk.X, pady=(1, 0))
        body = ttk.Frame(section, padding=(4, 0))

        def toggle():
            if body.winfo_manager():
                body.pack_forget()
                button.config(text='+ ' + title)
            else:
                body.pack(fill=tk.X)
                button.config(text='− ' + title)

        button = ttk.Button(section, text='+ ' + title, command=toggle)
        button.pack(fill=tk.X)
        return body

    @staticmethod
    def _entry(parent, title, default, padding=7):
        ttk.Label(parent, text=title).pack(anchor='w', pady=(padding, 0))
        entry = ttk.Entry(parent, font=tkfont.nametofont("TkTextFont"))
        entry.insert(0, default)
        entry.pack(fill=tk.X)
        return entry

    @staticmethod
    def _combo(parent, title, options, padding=7):
        ttk.Label(parent, text=title).pack(anchor='w', pady=(padding, 0))
        combo = MenuChoice(parent, values=options, width=27)
        combo.current(0)
        combo.pack(fill=tk.X)
        return combo

    def update_mode(self):
        if self.mode.get() == 'Advanced':
            if not self.advanced_panel.winfo_manager():
                self.advanced_panel.pack(fill=tk.X, pady=(12, 0), before=self.sonification_heading)
                self.advanced_separator.pack(fill=tk.X, pady=10, before=self.sonification_heading)
            self.star_size_panel.pack(fill=tk.X, pady=(8, 0), before=self.sonification_heading)
            self.reset_defaults_button.pack(fill=tk.X, before=self.sonification_heading)
        else:
            self.advanced_panel.pack_forget()
            self.advanced_separator.pack_forget()
            self.star_size_panel.pack_forget()
            self.reset_defaults_button.pack_forget()

    def _update_timecode(self):
        if self.play_started is not None and self.play_duration:
            position = min(self.play_duration, max(0., time.monotonic()-self.play_started))
            text = format_timecode(position)
            if self.timecode.cget('text') != text:
                self.timecode.config(text=text)
        self.root.after(25, self._update_timecode)

    def switch_view(self):
        self.sphere = self.view_mode.get() == '3D Celestial Sphere'
        self.zoom_level = 1.
        self.view_center = (0., 0.) if self.sphere else (180., 0.)
        self.zoom_label.config(text='100%')
        self.redraw_view()

    def redraw_view(self):
        self.plot_stars = list(self.selected) if self.sphere else [star for star in self.selected if None not in self.plot_point(star)]
        self.empty_plot()
        self.draw_stars()
        if self.play_duration:
            self._update_play_line(self.play_position / self.play_duration)
            if self.play_started is not None:
                self._show_position(self.play_position, seeking=True)

    def plot_point(self, star):
        if self.sphere:
            return project(star['ra'], star['dec'], *self.sphere_angles)[:2]
        return tuple(axis_value(star, axis, self._bv_column()) for axis in self._plot_axes)

    def _bounds(self):
        return [axis_bounds(self.plot_stars, axis, self._bv_column()) for axis in self._plot_axes]

    def _apply_view_limits(self):
        if self.sphere:
            limit = 1.12 / self.zoom_level
            self.ax.set_xlim(-limit, limit)
            self.ax.set_ylim(-limit, limit)
            return
        centers = []
        for i, (axis, (low, high)) in enumerate(zip(self._plot_axes, self._bounds())):
            half = (high - low) / (2 * self.zoom_level)
            center = max(low + half, min(high - half, self.view_center[i]))
            centers.append(center)
            limits = (center - half, center + half)
            if (axis == 'Right Ascension (RA)' and self.ra_direction.get().startswith('Descending')) or (i == 1 and axis == 'Visual Magnitude (Vmag)'):
                limits = limits[::-1]
            (self.ax.set_xlim if i == 0 else self.ax.set_ylim)(*limits)
        self.view_center = tuple(centers)

    def change_zoom(self, factor, center=None):
        old = self.zoom_level
        self.zoom_level = max(1.0, min(8.0, old * factor))
        focus = next((star for star in self.plot_stars
                      if star['_catalog_row'] == self.focus_row), None)
        if focus is not None:
            self.view_center = self.plot_point(focus)
        elif center is not None and self.zoom_level != old:
            cx, cy = self.view_center
            self.view_center = (cx + (center[0] - cx) * (1 - old / self.zoom_level),
                                cy + (center[1] - cy) * (1 - old / self.zoom_level))
        self._apply_view_limits()
        self.zoom_label.config(text='{}%'.format(round(self.zoom_level * 100)))
        self.canvas.draw_idle()

    def reset_view(self):
        self.zoom_level = 1.0
        self.zoom_label.config(text='100%')
        if self.sphere:
            self.sphere_angles = (35., 20.)
            self.view_center = (0., 0.)
            self.redraw_view()
            return
        self.view_center = tuple((lo + hi) / 2 for lo, hi in self._bounds())
        self._apply_view_limits()
        self.zoom_label.config(text='100%')
        self.canvas.draw_idle()

    def change_star_size(self, value):
        self.star_scale = float(value)
        if self.scatter is not None and self.plot_stars:
            sizes = [marker_size(star['mag']) if self.size_mode.get().startswith('Proportional') else 35.0 for star in self.plot_stars]
            self.scatter.set_sizes([size * self.star_scale ** 2 for size in sizes])
            self.canvas.draw_idle()

    def on_scroll(self, event):
        if event.inaxes is self.ax:
            self.change_zoom(1.25 if event.button == 'up' else 0.8, (event.xdata, event.ydata))

    def on_drag_start(self, event):
        if event.inaxes is self.ax and event.button == 1:
            if self.sphere:
                self.sphere_drag = (event.x, event.y, self.sphere_angles)
            self._click_origin = (event.x, event.y)
            if self.zoom_level > 1:
                self._drag_anchor = (event.xdata, event.ydata, self.view_center)

    def on_drag_end(self, event):
        was_rotating = self.sphere_drag is not None and self._click_origin is None
        self.sphere_drag = None
        if was_rotating and self.sphere:
            self.redraw_view()
        origin = self._click_origin
        self._click_origin = None
        self._drag_anchor = None
        if (origin is None or event.button != 1 or event.inaxes is not self.ax
                or (event.x - origin[0])**2 + (event.y - origin[1])**2 > 25):
            return
        index = self.nearest_star(event)
        if index is not None:
            self.mark_focus(index)
            self._seek_to_star(self.plot_stars[index])
        else:
            self.focus_row = None
            if self.focus_marker is not None:
                self.focus_marker.remove()
                self.focus_marker = None
            self.clear_hover()
            if self.play_started is None:
                self._show_star_details(None, 'Click on a star to select it.')
            self.canvas.draw_idle()

    def on_drag_move(self, event):
        if self.sphere and self.sphere_drag:
            x, y, (a, e) = self.sphere_drag
            if (event.x-x)**2+(event.y-y)**2 > 25:
                self._click_origin = None
                self.sphere_angles = (a-(event.x-x)*.4, max(-90., min(90., e+(event.y-y)*.4)))
                now = time.monotonic()
                if now >= self._sphere_drag_render_at:
                    self._sphere_drag_render_at = now + .08
                    self.redraw_view()
            return
        if self._drag_anchor and event.inaxes is self.ax and event.xdata is not None:
            if self._click_origin is not None:
                x0, y0 = self._click_origin
                if (event.x - x0)**2 + (event.y - y0)**2 <= 25:
                    return
                self._click_origin = None
            x, y, center = self._drag_anchor
            self.view_center = (center[0] + x - event.xdata, center[1] + y - event.ydata)
            self._apply_view_limits()
            self.canvas.draw_idle()

    def _sphere_grid_line(self, points, color, width):
        front, rear = split_depth(points)
        for segment, style, alpha, order in ((rear, "--", .65, 1), (front, "-", 1., 4)):
            if segment:
                self.ax.plot(*zip(*segment), color=color, lw=width, linestyle=style, alpha=alpha, zorder=order)

    def _sphere_render_geometry(self):
        """Keep only the most recent orientation; rotation cannot grow the cache."""
        angles = tuple(self.sphere_angles)
        cached = self._sphere_geometry
        if cached is None or cached[0] != angles:
            if not hasattr(self, '_earth_texture'):
                self._earth_texture = imread(Path(__file__).parent / 'stellar_lab' / 'earth.jpg')
            disk = earth_disk(self._earth_texture, *angles)
            equator = [project(ra, 0, *angles) for ra in range(361)]
            parallels = [[project(ra, dec, *angles) for ra in range(0,361,5)]
                         for dec in (-60,-30,0,30,60)]
            meridians = [[project(ra, dec, *angles) for dec in range(-90,91,5)]
                         for ra in range(0,360,45)]
            cached = self._sphere_geometry = (angles, disk, equator, parallels, meridians)
        return cached[1:]

    def _update_temporal_summary(self):
        duration = self.timeline_duration()
        count = len(self.selected)
        mean = f'{duration/count:.3f} s' if count else '—'
        self.temporal_summary.config(text=f'Selected stars: {count}\nMean event density: {count/duration:.3f} events/s\nMean time per event: {mean}')
        self.total_time_var.set('Total ' + format_timecode(duration))

    def empty_plot(self):
        if hasattr(self, 'temporal_summary'):
            self._update_temporal_summary()
        self._plot_background = None
        self.ax.clear()
        self.focus_marker = None
        self.scatter = None
        self.hover_index = None
        self.hover_marker = None
        self.hover_tooltip = None
        self.play_line = None
        self.play_line_rear = None
        self.play_glow = None
        # Fixed axes geometry: catalog contents and projected labels must not resize the map.
        self.ax.set_position((.035, .035, .93, .93) if self.sphere else (.13, .12, .83, .84))
        self.ax.set_aspect('equal' if self.sphere else 'auto', adjustable='box', anchor='C')
        self.ax.set_axis_on()
        if self.sphere:
            self.ax.set_axis_off()
            self.ax.set_facecolor('#101522')
            self.fig.patch.set_facecolor('#101522')
            self._apply_view_limits()
            self.ax.add_patch(Circle((0,0), 1, fill=False, edgecolor='#60758d', linewidth=1))
            disk, equator, parallels, meridians = self._sphere_render_geometry()
            self.ax.imshow(disk,
                           extent=(-.25,.25,-.25,.25), zorder=2)
            self.ax.add_patch(Circle((0,0), .25, fill=False, edgecolor='#82b5df', linewidth=.7, zorder=3))
            self.ax.plot([.25*p[0] if p[2]>=0 else float('nan') for p in equator],
                         [.25*p[1] if p[2]>=0 else float('nan') for p in equator], color='#9ad5ee', lw=.7, zorder=3)
            for dec, points in zip((-60,-30,0,30,60), parallels):
                self._sphere_grid_line(points, '#82b5df' if dec == 0 else '#46566d', .9 if dec == 0 else .5)
            for points in meridians:
                self._sphere_grid_line(points, '#46566d', .5)
            for ra in range(0,360,90):
                x,y,_ = project(ra,0,*self.sphere_angles)
                self.ax.text(x,y,f'{ra//15}h',color='#c5d8ea',fontsize=8,ha='center')
            for dec,label in ((90,'NCP'),(-90,'SCP')):
                x,y,_ = project(0,dec,*self.sphere_angles)
                self.ax.text(x,y,label,color='#c5d8ea',fontsize=8,ha='center')
            for label, (x, y, depth) in earth_cardinal_points(*self.sphere_angles):
                self.ax.text(.30*x, .30*y, label, color='#ffffff' if depth >= 0 else '#91a5ba',
                             fontsize=9, fontweight='bold', ha='center', va='center', zorder=6,
                             bbox=dict(facecolor='#101522', edgecolor='none', pad=.5, alpha=.8))
            self.ax.text(0,-.36,'Earth (fixed J2000 orientation)', color='#aab9ca', ha='center', va='top', fontsize=8)
            self._update_sphere_meridian(self.play_position / self.play_duration if self.play_duration > 0 else 0.)
            self.canvas.draw_idle()
            return
        self.ax.set_xlabel(AXES[self._plot_axes[0]][1], fontsize=12)
        self.ax.set_ylabel(AXES[self._plot_axes[1]][1], fontsize=12)
        self._apply_view_limits()
        background = {'Midnight blue': '#08182f', 'White': '#ffffff', 'Black': '#101522'}[self.background_mode.get()]
        dark = self.background_mode.get() != 'White'
        self.ax.set_facecolor(background)
        self.fig.patch.set_facecolor(background)
        fg = '#f4f5f8' if dark else '#222222'
        self.ax.tick_params(colors=fg, labelsize=11)
        self.ax.xaxis.label.set_fontfamily('DejaVu Sans Mono')
        self.ax.yaxis.label.set_fontfamily('DejaVu Sans Mono')
        for tick in self.ax.get_xticklabels() + self.ax.get_yticklabels():
            tick.set_fontfamily('DejaVu Sans Mono')
        self.ax.title.set_color(fg)
        self.ax.xaxis.label.set_color(fg)
        self.ax.yaxis.label.set_color(fg)
        for spine in self.ax.spines.values(): spine.set_color(fg)
        self.ax.grid(color=fg, alpha=.2)
        self.canvas.draw_idle()

    def open_catalog(self):
        path = filedialog.askopenfilename(parent=self.root, title='Open star catalog',
                                           filetypes=[('Astronomical catalogs', ('*.csv', '*.tsv', '*.fits', '*.fit', '*.fts', '*.vot', '*.votable', '*.xml', '*.ecsv', '*.txt', '*.dat'))])
        if not path:
            return
        try:
            cols, rows = load_catalog(path)
        except (OSError, UnicodeError, ValueError) as exc:
            messagebox.showerror('Catalog error', str(exc))
            return
        if not self.confirm_discard():
            return
        self.stop(clear_cache=True)
        self.project_path = self.saved_state = None
        self.catalog_columns = cols
        self.project_title()
        self.rows = rows
        self.selected = []
        self.plot_stars = []
        self.focus_row = None
        self.zoom_level = 1.0
        self.view_center = (180.0, 0.0)
        self.zoom_label.config(text='100%')
        self.filename.config(text=Path(path).name)
        matches = identify_columns(cols)
        for key, box in self.fields.items():
            box['values'] = (['(none)'] + cols) if key == 'bv' else cols
            match = matches[key]
            if key == 'bv':
                box.set(match or '(none)')
            else:
                box.set(match or '')
        if not all(matches[key] for key in ('ra', 'dec', 'mag')):
            self.mode.set('Advanced')
            self.update_mode()
            messagebox.showwarning('Catalog columns', 'Select RA, Dec and Johnson V magnitude columns in Advanced mode. Gaia G is not V magnitude.')
        try:
            self.draw()
        except Exception as exc:
            messagebox.showerror('Catalog display error', str(exc))

    def draw(self):
        if not self.rows:
            self._applied_settings = self.pending_snapshot()
            self._plot_axes = (self.x_axis.get(), self.y_axis.get())
            self.empty_plot()
            self.timeline.set(self.timeline.value)
            return
        if not all(self.fields[key].get() for key in ('ra', 'dec', 'mag')):
            self.stop(clear_cache=True)
            self.selected = []
            self.plot_stars = []
            self.empty_plot()
            self.status.config(text='Select RA, Dec and V magnitude columns.')
            self._applied_settings = self.pending_snapshot()
            return
        try:
            validate_photometry(self.fields['mag'].get(), self._bv_column())
            stars = prepare_catalog(self.rows, self.fields['ra'].get(),
                                    self.fields['dec'].get(), self.fields['mag'].get())
            values = {key: float(entry.get().replace(',', '.')) for key, entry in self.filters.items()}
            candidates = filter_catalog(stars, **values)
            category = self.color_filter.get()
            bv_col = self._bv_column()
            low = high = None
            if category == 'Custom range':
                low = float(self.bv_min.get().replace(',', '.'))
                high = float(self.bv_max.get().replace(',', '.'))
            selected = filter_by_color(candidates, bv_col, category, low, high)
            duration = self._duration()
        except (ValueError, KeyError) as exc:
            self.stop(clear_cache=True)
            self.selected = []
            self.plot_stars = []
            self.empty_plot()
            self.status.config(text=str(exc))
            messagebox.showerror('Invalid filters', str(exc))
            return
        active = self.rendering or (self.player is not None and self.player.poll() is None)
        position = self.play_position
        if self.play_started is not None:
            position = max(0.0, time.monotonic() - self.play_started)
        changed = (selected != self.selected or (self.audio_cache or self.rendering) and
                   (duration != self.play_duration or bv_col != self._cached_bv or
                    self._mapping() != self._cached_mapping))
        if changed:
            self.stop(clear_cache=True, preserve_position=min(position, duration), duration=duration)
        self.selected = selected
        self._applied_settings = self.pending_snapshot()
        axes = (self.x_axis.get(), self.y_axis.get())
        axes_changed = axes != self._plot_axes
        self._plot_axes = axes
        self.plot_stars = list(selected) if self.sphere else [star for star in selected if None not in self.plot_point(star)]
        if axes_changed:
            self.zoom_level = 1.0
            self.zoom_label.config(text='100%')
        self.empty_plot()
        self.draw_stars()
        if self.play_duration > 0:
            self._update_play_line(self.play_position / self.play_duration)
        self.status.config(text=f'{len(stars)} valid; {len(self.selected)} selected; {len(self.plot_stars)} plotted.')
        self.canvas.draw_idle()
        if not stars:
            messagebox.showwarning('Catalog', 'No valid stars. Check the selected RA, Dec and magnitude columns and their units.')
        elif not selected:
            messagebox.showinfo('Catalog', 'No stars match the current filters. Adjust the astronomical filters in Advanced mode.')
        elif not self.plot_stars:
            messagebox.showinfo('Catalog', 'No selected stars have valid values for both plot axes.')
        if changed and active and selected:
            self.play_position = min(position, duration)
            if self.play_position < duration:
                self.play()

    def draw_stars(self):
        self._show_star_details(None, 'Click on a star to select it.')
        if self.plot_stars:
            bv_col = self._bv_column()
            colors = display_colors(self.plot_stars, bv_col, self.color_mode.get(), self.uniform_color)
            sizes = [marker_size(star['mag']) if self.size_mode.get().startswith('Proportional') else 35.0 for star in self.plot_stars]
            x, y = zip(*(self.plot_point(s) for s in self.plot_stars))
            self.scatter = self.ax.scatter(x, y,
                                           s=[size * self.star_scale ** 2 for size in sizes], c=colors, alpha=.95,
                                           edgecolors='#e0e0e0' if self.sphere or self.background_mode.get() != 'White' else '#3c4652', linewidths=.35,
                                           picker=True, pickradius=7, zorder=3)
        index = next((i for i, star in enumerate(self.plot_stars)
                      if star['_catalog_row'] == self.focus_row), None)
        if index is None:
            self.focus_row = None
        else:
            self.mark_focus(index)

    def nearest_star(self, event):
        if self.scatter is None or event.inaxes is not self.ax:
            return None
        points = self.ax.transData.transform(self.scatter.get_offsets())
        distances = (points[:, 0] - event.x)**2 + (points[:, 1] - event.y)**2
        index = int(distances.argmin())
        radius = max(10, self.fig.dpi / 72 * self.scatter.get_sizes()[index]**0.5 / 2 + 5)
        return index if distances[index] <= radius**2 else None

    def clear_hover(self, event=None):
        if self.hover_marker is not None:
            self.hover_marker.remove()
            self.hover_marker = None
            self.hover_index = None
            if self.hover_tooltip is not None:
                self.hover_tooltip.remove()
                self.hover_tooltip = None
            self.canvas.draw_idle()

    def on_hover(self, event):
        index = None if self._drag_anchor or self.sphere_drag else self.nearest_star(event)
        if index == self.hover_index:
            return
        self.clear_hover()
        if index is None:
            return
        star = self.plot_stars[index]
        color = '#174b87' if self.background_mode.get() == 'White' else '#ffd166'
        size = max(12, self.scatter.get_sizes()[index]**0.5 + 8)
        self.hover_marker, = self.ax.plot(*self.plot_point(star), linestyle='none',
            marker=MarkerPath(
                [(-.3,.5),(-.5,.5),(-.5,-.5),(-.3,-.5),(.3,.5),(.5,.5),(.5,-.5),(.3,-.5)],
                [1,2,2,2,1,2,2,2]), markersize=size, markeredgecolor=color,
            markerfacecolor='none', markeredgewidth=1.5, zorder=9)
        self.hover_index = index
        # Keep the annotation inside the map by choosing the inward direction.
        right = event.x < self.ax.bbox.x0 + self.ax.bbox.width / 2
        above = event.y < self.ax.bbox.y0 + self.ax.bbox.height / 2
        self.hover_tooltip = self.ax.annotate(
            self.star_details(star), self.plot_point(star),
            xytext=(14 if right else -14, 14 if above else -14),
            textcoords='offset points', ha='left' if right else 'right',
            va='bottom' if above else 'top', fontsize=10, color='#f4f5f8',
            bbox=dict(boxstyle='round,pad=0.5', fc='#14283e', ec='#627b96', alpha=.97),
            zorder=10)
        self.canvas.draw_idle()

    def mark_focus(self, index):
        star = self.plot_stars[index]
        self.focus_row = star['_catalog_row']
        if self.focus_marker is not None:
            self.focus_marker.remove()
        self.focus_marker, = self.ax.plot(*self.plot_point(star), linestyle='none',
            marker=MarkerPath(
                [(-.3,.5),(-.5,.5),(-.5,-.5),(-.3,-.5),(.3,.5),(.5,.5),(.5,-.5),(.3,-.5)],
                [1,2,2,2,1,2,2,2]), markersize=max(12, self.scatter.get_sizes()[index]**0.5 + 8),
            markeredgecolor='#d97706', markerfacecolor='none', markeredgewidth=1.5, zorder=8)
        if self.play_started is None:
            self._show_star_details(star)
        self.canvas.draw_idle()

    def _seek_to_star(self, star):
        """Navigate to the selected star using the current time mapping."""
        if self.pending_snapshot() != self._applied_settings:
            return
        try:
            duration = self._duration()
            events = events_for_stars(self.selected, duration, self._bv_column(), *self._mapping())
        except ValueError:
            return
        event = next((e for e in events if e[3]['_catalog_row'] == star['_catalog_row']), None)
        if event is None:
            return
        resume = self.play_started is not None or self.rendering
        self.pause()
        self.play_events = events
        self.play_duration = duration
        self.play_position = event[0]
        self._show_position(event[0], seeking=True)
        # Equal onsets can belong to several stars; show the clicked one.
        self._show_star_details(star, event=event)
        if self.loop_enabled.get():
            start, end = self.loop_seconds(duration)
            resume = resume and start <= event[0] < end
        if resume and event[0] < duration:
            self.play()

    def star_details(self, star):
        bv = bv_value(star, self._bv_column())
        bv_text = '{:.2f}'.format(bv) if bv is not None else 'not available'
        return '{}\nRA: {:.4f}°\nDec: {:.4f}°\nMagnitude: {:.2f}\nB−V: {}'.format(
            star_label(star), star['ra'], star['dec'], star['mag'], bv_text)

    def choose_color(self):
        choice = colorchooser.askcolor(color=self.uniform_color, title='Star color')
        if choice[1]:
            self.uniform_color = choice[1]
            self.color_mode.set('Uniform color')
            self.commit_settings()

    def _mapping(self):
        return tuple(self.mapping_controls[k].get() for k in ('pitch', 'velocity', 'time'))

    def mapping_changed(self, event=None):
        self.stop(clear_cache=True)
        self.status.config(text='Mapping updated: press Play or export MIDI.')

    def _duration(self, maximum=600):
        duration = float(self.duration_entry.get().replace(',', '.'))
        if not 1 <= duration <= maximum:
            raise ValueError(f'Duration must be between 1 and {maximum} seconds.')
        return duration

    def _bv_column(self):
        return None if self.fields['bv'].get() == '(none)' else self.fields['bv'].get()

    def _clear_audio(self):
        process = self.player
        self.player = None
        stop_player(process)

    def _cancel_tick(self):
        if self.tick_job is not None:
            try:
                self.root.after_cancel(self.tick_job)
            except (tk.TclError, ValueError):
                pass
            self.tick_job = None

    def _start_audio(self, offset):
        self._cancel_tick()
        self._clear_audio()
        if self.loop_enabled.get():
            start,end = self.loop_seconds(self.play_duration)
            if not start <= offset < end: offset = start
        if not self.selected:
            self.player = None
        elif offset > 0.01:
            if self.offset_audio_path:
                try: os.unlink(self.offset_audio_path)
                except OSError: pass
            self.offset_audio_path = None
            self.offset_audio_path = trimmed_wav(self.audio_path, offset)
        play_path = self.offset_audio_path if offset > 0.01 else self.audio_path
        if self.selected:
            self.player = start_player(play_path)
        self.transport.config(text="Ⅱ  Pause")
        self.play_position = offset
        self.play_started = time.monotonic() - offset
        self.next_highlight = 0
        while self.next_highlight < len(self.play_events) and self.play_events[self.next_highlight][0] < offset:
            self.next_highlight += 1
        self._tick()

    def _finish_render(self, generation, paths, duration, bv_column, mapping, events, error):
        if generation != self.render_generation or error:
            for path in paths.values():
                Path(path).unlink(missing_ok=True)
            if generation == self.render_generation:
                self.rendering = False
                self.transport.config(text="▶  Play")
                messagebox.showerror('Playback error', str(error))
            return
        self.rendering = False
        self.audio_cache.update(paths)
        self.play_events = events
        self.play_duration = duration
        self._cached_bv = bv_column
        self._cached_mapping = mapping
        self.audio_path = self.audio_cache[self.timbre.get()]
        try:
            self._start_audio(self.play_position)
        except (OSError, ValueError) as exc:
            self.pause()
            messagebox.showerror('Playback error', str(exc))

    def _install_transport_shortcut(self):
        # Run before native button/checkbutton bindings, but leave text editing alone.
        tag = 'StellarTransport'
        self.root.bind_class(tag, '<space>', self._space_playback)
        def visit(widget):
            if widget.winfo_class() not in ('Entry', 'TEntry', 'Text', 'TCombobox', 'Spinbox', 'TSpinbox', 'Menu', 'Listbox'):
                widget.bindtags((tag,) + widget.bindtags())
            for child in widget.winfo_children():
                visit(child)
        visit(self.root)

    def _space_playback(self, event=None):
        self.toggle_playback()
        return 'break'

    def _repeat_loop(self):
        self.tick_job = None
        if self.play_started is None or not self.loop_enabled.get():
            return
        try:
            self._start_audio(self.loop_seconds(self.play_duration)[0])
        except (OSError, ValueError) as exc:
            self.pause()
            messagebox.showerror('Playback error', str(exc))

    def toggle_playback(self):
        if self.rendering or self.play_started is not None:
            self.pause()
        else:
            self.play()

    def skip_seconds(self, delta):
        """Seek relative to the live clock, preserving paused/playing state."""
        if self.selected and self.pending_snapshot() != self._applied_settings:
            messagebox.showinfo('Pending changes', 'Confirm the edited parameter with Return before seeking.')
            return
        try:
            duration = self._duration()
            events = events_for_stars(self.selected, duration, self._bv_column(), *self._mapping()) if self.selected else []
        except ValueError:
            return
        resume = self.play_started is not None or self.rendering
        self.pause()
        lo, hi = self.loop_seconds(duration) if self.loop_enabled.get() else (0., duration)
        self.play_position = max(lo, min(hi, self.play_position + delta))
        self.play_duration = duration
        self.play_events = events
        self._show_position(self.play_position, seeking=True)
        if resume and self.play_position < hi:
            self.play()

    def restart(self):
        active = self.rendering or self.play_started is not None
        if self.rendering:
            self.play_position = 0.0
            self.timeline.set(0)
            return
        self.stop()
        if active:
            self.play()

    def play(self):
        if self.selected and self.pending_snapshot() != self._applied_settings:
            messagebox.showinfo('Pending changes', 'Confirm the edited parameter with Return before continuing.')
            return
        if self.rendering or self.play_started is not None:
            return
        try:
            duration = self._duration()
            if self.play_position >= duration:
                self.play_position = 0.0
            if not self.selected:
                self.play_duration = duration
                self.play_events = []
                self._start_audio(self.play_position)
                return
            timbre = self.timbre.get()
            if timbre in self.audio_cache and self.play_duration == duration and self._cached_bv == self._bv_column() and self._cached_mapping == self._mapping():
                self.audio_path = self.audio_cache[timbre]
                self._start_audio(self.play_position)
                return
            position = self.play_position
            valid_cache = (self.play_duration == duration and self._cached_bv == self._bv_column()
                           and self._cached_mapping == self._mapping())
            self.stop(clear_cache=not valid_cache, preserve_position=min(position, duration), duration=duration)
            self.rendering = True
            self.transport.config(text="Ⅱ  Pause")
            generation = self.render_generation
            stars = list(self.selected)
            bv_column = self._bv_column()
            mapping = self._mapping()
            self.play_duration = duration
            self._cached_bv = bv_column
            self._cached_mapping = mapping
            def worker():
                error = None
                events = None
                paths = {}
                try:
                    events = events_for_stars(stars, duration, bv_column, *mapping)
                    for sound in (timbre,):
                        fd, path = tempfile.mkstemp(prefix='stellar_lab_', suffix='.wav')
                        os.close(fd)
                        paths[sound] = path
                        with self._render_lock:
                            render_wav(path, events, duration, sound)
                except Exception as exc:
                    error = exc
                self.root.after(0, lambda: self._finish_render(generation, paths, duration, bv_column, mapping, events, error))
            threading.Thread(target=worker, daemon=True).start()
        except (ValueError, OSError, AttributeError) as exc:
            self.rendering = False
            self.transport.config(text="▶  Play")
            messagebox.showerror('Playback error', str(exc))

    def pause(self):
        if self.rendering:
            self.render_generation += 1
            self.rendering = False
        self.transport.config(text="▶  Play")
        self._cancel_tick()
        if self.play_started is not None:
            self.play_position = min(self.play_duration, time.monotonic() - self.play_started)
        self._clear_audio()
        self.play_started = None
        if self.play_duration > 0 and hasattr(self, 'timeline'):
            self.timeline.set(100 * self.play_position / self.play_duration)
            if self.sphere is True:
                self._update_sphere_meridian(self.play_position / self.play_duration)
                self._refresh_playback()

    def stop(self, clear_cache=False, *, preserve_position=0.0, duration=None):
        self._cancel_tick()
        self.render_generation += 1
        self.rendering = False
        self._clear_audio()
        self.play_started = None
        self.play_position = preserve_position
        if hasattr(self, "transport"):
            self.transport.config(text="▶  Play")
        if clear_cache:
            self.play_duration = 0.0
            self.play_events = []
            if hasattr(self, "music_details"):
                self._show_star_details(None, "Click on a star to select it.")
            self._cached_bv = None
            self._cached_mapping = None
            for path in self.audio_cache.values():
                Path(path).unlink(missing_ok=True)
            self.audio_cache.clear()
            self.audio_path = None
        if duration is not None:
            self.play_duration = duration
        if hasattr(self, 'timeline'):
            self.timeline.set(100 * self.play_position / self.play_duration if self.play_duration else 0)
        if self.offset_audio_path:
            try: os.unlink(self.offset_audio_path)
            except OSError: pass
            self.offset_audio_path = None
        self._clear_highlights()

    def timeline_duration(self):
        try:
            return self._duration()
        except (ValueError, AttributeError):
            return 60.

    def timeline_reversed(self):
        return (not getattr(self, 'sphere', False) and hasattr(self, '_plot_axes') and self._plot_axes[0] == 'Right Ascension (RA)'
                and self._mapping()[2] != TIME_OPTIONS[2]
                and ((self._mapping()[2] == TIME_OPTIONS[1]) != self.ax.xaxis_inverted()))

    def loop_seconds(self, duration):
        return tuple(f*duration for f in self.loop_region)

    def _update_loop_indicator(self, *_):
        self.loop_indicator.config(text='Loop ON' if self.loop_enabled.get() else 'Loop OFF',
                                   bg='#65baf0' if self.loop_enabled.get() else '#c3c6ca',
                                   fg='#20252c')

    def toggle_transport_loop(self):
        self.loop_enabled.set(not self.loop_enabled.get())
        self.loop_changed()

    def loop_changed(self):
        # Loop state is read by the transport clock; never restart audio here.
        self.timeline.set(self.timeline.value)
        self.canvas.draw_idle()

    def export_region(self, duration):
        if not self.loop_enabled.get():
            return False, None
        answer = messagebox.askyesnocancel('Export range', 'Export only the Loop Region?\nYes: Loop Region   No: Full sonification')
        return answer, self.loop_seconds(duration) if answer else None

    def _seek_begin(self, event):
        if event.y < 27:
            f = self.timeline.fraction_at(event.x)
            a,b = self.loop_region
            mode = self.timeline.loop_hit(event.x)
            self.loop_drag = (mode,f,a,b)
            self._loop_press_x = event.x
            self._loop_moved = False
            self.timeline.grab_set()
            return 'break'
        if self.selected and self.pending_snapshot() != self._applied_settings:
            messagebox.showinfo('Pending changes', 'Confirm the edited parameter with Return before seeking.')
            return 'break'
        try:
            duration = self._duration()
        except ValueError:
            return 'break'
        self._seek_resume = self.play_started is not None or self.rendering
        self.pause()
        self.timeline.grab_set()
        self._seeking = True
        if self.selected and not self.play_events:
            self.play_events = events_for_stars(self.selected, duration, self._bv_column(), *self._mapping())
        self.play_duration = duration
        return self._seek_drag(event)

    def _seek_drag(self, event):
        if self.loop_drag:
            if not self._loop_moved and abs(event.x - self._loop_press_x) < 4:
                return 'break'
            self._loop_moved = True
            mode, origin, a, b = self.loop_drag
            f = self.timeline.fraction_at(event.x)
            width = self.timeline.bounds()[1] - self.timeline.bounds()[0]
            # Aqua Option uses Mod2; X11 Alt commonly uses Mod1.
            aqua = self.root.tk.call('tk', 'windowingsystem') == 'aqua'
            snap = not (event.state & (0x10 if aqua else 0x08))
            raw = f
            f = snap_fraction(f, width, snap)
            self.timeline.update_cursor(event)
            if mode == 'left': a = min(f,b-.005)
            elif mode == 'right': b = max(f,a+.005)
            elif mode == 'move':
                a,b = move_region(a,b,raw-origin,width,snap)
            else:
                a,b = sorted((origin,f))
                if b-a < .005: return 'break'
            self.loop_region = (a,b)
            self.timeline.set(self.timeline.value)
            self.canvas.draw_idle()
            return 'break'
        if self._seeking:
            fraction = self.timeline.fraction_at(event.x)
            self.play_position = fraction * self.play_duration
            self.timeline.set(100 * fraction)
            self._show_position(self.play_position, seeking=True)
        return 'break'

    def _seek_end(self, event):
        if self.loop_drag:
            self._seek_drag(event)
            mode = self.loop_drag[0]
            self.loop_drag = None
            self.timeline.grab_release()
            if not self._loop_moved:
                if mode == 'move':
                    self.loop_enabled.set(not self.loop_enabled.get())
                    self.loop_changed()
            else:
                self.loop_changed()
            return 'break'
        if self._seeking:
            self._seek_drag(event)
            self._seeking = False
            self.timeline.grab_release()
            if self._seek_resume and self.play_position < self.play_duration:
                self.play()
        return 'break'

    def _cache_plot_background(self, event):
        self._plot_background = self.canvas.copy_from_bbox(self.fig.bbox)
        self.timeline.set(self.timeline.value)
        self._draw_playback_artists()

    def _draw_playback_artists(self):
        if self.sphere and self.loop_enabled.get() and self._mapping()[2] != TIME_OPTIONS[2]:
            from matplotlib.image import AxesImage
            a,b = self.loop_region
            if self._mapping()[2] == TIME_OPTIONS[1]: a,b = 1-b,1-a
            key = (tuple(self.sphere_angles), a, b)
            if getattr(self, '_loop_disk_key', None) != key:
                self._loop_disk_rgba = loop_disk(*self.sphere_angles, a, b)
                self._loop_disk_key = key
            overlay = AxesImage(self.ax, extent=(-1,1,-1,1), origin='upper', interpolation='bilinear')
            overlay.set_figure(self.fig)
            overlay.set_transform(self.ax.transData)
            overlay.set_data(self._loop_disk_rgba)
            overlay.set_clip_box(self.ax.bbox)
            self.ax.draw_artist(overlay)
        if not self.sphere and self._plot_axes[0] == 'Right Ascension (RA)' and self._mapping()[2] != TIME_OPTIONS[2]:
            from matplotlib.patches import Rectangle
            a,b = self.loop_region
            if self._mapping()[2] == TIME_OPTIONS[1]: a,b = 1-b,1-a
            patch = Rectangle((360*a,0),360*(b-a),1,transform=self.ax.get_xaxis_transform(),
                              facecolor=(0.396, 0.729, 0.941, .20 if self.loop_enabled.get() else .04),
                              edgecolor=(0.396, 0.729, 0.941, .85 if self.loop_enabled.get() else .25),
                              linewidth=1.0, clip_box=self.ax.bbox)
            patch.set_figure(self.fig)
            self.ax.draw_artist(patch)
        for artist in (self.play_line_rear, self.play_line, self.play_glow):
            if artist is not None and artist.get_visible():
                self.ax.draw_artist(artist)

    def _refresh_playback(self):
        if self._plot_background is None or self.fig.stale:
            self.canvas.draw_idle()
            return
        self.canvas.restore_region(self._plot_background)
        self._draw_playback_artists()
        self.canvas.blit(self.fig.bbox)

    def _clear_highlights(self):
        for artist in (self.play_line_rear, self.play_line, self.play_glow):
            if artist is not None:
                artist.set_visible(False)
        if hasattr(self, 'canvas'):
            if self.sphere or self.play_position > 0:
                self._update_play_line(self.play_position / self.play_duration if self.play_duration else 0.)
            self._refresh_playback()

    def _tick(self):
        self.tick_job = None
        if self.play_started is None:
            return
        position = max(0.0, time.monotonic() - self.play_started)
        previous = self.play_position
        self.play_position = min(position, self.play_duration)
        exit_code = self.player.poll() if self.player is not None else None
        if exit_code not in (None, 0):
            self.pause()
            messagebox.showerror("Playback error", f"Audio player exited with status {exit_code}.")
            return
        if self.loop_enabled.get() and (previous < self.loop_seconds(self.play_duration)[1] <= position or position >= self.play_duration or exit_code == 0):
            self.tick_job = self.root.after(1, self._repeat_loop)
            return
        self._show_position(position)
        if (self.player is None and position >= self.play_duration) or position >= self.play_duration + 2.5 or exit_code is not None:
            self.pause()
            return
        self.tick_job = self.root.after(25, self._tick)

    def _update_sphere_meridian(self, fraction):
        if self._mapping()[2] == TIME_OPTIONS[2]:
            for artist in (self.play_line, self.play_line_rear):
                if artist is not None:
                    artist.set_visible(False)
            return
        fraction = max(0., min(1., fraction))
        ra = 360 * (1 - fraction if self._mapping()[2] == TIME_OPTIONS[1] else fraction)
        points = [project(ra, d, *self.sphere_angles) for d in range(-90,91,3)]
        if self.play_line is None:
            self.play_line, = self.ax.plot([], [], color='#44bfff', lw=1.5, animated=True)
            self.play_line_rear, = self.ax.plot([], [], color='#44bfff', lw=1.2, linestyle='--', alpha=.65, animated=True)
        front, rear = split_depth(points)
        for artist, segment in ((self.play_line, front), (self.play_line_rear, rear)):
            artist.set_data(*(zip(*segment) if segment else ([], [])))
            artist.set_visible(bool(segment))

    def _update_play_line(self, fraction):
        ra = 360 * (1 - fraction if self._mapping()[2] == TIME_OPTIONS[1] else fraction)
        if not self.sphere and self._plot_axes[0] == 'Right Ascension (RA)' and self._mapping()[2] != TIME_OPTIONS[2]:
            if self.play_line is None:
                self.play_line = self.ax.axvline(ra, color='#44bfff', linestyle='--',
                                             linewidth=1.2, zorder=5, animated=True)
            self.play_line.set_xdata([ra, ra])
            self.play_line.set_visible(True)
        if self.sphere:
            self._update_sphere_meridian(fraction)
    def _show_position(self, position, seeking=False):
        fraction = self.play_position / self.play_duration
        self.timeline.set(100 * fraction)
        self._update_play_line(fraction)
        if self.play_glow is not None:
            self.play_glow.set_visible(False)
        current = None
        if seeking:
            self.next_highlight = bisect_right(self.play_events, position, key=lambda event: event[0])
            if self.next_highlight:
                current = self.play_events[self.next_highlight-1][3]
        while self.next_highlight < len(self.play_events) and self.play_events[self.next_highlight][0] <= position:
            current = self.play_events[self.next_highlight][3]
            self.next_highlight += 1
        if current is not None:
            point = self.plot_point(current)
            if None not in point and self.play_glow is None:
                self.play_glow = self.ax.scatter([point[0]], [point[1]], s=[230],
                    facecolors='none', edgecolors='#ffd166', linewidths=2.8, zorder=7, animated=True)
            if None not in point:
                self.play_glow.set_offsets([point])
                self.play_glow.set_visible(True)
        self._update_playback_details(position)
        self._refresh_playback()

    def _update_playback_details(self, position):
        """Show the most recent event, including between note onsets."""
        index = bisect_right(self.play_events, position, key=lambda event: event[0])
        event = self.play_events[index - 1] if index else None
        self._show_star_details(event[3] if event else None, "No star playing", event)

    def _show_star_details(self, star, empty_text="No star playing", event=None):
        """Keep the prominent name and the physical properties synchronized."""
        name, text = self.star_details(star).split("\n", 1) if star is not None else ("No star playing" if empty_text == "No star playing" else "No star selected", EMPTY_STAR_DETAILS)
        if self.details_name.cget("text") != name:
            self.details_name.config(text=name)
        if self.details.cget("text") != text:
            self.details.config(text=text)
        if star is not None and event is None:
            # Manual inspection uses the same mapping as audio and MIDI.
            event = events_for_stars([star], 1., self._bv_column(), *self._mapping())[0]
        music = musical_details(event[1], event[2]) if event is not None else EMPTY_MUSIC_DETAILS
        if self.music_details.cget('text') != music:
            self.music_details.config(text=music)

    def on_close(self):
        if self._exporting:
            messagebox.showinfo("Audio export", "Wait for the audio export to finish before closing.")
            return
        if not self.confirm_discard():
            return
        self._closed.set()
        self.stop(clear_cache=True)
        self.root.destroy()

    def export_audio(self):
        if self._exporting:
            return
        if self.rows and self.pending_snapshot() != self._applied_settings:
            messagebox.showinfo('Pending changes', 'Confirm the edited parameter with Return before continuing.')
            return
        if not self.selected:
            messagebox.showinfo('Audio', 'Load a catalog and apply filters before exporting.')
            return
        try:
            duration = self._duration()
        except ValueError as exc:
            messagebox.showerror('Invalid duration', str(exc))
            return
        answer, region = self.export_region(duration)
        if answer is None: return
        path = filedialog.asksaveasfilename(defaultextension='.wav', initialfile='stellar_sonification.wav',
                                            filetypes=[('WAV audio', '*.wav')])
        if not path:
            return
        stars, timbre, bv, mapping = list(self.selected), self.timbre.get(), self._bv_column(), self._mapping()
        cached = self.audio_cache.get(timbre) if (duration == self.play_duration and bv == self._cached_bv and mapping == self._cached_mapping) else None
        # Open the cached file on the GUI thread so cache invalidation cannot remove
        # it before the worker acquires its own file handle (POSIX/macOS).
        source = None
        if cached:
            try:
                source = open(cached, 'rb')
            except OSError:
                pass
        results = queue.Queue()
        self._exporting = True
        def worker():
            error = None
            temporary = None
            try:
                fd, temporary = tempfile.mkstemp(suffix='.wav', dir=str(Path(path).parent))
                os.close(fd)
                if source is not None:
                    with source, open(temporary, 'wb') as output:
                        shutil.copyfileobj(source, output)
                else:
                    with self._render_lock:
                        synthesize_wav(temporary, stars, duration, timbre, bv, *mapping)
                if region:
                    cropped = trimmed_wav(temporary, *region)
                    shutil.copyfile(cropped, temporary)
                    Path(cropped).unlink(missing_ok=True)
                os.replace(temporary, path)
            except Exception as exc:
                error = str(exc)
            finally:
                if source is not None:
                    source.close()
                if temporary is not None:
                    Path(temporary).unlink(missing_ok=True)
                results.put(error)
        def poll():
            try:
                error = results.get_nowait()
            except queue.Empty:
                self.root.after(80, poll)
                return
            self._exporting = False
            if error:
                messagebox.showerror('Audio export error', error)
            else:
                messagebox.showinfo('Audio exported', 'WAV file saved successfully.')
        threading.Thread(target=worker, daemon=True).start()
        self.root.after(80, poll)

    def export_midi(self):
        if self.rows and self.pending_snapshot() != self._applied_settings:
            messagebox.showinfo('Pending changes', 'Confirm the edited parameter with Return before continuing.')
            return
        if not self.selected:
            messagebox.showinfo('MIDI', 'Load a catalog and apply filters before exporting.')
            return
        try:
            duration = self._duration(3600)
        except ValueError as exc:
            messagebox.showerror('Invalid duration', str(exc))
            return
        answer, region = self.export_region(duration)
        if answer is None: return
        path = filedialog.asksaveasfilename(defaultextension='.mid', initialfile='stellar_sonification.mid',
                                            filetypes=[('MIDI file', '*.mid')])
        if not path:
            return
        try:
            count = write_midi(path, self.selected, duration, self._bv_column(), *self._mapping(), region=region)
        except (OSError, ValueError) as exc:
            self.pause()
            messagebox.showerror('MIDI error', str(exc))
            return
        messagebox.showinfo('MIDI exported', '{} notes saved. Open the file in a MIDI player or DAW.'.format(count))

    def export(self):
        if self.rows and self.pending_snapshot() != self._applied_settings:
            messagebox.showinfo('Pending changes', 'Confirm the edited parameter with Return before continuing.')
            return
        if not self.selected:
            messagebox.showinfo('Export', 'No stars selected.')
            return
        path = filedialog.asksaveasfilename(defaultextension='.csv', initialfile='selected_stars.csv',
                                            filetypes=[('CSV', '*.csv')])
        if not path:
            return
        try:
            export_csv(path, self.selected)
        except OSError as exc:
            messagebox.showerror('Error', str(exc))
            return
        messagebox.showinfo('Export', 'File saved successfully.')


if __name__ == '__main__':
    window = tk.Tk()
    StellarApp(window)
    window.mainloop()
