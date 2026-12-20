The two MIT-licensed app forks use same-origin GET routes at `/services/weather/{weather,places,places/reverse,history}`. Weather returns metric values and UTC timestamps with provider, forecast issue time, observation or forecast origin, expiry and alert status. Unreported values are null. Daily ranges summarize the provider's published time samples. The server identifies itself to providers as WebOS-Weather with the public project URL. Location coordinates are rounded to hundredths of a degree before upstream requests and in-memory caching.

Point forecasts and recent station observations in NWS coverage use [NWS](https://www.weather.gov/documentation/services-web-api). Elsewhere the point forecast is [MET Norway Locationforecast](https://api.met.no/weatherapi/locationforecast/2.0/documentation), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Weather alerts require a fresh NWS active-alert response and an unexpired warning. Maps' large model fields and tiles go directly to their respective sources.

Place lookup uses locally indexed GeoNames cities, with attribution in GeoNames-LICENSE.txt. Historical temperatures and precipitation are actual [NCEI Daily Summaries](https://www.ncei.noaa.gov/access/services/data/v1) for a nearby reference station. The station index contains GSN, WMO and US WBAN entries from [GHCN-Daily station metadata](https://www.ncei.noaa.gov/pub/data/ghcn/daily/ghcnd-stations.txt). Missing years or lack of station coverage are left empty.

## Smaller US cities and towns

The main GeoNames cities15000 index keeps its existing IDs and result order.
The US supplement uses the cities1000 data under the same CC BY 4.0 license.
Search and nearby-place labels work locally on the WebOS host, so a typed name
does not need to go to an external geocoding provider. Search accepts a city,
a US state name or postal abbreviation after a city, and the optional US suffix.
The result limit applies after the region filter. For example, both Cedartown, GA
and Cedartown, Georgia find GeoNames 4186955. Type coordinates for an unlisted area.

The 20 December 2026 import used
[GeoNames cities1000](https://download.geonames.org/export/dump/cities1000.zip)
with SHA-256 `9f8bfd70589983cd888d93e52d2847afed40d2e7a8e711b7958368df7a3b73cc`.
To refresh, run `python3 scripts/extract_weather_towns.py /path/to/cities1000.zip`
from the repo root. It filters US rows, drops IDs already in the main index,
excludes duplicate notices and web links in either name column, selects
the same eight fields, and orders the remaining rows by population and ID.
Record the new archive digest and run `python3 tests/test_weather_places.py`
in the backend environment. Only the compressed runtime data ships with the service.

This import omits the duplicate notice stored under GeoNames 7259466.
The original Redford, Michigan record 5006917 remains in the main index.
The corrected supplement contains 13,941 records. Search keeps original
display names and accepts Hawaiian names with or without the ʻokina, such
as ‘Aiea and Aiea. Hawaiʻi is a supported state qualifier. Islands without a
city record, including Oʻahu, have no independent result in these city lists.
