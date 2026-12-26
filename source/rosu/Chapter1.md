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

# The length of a coastline

This page accompanies Chapter 1 of [O'Sullivan and Unwin (2010)](https://www.wiley.com/en-us/Geographic+Information+Analysis%2C+2nd+Edition-p-9780470288573).
There is only one numerical example in this chapter, and it is a complicated one. I reproduce it here anyway; perhaps you can revisit it when you reach the end of the book (and you will be amazed to see how much you have learned!).

On page 13 the fractional dimension of a part of the New Zealand coastline is computed. First we get a high spatial resolution (30 m) coastline.

The data for all chapters are in the folder "rosu" of the [data for these tutorials](../spatial/5-files.md).

```{code-cell} python
import numpy as np
import matplotlib.pyplot as plt
import spat

DATA = "../../data/"
coast = spat.vect(DATA + "rosu/nz_coastline.gpkg")
coast
```

```{code-cell} python
coast.plot(figsize=(4, 7));
```

To speed up the distance computations, we transform the CRS from longitude/latitude to a planar system.

```{code-cell} python
prj = "+proj=tmerc +lat_0=0 +lon_0=173 +k=0.9996 +x_0=1600000 +y_0=10000000 +datum=WGS84 +units=m"
mcoast = coast.project(prj)
mcoast
```

On to the tricky part. A function to follow the coast with a yardstick of a certain length (in km).

Argument `x` is a matrix with two columns (x and y coordinates).

```{code-cell} python
def stickpoints(x, sticklength):
    sticklength = sticklength * 1000
    pt = 0
    pts = [pt]
    while True:
        d = np.sqrt(((x[pt:] - x[pt])**2).sum(axis=1))
        i = np.flatnonzero(d > sticklength)

        # if we cannot find a point further than the yardstick we
        # break out of the loop
        if len(i) == 0:
            break

        # the first point further than the yardstick
        pt = pt + i[0]
        pts.append(pt)
    return pts
```

With this function we can compute the length of the coastline with yardsticks of different lengths.

```{code-cell} python
# get the x and y coordinates of the nodes
g = mcoast.crds()
# reverse the order (to start at the top rather than at the bottom)
g = g[::-1]

# three yardstick lengths
sticks = np.array([50, 25, 10])  # km
y = [stickpoints(g, s) for s in sticks]
```

Object `y` has the indices of `g` where the stick reached the coastline.
We can now make plots as in Figure 1.1. First the first three panels.

```{code-cell} python
# the number of sticks used. The last one is not a full stick length
n = np.array([len(i) for i in y])

fig, axes = plt.subplots(1, 3, figsize=(10, 6), layout="constrained")
for i, ax in enumerate(axes):
    mcoast.plot(ax=ax)
    stops = g[y[i]]
    ax.plot(stops[:, 0], stops[:, 1], "o-", color="red", lw=2)
    ax.set_title(f"{n[i]} x {sticks[i]} = {n[i] * sticks[i]} km")
```

The fractal (log-log) plot.

```{code-cell} python
slope, intercept = np.polyfit(np.log(sticks), np.log(n), 1)

fig, ax = plt.subplots(figsize=(5, 5))
ax.loglog(sticks, n, "o", color="red")
ax.plot(sticks, np.exp(intercept + slope * np.log(sticks)), color="blue")
ax.set_xticks(sticks, sticks)
ax.set_yticks(n, n)
ax.minorticks_off()
ax.set_xlabel("stick length")
ax.set_ylabel("number of measures")
ax.text(20, 40, f"log N = {slope:.3f} log L + {intercept:.3f}");
```

The fractal dimension *D* is the (absolute value of the) slope of the regression line.

```{code-cell} python
-slope
```

Pretty close to the 1.44 that OSU found.

__Question 1__: *Compare the results in OSU and computed here for the three yardsticks. How and why are they different?*

For a more detailed and complex example, see the [fractal dimension of the coastline of Britain](../cases/2-coastline.md) page.
