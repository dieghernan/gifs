# Project structured data

This layer generates a Dataset collection and its two child Dataset descriptions. It does not replace
or modify Chulapa's structured data or the existing author normalization plugin.

`_data/structured_data.json` holds the dataset description, source, creators,
reuse terms, keywords and CSV distribution. Publication dates are separate
from the temporal coverage of the fire records. The parts dataset records its
first publication in version 2.0.0. That release is archived in Zenodo and
the concept DOI identifies all versions.

The public page embeds the generated collection metadata instead of constructing
a second independent JSON-LD object. chulapa2 generates the page and publisher
graph. The collection embeds the complete creator Person with its stable
`#author` identifier, so no separate author entity is emitted.

`CITATION.cff` is the source for the version DOI, release date and citation.
Run `ruby scripts/citation.rb` to generate the citation section in README and
`_data/citation.json`, and to check the home page's `citation` front matter,
which chulapa2 displays. The download card reads that same JSON;
`build_croissant.py` uses it for `version`, `identifier`, `sameAs` and `citeAs`.
Before Zenodo assigns a version DOI, the citation uses the tagged GitHub
release URL. After archiving, add the DOI to both citation fields in
`CITATION.cff` and regenerate without moving the published tag. The parent Dataset
identifies the archived collection and links the concept DOI through
`isPartOf`. It groups the child datasets through `hasPart`. The children link
back to `#collection` through `isPartOf`. The context interprets `isPartOf` and
`sameAs` values as IRIs and maps the collection's `citeAs` to the Croissant term.
The standalone global Croissant descriptor uses a URL-typed literal for
its version DOI in `sameAs` so the Croissant reader can load it.
`spatialCoverage` preserves the place name España and adds a `GeoShape.box`
computed from the available GeoJSON points for each dataset. Its order is
west longitude, south latitude, east longitude, north latitude to match the
observed Google Dataset Search map behavior. The parent Dataset uses the combined extent.
Null geometries are excluded and Canary Islands coordinates remain real.
The box describes available point locations, including municipal fallbacks;
it does not represent burned perimeters or complete territorial coverage.
Run the citation generator before regenerating Croissant. Both generators
support `--check`, and CI checks both outputs before publication.

`dataset.html` embeds `_data/catalog.json`: one Dataset collection containing
the part and fire Datasets in `hasPart`. The historical `catalog.json` filename
is retained for URL compatibility; no DataCatalog object is emitted.
Standalone Croissant descriptors are served at
`/croissant/parts.json` and `/croissant/fires.json`. The global
`/croissant.json` is retained for compatibility. The older
`release.html` and `distribution.html` partials are not used by that descriptor.
The distribution shares the dataset's modification date. Review it when the
CSV changes; do not use the website build date.

`measurementTechnique` describes collection and processing. `subjectOf`
links to `METODOLOGIA.md`, and `isBasedOn.hasPart` lists the annual MITECO
sources. The description and field metadata document EGIF source priority, nullable
coordinates and unresolved matches. The development descriptor includes
part and fire resources in CSV and typed JSON; it does not reuse the
archived release DOI for the development data.

Build with `bundle exec jekyll build`, then run
`py -m unittest discover -s tests` to verify the rendered metadata against the CSV.

## Croissant

The public Dataset now embeds the generated `_data/croissant.json`, also
served as `/croissant.json`. See `scripts/README-croissant.md` for generation,
validation, immutable source URLs and the official-reader integration test.
