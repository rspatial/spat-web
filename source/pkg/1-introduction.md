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

# The spat package

This is a description of the *Python* package `spat`. A raster is a spatial
(geographic) data structure that divides a region into rectangles called "cells" (or
"pixels") that can store one or more values for each of these cells. Such a data
structure is also referred to as a "grid" and is often contrasted with "vector" data
that are used to represent points, lines, and polygons.

The `spat` package has methods for creating, reading, manipulating, and writing raster
data. The package provides, among other things, general raster data manipulation
methods that can easily be used to develop more specific functions. For example, there
are methods to read a chunk of raster values from a file or to convert cell numbers to
coordinates and back. The package also implements raster algebra and most functions for
raster data manipulation.

A notable feature of the `spat` package is that it can work with raster datasets that
are stored on disk and are too large to be loaded into memory (RAM). The package can
work with large files because the objects it creates from these files only contain
information about the structure of the data, such as the number of rows and columns, the
spatial extent, and the filename, but it does not attempt to read all the cell values in
memory. In computations with these objects, data is processed in chunks. If no output
filename is specified to a method, and the output raster is too large to keep in memory,
the results are written to a temporary file.

To understand what is covered here, you must understand the basics of the *Python*
language, and of *numpy* and *pandas*. See the
[official Python tutorial](https://docs.python.org/3/tutorial/) and the
[Scientific Python lectures](https://lectures.scientific-python.org/).

In the next section, some general aspects of the design of the `spat` package are
discussed, notably the structure of the main classes, and what they represent. The use
of the package is illustrated in subsequent sections. `spat` has a large number of
methods; not all of them are discussed here, and those that are discussed are mentioned
only briefly. See the [documentation](https://rspatial.github.io/spat/) of the package
for more information on individual methods, and
[From R terra to spat](https://rspatial.github.io/spat/r-to-python.html) if you know the
*R* package `terra`.

There are a few rules that apply to everything in the package.

- Objects are created with functions such as `spat.rast` and `spat.vect`. Most other
  things are done with methods of these objects.
- Methods return a new object. They do not change the object that they are used with.
- Simple characteristics of an object, such as `r.nrow`, `r.names`, `r.crs`, and
  `r.extent` are properties. You can assign a new value to some of these; for example
  `r.names = ["a", "b"]`. That does change the object.
- Rows, columns, cells, layers, and geometries are numbered starting at zero.
- Missing values are represented by `numpy.nan`.
