# Spatial Data Science with Python and "spat"

Source of the *Python* tutorials for the [spat](https://github.com/rspatial/spat)
package.

This is the *Python* version of the *R* / *terra* tutorials at
<https://rspatial.org>
([source](https://github.com/rspatial/rspatial-terra-web)). The chapters are
MyST-NB markdown notebooks: `source/<section>/*.md`. They are executed with
`myst-nb` and rendered with Sphinx and the `rtheme` skin that is shared with the
terra site.

## Build

```bash
pip install -r _script/requirements.txt
python _script/build_site.py pdf     # optional: a PDF for each section (needs xelatex)
python _script/build_site.py         # the web pages
```

On Windows you can also use `build pdf` and `build`. The output is written to
`build/html/`. Links to PDFs that do not exist are removed from the index page.

Results are cached: only chapters that have changed are executed again. Use the
environment variable `SPAT_NB_EXEC` to change that: `off` (render only), `cache`
or `force`. If `spat` is not installed the default is `off`; you then get pages
without results.

A few chapters need something extra, and are rendered without results if that is
not available:

- `modis/2-download.md` needs a (free) [NASA Earthdata](https://urs.earthdata.nasa.gov/)
  account, with the credentials in `~/.netrc` or in the environment variables
  `EARTHDATA_USERNAME` and `EARTHDATA_PASSWORD`;
- `modis/3-explore.md`, `modis/4-quality.md` and `modis/5-processing.md` need the
  file that is downloaded in `modis/2-download.md`.

`spatial/9-maps.md` needs an internet connection for the background map.

## Layout

```
source/
  index.rst                 front page
  conf.py                   Sphinx configuration
  _static/                  CSS
  spatial/, analysis/, ...  one folder for each section, as in the terra site
    index.rst
    *.md                    the chapters
rtheme/                     Sphinx theme (copy of the one used for terra)
data/                       the data used in the chapters
_script/build_site.py       build script
_script/requirements.txt    Python packages that are needed
```
