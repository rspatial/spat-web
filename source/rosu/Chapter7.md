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

# Spatial autocorrelation

## Introduction

This handout accompanies Chapter 7 in [O'Sullivan and Unwin (2010)](https://www.wiley.com/en-us/Geographic+Information+Analysis%2C+2nd+Edition-p-9780470288573).

## The area of a polygon

Create a polygon like in Figure 7.2 (page 192).

```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import spat

# from A to G, where G is the same as A
pol = np.array([
    [1.7, 4.9], [2.6, 7.0], [5.6, 7.6], [8.1, 6.1],
    [7.2, 2.7], [3.3, 2.7], [1.7, 4.9]
])

def polygon(xy):
    # columns for the ID of the geometry, and of its part
    ids = np.zeros((len(xy), 2))
    return spat.vect(np.column_stack([ids, xy]), type="polygons")

sppol = polygon(pol)
```

For illustration purposes, we create the "negative area" polygon as well.
```{code-cell} python
negpol = np.vstack([pol[[0, 5, 4, 3]], [[8.1, 0], [1.7, 0]]])
spneg = polygon(negpol)
```

Now plot.
```{code-cell} python
ax = sppol.plot(col="lightgray", lwd=2, axes=False, label='"positive" area')
spneg.polys(ax=ax, col="lightblue", hatch="//", label='"negative" area')
ax.vlines(pol[:, 0], 0, pol[:, 1], color="black", lw=0.75)
for name, (x, y) in zip("ABCDEF", pol):
    ax.text(x, y + 0.2, name, color="red", fontsize=12)
ax.set(xlim=(0, 10), ylim=(0, 10), xlabel="x axis", ylabel="y axis")
ax.legend(loc="upper right");
```

Compute the area.
```{code-cell} python
x = np.diff(pol[:, 0])
y = (pol[1:, 1] + pol[:-1, 1]) / 2
(x * y).sum()
```

Or simply use an existing method. To make sure that the coordinates are not interpreted as longitude/latitude I assign an arbitrary planar coordinate reference system. By default, `expanse` transforms planar coordinates to longitude/latitude to get a more precise result (because planar coordinate reference systems distort area). Here we do not want that, so we use `transform=False`.

```{code-cell} python
sppol.crs = "+proj=utm +zone=1"
sppol.expanse(transform=False)
```

## Contact numbers

"Contact numbers" for the lower 48 states.

```{code-cell} python
DATA = "../../data/"
usa = spat.vect(DATA + "rosu/usa_48.gpkg")
usa
```

To find adjacent polygons, we can use the `relate` method.

```{code-cell} python
wus = usa.relate(usa, relation="touches")
wus = pd.DataFrame(wus, index=usa["NAME_1"], columns=usa["NAME_1"])
wus.iloc[0:5, 0:5]
```

Compute the number of neighbors for each state.

```{code-cell} python
i = wus.sum(axis=1)
100 * i.value_counts(normalize=True).sort_index().round(3)
```

Apparently, I am using a different data set than OSU (compare the above with table 7.1).

## Spatial structure

Read the Auckland data.

```{code-cell} python
pols = spat.vect(DATA + "rosu/auctb.gpkg")
```

The tuberculosis data used here were estimated from figure 7.7. Compare:

```{code-cell} python
cuts = pd.Series(pd.cut(pols["TB"], range(0, 451, 50)))
x = pols.subset(cols="TB")
x["class"] = cuts.astype(str).to_numpy()
x = x[np.argsort(pols["TB"])]
x.plot("class", col="Greys", figsize=(8, 6));
```

Find "rook" connected areas.

```{code-cell} python
wr = pols.adjacent("rook", symmetrical=True)
wr[0:6]
```

Plot the links between the polygons.

```{code-cell} python
xy = pols.centroids().crds()

def links(nb, ax, title=""):
    for i, j in nb:
        ax.plot(xy[[i, j], 0], xy[[i, j], 1], color="red", lw=1)
    ax.plot(xy[:, 0], xy[:, 1], "o", color="black", ms=2)
    ax.set_title(title)

ax = pols.plot(border="blue", figsize=(7, 6))
links(wr, ax)
```

Now let's recreate Figure 7.6 (page 202).

We already have the first one (Rook's case adjacency, plotted above). Queen's case adjacency:

```{code-cell} python
wq = pols.adjacent("queen", symmetrical=True)
```

Distance based:
```{code-cell} python
wd1 = pols.nearby(distance=1000)
wd25 = pols.nearby(distance=2500)
```

Nearest neighbors. In this case `nearby` returns a matrix with a row for each polygon, and a column for each of the *k* neighbors.
```{code-cell} python
k3 = pols.nearby(k=3)
k6 = pols.nearby(k=6)
k3[0:6]
```

To be able to plot these, we transform them to a two-column matrix with pairs (from, to), like the ones we created above.
```{code-cell} python
def pairs(k):
    n = k.shape[1] - 1
    return np.column_stack([np.repeat(k[:, 0], n), k[:, 1:].ravel()])

k3 = pairs(k3)
k6 = pairs(k6)
k3[0:6]
```

Delaunay:
```{code-cell} python
d = pols.centroids().delaunay()
```

Lag-two Rook. These are the neighbors of the neighbors, not including the (lag-one) neighbors and the polygon itself.
```{code-cell} python
wrs = pols.adjacent("rook", symmetrical=False)
wr2 = []
for i in range(len(pols)):
    lag1 = wrs[wrs[:, 0] == i, 1]
    lag2 = np.unique(wrs[np.isin(wrs[:, 0], lag1), 1])
    lag2 = lag2[~np.isin(lag2, [i, *lag1])]
    wr2 += [(i, j) for j in lag2]
```

And now we plot them all.

```{code-cell} python
nbs = [wr, wq, wd1, wd25, k3, k6, [], wr2]
titles = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii"]

fig, axes = plt.subplots(4, 2, figsize=(9, 14), layout="constrained")
for nb, title, ax in zip(nbs, titles, axes.flat):
    pols.plot(border="white", axes=False, ax=ax)
    links(nb, ax, title)
d.lines(ax=axes[3, 0], col="red", lwd=1);
```

## Moran's *I*

Below I compute Moran's index according to formula 7.7 on page 205 of OSU.

$$
I = \frac{n}{\sum_{i=1}^n (y_i - \bar{y})^2} \frac{\sum_{i=1}^n \sum_{j=1}^n w_{ij}(y_i - \bar{y})(y_j - \bar{y})}{\sum_{i=1}^n \sum_{j=1}^n w_{ij}}
$$

The number of observations:
```{code-cell} python
n = len(pols)
```

Values `y` and `ybar` (the mean of `y`).

```{code-cell} python
y = pols["TB"]
ybar = y.mean()
```

Now we need

$$
(y_i - \bar{y})(y_j - \bar{y})
$$

That is, `(yi-ybar)(yj-ybar)` for all pairs.
I show two methods to compute that.

Method 1:
```{code-cell} python
dy = y - ybar
yiyj = [i * j for i in dy for j in dy]
pm = np.reshape(yiyj, (n, n))
```

Method 2:
```{code-cell} python
pm = np.outer(dy, dy)
```

Make a matrix of the multiplied pairs

```{code-cell} python
pm[0:6, 0:9].round()
```

And multiply this matrix with the weights to set to zero the value for the pairs that are not adjacent.

```{code-cell} python
wm = pols.adjacent("rook", pairs=False)
wm[0:9, 0:11]
```

```{code-cell} python
pmw = pm * wm
pmw[0:9, 0:11].round()
```

We sum the values, to get this bit of Moran's *I*:

$$
\sum_{i=1}^n \sum_{j=1}^n w_{ij}(y_i - \bar{y})(y_j - \bar{y})
$$

```{code-cell} python
spmw = pmw.sum()
spmw
```

The next step is to divide this value by the sum of weights. That is easy.
```{code-cell} python
smw = wm.sum()
sw = spmw / smw
```

And compute the inverse variance of y
```{code-cell} python
vr = n / (dy**2).sum()
```

The final step to compute Moran's *I*
```{code-cell} python
MI = vr * sw
MI
```

After doing this 'by hand', now let's use the `esda` package to compute Moran's *I*.

```{code-cell} python
from esda.moran import Moran
from libpysal.weights import W

w = W({i: wrs[wrs[:, 0] == i, 1].tolist() for i in range(n)}, silence_warnings=True)
mi = Moran(y, w, transformation="B", permutations=0)
mi.I
```

This is how you can (theoretically) estimate the expected value of Moran's *I*. That is, the value you would get in the absence of spatial autocorrelation. Note that it is not zero for small values of *n*.

```{code-cell} python
EI = -1 / (n - 1)
EI
```

So is the value we found significant, in the sense that it is not a value you would expect to find by random chance? Significance can be tested analytically (see `mi.p_norm`) but it is much better to use Monte Carlo simulation. We test the (one-sided) probability of getting a value as high as the observed *I*. `Moran` can do that for us (with the argument `permutations`), but here we show how it works.

```{code-cell} python
nsim = 99
rng = np.random.default_rng(0)
mc = np.array([
    Moran(rng.permutation(y), w, transformation="B", permutations=0).I for i in range(nsim)
])

P = 1 - (mi.I > mc).sum() / (nsim + 1)
P
```

__Question 1__: *How do you interpret these results (the significance tests)?*

__Question 2__: *What would be a good value for* `nsim`*?*

__Question 3__: *Show a figure similar to Figure 7.9 in OSU.*

To make a Moran scatter plot we first get the neighbouring values for each value.
```{code-cell} python
ms = pd.DataFrame({
    "id": np.repeat(range(n), n),
    "y": np.repeat(y, n),
    "value": (wm * y).ravel()
})
```

Remove the zeros

```{code-cell} python
ms = ms[ms["value"] > 0]
```

And compute the average neighbour value
```{code-cell} python
ams = ms.groupby("id").mean()
ams.columns = ["y", "spatially lagged y"]
ams.head()
```

Finally, the plot.
```{code-cell} python
x, lagged = ams["y"], ams["spatially lagged y"]
slope, intercept = np.polyfit(x, lagged, 1)

plt.plot(x, lagged, "o", mfc="none", color="black")
plt.axline((0, intercept), slope=slope, color="black", lw=2)
plt.axhline(lagged.mean(), color="black", ls="--")
plt.axvline(ybar, color="black", ls="--")
plt.xlabel("y")
plt.ylabel("spatially lagged y");
```

Note that the slope of the regression line:

```{code-cell} python
slope
```

is similar to Moran's *I*.

See `esda.moran.plot_moran` for a more direct approach to accomplish the same thing (but hopefully the above makes it clearer how this is actually computed).

__Question 4__: *Compute Geary's C for these data.*
