"""Offline GeoNames lookup avoids sending users' typed searches to a geocoder."""

from collections import defaultdict
from functools import lru_cache
import gzip
from math import cos, floor, radians
from pathlib import Path
import unicodedata

ROOT = Path(__file__).resolve().parent
# GeoNames uses both the Hawaiian ʻokina and the left single quote.
_APOSTROPHES = str.maketrans(dict.fromkeys("ʻʼ‘’", "'"))


def fold(text):
    return "".join(
        c
        for c in unicodedata.normalize("NFKD", text.casefold()).translate(_APOSTROPHES)
        if not unicodedata.combining(c)
    )


# The shared app stores the first-level US region as a postal abbreviation.
# A full state name works as well. Match multiword suffixes longest first.
_STATES = {name: code for code, name in (row.strip().split(" ", 1) for row in """
AL alabama
AK alaska
AZ arizona
AR arkansas
CA california
CO colorado
CT connecticut
DE delaware
DC district of columbia
FL florida
GA georgia
HI hawaii
ID idaho
IL illinois
IN indiana
IA iowa
KS kansas
KY kentucky
LA louisiana
ME maine
MD maryland
MA massachusetts
MI michigan
MN minnesota
MS mississippi
MO missouri
MT montana
NE nebraska
NV nevada
NH new hampshire
NJ new jersey
NM new mexico
NY new york
NC north carolina
ND north dakota
OH ohio
OK oklahoma
OR oregon
PA pennsylvania
RI rhode island
SC south carolina
SD south dakota
TN tennessee
TX texas
UT utah
VT vermont
VA virginia
WA washington
WV west virginia
WI wisconsin
WY wyoming
""".strip().splitlines())}
_STATES.update({code.lower(): code for code in _STATES.values()})
_STATES["hawai'i"] = "HI"
_SUFFIXES = sorted(_STATES, key=len, reverse=True)
_US = {"us", "usa", "united states", "united states of america"}


@lru_cache(maxsize=1)
def cities():
    # The original list remains first. Limit the inner scan to the candidate
    # prefixes of each spelling without adding duplicate matches for aliases.
    by_prefix = defaultdict(list)
    bins = defaultdict(list)
    for filename in ("cities.tsv.gz", "us-towns.tsv.gz"):
        with gzip.open(ROOT / filename, "rt", encoding="utf8") as stream:
            for line in stream:
                ident, name, ascii_name, country, region, lat, lon, zone = line.rstrip(
                    "\n"
                ).split("\t")
                place = dict(
                    id="geonames:" + ident,
                    name=name,
                    countryCode=country,
                    admin1=region,
                    lat=float(lat),
                    lon=float(lon),
                    timezone=zone or "UTC",
                )
                # Keep the original display name. Hawaiian ASCII aliases
                # also match a keyboard spelling without the ʻokina.
                alias = fold(ascii_name)
                if country == "US" and region == "HI":
                    alias = alias.replace("'", "")
                row = fold(name), alias, place
                for prefix in {row[0][:2], row[1][:2]}:
                    by_prefix[prefix].append(row)
                bins[floor(place["lat"]), floor(place["lon"])].append(place)
    return by_prefix, bins


def coordinates(lat, lon):
    lat, lon = float(lat), float(lon)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Invalid coordinates")
    return round(lat, 2), round(lon, 2)


def distance_sq(lat, lon, place):
    dx = ((place["lon"] - lon + 180) % 360 - 180) * cos(radians(lat))
    return dx * dx + (place["lat"] - lat) ** 2


def point(lat, lon):
    lat, lon = coordinates(lat, lon)
    bins = cities()[1]
    span = min(180, int(1 / max(0.005, cos(radians(lat)))) + 1)
    nearby = (
        p
        for y in range(floor(lat) - 1, floor(lat) + 2)
        for x in range(floor(lon) - span, floor(lon) + span + 1)
        for p in bins.get((y, (x + 180) % 360 - 180), ())
    )
    city = min(nearby, key=lambda p: distance_sq(lat, lon, p), default=None)
    coords = f"{lat:.2f}, {lon:.2f}"
    place = dict(id="geo:" + coords, name=coords, lat=lat, lon=lon, timezone="UTC")
    if city and distance_sq(lat, lon, city) < 0.25:
        place.update(
            name=(
                city["name"]
                if distance_sq(lat, lon, city) < 0.0025
                else "Near " + city["name"]
            ),
            countryCode=city["countryCode"],
            timezone=city["timezone"],
        )
    return place


def _named(term, count, region=None, country=None, *, exact_only=False):
    exact, prefixes = [], []
    for name, ascii_name, place in cities()[0].get(term[:2], ()):
        if country and place["countryCode"] != country:
            continue
        if region and place["admin1"] != region:
            continue
        if term in (name, ascii_name):
            exact.append(place)
            if len(exact) == count:
                break
        elif (
            not exact_only
            and len(prefixes) < count
            and (name.startswith(term) or ascii_name.startswith(term))
        ):
            prefixes.append(place)
    return (exact + prefixes)[:count]


def search(term, count):
    if any(unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp") for c in term):
        return []
    term = fold(term.strip())
    if not 2 <= len(term) <= 120 or count < 1:
        return []
    if "," in term:
        try:
            return [point(*term.split(","))]
        except (TypeError, ValueError):
            pass
        fields = [part.strip() for part in term.split(",")]
        name = fields[0]
        if len(name) < 2 or len(fields) > 3 or not fields[1]:
            return []
        if len(fields) == 3 and fields[2] not in _US:
            return []
        if fields[1] in _STATES:
            return _named(name, count, _STATES[fields[1]], "US")
        if len(fields) == 2:
            country = "US" if fields[1] in _US else fields[1].upper()
            if len(country) == 2:
                return _named(name, count, country=country)
        return []

    term = " ".join(term.split())
    found = _named(term, count)
    if term in _STATES:
        return found
    for suffix in _SUFFIXES:
        if term.endswith(" " + suffix):
            name = term[: -len(suffix) - 1]
            # A full literal name like Lake Wisconsin wins. An exact city and
            # state like Springfield GA beats the prefix Springfield Gardens.
            if len(name) < 2 or (found and _named(term, 1, exact_only=True)):
                return found
            return (
                _named(name, count, _STATES[suffix], "US", exact_only=bool(found))
                or found
            )
    return found


@lru_cache(maxsize=1)
def stations():
    with gzip.open(ROOT / "stations.tsv.gz", "rt", encoding="utf8") as stream:
        return [
            dict(id=i, lat=float(y), lon=float(x), name=n)
            for i, y, x, n in (line.rstrip("\n").split("\t") for line in stream)
        ]


def nearest_station(lat, lon):
    station = min(stations(), key=lambda p: distance_sq(lat, lon, p))
    return station if distance_sq(lat, lon, station) <= 0.2 else None
