"""Local result dashboard. No external calls or invented scores."""
import tkinter as tk
from tkinter import ttk

OUTCOMES = ('PASS', 'FAIL', 'WARN', 'NOT_RUN', 'ERROR')
SEVERITIES = ('HIGH', 'MEDIUM', 'INFO')
ALL = '전체'
COLUMNS = ('req', 'rule', 'page', 'viewport', 'outcome', 'severity', 'count')


def select_rows(rows, *, outcome=ALL, severity=ALL, page=ALL, req=ALL):
    return [row for row in rows if all(
        value == ALL or str(row[key]) == value
        for key, value in (('outcome', outcome), ('severity', severity), ('page', page), ('req', req))
    )]


class ResultDashboard(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.findings = []
        self.summary = tk.StringVar(value='진단 결과 없음')
        self.detail = tk.StringVar(value='결과를 선택하면 관측 근거가 표시됩니다.')
        ttk.Label(self, textvariable=self.summary, wraplength=780).pack(anchor='w', pady=(0, 5))
        filters = ttk.Frame(self)
        filters.pack(fill='x')
        self.filters = {}
        self.boxes = {}
        for key, label, values in (
            ('outcome', '결과', OUTCOMES), ('severity', '중요도', SEVERITIES),
            ('page', '페이지 ID', ()), ('req', '검사 종류', ()),
        ):
            ttk.Label(filters, text=label).pack(side='left', padx=(0, 3))
            variable = tk.StringVar(value=ALL)
            box = ttk.Combobox(filters, textvariable=variable, values=(ALL, *values), width=9, state='readonly')
            box.pack(side='left', padx=(0, 8))
            box.bind('<<ComboboxSelected>>', self.refresh)
            self.filters[key] = variable
            self.boxes[key] = box
        holder = ttk.Frame(self)
        holder.pack(fill='both', expand=True, pady=(5, 0))
        self.rows = ttk.Treeview(holder, columns=COLUMNS, show='headings', selectmode='browse', height=7)
        for col, title, width in zip(COLUMNS, ('REQ', '검사 규칙', '페이지', '화면', '결과', '중요도', '건수'), (55, 240, 55, 85, 85, 80, 60)):
            self.rows.heading(col, text=title)
            self.rows.column(col, width=width, minwidth=45, stretch=col == 'rule')
        self.rows.grid(row=0, column=0, sticky='nsew')
        y = ttk.Scrollbar(holder, orient='vertical', command=self.rows.yview)
        x = ttk.Scrollbar(holder, orient='horizontal', command=self.rows.xview)
        y.grid(row=0, column=1, sticky='ns')
        x.grid(row=1, column=0, sticky='ew')
        holder.rowconfigure(0, weight=1)
        holder.columnconfigure(0, weight=1)
        self.rows.configure(yscrollcommand=y.set, xscrollcommand=x.set)
        self.rows.bind('<<TreeviewSelect>>', self.show_detail)
        ttk.Label(self, textvariable=self.detail, wraplength=780, justify='left').pack(anchor='w', pady=(5, 0))

    def set_result(self, result):
        self.findings = list(result.get('findings', ())) if result else []
        for variable in self.filters.values():
            variable.set(ALL)
        self.boxes['page'].configure(values=(ALL, *sorted({str(r['page']) for r in self.findings}, key=int)))
        self.boxes['req'].configure(values=(ALL, *sorted({r['req'] for r in self.findings})))
        self.refresh()

    def refresh(self, *_):
        self.rows.delete(*self.rows.get_children())
        self.detail.set('결과를 선택하면 관측 근거가 표시됩니다.')
        selected = select_rows(self.findings, **{k: v.get() for k, v in self.filters.items()})
        for row in selected:
            self.rows.insert('', 'end', values=tuple(row[k] for k in COLUMNS))
        counts = {key: sum(r['outcome'] == key for r in self.findings) for key in OUTCOMES}
        counts_text = ' · '.join(f'{key} {counts[key]}' for key in OUTCOMES)
        self.summary.set(f'표시 {len(selected)}/{len(self.findings)}건 | {counts_text} | 종합 점수 미확정')

    def show_detail(self, *_):
        selection = self.rows.selection()
        if not selection:
            return
        req, rule, page, viewport, outcome, severity, count = self.rows.item(selection[0], 'values')
        caveat = '미측정 또는 오류이며 통과로 계산하지 않습니다.' if outcome in ('NOT_RUN', 'ERROR') else '관측된 규칙 결과이며 전체 사이트의 품질을 보증하지 않습니다.'
        self.detail.set(f'{req} · {rule} | 페이지 ID {page} | 화면 {viewport or "공통"}\n결과 {outcome} · 중요도 {severity} · 관측 건수 {count}\n{caveat}')
