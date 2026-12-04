"""Native dark desktop design tokens and accessible scrolling."""
import tkinter as tk
from tkinter import ttk

BG = '#101625'
PANEL = '#192235'
FIELD = '#111b2e'
BORDER = '#34435c'
TEXT = '#eef3ff'
MUTED = '#b0bfd7'
ACCENT = '#6754dd'
FOCUS = '#a79aff'
SELECT = '#35487e'
STATUS_COLORS = {'PASS': '#69dba7', 'FAIL': '#ff9aa7', 'WARN': '#ffd08a',
                 'ERROR': '#f3a3d7', 'NOT_RUN': '#b0bfd7'}


def configure_style(root):
    style = ttk.Style(root)
    style.theme_use('clam')
    root.configure(background=BG)
    root.option_add('*TCombobox*Listbox.background', FIELD)
    root.option_add('*TCombobox*Listbox.foreground', TEXT)
    root.option_add('*TCombobox*Listbox.selectBackground', SELECT)
    root.option_add('*TCombobox*Listbox.selectForeground', TEXT)
    style.configure('.', background=BG, foreground=TEXT, bordercolor=BORDER,
                    lightcolor=BORDER, darkcolor=BORDER, focuscolor=FOCUS,
                    selectbackground=SELECT, selectforeground=TEXT)
    style.configure('TFrame', background=BG)
    style.configure('AX.Card.TFrame', background=PANEL, relief='solid', borderwidth=1)
    style.configure('TLabel', background=BG, foreground=TEXT)
    style.configure('AX.Title.TLabel', font=('TkDefaultFont', 20, 'bold'), foreground=TEXT)
    style.configure('AX.Subtitle.TLabel', foreground=MUTED)
    style.configure('AX.Section.TLabel', font=('TkDefaultFont', 11, 'bold'), foreground=TEXT)
    style.configure('AX.Card.TLabel', background=PANEL, foreground=MUTED)
    style.configure('AX.CardTitle.TLabel', background=PANEL, foreground=TEXT, font=('TkDefaultFont', 11, 'bold'))
    style.configure('TButton', padding=(8, 5), background=PANEL, foreground=TEXT)
    style.map('TButton', background=[('disabled', FIELD), ('pressed', SELECT), ('active', BORDER)],
              foreground=[('disabled', MUTED)])
    style.configure('AX.Primary.TButton', font=('TkDefaultFont', 10, 'bold'), padding=(12, 6), background=ACCENT, foreground='#ffffff')
    style.map('AX.Primary.TButton', background=[('disabled', FIELD), ('pressed', '#5141bc'), ('active', '#7562e8')], foreground=[('disabled', MUTED)])
    for name in ('TEntry', 'TCombobox'):
        style.configure(name, fieldbackground=FIELD, foreground=TEXT, insertcolor=TEXT, arrowcolor=TEXT, padding=5)
        style.map(name, fieldbackground=[('readonly', FIELD), ('disabled', PANEL)], foreground=[('disabled', MUTED)], selectbackground=[('readonly', SELECT)], selectforeground=[('readonly', TEXT)])
    style.configure('AX.Package.TRadiobutton', background=PANEL, foreground=TEXT, indicatorcolor=FIELD, font=('TkDefaultFont', 10, 'bold'), padding=2)
    style.map('AX.Package.TRadiobutton', background=[('active', PANEL)], indicatorcolor=[('selected', ACCENT)], foreground=[('disabled', MUTED)])
    style.configure('TCheckbutton', background=BG, foreground=TEXT, indicatorcolor=FIELD, padding=2)
    style.map('TCheckbutton', indicatorcolor=[('selected', ACCENT)], background=[('active', BG)], foreground=[('disabled', MUTED)])
    style.configure('Treeview', rowheight=26, background=FIELD, fieldbackground=FIELD, foreground=TEXT)
    style.map('Treeview', background=[('selected', SELECT)], foreground=[('selected', TEXT)])
    style.configure('Treeview.Heading', font=('TkDefaultFont', 10, 'bold'), background=PANEL, foreground=TEXT)
    style.map('Treeview.Heading', background=[('active', BORDER)])
    style.configure('TNotebook', background=BG, borderwidth=0)
    style.configure('TNotebook.Tab', padding=(12, 6), background=PANEL, foreground=MUTED)
    style.map('TNotebook.Tab', background=[('selected', ACCENT), ('active', BORDER)], foreground=[('selected', '#ffffff')])
    style.configure('TScrollbar', background=PANEL, troughcolor=FIELD, arrowcolor=MUTED)
    style.configure('TProgressbar', background=ACCENT, troughcolor=FIELD, bordercolor=BORDER)


def scrollable_settings(parent):
    canvas = tk.Canvas(parent, background=BG, highlightthickness=0, borderwidth=0, takefocus=False)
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

    def wheel(event):
        # Bind only within this canvas. Text/table/combobox controls retain
        # their own native scrolling and selection semantics.
        if getattr(event, 'num', None) in (4, 5):
            direction = -1 if event.num == 4 else 1
        elif getattr(event, 'delta', 0):
            direction = -1 if event.delta > 0 else 1
        else:
            return
        canvas.yview_scroll(direction * 3, 'units')
        return 'break'

    def bind_focus(widget):
        for child in widget.winfo_children():
            child.bind('<FocusIn>', reveal, add='+')
            if not isinstance(child, (tk.Text, ttk.Treeview, ttk.Combobox, ttk.Scrollbar, tk.Canvas)):
                child.bind('<MouseWheel>', wheel, add='+')
                child.bind('<Button-4>', wheel, add='+')
                child.bind('<Button-5>', wheel, add='+')
            bind_focus(child)

    for widget in (canvas, inner):
        widget.bind('<MouseWheel>', wheel, add='+')
        widget.bind('<Button-4>', wheel, add='+')
        widget.bind('<Button-5>', wheel, add='+')
    bind_focus(inner)
