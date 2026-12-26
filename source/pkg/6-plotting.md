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

# Plotting

Use `plot` to create a map of a `SpatRaster` or a `SpatVector`. By default, a legend is added
to the map of a `SpatRaster`. The maps are made with *Matplotlib*, and `plot` returns the
*Matplotlib* `Axes` of the map (or an array of these, if there are multiple maps).

After plotting a `SpatRaster` you can add vector type spatial data (points, lines, polygons).
You can do this with the methods `points`, `lines`, and `polys`, of a `SpatVector`. When plot
is used with a multi-layer `SpatRaster` object, all layers are plotted (up to 16), unless the
layers desired are indicated with an additional argument.

Multi-layer `SpatRaster` objects can be plotted as a single image if the layers are declared as
RGB channels (red, green, blue), see `set_rgb`.

```{code-cell} python
import spat

DATA = "../../data/"
b = spat.rast(DATA + "logo.tif")
b.nlyr
```

```{code-cell} python
b.rgb
```

```{code-cell} python
b.plot();
```

You can also use a number of other plotting methods with a `SpatRaster`, including `hist`,
`persp`, `contour`, and `density`.

See the [chapter on maps](../spatial/9-maps.md) for more examples.
