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

# Map overlay

## Introduction

This document shows some example *Python* code to do "overlays" and associated spatial data manipulation to accompany Chapter 11 in [O'Sullivan and Unwin (2010)](https://www.wiley.com/en-us/Geographic+Information+Analysis%2C+2nd+Edition-p-9780470288573). You have already seen many of these types of data manipulation in previous chapters. And we have done perhaps more advanced things using regression type models (including Random Forest). This chapter is very much a review of what you have already seen: basic spatial data operations with *Python*.

## Selection by attribute

By now, you are well aware that in *Python*, polygons and their attributes can be represented by a `SpatVector`. Here we use a `SpatVector` of California counties.

```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import spat

DATA = "../../data/"
counties = spat.vect(DATA + "counties.gpkg")
```

Selecting rows (geometries and their attributes) of a `SpatVector` is similar to selecting rows from a `DataFrame`. For example, to select Yolo county by its name:

```{code-cell} python
yolo = counties[counties["NAME"] == "Yolo"]
ax = counties.plot(border="gray")
yolo.polys(ax=ax, col="red", lwd=2);
```

## Intersection and buffer

I want to get the railroads in the city of Davis by sub-setting the railroads in Yolo county. First read the data, and do an important sanity check: are the coordinate reference systems (crs) for the two datasets the same?

```{code-cell} python
rail = spat.vect(DATA + "rosu/yolo-rail.gpkg")
rail
```

```{code-cell} python
city = spat.vect(DATA + "city.gpkg")
city
```

```{code-cell} python
spat.same_crs(yolo, rail), spat.same_crs(yolo, city)
```

Ay, we are dealing with two different coordinate reference systems (projections)! Let's settle for yet another one: Teale Albers. This is a short name for the "Albers Equal Area projection with parameters suitable for California". This particular set of parameters was used by a California State organization called the Teale Data Center, hence the name.

```{code-cell} python
TA = "+proj=aea +lat_1=34 +lat_2=40.5 +lat_0=0 +lon_0=-120 +x_0=0 +y_0=-4000000 +datum=WGS84 +units=m"
countiesTA = counties.project(TA)
yoloTA = yolo.project(TA)
railTA = rail.project(TA)
cityTA = city.project(TA)
```

Another check, let's see what county Davis is in, using two approaches. In the first one we get the centroid of Davis and do a point-in-polygon query.

```{code-cell} python
davis = cityTA.centroids()
i = davis.relate(countiesTA, "intersects").ravel()
countiesTA["NAME"][i]
```

An alternative approach is to intersect the two polygon SpatVectors.

```{code-cell} python
i = cityTA.intersect(countiesTA)
i["area"] = i.expanse()
i.values()
```

```{code-cell} python
ax = cityTA.plot(col="blue")
yoloTA.polys(ax=ax, border="red", lwd=3);
```

Our data suggest that we have a little sliver of Davis inside of Solano county (the county to the south of Yolo) --- but that is probably not correct. At least it would seem likely that the boundaries may be the same in reality.

Otherwise, everything looks OK. Now we can intersect rail and city, and make a buffer.

```{code-cell} python
davis_rail = railTA.intersect(cityTA)
```

Compute a 500 meter buffer around the railroads inside Davis:

```{code-cell} python
buf = railTA.buffer(500)
buf = buf.aggregate()
rail_buf = buf.intersect(cityTA)

ax = cityTA.plot(col="lightgray", figsize=(9, 5))
rail_buf.polys(ax=ax, col="lightblue", border="lightblue")
xlim, ylim = ax.get_xlim(), ax.get_ylim()
railTA.lines(ax=ax, col="black", lty="--", lwd=4)
cityTA.lines(ax=ax, col="black")
davis_rail.lines(ax=ax, col="red", lwd=4)
ax.set(xlim=xlim, ylim=ylim);
```

What is the percentage of the area of the city of Davis that is within 500 m of a railroad?

```{code-cell} python
(100 * rail_buf.expanse() / cityTA.expanse()).round()
```

## Proximity

Which park in Davis is furthest, and which is closest to the railroad? First get the parks data.

```{code-cell} python
parks = spat.vect(DATA + "rosu/parks.gpkg")
parksTA = parks.project(TA)
```

Now plot the parks that are the furthest and the nearest from a railroad.

```{code-cell} python
d = parksTA.distance(railTA)
dmin = d.min(axis=1)
parksTA["railDist"] = dmin

i = dmin.argmax()
j = dmin.argmin()
parksTA[[i, j]].values()
```

```{code-cell} python
ax = cityTA.plot(col="lightgray", border="lightgray", figsize=(9, 5))
xlim, ylim = ax.get_xlim(), ax.get_ylim()
railTA.lines(ax=ax, col="blue", lwd=3)
parksTA.polys(ax=ax, col="darkgreen")
parksTA[[i]].polys(ax=ax, col="red", border="red", lwd=3)
parksTA[[j]].polys(ax=ax, col="red", border="orange", lwd=3)
ax.set(xlim=xlim, ylim=ylim);
```

Another way to approach this is to first create a raster with distance to the railroad values. Here we compute the average distance to any place inside the park. You could also compute the distance to the border or the centroids of the parks.

```{code-cell} python
# use cityTA to set the geographic extent, and an arbitrary resolution
r = spat.rast(cityTA, nrows=50, ncols=100)

# rasterize the railroad lines
r = railTA.rasterize(r, 1)

# compute distance
d = r.distance()
d.names = ["dist"]

# extract distance values for polygons
dp = d.extract(parksTA, fun="mean", exact=True)

dp = pd.DataFrame({"park": parksTA["PARK"], "distance": dp["dist"]})
dp.sort_values("distance").head()
```

```{code-cell} python
ax = d.plot(figsize=(9, 5))
xlim, ylim = ax.get_xlim(), ax.get_ylim()
parksTA.lines(ax=ax, col="black")
railTA.lines(ax=ax, col="red", lty="--")
ax.set(xlim=xlim, ylim=ylim);
```

### Voronoi polygons

Here I compute Voronoi (or Thiessen) polygons for the centroids of the Davis parks. Each polygon shows the area that is closest to (the centroid of) a particular park.

```{code-cell} python
centr = parksTA.centroids()
v = centr.voronoi()
ax = v.plot()
centr.points(ax=ax, col="blue");
```

To keep the polygons within Davis.

```{code-cell} python
vc = v.intersect(cityTA)
ax = vc.plot(border="red", figsize=(9, 5))
parksTA.polys(ax=ax, col="green");
```

## Raster data

Raster data can be read with `spat.rast`.

```{code-cell} python
alt = spat.rast(DATA + "rosu/elevation.tif")
alt
```

### Query

Now extract elevation data for Yolo county.

```{code-cell} python
v = alt.extract(yolo, id=False)
v.plot.hist(bins=20, legend=False, color="lightgray", edgecolor="black",
            title="Elevation in Yolo county", xlabel="Elevation (m)");
```

Another approach:

```{code-cell} python
# cut out a rectangle (extent) of Yolo
yalt = alt.crop(yolo)
# "mask" out the values outside Yolo
ymask = yalt.mask(yolo)

# summary of the raster cell values
ymask.as_data_frame().describe()
```

```{code-cell} python
ax = ymask.plot()
yolo.lines(ax=ax, col="black");
```

## Exercise

We want to travel by train in Yolo county and we want to get as close as possible to a hilly area; whenever we get there we'll jump off the train. It turns out that the railroad tracks are not all connected; we will ignore that inconvenience.

Define "hilly" as some vague notion of a combination of high elevation and slope (in degrees). Use some of the methods you have seen above, as well as the method 'distance' to create a plot of distance from the railroad against hilliness. Make a map to illustrate the result, showing where you get off the train, where you go to, and what the elevation and slope profile would be if you follow the shortest (as the crow flies) path.

Bonus: use the `cost_dist` method to find the least-cost path between these two points (assign a cost to slope, perhaps using Tobler's hiking function).
