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

# Local regression

Regression models are typically "global". That is, all data are used simultaneously to fit a single model. In some cases it can make sense to fit more flexible "local" models. Such models exist in a general regression framework (e.g. generalized additive models), where "local" refers to the values of the predictor variables. In a spatial context "local" refers to location. Rather than fitting a single regression model, it is possible to fit several models, one for each location (out of possibly very many locations). This technique is sometimes called "geographically weighted regression" (GWR). GWR is a data exploration technique that allows you to understand changes in importance of different variables over space (which may indicate that the model used is mis-specified and can be improved).

There are two examples here. One short example with California precipitation data, and then a more elaborate example with house price data.

## California precipitation

```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import spat

DATA = "../../data/"
counties = spat.vect(DATA + "counties.gpkg")
p = pd.read_csv(DATA + "precipitation.csv")
p.head()
```

```{code-cell} python
ax = counties.plot()
ax.plot(p["LONG"], p["LAT"], ".", color="red");
```

Compute average annual precipitation.
```{code-cell} python
p["pan"] = p.iloc[:, 5:17].sum(axis=1)
```

Global regression model.
```{code-cell} python
import statsmodels.formula.api as smf

m = smf.ols("pan ~ ALT", data=p).fit()
m.params
```

Create `SpatVector` objects with a planar CRS.

```{code-cell} python
alb = "+proj=aea +lat_1=34 +lat_2=40.5 +lat_0=0 +lon_0=-120 +x_0=0 +y_0=-4000000 +datum=WGS84 +units=m"
sp = spat.vect(p, geom=["LONG", "LAT"], crs="+proj=longlat +datum=WGS84")
spt = sp.project(alb)
ctst = counties.project(alb)
```

Get the optimal bandwidth, with the [mgwr](https://mgwr.readthedocs.io/) package. We use the default kernel ("bisquare") with an adaptive bandwidth. That is, the bandwidth is expressed as a number of nearest neighbors. The coordinates are in km, to avoid very large numbers.
```{code-cell} python
from mgwr.sel_bw import Sel_BW

xy = spt.crds() / 1000
y = p[["pan"]].to_numpy()
x = p[["ALT"]].to_numpy()

bw = Sel_BW(xy, y, x, n_jobs=1).search()
bw
```

Create a regular set of points to estimate parameters for.
```{code-cell} python
r = spat.rast(ctst, resolution=10000)
r = ctst.rasterize(r, 1)
newpts = r.as_points()
```

Now we can estimate the parameters for the new points. For each point we use weighted least squares regression, with the nearest `bw` observations. The weights decrease with distance, following the bisquare function.
```{code-cell} python
def gwr(points, xy, x, y, bw):
    # add the intercept
    X = np.column_stack([np.ones(len(x)), x])
    params = np.full((len(points), X.shape[1]), np.nan)
    for i, point in enumerate(points):
        d = np.sqrt(((xy - point)**2).sum(axis=1))
        # the distance to the last of the bw nearest neighbors
        h = np.partition(d, bw - 1)[bw - 1] * 1.0000001
        w = np.where(d < h, (1 - (d / h)**2)**2, 0)
        Xw = X * w[:, None]
        params[i] = np.linalg.lstsq(Xw.T @ X, Xw.T @ y, rcond=None)[0].ravel()
    return params

newxy = newpts.crds()
params = gwr(newxy / 1000, xy, x, y, int(bw))
params.shape
```

Link the results back to the raster.
```{code-cell} python
cells = r.cell_from_xy(newxy).astype(int)
empty = spat.rast(r, vals=np.nan)
s = spat.rast([
    empty.set_values(params[:, 0], cells=cells),
    empty.set_values(params[:, 1], cells=cells)
])
s.names = ["intercept", "slope"]
s.plot(figsize=(10, 4.5));
```

## California House Price Data

We will use house price data from the 1990 census, taken from "Pace, R.K. and R. Barry, 1997. Sparse Spatial Autoregressions. Statistics and Probability Letters 33: 291-297."

```{code-cell} python
houses = pd.read_csv(DATA + "houses1990.csv")
houses.shape
```

```{code-cell} python
houses.head()
```

Each record represents a census "block group". The longitude and latitude of the centroids of each block group are available. We can use that to make a map and we can also use these to link the data to other spatial data. For example, to find out to which county each block group belongs. To do that, let's first turn this into a `SpatVector`.

```{code-cell} python
hvect = spat.vect(houses, geom=["longitude", "latitude"], crs="+proj=longlat")
```

```{code-cell} python
hvect.plot(cex=0.25, figsize=(6, 6));
```

Assign the CRS of the counties to the houses data, such that they match. We can do that because they are both in longitude/latitude.

```{code-cell} python
hvect.crs = counties.crs
```

Do a spatial query (points in polygon)
```{code-cell} python
cnty = counties.extract(hvect)
cnty.head()
```

## Summarize

We can summarize the data by county. First combine the extracted county data with the original data.

```{code-cell} python
hd = pd.concat([houses, cnty], axis=1)
```

Compute the population by county
```{code-cell} python
totpop = hd.groupby("NAME")["population"].sum()
totpop
```

Income is harder because we have the median household income by block group. But it can be approximated by first computing total income by block group, summing that, and dividing that by the total number of households.

```{code-cell} python
# total income
hd["suminc"] = hd["income"] * hd["households"]
csum = hd.groupby("NAME")[["suminc", "households"]].sum()
# divide total income by number of households
csum["income"] = 10000 * csum["suminc"] / csum["households"]
# sort
csum = csum.sort_values("income")
csum.head()
```

```{code-cell} python
csum.tail()
```

## Regression

Before we make a regression model, let's first add some new variables that we might use, and then see if we can build a regression model with house price as dependent variable. The authors of the paper used a lot of log transforms, so you can also try that.

```{code-cell} python
hd["roomhead"] = hd["rooms"] / hd["population"]
hd["bedroomhead"] = hd["bedrooms"] / hd["population"]
hd["hhsize"] = hd["population"] / hd["households"]
```

Ordinary least squares regression:

```{code-cell} python
# OLS
f = "houseValue ~ income + houseAge + roomhead + bedroomhead + population"
m = smf.ols(f, data=hd).fit()
m.summary()
```

```{code-cell} python
m.params
```

## Geographically Weighted Regression

### By county

Of course we could make the model more complex, with e.g. squared income, and interactions.
But let's see if we can do Geographically Weighted Regression. One approach could be to use counties.

First I remove records that were outside the county boundaries.
```{code-cell} python
hd2 = hd[hd["NAME"].notna()]
```

Then I write a function to get what I want from the regression (the coefficients in this case).

```{code-cell} python
def regfun(d):
    return smf.ols(f, data=d).fit().params
```

And now run this for all counties. Counties with fewer observations than parameters are skipped:
```{code-cell} python
res = {name: regfun(d) for name, d in hd2.groupby("NAME") if len(d) > 5}
resdf = pd.DataFrame(res).T
```

Plot of a single coefficient
```{code-cell} python
x = resdf["income"].sort_values()
fig, ax = plt.subplots(figsize=(6, 9))
ax.plot(x, x.index, "o", mfc="none", color="black", ms=4)
ax.tick_params(axis="y", labelsize=7)
ax.margins(y=0.01)
ax.grid(axis="y", ls=":");
```

There clearly is variation in the coefficient ($\beta$) for income. How does this look on a map?

Here are the results.
```{code-cell} python
resdf = resdf.rename_axis("NAME").reset_index()
resdf.head()
```

Fix the counties object. There are too many counties because of the presence of islands. I first aggregate ('dissolve' in GIS-speak) the counties such that a single county becomes a single (multi-)polygon.

```{code-cell} python
len(counties)
```

```{code-cell} python
dcounties = counties.subset(cols="NAME").aggregate("NAME")
# only keep the county name
dcounties = dcounties.subset(cols="NAME")
len(dcounties)
```

Now we can merge this SpatVector with the `DataFrame` with the regression results.

```{code-cell} python
cnres = dcounties.merge(resdf, on="NAME", how="left")
cnres.plot("income");
```

To show all parameters in a 'conditioning plot', we need to first scale the values to get similar ranges.

```{code-cell} python
# scale all variables, except the first one (county name)
z = cnres.values().iloc[:, 1:]
cnres2 = cnres.set_values((z - z.mean()) / z.std())

fig, axes = plt.subplots(2, 3, figsize=(11, 8), layout="constrained")
for name, ax in zip(cnres2.names, axes.flat):
    cnres2[cnres2[name] > -99].plot(name, ax=ax, axes=False, legend=False)
    ax.set_title(name)
```

Is this just random noise, or is there spatial autocorrelation?

```{code-cell} python
from esda.moran import Moran
from libpysal.weights import W

# remove the county for which there is no result
cnr = cnres[~np.isnan(cnres["income"])]
nb = cnr.adjacent("queen")
neighbors = {i: nb[nb[:, 0] == i, 1].tolist() for i in range(len(cnr))}
lw = W(neighbors, silence_warnings=True)

Moran(cnr["income"], lw, transformation="B").I
```

```{code-cell} python
Moran(cnr["houseAge"], lw, transformation="B").I
```

### By grid cell

An alternative approach would be to compute a model for grid cells.
Let's use the 'Teale Albers' projection (often used when mapping the entire state of California).

```{code-cell} python
TA = "+proj=aea +lat_1=34 +lat_2=40.5 +lat_0=0 +lon_0=-120 +x_0=0 +y_0=-4000000 +datum=WGS84 +units=m"
countiesTA = counties.project(TA)
```

Create a SpatRaster using the extent of the counties, and setting an arbitrary resolution of 50 by 50 km cells.
```{code-cell} python
r = spat.rast(countiesTA, resolution=50000)
```

Get the xy coordinates for each raster cell:
```{code-cell} python
xy = r.xy_from_cell(np.arange(r.ncell))
```

For each cell, we need to select a number of observations, let's say within 50 km of the center of each cell (thus the data that are used in different cells overlap). And let's require at least 50 observations to do a regression.

First transform the houses data to Teale Albers.
```{code-cell} python
housesTA = hvect.project(TA)
crds = housesTA.crds()
```

Set up a new regression function.
```{code-cell} python
def regfun2(d):
    return smf.ols(f, data=d).fit().params
```

Run the model for all cells if there are at least 50 observations within a radius of 50 km.
```{code-cell} python
res = []
for i in range(len(xy)):
    d = np.sqrt((xy[i, 0] - crds[:, 0])**2 + (xy[i, 1] - crds[:, 1])**2)
    j = d < 50000
    if j.sum() > 49:
        res.append(regfun2(hd[j]))
    else:
        res.append(None)
```

For each cell get the income coefficient:
```{code-cell} python
inc = [np.nan if x is None else x["income"] for x in res]
```

Use these values in a SpatRaster
```{code-cell} python
rinc = r.set_values(inc)
rinc.names = ["income"]
ax = rinc.plot()
countiesTA.lines(ax=ax, col="black", lwd=0.5);
```

```{code-cell} python
rinc.autocor()
```

So that was a lot of 'home-brew-GWR'.

__Question 1__: *Can you comment on weaknesses (and perhaps strengths) of the approaches I have shown?*

## mgwr package

Now use the `mgwr` package, and the `gwr` function that we defined above, as we did with the precipitation data. Finding the optimal bandwidth takes a very long time with all the data. You can use a sample of the data (say 2000 records) to do that. After that, estimate the parameters for a set of points. You can use a raster similar to the one I used above (perhaps with a higher resolution).

This is how you can get the points to use:

Create a SpatRaster with the correct extent, and a desired resolution. I choose 25 km.
```{code-cell} python
r = spat.rast(countiesTA, resolution=25000)
```

I only want cells inside of CA, so I add some more steps.
```{code-cell} python
ca = countiesTA.rasterize(r, 1)
```

Extract the coordinates that are not `nan`.

```{code-cell} python
fitpoints = ca.as_points().crds()
```

Now specify the model.

```python
bw = Sel_BW(______).search()
params = gwr(______)
```

`params` has the model coefficients, with a column for each variable. To connect these values to the raster structure you can do

```python
cells = r.cell_from_xy(fitpoints).astype(int)
b = spat.rast([spat.rast(r, vals=np.nan).set_values(x, cells=cells) for x in params.T])
b.names = ["intercept"] + ______
b.plot()
```

__Question 2__: *Briefly comment on the results and the differences (if any) with the two home-brew examples.*
