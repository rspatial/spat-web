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

# Raster algebra

Many operators and methods that allow for simple and elegant raster algebra have been
implemented for `SpatRaster` objects, including the normal algebraic operators such as
`+`, `-`, `*`, `/`, logical operators such as `>`, `>=`, `<`, `==`, `~`, and methods such
as `abs`, `round`, `ceiling`, `floor`, `trunc`, `sqrt`, `log`, `max`, `min`, and `sum`.
Other mathematical functions are available via the `math` method; for example
`r.math("cos")`. You can mix `SpatRaster` objects with numbers.

```{code-cell} python
import numpy as np
import spat

rng = np.random.default_rng(0)
r = spat.rast(ncols=10, nrows=10)
r = r.set_values(range(r.ncell))
s = r + 10
s = s.sqrt()
s = s * r + 5
r = r.set_values(rng.random(r.ncell))
r = r.round()
r = r == 1
```

To replace values you can use `ifel`. Below we first set the cells of `s` to -0.5 if `r` is
true. Then we set the cells of `s` to 5 if `r` is not true; and then we change all cells
with the value 5 to 15.

```{code-cell} python
s = r.ifel(-0.5, s)
s = (~r).ifel(5, s)
s = (s == 5).ifel(15, s)
```

If you want to combine conditions you can use `&` (and) and `|` (or). You need to use
parentheses to make that work, for example: `(s > 1) & (s < 5)`.

If you use multiple `SpatRaster` objects, these must have the same resolution, origin, and
extent. The origin of a `SpatRaster` object is the point closest to (0, 0) that you could
get if you moved from a corner of a `SpatRaster` object towards that point in steps of the
x and y resolution. If the extents are not the same, you get an error. You can first use
`crop` or `extend` to make the extents match.

When you use multiple multi-layer objects with different numbers of layers, the "shorter"
objects are "recycled". For example, if you multiply a 4-layer object (a1, a2, a3, a4) with
a 2-layer object (b1, b2), the result is a four-layer object (a1b1, a2b2, a3b1, a4b2).

```{code-cell} python
r = spat.rast(ncols=5, nrows=5, vals=1)
s = spat.rast([r, r + 1])
q = spat.rast([r, r + 2, r + 4, r + 6])
x = r + s + q
x
```

Summary methods (`min`, `max`, `mean`, `sum`, `median`, `stdev`) always return a
`SpatRaster` object. Perhaps this is not obvious when using methods like `min`, `sum` or
`mean`.

```{code-cell} python
a = r.mean(s, 10)
b = r.sum(s)
st = spat.rast([r, s, a, b])
sst = st.sum()
sst
```

Use `global_` if instead of a `SpatRaster` you want a single number summarizing the cell
values of each layer.

```{code-cell} python
st.global_("sum")
```

```{code-cell} python
sst.global_("sum")
```
