"""Current-run dashboard cards, derived only from validated result evidence."""
import tkinter as tk
from tkinter import ttk


def summary_cards(result, metric_rows):
    if result is None:
        return ('—', '—', '—', '—')
    coverage = result.get('coverage') or {}
    received, requested = coverage.get('received'), coverage.get('requested')
    pages = (f'{received} / {requested}' if type(received) is int and type(requested) is int
             and 0 <= received <= requested else '미기록')
    observations = str(len(result.get('findings') or ()))
    package = result.get('package')
    lab = '해당 없음' if package == 'STANDARD' else '미측정'
    if package in ('DELUXE', 'PREMIUM'):
        runs = result.get('lighthouse_runs') or ()
        if runs:
            rows = [row for run in runs for row in metric_rows(run)]
            measured = sum(value is not None for _, value, _, _ in rows)
            lab = f'{measured} / {len(rows)}' if rows else '미측정'
    score = 'PREMIUM 전용'
    if package == 'PREMIUM':
        readiness = result.get('score_readiness') or {}
        value = readiness.get('score')
        score = (f'{value:.2f} / 100' if result.get('mode') == 'SCOPED_BROWSER_PARTIAL'
                 and readiness.get('status') == 'MEASURED_CANDIDATE'
                 and type(value) in (int, float) and 0 <= value <= 100 else '미산정')
    return pages, observations, lab, score


class OverviewCards(ttk.Frame):
    """Read-only cards; responsive layout and no persistent history or invented averages."""
    LABELS = ('수신 / 승인 페이지', '검사 관측 행', 'Lighthouse 지표 수', '종합 점수 후보')

    def __init__(self, parent, metric_rows):
        super().__init__(parent)
        self.metric_rows = metric_rows
        self.values = [tk.StringVar(master=self, value='—') for _ in self.LABELS]
        self.cards = []
        self.columns = None
        for title, value in zip(self.LABELS, self.values):
            card = ttk.Frame(self, padding=(9, 6), style='AX.Card.TFrame')
            ttk.Label(card, text=title, style='AX.Card.TLabel', wraplength=145).pack(anchor='w')
            ttk.Label(card, textvariable=value, style='AX.CardTitle.TLabel', wraplength=145).pack(anchor='w', pady=(3, 0))
            self.cards.append(card)
        self._layout(2)
        self.bind('<Configure>', self._resize, add='+')

    def _resize(self, event):
        self._layout(4 if event.width >= 680 else 2)

    def _layout(self, columns):
        if self.columns == columns:
            return
        self.columns = columns
        for i in range(4):
            self.columnconfigure(i, weight=1 if i < columns else 0, uniform='overview' if i < columns else '')
        for i, card in enumerate(self.cards):
            row, col = divmod(i, columns)
            card.grid(row=row, column=col, sticky='nsew', padx=(0, 5), pady=(0, 5))

    def set_result(self, result):
        for variable, value in zip(self.values, summary_cards(result, self.metric_rows)):
            variable.set(value)


def responsive_filters(frame, pairs, reset):
    """Reflow label/control pairs without changing their variables or callbacks."""
    current = None

    def layout(event=None):
        nonlocal current
        width = event.width if event is not None else frame.winfo_width()
        unit = max(label.winfo_reqwidth() + control.winfo_reqwidth() + 18 for label, control in pairs)
        columns = max(1, min(3, width // unit))
        if columns == current:
            return
        current = columns
        for i, (label, control) in enumerate(pairs):
            row, col = divmod(i, columns)
            label.grid(row=row, column=col * 2, sticky='w', padx=(0, 3), pady=2)
            control.grid(row=row, column=col * 2 + 1, sticky='w', padx=(0, 8), pady=2)
        row, col = divmod(len(pairs), columns)
        reset.grid(row=row, column=col * 2, columnspan=2, sticky='w', pady=2)

    frame.bind('<Configure>', layout, add='+')
    layout()
