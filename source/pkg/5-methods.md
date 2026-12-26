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

# High-level methods

Several "high level" methods have been implemented for `SpatRaster` objects. "High level"
refers to methods that you would normally find in a GIS program that supports raster data.
Here we briefly discuss some of these. See the
[documentation](https://rspatial.github.io/spat/) for more detailed descriptions.

The high-level methods have some arguments in common. The first arguments are specific to
the method (either additional `SpatRaster` objects or other arguments). These are followed
by `filename=""`, and in most cases also by `overwrite=False` and `wopt=None`.

If you do not specify a filename, the default action for the method is to return an object
that only exists in memory. However, if the method deems that the object to be created
would be too large to hold in memory it is written to a temporary file instead.

The `wopt` argument is a dictionary that allows for setting additional options that are
relevant when writing values to a file, such as the file format, and the datatype (e.g.
integer or real values). For example:

```python
r.aggregate(2, filename="agg.tif", overwrite=True,
            wopt={"datatype": "INT2S", "gdal": ["COMPRESS=DEFLATE"]})
```

## Modifying a SpatRaster object

There are several methods that deal with modifying the spatial extent of `SpatRaster`
objects. The `crop` method lets you take a geographic subset of a larger object. You can
crop a `SpatRaster` by providing an extent object or another spatial object from which an
extent can be extracted (such as another `SpatRaster` or a `SpatVector`).

`trim` crops a `SpatRaster` by removing the outer rows and columns that only contain
missing values. In contrast, `extend` adds new rows and/or columns with missing values.
The purpose of this could be to create a new `SpatRaster` with the same extent as another
larger `SpatRaster` such that they can be used together in other methods.

The `merge` method lets you merge 2 or more `SpatRaster` objects into a single new object.
The input objects must have the same resolution and origin (such that their cells neatly
fit into a single larger raster). If this is not the case you can first adjust one of the
`SpatRaster` objects with `aggregate`, `disagg`, or `resample`.

`aggregate` and `disagg` allow for changing the resolution (cell size) of a `SpatRaster`
object. In the case of `aggregate`, you need to specify a function determining what to do
with the grouped cell values (e.g. `"mean"`). It is possible to specify different
(dis)aggregation factors in the x and y direction. `aggregate` and `disagg` are the best
methods when adjusting cell size only, with an integer step (e.g. each side 2 times smaller
or larger), but in some cases that is not possible.

For example, you may need nearly the same cell size, while shifting the cell centers. In
those cases, the `resample` method can be used. It can do either nearest neighbor
assignments (for categorical data) or bilinear interpolation (for numerical data). Simple
linear shifts of a `SpatRaster` can be accomplished with the `shift` method or by assigning
to `extent`. `resample` should not be used to create a `SpatRaster` object with much larger
cells. If such adjustments need to be made then you can first use `aggregate`.

With the `project` method you can transform values of a `SpatRaster` to a new object with a
different coordinate reference system.

Here are some simple examples.

```{code-cell} python
import numpy as np
import spat

r = spat.rast(ncols=10, nrows=10, xmin=0, xmax=10, ymin=0, ymax=10)
r = r.set_values(range(r.ncell))
ra = r.aggregate(2)
r1 = r.crop(spat.ext(0, 5, 0, 5))
r2 = r.crop(spat.ext(4, 10, 4, 10))
m = r1.merge(r2, filename="test.tif", overwrite=True)
m.plot();
```

```{code-cell} python
:tags: [remove-cell]
from pathlib import Path
del m
Path("test.tif").unlink()
```

`flip` lets you flip the data (reverse order) in horizontal or vertical direction --
typically to correct for a "communication problem" between different software packages or a
misinterpreted file. `rotate` lets you rotate longitude/latitude rasters that have
longitudes from 0 to 360 degrees (often used by climatologists) to the standard -180 to 180
degrees system. With `trans` you can transpose a `SpatRaster` object (swap the rows and
columns).

## lapp

The `lapp` (for layer-apply) method can be used as an alternative to the raster algebra
discussed above. With `lapp` you can combine the layers of a `SpatRaster`. The related
method `mask` removes all values from one layer that are missing in another layer, and
`cover` combines two layers by taking the values of the first layer except where these are
missing.

## app

The `app` method allows you to do a computation across the layers of a `SpatRaster` by
providing a function (like `apply` with a `DataFrame`). It returns a `SpatRaster`. `tapp`
computes summary type layers for subsets of a `SpatRaster` (like `groupby` with a
`DataFrame`).

## classify

You can use `classify` to replace ranges of values with single values, or `subst` to
substitute (replace) single values with other values.

```{code-cell} python
r = spat.rast(ncols=3, nrows=2)
r = r.set_values(np.arange(1, r.ncell + 1))
r.as_matrix(wide=True)
```

```{code-cell} python
s = r.app(lambda x: np.where(x < 4, np.nan, x))
s.as_matrix(wide=True)
```

```{code-cell} python
t = spat.rast([r, s]).lapp(lambda x, y: x / (2 * np.sqrt(y)) + 5)
t.as_matrix(wide=True)
```

```{code-cell} python
u = r.mask(t)
u.as_matrix(wide=True)
```

```{code-cell} python
v = u == s
v.as_matrix(wide=True)
```

```{code-cell} python
w = t.cover(r)
w.as_matrix(wide=True)
```

```{code-cell} python
# from, to, becomes
rcl = [[0, 2, 1], [2, 5, 2], [5, 10, 3]]
x = w.classify(rcl)
x.as_matrix(wide=True)
```

```{code-cell} python
y = x.subst([2, 3], [40, 50])
y.as_matrix(wide=True)
```

## Focal

The `focal` method uses values in a neighborhood of cells around a focal cell, and computes
a value that is stored in the focal cell of the output `SpatRaster`. The neighborhood is a
user-defined matrix of weights and could approximate any shape by giving some cells zero
weight. It is possible to only compute new values for cells that are missing in the input
`SpatRaster`.

## Distance

There are a number of distance related methods. `distance` computes the shortest distance to
cells that are not missing, or to the geometries of a `SpatVector`. With a `SpatVector`, it
computes the distance between the geometries. `grid_dist` computes the distance when
following grid cells that can be traversed (e.g. excluding water bodies). `direction`
computes the direction towards (or from) the nearest cell that is not missing. `adjacent`
determines which cells are adjacent to other cells. You can use `cost_dist` to compute cost
distance.

## Spatial configuration

The `patches` method identifies groups of cells that are connected. `boundaries` identifies
edges, that is, transitions between cell values. `cell_size` computes the area of each grid
cell. This may be useful to, e.g. compute the area covered by a certain class on a
longitude/latitude raster.

```{code-cell} python
rng = np.random.default_rng(0)
r = spat.rast(nrows=45, ncols=90)
r = r.set_values(np.round(rng.random(r.ncell) * 3))
a = r.cell_size()
a.zonal(r, "sum")
```

## Predictions

The package has two methods to make model predictions to (potentially very large) rasters.
With `predict` you use a multi-layer raster and a fitted model. Fitted models can be of
various classes, including those from *scikit-learn* and *statsmodels*. The method
`interpolate` is similar but is for models that use coordinates as predictor variables, for
example in kriging and spline interpolation. There are examples in the
[chapter on spatial prediction](9-predict.md).

## Vector to raster conversion

The package supports point, line, and polygon to raster conversion with the `rasterize`
method of a `SpatVector`.

Point to raster conversion is often done with the purpose to analyze the point data, for
example, to count the number of distinct species (represented by point observations) that
occur in each raster cell. `rasterize` takes a `SpatRaster` object to set the spatial extent
and resolution, and a function to determine how to summarize the points (or an attribute of
each point) by cell.

Polygon to raster conversion is typically done to create a `SpatRaster` that can act as a
mask, i.e. to set to missing a set of cells of a `SpatRaster` object, or to summarize values
on a raster by zone. For example a country polygon is transferred to a raster that is then
used to set all the cells outside that country to missing; whereas polygons representing
administrative regions such as states can be transferred to a raster to summarize raster
values by region.

It is also possible to convert the values of a `SpatRaster` to points or polygons, using
`as_points` and `as_polygons`. Both methods only return values for cells that are not
missing.

## Summarize

When used with a `SpatRaster` object, summary statistics methods such as `min`, `max` and
`mean` return a `SpatRaster`. You can use `global_` if, instead, you want to obtain a summary
for all cells of each layer of a `SpatRaster` object. You can use `freq` to make a frequency
table, or to count the number of cells with a specified value. Use `zonal` to summarize a
`SpatRaster` object using zones (areas with the same integer number) defined in another
`SpatRaster` and `crosstab` to cross-tabulate the layers of a `SpatRaster`.

```{code-cell} python
r = spat.rast(ncols=36, nrows=18)
r = r.set_values(rng.random(r.ncell))
r.global_("mean")
```

```{code-cell} python
s = r.set_values(np.round(rng.random(r.ncell) * 5))
r.zonal(s, "mean")
```

```{code-cell} python
s.freq()
```

```{code-cell} python
s.freq(value=3)
```

```{code-cell} python
spat.rast([r * 3, s]).crosstab()
```
