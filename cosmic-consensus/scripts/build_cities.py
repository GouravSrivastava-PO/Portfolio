"""Builds frontend/cities.json.gz from the GeoNames cities15000 list bundled in geonamescache.

GeoNames data is CC BY 4.0 (https://www.geonames.org). Row: [name, country, lat, lon, zone, population].
"""
import gzip, json, os
import geonamescache

gc = geonamescache.GeonamesCache()
countries = {k: v["name"] for k, v in gc.get_countries().items()}
p = os.path.join(os.path.dirname(geonamescache.__file__), "data", "cities15000.json")
rows = []
for c in json.load(open(p, encoding="utf-8")).values():
    rows.append([c["name"], countries.get(c["countrycode"], c["countrycode"]), round(c["latitude"], 4),
                 round(c["longitude"], 4), c["timezone"], c["population"]])
rows.sort(key=lambda r: -r[5])
out = os.path.join(os.path.dirname(__file__), "..", "frontend", "cities.json.gz")
with gzip.GzipFile(out, "wb", mtime=0) as fh:
    fh.write(json.dumps({"source": "GeoNames cities15000, CC BY 4.0", "rows": rows},
                        separators=(",", ":"), ensure_ascii=False).encode())
print(len(rows), os.path.getsize(out))
