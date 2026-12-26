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

# Raster data manipulation

## Introduction

In this chapter general aspects of the design of the *spat* package are
discussed, notably the structure of the main classes, and what they represent.
The use of the package is illustrated in subsequent sections. *spat* has a large
number of methods; not all of them are discussed here, and those that are
discussed are mentioned only briefly. See the
[documentation](https://rspatial.github.io/spat/) of the package for more
information on individual methods.

## Creating SpatRaster objects

A `SpatRaster` can easily be created from scratch using the function
`spat.rast`. The default settings will create a global raster data structure with
a longitude/latitude coordinate reference system and 1 by 1 degree cells. You can
change these settings by providing additional arguments such as `xmin`, `nrows`,
`ncols`, and/or `crs`, to the function. If you set the CRS, this is only to
properly define it, not to change it. To transform a `SpatRaster` to another
coordinate reference system (projection) you can use the `project` method.

Here is an example of creating a `SpatRaster` object from scratch.

```{code-cell} python
import numpy as np
import spat

# SpatRaster with the default parameters
x = spat.rast()
x
```

With some other parameters.

```{code-cell} python
x = spat.rast(ncols=36, nrows=18, xmin=-1000, xmax=1000, ymin=-100, ymax=900)
x.res
```

You can also set the spatial resolution, instead of the number of rows and
columns.

```{code-cell} python
x = spat.rast(xmin=-1000, xmax=1000, ymin=-100, ymax=900, resolution=100)
x.res
```

```{code-cell} python
x.ncol
```

To change the number of columns (this affects the resolution) you can create a new
`SpatRaster` with the same extent.

```{code-cell} python
x = spat.rast(extent=x.extent, ncols=18, nrows=x.nrow)
x.res
```

Set the coordinate reference system (CRS) (i.e., define the projection).

```{code-cell} python
x.crs = "+proj=utm +zone=48 +datum=WGS84"
x
```

The object `x` created in the examples above only consists of the raster
*geometry*, that is, we have defined the number of rows and columns, and where the
raster is located in geographic space, but there are no cell values associated
with it. Setting and accessing values is illustrated below.

First another example empty raster geometry.

```{code-cell} python
r = spat.rast(ncols=10, nrows=10)
r.ncell
```

```{code-cell} python
r.has_values
```

Use the `set_values` method.

```{code-cell} python
r = r.set_values(range(r.ncell))
```

Another example.

```{code-cell} python
rng = np.random.default_rng(0)
r = r.set_values(rng.random(r.ncell))
r.has_values
```

```{code-cell} python
r.in_memory
```

```{code-cell} python
r.values()[:10]
```

```{code-cell} python
r.plot(main="Raster with 100 cells", figsize=(8, 4));
```

Values are not lost when you change the extent. This change adjusts the
resolution, but it does not change the number of rows or columns.

```{code-cell} python
r.res
```

```{code-cell} python
r.nrow, r.ncol, r.nlyr
```

```{code-cell} python
r.extent
```

Now change the maximum x coordinate of the extent (bounding box) of the
`SpatRaster`.

```{code-cell} python
r.extent = spat.ext(-180, 0, -90, 90)
r.has_values
```

```{code-cell} python
r.res
```

While we can create a `SpatRaster` from scratch, it is more common to do so
from a file. The *spat* package can use raster files in several formats,
including GeoTiff, ESRI, ENVI, and ERDAS.

A notable feature of the *spat* package is that it can work with raster datasets
that are stored on disk and are too large to be loaded into memory (RAM). The
package can work with large files because the objects it creates from these files
only contain information about the structure of the data, such as the number of
rows and columns, the spatial extent, and the filename, but it does not attempt to
read all the cell values in memory. In computations with these objects, data is
processed in chunks. If no output filename is specified to a method, and the
output raster is too large to keep in memory, the results are written to a
temporary file.

```{code-cell} python
DATA = "../../data/"
filename = DATA + "elev.tif"
r = spat.rast(filename)
r.in_memory
```

```{code-cell} python
r.has_values
```

```{code-cell} python
r.plot(main="SpatRaster from file", figsize=(5, 4));
```

Multi-layer objects can be created in memory or from files.

Create three `SpatRaster` objects with the same geometry, and random cell values.

```{code-cell} python
r0 = spat.rast(nrows=10, ncols=10)
r1 = r0.set_values(rng.random(r0.ncell))
r2 = r0.set_values(rng.random(r0.ncell))
r3 = r0.set_values(rng.random(r0.ncell))
```

Combine three `SpatRaster`s:

```{code-cell} python
s = spat.rast([r1, r2, r3])
s
```

```{code-cell} python
s.nlyr
```

You can also create a multi-layer object from a file.

```{code-cell} python
b = spat.rast(DATA + "logo.tif")
b
```

```{code-cell} python
b.nlyr
```

Extract a single layer (the second one in this case; remember that we start
counting at zero).

```{code-cell} python
r = b[[1]]
```

## Raster algebra

Many operators and methods that allow for simple and elegant raster algebra have
been implemented for `SpatRaster` objects, including the normal algebraic
operators such as `+`, `-`, `*`, `/`, logical operators such as `>`, `>=`, `<`,
`==`, `~`, and methods like `abs`, `round`, `ceiling`, `floor`, `sqrt`, `max`,
`min`, `sum`, and `log`. Use `math` for other functions, for example
`r.math("cos")`. You can mix `SpatRaster` objects with numbers.

Create a `SpatRaster` and assign values to cells.

```{code-cell} python
r = spat.rast(ncols=10, nrows=10)
r = r.set_values(np.arange(1, r.ncell + 1))
```

Now some raster algebra.

```{code-cell} python
s = r + 10
s = s.sqrt()
s = s * r + 5
r = r.set_values(rng.random(r.ncell))
r = r.round()
r = r == 1
```

You can use `ifel` to replace values, depending on a condition: `x.ifel(yes, no)`
has the values of `yes` for the cells where `x` is true, and the values of `no`
for the other cells.

```{code-cell} python
s = r.ifel(-0.5, s)
s = (~r).ifel(5, s)
s = (s == 5).ifel(15, s)
```

If you use multiple `SpatRaster` objects, these must have the same resolution,
origin, and extent. The origin of a `SpatRaster` object is the point closest to
(0, 0) that you could get if you moved from a corner of a `SpatRaster` toward that
point in steps of the x and y resolution. If the extents are not the same, you get
an error. In that case you can first use `crop` or `extend` to make them the same.

When you use multiple multi-layer objects with different numbers of layers, the
"shorter" objects are "recycled". For example, if you multiply a 4-layer object
(a1, a2, a3, a4) with a 2-layer object (b1, b2), the result is a four-layer object
(a1*b1, a2*b2, a3*b1, a4*b2).

```{code-cell} python
r = spat.rast(ncols=5, nrows=5, vals=1)
s = spat.rast([r, r + 1])
q = spat.rast([r, r + 2, r + 4, r + 6])
x = r + s + q
x
```

Summary methods (such as `min`, `max`, `mean`, `sum`, and `median`) always return
a `SpatRaster` object. They compute a value for each cell, across the layers.

```{code-cell} python
a = r.mean(s, 10)
b = r.sum(s)
st = spat.rast([r, s, a, b])
sst = st.sum()
sst
```

Use `global_` if you want a single number summarizing the cell values of each
layer. (The name ends with an underscore because the word `global` has a special
meaning in *Python*.)

```{code-cell} python
st.global_("sum")
```

```{code-cell} python
sst.global_("sum")
```

## "High-level" methods

Several "high level" methods have been implemented for `SpatRaster` objects. "High
level" refers to functionality that you would normally find in a computer program
that supports the analysis of raster data. Here we briefly discuss some of these
methods. All these methods work for raster datasets that cannot be loaded into
memory. See the documentation for more detailed descriptions of each method.

These methods have some arguments in common. The first arguments are specific to
the method (either additional `SpatRaster` objects or other arguments), followed
by `filename`, `overwrite`, and `wopt`.

The default filename is an empty string `""`. If you do not specify a filename, the
default action is to return a `SpatRaster` object that only exists in memory.
However, if the method deems that the `SpatRaster` object to be created would be
too large to hold in memory, it is written to a temporary file instead.

The `wopt` argument is a dictionary that allows for setting additional options that
are relevant when writing values to a file, such as the file format, and the
datatype (e.g. integer or real values). For example, `wopt={"datatype": "INT2S"}`.

### Modifying a SpatRaster object

There are several methods that deal with modifying the spatial extent of
`SpatRaster` objects. The `crop` method lets you take a geographic subset of a
larger `SpatRaster` object. You can crop a `SpatRaster` by providing an extent
object or another spatial object from which an extent can be extracted (such as a
`SpatRaster` or `SpatVector`).

`trim` crops a `SpatRaster` by removing the outer rows and columns that only
contain missing values (`nan`). In contrast, `extend` adds new rows and/or columns
with missing values. The purpose of this could be to create a new `SpatRaster` with
the same extent as another, larger, `SpatRaster` such that they can be used
together in other methods.

The `merge` method lets you merge two or more `SpatRaster` objects into a single
new object. The input objects must have the same resolution and origin (such that
their cells neatly fit into a single larger raster). If this is not the case you
can first adjust one of the `SpatRaster` objects with `aggregate`/`disagg` or
`resample`.

`aggregate` and `disagg` allow for changing the resolution (cell size) of a
`SpatRaster` object. In the case of `aggregate`, you need to specify a function
determining what to do with the grouped cell values (the default is `"mean"`). It
is possible to specify different (dis)aggregation factors in the x and y direction.
`aggregate` and `disagg` are the best methods when only adjusting the cell size,
with an integer step (e.g. each side 2 times smaller or larger), but in some cases
that is not possible.

For example, you may need nearly the same cell size, while shifting the cell
centers. In those cases, the `resample` method can be used. It can do either
nearest neighbor assignments (for categorical data) or bilinear interpolation (for
numerical data). Simple linear shifts of a `SpatRaster` object can be accomplished
with the `shift` method.

With the `project` method you can transform the values of a `SpatRaster` object to
a new object with a different coordinate reference system.

Here are some simple examples.

Aggregate and disaggregate.

```{code-cell} python
r = spat.rast()
r = r.set_values(range(r.ncell))
ra = r.aggregate(20)
rd = ra.disagg(20)
```

Crop and merge example.

```{code-cell} python
r1 = r.crop(spat.ext(-50, 0, 0, 30))
r2 = r.crop(spat.ext(-10, 50, -20, 10))
m = r1.merge(r2, filename="test.tif", overwrite=True)
m.plot(figsize=(8, 4));
```

```{code-cell} python
:tags: [remove-cell]
from pathlib import Path
del m
for f in Path(".").glob("test*"):
    f.unlink()
```

`flip` lets you flip the data (reverse order) in horizontal or vertical direction
-- typically to correct for a "communication problem" between different software or
a misinterpreted file. `rotate` lets you rotate longitude/latitude rasters that
have longitudes from 0 to 360 degrees (often used by climatologists) to the
standard -180 to 180 degrees system. With `trans` you can transpose a `SpatRaster`
object (switch the rows and columns).

### Overlay

`app` (short for "apply") allows you to do a computation for a single `SpatRaster`
object by providing a function, e.g. `"sum"`.

The `lapp` (layer-apply) method can be used as an alternative to the raster algebra
discussed above.

### Classify

You can use `classify` to replace ranges of values with single values, or to
substitute (replace) single values with other values.

```{code-cell} python
r = spat.rast(ncols=3, nrows=2)
r = r.set_values(np.arange(1, r.ncell + 1))
r.as_matrix(wide=True)
```

Set all values below 4 to missing (`nan`). The function used in `app` gets an array
with the values of all layers, for one cell at a time.

```{code-cell} python
s = r.app(lambda x: np.where(x < 4, np.nan, x))
s.as_matrix(wide=True)
```

Divide the first raster by two times the square root of the second raster and add
five.

```{code-cell} python
rs = spat.rast([r, s])
w = rs.lapp(lambda x, y: x / (2 * np.sqrt(y)) + 5)
w.as_matrix(wide=True)
```

Remove from `r` all values that are missing in `w`.

```{code-cell} python
u = r.mask(w)
u.as_matrix(wide=True)
```

Identify the cell values in `u` that are the same as in `s`.

```{code-cell} python
v = u == s
v.as_matrix(wide=True)
```

Replace missing values in `w` with values of `r`.

```{code-cell} python
cvr = w.cover(r)
cvr.as_matrix(wide=True)
```

Change the values between 0 and 2 to 1, the values between 2 and 5 to 2, and the
values between 5 and 10 to 3.

```{code-cell} python
x = cvr.classify([[0, 2, 1], [2, 5, 2], [5, 10, 3]])
x.as_matrix(wide=True)
```

Substitute 2 with 40 and 3 with 50.

```{code-cell} python
y = x.subst([2, 3], [40, 50])
y.as_matrix(wide=True)
```

### Focal methods

The `focal` method computes new values based on the values in a neighborhood of
cells around a focal cell, and puts the result in the focal cell of the output
`SpatRaster`. The neighborhood is a user-defined matrix of weights and could
approximate any shape by giving some cells zero weight. It is possible to only
compute new values for cells that are missing in the input `SpatRaster` (see
argument `na_policy`).

### Distance

There are a number of distance related methods. For example, you can compute the
shortest distance to cells that are not missing, the shortest distance to any point
in a set of points, or the distance when following grid cells that can be traversed
(e.g. excluding water bodies; see `grid_dist` and `cost_dist`). `direction`
computes the direction toward (or from) the nearest cell that is not missing.
`adjacent` determines which cells are adjacent to other cells.

### Spatial configuration

Several methods examine the spatial arrangement and size of groups of cells on a
`SpatRaster`. `patches` identifies contiguous groups (clumps) of cells that are not
missing. By default, cells are considered connected when they share an edge
(`directions=4`, Rook's case); setting `directions=8` (Queen's case) also connects
cells that touch at corners. You can also treat zeros as background
(`zero_as_na=True`) or separate patches by cell value (`values=True`).

Below we select areas above 400 m in the Luxembourg elevation raster and identify
their patches.

```{code-cell} python
r = spat.rast(DATA + "elev.tif")
x = (r > 400).ifel(1, np.nan)
p = x.patches()
p8 = x.patches(directions=8)
len(p.freq()), len(p8.freq())
```

`boundaries` identifies edges, that is, transitions between cell values. By default
(`classes=False`), it marks cells at the border between missing and non-missing
cells (1 for boundary cells, 0 for interior cells). Setting `inner=False` returns
the outer boundary (the adjacent missing cells) instead, and setting `classes=True`
detects transitions between all distinct classes on a classified raster.

```{code-cell} python
import matplotlib.pyplot as plt

b = x.boundaries()
fig, axes = plt.subplots(1, 2, figsize=(9, 4))
p.plot(type="classes", main="Patches (4 directions)", legend=False, ax=axes[0])
b.plot(type="classes", main="Boundaries (inner)", ax=axes[1]);
```

`cell_size` computes the surface area of each grid cell. This is particularly
important for longitude/latitude rasters (and non-equal-area projections), where
cell area varies with latitude so cell counts are not proportional to area.
Combining `cell_size` with `zonal` sums the cell areas by zone, class, or patch. For
example, we can compute the area (in km²) of each patch in `p`:

```{code-cell} python
a = p.cell_size(unit="km")
pa = a.zonal(p, "sum")
pa.head()
```

With `as_raster=True`, `zonal` maps the patch areas back onto the raster cells,
which makes it easy to filter out small patches:

```{code-cell} python
az = a.zonal(p, "sum", as_raster=True)
big = (az >= 10).ifel(p, np.nan)
fig, axes = plt.subplots(1, 2, figsize=(9, 4))
az.plot(main="Patch area (km²)", ax=axes[0])
big.plot(type="classes", main="Patches >= 10 km²", ax=axes[1]);
```

To get the total area per class or patch directly, without creating an intermediate
`SpatRaster` with `cell_size`, you can also use `expanse` with `by_value=True`:

```{code-cell} python
p.expanse(unit="km", by_value=True).head()
```

This also works for a classified raster:

```{code-cell} python
rc = r.classify([0, 300, 400, 600])
rc.expanse(unit="km", by_value=True)
```

### Predictions

The *spat* package has two methods to make model predictions to (potentially very
large) rasters. With `predict` you use a multi-layer raster and a fitted model.
Fitted models can be of various classes, including those created with
*scikit-learn* and *statsmodels*. The method `interpolate` is similar but is for
models that use coordinates as predictor variables, for example in Kriging and
spline interpolation. See the [chapter on prediction](../pkg/9-predict.md) in the
package manual for examples.

### Vector to raster conversion

The *spat* package supports point, line, and polygon to raster conversion with the
`rasterize` method. For vector type data (points, lines, polygons), `SpatVector`
objects are used.

Point to raster conversion is often done with the purpose of analyzing the point
data. For example to count the number of distinct species (represented by point
observations) that occur in each raster cell. `rasterize` takes a `SpatRaster`
object to set the spatial extent and resolution, and a function to determine how to
summarize the points (or an attribute of each point) by cell.

Polygon to raster conversion is typically done to create a `SpatRaster` that can act
as a mask, i.e. to set to missing a set of cells of a `SpatRaster` object, or to
summarize values on a raster by zone. For example a country polygon is transferred
to a raster that is then used to set all the cells outside that country to `nan`;
whereas polygons representing administrative regions such as states can be
transferred to a raster to summarize raster values by region.

It is also possible to convert the values of a `SpatRaster` to points or polygons,
using `as_points` and `as_polygons`. Both methods only return values for cells that
are not missing.

## Summarizing methods

When used with a `SpatRaster` object, normal summary statistics methods such as
`min`, `max` and `mean` return a `SpatRaster`. You can use `global_` if, instead,
you want to obtain a summary for all cells of each layer. You can use `freq` to make
a frequency table, or to count the number of cells with a specified value. Use
`zonal` to summarize a `SpatRaster` object using zones (areas with the same integer
number) defined in another `SpatRaster` and `crosstab` to cross-tabulate two layers.

```{code-cell} python
r = spat.rast(ncols=36, nrows=18)
r = r.set_values(rng.random(r.ncell))
r.global_("mean")
```

Zonal stats, below `r` has the cells we want to summarize, `s` defines the zones, and
the last argument is the function to summarize the values of `r` for each zone in
`s`.

```{code-cell} python
s = r.set_values(np.round(rng.random(r.ncell) * 5))
r.zonal(s, "mean")
```

Count cells.

```{code-cell} python
s.freq()
```

```{code-cell} python
s.freq(value=3)
```

Cross-tabulate.

```{code-cell} python
ctb = spat.rast([r * 3, s]).crosstab()
ctb
```

## Helper methods

The cell number is an important concept in the *spat* package. Raster data can be
thought of as a matrix, but in a `SpatRaster` it is more commonly treated as a
vector. Cells are numbered from the upper left cell to the upper right cell and then
continuing on the left side of the next row, and so on until the last cell at the
lower right side of the raster. The number of the first cell is 0. There are several
helper methods to determine the column or row number from a cell and vice versa, and
to determine the cell number for x, y coordinates and vice versa.

```{code-cell} python
r = spat.rast(ncols=36, nrows=18)
r.ncol, r.nrow, r.ncell
```

```{code-cell} python
r.row_from_cell(100), r.col_from_cell(100)
```

```{code-cell} python
r.cell_from_row_col(5, 5)
```

```{code-cell} python
r.xy_from_cell(100)
```

```{code-cell} python
r.cell_from_xy(0, 0)
```

```{code-cell} python
r.col_from_x(0), r.row_from_y(0)
```

## Accessing cell values

Cell values can be accessed with several methods. Use `values` to get all values. It
returns a matrix with a row for each cell, and a column for each layer.

```{code-cell} python
r = spat.rast(DATA + "elev.tif")
v = r.values()
v[3074:3080]
```

Values can also be inspected using a (two-dimensional) matrix with the same shape as
the raster. The first index represents the row number, the second the column number.

```{code-cell} python
m = r.as_matrix(wide=True)
m[32, 34:40]
```

Use `as_array` to get a three-dimensional array (layers, rows, columns).

```{code-cell} python
r.as_array().shape
```

You can also get the value of a single cell, with its cell number or with its row and
column number.

```{code-cell} python
r[3074], r[32, 34]
```

You can read values using coordinates (xy) with the `extract` method.

```{code-cell} python
cells = r.cell_from_row_col(32, range(34, 40))
cells
```

```{code-cell} python
xy = r.xy_from_cell(cells)
xy
```

```{code-cell} python
r.extract(xy)
```

You can also extract values using `SpatVector` objects. The default approach for
extracting raster values with polygons is that a polygon has to cover the center of a
cell, for the cell to be included. However, you can use argument `weights=True` in
which case you get, apart from the cell values, the fraction of each cell that is
covered by the polygon, so that you can apply, e.g., a "50% area covered" threshold,
or compute an area-weighted average.

In the case of lines, any cell that is crossed by a line is included. For lines and
points, a cell that is only "touched" is included when it is below or to the right (or
both) of the line segment/point (except for the bottom row and right-most column).

To replace the values of some of the cells, use `set_values` with argument `cells`. As
always, that does not change `r` itself. The new object is no longer connected to the
file (because its values are now different from the values in the file).

```{code-cell} python
x = r.set_values(10, cells=[1, 2, 3])
x.values()[:5]
```

```{code-cell} python
r.in_memory, x.in_memory
```

## Coercion to other classes

You can convert a `SpatRaster` to a `DataFrame`. By default, cells with missing
values are not included.

```{code-cell} python
r.as_data_frame(xy=True).head()
```

You can create a `SpatRaster` from a *numpy* array.

```{code-cell} python
x = spat.rast(r.as_matrix(wide=True), extent=r.extent, crs=r.crs)
x
```

You can use `pickle` to save *spat* objects, or to send them to another *Python*
process. This also makes it possible to use them with packages such as *dask*. But if
you want to store data for a longer time, you should write the data to a file.
