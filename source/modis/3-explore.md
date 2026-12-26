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

# Image exploration

## Introduction

Now that we have downloaded some MODIS data, we can use the `spat` package to explore and visualize it. Please note that MODIS tiles are distributed in HDF format that may include sub-datasets. The sub-dataset and processing steps might be different for various MODIS collections (e.g. daily scenes, vegetation indices).

First create a SpatRaster object from the file created on the previous page.

```{code-cell} python
import spat

DATA = "../../data/"
mf = DATA + "modis/MOD09A1.A2009361.h21v08.061.2021149144347.hdf"
r = spat.rast(mf)
r
```

*Exercise:* Find out at least 5 properties (tile, date of collection, etc.) of the MODIS data from the information embedded in the filename.

## Image properties

The code below illustrates how you can load HDF files and access image properties of a SpatRaster object.

The coordinate reference system (CRS).
```{code-cell} python
print(r.crs)
```

And the number of cells, rows, and columns.
```{code-cell} python
r.nrow, r.ncol
```

```{code-cell} python
# Number of layers (bands)
r.nlyr
```

```{code-cell} python
r.ncell
```

The spatial resolution is about 500 m.
```{code-cell} python
r.res
```

The layer names tell us what "bands" we have.

```{code-cell} python
r.names
```

## Plot

Now let's make some simple plots to see if things look reasonable.

```{code-cell} python
# Create an image RGB composite plot (bands 1, 4, and 3)
rgb = r[["sur_refl_b01", "sur_refl_b04", "sur_refl_b03"]]
rgb.clamp(0, 1).plot_rgb(scale=1);
```

```{code-cell} python
# Disappointing? apply some stretching; see "help(spat.SpatRaster.plot_rgb)" for more options
rgb.plot_rgb(stretch="lin");
```

*Exercise:* Create a False Color Composite plot using the same data. Hint: try `plot_rgb` and specify the bands you need.

*Exercise:* Save the plots to graphics files. Hint: have a look at the `savefig` method of a *Matplotlib* `Figure`. You can use `ax.figure.savefig("map.png")`, where `ax` is what is returned by `plot`.
