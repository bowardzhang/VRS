import unittest

from build_countries import _from_monthly, merge_markets
from download_pzpm_acea import _scan_xlsx
from download_uk import parse_models_quarterly
from download_finland import parse_wide


def record(month, name="France"):
    return name, 2026, month, dict(total=100, bev=20, phev=5, hev=25, petrol=40, diesel=10, other=0)


class MarketMergeTests(unittest.TestCase):
    def test_campervans_only_close_a_verified_gap(self):
        rows = ("Region,Make,Fuel,2026 January,2026 February\n"
                "FI,Passenger cars total,Total,10,10\nFI,A,Total,9,10\n"
                "FI,Campervans total,Total,1,1\n")
        data = parse_wide(rows, (2026, 1), (2026, 2))
        self.assertEqual(data[2026, 1, "OTHER"], 1)
        self.assertNotIn((2026, 2, "OTHER"), data)
        self.assertEqual(sum(data.values()), 20)

    def test_overlap_preserves_national_series_and_independent_fuel_period(self):
        national = _from_monthly([(2026, m, None, 110) for m in range(1, 5)],
                                 "FR", "France", "", "", "", False)
        market, = merge_markets([national], [record(m) for m in (1, 2, 3)], {})
        self.assertEqual(market["latest_period"], "Apr 2026")
        self.assertEqual(market["fuel_reference"]["period"], "Mar 2026")
        self.assertEqual(market["ytd"], 440)
        self.assertEqual(market["total"], 330)
        self.assertEqual(market["comparison"]["gap_pct"], 10)

    def test_missing_month_cannot_make_a_quarter_or_partial_ytd(self):
        records = [record(m, "Italy") for m in (1, 3)]
        market, = merge_markets([], records, {})
        self.assertEqual(market["quarters"], [])
        self.assertNotIn("ytd", market)
        summary = {"year": 2026, "month": 3, "ytd": {"Italy": 301}}
        market, = merge_markets([], records, summary)
        self.assertEqual(market["ytd"], 301)
        self.assertEqual(market["missing_months"], ["Feb"])

    def test_polish_attachment_uses_filename_not_article_date(self):
        files = {}
        _scan_xlsx('<a href="/pl/content/download/1/2/file/Press_release_car_registrations_August_2026.xlsx">July</a>', files)
        self.assertEqual(list(files), [(2026, 8)])

    def test_uk_fuel_split_reconciles_without_non_cars(self):
        models, fuels = parse_models_quarterly(
            "BodyType,Make,GenModel,Fuel,2026 Q1\nCars,A,B,Petrol,5\n"
            "Cars,A,B,Battery electric,4\nVans,A,B,Diesel,9\n")
        self.assertEqual(models[(2026, 1, "A", "B")], 9)
        self.assertEqual(fuels[(2026, 1, "A", "B", "BEV")], 4)
        self.assertEqual(sum(fuels.values()), 9)
