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

# Raster data

## Introduction

The *spat* package has functions for creating, reading, manipulating and
writing raster data. The package provides, among other things, general raster
data manipulation functions that can easily be used to develop more specific
functions. For example, there are functions to read a chunk of raster values
from a file or to convert cell numbers to coordinates and back. The package
also implements raster algebra and many other functions for raster data
manipulation.

## SpatRaster

A `SpatRaster` represents multi-layer (multi-variable) raster data. A
`SpatRaster` always stores a number of fundamental parameters describing its
geometry. These include the number of columns and rows, the spatial extent and
the coordinate reference system. In addition, a `SpatRaster` can store
information about the file in which the raster cell values are stored. Or, if
there is no such file, a `SpatRaster` can hold the cell values in memory.

Here we create a `SpatRaster` from scratch. Note that in most cases where real
data is analyzed, these objects are created from a file.

```{code-cell} python
import numpy as np
import spat

r = spat.rast(ncols=10, nrows=10, xmin=-150, xmax=-80, ymin=20, ymax=60)
r
```

`SpatRaster` `r` only has the geometry of a raster data set. That is, it knows
about its location, resolution, etc., but there are no values associated with
it. Let's assign some values. In this case we assign a vector of random
numbers with a length that is equal to the number of raster cells.

```{code-cell} python
rng = np.random.default_rng(0)
r = r.set_values(rng.uniform(0, 1, r.ncell))
r
```

You could also assign cell numbers (in this case overwriting the previous
values):

```{code-cell} python
r = r.set_values(range(r.ncell))
r
```

Note that `set_values` returns a new `SpatRaster`. It does not change `r` itself.
That is how it works for all methods in *spat*, and that is why we use
`r = r.set_values()`.

We can plot this object.

```{code-cell} python
:tags: [plot4-1]
ax = r.plot(figsize=(5, 4))

# add polygon and points
lon = np.array([-116.8, -114.2, -112.9, -111.9, -114.2, -115.4, -117.7])
lat = np.array([41.3, 42.9, 42.4, 39.8, 37.6, 38.3, 37.6])
idpart = np.zeros(len(lon))
pts = spat.vect(np.column_stack([lon, lat]), crs="+proj=longlat +datum=WGS84")
pols = spat.vect(np.column_stack([idpart, idpart, lon, lat]), type="polygons",
                 crs="+proj=longlat +datum=WGS84")

pts.points(ax=ax, col="red", cex=2)
pols.lines(ax=ax, col="blue", lwd=2);
```

You can create a multi-layer object by using `spat.rast` with a list of
`SpatRaster` objects.

```{code-cell} python
:tags: [plot4-2]
r2 = r * r
r3 = r.sqrt()
s = spat.rast([r, r2, r3])
s
```

```{code-cell} python
s.plot(figsize=(8, 6));
```
