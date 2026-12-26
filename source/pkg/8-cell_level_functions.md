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

# Cell-level functions

## Introduction

The cell number is an important concept in the `spat` package. Raster data can be thought of
as a matrix, but in a `SpatRaster` it is more commonly treated as a vector. Cells are numbered
from the upper left cell to the upper right cell and then continuing on the left side of the
next row, and so on until the last cell at the lower-right side of the raster. The numbers
start at zero. There are several helper methods to determine the column or row number from a
cell and vice versa, and to determine the cell number for x, y coordinates and vice versa.

```{code-cell} python
import spat

r = spat.rast(ncols=36, nrows=18)
r.ncol, r.nrow, r.ncell
```

```{code-cell} python
r.row_from_cell(99), r.col_from_cell(99)
```

```{code-cell} python
r.cell_from_row_col(4, 4)
```

```{code-cell} python
r.xy_from_cell(99)
```

```{code-cell} python
r.cell_from_xy(0, 0)
```

```{code-cell} python
r.col_from_x(0), r.row_from_y(0)
```

## Accessing cell values

Cell values can be accessed with several methods. Use `values` to get all values. You get a
matrix with one row for each cell, and one column for each layer.

```{code-cell} python
DATA = "../../data/"
r = spat.rast(DATA + "meuse.tif")
v = r.values()
v.shape
```

To get the values for a single row, or for a block (rectangle) of cells, you can use
`as_matrix(wide=True)`. It returns a matrix with the rows and columns of the raster.

```{code-cell} python
m = r.as_matrix(wide=True)
m[49, 34:39]
```

You can also read values using coordinates (xy), with the `extract` method.

```{code-cell} python
cells = r.cell_from_row_col(49, range(34, 39))
cells
```

```{code-cell} python
v[cells, 0]
```

```{code-cell} python
xy = r.xy_from_cell(cells)
xy
```

```{code-cell} python
r.extract(xy)
```

You can also extract values using a `SpatVector` of polygons or lines. The default approach for
extracting raster values with polygons is that a polygon has to cover the center of a cell, for
the cell to be included. However, you can use argument `weights=True` (or `exact=True`, which is
slower but more precise) in which case you get, apart from the cell values, the fraction of each
cell that is covered by the polygon, so that you can apply, e.g., a "50% area covered"
threshold, or compute an area-weighted average.

In the case of lines, any cell that is crossed by a line is included. For lines and points, a
cell that is only "touched" is included when it is below or to the right (or both) of the line
segment/point (except for the bottom row and right-most column).

To replace values (assign new values to cells) you can use the `set_values` method. If you
replace a value in a `SpatRaster` object based on a file, the connection to that file is lost
(because it now is different from that file). Setting raster values for very large files will
be very slow with this approach as each time a new (temporary) file, with all the values, is
written to disk.

```{code-cell} python
x = r.set_values(10, cells=[1, 2])
x.values()[:4]
```

The values of `x` are no longer associated with a file

```{code-cell} python
r.in_memory, x.in_memory
```

You can use square brackets to get the value of a single cell, with a cell number, or with a row
and column number.

```{code-cell} python
r[3956], r[49, 36]
```

This type of indexing should not be used to get many values in a loop, as that is much less
efficient than first getting all the values you need with methods like `values`.
