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

# 3. Analyzing species distribution data

## Introduction

In this case-study I show some techniques that can be used to analyze species distribution data with *Python*. Before going through this document you should at least be somewhat familiar with *Python* and [spatial data manipulation in *Python*](../spatial/index.rst). This document is based on an analysis of the distribution of wild potato species by Hijmans and Spooner (2001). Wild potatoes (Solanaceae; *Solanum* sect. *Petota*) are relatives of the cultivated potato. There are nearly 200 different species that occur in the Americas.

## Import and prepare data

These are the packages we use, and the location of the data.

```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import spat

DATA = "../../data/"
```

The data are in a csv file (comma-separated values). We can read it with:

```{code-cell} python
v = pd.read_csv(DATA + "cases/wildpot.csv", low_memory=False)
```

The coordinates in `v` are expressed in degrees, minutes, seconds (in separate columns, fortunately). We need to compute longitude and latitude as single decimal numbers.

```{code-cell} python
# first coerce character values to numbers
for i in ["LongD", "LongM", "LongS", "LatD", "LatM", "LatS"]:
    v[i] = pd.to_numeric(v[i], errors="coerce")

v["lon"] = -1 * (v["LongD"] + v["LongM"] / 60 + v["LongS"] / 3600)
v["lat"] = v["LatD"] + v["LatM"] / 60 + v["LatS"] / 3600

# Southern hemisphere gets a negative sign
v.loc[v["LatH"] == "S", "lat"] *= -1
v.head()
```

Get a SpatVector with most of the countries of the Americas.
```{code-cell} python
cn = spat.vect(DATA + "cases/pt_countries.gpkg")
cn
```

Make a quick map.

```{code-cell} python
ax = cn.plot(figsize=(7, 7))
ax.plot(v["lon"], v["lat"], ".", ms=2, color="red")
ax.set_xlim(-120, -40)
ax.set_ylim(-40, 40);
```

And create a SpatVector for the potato data.
```{code-cell} python
sp = spat.vect(v, geom=["lon", "lat"], crs="+proj=longlat +datum=WGS84")
```

## Summary statistics

We are first going to summarize the data by country. We can use the country variable in the data, or extract that from the countries SpatVector.

```{code-cell} python
v["COUNTRY"].value_counts()
```

```{code-cell} python
# note Peru and PERU
v["COUNTRY"] = v["COUNTRY"].str.upper()
v["COUNTRY"].value_counts()
```

```{code-cell} python
# same fix for the SpatVector
sp["COUNTRY"] = v["COUNTRY"].to_numpy()
```

Below we determine the country using a spatial query, using the `intersect` method. Both datasets have a variable called "COUNTRY". To avoid confusion, we first change the name of that variable in the potato data.
```{code-cell} python
pc = sp.subset(cols="COUNTRY")
pc.names = ["ptCountry"]
vv = pc.intersect(cn)
vv.values().head()
```

```{code-cell} python
vv.values()["COUNTRY"].value_counts()
```

```{code-cell} python
# number of points that are not in any of the polygons
len(sp) - len(vv)
```

This table is similar to the previous table, but it is not the same. A few points are missing because they are in the ocean, or on a small island that is missing from the polygon data. Let's find the records that are not in the same country according to the original data and the spatial query.

```{code-cell} python
# first fix some spelling differences
fix = {"UNITED STATES, THE": "UNITED STATES", "BRASIL": "BRAZIL"}
d = vv.values()
d["COUNTRY"] = d["COUNTRY"].replace(fix)

i = np.flatnonzero(d["ptCountry"] != d["COUNTRY"])
d.iloc[i]
```

```{code-cell} python
ax = cn.plot(figsize=(7, 7))
sp.points(ax=ax, col="blue", cex=0.25)
vv[i].points(ax=ax, col="red", marker="x")
ax.set_xlim(-120, -40)
ax.set_ylim(-40, 40);
```

All observations that are in a different country than their attribute data suggest are very close to an international border. That suggests that the coordinates of the potato locations are not very precise (or the borders are inexact). Otherwise, this is reassuring (and atypical). There are often several inconsistencies, and it can be hard to find out whether the locality coordinates are wrong or whether the borders are wrong; but further inspection is warranted in those cases.

We can compute the number of species for each country.
```{code-cell} python
spc = v.groupby("COUNTRY")["SPECIES"].nunique().rename("nspp").reset_index()

# merge with country SpatVector --- fix the names in the polygons this time
cn["COUNTRY"] = pd.Series(cn["COUNTRY"]).replace(fix).to_numpy()

cns = cn.merge(spc, on="COUNTRY", how="inner")

# group the number of species into classes, and sort by number of species
cns["species"] = pd.cut(cns["nspp"], [0, 5, 10, 20, 30, 40, 90]).astype(str)
cns = cns[np.argsort(cns["nspp"])]

ax = cn.plot(col="none", figsize=(7, 7))
cns.plot("species", col="YlGn", ax=ax);
```

The map shows that Peru is the country with most potato species, followed by Bolivia and Mexico. We can also tabulate the number of occurrences of each species in each country.

```{code-cell} python
tb = pd.crosstab(v["COUNTRY"], v["SPECIES"])
# a big table
tb.shape
```

```{code-cell} python
# show two columns
tb.iloc[:, 1:3]
```

Because the countries have such different sizes and shapes, the comparison is not fair (larger countries will have more species, on average, than smaller countries). Some countries are also very large, hiding spatial variation. To map the number of species, it is in most cases better to use a raster (grid) with cells of equal area, and that is what we will do next.

## Projecting spatial data

To use a raster with equal-area cells, the data need to be projected to an equal-area coordinate reference system (CRS). If the longitude/latitude data were used, cells of, say, 1 square degree would get smaller as you move away from the equator: think of the meridians (vertical lines) on the globe getting closer to each other as you go towards the poles.

For small areas, particularly if they only span a few degrees of longitude, UTM can be a good CRS, but in this case we will use a CRS that can be used for a complete hemisphere: Lambert Azimuthal Equal Area. For this CRS, you must choose a map origin for your data. This should be somewhere in the center of the points, to minimize the distance (and hence distortion) from any point to the origin. In this case, a reasonable location is (-80, 0).

```{code-cell} python
# the CRS we want
laea = "+proj=laea +lat_0=0 +lon_0=-80"
clb = cn.project(laea)
pts = sp.project(laea)
ax = clb.plot(figsize=(6, 7))
pts.points(ax=ax, col="red", cex=0.25);
```

Note that the shape of the countries is now much more similar to their shape on a globe than before we projected the data. You can also see that the coordinate system has changed by looking at the numbers on the axes. These express the distance from the origin (-80, 0) in meters.

## Species richness

Let's determine the distribution of species richness using a raster. First we need an empty 'template' raster that has the correct extent and resolution. Here I use 200 by 200 km cells.

```{code-cell} python
# 200 km = 200000 m
r = spat.rast(clb, resolution=200000)
```

Now compute the species richness (the number of species) for each cell.

```{code-cell} python
# the cell number for each point
cells = r.cell_from_xy(pts.crds())
# number of unique species by cell
n = pd.Series(pts["SPECIES"]).groupby(cells).nunique()

rich = spat.rast(r, vals=np.nan)
rich = rich.set_values(n, cells=n.index.astype(int))
rich.names = ["richness"]
ax = rich.plot(figsize=(6, 7))
clb.lines(ax=ax, col="black", lwd=0.5);
```

Now we make a raster of the number of observations.

```{code-cell} python
obs = pts.rasterize(r, fun="count")
obs.names = ["observations"]
ax = obs.plot(figsize=(6, 7))
clb.lines(ax=ax, col="black", lwd=0.5);
```

A cell by cell comparison of the number of species and the number of observations.

```{code-cell} python
plt.plot(obs.values(), rich.values(), "o", mfc="none", color="black")
plt.xlabel("Observations")
plt.ylabel("Richness");
```

Clearly there is an association between the number of observations and the number of species. It may be that the number of species in some places is inflated just because more research was done there.

The problem is that this association will almost always exist. When there are only a few species in an area, researchers will not continue to go there to increase the number of (redundant) observations. However, in this case, the relationship is not as strong as it can be, and there is a clear pattern in the species richness map; it is not characterized by sudden, random-like changes in richness (it looks like there is spatial autocorrelation, which is a good thing). Ways to correct for this 'collector-bias' include the use of techniques such as 'rarefaction' and 'richness estimators'.

There are often gradients of species richness over latitude and altitude. Here is how you can make a plot of the latitudinal gradient in species richness.

```{code-cell} python
d = v[["lat", "SPECIES"]].copy()
d["lat"] = d["lat"].round()
g = d.groupby("lat")["SPECIES"].nunique()
plt.plot(g.index, g, "o", mfc="none", color="black")
# moving average
plt.plot(g.index, g.rolling(3, center=True).mean(), color="black")
plt.xlabel("latitude")
plt.ylabel("number of species");
```

__Question__: *The distribution of species richness has two peaks. What would explain the low species richness between -5 and 15 degrees?*

## Range size

Let's estimate range sizes of the species. Hijmans and Spooner use two measures: (1) maxD, the maximum distance between any pair of points for a species; and (2) CA50, the total area covered by circles with a radius of 50 km around each location where a species was observed. Here, I also add the convex hull. I am using the projected coordinates, but it is also possible to compute these things from the original longitude/latitude data.

Compute maxD for each species.
```{code-cell} python
spp = pd.unique(pts["SPECIES"])
maxD = np.full(len(spp), np.nan)
for i, s in enumerate(spp):
    # get the coordinates for species 's'
    p = pts[pts["SPECIES"] == s]
    if len(p) < 2:
        continue
    # the largest value in the distance matrix
    maxD[i] = p.distance().max()

def sortplot(x, ylab):
    # sort from high to low, without the missing values
    x = np.sort(x[~np.isnan(x)])[::-1]
    plt.plot(x, "o", mfc="none", color="black")
    plt.xlabel("rank")
    plt.ylabel(ylab)

# Note the typical J shape
sortplot(maxD / 1000, "maxD (km)")
```

Compute CA50.
```{code-cell} python
CA = np.full(len(spp), np.nan)
for i, s in enumerate(spp):
    p = pts[pts["SPECIES"] == s]
    # run "circles" model
    m = p.buffer(50000).aggregate()
    CA[i] = m.expanse()[0]

# standardize to the size of one circle
CA = CA / (np.pi * 50000**2)
sortplot(CA, "CA50")
```

Make convex hull range polygons.

```{code-cell} python
hull = {}
for i, s in enumerate(spp):
    p = pts[pts["SPECIES"] == s]
    # need at least three (unique) points for hull
    if len(np.unique(p.crds(), axis=0)) > 2:
        h = p.hull(type="convex")
        if h.geomtype == "polygons":
            hull[i] = h
```

Plot the hulls. (You cannot make a hull if you do not have at least three points.)
```{code-cell} python
# combine them
hh = spat.vect(list(hull.values()))
hh.plot(col="none");
```

Get the area for each hull.

```{code-cell} python
ahull = hh.expanse()
sortplot(ahull / 1000000, "Area of convex hull (km$^2$)")
```

To get a value (even if `nan`) for all species:
```{code-cell} python
cHull = np.full(len(spp), np.nan)
cHull[list(hull.keys())] = ahull
```

Compare all three measures.
```{code-cell} python
d = pd.DataFrame({"maxD": maxD, "CA": CA, "cHull": cHull})
pd.plotting.scatter_matrix(d, figsize=(7, 7), color="black");
```

## Exercises

### Exercise 1. Mapping species richness at different resolutions

Make maps of the number of observations and of species richness at 50, 100, 250, and 500 km resolution. Discuss the differences.

### Exercise 2. Mapping diversity

Make a map of Shannon Diversity *H* for the potato data, at 200 km resolution.

a) First make a function that computes Shannon Diversity (H) from an array with species names (or codes).

`H = -SUM(p * ln(p))`

Where `p` is the proportion of each species.

To get `p`, you can do

```python
n = np.unique(v["SPECIES"], return_counts=True)[1]
p = n / n.sum()
```

b) Now use the function to make the map.

### Exercise 3. Mapping traits

There is information about two traits in the data set in the fields `PLRV1` and `PLRV2` (tolerance to Potato Leaf Roll Virus) and `FROST` (frost tolerance). Make a map of average frost tolerance.

## References

Hijmans, R.J., and D.M. Spooner, 2001. Geographic distribution of wild potato species. American Journal of Botany 88:2101-2112.
