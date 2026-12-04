"""Compact native Tk layout with no external fonts or images."""
import tkinter as tk
from tkinter import ttk


def configure_style(root):
    style = ttk.Style(root)
    style.configure('AX.Title.TLabel', font=('TkDefaultFont', 20, 'bold'), foreground='#18354c')
    style.configure('AX.Subtitle.TLabel', foreground='#4a6275')
    style.configure('AX.Section.TLabel', font=('TkDefaultFont', 10, 'bold'), foreground='#18354c')
    style.configure('AX.Primary.TButton', font=('TkDefaultFont', 10, 'bold'), padding=(12, 6))
    style.configure('Treeview', rowheight=26)
    style.configure('Treeview.Heading', font=('TkDefaultFont', 10, 'bold'))
    style.configure('TNotebook.Tab', padding=(12, 6))


def scrollable_settings(parent):
    canvas = tk.Canvas(parent, highlightthickness=0, borderwidth=0, takefocus=False)
    bar = ttk.Scrollbar(parent, orient='vertical', command=canvas.yview)
    canvas.configure(yscrollcommand=bar.set)
    bar.pack(side='right', fill='y')
    canvas.pack(side='left', fill='both', expand=True)
    inner = ttk.Frame(canvas, padding=(12, 10, 12, 10))
    window = canvas.create_window(0, 0, window=inner, anchor='nw')

    def resize(_=None):
        canvas.configure(scrollregion=canvas.bbox('all'))

    def fit(event):
        canvas.itemconfigure(window, width=event.width)
        resize()

    inner.bind('<Configure>', resize)
    canvas.bind('<Configure>', fit)

    return canvas, inner


def bind_settings_focus(canvas, inner):
    # Focused controls must be reachable even when the settings area scrolls.
    def reveal(event):
        canvas.update_idletasks()
        top = event.widget.winfo_rooty() - inner.winfo_rooty()
        bottom = top + event.widget.winfo_height()
        extent = max(inner.winfo_height(), 1)
        visible_top = canvas.canvasy(0)
        height = canvas.winfo_height()
        if top < visible_top:
            canvas.yview_moveto(max(0, top - 8) / extent)
        elif bottom > visible_top + height:
            canvas.yview_moveto(max(0, bottom - height + 8) / extent)

    def bind_focus(widget):
        for child in widget.winfo_children():
            child.bind('<FocusIn>', reveal, add='+')
            bind_focus(child)

    bind_focus(inner)
