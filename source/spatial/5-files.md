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

# Reading and writing spatial data

## Introduction

Reading and writing spatial data is complicated by the fact that there are
many different file formats. However, there are a few formats that are most
common, and we discuss them here.

The example data used in these tutorials can be downloaded from the
[github repository](https://github.com/rspatial/tappa-web/tree/main/data) of this
website. Below, `DATA` is the folder that has these files. Change it to the
folder where you store them. With your own files, just use the filename (and the
path if the file is not in your working directory).

```{code-cell} python
from pathlib import Path
import spat

DATA = "../../data/"
```

## Vector files

The `shapefile` is the most commonly used file format for vector data. If you
are not familiar with this format, the important thing to understand is that a
[shapefile](https://en.wikipedia.org/wiki/Shapefile) is really a set of at
least three (ideally four) files with the same name but different extensions.
For shapefile `x` you *must* have, in the same directory, these files:
`x.shp`, `x.shx`, `x.dbf`, and ideally also `x.prj`.

It is easy to read and write such files.

### Reading

```{code-cell} python
filename = DATA + "lux.shp"
```

Now that we have the filename, we can use `spat.vect` to read the file.

```{code-cell} python
s = spat.vect(filename)
s
```

`spat.vect()` returns `SpatVector` objects. It is important to recognize the
difference between this type of *Python* object (`SpatVector`) and the file
("shapefile") that was used to create it. Thus, you should never say "I have
a shapefile in Python", say "I have a `SpatVector` of polygons in Python"
(and in some cases you can add "created from a shapefile"). The shapefile is
one of many file formats for vector data.

### Writing

You can write new files using the `write` method. You need to add argument
`overwrite=True` if you want to overwrite an existing file.

```{code-cell} python
outfile = "shp_test.shp"
s.write(outfile, overwrite=True)
```

To remove the file again you can use `pathlib.Path.unlink()` (be careful!).
A shapefile consists of several files; we remove all of them:

```{code-cell} python
for f in Path(".").glob("shp_test.*"):
    f.unlink()
```

## Raster files

*spat* can read and write several raster file formats.

### Reading raster data

```{code-cell} python
f = DATA + "logo.tif"
r = spat.rast(f)
r
```

Note that `r` is a `SpatRaster` of three layers ("bands"). We can subset it
to get a single layer. Here we get the second layer. Because *Python* starts
counting at zero, that is layer 1.

```{code-cell} python
r2 = r[[1]]
r2
```

The same approach holds for other raster file formats, including GeoTIFF,
NetCDF, Imagine and ESRI Grid formats.

### Writing raster data

Use `write` to write raster data. You must provide a filename. The file format
will be guessed from the filename extension. If that does not work you can
provide an argument like `filetype="GTiff"`. Note the argument `overwrite=True`
and see `help(spat.SpatRaster.write)` for more arguments, such as `datatype=` to
set a specific data type (e.g., integer).

```{code-cell} python
x = r.write("test_output.tif", overwrite=True)
x
```

```{code-cell} python
:tags: [remove-output]
Path("test_output.tif").unlink(missing_ok=True)
```
