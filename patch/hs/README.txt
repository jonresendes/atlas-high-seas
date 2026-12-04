High Seas data (v71). Rebuild only if the geography rules change.
1. Download into ne/: Natural Earth GeoJSON from github.com/nvkelso/natural-earth-vector (geojson/):
   ne_10m_admin_0_countries, ne_10m_geography_regions_polys, ne_10m_rivers_lake_centerlines, ne_10m_lakes,
   ne_10m_geography_regions_elevation_points, ne_50m_geography_marine_polys
2. pip download kgcpy and unzip it (gives kgcpy/kmz_int_reshape.png, the Köppen map).
3. Make geo.json from GEO in index.html (every field except s and f), fix the paths at the top of build_hs_data.py.
4. python3 build_hs_data.py  then  python3 stage2.py  → hs_data.json and hs_report.txt (one block per country, for checking by eye).
5. Turn hs_data.json into the HS_GEO line in index.html (see the High Seas section; neutral territories get no links).
test_hs.py checks qMake for every country, type and level in headless Chrome, and walks The Harbour.
Gems and metals as cargo are NOT in HS_GEO: index.html derives them at load from GEMS and METALS.
