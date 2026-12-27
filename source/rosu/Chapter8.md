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

# Local statistics

## Introduction

This handout accompanies Chapter 8 in [O'Sullivan and Unwin (2010)](https://www.wiley.com/en-us/Geographic+Information+Analysis%2C+2nd+Edition-p-9780470288573).

## LISA

We compute some measures of local spatial autocorrelation.

First get the Auckland data.

```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import spat

DATA = "../../data/"
auck = spat.vect(DATA + "rosu/auctb.gpkg")
```

Now find the neighbors, and use these to create the spatial weights. You can try other ways (e.g. use `"queen"`).

```{code-cell} python
from libpysal.weights import W

nb = auck.adjacent("rook")
neighbors = {i: nb[nb[:, 0] == i, 1].tolist() for i in range(len(auck))}
w = W(neighbors, silence_warnings=True)
```

Compute the Getis *Gi*, with the [esda](https://pysal.org/esda/) package. We use the standardized value.

```{code-cell} python
from esda.getisord import G_Local

y = auck["TB"].astype(float)
Gi = G_Local(y, w, transform="B", permutations=0).Zs
Gi[0:6]
```

And make a map.

```{code-cell} python
auck["Gi"] = Gi
auck.plot("Gi", main="Gi", col="Greys", figsize=(7, 5));
```

Now on to the `Gi*` by including the focal area in the computation.

```{code-cell} python
# include "self"
auck["Gistar"] = G_Local(y, w, transform="B", star=True, permutations=0).Zs
auck.plot("Gistar", main="Gi*", col="Greys", figsize=(7, 5));
```

This looks very similar to the local average, which we compute below.

```{code-cell} python
auck["loc_mean"] = [y[[i, *neighbors[i]]].mean() for i in range(len(auck))]
auck.plot("loc_mean", main="Local mean", col="Greys", figsize=(7, 5));
```

We can also compute the local Moran *Ii*.

```{code-cell} python
from esda.moran import Moran_Local

auck["Ii"] = Moran_Local(y, w, transformation="B", permutations=0).Is
auck.plot("Ii", main="Local Moran", col="Greys", figsize=(7, 5));
```

In the above I followed the book by using the raw count data. However, it would be more appropriate to use disease density instead. You can compute that like this:

```{code-cell} python
auck["TBdens"] = 10000 * auck["TB"] / auck.expanse()
```

The 10000 is just to avoid very small numbers.

## Geographically weighted regression

Here is an example of GWR with California precipitation data.

```{code-cell} python
counties = spat.vect(DATA + "counties.gpkg")
p = pd.read_csv(DATA + "precipitation.csv")
p.head()
```

```{code-cell} python
ax = counties.plot()
ax.plot(p["LONG"], p["LAT"], ".", color="red");
```

Compute average annual precipitation.
```{code-cell} python
p["pan"] = p.iloc[:, 5:17].sum(axis=1)
```

Global regression model.
```{code-cell} python
import statsmodels.formula.api as smf

m = smf.ols("pan ~ ALT", data=p).fit()
m.params
```

Create `SpatVector` objects with a planar CRS.

```{code-cell} python
alb = "+proj=aea +lat_1=34 +lat_2=40.5 +lat_0=0 +lon_0=-120 +x_0=0 +y_0=-4000000 +datum=WGS84 +units=m"
sp = spat.vect(p, geom=["LONG", "LAT"], crs="+proj=longlat +datum=WGS84")
spt = sp.project(alb)
ctst = counties.project(alb)
```

Get the optimal bandwidth, with the [mgwr](https://mgwr.readthedocs.io/) package. We use an adaptive bandwidth. That is, it is expressed as a number of nearest neighbors. The coordinates are in km, to avoid very large numbers.
```{code-cell} python
from mgwr.sel_bw import Sel_BW

xy = spt.crds() / 1000
y = p[["pan"]].to_numpy()
x = p[["ALT"]].to_numpy()

bw = Sel_BW(xy, y, x, n_jobs=1).search()
bw
```

Create a regular set of points to estimate parameters for.
```{code-cell} python
r = spat.rast(ctst, resolution=10000)
r = ctst.rasterize(r, 1)
newpts = r.as_points()
```

Now we can estimate the parameters for the new points. For each point we use weighted least squares regression, with the nearest `bw` observations. The weights decrease with distance, following the bisquare function.
```{code-cell} python
def gwr(points, xy, x, y, bw):
    # add the intercept
    X = np.column_stack([np.ones(len(x)), x])
    params = np.full((len(points), X.shape[1]), np.nan)
    for i, point in enumerate(points):
        d = np.sqrt(((xy - point)**2).sum(axis=1))
        # the distance to the last of the bw nearest neighbors
        h = np.partition(d, bw - 1)[bw - 1] * 1.0000001
        w = np.where(d < h, (1 - (d / h)**2)**2, 0)
        Xw = X * w[:, None]
        params[i] = np.linalg.lstsq(Xw.T @ X, Xw.T @ y, rcond=None)[0].ravel()
    return params

newxy = newpts.crds()
params = gwr(newxy / 1000, xy, x, y, int(bw))
params.shape
```

Link the results back to the raster.

```{code-cell} python
cells = r.cell_from_xy(newxy).astype(int)
empty = spat.rast(r, vals=np.nan)
s = spat.rast([
    empty.set_values(params[:, 0], cells=cells),
    empty.set_values(params[:, 1], cells=cells)
])
s.names = ["intercept", "slope"]
s.plot(figsize=(10, 4.5));
```

See [this page](../analysis/6-local_regression.md) for a more detailed example of geographically weighted regression.
