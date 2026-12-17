import json
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta

from icalendar import Calendar
from generate import AREAS, build, build_feeds, calendar, dates, pattern
from county import CHANGES, LOT, VERESTI_URL, coverage

NOW = datetime.fromisoformat("2026-12-15T22:15:00+00:00")


class Tests(unittest.TestCase):
    def test_all_routes_offline(self):
        with patch("socket.getaddrinfo", side_effect=AssertionError("DNS")), patch(
                "socket.socket.connect", side_effect=AssertionError("network")):
            feeds = build_feeds(NOW)
        self.assertEqual(len(feeds), 143)
        self.assertTrue(all(f["generated_at"] == NOW.isoformat() for f in feeds.values()))
        self.assertTrue(all(f["through"] == "2027-04-14" for f in feeds.values()))

    def test_ritmic_directory(self):
        directory = coverage(AREAS)
        self.assertEqual(len(directory), 30)
        self.assertEqual({row["operator"] for row in directory}, {"Ritmic"})
        self.assertTrue(all(row["status"] == "published" for row in directory))
        self.assertCountEqual([key for row in directory for key in row["routes"]], AREAS.keys())
        self.assertNotIn("bilca", AREAS)
        self.assertNotIn("radauti-zona-1", AREAS)

    def test_county(self):
        self.assertEqual(len({r[0] for r in LOT}), 29)
        self.assertEqual(len(AREAS), 143)
        for key, area in AREAS.items():
            feed = build(key, NOW)
            actual = set(feed["labels"])
            if area["uat"] == "Suceava":
                self.assertEqual(actual, {"wet"})
            else:
                self.assertEqual(actual - {"green"}, {"black", "blue", "yellow"})
                self.assertEqual("green" in actual, area["uat"] in {"Liteni", "Salcea", "Verești"})
            self.assertTrue(all(p["scope"] == ("point" if p["bins"] == ["green"] else "door")
                                for p in feed["pickups"]))

    def test_distinct_routes(self):
        def first(slug, key):
            return next(p["date"] for p in build(slug, NOW)["pickups"] if key in p["bins"])
        self.assertEqual(first("prelipca", "black"), "2026-12-22")
        self.assertEqual(first("salcea", "black"), "2026-12-16")
        self.assertEqual(first("plopeni", "black"), "2026-12-17")
        self.assertEqual(first("mihoveni", "blue"), "2026-12-29")
        self.assertEqual(first("sfantu-ilie", "blue"), "2026-12-17")
        self.assertEqual(first("liteni", "green"), "2026-12-19")
        self.assertEqual(first("suceava-depoului", "wet"), "2026-12-21")

    def test_veresti_villages(self):
        residuals = {"bursuceni": 1, "corocaiesti": 1, "veresti": 3, "hancea": 3}
        self.assertEqual({k for k, v in AREAS.items() if v["uat"] == "Verești"}, set(residuals))
        # The local date is already Wednesday in Romania. This window includes ISO weeks 53 and 1.
        start = NOW.date() + timedelta(days=1)
        for slug, weekday in residuals.items():
            feed = build(slug, NOW)
            self.assertEqual((feed["source"], feed["point_source"]), (VERESTI_URL, VERESTI_URL))
            expected = []
            for i in range(120):
                day = start + timedelta(days=i)
                odd = day.isocalendar().week % 2
                if day.isoweekday() == weekday:
                    expected.append((str(day), "door", ["black"]))
                if day.isoweekday() == 2 and odd:
                    expected.append((str(day), "door", ["blue", "yellow"]))
                if day.isoweekday() == 4 and not odd:
                    expected.append((str(day), "point", ["green"]))
            self.assertEqual([(p["date"], p["scope"], p["bins"]) for p in feed["pickups"]], expected)

    def test_iso_week_and_adjustments(self):
        self.assertEqual([d.isoformat() for d in dates("Marți · Săptămâni impare", NOW.date())][:3],
                         ["2026-12-15", "2026-12-29", "2027-01-05"])
        changes = [dict(kind="move", date="2026-12-09", to="2026-12-17"),
                   dict(kind="cancel", date="2026-12-16"),
                   dict(kind="extra", date="2026-12-18", note="PRIVATE")]
        with patch.dict(CHANGES, {("veresti", ("black",)): changes}):
            feeds = build_feeds(NOW)
        feed = feeds["veresti"]
        self.assertEqual([(p["date"], p["change"]) for p in feed["pickups"]
                          if p["bins"] == ["black"]][:3],
                         [("2026-12-17", "move"), ("2026-12-18", "extra"), ("2026-12-23", None)])
        self.assertEqual(feeds["hancea"]["pickups"][0]["date"], "2026-12-16")
        self.assertNotIn("PRIVATE", json.dumps(feed))

    def test_separate_calendars(self):
        feed = build("veresti", NOW)
        for scope in ("door", "point"):
            ics = calendar(feed, "veresti", scope)
            events = Calendar.from_ical(ics).walk("VEVENT")
            self.assertTrue(events)
            self.assertEqual(len(events), len({e["uid"] for e in events}))
            for event in events:
                self.assertEqual(event["dtend"].dt - event["dtstart"].dt, timedelta(days=1))
                self.assertEqual("sticlă" in event["summary"], scope == "point")

    def test_unknown_schedule_fails_closed(self):
        with self.assertRaises(ValueError):
            pattern("Miercuri · doar în prima lună")
        with patch.dict(CHANGES, {("veresti", ("wet",)): []}), self.assertRaises(ValueError):
            build_feeds(NOW)
