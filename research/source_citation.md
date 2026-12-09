# Source Citation (For Final Presentation)

Last accessed: 2026-03-14

## A) Competition Page and Topic

1. CUHK Data Hack 2026 Home.
   URL: https://libguides.lib.cuhk.edu.hk/datahack/2026home
2. CUHK Data Hack 2026 Topic and Data Sources (The Green Loop Challenge).
   URL: https://libguides.lib.cuhk.edu.hk/datahack/2026-data

## B) Required / Core Data Sources

1. Open Space Database of Recycling Station, Environmental Protection Department, HKSAR.
   URL: https://data.gov.hk/en-data/dataset/hk-epd-wrrteam-recycling-station
2. Recyclable Collection Points Data, Environmental Protection Department, HKSAR.
   URL: https://data.gov.hk/en-data/dataset/hk-epd-recycteam-waste-less-recyclable-collection-points-data
3. Waste Management Facilities, Environmental Protection Department, HKSAR.
   URL: https://data.gov.hk/en-data/dataset/hk-epd-kmuteam-epdwmf/resource/b5fe1ec7-1ff8-4bbf-b586-745859c04207
4. Datasets for Solid Waste in Hong Kong, data.gov.hk search portal.
   URL: https://data.gov.hk/en-datasets/search/%20Solid%20Waste?page=1&sortBy=relevance
5. Database of Private Buildings in Hong Kong, Home Affairs Department, HKSAR.
   URL: https://data.gov.hk/en-data/dataset/hk-had-json1-db-of-private-buildings-in-hong-kong

## C) Population / Household and Housing Profile Sources

1. Households (Census and Statistics Department) and district profile entry page.
   URL: https://www.censtatd.gov.hk/en/scode500.html
2. District Profiles (Population and Households).
   URL: https://www.censtatd.gov.hk/en/map_ghs.html
3. C&SD web tables used for ingestion planning:
   - Table 110-06811: https://www.censtatd.gov.hk/en/web_table.html?id=110-06811
   - Table 130-06801: https://www.censtatd.gov.hk/en/web_table.html?id=130-06801
   - Table 130-06803: https://www.censtatd.gov.hk/en/web_table.html?id=130-06803
   - Table 130-06806: https://www.censtatd.gov.hk/en/web_table.html?id=130-06806
   - Table 130-06606: https://www.censtatd.gov.hk/en/web_table.html?id=130-06606
4. Public Rental Housing Estates API, Hong Kong Housing Authority (used as public housing location/profile source).
   URL: https://data.housingauthority.gov.hk/psi/rest/export/prh-estates
5. Home Ownership Scheme Courts API, Hong Kong Housing Authority (supplementary housing stock profile).
   URL: https://data.housingauthority.gov.hk/psi/rest/export/hos-courts

## D) Reproducibility Notes (Recommended to include in slides)

- Local standardized package path: `clean_data/step2_ready`.
- Inventory and compliance file: `data_inventory.md`.
- File-level provenance manifest: `clean_data/step2_ready/metadata/step2_manifest.csv`.
- Census table plan file: `clean_data/step2_ready/metadata/census_required_tables.csv`.
- Census ingestion result file: `clean_data/step2_ready/metadata/census_ingestion_summary.csv`.
- Census ingestion script: `analysis/step2/step2_ingest_census.py`.
