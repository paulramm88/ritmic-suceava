"""Build read-only public household feeds for Ritmic in Suceava county."""
from html import escape
from county import areas, coverage, export_rules, CHANGES, GLASS, VERESTI_SERVICES
import json
import re
import unicodedata
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from icalendar import Calendar, Event

ZONE = ZoneInfo("Europe/Bucharest")
AREAS = areas()
DAYS = ("luni", "marti", "miercuri", "joi", "vineri", "sambata", "duminica")
BINS = {"black": "Neagră · reziduale", "blue": "Albastră · hârtie și carton",
        "yellow": "Galbenă · plastic și metal", "green": "Verde · sticlă la punct",
        "wet": "Deșeuri menajere · fracția umedă"}
HORIZON = 120


def normalized(text):
    return "".join(c for c in unicodedata.normalize("NFD", text.lower().strip())
                   if not unicodedata.combining(c))


def pattern(body):
    """Only expand weekday rules supported by the public calendar."""
    period, _, note = normalized(body).partition("·")
    period, note = period.strip(), note.strip()
    parity = {"saptamani impare": 1, "saptamani pare": 0}.get(note)
    if note and parity is None and not re.fullmatch(r"(pubela|containerul|sacul) [a-z-]+", note):
        raise ValueError("Regulă de colectare necunoscută")
    if period == "zilnic":
        return set(range(7)), parity
    span = re.split(r"\s*[-–—]\s*", period)
    if len(span) == 2:
        first, last = map(DAYS.index, span)
        return {(first + i) % 7 for i in range((last - first) % 7 + 1)}, parity
    return {DAYS.index(d) for d in re.split(r"\s*,\s*|\s+si\s+", period)}, parity


def dates(body, start, changes=()):
    weekdays, parity = pattern(body)
    end = start + timedelta(days=HORIZON)
    result = {day: None for i in range(HORIZON)
              if (day := start + timedelta(days=i)).weekday() in weekdays
              and (parity is None or day.isocalendar().week % 2 == parity)}
    # Remove all original dates first so that moves can cross each other.
    for change in changes:
        if change["kind"] not in ("move", "extra", "cancel"):
            raise ValueError("Modificare necunoscută")
        if change["kind"] != "extra":
            result.pop(date.fromisoformat(change["date"]), None)
    for change in changes:
        if change["kind"] == "cancel":
            continue
        moved = change["kind"] == "move"
        day = date.fromisoformat(change["to" if moved else "date"])
        if start <= day < end:
            result[day] = "move" if moved else "extra"
    return result


def build(slug, now):
    area = AREAS[slug]
    village = area["name"]
    start = now.astimezone(ZONE).date()
    pickups = []
    for body, bins in area["rules"]:
        if not bins or not set(bins) <= BINS.keys():
            raise ValueError("Recipient necunoscut")
        scope = "point" if bins == ["green"] else "door"
        changes = CHANGES.get((slug, tuple(bins)), ())
        for day, change in dates(body, start, changes).items():
            pickups.append({"date": day.isoformat(), "scope": scope, "bins": bins,
                            "change": change})
    pickups.sort(key=lambda p: (p["date"], p["scope"], p["bins"]))
    if not any(p["scope"] == "door" for p in pickups):
        raise ValueError(f"Programul lipsește pentru {village}")
    return {"version": 1, "village": village, "timezone": ZONE.key,
            "generated_at": now.astimezone(UTC).isoformat(timespec="seconds"),
            "through": (start + timedelta(days=HORIZON - 1)).isoformat(),
            "operator": area["operator"], "lot": area["lot"],
            "uat": area["uat"], "id": slug, "source": area["source"],
            "point_source": GLASS.get(area["uat"], (None, area["source"]))[1]
                if any(p["scope"] == "point" for p in pickups) else None,
            "labels": {b: label for b, label in BINS.items() if any(b in p["bins"] for p in pickups)},
            "pickups": pickups}


def calendar(feed, slug, scope):
    cal = Calendar()
    cal.add("prodid", "-//Ritmic Suceava//Colectare//RO")
    cal.add("version", "2.0")
    cal.add("x-wr-calname", f"Ritmic · {feed['village']} · " +
            ("Gospodării" if scope == "door" else "Puncte de colectare"))
    for pickup in feed["pickups"]:
        if pickup["scope"] != scope:
            continue
        day = date.fromisoformat(pickup["date"])
        event = Event()
        key = "-".join(pickup["bins"])
        event.add("uid", f"{slug}-{scope}-{day}-{key}@paulramm88.github.io")
        event.add("dtstamp", datetime.fromisoformat(feed["generated_at"]))
        event.add("dtstart", day)
        event.add("dtend", day + timedelta(days=1))
        event.add("location", feed["village"])
        event.add("transp", "TRANSPARENT")
        event.add("summary", " / ".join(BINS[b] for b in pickup["bins"]))
        if pickup["change"]:
            event.add("description", "Ridicare mutată" if pickup["change"] == "move"
                      else "Ridicare suplimentară")
        cal.add_component(event)
    return cal.to_ical()


def veresti_schedule(now):
    """Derive the civic app's household rows from the same rules as the HA feeds."""
    def row(body, changes):
        dates(body, now.astimezone(ZONE).date(), changes)
        return {"body": body, "changes": [
            {key: change[key] for key in (("kind", "date", "to") if change["kind"] == "move"
                                         else ("kind", "date"))} for change in changes]}

    programs = {}
    glass = {}
    for slug, area in AREAS.items():
        if area["uat"] != "Verești":
            continue
        for body, bins in area["rules"]:
            entry = row(body, CHANGES.get((slug, tuple(bins)), ()))
            if bins == ["green"]:
                glass[slug] = entry
            else:
                suffix = {("black",): "rez", ("blue", "yellow"): "rec"}[tuple(bins)]
                programs[f"{slug}-{suffix}"] = entry
    if set(glass) != {"veresti", "hancea", "corocaiesti", "bursuceni"} or len(programs) != 8:
        raise ValueError("Grafic incomplet pentru Verești")
    if all(value == glass["veresti"] for value in glass.values()):
        programs["glass"] = glass["veresti"]
    else:
        programs.update({f"{slug}-glass": entry for slug, entry in glass.items()})
    for key, service in VERESTI_SERVICES.items():
        if key == "campaign":
            if service["changes"] or not service["body"].strip() or len(service["body"]) > 1500:
                raise ValueError("Descriere invalidă pentru campanii")
            programs[key] = {"body": service["body"], "changes": []}
        else:
            programs[key] = row(service["body"], service["changes"])
    return {"version": 1, "generated_at": now.astimezone(UTC).isoformat(timespec="seconds"),
            "programs": programs}


def write_feeds(feeds, now, target):
    target.mkdir(parents=True, exist_ok=True)
    (target / "veresti-colectare.json").write_text(
        json.dumps(veresti_schedule(now), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (target / "ritmic-rules.json").write_text(
        json.dumps(export_rules(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    links = []
    catalog = []
    for slug, feed in feeds.items():
        feed = {**feed, "operator": "Ritmic", "lot": AREAS[slug]["lot"]}
        (target / f"{slug}.json").write_text(json.dumps(feed, ensure_ascii=False, indent=2)
                                             + "\n", encoding="utf-8")
        (target / f"{slug}.ics").write_bytes(calendar(feed, slug, "door"))
        point = target / f"{slug}-punct.ics"
        glass = "—"
        if feed["point_source"]:
            point.write_bytes(calendar(feed, slug, "point"))
            glass = f'<a href="v1/{slug}-punct.ics">Sticlă</a>'
        else:
            point.unlink(missing_ok=True)
        name, uat = feed["village"], feed["uat"]
        catalog.append({"operator": "Ritmic", "lot": feed["lot"],
                        "id": slug, "name": name, "uat": uat, "bins": list(feed["labels"]),
                        "source": feed["source"], "point_source": feed["point_source"]})
        description = "Fracție umedă" if uat == "Suceava" else "La poartă"
        label = name if name == uat or uat == "Suceava" else f"{name} · {uat}"
        links.append(f'<tr data-uat="{escape(uat)}"><th scope="row">{escape(label)}</th>'
                     f'<td><a href="v1/{slug}.ics">{description}</a></td><td>{glass}</td>'
                     f'<td><a href="v1/{slug}.json">JSON</a></td></tr>')
    (target / "coverage.json").write_text(
        json.dumps(coverage(AREAS), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (target / "index.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2)
                                       + "\n", encoding="utf-8")
    options = "".join(f'<option>{escape(uat)}</option>' for uat in
                      dict.fromkeys(entry["uat"] for entry in catalog))
    page = Path("index.html").read_text(encoding="utf-8")
    page = page.replace("<!-- options -->", options).replace("<!-- feeds -->", "\n".join(links)).replace(
        "<!-- updated -->", now.astimezone(ZONE).strftime("%d.%m.%Y, %H:%M"))
    (target.parent / "index.html").write_text(page, encoding="utf-8")


def build_feeds(now):
    for slug, bins in CHANGES:
        if slug not in AREAS or not any(tuple(group) == bins for _, group in AREAS[slug]["rules"]):
            raise ValueError(f"Traseu sau recipiente necunoscute: {slug} {bins}")
    return {slug: build(slug, now) for slug in AREAS}


def generate():
    now = datetime.now(UTC)
    feeds = build_feeds(now)
    write_feeds(feeds, now, Path("public/v1"))


if __name__ == "__main__":
    generate()
