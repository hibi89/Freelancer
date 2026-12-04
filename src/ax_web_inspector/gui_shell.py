"""Reserve the action/status area before the expandable notebook."""
from tkinter import ttk


def reserve_footer(panel):
    footer = ttk.Frame(panel)
    footer.pack(side='bottom', fill='x', pady=(8, 0))
    return footer


def mount_tabs(tabs):
    tabs.pack(side='top', fill='both', expand=True)


def adaptive_wrap(label, parent, *, margin=12):
    def resize(event):
        label.configure(wraplength=max(100, event.width - margin))
    parent.bind('<Configure>', resize, add='+')
