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

# Vector data manipulation

This chapter illustrates some ways in which we can manipulate vector data. We
start with an example `SpatVector` that we read from a shapefile.

```{code-cell} python
:tags: [vec1]
import numpy as np
import pandas as pd
import spat

DATA = "../../data/"
f = DATA + "lux.shp"
p = spat.vect(f)
p
```

We can plot these data in many ways. For example:

```{code-cell} python
p.plot("NAME_2");
```

## Basics

### Geometry and attributes

To extract the attributes (DataFrame) from a `SpatVector`, use:

```{code-cell} python
d = p.as_data_frame()
d.head()
```

You can also extract the geometry as a numpy array (this is rarely needed):

```{code-cell} python
g = p.geom()
g[:6]
```

Or as "well-known text":

```{code-cell} python
g = p.geom(wkt=True)
[x[:50] for x in g]
```

### Variables

You can extract a variable as you would do with a `DataFrame`:

```{code-cell} python
p["NAME_2"]
```

To subset a `SpatVector` to one or more variables, use `subset`. Note how this
is different from the above example. Above, an array with values is returned. With
the approach below you get a new `SpatVector` with only one variable.

```{code-cell} python
p.subset(cols="NAME_2")
```

You can add a new variable to a `SpatVector` just as if it were a `DataFrame`:

```{code-cell} python
rng = np.random.default_rng(0)
letters = list("abcdefghijklmnopqrstuvwxyz")
p["lets"] = rng.choice(letters, len(p))
p
```

Note that to get the number of geometries of `SpatVector` `p`, you can use
`p.nrow` or `len(p)`. You can also do `p.perim()` to get the "length" of the
spatial objects (zero for points, the length of the lines, or the perimeter of
the polygons).

```{code-cell} python
p.perim()
```

Assigning a new value to an existing variable.

```{code-cell} python
p["lets"] = rng.choice([x.upper() for x in letters], len(p))
p.values().head()
```

To get rid of a variable, remove it from the `DataFrame` with the attributes, and
use `set_values` to assign the result to the `SpatVector`.

```{code-cell} python
p = p.set_values(p.values().drop(columns="lets"))
p.names
```

### Merge

With `set_values` you can assign a table with attributes (a `DataFrame`) to a
`SpatVector`. To add attributes to a `SpatVector` that already has attributes use
`merge`. It has the same arguments as the `merge` method of a `DataFrame`.

```{code-cell} python
dfr = pd.DataFrame({
    "District": p["NAME_1"],
    "Canton": p["NAME_2"],
    "Value": rng.integers(100, 1001, len(p)),
})
dfr = dfr.sort_values("Canton")

pm = p.merge(dfr, left_on=["NAME_1", "NAME_2"], right_on=["District", "Canton"])
pm.values().head()
```

Note the new variable `Value` added to `pm`.

### Records

Selecting rows (records).

```{code-cell} python
:tags: [recs]
g = p[p["NAME_1"] == "Grevenmacher"]
g
```

You can also use the positions of the records, starting at zero. For example, use
`p[[0, 2]]` to get the first and the third record, or `p[0:5]` to get the first
five records.

## Append and aggregate

### Append

More example data. Object `z` consists of four polygons; `z2` is one of these
four polygons.

```{code-cell} python
:tags: [zzz]
z = spat.rast(p, nrows=2, ncols=2, vals=range(4), names="Zone")
# coerce SpatRaster to SpatVector polygons
z = z.as_polygons()
z
```

```{code-cell} python
z2 = z[[1]]
ax = p.plot()
z.polys(ax=ax, border="blue", lwd=5)
z2.polys(ax=ax, border="red", lwd=2, col="red");
```

To append `SpatVector` objects of the same (vector) type you can use `spat.vect`
with a list of `SpatVector` objects.

```{code-cell} python
b = spat.vect([p, z])
b.values().head()
```

```{code-cell} python
b.values().tail()
```

Note that you can append `SpatVector` objects that have different attribute
names.

### Aggregate

It is common to aggregate ("dissolve") polygons that have the same value for
an attribute of interest. In this case, if we do not care about the
second-level subdivisions of Luxembourg, we could aggregate by the first
level subdivisions.

```{code-cell} python
:tags: [agg]
pa = p.aggregate(by="NAME_1")
za = z.aggregate()
ax = za.plot(col="lightgray", border="lightgray", lwd=5)
pa.plot("NAME_1", col=["red", "green", "blue"], ax=ax, lwd=3, border="white");
```

It is also possible to aggregate polygons without dissolving the borders:

```{code-cell} python
:tags: [aggnodis]
zag = z.aggregate(dissolve=False)
zag
```

```{code-cell} python
zag.plot(col="lightgray");
```

This is a structure that is similar to what you may get for an archipelago:
multiple polygons represented as one entity (one row). Use `disagg` to
split these up into their parts.

```{code-cell} python
zd = zag.disagg()
zd
```

## Overlay

There are many different ways to "overlay" vector data. Here are some
examples.

### Erase

Erase a part of a `SpatVector`:

```{code-cell} python
:tags: [raser]
e = p.erase(z2)
e.plot();
```

### Intersect

Intersect `SpatVector` objects:

```{code-cell} python
:tags: [int]
i = p.intersect(z2)
i.plot();
```

You can also `intersect` or `crop` with a `SpatExtent` (rectangle).
The difference between `intersect` and `crop` is that with `crop` the attributes
of the second argument are not added to the output.

```{code-cell} python
:tags: [intext]
e = spat.ext(6, 6.4, 49.7, 50)
pe = p.crop(e)
ax = p.plot()
pe.polys(ax=ax, col="lightblue")
e.plot(ax=ax, border="blue", lwd=3);
```

### Union

Get the union of two `SpatVector` objects.

```{code-cell} python
u = p.union(z)
u
```

Note that there are many more polygons now: one for each unique combination
of polygons (and attributes in this case).

```{code-cell} python
:tags: [unionplot]
u["id"] = [str(i) for i in rng.permutation(len(u))]
u.plot("id", col="rainbow", legend=False);
```

### Cover

With `cover`, the parts of the first `SpatVector` that overlap with the second
`SpatVector` are replaced by the geometries (and attributes) of the second
`SpatVector`. The other parts of the first `SpatVector` do not change. If you use
argument `identity=True`, the overlapping areas are intersected instead of
replaced.

```{code-cell} python
:tags: [cov]
cov = p.cover(z[[0, 3]])
cov
```

```{code-cell} python
cov.plot();
```

### Difference

The symmetrical difference of two `SpatVector` objects (the areas that are
covered by only one of the two).

```{code-cell} python
:tags: [dif]
dif = z.symdif(p)
dif
```

```{code-cell} python
dif["id"] = ["a", "b", "c", "d"]
dif.plot("id", col="rainbow");
```

## Spatial queries

We can query polygons with points ("point-in-polygon query").

```{code-cell} python
:tags: [pts]
pts = np.array([[6.0, 50.0], [6.1, 49.9], [5.9, 49.8], [5.7, 49.7], [6.4, 49.5]])
spts = spat.vect(pts, crs=p.crs)

ax = z.plot(col="lightblue", lwd=2)
p.lines(ax=ax, col="blue", lwd=2)
spts.points(ax=ax, col="yellow", cex=5, zorder=5)
spts.text(range(len(spts)), ax=ax, col="red", cex=1.5, zorder=6);
```

`extract` is used for queries between `SpatVector` and `SpatRaster` objects,
and also for queries between `SpatVector`s. It is a method of the object with the
values that you want to extract; in this case that is the `SpatVector` with the
polygons.

```{code-cell} python
p.extract(spts)
```

```{code-cell} python
z.extract(spts)
```

The fourth point (`id.y` is 3) is not in any of the polygons. The last point is
in one of the polygons of `z`, but it is not in Luxembourg.
