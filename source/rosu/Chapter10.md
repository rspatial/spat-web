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

# Kriging

## Alberta Rainfall

Recreating Figures 10.2, 10.13 and 10.14 in [O'Sullivan and Unwin (2010)](https://www.wiley.com/en-us/Geographic+Information+Analysis%2C+2nd+Edition-p-9780470288573).

Figure 10.2.
```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.formula.api as smf

DATA = "../../data/"
a = pd.read_csv(DATA + "rosu/alberta.csv")

m = smf.ols("z ~ x + y", data=a).fit()
m.summary()
```

```{code-cell} python
fig, ax = plt.subplots(figsize=(6, 6))
ax.plot(a["x"], a["y"], "o", color="black")
for i, row in a.iterrows():
    ax.text(row["x"] + 1, row["y"], row["z"])

# make the contour lines
x = y = np.arange(61)
# all combinations of x and y
xx, yy = np.meshgrid(x, y)
xy = pd.DataFrame({"x": xx.ravel(), "y": yy.ravel()})
z = m.predict(xy).to_numpy().reshape(61, 61)
cs = ax.contour(x, y, z, colors="black", linewidths=0.75)
ax.clabel(cs)
ax.set(xlim=(0, 65), ylim=(0, 60));
```

On to distances. First get a distance matrix for the locations.
```{code-cell} python
import spat

m = a[["x", "y"]].to_numpy()
dp = spat.distance_points(m, m, lonlat=False)
a.shape, dp.shape
```

```{code-cell} python
dp[0:5, 0:5].round(2)
```

Now the distances for the values observed at the locations. `pdist` includes each pair only once. The matrix `dp` that we made above has the distance between each pair twice. To illustrate this:

```{code-cell} python
from scipy.spatial.distance import pdist

z = a[["z"]].to_numpy()
pdist(z[0:3])
```

```{code-cell} python
dz = pdist(z)
```

We can also get the distances between the locations once for each pair, like this.
```{code-cell} python
dp = pdist(m)
```

Plot a point cloud of spatial distance against the semivariance (Figure 10.13).
```{code-cell} python
# semivariance
semivar = dz**2 / 2

plt.plot(dp, semivar, "o", color="black", ms=3)
plt.xlim(0, 80)
plt.ylim(0, 220)
plt.xlabel("Distance between locations")
plt.ylabel("Semivariance");
```

And plotting semivariance in bins (and note the "drift").

```{code-cell} python
# choose a bin width (in spatial distance)
binwidth = 8
# assign a lag (bin number) to each record
lag = np.floor(dp / binwidth)
# average semivariance and distance for each lag
v = pd.DataFrame({"distance": dp, "semivariance": semivar}).groupby(lag).mean()
v
```

```{code-cell} python
plt.plot(v["distance"], v["semivariance"], "o", color="black")
plt.xlim(0, 80)
plt.xlabel("Distance")
plt.ylabel("Semivariance");
```

Now continue with the [interpolation chapter](../analysis/4-interpolation.md) of the "Spatial Data Analysis" section.
