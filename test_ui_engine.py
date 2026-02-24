import unittest
import os
from ui_core import ReportEngine

class TestReportEngine(unittest.TestCase):
    def setUp(self):
        self.output_file = "test_output.html"
        self.sample_data = [
            {
                'Symbol': 'SOX6',
                'GHID': 'GH11J015864',
                'GHtype': 'Enhancer',
                'Score': 400,
                'Elite': 'Elite',
                'Location': '[url=https://my.locuszoom.org/gwas/123/region/?chrom=11&start=1&end=2]chr11:1-2[/url]',
                'External Links': 'None',
                'TFBSs': 'SOX6, GATA1'
            }
        ]

    def tearDown(self):
        if os.path.exists(self.output_file):
            os.remove(self.output_file)

    def test_basic_report(self):
        # Test report without GWAS data
        success = ReportEngine.generate_report(
            self.sample_data, 
            "Test Report", 
            {"Metadata": "Info"}, 
            self.output_file
        )
        self.assertTrue(success)
        with open(self.output_file, 'r') as f:
            content = f.read()
            self.assertIn("GHID", content)
            self.assertIn("SOX6", content)
            self.assertNotIn("GWAS Hit", content) # GWAS should be hidden

    def test_gwas_enrichment(self):
        # Add GWAS data to sample
        enriched_data = [d.copy() for d in self.sample_data]
        enriched_data[0]['GWAS_Log10P'] = 8.5
        enriched_data[0]['GWAS_Lead_SNP'] = 'rs123'

        success = ReportEngine.generate_report(
            enriched_data, 
            "Annotated Report", 
            {"Metadata": "Info"}, 
            self.output_file
        )
        self.assertTrue(success)
        with open(self.output_file, 'r') as f:
            content = f.read()
            self.assertIn("GWAS Hit", content) # Now it should show
            self.assertIn("YES", content)      # Should be a hit
            self.assertIn("rs123", content)

    def test_locuszoom_strip(self):
        # Test that links are stripped if no ID provided
        success = ReportEngine.generate_report(
            self.sample_data, 
            "No LZ Report", 
            {}, 
            self.output_file,
            locuszoom_id=None
        )
        with open(self.output_file, 'r') as f:
            content = f.read()
            self.assertNotIn("my.locuszoom.org", content)
            self.assertIn("chr11:1-2", content)

if __name__ == '__main__':
    unittest.main()
