import tempfile
import unittest
from pathlib import Path

from src.data import InvalidData, load_csv
from src.prepare_data import extract_nvda

HEADER = "date,open,high,low,close,volume,Name\n"


class PreparationTests(unittest.TestCase):
    def test_filters_nvda_without_mutating_source(self):
        with tempfile.TemporaryDirectory() as folder:
            source, output = Path(folder) / "source.csv", Path(folder) / "data/nvda.csv"
            content = HEADER + "2025-01-02,10,12,9,11,12,AAPL\n2025-01-02,20,22,19,21,23,NVDA\n"
            source.write_text(content)
            original = source.read_bytes()
            report = extract_nvda(source, output)
            self.assertEqual(source.read_bytes(), original)
            self.assertEqual(report["source_rows"], 2)
            self.assertEqual(report["rows"], 1)
            self.assertEqual(load_csv(output)[0]["close"], 21)

    def test_unsafe_extraction_preserves_existing_output(self):
        with tempfile.TemporaryDirectory() as folder:
            source, output = Path(folder) / "source.csv", Path(folder) / "nvda.csv"
            output.write_text("previous valid artifact")
            for body in ("2025-01-02,20,22,19,21,-1,NVDA\n",
                         "2025-01-02,20,22,19,21,1,AAPL\n"):
                source.write_text(HEADER + body)
                with self.assertRaises(InvalidData):
                    extract_nvda(source, output)
                self.assertEqual(output.read_text(), "previous valid artifact")

    def test_source_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.csv"
            source.write_text(HEADER)
            with self.assertRaises(InvalidData):
                extract_nvda(source, source)

    def test_snapshot_cutoff_and_empty_or_invalid_cutoff(self):
        with tempfile.TemporaryDirectory() as folder:
            source, output = Path(folder) / "source.csv", Path(folder) / "nvda.csv"
            source.write_text(HEADER + "2025-01-02,20,22,19,21,23,NVDA\n"
                              + "2025-01-03,21,23,20,22,24,NVDA\n")
            report = extract_nvda(source, output, "2025-01-02")
            self.assertEqual(report["rows"], 1)
            self.assertEqual(report["available_nvda_rows"], 2)
            self.assertEqual(load_csv(output)[-1]["date"], "2025-01-02")
            for cutoff in ("2025-01-01", "bad", "20250102"):
                with self.assertRaises(InvalidData):
                    extract_nvda(source, output, cutoff)


if __name__ == "__main__":
    unittest.main()
