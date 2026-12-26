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

# Creating SpatRaster objects

A `SpatRaster` can easily be created from scratch using the function `spat.rast`. The
default settings will create a global raster data structure with a longitude/latitude
coordinate reference system and 1 by 1 degree cells. You can change these settings by
providing additional arguments such as `xmin`, `nrows`, `ncols`, and/or `crs`, to the
function. If you set the CRS, this is only to properly define it, not to change it. To
transform a `SpatRaster` to another coordinate reference system (projection) you can use
the `project` method.

Here is an example of creating a `SpatRaster` object from scratch, with the default
geometry parameters.

```{code-cell} python
import numpy as np
import spat

x = spat.rast()
x
```

With other parameters

```{code-cell} python
x = spat.rast(ncols=36, nrows=18, xmin=-1000, xmax=1000, ymin=-100, ymax=900)
x.res
```

To get a `SpatRaster` with another spatial resolution, but with the same extent as an
existing object you can do

```{code-cell} python
x = spat.rast(extent=x.extent, resolution=100)
x.res
```

```{code-cell} python
x.ncol
```

And with another number of columns (this affects the resolution)

```{code-cell} python
x = spat.rast(extent=x.extent, ncols=18, nrows=x.nrow)
x.res
```

Set the coordinate reference system (CRS) (define the projection)

```{code-cell} python
x.crs = "+proj=utm +zone=48 +datum=WGS84"
x
```

The object `x` created in the example above only consists of a "skeleton", that is, we
have defined the number of rows and columns, and where the raster is located in
geographic space, but there are no cell-values associated with it. Setting and accessing
values is illustrated below.

```{code-cell} python
r = spat.rast(ncols=10, nrows=10)
r.ncell, r.has_values
```

Use the `set_values` method. For example

```{code-cell} python
r = r.set_values(range(r.ncell))
# or
rng = np.random.default_rng(0)
r = r.set_values(rng.random(r.ncell))

r.has_values
```

```{code-cell} python
r.values()[:10]
```

```{code-cell} python
r.plot(main="Raster with 100 cells", figsize=(7, 3.5));
```

Values are not lost when changing the extent. This change adjusts the resolution, but does
not change the number of rows or columns.

```{code-cell} python
r.has_values, r.res, r.xmax
```

```{code-cell} python
# change the maximum x coordinate of the extent (bounding box)
r.extent = spat.ext(-180, 0, -90, 90)
r.has_values, r.res, r.xmax
```

The function `spat.rast` also allows you to create a `SpatRaster` from another object,
including another `SpatRaster` (the new object has the same geometry, but no values), a
`SpatVector`, or a *numpy* array.

It is more common, however, to create a `SpatRaster` object from a file. The `spat`
package can use raster files in several formats, via the GDAL library. Supported formats
for reading include GeoTIFF, NetCDF, ESRI, ENVI, and ERDAS. Many formats supported for
reading can also be used for writing.

```{code-cell} python
DATA = "../../data/"
r = spat.rast(DATA + "meuse.tif")
r
```

```{code-cell} python
r.has_values, r.in_memory
```

```{code-cell} python
r.plot(main="SpatRaster from file");
```

Multi-layer objects can be created in memory (from `SpatRaster` objects) or from files.

```{code-cell} python
# three SpatRaster objects with the same geometry and random cell values
r0 = spat.rast(nrows=10, ncols=10)
r1 = r0.set_values(rng.random(r0.ncell))
r2 = r0.set_values(rng.random(r0.ncell))
r3 = r0.set_values(rng.random(r0.ncell))
```

Combine the three `SpatRaster` objects into a single object with three layers.

```{code-cell} python
s = spat.rast([r1, r2, r3])
s
```

```{code-cell} python
s.nlyr
```

Create a multi-layer `SpatRaster` from a file

```{code-cell} python
b = spat.rast(DATA + "logo.tif")
b
```

```{code-cell} python
b.nlyr
```

Extract a layer (the second one), with its position or with its name

```{code-cell} python
r = b[[1]]
r = b["green"]
r
```
