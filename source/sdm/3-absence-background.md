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

# Absence and background points

Some of the early species distribution model algorithms, such as Bioclim and Domain only use 'presence' data in the modeling process. Other methods also use 'absence' data or 'background' data. Logistic regression is the classical approach to analyzing presence and absence data (and it is still much used, often implemented in a generalized linear modeling (GLM) framework). If you have a large dataset with presence/absence from a well designed survey, you should use a method that can use these data (i.e. do not use a modeling method that only considers presence data). If you only have presence data, you can still use a method that needs absence data, by substituting absence data with background data.

Background data (e.g. Phillips *et al.* 2009) are not attempting to guess at absence locations, but rather to characterize environments in the study region. In this sense, background is the same, irrespective of where the species has been found. Background data establish the environmental domain of the study, whilst presence data should establish under which conditions a species is more likely to be present than on average. A closely related but different concept, that of "pseudo-absences", is also used for generating the non-presence class for logistic models. In this case, researchers sometimes try to guess where absences might occur – they may sample the whole region except at presence locations, or they might sample at places unlikely to be suitable for the species. We prefer the background concept because it requires fewer assumptions and has some coherent statistical methods for dealing with the "overlap" between presence and background points (e.g. Ward et al. 2009; Phillips and Elith, 2011).

Survey-absence data have value. In conjunction with presence records, they establish where surveys have been done, and the prevalence of the species given the survey effort. That information is lacking for presence-only data, a fact that can cause substantial difficulties for modeling presence-only data well.  However, absence data can also be biased and incomplete, as discussed in the literature on detectability (e.g., Kéry *et al.*, 2010).

The `spat` package has a function to sample random points (background data) from a study area. You can use a 'mask' to exclude areas with no data (`nan`), e.g. areas not on land. You can use an 'extent' to further restrict the area from which random locations are drawn.

In the example below, we first get the list of filenames with the predictor raster data (discussed in detail in the next chapter). We sample from a raster with the `spat_sample` method, such that the background points are from the same geographic area, and only for places where there are values (land, in our case).

Note that if the mask has the longitude/latitude coordinate reference system, the `spat_sample` method adjusts the probability of selecting a cell according to cell area, which varies by latitude.

```{code-cell} python
import numpy as np
import pandas as pd
import spat

# the predictors
DATA = "../../data/"
r = spat.rast([DATA + "sdm/bio.tif", DATA + "sdm/biome.tif"])

# select 5000 random points
bg = r.spat_sample(5000, "random", na_rm=True, as_points=True)
```

And inspect the results by plotting.

```{code-cell} python
ax = r.plot(0, figsize=(7, 6))
bg.points(ax=ax, col="black", cex=0.25);
```

Now we repeat the sampling, but limit the area of sampling using a spatial extent.

```{code-cell} python
e = spat.ext(-80, -53, -39, -22)
bg2 = r.crop(e).spat_sample(500, "random", na_rm=True, as_points=True)
ax = r.plot(0, figsize=(7, 6))
e.plot(ax=ax, border="red", lwd=2)
bg2.points(ax=ax, col="black", cex=0.25);
```

There are several approaches one could use to sample 'pseudo-absence' points, i.e., points from a more restricted area than 'background'. VanDerWal et al. (2009) sampled within a radius of presence points. Here is one way to implement that, using the *Solanum acaule* data.

We first read the cleaned and subsetted *S. acaule* data that we produced in the previous chapter.

```{code-cell} python
ac = pd.read_csv(DATA + "sdm/acaule_clean.csv")
ac = spat.vect(ac, geom=["lon", "lat"], crs="+proj=longlat +datum=WGS84")
```

We first create a 'circles' model, using an arbitrary radius of 50 km.

```{code-cell} python
# circles with a radius of 50 km
x = ac.buffer(50000)
pol = x.aggregate()
```

And then we take a random sample of points within the polygons. We only want one point per grid cell.

```{code-cell} python
# sample randomly from all circles
samp1 = pol.spat_sample(500, "random", seed=999)
```

We do not want to include the same raster cells multiple times.

```{code-cell} python
pcells = r.cell_from_xy(samp1.crds())
# remove duplicates
pcells = np.unique(pcells)
# back to coordinates
xy = r.xy_from_cell(pcells)
```

Plot to inspect the results:

```{code-cell} python
ax = pol.plot(figsize=(7, 7))
samp1.points(ax=ax, col="black", marker="+")
spat.vect(xy).points(ax=ax, col="blue", cex=0.75);
```

Note that the blue points are not all within the polygons (circles), as they now represent the centers of the selected cells. We could choose to select only those cells that have their centers within the circles, using the `intersect` method.

```{code-cell} python
spxy = spat.vect(xy, crs="+proj=longlat +datum=WGS84")
xyInside = spxy.intersect(x)
len(spxy), len(xyInside)
```

Similar results could also be achieved via the methods `rasterize` or `extract`.

```{code-cell} python
# make a new, empty, smaller raster
m = spat.rast(r[[0]]).crop(x.extent.extend(1))
# the cells that have their center inside a circle get the value 1
m = pol.rasterize(m, 1)

# get the cell numbers from which you could sample
v = np.flatnonzero(~np.isnan(m.values()))
v[0:6]
```

```{code-cell} python
# to display the results
ax = m.plot(legend=False, main=" ")
x.lines(ax=ax, col="black");
```
