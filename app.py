"""Stellar Sonification Lab 0.8.1: interactive desktop sky map."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser, font as tkfont
from pathlib import Path
import os
import subprocess
import tempfile
import time
import threading
import wave
from stellar_lab.playback import synthesize_wav, events_for_stars
from stellar_lab.mapping import PITCH_OPTIONS, VELOCITY_OPTIONS, TIME_OPTIONS

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from stellar_lab.catalog import load_csv, prepare_catalog, filter_catalog, export_csv
from stellar_lab.visualization import marker_size, bv_value, star_color, star_label, display_colors
from stellar_lab.sonification import write_midi
from stellar_lab.color_filter import CATEGORIES, filter_by_color


class StellarApp:
    def __init__(self, root):
        self.root = root
        root.title('Stellar Sonification Lab 0.8.1')
        root.geometry('1180x820')
        root.minsize(950, 650)
        available_fonts = set(tkfont.families(root))
        self.ui_font = next((f for f in ('Avenir Next', 'Avenir', 'Helvetica Neue', 'Helvetica') if f in available_fonts), 'Helvetica')
        style = ttk.Style(root)
        style.configure('.', font=(self.ui_font, 12))
        style.configure('TButton', padding=(8, 7))
        style.configure('TLabel', font=(self.ui_font, 12))
        self.zoom_level = 1.0
        self.star_scale = 1.0
        self.view_center = (180.0, 0.0)
        self._drag_anchor = None
        self.uniform_color = '#66aaff'
        self.rows = []
        self.columns = []
        self.selected = []
        self.scatter = None
        self.player = None
        self.audio_path = None
        self.play_position = 0.0
        self.play_started = None
        self.play_events = []
        self.next_highlight = 0
        self.play_duration = 0.0
        self._cached_timbre = None
        self._cached_bv = None
        self._cached_mapping = None
        self.play_line = None
        self.play_glow = None
        self.rendering = False
        self.render_generation = 0
        self.offset_audio_path = None
        self.tick_job = None
        controls_container = ttk.Frame(root)
        controls_container.pack(side=tk.LEFT, fill=tk.Y)
        scroll_canvas = tk.Canvas(controls_container, width=325, highlightthickness=0)
        scrollbar = ttk.Scrollbar(controls_container, orient=tk.VERTICAL, command=scroll_canvas.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_canvas.configure(yscrollcommand=scrollbar.set)
        controls = ttk.Frame(scroll_canvas, padding=12)
        scroll_canvas.create_window((0, 0), window=controls, anchor='nw')
        controls.bind('<Configure>', lambda e: scroll_canvas.configure(scrollregion=scroll_canvas.bbox('all')))
        ttk.Label(controls, text='STELLAR SONIFICATION LAB', font=(self.ui_font, 16, 'bold')).pack(anchor='w', pady=(0, 12))
        ttk.Label(controls, text='Modalità').pack(anchor='w')
        self.mode = tk.StringVar(value='Semplice')
        mode_bar = ttk.Frame(controls)
        mode_bar.pack(fill=tk.X, pady=(3, 12))
        for mode_name in ('Semplice', 'Avanzata'):
            ttk.Radiobutton(mode_bar, text=mode_name, value=mode_name, variable=self.mode,
                            command=self.update_mode).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Button(controls, text='Carica catalogo CSV', command=self.open_csv).pack(fill=tk.X)
        self.filename = ttk.Label(controls, text='Nessun catalogo caricato', wraplength=285)
        self.filename.pack(anchor='w', pady=7)
        self.advanced_panel = ttk.Frame(controls)
        self.advanced_panel.pack(fill=tk.X)
        self.advanced_anchor = self.advanced_panel
        controls = self.advanced_panel
        self.fields = {}
        for key, title in (('ra', 'Colonna RA (gradi)'), ('dec', 'Colonna Dec (gradi)'),
                           ('mag', 'Colonna magnitudine'), ('bv', 'Colonna B-V (facoltativa)')):
            ttk.Label(controls, text=title).pack(anchor='w', pady=(7, 0))
            cb = ttk.Combobox(controls, state='readonly', width=27)
            cb.pack(fill=tk.X)
            self.fields[key] = cb
        self.filters = {}
        for key, title, default in (('ra_min', 'RA minima (°)', '0'), ('ra_max', 'RA massima (°)', '360'),
                                     ('dec_min', 'Dec minima (°)', '-90'), ('dec_max', 'Dec massima (°)', '90'),
                                     ('mag_max', 'Magnitudine massima', '6')):
            ttk.Label(controls, text=title).pack(anchor='w', pady=(7, 0))
            entry = ttk.Entry(controls)
            entry.insert(0, default)
            entry.pack(fill=tk.X)
            self.filters[key] = entry
        ttk.Separator(controls).pack(fill=tk.X, pady=10)
        ttk.Label(controls, text='FILTRO PER COLORE STELLARE', font=(self.ui_font, 11, 'bold')).pack(anchor='w')
        ttk.Label(controls, text='Categoria cromatica (indice B−V)').pack(anchor='w', pady=(7, 0))
        self.color_filter = ttk.Combobox(controls, state='readonly', width=27, values=list(CATEGORIES))
        self.color_filter.current(0)
        self.color_filter.pack(fill=tk.X)
        self.color_filter.bind('<<ComboboxSelected>>', lambda event: self.draw() if self.rows else None)
        ttk.Label(controls, text='B−V minimo (solo intervallo personalizzato)').pack(anchor='w', pady=(7, 0))
        self.bv_min = ttk.Entry(controls)
        self.bv_min.insert(0, '-0.4')
        self.bv_min.pack(fill=tk.X)
        ttk.Label(controls, text='B−V massimo (solo intervallo personalizzato)').pack(anchor='w', pady=(7, 0))
        self.bv_max = ttk.Entry(controls)
        self.bv_max.insert(0, '2.0')
        self.bv_max.pack(fill=tk.X)
        ttk.Separator(controls).pack(fill=tk.X, pady=10)
        ttk.Label(controls, text='VISUALIZZAZIONE', font=(self.ui_font, 11, 'bold')).pack(anchor='w')
        ttk.Label(controls, text='Direzione ascensione retta').pack(anchor='w', pady=(6, 0))
        self.ra_direction = ttk.Combobox(controls, state='readonly', width=27,
                                         values=['Crescente (0° → 360°)', 'Decrescente (360° → 0°)'])
        self.ra_direction.current(0)
        self.ra_direction.pack(fill=tk.X)
        ttk.Label(controls, text='Colorazione delle stelle').pack(anchor='w', pady=(7, 0))
        self.color_mode = ttk.Combobox(controls, state='readonly', width=27,
                                        values=['Astronomica (B−V)', 'Colore uniforme', 'Scala blu–rosso', 'Scala grigi'])
        self.color_mode.current(0)
        self.color_mode.pack(fill=tk.X)
        ttk.Button(controls, text='Scegli colore uniforme', command=self.choose_color).pack(fill=tk.X, pady=4)
        ttk.Label(controls, text='Sfondo della mappa').pack(anchor='w', pady=(7, 0))
        self.background_mode = ttk.Combobox(controls, state='readonly', width=27,
                                            values=['Bianco', 'Nero'])
        self.background_mode.current(0)
        self.background_mode.pack(fill=tk.X)
        ttk.Label(controls, text='Dimensione dei punti').pack(anchor='w', pady=(7, 0))
        self.size_mode = ttk.Combobox(controls, state='readonly', width=27,
                                      values=['Proporzionale alla luminosità', 'Uniforme'])
        self.size_mode.current(0)
        self.size_mode.pack(fill=tk.X)
        ttk.Button(controls, text='Applica filtri e disegna', command=self.draw).pack(fill=tk.X, pady=(14, 5))
        ttk.Button(controls, text='Esporta selezione CSV', command=self.export).pack(fill=tk.X)
        ttk.Separator(controls).pack(fill=tk.X, pady=10)
        ttk.Label(controls, text='SONIFICAZIONE MIDI', font=(self.ui_font, 11, 'bold')).pack(anchor='w')
        ttk.Label(controls, text='Durata totale (secondi)').pack(anchor='w', pady=(6, 0))
        self.duration_entry = ttk.Entry(controls)
        self.duration_entry.insert(0, '60')
        self.duration_entry.pack(fill=tk.X)
        ttk.Button(controls, text='Esporta sonificazione MIDI', command=self.export_midi).pack(fill=tk.X, pady=6)
        ttk.Separator(controls).pack(fill=tk.X, pady=10)
        ttk.Label(controls, text='MAPPATURE ASTRONOMICHE → MUSICALI', font=(self.ui_font, 11, 'bold')).pack(anchor='w')
        self.mapping_controls = {}
        for key, title, options in (('pitch', 'Altezza delle note', PITCH_OPTIONS),
                                    ('velocity', 'Intensità delle note', VELOCITY_OPTIONS),
                                    ('time', 'Distribuzione nel tempo', TIME_OPTIONS)):
            ttk.Label(controls, text=title).pack(anchor='w', pady=(7, 0))
            combo = ttk.Combobox(controls, state='readonly', values=options, width=27)
            combo.current(0)
            combo.pack(fill=tk.X)
            self.mapping_controls[key] = combo
            combo.bind('<<ComboboxSelected>>', self.mapping_changed)
        ttk.Label(controls, text='Le mappature valgono sia per Play sia per MIDI.', wraplength=285).pack(anchor='w', pady=(4, 8))
        controls = self.advanced_panel.master
        self.advanced_separator = ttk.Separator(controls)
        self.advanced_separator.pack(fill=tk.X, pady=10)
        ttk.Label(controls, text='ASCOLTO IN TEMPO REALE', font=(self.ui_font, 11, 'bold')).pack(anchor='w')
        ttk.Label(controls, text='Timbro').pack(anchor='w', pady=(6, 0))
        self.timbre = ttk.Combobox(controls, state='readonly', values=['Campane di vetro', 'Pad atmosferico'])
        self.timbre.current(0)
        self.timbre.pack(fill=tk.X)
        player_buttons = ttk.Frame(controls)
        player_buttons.pack(fill=tk.X, pady=7)
        for label, command in [('Play', self.play), ('Pausa', self.pause), ('Stop', self.stop)]:
            ttk.Button(player_buttons, text=label, command=command).pack(side=tk.LEFT, expand=True, fill=tk.X)
        self.timeline = ttk.Scale(controls, from_=0, to=100, orient=tk.HORIZONTAL, command=self.seek)
        self.timeline.pack(fill=tk.X)
        self.clock = ttk.Label(controls, text='00:00 / 00:00')
        self.clock.pack(anchor='w')
        self.now_playing = ttk.Label(controls, text='Nessuna stella in riproduzione', wraplength=285)
        self.now_playing.pack(anchor='w')
        self.simple_midi_button = ttk.Button(controls, text='Esporta MIDI', command=self.export_midi)
        self.simple_midi_button.pack(fill=tk.X, pady=(8, 2))
        self.explore_separator = ttk.Separator(controls)
        self.explore_separator.pack(fill=tk.X, pady=10)
        ttk.Label(controls, text='ESPLORA LA MAPPA', font=(self.ui_font, 11, 'bold')).pack(anchor='w')
        zoom_bar = ttk.Frame(controls)
        zoom_bar.pack(fill=tk.X, pady=4)
        ttk.Button(zoom_bar, text='−', width=4, command=lambda: self.change_zoom(1 / 1.35)).pack(side=tk.LEFT)
        self.zoom_label = ttk.Label(zoom_bar, text='100%', anchor='center')
        self.zoom_label.pack(side=tk.LEFT, expand=True, fill=tk.X)
        ttk.Button(zoom_bar, text='+', width=4, command=lambda: self.change_zoom(1.35)).pack(side=tk.LEFT)
        ttk.Button(controls, text='Ripristina vista', command=self.reset_view).pack(fill=tk.X)
        self.star_size_panel = ttk.Frame(controls)
        self.star_size_panel.pack(fill=tk.X, pady=(8, 0))
        ttk.Label(self.star_size_panel, text='Dimensione grafica delle stelle').pack(anchor='w')
        self.star_size_slider = ttk.Scale(self.star_size_panel, from_=0.5, to=2.5, value=1.0,
                                          command=self.change_star_size)
        self.star_size_slider.pack(fill=tk.X)
        self.status = ttk.Label(controls, text='Carica un CSV per iniziare.' , wraplength=285)
        self.status.pack(anchor='w', pady=(12, 5))
        ttk.Label(controls, text='STELLA SELEZIONATA', font=(self.ui_font, 11, 'bold')).pack(anchor='w', pady=(12, 3))
        self.details = ttk.Label(controls, text='Clicca su una stella nella mappa.', wraplength=285, justify=tk.LEFT)
        self.details.pack(anchor='w')

        plot_frame = ttk.Frame(root, padding=8)
        plot_frame.pack(side=tk.RIGHT, expand=True, fill=tk.BOTH)
        self.fig = Figure(figsize=(7, 6), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=plot_frame)
        self.canvas.get_tk_widget().pack(expand=True, fill=tk.BOTH)
        self.canvas.mpl_connect('pick_event', self.on_pick)
        self.canvas.mpl_connect('scroll_event', self.on_scroll)
        self.canvas.mpl_connect('button_press_event', self.on_drag_start)
        self.canvas.mpl_connect('button_release_event', self.on_drag_end)
        self.canvas.mpl_connect('motion_notify_event', self.on_drag_move)
        self.empty_plot()
        self.update_mode()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def update_mode(self):
        if self.mode.get() == 'Avanzata':
            self.advanced_panel.pack(fill=tk.X, before=self.advanced_separator) if not self.advanced_panel.winfo_manager() else None
            self.star_size_panel.pack(fill=tk.X, pady=(8, 0), before=self.status)
            self.simple_midi_button.pack_forget()
        else:
            self.advanced_panel.pack_forget()
            self.star_size_panel.pack_forget()
            self.simple_midi_button.pack(fill=tk.X, pady=(8, 2), before=self.explore_separator)

    def _apply_view_limits(self):
        width = 360.0 / self.zoom_level
        height = 180.0 / self.zoom_level
        cx, cy = self.view_center
        cx = max(width / 2, min(360 - width / 2, cx))
        cy = max(-90 + height / 2, min(90 - height / 2, cy))
        self.view_center = (cx, cy)
        if self.ra_direction.get().startswith('Crescente'):
            self.ax.set_xlim(cx - width / 2, cx + width / 2)
        else:
            self.ax.set_xlim(cx + width / 2, cx - width / 2)
        self.ax.set_ylim(cy - height / 2, cy + height / 2)

    def change_zoom(self, factor, center=None):
        old = self.zoom_level
        self.zoom_level = max(1.0, min(8.0, old * factor))
        if center is not None and self.zoom_level != old:
            cx, cy = self.view_center
            self.view_center = (cx + (center[0] - cx) * (1 - old / self.zoom_level),
                                cy + (center[1] - cy) * (1 - old / self.zoom_level))
        self._apply_view_limits()
        self.zoom_label.config(text='{}%'.format(round(self.zoom_level * 100)))
        self.canvas.draw_idle()

    def reset_view(self):
        self.zoom_level = 1.0
        self.view_center = (180.0, 0.0)
        self._apply_view_limits()
        self.zoom_label.config(text='100%')
        self.canvas.draw_idle()

    def change_star_size(self, value):
        self.star_scale = float(value)
        if self.scatter is not None and self.selected:
            sizes = [marker_size(star['mag']) if self.size_mode.get().startswith('Proporzionale') else 35.0 for star in self.selected]
            self.scatter.set_sizes([size * self.star_scale ** 2 for size in sizes])
            self.canvas.draw_idle()

    def on_scroll(self, event):
        if event.inaxes is self.ax:
            self.change_zoom(1.25 if event.button == 'up' else 0.8, (event.xdata, event.ydata))

    def on_drag_start(self, event):
        if event.inaxes is self.ax and event.button == 1 and self.zoom_level > 1:
            self._drag_anchor = (event.xdata, event.ydata, self.view_center)

    def on_drag_end(self, event):
        self._drag_anchor = None

    def on_drag_move(self, event):
        if self._drag_anchor and event.inaxes is self.ax and event.xdata is not None:
            x, y, center = self._drag_anchor
            self.view_center = (center[0] + x - event.xdata, center[1] + y - event.ydata)
            self._apply_view_limits()
            self.canvas.draw_idle()

    def empty_plot(self):
        self.ax.clear()
        self.scatter = None
        self.play_line = None
        self.play_glow = None
        self.ax.set_title('Mappa stellare RA–Dec')
        self.ax.title.set_fontfamily('DejaVu Sans')
        self.ax.title.set_fontweight('medium')
        self.ax.set_xlabel('Ascensione retta (°)')
        self.ax.set_ylabel('Declinazione (°)')
        self._apply_view_limits()
        dark = self.background_mode.get() == 'Nero'
        self.ax.set_facecolor('#101522' if dark else '#ffffff')
        self.fig.patch.set_facecolor('#101522' if dark else '#ffffff')
        fg = '#f4f5f8' if dark else '#222222'
        self.ax.tick_params(colors=fg)
        self.ax.xaxis.label.set_fontfamily('DejaVu Sans Mono')
        self.ax.yaxis.label.set_fontfamily('DejaVu Sans Mono')
        for tick in self.ax.get_xticklabels() + self.ax.get_yticklabels():
            tick.set_fontfamily('DejaVu Sans Mono')
        self.ax.title.set_color(fg)
        self.ax.xaxis.label.set_color(fg)
        self.ax.yaxis.label.set_color(fg)
        for spine in self.ax.spines.values(): spine.set_color(fg)
        self.ax.grid(alpha=.2)
        self.fig.tight_layout()
        self.canvas.draw_idle()

    def open_csv(self):
        self.stop(clear_cache=True)
        path = filedialog.askopenfilename(title='Apri catalogo stellare',
                                           filetypes=[('Cataloghi CSV', '*.csv'), ('Tutti i file', '*.*')])
        if not path:
            return
        try:
            cols, rows = load_csv(path)
        except (OSError, UnicodeError, ValueError) as exc:
            messagebox.showerror('Errore CSV', str(exc))
            return
        self.columns, self.rows = cols, rows
        self.zoom_level = 1.0
        self.view_center = (180.0, 0.0)
        self.zoom_label.config(text='100%')
        self.filename.config(text=Path(path).name)
        aliases = {'ra': ['ra', 'ra_deg', 'raj2000', 'right_ascension'],
                   'dec': ['dec', 'de_deg', 'dej2000', 'declination'],
                   'mag': ['mag', 'vmag', 'phot_g_mean_mag', 'magnitude'],
                   'bv': ['bv', 'b-v', 'b_v', 'bminusv', 'bp_rp']}
        for key, box in self.fields.items():
            box['values'] = (['(nessuna)'] + cols) if key == 'bv' else cols
            match = next((c for c in cols if c.lower() in aliases[key]), None)
            if key == 'bv':
                box.set(match or '(nessuna)')
            else:
                box.set(match or cols[min({'ra': 0, 'dec': 1, 'mag': 2}[key], len(cols)-1)])
        self.draw()

    def draw(self):
        self.stop(clear_cache=True)
        if not self.rows:
            messagebox.showinfo('Catalogo', 'Carica prima un catalogo CSV.')
            return
        try:
            stars = prepare_catalog(self.rows, self.fields['ra'].get(),
                                    self.fields['dec'].get(), self.fields['mag'].get())
            values = {key: float(entry.get().replace(',', '.')) for key, entry in self.filters.items()}
            candidates = filter_catalog(stars, **values)
            category = self.color_filter.get()
            bv_col = self.fields['bv'].get()
            if bv_col == '(nessuna)':
                bv_col = None
            low = high = None
            if category == 'Intervallo personalizzato':
                low = float(self.bv_min.get().replace(',', '.'))
                high = float(self.bv_max.get().replace(',', '.'))
            self.selected = filter_by_color(candidates, bv_col, category, low, high)
        except (ValueError, KeyError) as exc:
            messagebox.showerror('Filtri non validi', str(exc))
            return
        self.empty_plot()
        self.details.config(text='Clicca su una stella nella mappa.')
        if self.selected:
            bv_col = self.fields['bv'].get()
            if bv_col == '(nessuna)':
                bv_col = None
            colors = display_colors(self.selected, bv_col, self.color_mode.get(), self.uniform_color)
            sizes = [marker_size(star['mag']) if self.size_mode.get().startswith('Proporzionale') else 35.0 for star in self.selected]
            self.scatter = self.ax.scatter([s['ra'] for s in self.selected],
                                           [s['dec'] for s in self.selected],
                                           s=[size * self.star_scale ** 2 for size in sizes], c=colors, alpha=.95,
                                           edgecolors='#e0e0e0' if self.background_mode.get() == 'Nero' else '#3c4652', linewidths=.35,
                                           picker=True, pickradius=7, zorder=3)
        self.status.config(text='{} stelle valide; {} selezionate (anche per colore).'.format(len(stars), len(self.selected)))
        self.canvas.draw_idle()

    def on_pick(self, event):
        if event.artist is not self.scatter or not len(event.ind):
            return
        # If markers overlap, select the first reported match.
        star = self.selected[int(event.ind[0])]
        bv_col = self.fields['bv'].get()
        bv = bv_value(star, None if bv_col == '(nessuna)' else bv_col)
        bv_text = '{:.2f}'.format(bv) if bv is not None else 'non disponibile'
        self.details.config(text='{}\nRA: {:.4f}°\nDec: {:.4f}°\nMagnitudine: {:.2f}\nB−V: {}'.format(
            star_label(star), star['ra'], star['dec'], star['mag'], bv_text))

    def choose_color(self):
        choice = colorchooser.askcolor(color=self.uniform_color, title='Colore delle stelle')
        if choice[1]:
            self.uniform_color = choice[1]
            self.color_mode.set('Colore uniforme')
            if self.rows:
                self.draw()

    def _mapping(self):
        return tuple(self.mapping_controls[k].get() for k in ('pitch', 'velocity', 'time'))

    def mapping_changed(self, event=None):
        self.stop(clear_cache=True)
        self.status.config(text='Mappatura aggiornata: premi Play o esporta MIDI.')

    def _duration(self):
        duration = float(self.duration_entry.get().replace(',', '.'))
        if not 1 <= duration <= 600:
            raise ValueError('Per il player scegli una durata tra 1 e 600 secondi.')
        return duration

    def _bv_column(self):
        return None if self.fields['bv'].get() == '(nessuna)' else self.fields['bv'].get()

    def _clear_audio(self):
        # Never wait for afplay on Tk's UI thread: Stop must respond immediately.
        process = self.player
        self.player = None
        if process is not None and process.poll() is None:
            try:
                process.terminate()
            except OSError:
                pass
            # Reap in the background; a hung audio process cannot freeze the GUI.
            def reap():
                try:
                    process.wait(timeout=1.0)
                except subprocess.TimeoutExpired:
                    try:
                        process.kill()
                        process.wait(timeout=1.0)
                    except OSError:
                        pass
                except OSError:
                    pass
            threading.Thread(target=reap, daemon=True).start()

    def _cancel_tick(self):
        if self.tick_job is not None:
            try:
                self.root.after_cancel(self.tick_job)
            except (tk.TclError, ValueError):
                pass
            self.tick_job = None

    def _start_audio(self, offset):
        self._clear_audio()
        # afplay does not support a start-offset argument. Trim the WAV instead.
        play_path = self.audio_path
        if offset > 0.01:
            if self.offset_audio_path:
                try: os.unlink(self.offset_audio_path)
                except OSError: pass
            fd, play_path = tempfile.mkstemp(prefix='stellar_offset_', suffix='.wav')
            os.close(fd)
            self.offset_audio_path = play_path
            with wave.open(self.audio_path, 'rb') as original:
                with wave.open(play_path, 'wb') as trimmed:
                    trimmed.setparams(original.getparams())
                    original.setpos(min(original.getnframes(), int(offset * original.getframerate())))
                    while True:
                        frames = original.readframes(32768)
                        if not frames: break
                        trimmed.writeframes(frames)
        self.player = subprocess.Popen(['afplay', play_path],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        self.play_started = time.monotonic() - offset
        self.next_highlight = 0
        while self.next_highlight < len(self.play_events) and self.play_events[self.next_highlight][0] < offset:
            self.next_highlight += 1
        self.now_playing.config(text='Riproduzione avviata')
        self._tick()

    def _finish_render(self, generation, path, duration, timbre, events, error):
        if generation != self.render_generation:
            try: os.unlink(path)
            except OSError: pass
            return
        self.rendering = False
        if error:
            try: os.unlink(path)
            except OSError: pass
            self.now_playing.config(text='Errore nella generazione audio')
            messagebox.showerror('Errore riproduzione', str(error))
            return
        self.audio_path = path
        self.play_events = events
        self.play_duration = duration
        self._cached_timbre = timbre
        self._cached_bv = self._bv_column()
        self._cached_mapping = self._mapping()
        try:
            self._start_audio(self.play_position)
        except (OSError, ValueError) as exc:
            messagebox.showerror('Errore riproduzione', str(exc))

    def play(self):
        if not self.selected:
            messagebox.showinfo('Player', 'Carica un catalogo e seleziona almeno una stella.')
            return
        if self.rendering or (self.player is not None and self.player.poll() is None):
            return
        try:
            duration = self._duration()
            timbre = self.timbre.get()
            if self.audio_path is not None and self.play_duration == duration and self._cached_timbre == timbre and self._cached_bv == self._bv_column() and self._cached_mapping == self._mapping():
                self._start_audio(self.play_position)
                return
            self.stop(clear_cache=True)
            self.rendering = True
            self.render_generation += 1
            generation = self.render_generation
            stars = list(self.selected)
            bv_column = self._bv_column()
            mapping = self._mapping()
            fd, path = tempfile.mkstemp(prefix='stellar_lab_', suffix='.wav')
            os.close(fd)
            self.now_playing.config(text='Preparazione audio in corso…')
            def worker():
                error = None
                events = None
                try:
                    synthesize_wav(path, stars, duration, timbre, bv_column, *mapping)
                    events = events_for_stars(stars, duration, bv_column, *mapping)
                except Exception as exc:
                    error = exc
                self.root.after(0, lambda: self._finish_render(generation, path, duration, timbre, events, error))
            threading.Thread(target=worker, daemon=True).start()
        except (ValueError, OSError, AttributeError) as exc:
            self.rendering = False
            messagebox.showerror('Errore riproduzione', str(exc))

    def pause(self):
        self._cancel_tick()
        if self.player is not None and self.play_started is not None:
            self.play_position = min(self.play_duration, time.monotonic() - self.play_started)
        self._clear_audio()
        self.play_started = None

    def stop(self, clear_cache=False):
        self._cancel_tick()
        self.render_generation += 1
        self.rendering = False
        self._clear_audio()
        self.play_started = None
        self.play_position = 0.0
        if clear_cache:
            self.play_duration = 0.0
            self.play_events = []
            self._cached_timbre = None
            self._cached_bv = None
            self._cached_mapping = None
            if self.audio_path:
                try: os.unlink(self.audio_path)
                except OSError: pass
                self.audio_path = None
        if hasattr(self, 'timeline'):
            self.timeline.set(0)
            self.clock.config(text='00:00 / 00:00')
            self.now_playing.config(text='Nessuna stella in riproduzione')
        if self.offset_audio_path:
            try: os.unlink(self.offset_audio_path)
            except OSError: pass
            self.offset_audio_path = None
        self._clear_highlights()

    def seek(self, value):
        # Seeking is applied when released; dragging does not repeatedly restart audio.
        if self.play_duration > 0 and self.player is None:
            self.play_position = float(value) / 100.0 * self.play_duration

    def _clear_highlights(self):
        for artist_name in ('play_line', 'play_glow'):
            artist = getattr(self, artist_name, None)
            if artist is not None:
                try: artist.remove()
                except ValueError: pass
                setattr(self, artist_name, None)
        if hasattr(self, 'canvas'):
            self.canvas.draw_idle()

    def _tick(self):
        self.tick_job = None
        if self.player is None or self.play_started is None:
            return
        position = max(0.0, time.monotonic() - self.play_started)
        self.play_position = min(position, self.play_duration)
        self.timeline.set(100 * self.play_position / self.play_duration)
        self.clock.config(text='{:02d}:{:02d} / {:02d}:{:02d}'.format(
            int(self.play_position)//60, int(self.play_position)%60,
            int(self.play_duration)//60, int(self.play_duration)%60))
        self._clear_highlights()
        self.play_line = self.ax.axvline((360 * (1 - self.play_position / self.play_duration) if self._mapping()[2] == TIME_OPTIONS[1] else 360 * self.play_position / self.play_duration),
                                         color='#44bfff', linestyle='--', linewidth=1.2, zorder=5)
        current = None
        while self.next_highlight < len(self.play_events) and self.play_events[self.next_highlight][0] <= position:
            current = self.play_events[self.next_highlight][3]
            self.next_highlight += 1
        if current is not None:
            self.now_playing.config(text='In riproduzione: ' + star_label(current))
            self.play_glow = self.ax.scatter([current['ra']], [current['dec']], s=[230],
                                             facecolors='none', edgecolors='#ffd166', linewidths=2.8, zorder=7)
        self.canvas.draw_idle()
        if position >= self.play_duration + 2.5 or self.player.poll() is not None:
            self.pause()
            return
        self.tick_job = self.root.after(50, self._tick)

    def on_close(self):
        self.stop(clear_cache=True)
        self.root.destroy()

    def export_midi(self):
        if not self.selected:
            messagebox.showinfo('MIDI', 'Carica un catalogo e applica i filtri prima di esportare.')
            return
        try:
            duration = float(self.duration_entry.get().replace(',', '.'))
            if not 1 <= duration <= 3600:
                raise ValueError('La durata deve essere tra 1 e 3600 secondi.')
        except ValueError as exc:
            messagebox.showerror('Durata non valida', str(exc))
            return
        path = filedialog.asksaveasfilename(defaultextension='.mid', initialfile='stellar_sonification.mid',
                                            filetypes=[('File MIDI', '*.mid')])
        if not path:
            return
        bv_col = self.fields['bv'].get()
        try:
            count = write_midi(path, self.selected, duration, None if bv_col == '(nessuna)' else bv_col, *self._mapping())
        except (OSError, ValueError) as exc:
            messagebox.showerror('Errore MIDI', str(exc))
            return
        messagebox.showinfo('MIDI esportato', '{} note salvate. Apri il file in un lettore MIDI o una DAW.'.format(count))

    def export(self):
        if not self.selected:
            messagebox.showinfo('Esportazione', 'Nessuna stella selezionata.')
            return
        path = filedialog.asksaveasfilename(defaultextension='.csv', initialfile='selected_stars.csv',
                                            filetypes=[('CSV', '*.csv')])
        if not path:
            return
        try:
            export_csv(path, self.selected)
        except OSError as exc:
            messagebox.showerror('Errore', str(exc))
            return
        messagebox.showinfo('Esportazione', 'File salvato correttamente.')


if __name__ == '__main__':
    window = tk.Tk()
    StellarApp(window)
    window.mainloop()
