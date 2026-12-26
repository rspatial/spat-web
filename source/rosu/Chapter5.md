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

# Point pattern analysis

## Introduction

This page accompanies Chapter 5 of [O'Sullivan and Unwin (2010)](https://www.wiley.com/en-us/Geographic+Information+Analysis%2C+2nd+Edition-p-9780470288573).

We are using a dataset of crimes in a city. Start by reading the data. Note that the coordinates of these data are in feet.

```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import spat

DATA = "../../data/"
city = spat.vect(DATA + "city.gpkg")
crime = spat.vect(DATA + "crime.gpkg")
```

Here is a map of both datasets.
```{code-cell} python
ax = city.plot(col="lightblue", figsize=(9, 5))
crime.points(ax=ax, col="red", marker="+", cex=0.5);
```

To find out what we are dealing with, we can make a sorted table of the incidence of crime types.

```{code-cell} python
tb = pd.Series(crime["CATEGORY"]).value_counts()
tb
```

Let's get the coordinates of the crime data, and for this exercise, remove duplicate crime locations. These are the "events" we will use below (later we'll go back to the full data set).

```{code-cell} python
xy = crime.crds()
xy.shape
```

```{code-cell} python
xy = np.unique(xy, axis=0)
xy.shape
```

```{code-cell} python
xy[0:6]
```

## Basic statistics

Compute the mean center and standard distance for the crime data (see page 125 of OSU).

```{code-cell} python
# mean center
mc = xy.mean(axis=0)
# standard distance
sd = np.sqrt(((xy - mc)**2).sum() / len(xy))
mc, sd
```

Plot the data to see what we've got. I add a summary circle (as in Fig 5.2) by dividing the circle in 360 points and computing the bearing in radians. I do not think this is particularly helpful, but it might be in other cases. And it is always fun to figure out how to do this.

```{code-cell} python
ax = city.plot(col="lightblue", figsize=(9, 5))
crime.points(ax=ax, col="black", cex=0.25)
ax.plot(mc[0], mc[1], "*", color="red", ms=15)

# make a circle
bearing = np.radians(np.arange(361))
cx = mc[0] + sd * np.cos(bearing)
cy = mc[1] + sd * np.sin(bearing)
ax.plot(cx, cy, color="red", lw=2);
```

## Density

Here is a basic approach to computing point density. `expanse` returns the area in square meters. Because the coordinates of our data are in feet, and we will combine the density with distances in feet below, I express the area in square feet. `linear_units` is the size, in meters, of the unit of the coordinate reference system (0.3048 for feet).

```{code-cell} python
CityArea = city.expanse()[0] / city.linear_units**2
dens = len(xy) / CityArea
```

__Question 1a__: *What is the unit of* `dens`*?*

__Question 1b__: *What is the number of crimes per square km?*

To compute quadrat counts (as on p.127-130), I first create quadrats (a SpatRaster). I get the extent for the raster from the city polygon, and then assign an arbitrary resolution of 1000 (feet). (In real life one should always try a range of resolutions, I think).

```{code-cell} python
r = spat.rast(city, resolution=1000)
```

To find the cells that are in the city, and for easy display, I create polygons from the SpatRaster.

```{code-cell} python
r = city.rasterize(r, 1)
quads = r.as_polygons(aggregate=False)
ax = quads.plot(figsize=(9, 5))
crime.points(ax=ax, col="red", cex=0.25);
```

The number of events in each quadrat can be counted using the `rasterize` method. That method can be used to count the number of points within each cell, but also to compute statistics, such as the mean, based on the 'marks' (attributes).

```{code-cell} python
nc = crime.rasterize(r, fun="count", background=0)
nc.names = ["crimes"]
ax = nc.plot(type="continuous", figsize=(9, 4))
city.lines(ax=ax, col="white");
```

`nc` has crime counts. As we only have data for the city, the areas outside of the city need to be excluded. We can do that with the `mask` method.

```{code-cell} python
ncrimes = nc.mask(r)
ax = ncrimes.plot(type="continuous", figsize=(9, 4))
city.lines(ax=ax, col="black");
```

That looks better. Now let's get the frequencies.

```{code-cell} python
f = ncrimes.freq()[["value", "count"]]
f.head()
```

```{code-cell} python
f.plot.scatter("value", "count", color="black", xlabel="number of crimes", ylabel="number of quadrats");
```

Does this look like a pattern you would have expected?

Compute the average number of cases per quadrat.
```{code-cell} python
# number of quadrats
quadrats = f["count"].sum()
# number of cases
cases = (f["value"] * f["count"]).sum()
mu = cases / quadrats
mu
```

And create a table like Table 5.1 on page 130.
```{code-cell} python
ff = f.copy()
ff.columns = ["K", "X"]
ff["Kmu"] = ff["K"] - mu
ff["Kmu2"] = ff["Kmu"]**2
ff["XKmu2"] = ff["Kmu2"] * ff["X"]
ff.head()
```

The observed variance s^2^ is
```{code-cell} python
s2 = ff["XKmu2"].sum() / (ff["X"].sum() - 1)
s2
```

And the VMR is
```{code-cell} python
VMR = s2 / mu
VMR
```

__Question 2__: *What does this VMR score tell us about the point pattern?*

## Distance based measures

As we are using a *planar coordinate system* we can use the `pdist` function from the *scipy* package to compute the distances between pairs of points. Contrary to what the book says, if we were using longitude/latitude we could compute distance via spherical trigonometry functions. For example, see `spat.distance_points`.

```{code-cell} python
from scipy.spatial.distance import pdist, squareform

d = pdist(xy)
d.shape
```

I want to coerce the array with distances to a matrix, and ignore distances from each point to itself (the zeros on the diagonal).

```{code-cell} python
dm = squareform(d)
np.fill_diagonal(dm, np.nan)
dm[0:5, 0:5].round()
```

To get, for each point, the minimum distance to another event, we compute the minimum of each row. Think of the rows as each point, and the columns as all other points (vice versa could also work).

```{code-cell} python
dmin = np.nanmin(dm, axis=1)
dmin[0:6]
```

Now it is trivial to get the mean nearest neighbour distance according to formula 5.5, page 131.
```{code-cell} python
mdmin = dmin.mean()
mdmin
```

Do you want to know, for each point, *which* point is its nearest neighbour? Use the `argmin` function (but note that this ignores the possibility of multiple points at the same minimum distance).

```{code-cell} python
wdmin = np.nanargmin(dm, axis=1)
```

And what are the most isolated cases? That is, which cases are the furthest away from their nearest neighbor. Below I plot the top 25 cases.

```{code-cell} python
far25 = dmin.argsort()[::-1][0:25]
neighbors = wdmin[far25]

ax = city.plot(figsize=(9, 5))
crime.points(ax=ax, col="black", cex=0.1)
ax.plot(xy[far25, 0], xy[far25, 1], "o", color="blue")
ax.plot(xy[neighbors, 0], xy[neighbors, 1], "o", mfc="none", color="red")

# drawing the lines
for i, j in zip(far25, neighbors):
    ax.plot(xy[[i, j], 0], xy[[i, j], 1], color="red")
```

Note that some points, but actually not that many, are both isolated and a neighbor to another isolated point.

On to the *G* function.

```{code-cell} python
dmin.max()
```

```{code-cell} python
# get the unique distances (for the x-axis)
distance = np.unique(dmin.round())
# compute how many cases there are with distances smaller than each x
Gd = np.array([(dmin < x).sum() for x in distance])
# normalize to get values between 0 and 1
Gd = Gd / len(dmin)

plt.plot(distance, Gd, "o", mfc="none", color="black", ms=4)
plt.xlabel("distance")
plt.ylabel("Gd")
# to exclude the extremes
plt.xlim(0, 500);
```

These values are normally shown with a step function. *Matplotlib* has a function for that.

```{code-cell} python
plt.step(distance, Gd, where="post", color="black")
plt.xlabel("distance")
plt.ylabel("Gd")
plt.xlim(0, 500);
```

The steps are so small in our data, that you hardly see the difference.

I use the centers of previously defined raster cells to compute the *F* function.

```{code-cell} python
# get the centers of the 'quadrats' (raster cells)
p = r.as_points()
# compute distance from all crime sites to these cell centers
# "distance" returns meters, here we need feet
d2 = p.distance(crime) / city.linear_units

# the remainder is similar to the G function
mind = d2.min(axis=1)
Fdistance = np.arange(0, 3001, 10)
Fd = np.array([(mind < x).mean() for x in Fdistance])
plt.plot(Fdistance, Fd, color="black")
plt.xlabel("distance")
plt.ylabel("Fd");
```

Compute the expected distribution (formula 5.12 on page 145).

```{code-cell} python
def ef(d, lam):
    return 1 - np.exp(-1 * lam * np.pi * d**2)

x = np.arange(2001)
expected = ef(x, dens)
```

We can combine *F* and *G* on one plot.

```{code-cell} python
plt.plot(distance, Gd, color="red", label="$G_d$")
plt.plot(Fdistance, Fd, color="blue", label="$F_d$")
plt.plot(x, expected, color="black", label="expected")
plt.xlim(0, 1500)
plt.ylim(0, 1.1)
plt.xlabel("Distance")
plt.ylabel("F(d) or G(d)")
plt.legend(loc="lower right", frameon=False);
```

__Question 3__: *What does this plot suggest about the point pattern?*

Finally, we compute *K*. *K(d)* is the average number of other events within distance *d* of an event, divided by the density. Note that I use the original distances `d` here. It has the distance for each pair of points only once, so we need to multiply the counts with two.

```{code-cell} python
distance = np.arange(1, 30000, 100)
Kd = np.array([(d < x).sum() for x in distance])
Kd = 2 * Kd / (len(xy) * dens)
plt.plot(distance, Kd, color="black")
plt.xlabel("distance")
plt.ylabel("Kd");
```

__Question 4__: *Create a single random pattern of events for the city, with the same number of events as the crime data (object* `xy`*). Use method* `spat_sample`.

__Question 5__: *Compute the G function for the observed data, and plot it on a single plot, together with the G function for the theoretical expectation (formula 5.12).*

__Question 6__: *(Difficult!) Do a Monte Carlo simulation (page 149) to see if the 'mean nearest distance' of the observed crime data is significantly different from a random pattern. Use a 'for loop'. First write 'pseudo-code'. That is, say in natural language what should happen. Then try to write Python code that implements this.*

## Density and simulation

Above we did some basic point pattern analysis. Here we look at a few more advanced topics. There are packages that have functions for this. For *Python*, there is [pointpats](https://pysal.org/pointpats/); it is part of PySAL. The *R* package [spatstat](https://spatstat.org/) is the most complete software for point pattern analysis, and it is very well documented; see the [*R* version of this chapter](https://rspatial.org/analysis/8-pointpat.html). But most of what we need can be done with a few functions that use `spat` and *numpy*. It is good to understand how to go about that, because it may allow you to take things in directions that others have not gone.

### Kernel density

With kernel density estimation we get a smooth surface with the number of events per unit area. We can compute that with a raster with the number of events in each cell, and the `focal` method, using weights that decrease with distance. Here we use a Gaussian (normal) kernel. The standard deviation of that kernel (`sigma`) is the "bandwidth": the higher the value, the smoother the result.

First create a raster with a high spatial resolution, and the cells that are inside the city.

```{code-cell} python
r = spat.rast(city, resolution=200)
window = city.rasterize(r, 1)
```

A complication is that there are no crimes outside of the study area. As a result, the density would be underestimated near the borders. To correct for that, the sum of the weights is only computed for cells that are inside the study area.

```{code-cell} python
def gauss(sigma, res):
    # matrix with weights for a Gaussian kernel
    n = np.ceil(3 * sigma / res)
    d = np.arange(-n, n + 1) * res
    g = np.exp(-d**2 / (2 * sigma**2))
    w = np.outer(g, g)
    return w / w.sum()

def smooth(x, sigma, window):
    w = gauss(sigma, window.res[0])
    # sum of the values, weighted by distance
    x = x.cover(values=0).mask(window)
    s = x.focal(w, "sum", na_rm=True)
    # sum of the weights of the cells inside the window
    e = window.focal(w, "sum", na_rm=True)
    return (s / e).mask(window)

count = crime.rasterize(r, fun="count", background=0)
sigma = 1850
ds = smooth(count, sigma, window)

# from the number of crimes per cell to the number per square foot
area = r.res[0] * r.res[1]
ds = ds / area
ds.names = ["density"]
ds.plot(main="crime density", figsize=(9, 4));
```

Density is the number of points per unit area. Let's check if the numbers make sense, by adding them up and multiplying with the area of the raster cells.

```{code-cell} python
len(crime), ds.global_("sum", na_rm=True)["sum"][0] * area
```

Looks about right.

### Interpolating census data

Here's another example. We can interpolate population density from (2000) census data; assigning the values to the centroid of a polygon (as explained in the book, but not a great technique). We use a SpatVector with census data.

```{code-cell} python
census = spat.vect(DATA + "rosu/census2000.gpkg")
```

To compute population density for each census block, we first need to get the area of each polygon. I compute the area in km<sup>2</sup>, and then compute population density (persons per km<sup>2</sup>) from `POP2000` and the area.

```{code-cell} python
census["area"] = census.expanse(unit="km")
census["dens"] = census["POP2000"] / census["area"]
```

Now to get the centroids of the census blocks.

```{code-cell} python
p = census.centroids()
p
```

To create the "window" (the study area) we dissolve all polygons into a single polygon.

```{code-cell} python
win = census.aggregate()
```

Let's look at what we have:

```{code-cell} python
ax = census.plot(figsize=(8, 6))
p.points(ax=ax, col="red", cex=0.25)
win.lines(ax=ax, col="blue", lwd=2);
```

There is a polygon that has a centroid that is outside of the polygon. This can happen with, e.g., kidney shaped polygons. Let's find this point.

```{code-cell} python
i = p.relate(win, "intersects").ravel()
np.flatnonzero(~i)
```

Let's see where it is:

```{code-cell} python
ax = census.plot(figsize=(8, 6))
p.points(ax=ax, col="black", cex=0.25)
p[~i].points(ax=ax, col="red", cex=2);
```

To only use points that intersect with the window polygon, that is, where `i` is `True`:

```{code-cell} python
p = p[i]
```

And to get a smooth interpolation of population density, we compute an average of the values, weighted by the distance to the points. That is, we divide the smoothed sum of the values by the smoothed number of points. In this case we use the average for the points that are in the same cell. Try some other values for the bandwidth (`sigma`).

```{code-cell} python
rc = spat.rast(win, resolution=400)
wc = win.rasterize(rc, 1)
total = p.rasterize(rc, "dens", "sum")
n = p.rasterize(rc, fun="count")

sigma = 3000
s = smooth(total, sigma, wc) / smooth(n, sigma, wc)
s.names = ["popdens"]
ax = s.plot(figsize=(8, 5))
city.lines(ax=ax, col="white", lwd=1);
```

Population density could establish the "population at risk" (to commit a crime) for certain crimes, but not for others.

### Types of crime

Maps with the city limits and the incidence of 'auto theft', 'drunk in public', 'DUI', and 'Arson'.

```{code-cell} python
offenses = ["Auto Theft", "Drunk in Public", "DUI", "Arson"]

fig, axes = plt.subplots(2, 2, figsize=(10, 5.5), layout="constrained")
for name, ax in zip(offenses, axes.flat):
    city.plot(ax=ax, axes=False)
    crime[crime["CATEGORY"] == name].points(ax=ax, col="red", cex=0.5)
    ax.set_title(name)
```

The crime density by category:

```{code-cell} python
fig, axes = plt.subplots(2, 2, figsize=(10, 5.5), layout="constrained")
for name, ax in zip(offenses, axes.flat):
    n = crime[crime["CATEGORY"] == name].rasterize(r, fun="count", background=0)
    x = smooth(n, 1850, window) / area
    x.plot(ax=ax, axes=False, main=name, legend=False)
```

### K-plots

And produce K-plots (with an envelope) for 'drunk in public' and 'Arson'. The envelope is created by simulation: we create 99 random patterns, with the same number of points in the same area, and compute the K function for each of these. The gray area shows the lowest and highest value that we got for these random patterns. Can you explain what these plots mean?

```{code-cell} python
from scipy.spatial.distance import cdist

def Kfun(a, b, d):
    # average number of points in b within distance d from the points in a,
    # divided by the density
    x = cdist(a, b)
    # ignore the distance of a point to itself
    same = len(a) if a is b else 0
    n = np.array([(x <= i).sum() - same for i in d])
    return n / len(a) / (len(b) / CityArea)

def points(category):
    x = crime[crime["CATEGORY"] == category]
    # only use the points that are inside the city
    return x[x.relate(city, "intersects").ravel()].crds()

def simulate(n):
    return city.spat_sample(n, "random").crds()

drunk = points("Drunk in Public")
arson = points("Arson")
dist = np.arange(0, 3500, 50)

simdrunk = []
simarson = []
for i in range(99):
    x = simulate(len(drunk))
    simdrunk.append(Kfun(x, x, dist))
    x = simulate(len(arson))
    simarson.append(Kfun(x, x, dist))
```

```{code-cell} python
def plotK(K, sim, title, ax):
    ax.fill_between(dist, np.min(sim, axis=0), np.max(sim, axis=0), color="lightgray")
    ax.plot(dist, np.pi * dist**2, "--", color="red", label="expected")
    ax.plot(dist, K, color="black", label="observed")
    ax.set(xlabel="distance", ylabel="K(d)", title=title)
    ax.legend(loc="upper left")

fig, axes = plt.subplots(1, 2, figsize=(10, 4.5), layout="constrained")
plotK(Kfun(drunk, drunk, dist), simdrunk, "Drunk in public", axes[0])
plotK(Kfun(arson, arson, dist), simarson, "Arson", axes[1])
```

The observed values are not corrected for edge effects (the neighbors of points near the border of the city may be outside the city). That is why the envelope is a bit below the expected value for larger distances. But that applies to both the observed and to the simulated patterns, so we can compare these.

### Population density and crime

Let's try to answer the question you have been wanting to answer all along. Is population density a good predictor of being (booked for) "drunk in public" and for "Arson"? One approach is to do a Kolmogorov-Smirnov test, using population density (`s`, computed above) as a covariate. We compare the population density at the locations of the crimes, with the population density of all the cells in the city.

```{code-cell} python
from scipy.stats import ks_2samp

sc = s.crop(city).mask(city)
allcells = sc.values()
allcells = allcells[~np.isnan(allcells)]

def kstest(xy):
    v = s.extract(xy, id=False)["popdens"].dropna()
    return ks_2samp(v, allcells)

kstest(arson)
```

```{code-cell} python
kstest(drunk)
```

__Question 7__: *Why is the result surprising, or not surprising?*

We can also compare the patterns for "drunk in public" and for "Arson". With the "cross K function" we look at the number of "Arson" events within a certain distance of the "Drunk in Public" events.

```{code-cell} python
sim = [Kfun(simulate(len(drunk)), simulate(len(arson)), dist) for i in range(50)]

fig, ax = plt.subplots(figsize=(6, 5))
plotK(Kfun(drunk, arson, dist), sim, "Drunk in public and Arson", ax)
```

Much more about point pattern analysis, with spatstat, is [available here](https://research.csiro.au/software/r-workshop-notes/).
