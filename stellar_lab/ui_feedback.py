"""Non-blocking hover feedback, independent of scientific audio."""
import tkinter as tk
from tkinter import ttk


class InterfaceFeedback:
    def __init__(self, app):
        self.app = app
        self.hovered = None
        self.edges = []
        for widget in self.walk(app.root):
            if widget is app.file_button or (
                isinstance(widget, ttk.Radiobutton) and str(widget.cget('text')) in
                ('Basic', 'Advanced', '2D Stellar Map', '3D Celestial Sphere')
            ):
                continue
            if isinstance(widget, (tk.Button, ttk.Button, ttk.Menubutton, ttk.Radiobutton, ttk.Entry, ttk.Combobox, ttk.Checkbutton)):
                widget.bind('<Enter>', self.enter, add='+')
                widget.bind('<Leave>', self.leave, add='+')
                widget.bind('<Destroy>', self.destroy, add='+')

    @staticmethod
    def walk(widget):
        for child in widget.winfo_children():
            yield child
            yield from InterfaceFeedback.walk(child)

    def enter(self, event):
        widget = event.widget
        if str(widget.cget('state')) == 'disabled' or self.hovered is widget:
            return
        self.clear()
        self.hovered = widget
        # Aqua draws a compact native bezel inside the padded Tk button.
        # Match that bezel rather than outlining the full allocation.
        width, height = widget.winfo_width(), widget.winfo_height()
        x, y = 0, 0
        if isinstance(widget, ttk.Button) and ttk.Style(widget).theme_use() == 'aqua':
            x = 1
            bezel_height = min(height, 21)
            y = (height - bezel_height) // 2
            height = bezel_height
            width -= 2*x
        for spec in (dict(x=x, y=y, width=width, height=1),
                     dict(x=x, y=y+height-1, width=width, height=1),
                     dict(x=x, y=y, width=1, height=height),
                     dict(x=x+width-1, y=y, width=1, height=height)):
            edge = tk.Frame(widget, bg='#3699e8', bd=0, highlightthickness=0, takefocus=0)
            edge.place(**spec)
            edge.bind('<Leave>', self.leave)
            for sequence in ('<ButtonPress-1>', '<ButtonRelease-1>'):
                edge.bind(sequence, lambda e, s=sequence, w=widget: w.event_generate(s, x=e.x_root-w.winfo_rootx(), y=e.y_root-w.winfo_rooty()))
            self.edges.append(edge)

    def leave(self, event):
        self.app.root.after_idle(self.check_pointer)

    def check_pointer(self):
        widget = self.hovered
        if widget is None:
            return
        try:
            x, y = widget.winfo_pointerxy()
            if not (widget.winfo_rootx() <= x < widget.winfo_rootx()+widget.winfo_width() and widget.winfo_rooty() <= y < widget.winfo_rooty()+widget.winfo_height()):
                self.clear()
        except tk.TclError:
            self.clear()

    def destroy(self, event):
        if event.widget is self.hovered:
            self.clear()

    def clear(self):
        self.hovered = None
        for edge in self.edges:
            try:
                edge.destroy()
            except tk.TclError:
                pass
        self.edges = []

