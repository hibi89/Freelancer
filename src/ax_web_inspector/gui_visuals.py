"""Native Tk diagnostic visualizations; all numbers come from result evidence."""
import tkinter as tk
from tkinter import ttk
from .score_policy import LAB_TARGETS, DOMAINS
from .gui_style import FIELD, TEXT, BORDER, STATUS_COLORS

OUTCOMES = ('PASS', 'FAIL', 'WARN', 'NOT_RUN', 'ERROR')
COLORS = STATUS_COLORS
METRIC_NAMES = {'largest-contentful-paint': 'LCP', 'first-contentful-paint': 'FCP',
                'total-blocking-time': 'TBT', 'speed-index': 'SI', 'cumulative-layout-shift': 'CLS'}
METRICS = tuple((key, METRIC_NAMES[key], unit, target) for key, (unit, target) in LAB_TARGETS.items())


def outcome_counts(rows):
    return {key: sum(r.get('outcome') == key for r in rows) for key in OUTCOMES}


def metric_rows(run):
    eligible = run.get('status') == 'MEASURED' and isinstance(run.get('evidence'), dict)
    metrics = run['evidence'].get('metrics', []) if eligible else []
    rows = []
    for key, label, unit, target in METRICS:
        matches = [m for m in metrics if m.get('id') == key]
        m = matches[0] if len(matches) == 1 else {}
        v = m.get('value')
        if m.get('status') != 'MEASURED' or m.get('unit') != unit or type(v) not in (int, float) or not 0 <= v <= 10_000_000:
            v = None
        rows.append((label, v, unit, target))
    return rows


def domain_rows(result):
    score = result.get('score_readiness') or {}
    domains = score.get('domains', [])
    rows = []
    for req in DOMAINS:
        matches = [d for d in domains if d.get('req') == req]
        d = matches[0] if len(matches) == 1 else {}
        p, m, e = (d.get(k) for k in ('passed', 'measured', 'expected'))
        if all(type(v) is int for v in (p, m, e)) and 0 <= p <= m <= e and e > 0:
            rows.append((req, p, m, e))
        else:
            rows.append((req, None, None, None))
    return rows


class OutcomeStrip(ttk.Frame):
    def __init__(self, master, select):
        super().__init__(master)
        self.buttons = {}
        self.columns = None
        for key in OUTCOMES:
            button = ttk.Button(self, text=f'{key}  —', command=lambda k=key: select(k), state='disabled')
            self.buttons[key] = button
        self._reflow()
        self.bind('<Configure>', self._reflow, add='+')

    def _reflow(self, event=None):
        width = event.width if event is not None else self.winfo_width()
        unit = max(button.winfo_reqwidth() + 3 for button in self.buttons.values())
        columns = max(1, min(len(self.buttons), width // unit))
        if columns == self.columns:
            return
        self.columns = columns
        for i in range(len(self.buttons)):
            self.columnconfigure(i, weight=1 if i < columns else 0,
                                 uniform='outcome' if i < columns else '')
        for i, button in enumerate(self.buttons.values()):
            row, col = divmod(i, columns)
            button.grid(row=row, column=col, sticky='ew', padx=(0, 3), pady=(0, 3))

    def update_counts(self, rows, available):
        counts = outcome_counts(rows)
        for key, button in self.buttons.items():
            button.configure(text=f'{key}  {counts[key]}' if available else f'{key}  —',
                             state='normal' if available else 'disabled')
        self._reflow()

class EvidenceChart(tk.Canvas):
    def __init__(self, parent, draw, height):
        super().__init__(parent, height=height, background=FIELD, highlightthickness=0, takefocus=False)
        self.draw_chart = draw
        self.bind('<Configure>', self.redraw)

    def redraw(self, *_):
        self.delete('all')
        self.draw_chart(self, max(self.winfo_width(), 1))


def mount_metric_chart(parent, result):
    frame = ttk.Frame(parent, padding=(6, 4))
    frame.pack(side='top', fill='x')
    runs = result.get('lighthouse_runs') or []
    pages = sorted({r['page'] for r in runs})
    selected = tk.StringVar(value=str(pages[0]) if pages else '')
    toolbar = ttk.Frame(frame); toolbar.pack(fill='x')
    prefix = '합성 실측' if result.get('mode', '').startswith('SYNTHETIC') else '로컬 실측'
    ttk.Label(toolbar, text=f'{prefix} / 참고 기준 · 막대 최대 2배').pack(side='left')
    box = ttk.Combobox(toolbar, textvariable=selected, values=tuple(map(str, pages)), width=4,
                      state='readonly' if pages else 'disabled')
    box.pack(side='right')

    def draw(canvas, width):
        matches = [r for r in runs if str(r['page']) == selected.get()]
        rows = metric_rows(matches[0] if len(matches) == 1 else {})
        start, span = 52, max(5, width - 220)
        for i, (label, value, unit, target) in enumerate(rows):
            y = 12 + i * 22
            canvas.create_text(6, y, text=label, anchor='w', fill=TEXT)
            canvas.create_rectangle(start, y-5, start+span, y+5, outline='', fill=BORDER)
            mark = start + span / 2
            if value is not None:
                end = start + span * min(value / target, 2) / 2
                canvas.create_rectangle(start, y-5, end, y+5, outline='', fill=COLORS['PASS'] if value <= target else COLORS['WARN'])
            canvas.create_line(mark, y-7, mark, y+7, fill=TEXT, width=2)
            text = '미측정' if value is None else f'{value:g} / {target:g}' + (' ms' if unit == 'ms' else '')
            canvas.create_text(start+span+8, y, text=text, anchor='w', fill=TEXT)
    chart = EvidenceChart(frame, draw, 114); chart.pack(fill='x')
    box.bind('<<ComboboxSelected>>', chart.redraw)
    return chart


def mount_domain_chart(parent, result):
    frame = ttk.Frame(parent, padding=(6, 4)); frame.pack(side='top', fill='x')
    ttk.Label(frame, text='PASS / 측정 / 분모 · 녹색/파랑/회색').pack(anchor='w')
    rows = domain_rows(result)

    def draw(canvas, width):
        start, span = 45, max(5, width-175)
        for i, (req, passed, measured, expected) in enumerate(rows):
            y = 10 + i*19
            canvas.create_text(6, y, text=req, anchor='w', fill=TEXT)
            canvas.create_rectangle(start, y-5, start+span, y+5, fill=BORDER, outline='')
            text = '분모 미기록'
            if expected is not None:
                canvas.create_rectangle(start, y-5, start+span*measured/expected, y+5, fill='#78a6ff', outline='')
                canvas.create_rectangle(start, y-5, start+span*passed/expected, y+5, fill=COLORS['PASS'], outline='')
                text = f'{passed} / {measured} / {expected}'
            canvas.create_text(start+span+8, y, text=text, anchor='w', fill=TEXT)
    chart = EvidenceChart(frame, draw, 136); chart.pack(fill='x')
    return chart


def mount_detail(parent, variable):
    frame = ttk.Frame(parent); frame.pack(side='bottom', fill='x', pady=(4, 0))
    scroll = ttk.Scrollbar(frame); scroll.pack(side='right', fill='y')
    body = tk.Text(frame, height=4, wrap='word', padx=6, pady=4, yscrollcommand=scroll.set,
                   background=FIELD, foreground=TEXT, relief='flat')
    body.pack(side='left', fill='x', expand=True)
    scroll.configure(command=body.yview)

    def sync(*_):
        body.configure(state='normal'); body.delete('1.0', 'end')
        body.insert('1.0', variable.get()); body.configure(state='disabled'); body.yview_moveto(0)
    token = variable.trace_add('write', sync)
    body.bind('<Destroy>', lambda _: variable.trace_remove('write', token), add='+')
    sync()
    return body
