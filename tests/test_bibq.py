import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import bibq

SAMPLE = """
@article{smith2020, author={Smith, J.}, title={Deep Nets}, journal={Nature}, year={2020}, doi={10.1/abc}}
@inproceedings{doe2021, author="Doe, A.", title="Fast Kernels", booktitle="NeurIPS", year=2021}
@article{smith2020b, author={Smith, J.}, title={deep nets!}, journal={Nature}, year={2020}, doi={10.1/ABC}}
@misc{web, title={A Page}}
@article{broken, author={X}, title={No Year}, journal={J}}
"""

class TestBibq(unittest.TestCase):
    def setUp(self): self.e = bibq.parse(SAMPLE)
    def test_parse_count(self): self.assertEqual(len(self.e), 5)
    def test_parse_fields(self):
        self.assertEqual(self.e[0]["fields"]["journal"], "Nature")
        self.assertEqual(self.e[1]["fields"]["year"], "2021")
    def test_duplicate_doi_and_title(self):
        probs = " ".join(bibq.problems(self.e))
        self.assertIn("duplicate DOI", probs)
        self.assertIn("duplicate title", probs)
    def test_missing_year(self):
        self.assertTrue(any("broken: missing year" in p for p in bibq.problems(self.e)))
    def test_duplicate_key(self):
        e = bibq.parse("@misc{a,title={T}}\n@misc{a,title={U}}")
        self.assertTrue(any("duplicate key" in p for p in bibq.problems(e)))
    def test_dedup(self): self.assertEqual(len(bibq.dedup(self.e)), 4)
    def test_render_roundtrip(self):
        again = bibq.parse(bibq.render(self.e[0]))
        self.assertEqual(again[0]["key"], "smith2020")
    def test_stats(self):
        s = bibq.stats(self.e)
        self.assertEqual(s["by_type"]["article"], 3)
        self.assertEqual(s["by_year"]["2020"], 2)
    def test_empty(self): self.assertEqual(bibq.parse("no entries"), [])
    def test_comment_skipped(self):
        self.assertEqual(len(bibq.parse("@comment{hi}\n@misc{a,title={T}}")), 1)

if __name__ == "__main__":
    unittest.main()
