"""Phase 0 database migration and report round-trip through the desktop services."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from src.application.contracts.simulation import ReportExport, SimulationRequest
from src.application.services.regimen_input import editor_item
from src.application.services.reports import export_report, restore_inputs
from src.application.workflows.simulation_workflow import execute, preflight
from src.infrastructure.persistence.connection import connect


class BaselineRoundTrip(unittest.TestCase):
    def test_unversioned_database_survives_report_export_and_reopen(self):
        with TemporaryDirectory() as folder:
            database = Path(folder) / 'research.sqlite'
            archive = Path(folder) / 'report.json'
            with closing(sqlite3.connect(database)) as old, old:
                old.execute('CREATE TABLE briefs (id INTEGER PRIMARY KEY, content TEXT, edited TEXT)')
                old.execute("INSERT INTO briefs VALUES (1, 'legacy research note', '2026-01-01')")
            with patch('src.infrastructure.persistence.connection.research_database', return_value=database):
                rows = [editor_item({'name': name}, 'oral') for name in ('雌二醇', '比卡鲁胺')]
                check = preflight(rows, {}, None)
                self.assertFalse(check['blocked'])
                request = SimulationRequest(dict(rows=rows, context={}, task=None), check, online=False)
                result = execute(request)
                self.assertFalse(result.report['curves'])
                self.assertIsNone(export_report(ReportExport(str(archive), result.report)))
                restored, context, task = restore_inputs(json.loads(archive.read_text(encoding='utf-8')))
                self.assertEqual([r['compound_id'] for r in restored], ['estradiol', 'bicalutamide'])
                self.assertEqual(context, {})
                self.assertIsNone(task)
                with closing(connect()) as reopened:
                    self.assertEqual(reopened.execute('PRAGMA user_version').fetchone(), (1,))
                    self.assertEqual(reopened.execute('SELECT content FROM briefs WHERE id=1').fetchone(),
                                     ('legacy research note',))
                    self.assertEqual(reopened.execute('SELECT path FROM report_files').fetchone(),
                                     (str(archive.resolve()),))
