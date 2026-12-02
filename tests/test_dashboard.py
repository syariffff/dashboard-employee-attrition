from io import BytesIO
from pathlib import Path
import unittest

import pandas as pd
from streamlit.testing.v1 import AppTest

from app import PAGES, csv_bytes
from src.data_cleaning import clean
from src.metrics import group_summary, kpis

ROOT = Path(__file__).resolve().parents[1]


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df, cls.quality = clean(pd.read_csv(ROOT / 'HR-Employee-Attrition-Dataset.csv'))

    def test_workforce_totals_and_department_export(self):
        m = kpis(self.df)
        self.assertEqual((m['total'], m['left'], m['active']), (1470, 237, 1233))
        self.assertAlmostEqual(m['rate'], 100 * 237 / 1470)
        report = pd.read_csv(BytesIO(csv_bytes(group_summary(self.df, 'Department'))))
        self.assertEqual(report.total.sum(), 1470)
        self.assertEqual(report.left.sum(), 237)
        self.assertAlmostEqual(report.loc[report.group.eq('Sales'), 'rate'].item(), 100 * 92 / 446)
        self.assertNotIn('EmployeeNumber', pd.read_csv(BytesIO(csv_bytes(self.df))).columns)
        self.assertEqual(pd.read_csv(BytesIO(csv_bytes(pd.DataFrame([m])))).left.item(), 237)

    def test_unexpected_input_and_boundaries(self):
        df, quality = clean(pd.DataFrame({'Attrition': [' yes ', 'No', 'other', 'Yes', 'No', 'Yes'],
                                          'Age': [24, 25, 40, 'bad', 34, -3],
                                          'YearsAtCompany': [0, 3, 4, 7, 6, 11],
                                          'Name': ['private'] * 6}))
        self.assertEqual(quality['invalid_outcomes'], 1)
        self.assertEqual(df.Age.isna().sum(), 2)
        self.assertEqual(df.YearsAtCompanyGroup.astype(str).tolist(), ['<1', '1–3', '7–10', '4–6', '11+'])
        self.assertNotIn('Name', df)
        self.assertTrue(clean(pd.DataFrame({'Age': [34]}))[0].empty)

    def test_pages_combined_filters_and_reset(self):
        app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=30).run()
        self.assertFalse(app.exception)
        app.multiselect(key='filter_Department').set_value(['Sales'])
        app.multiselect(key='filter_OverTime').set_value(['Yes'])
        app.slider(key='filter_age_range').set_value((18, 34)).run()
        n = len(self.df.query("Department == 'Sales' and OverTime == 'Yes' and 18 <= Age <= 34"))
        for page in PAGES:
            app.radio[0].set_value(page).run()
            self.assertFalse(app.exception, page)
            self.assertTrue(any(f'{n:,} of 1,470' in item.value for item in app.markdown), page)
            self.assertEqual(len(app.get('download_button')), 3)
            if page != 'HR Insights':
                self.assertTrue(app.get('plotly_chart'), page)
        app.multiselect(key='filter_JobRole').set_value(['Research Director']).run()
        self.assertFalse(app.exception)
        self.assertTrue(any('No records match' in item.value for item in app.warning))
        app.button(key='filter_reset').click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any('1,470 of 1,470' in item.value for item in app.markdown))
        app.multiselect(key='filter_Attrition').set_value(['Yes']).run()
        self.assertFalse(app.exception)
        self.assertTrue(any('237 of 1,470' in item.value for item in app.markdown))
