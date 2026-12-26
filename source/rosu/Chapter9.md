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

# Fields

## Introduction

This handout accompanies Chapter 9 in [O'Sullivan and Unwin (2010)](https://www.wiley.com/en-us/Geographic+Information+Analysis%2C+2nd+Edition-p-9780470288573).

Here is how you can set up and use the continuous function on page 246.

```{code-cell} python
def z(x, y):
    return -12 * x**3 + 10 * x**2 * y - 14 * x * y**2 + 25 * y**3 + 50

z(0.5, 0.8)
```

Function `zf` adds some complexity to make it usable in the `interpolate` method below.
```{code-cell} python
def zf(model, xy):
    return z(xy["x"], xy["y"])
```

Now use it.

```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import spat

r = spat.rast(xmin=0.5, xmax=1.4, ymin=0.6, ymax=1.5, ncols=9, nrows=9, crs="local")
zr = r.interpolate(None, zf)
zr.names = ["z"]
zr.persp(cmap="viridis");
```

We can also show the values as points.

```{code-cell} python
pts = zr.as_data_frame(xy=True)

fig, ax = plt.subplots(subplot_kw={"projection": "3d"}, figsize=(6, 6))
ax.scatter(pts["x"], pts["y"], pts["z"], c=pts["z"], cmap="rainbow", s=30)
ax.set(xlabel="x", ylabel="y", zlabel="z");
```

For a more interactive experience (such that you can rotate the plot with your mouse), use `%matplotlib widget` in a Jupyter notebook. This requires the *ipympl* package.

We will be working with precipitation data for California.

```{code-cell} python
DATA = "../../data/"
d = pd.read_csv(DATA + "precipitation.csv")
d.head()
```

```{code-cell} python
d["prec"] = d.iloc[:, 5:17].sum(axis=1)
plt.plot(np.sort(d["prec"]), "o", mfc="none", color="black")
plt.xlabel("Stations")
plt.ylabel("Annual precipitation (mm)");
```

```{code-cell} python
dsp = spat.vect(d, geom=["LONG", "LAT"], crs="+proj=longlat +datum=WGS84")
CA = spat.vect(DATA + "counties.gpkg")

cuts = [0, 200, 300, 500, 1000, 3000]
cols = ["yellow", "orange", "lightblue", "blue", "darkblue"]
group = pd.cut(dsp["prec"], cuts)

ax = CA.plot(border="darkgray", figsize=(7, 7))
for g, col in zip(group.categories, cols):
    dsp[group == g].points(ax=ax, col=col, label=f"{g.left} - {g.right}")
ax.legend(title="precipitation");
```
