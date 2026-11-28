"""Pure-python tests (no Django needed): python -m unittest tests.test_weather"""
import unittest
from apps.folders.weather import latest_per_station, split_reports

RAW = """TAF VIDP 280500Z 2806/2912 VRB03KT 3000 HZ
  TEMPO 2806/2809 1500 BR
  PROB30 TEMPO 2810/2812 TSRA
TAF VIDP 280200Z 2803/2909 VRB03KT 2000 HZ
  TEMPO 2803/2806 1000 BR
  PROB30 TEMPO 2807/2809 TSRA
TAF AMD VABB 280600Z 2806/2912 27010KT 4000 HZ
  BECMG 2812/2814 05008KT
"""


class WeatherTests(unittest.TestCase):
    def test_split(self):
        self.assertEqual(len(split_reports(RAW)), 3)

    def test_latest_only_and_text_untouched(self):
        out = latest_per_station(RAW)
        self.assertEqual(len(out), 2)  # one per station, no duplicated PROB/TEMPO groups
        vidp = [o for o in out if " VIDP " in o][0]
        self.assertEqual(vidp.count("PROB30"), 1)
        self.assertEqual(vidp.count("TEMPO"), 2)  # exactly as the source text
        self.assertTrue(vidp.startswith("TAF VIDP 280500Z"))

    def test_amendment_station_parsed(self):
        self.assertTrue(any(o.startswith("TAF AMD VABB") for o in latest_per_station(RAW)))


if __name__ == "__main__":
    unittest.main()
