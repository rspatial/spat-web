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

# Classes

The package is built around a number of "classes" of which the `SpatRaster` and
`SpatVector` are the most important.

## SpatRaster

A `SpatRaster` represents multi-layer (variable) raster data. A `SpatRaster` object
stores a number of fundamental parameters that describe it. These include the number of
columns and rows, the coordinates of its spatial extent ("bounding box"), and the
coordinate reference system (the "map projection"). In addition, a `SpatRaster` can
store information about the file(s) in which the raster cell values are stored (if there
are such files) -- as raster cell values can also be held in memory.

## SpatVector

A `SpatVector` represents "vector" data, that is, points, lines, or polygon geometries,
and their tabular attributes.

## SpatExtent

A `SpatExtent` represents a spatial extent (a rectangular bounding box).

## Collections

There are a few classes that represent a collection of objects. A `SpatRasterDataset` is
a collection of sub-datasets, where each is a `SpatRaster` for the same area
(geometry). For example, it could have a sub-dataset with monthly temperature, and one
with monthly precipitation. A `SpatRasterCollection` is a collection of `SpatRaster`
objects that do not need to have the same extent and resolution; and a
`SpatVectorCollection` is a collection of `SpatVector` objects.
