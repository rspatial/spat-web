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

Spatial autocorrelation is an important concept in spatial statistics. It is both a nuisance, as it complicates statistical tests, and a feature, as it allows for spatial interpolation. Its computation and properties are often misunderstood. This chapter discusses what it is, and how statistics describing it can be computed.

Autocorrelation (whether spatial or not) is a measure of similarity (correlation) between nearby observations. To understand spatial autocorrelation, it helps to first consider temporal autocorrelation.

### Temporal autocorrelation

If you measure something about the same object over time, for example a person's weight or wealth, it is likely that two observations that are close to each other in time are also similar in measurement. Say that over a couple of years your weight went from 50 to 80 kg. It is unlikely that it was 60 kg one day, 50 kg the next and 80 kg the day after that. Rather it probably went up gradually, with the occasional tapering off, or even reverse in direction. The same may be true with your bank account, but that may also have a marked monthly trend. To measure the degree of association over time, we can compute the correlation of each observation with the next observation.

Let `d` be an array of daily observations.
```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import spat

rng = np.random.default_rng(10)
d = rng.permutation(np.arange(1, 101))[0:10]
d
```

Compute auto-correlation.

```{code-cell} python
a = d[:-1]
b = d[1:]
plt.plot(a, b, "o", mfc="none", color="black")
plt.xlabel("t-1")
plt.ylabel("t")
np.corrcoef(a, b)[0, 1]
```

The autocorrelation computed above is very small. Even though this is a random sample, you (almost) never get a value of zero. We computed the "one-lag" autocorrelation, that is, we compare each value to its immediate neighbour, and not to other nearby values.

After sorting the numbers in `d` autocorrelation becomes very strong (unsurprisingly).

```{code-cell} python
d = np.sort(d)
d
```

```{code-cell} python
a = d[:-1]
b = d[1:]
plt.plot(a, b, "o", mfc="none", color="black")
plt.xlabel("t-1")
plt.ylabel("t")
np.corrcoef(a, b)[0, 1]
```

The `acf` function in the *statsmodels* package computes autocorrelation [computed in a slightly different way](https://stats.stackexchange.com/questions/10947/formula-for-autocorrelation-in-r-vs-excel) for several lags (it is 1 when comparing each point with itself, very high when comparing with the nearest neighbour, and then tapering off).

```{code-cell} python
from statsmodels.tsa.stattools import acf

ac = acf(d)
plt.bar(range(len(ac)), ac, width=0.1, color="black")
plt.axhline(0, color="black", lw=0.5)
plt.xlabel("Lag")
plt.ylabel("ACF");
```

### Spatial autocorrelation

The concept of *spatial* autocorrelation is an extension of temporal autocorrelation. It is a bit more complicated though. Time is one-dimensional, and only goes in one direction, ever forward. Spatial objects have (at least) two dimensions and complex shapes, and it may not be obvious how to determine what is "near".

Measures of spatial autocorrelation describe the degree to which observations (values) at spatial locations (whether they are points, areas, or raster cells) are similar to each other. So we need two things: observations and locations.

Spatial autocorrelation in a variable can be exogenous (it is caused by another spatially autocorrelated variable, e.g. rainfall) or endogenous (it is caused by the process at play, e.g. the spread of a disease).

A commonly used statistic that describes spatial autocorrelation is Moran's *I*, and we'll discuss that here in detail. Other indices include Geary's *C* and, for binary data, the join-count index. The semi-variogram also expresses the amount of spatial autocorrelation in a data set (see the chapter on interpolation).

## Example data

Read the example data

```{code-cell} python
DATA = "../../data/"
p = spat.vect(DATA + "lux.shp")
p = p[p["NAME_1"] == "Diekirch"]
p["value"] = [10, 6, 4, 11, 6]
p.values()
```

Let's say we are interested in spatial autocorrelation in variable "value". If there were spatial autocorrelation, regions with similar values would be spatially clustered.

Here is a plot of the polygons. I use the variable "ID_2" for the labels.

```{code-cell} python
p["ID"] = p["ID_2"].astype(int).astype(str)
ax = p.plot("ID", col="Set2", legend=False)
p.text("ID", ax=ax, cex=1.5);
```

## Adjacent polygons

Now we need to determine which polygons are "near", and how to quantify that. Here we'll use adjacency as criterion. To find adjacent polygons, we can use the `adjacent` function.

```{code-cell} python
w = p.adjacent(symmetrical=True)
w.shape
```

We can count the number of neighbors (adjacent polygons) of each polygon. The average is 2.8. Two polygons have 2 neighbors, two have 3 neighbors, and one has 4 neighbors (which one is that?).

```{code-cell} python
nneighbors = np.unique(w, return_counts=True)
nneighbors
```

```{code-cell} python
nneighbors[1].mean()
```

Let's have a look at `w`.

```{code-cell} python
w
```

__Question 1__: *Explain the meaning of the values in* `w`.

Plot the links between the polygons.
```{code-cell} python
xy = p.centroids().crds()
ax = p.plot(border="blue", lwd=2)
for i, j in w:
    ax.plot(xy[[i, j], 0], xy[[i, j], 1], color="red", lw=2)
```

We can also make a spatial weights matrix, reflecting the intensity of the geographic relationship between observations (see previous chapter).

```{code-cell} python
wm = p.adjacent(pairs=False)
wm
```

## Compute Moran's *I*

Now let's compute Moran's index of spatial autocorrelation.

$$
I = \frac{n}{\sum_{i=1}^n (y_i - \bar{y})^2} \frac{\sum_{i=1}^n \sum_{j=1}^n w_{ij}(y_i - \bar{y})(y_j - \bar{y})}{\sum_{i=1}^n \sum_{j=1}^n w_{ij}}
$$

Yes, that looks impressive. But it is not much more than an expanded version of the formula to compute the correlation coefficient. The main thing that was added is the spatial weights matrix.

The number of observations:
```{code-cell} python
n = len(p)
```

Get `y` and `ybar` (the mean value of `y`).

```{code-cell} python
y = p["value"]
ybar = y.mean()
```

Now we need
$$
(y_i - \bar{y})(y_j - \bar{y})
$$

That is, `(yi-ybar)(yj-ybar)` for all pairs. I show two methods to get that.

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
pm.round(2)
```

And multiply this matrix with the weights to set to zero the value for the pairs that are not adjacent.
```{code-cell} python
pmw = pm * wm
pmw.round(2)
```

We now sum the values, to get this bit of Moran's *I*:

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

This is a simple (but crude) way to estimate the expected value of Moran's *I*. That is, the value you would get in the absence of spatial autocorrelation (if the data were spatially random). Of course you never really expect that, but that is how we do it in statistics. Note that the expected value approaches zero if *n* becomes large, but that it is not quite zero for small values of *n*.
```{code-cell} python
EI = -1 / (n - 1)
EI
```

After doing this 'by hand', now let's use the `esda` package (part of [PySAL](https://pysal.org/)) to compute Moran's *I* and do a significance test. To do this we first need to create a spatial weights matrix. We use the `adjacent` method again, and use the result to create the type of object with weights that `esda` needs.
```{code-cell} python
from libpysal.weights import W

nb = p.adjacent("queen", symmetrical=False)
neighbors = {i: nb[nb[:, 0] == i, 1].tolist() for i in range(n)}
ww = W(neighbors, silence_warnings=True)
ww.full()[0]
```

Now we can use `Moran`. The value for Moran's *I* is the same as we computed above.

```{code-cell} python
from esda.moran import Moran

ac = Moran(y, ww, transformation="B", permutations=0)
ac.I
```

We can test for significance using Monte Carlo simulation. That is the preferred method (in fact, the only good method). The way it works is that the values are randomly assigned to the polygons, and Moran's *I* is computed. This is repeated many times to establish a distribution of expected values. The observed value of Moran's *I* is then compared with the simulated distribution to see how likely it is that the observed values could be considered a random draw.

```{code-cell} python
rng = np.random.default_rng(0)
m = np.array([
    Moran(rng.permutation(y), ww, transformation="B", permutations=0).I for i in range(99)
])
plt.hist(m, color="lightgray", edgecolor="black")
plt.axvline(ac.I, color="red")

# the observed value is included as one of the 100 cases
pval = ((m >= ac.I - 1e-10).sum() + 1) / 100
pval
```

__Question 2__: *How do you interpret these results (the significance tests)?*

We can make a "Moran scatter plot" to visualize spatial autocorrelation. We first get the neighbouring values for each value.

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
ams
```

Finally, the plot.

```{code-cell} python
x, lagged = ams["y"], ams["spatially lagged y"]
slope, intercept = np.polyfit(x, lagged, 1)

plt.plot(x, lagged, "o", color="red")
plt.axline((0, intercept), slope=slope, color="black", lw=2)
plt.axhline(lagged.mean(), color="black", ls="--")
plt.axvline(ybar, color="black", ls="--")
plt.xlim(3, 12)
plt.ylim(5.5, 8.5)
plt.xlabel("y")
plt.ylabel("spatially lagged y");
```

Note that the slope of the regression line:

```{code-cell} python
slope
```

has a similar magnitude as Moran's *I*.
