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

# Environmental data

## Raster data

In species distribution modeling, predictor variables are typically organized as raster (grid) type files. The predictors should be layers in a `SpatRaster` representing variables of interest such as climate, soil, terrain, vegetation, or land use. These data are typically stored in files in some kind of geospatial format. Almost all relevant formats can be used (including GeoTIFF, NetCDF, and Arc-ASCII). Avoid ASCII files if you can, as they tend to considerably slow down processing speed. For any particular study the layers should all have the same spatial extent, resolution, origin, and projection. If necessary, use methods like `crop`, `extend`, `aggregate`, `resample`, and `project` from the `spat` package. See the [Introduction to spatial data manipulation](../spatial/8-rastermanip.md) for more information about functions you can use to prepare your predictor variable data.

The set of predictor variables (rasters) can be used to make a `SpatRaster`, which has many layers (see the [Spatial Data tutorial](../spatial/4-rasterdata.md) for more info).

We create a SpatRaster from a file, show the names of each layer, and finally plot them all.

```{code-cell} python
import numpy as np
import pandas as pd
import spat

DATA = "../../data/"
predictors = spat.rast(DATA + "sdm/bio.tif")
predictors
```

```{code-cell} python
predictors.names
```

```{code-cell} python
predictors.plot(figsize=(10, 9));
```

We can also make a plot of a single layer in a SpatRaster, and plot some additional data on top of it. First get the world boundaries and the *Bradypus* data:

```{code-cell} python
wrld = spat.vect(DATA + "sdm/world.gpkg")
bradypus = pd.read_csv(DATA + "sdm/bradypus.csv")
# we do not need the first column
bradypus = spat.vect(bradypus[["lon", "lat"]].to_numpy(), crs="+proj=longlat +datum=WGS84")
```

And now plot:

```{code-cell} python
# first layer of the SpatRaster
ax = predictors.plot(0, figsize=(7, 6))
e = predictors.extent
wrld.crop(e).lines(ax=ax, col="black", lwd=1)
bradypus.points(ax=ax, col="blue");
```

The example above uses data representing 'bioclimatic variables' from the [WorldClim database](https://www.worldclim.org) (Hijmans *et al.*, 2005). You can download more recent versions of WorldClim from that website.

Predictor variable selection can be important, particularly if the objective of a study is explanation. See, e.g., Austin and Smith (1989), Austin (2002), Mellert *et al.* (2011). The early applications of species modeling tended to focus on explanation (Elith and Leathwick 2009). Nowadays, the objective of SDM tends to be prediction.  For prediction within the same geographic area, variable selection might arguably be relatively less important, but for many prediction tasks (e.g. to new times or places, see below) variable selection is critically important. In all cases it is important to use variables that are relevant to the ecology of the species (rather than the first dataset that can be found on the web!).  In some cases it can be useful to develop new, more ecologically relevant, predictor variables from existing data. For example, one could use land cover data and the `focal` method to create a new variable that indicates how much forest area is available within x km of a grid cell, for a species that might have a home range of x.

## Extracting values from rasters

We now have a set of predictor variables (rasters) and occurrence points. The next step is to extract the values of the predictors at the locations of the points. This is a very straightforward thing to do using the `extract` method. In the example below we use that method first for the *Bradypus* occurrence points, then for 500 random background points. We combine these into a single `DataFrame` in which the first column (variable 'pb') indicates whether this is a presence or a background point.

```{code-cell} python
# presence. "id=False" to not get the ID variable
presvals = predictors.extract(bradypus, id=False)

# background
backgr = predictors.spat_sample(500, "random", na_rm=True)

presvals.insert(0, "pb", 1)
backgr.insert(0, "pb", 0)
sdmdata = pd.concat([presvals, backgr], ignore_index=True)
sdmdata.head()
```

```{code-cell} python
sdmdata.tail()
```

```{code-cell} python
sdmdata.describe().round(1)
```

There are alternative approaches possible here. For example, one could extract multiple points in a radius as a potential means for dealing with mismatch between location accuracy and grid cell size. If one would make 10 datasets that represent 10 equally valid "samples" of the environment in that radius, that could then be used to fit 10 models and explore the effect of uncertainty in location.

To visually investigate collinearity in the environmental data (at the presence and background points) you can use a pairs plot. See Dormann *et al.* (2013) for a discussion of methods to remove collinearity.

```{code-cell} python
pd.plotting.scatter_matrix(sdmdata.iloc[:, 1:5], figsize=(7, 7), s=5);
```

A pairs plot of the values of the climate data at the *Bradypus* occurrence sites and the background points.

To use the `sdmdata` and `presvals` in the next chapter, we save them to disk.

```python
sdmdata.to_csv("sdmdata.csv", index=False)
```
