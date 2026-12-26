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

# Maps

You can make a map with `x.plot()`, where `x` is a `SpatRaster` or a `SpatVector`.
You can add additional spatial data or text with the methods `points`, `lines`,
`polys`, and `text` of a `SpatVector`.

The maps are made with [Matplotlib](https://matplotlib.org/). `plot` returns the
`Axes` that the map was drawn on. You can use that to add other data to the map
(with argument `ax`), and you can use all the methods of `Axes` to change what the
map looks like.

## SpatVector

Example data.

```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import spat

DATA = "../../data/"
p = spat.vect(DATA + "lux.shp")
```

If you plot a `SpatVector` without further arguments, you get light gray polygons
with black borders, and no legend.

```{code-cell} python
p.plot(figsize=(5, 5));
```

To only show the borders, use `col="none"`.

```{code-cell} python
p.plot(col="none", figsize=(5, 5));
```

If you want colors it is easiest to use an attribute. You can use the name of a
*Matplotlib* [color map](https://matplotlib.org/stable/users/explain/colors/colormaps.html),
or a list with a color for each unique value.

```{code-cell} python
p.plot("NAME_2", col="rainbow");
```

With a numerical attribute the values are put in intervals.

```{code-cell} python
p.plot("POP");
```

You can make maps for multiple variables by creating a figure with multiple axes,
and selecting one of these for each map with argument `ax`.

```{code-cell} python
fig, axes = plt.subplots(1, 2, figsize=(10, 5), layout="constrained")
p.plot("NAME_1", col="rainbow", ax=axes[0])
p.plot("NAME_2", col="rainbow", ax=axes[1]);
```

Below we also make two maps, but we do more "by hand". We do not draw the default
legend, axis labels, and title; and we put the legends inside the map area. The
colored patches for the legend are created with *Matplotlib*.

```{code-cell} python
from matplotlib.patches import Patch

fig, axes = plt.subplots(1, 2, figsize=(10, 5), layout="constrained")
for ax, field, title in zip(axes, ["NAME_1", "NAME_2"], ["District", "Canton"]):
    names = sorted(set(p[field]))
    cols = [plt.cm.rainbow(i / len(names)) for i in range(len(names))]
    ax.set_xlim(5.7, 6.95)
    for name, col in zip(names, cols):
        p[p[field] == name].polys(col=col, ax=ax)
    ax.set_aspect(1 / np.cos(np.radians(49.8)))
    ax.set_xticks([5.8, 6.2, 6.6])
    ax.set_yticks([49.5, 50])
    ax.legend(handles=[Patch(color=c, label=n) for n, c in zip(names, cols)],
              title=title, loc="upper right", fontsize="small")
```

We can combine multiple `SpatVector`s using `lines` and `points` to draw on top of
what we plotted first.

```{code-cell} python
d = p.aggregate("NAME_1")
ax = p.plot(col="lightblue", lty="--", border="red", lwd=2, figsize=(6, 6))
d.lines(ax=ax, lwd=5, col="black")
d.lines(ax=ax, lwd=1, col="white")
p.text("NAME_2", ax=ax, cex=0.8, halo=True);
```

## SpatRaster

Example data.

```{code-cell} python
r = spat.rast(DATA + "elev.tif")
```

The default display of a single layer `SpatRaster` depends on the data type, but
there will always be a legend.

```{code-cell} python
r.plot();
```

After plotting a `SpatRaster` you can add vector type spatial data (points, lines,
polygons).

```{code-cell} python
ax = r.plot()
p.lines(ax=ax, col="black", lwd=2)
xy = r.spat_sample(20, "random", na_rm=True, as_points=True)
xy.points(ax=ax, col="red", cex=2);
```

Or use a different legend type.

```{code-cell} python
r.plot(type="interval");
```

If there are only a few values, the default is to show "classes".

```{code-cell} python
rr = (r / 100).round()
rr.plot();
```

If the raster is categorical you get the category labels in the legend.

Make a categorical raster.

```{code-cell} python
x = r.classify([140, 300, 400, 550])
x = x.set_levels(pd.DataFrame({"id": [0, 1, 2],
                               "elevation": ["low", "intermediate", "high"]}))
x.is_factor
```

```{code-cell} python
x
```

```{code-cell} python
x.plot(col=["green", "blue", "lightgray"]);
```

When `plot` is used with a multi-layer object, all layers are plotted (up to 16),
unless the layers desired are indicated with an additional argument. The object used
below is an exception because it has layers that are known to represent the red,
green, and blue channels of an image. To see the individual layers you need to ask
for them, with argument `type`.

```{code-cell} python
b = spat.rast(DATA + "logo.tif")
b.plot(type="continuous", figsize=(9, 7));
```

In this case, it makes sense to combine the three layers into a single image, by
assigning individual layers to one of the three color channels (red, green and
blue). That is also what you get with `b.plot()`.

```{code-cell} python
b.plot_rgb(0, 1, 2);
```

Satellite images often have more than three layers ("bands"). In that case you need to
choose which bands to use for the color channels.

`sent2_L2A_2024-08-24.tif` is a low-resolution Sentinel-2 L2A composite
over Luxembourg taken on 2024-08-24. It contains four bands: blue (B02),
green (B03), red (B04) and near-infrared (B08).

```{code-cell} python
:tags: [maps_20]
s2 = spat.rast(DATA + "sent2_L2A_2024-08-24.tif")
print(s2)
```

A *true color* (or "natural color") composite maps the visible-light
bands to the corresponding screen channels: B04 → red, B03 → green,
B02 → blue. Sentinel-2 surface reflectance is stored as integers scaled
by 10 000, but a 2–98% linear stretch removes the need to know the
exact scale.

```{code-cell} python
:tags: [maps_21]
s2.plot_rgb(red=2, green=1, blue=0, stretch="lin", figsize=(6, 5));
```

A *false color* composite shifts the near-infrared band into the red
channel (B08 → red, B04 → green, B03 → blue). Healthy vegetation
reflects strongly in NIR and so appears bright red, which makes
agriculture, forests and water bodies very easy to tell apart.

```{code-cell} python
:tags: [maps_22]
s2.plot_rgb(red=3, green=2, blue=1, stretch="lin", figsize=(6, 5));
```

You can also use a number of other plotting methods with a `SpatRaster`, including
`hist`, `persp`, `contour`, `boxplot`, and `density`.

```{code-cell} python
fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
r.hist(ax=axes[0])
r.contour(ax=axes[1]);
```

## Basemaps

You can get many different basemaps with the
[contextily](https://contextily.readthedocs.io/) package.

```{code-cell} python
import contextily as cx

ax = p.plot(col="none", border="blue", lwd=3, figsize=(6, 6))
cx.add_basemap(ax, crs=p.crs, source=cx.providers.OpenStreetMap.Mapnik);
```
