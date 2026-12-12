# Mapping the Middle Passage — GIS final project

Quarto website with an exploratory and spatial analysis of the Trans-Atlantic Slave Trade Database (SlaveVoyages, 2020 release).

## Build

```sh
Rscript scripts/01_convert_sav.R   
quarto render                     
quarto preview                    
```

Requires Quarto ≥ 1.4, Python 3 with pandas, numpy, scipy, plotly, folium, jupyter; R with `haven` for the conversion step.

## Layout

- `index.qmd`, `data.qmd`, `eda.qmd`, `maps.qmd`, `spatial.qmd`, `conclusion.qmd`: site pages
- `_common.py`: data loading, cleaning, geocoding helpers
- `data/raw/`: original downloads from https://legacy.slavevoyages.org/voyage/downloads
- `data/gazetteer.csv`: hand-built approximate coordinates for ports and regions
- `_site/`: rendered website (open `_site/index.html`, or publish with `quarto publish gh-pages`)