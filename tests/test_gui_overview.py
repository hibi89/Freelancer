import os
import tkinter as tk
import unittest
from ax_web_inspector.gui_overview import OverviewCards, summary_cards


def metric_rows(run):
    return [('LCP', run.get('value'), 'ms', 2500), ('CLS', None, 'unitless', 0.1)]


def sample():
    return dict(package='PREMIUM', mode='SCOPED_BROWSER_PARTIAL',
                coverage=dict(received=1, requested=2), findings=[{}, {}, {}],
                lighthouse_runs=[{'value': 0}, {'value': None}],
                score_readiness=dict(status='MEASURED_CANDIDATE', score=87.5))


class SummaryTests(unittest.TestCase):
    def test_no_result_and_actual_counts(self):
        self.assertEqual(summary_cards(None, metric_rows), ('—', '—', '—', '—'))
        self.assertEqual(summary_cards(sample(), metric_rows), ('1 / 2', '3', '1 / 4', '87.50 / 100'))

    def test_package_and_missing_evidence(self):
        result = sample()
        for package in ('STANDARD', 'DELUXE'):
            row = summary_cards(dict(result, package=package), metric_rows)
            self.assertEqual(row[3], 'PREMIUM 전용')
            if package == 'STANDARD':
                self.assertEqual(row[2], '해당 없음')
        self.assertEqual(summary_cards(dict(result, mode='SYNTHETIC_ONLY'), metric_rows)[3], '미산정')
        for value in (True, float('nan'), -1, 101, None):
            self.assertEqual(summary_cards(dict(result, score_readiness=dict(status='MEASURED_CANDIDATE', score=value)), metric_rows)[3], '미산정')
        self.assertEqual(summary_cards(dict(result, coverage=None, lighthouse_runs=[]), metric_rows)[:3], ('미기록', '3', '미측정'))
        self.assertEqual(summary_cards(dict(result, score_readiness=dict(status='INCOMPLETE', score=87.5)), metric_rows)[3], '미산정')

    @unittest.skipUnless(os.environ.get('DISPLAY') or os.name == 'nt', 'display unavailable')
    def test_real_cards_resize_and_clear(self):
        root = tk.Tk()
        try:
            cards = OverviewCards(root, metric_rows)
            cards.pack(fill='x')
            cards.set_result(sample())
            for width, columns in ((1000, 4), (580, 2), (1000, 4)):
                root.geometry(f'{width}x400'); root.update()
                self.assertEqual(cards.columns, columns)
                self.assertTrue(all(card.winfo_ismapped() for card in cards.cards))
                self.assertTrue(all(card.winfo_x() + card.winfo_width() <= cards.winfo_width() for card in cards.cards))
            self.assertEqual(cards.values[3].get(), '87.50 / 100')
            cards.set_result(None)
            self.assertEqual([v.get() for v in cards.values], ['—'] * 4)
        finally:
            root.destroy()

    @unittest.skipUnless(os.environ.get('DISPLAY') or os.name == 'nt', 'display unavailable')
    def test_filter_controls_reflow_without_losing_values(self):
        from tkinter import ttk
        from ax_web_inspector.gui_overview import responsive_filters
        root = tk.Tk()
        try:
            frame = ttk.Frame(root); frame.pack(fill='x')
            pairs = [(ttk.Label(frame, text='검사 종류'), ttk.Combobox(frame, width=10, values=('전체', 'R05'), state='readonly')) for _ in range(5)]
            for _, box in pairs:
                box.set('R05')
            reset = ttk.Button(frame, text='필터 초기화')
            responsive_filters(frame, pairs, reset)
            for width in (1000, 400, 1000):
                root.geometry(f'{width}x400'); root.update()
                for label, box in pairs:
                    self.assertEqual(box.get(), 'R05')
                    self.assertTrue(label.winfo_ismapped() and box.winfo_ismapped())
                    self.assertLessEqual(box.winfo_x() + box.winfo_width(), frame.winfo_width())
                self.assertTrue(reset.winfo_ismapped())
        finally:
            root.destroy()
