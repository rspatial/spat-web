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

# Scale and distance

## Introduction

Scale, aggregation, and distance are key concepts in spatial data analysis that can be difficult to come to grips with. This chapter first discusses scale and the related concepts of resolution, aggregation and zonation. The second part of the chapter discusses distance and adjacency.

## Scale and resolution

The term "scale" is tricky. In its narrow geographic sense, it is the ratio of a distance on a (paper) map to the actual distance. So if a distance of 1 cm on map "A" represents 100 m in the real world, the map scale is 1/10,000 (1:10,000 or 0.0001). If 1 cm on map "B" represents 10 km in the real world, the scale of that map is 1/1,000,000. The first map "A" would have a relatively large scale (and high resolution) as compared to the second map "B", that would have a small scale (and low resolution). It follows that if the size of maps "A" and "B" were the same, map "B" would represent a much larger area (would have a much larger "spatial extent"). For that reason, most people would refer to map "B" as having a "larger scale". That is technically wrong, but there is not much point in fighting that, and it is simply best to avoid the term "scale", and certainly "small scale" and "large scale", because that technically means the opposite of what most people think. *If* you want to use these terms, you should probably use them how they are commonly understood; unless you are among cartographers, of course.

Now that mapping has become a computer based activity, scale is even more treacherous. You can use the same data to make maps of different sizes. These would all have a different scale. With digital data, we are more interested in the "inherent" or "measurement" scale of the data. This is sometimes referred to as "grain" but I use "(spatial) resolution". In the case of raster data the notion of resolution is straightforward: it is the size of the cells. For vector data resolution is not as well defined, and it can vary largely within a data set, but you can think of it as the average distance between the nodes (coordinate pairs) of the lines or polygons. Point data do not have a resolution, unless cases that are within a certain distance of each other are merged into a single point (the geographic objects represented by points actually do cover some area; so the average size of those areas could also be a measure of interest, but it typically is not).

In the digital world it is easy to create a "false resolution", either by dividing raster cells into 4 or more smaller cells, or by adding nodes in-between nodes of polygons. Imagine having polygons with soils data for a country. Let's say that these polygons cover, on average, an area of 100 * 100 = 10,000 km^2^. You can transfer the soil properties associated with each polygon, e.g. pH, to a raster with 1 km^2^ spatial resolution; and you might now (incorrectly) say that you have a 1 km^2^ spatial resolution soils map. So we need to distinguish the resolution of the representation (data) and the resolution of the measurements or estimates. The lowest of the two is the one that matters.

Why does scale/resolution matter?

First of all, different processes have different spatial and temporal scales at which they operate ([Levin, 1992](https://doi.org/10.2307/1941447)) --- in this context, scale refers both to "extent" and "resolution". Processes that operate over a larger extent (e.g., a forest) can be studied at a larger resolution (trees) whereas processes that operate over a smaller extent (e.g. a tree) may need to be studied at the level of leaves.

From a practical perspective: it affects our estimates of length and size. For example if you wanted to know the length of the coastline of Britain, you could use the length of a spatial dataset representing that coastline. You could get rather different numbers depending on the data set used. The higher the resolution of the spatial data, the longer the coastline would appear to be. This is not just a problem of the representation (the data). Also at a theoretical level, one can argue that the length of the coastline is not defined, as it becomes infinite if your resolution approaches zero. This is illustrated [here](../cases/2-coastline.md).

Resolution also affects our understanding of relationships between variables of interest. In terms of data collection this means that we want data to be at the highest spatial (and temporal) resolution possible (affordable). We can *aggregate* our data to lower resolutions, but it is not nearly as easy, or even impossible to correctly *disaggregate* ("downscale") data to a higher resolution.

## Zonation

Geographic data are often aggregated by zones. While we would like to have data at the most granular level that is possible or meaningful (individuals, households, plots, sites), reality is that we often can only get data that are aggregated. Rather than having data for individuals, we may have mean values for all inhabitants of a census district. Data on population, disease, income, or crop yield, is typically available for entire countries, for a number of sub-national units (e.g. provinces), or a set of raster cells.

The areas used to aggregate data are arbitrary (at least relative to the data of interest). The way the borders of the areas are drawn (how large, what shape, where) can strongly affect the patterns we see and the outcome of data analysis. This is sometimes referred to as the "Modifiable Areal Unit Problem" (MAUP). The problem of analyzing aggregated data is referred to as "Ecological Inference".

To illustrate the effect of zonation and aggregation, I create a region with 1000 households. For each household we know where they live and what their annual income is. I then aggregate the data to a set of zones.

The income distribution data:
```{code-cell} python
import numpy as np
import matplotlib.pyplot as plt
import spat

rng = np.random.default_rng(0)
xy = rng.uniform(0, 100, (1000, 2))
income = rng.random(1000) * np.abs((xy[:, 0] - 50) * (xy[:, 1] - 50)) / 500
```

Inspect the data, both spatially and non-spatially. The first two plots show that there are many poor people and a few rich people. The third shows that there is a clear spatial pattern in where the rich and the poor live.

```{code-cell} python
fig, axes = plt.subplots(1, 3, figsize=(10, 3.5), layout="constrained")
axes[0].scatter(range(1000), np.sort(income), c=np.sort(income), cmap="YlGn", s=5)
axes[0].set_ylabel("income")
axes[1].hist(income, bins=np.arange(0, 5.5, 0.5), color="lightgreen", edgecolor="black")
axes[2].scatter(xy[:, 0], xy[:, 1], s=10 * income, c=income, cmap="YlGn");
```

Income inequality is often expressed with the Gini coefficient.

```{code-cell} python
n = len(income)
i = np.arange(1, n + 1)
G = (2 * (np.sort(income) * i).sum() / income.sum() - (n + 1)) / n
G
```

Now assume that the household data was grouped by some kind of census districts. I create different districts, in our case rectangular raster cells, and compute mean income for each district.

```{code-cell} python
v = spat.vect(xy)
v["income"] = income

def district(nrows, ncols):
    r = spat.rast(ncols=ncols, nrows=nrows, xmin=0, xmax=100, ymin=0, ymax=100, crs="local")
    r = v.rasterize(r, "income", "mean")
    r.names = ["income"]
    return r

r1 = district(4, 1)
r2 = district(1, 4)
r3 = district(2, 2)
r4 = district(3, 3)
r5 = district(5, 5)
r6 = district(10, 10)
```

Have a look at the plots of the income distribution and the sub-regional averages.

```{code-cell} python
fig, axes = plt.subplots(2, 3, figsize=(10, 5.5), layout="constrained")
for r, ax in zip([r1, r2, r3, r4, r5, r6], axes.flat):
    r.plot(type="continuous", ax=ax, main=" ")
```

It is not surprising to see that the smaller the regions get, the better the real pattern is captured. But in all cases, the histograms show that we do not capture the full income distribution (compare to the histogram with the data for individuals).

```{code-cell} python
fig, axes = plt.subplots(1, 3, figsize=(10, 3.5), layout="constrained")
for r, ax in zip([r4, r5, r6], axes):
    ax.hist(r.values(), bins=np.arange(0, 5.5, 0.5), color="lightgreen", edgecolor="black")
```

## Distance

Distance is a numerical description of how far apart things are. It is the most fundamental concept in geography. After all, Waldo Tobler's First Law of Geography states that "everything is related to everything else, but near things are more related than distant things". But how far away are things? That is not always as easy a question as it seems. Of course we can compute distance "as the crow flies" but that is often not relevant. Perhaps you need to also consider national borders, mountains, or other barriers. The distance between A and B may even be asymmetric, meaning that the distance from A to B is not the same as from B to A (for example, the President of the United States can call me, but I cannot call him (or her)), or because you go faster when walking downhill than when walking uphill.

### Distance matrix

Distances are often described in a "distance matrix". In a distance matrix we have a number for the distance between all objects of interest. If the distance is symmetric, we only need to fill half the matrix.

Let's create a distance matrix from a set of points. Set up the data, using x-y coordinates for each point:
```{code-cell} python
import pandas as pd

names = list("ABCDEF")
pts = np.array([[40, 43], [101, 1], [111, 54], [104, 65], [60, 22], [20, 2]])
pd.DataFrame(pts, index=names, columns=["x", "y"])
```

Plot the points and labels:
```{code-cell} python
plt.plot(pts[:, 0], pts[:, 1], "o", color="red")
for name, (x, y) in zip(names, pts):
    plt.text(x + 3, y + 3, name)
plt.xlim(0, 120)
plt.ylim(0, 120)
plt.xlabel("X")
plt.ylabel("Y");
```

You can use the `pdist` function of the *scipy* package to compute the distances between all pairs of points, with a data set of any dimension. It returns an array with the distances (between points 0 and 1, 0 and 2, ..., 4 and 5).

```{code-cell} python
from scipy.spatial.distance import pdist, squareform

dis = pdist(pts)
dis
```

We can check that for the first point using Pythagoras' theorem.
```{code-cell} python
np.sqrt((40 - 101)**2 + (43 - 1)**2)
```

We can transform this into a (square) distance matrix.
```{code-cell} python
D = squareform(dis)
D.round()
```

Distance matrices are used in all kinds of non-geographical applications. For example, they are often used to create cluster diagrams (dendrograms).

__Question 1__: *Show Python code to make a cluster dendrogram summarizing the distances between these six sites, and plot it. See* `scipy.cluster.hierarchy.dendrogram`.

### Distance for longitude/latitude coordinates

Now consider that the values in `pts` were coordinates in degrees (longitude/latitude). Then the cartesian distance as computed by the `pdist` function would be incorrect. In that case we can use the `distance_points` function from the `spat` package, with `lonlat=True`.

```{code-cell} python
gdis = spat.distance_points(pts, pts, lonlat=True)
gdis.round()
```

__Question 2__: *What is the unit of the values in `gdis`?*

## Spatial influence

An important step in spatial statistics and modelling is to get a measure of the spatial influence between geographic objects. This can be expressed as a function of adjacency or (inverse) distance, and is often expressed as a spatial weights matrix. Influence is of course very complex and cannot really be measured and it can be estimated in many ways. For example the influence between a set of polygons (countries) can be expressed as having a shared border or not (being adjacent); as the "crow-fly" distance between their centroids; or as the lengths of a shared border, and in other ways.

### Adjacency

Adjacency is an important concept in some spatial analysis. In some cases objects are considered adjacent when they "touch", e.g. neighboring countries. It can also be based on distance. This is the most common approach when analyzing point data.

We create an adjacency matrix for the point data analysed above. We define points as "adjacent" if they are within a distance of 50 from each other. Given that we have the distance matrix `D` this is easy to do.
```{code-cell} python
a = D < 50
a
```

In adjacency matrices the diagonal values are often set to `nan` (we do not consider a point to be adjacent to itself). And `True/False` values are commonly stored as `1/0` (this is equivalent, and we can make this change by changing the data type to `float`; we cannot use integers because these cannot be missing).

```{code-cell} python
Adj50 = a.astype(float)
np.fill_diagonal(Adj50, np.nan)
Adj50
```

### Two nearest neighbours

What if you wanted to compute the "two nearest neighbours" (or three, or four) adjacency-matrix? Here is how you can do that. For each row, we first get the column numbers in order of the values in that row (that is, the numbers indicate how the values are ordered).

```{code-cell} python
cols = D.argsort(axis=1)
```

And then get the second and third column (why not the first one?)
```{code-cell} python
cols = cols[:, 1:3]
cols
```

As we now have the column numbers, we can make the row-column pairs that we want.

```{code-cell} python
rows = np.repeat(range(6), 2)
cols = cols.ravel()
np.column_stack([rows, cols])[0:6]
```

We use these pairs as indices to change the values in matrix `Ak3`.
```{code-cell} python
Ak3 = Adj50 * 0
Ak3[rows, cols] = 1
Ak3
```

### Weights matrix

Rather than expressing spatial influence as a binary value (adjacent or not), it is often expressed as a continuous value. The simplest approach is to use inverse distance (the further away, the lower the value).

```{code-cell} python
with np.errstate(divide="ignore"):
    W = 1 / D
W.round(4)
```

Such a "spatial weights" matrix is often "row-normalized", such that the sum of weights for each row in the matrix is the same. First we get rid of the `inf` values by changing them to `nan`. (Where did the `inf` values come from?)

```{code-cell} python
W[~np.isfinite(W)] = np.nan
```

Then compute the row sums.
```{code-cell} python
rtot = np.nansum(W, axis=1)
rtot
```

And divide the rows by their totals and check if the row sums add up to 1.
```{code-cell} python
W = W / rtot[:, None]
np.nansum(W, axis=1)
```

The values in the columns do not add up to 1.
```{code-cell} python
np.nansum(W, axis=0)
```

### Spatial influence for polygons

Above we looked at adjacency for a set of points. Here we look at it for polygons. The difference is that polygons can be considered adjacent because they share a border ("rook's case") or at least one point on their borders ("queen's case"). We use the cantons of Luxembourg.

```{code-cell} python
DATA = "../../data/"
p = spat.vect(DATA + "lux.shp")
```

We create a "rook's case" neighbors matrix.

```{code-cell} python
wr = p.adjacent("rook", pairs=False)
wr.shape
```

```{code-cell} python
wr[0:6, 0:11]
```

Compute the number of neighbors for each area.

```{code-cell} python
i = wr.sum(axis=1)
i
```

Express as percentage
```{code-cell} python
100 * pd.Series(i).value_counts(normalize=True).sort_index().round(3)
```

Plot the links between the polygons.
```{code-cell} python
def lines(nb, ax, **kwargs):
    # draw a line for each pair
    xy = p.centroids().crds()
    for i, j in nb:
        ax.plot(xy[[i, j], 0], xy[[i, j], 1], **kwargs)

nb = p.adjacent("rook")
ax = p.plot(border="blue")
lines(nb, ax, color="red", lw=2)
```

Now some alternative approaches to compute "spatial influence".

Distance based:
```{code-cell} python
v = p.centroids()
wd10 = v.nearby(distance=10000)
wd25 = v.nearby(distance=25000)
```

Nearest neighbors. In this case `nearby` returns a matrix with a row for each polygon, and a column for each of the *k* neighbors.
```{code-cell} python
k3 = v.nearby(k=3)
k6 = v.nearby(k=6)
k3[0:6]
```

To be able to plot these, we transform them to a two-column matrix with pairs (from, to), like the ones we created above.
```{code-cell} python
def pairs(k):
    n = k.shape[1] - 1
    return np.column_stack([np.repeat(k[:, 0], n), k[:, 1:].ravel()])

k3 = pairs(k3)
k6 = pairs(k6)
k3[0:6]
```

And now we plot some of these, with a function.

```{code-cell} python
fig, axes = plt.subplots(1, 3, figsize=(10, 5), layout="constrained")
for w, name, ax in zip([nb, wd25, k3], ["adjacency", "25 km", "k=3"], axes):
    p.plot(border="white", axes=False, ax=ax)
    lines(w, ax, color="red", lw=2)
    ax.set_title(name)
```

## Raster based distance metrics

With raster data, we can compute the distance from each cell to one or more objects. The result can be used, for example, as a predictor variable in a model. Here we use elevation data for Luxembourg, and the first centroid created above.

### distance

The simplest case is the distance "as the crow flies". For longitude/latitude data, `distance` returns meters.

```{code-cell} python
elv = spat.rast(DATA + "elev.tif")
start = v[[0]]
rd = elv.distance(start)
rd = rd.mask(elv) / 1000
ax = rd.plot(main="distance (km)")
start.points(ax=ax, col="red", cex=2);
```

### cost distance

It is not equally easy to travel everywhere. We can express that with a "friction" (cost) surface, that has the cost of traveling one unit of distance (here meters) through each cell. The cost distance is the lowest accumulated cost of getting to a place. To illustrate this, we create a friction surface that increases with the slope of the terrain. The numbers used are arbitrary. The place to start from is indicated by setting the friction of that cell to a "target" value, zero in this case.

```{code-cell} python
slp = elv.terrain("slope")
friction = 1 + slp / 2
cell = friction.cell_from_xy(start.crds()).astype(int)
friction = friction.set_values(0, cells=cell)
cd = friction.cost_dist(target=0) / 1000
ax = cd.plot(main="cost distance")
start.points(ax=ax, col="red", cex=2);
```

### resistance distance

The cost distance only considers the single best path. The "resistance distance" considers all possible paths between two places, by analogy with the flow of an electrical current through a network of resistors: the more alternative paths there are, the smaller the resistance distance. It is used, for example, in ecology, to study the connectivity between populations. See the [Circuitscape](https://circuitscape.org/) software, and the `commuteDistance` function in the *R* package `gdistance`.
