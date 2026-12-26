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

# 2. The length of a coastline

*How Long Is the Coast of Britain? Statistical Self-Similarity and Fractional Dimension* is the title of a [famous paper](https://doi.org/10.1126/science.156.3775.636) by [Benoît Mandelbrot](https://en.wikipedia.org/wiki/Benoit_Mandelbrot). Mandelbrot uses data from a paper by [Lewis Fry Richardson](https://en.wikipedia.org/wiki/Lewis_Fry_Richardson) who showed that the length of a coastline changes with scale, or, more precisely, with the length (resolution) of the measuring stick (ruler) used. Mandelbrot discusses the fractal dimension *D* of such lines. *D* is 1 for a straight line, and higher for more wrinkled shapes. For the west coast of Britain, Mandelbrot reports that *D*=1.25. Here I show how to measure the length of a coastline with rulers of different lengths and how to compute a fractal dimension.

First we get a coastline for the United Kingdom from the [GADM](https://gadm.org) database. We use a simplified version, in which the nodes (coordinates) that make up the coastline are typically about 4 km apart. That is good enough for the relatively long rulers that we will use.

```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import spat

DATA = "../../data/"
uk = spat.vect(DATA + "cases/uk.gpkg")
uk.plot();
```

This is a single "multi-polygon" (it has a single geometry) with a longitude/latitude coordinate reference system.
```{code-cell} python
uk.as_data_frame()
```

Let's transform this to a planar coordinate system. That is not required, but it will speed up computations. We use the [British National Grid](https://spatialreference.org/ref/epsg/27700/) coordinate reference system, which is based on the Transverse Mercator (tmerc) projection, with units in meters.

```{code-cell} python
prj = "epsg:27700"
```

With that we can transform the coordinates of `uk` from longitude/latitude to the British National Grid.

```{code-cell} python
guk = uk.project(prj)
```

We only want the main island, so we need to separate (disaggregate) the different polygons.

```{code-cell} python
duk = guk.disagg()
len(duk)
```

We want the largest one.
```{code-cell} python
a = duk.expanse()
i = a.argmax()
a[i] / 1000000
```

```{code-cell} python
b = duk[[i]]
```

Britain has an area of about 220,000 km^2^.

```{code-cell} python
b.plot(axes=False, figsize=(5, 8));
```

On to the tricky part. The function to go around the coast with a ruler (yardstick) of a certain length.

```{code-cell} python
def measure_with_ruler(pols, stick_length):
    # some sanity checking
    if len(pols) != 1:
        raise ValueError("expected a single polygon")

    # get the coordinates of the polygon
    g = pols.crds()
    nr = len(g)

    # we start at the first point
    pts = [0]
    newpt = 0
    while True:
        # start here
        p = newpt

        # order the points
        gg = np.roll(g, -p, axis=0)

        # compute distances
        pd = spat.distance_points(gg[[0]], gg, lonlat=False)[0]

        # get the first point that is past the end of the ruler
        # this is precise enough if the nodes are much closer
        # to each other than the length of the ruler
        i = np.flatnonzero(pd > stick_length)
        if len(i) == 0:
            raise ValueError("Ruler is longer than the maximum distance found")

        # get the record number for the new point in the original order
        # (the first point in gg is point p)
        newpt = p + i[0]

        # stop if past the last point
        if newpt >= nr:
            break
        pts.append(newpt)

    # add the last (incomplete) stick.
    pts.append(0)
    # return the locations
    return g[pts]
```

Now that we have the function, life is easy. We just call it a couple of times, using rulers of different lengths (although it takes a while to run).

```{code-cell} python
rulers = np.array([25, 50, 100, 150, 200, 250])  # km
y = [measure_with_ruler(b, r * 1000) for r in rulers]
```

Object `y` is a list of matrices containing the locations where the ruler touched the coast. We can plot these on top of the map of Britain.

```{code-cell} python
fig, axes = plt.subplots(2, 3, figsize=(9, 11), layout="constrained")
for r, p, ax in zip(rulers, y, axes.flat):
    b.plot(col="lightgray", axes=False, ax=ax)
    ax.plot(p[:, 0], p[:, 1], "-", color="red", lw=2)
    ax.plot(p[:, 0], p[:, 1], "o", color="blue", ms=4)

    bar = 900000 - r * 1000
    ax.plot([525000, 525000], [900000, bar], "k.-")
    ax.text(535000, (900000 + bar) / 2, f"{r} km")
    ax.text(525000, bar - 50000, f"({len(p) - 1})", ha="center")
```

*The coastline of Britain, measured with rulers of different lengths. The number of segments is in parentheses.*

Here is the fractal (log-log) plot. Note how the axes are on the log scale, but that I used the non-transformed values for the labels.

```{code-cell} python
# number of times a ruler was used (the number of segments,
# that is, the number of points minus one)
n = np.array([len(p) for p in y]) - 1

# linear regression of the log transformed values
slope, intercept = np.polyfit(np.log(rulers), np.log(n), 1)

fig, ax = plt.subplots(figsize=(6, 6))
x = np.array([10, 400])
ax.plot(x, np.exp(intercept + slope * np.log(x)), lw=3, color="lightblue")
ax.plot(rulers, n, "o", color="red")

ax.set(xscale="log", yscale="log", xlim=(8, 400), ylim=(8, 400),
       xlabel="Ruler length (km)", ylabel="Number of segments")
tics = [10, 25, 50, 100, 200, 400]
ax.set_xticks(tics, tics)
ax.set_yticks(tics, tics)
ax.minorticks_off();
```

What does this mean? Let's try some very small rulers, from 1 mm to 10 m.

```{code-cell} python
small_rulers = np.array([0.000001, 0.00001, 0.0001, 0.001, 0.01])  # km
nprd = np.exp(intercept + slope * np.log(small_rulers))
coast = nprd * small_rulers
plt.plot(small_rulers, coast, "o", color="red")
plt.xlabel("Length of ruler (km)")
plt.ylabel("Length of coast (km)");
```

So as the ruler gets smaller, the coastline gets much longer. As the ruler approaches zero, the length of the coastline approaches infinity.

The fractal dimension *D* of the coast of Britain is the (absolute value of the) slope of the regression line.

```{code-cell} python
slope, intercept
```

Get the slope:
```{code-cell} python
-1 * slope
```

Not too far away from Mandelbrot's *D* = 1.25 for the west coast of Britain.

[Further reading](http://www.wahl.org/fe/HTML_version/link/FE4W/c4.htm).
