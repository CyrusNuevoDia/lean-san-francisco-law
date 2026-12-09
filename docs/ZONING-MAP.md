# Zoning Maps source inventory

The [publisher's Zoning Maps page](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_zoningmaps/0-0-0-339) doesn't contain a set of numbered provisions. It links to the City's [San Francisco Zoning Maps experience](https://experience.arcgis.com/experience/573d02b43b7b46e381df04b7f225da95).

The public experience points to a [City web map](https://www.arcgis.com/sharing/rest/content/items/bb8b1eed65784b909c2867c11c32f15c/data?f=pjson). That map names the layers and publishes their source URLs. The audit follows that chain and asks each linked layer how many records it has.

| Layer | Records returned December 9, 2026 |
| --- | ---: |
| Zoning use districts | 10,617 |
| Height districts | 5,292 |
| Special use districts | 145 |
| Coastal zone areas | 3 |
| Special sign districts | 13 |
| Special sign district scenic streets | 12 |
| Article 10 historic districts | 16 |
| Article 11 conservation districts | 7 |
| Map sections referenced by the Planning Code | 14 |

The eight legal map layers cover six categories. The map-section layer is a separate sheet index. These counts aren't counts of unique parcels, laws, or legal boundaries. Layers can overlap, change independently of the code's edition label, and carry scope and date limits. The inventory contains no map images, parcel data, map geometry, or third-party display assets. It doesn't change the count of downloaded text collections.

## Check or reproduce

Run `python3 tools/zoning_map.py check` to validate the committed source inventory without a network connection. To capture again, use the public endpoints printed by `python3 tools/zoning_map.py sources`. Save responses outside the repository using the filenames that command prints, then run:

```sh
python3 tools/zoning_map.py capture /path/to/official-map-metadata \
  --observed-at YYYY-MM-DD --output /tmp/sf-zoning-map.json
```

Compare the new inventory with `data/coverage/zoning-map.json`. The capture records file digests and verifies that the official experience points to the same public web map and that its layer identities match. For a property or boundary question, read the official map and the relevant Planning Code provisions.
