import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import server.main as main


class RealtimeProgressFrontendTest(unittest.TestCase):
    def test_index_html_uses_start_and_status_endpoints_for_progress_polling(self):
        html = main.INDEX_HTML
        self.assertIn('fetch("/run/start"', html)
        self.assertIn('fetch(`/run/status/${taskId}`)', html)
        self.assertIn('async function pollRunStatus(taskId)', html)


if __name__ == "__main__":
    unittest.main()
