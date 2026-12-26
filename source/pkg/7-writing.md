---
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  display_name: Python 3
  language: python
  name: python3
---

# Writing files

## File format

`spat` can read and write most file formats, via the GDAL library. Use the `write` method to
write a `SpatRaster` or a `SpatVector` to a file.

```{code-cell} python
import spat

DATA = "../../data/"
r = spat.rast(DATA + "logo.tif")
x = r.write("test.tif", overwrite=True)
x
```

For a `SpatRaster`, `write` returns a new `SpatRaster` that refers to the new file. You can use
additional arguments to set the data type, and to set options that are specific to the file
format.

```{code-cell} python
x = r.write("test.tif", overwrite=True, datatype="INT1U", gdal=["COMPRESS=DEFLATE"])
x.datatype
```

```{code-cell} python
v = spat.vect(DATA + "lux.shp")
v.write("test.gpkg", overwrite=True)
```

To see which file formats are available, use `spat.gdal_drivers()`.

```{code-cell} python
d = spat.gdal_drivers()
d.head()
```

To write netCDF files, use `write_cdf`. That requires the `netCDF4` package.

```{code-cell} python
:tags: [remove-cell]
from pathlib import Path
del x
for f in Path(".").glob("test.*"):
    f.unlink()
```
