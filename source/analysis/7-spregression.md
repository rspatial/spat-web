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

# Spatial regression models

## Introduction

This chapter deals with the problem of inference in regression models with spatial data. Such inference can be suspect because, in essence, nearby things tend to be similar, and it may therefore not be fair to assume that nearby cases are independent of each other (they may be pseudo-replicates). Therefore, these models need to be diagnosed before reporting them. Specifically, it is important to check for spatial autocorrelation in the residuals (as these are supposed to be independent, not correlated).

If the residuals are spatially autocorrelated, this indicates that the model is misspecified. In that case you should try to improve the model by adding (and perhaps removing) important variables. If that is not possible (either because there is no data available, or because you have no clue as to what variable to look for), you can try formulating a regression model that controls for spatial autocorrelation. We show some examples of that approach here.

## Reading & aggregating data

We use California house price data from the 2000 Census.

### Get the data

```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import spat

DATA = "../../data/"
h = spat.vect(DATA + "houses2000.gpkg")
```

I have selected some variables on housing and population. You can get more data from the [U.S. Census Bureau](https://data.census.gov/) (among other web sites).

```{code-cell} python
h.nrow, h.ncol
```

```{code-cell} python
h.names
```

These are the variables we have:

| variable | description |
|---|---|
| nhousingUn | number of housing units |
| recHouses | number of houses for recreational use |
| nMobileHom | number of mobile homes |
| nBadPlumbi | number of houses with incomplete plumbing |
| nBadKitche | number of houses with incomplete kitchens |
| Population | total population |
| Males | number of males |
| Females | number of females |
| Under5 | number of persons under five |
| White | number of persons identifying themselves as white (only) |
| Black | number of persons identifying themselves as African-American (only) |
| AmericanIn | number of persons identifying themselves as American Indian (only) |
| Asian | number of persons identifying themselves as Asian (only) |
| Hispanic | number of persons identifying themselves as Hispanic |
| PopInHouse | number of persons living in households |
| nHousehold | number of households |
| Families | number of families |
| houseValue | value of the house |
| yearBuilt | year house was built |
| nRooms | median number of rooms per house |
| nBedrooms | median number of bedrooms per house |
| medHHinc | median household income |
| MedianAge | median age of population |
| householdS | median household size |
| familySize | median family size |

First some data massaging. These are values for Census tracts. I want to analyze these data at the county level. So we need to aggregate the values.

```{code-cell} python
# with a planar CRS the computations are much faster
h = h.project("+proj=aea +lat_1=34 +lat_2=40.5 +lat_0=0 +lon_0=-120 +x_0=0 +y_0=-4000000 +datum=WGS84 +units=m")

# using a tiny buffer to get a cleaner aggregation
hb = h.buffer(1).set_values(h.values())
hha = hb.aggregate("County")
```

Now we have the county outlines, but we also need to get the values of interest at the county level. Although it is possible to do everything in one step in the `aggregate` method, I prefer to do this step by step. The simplest case is where we can sum the numbers. For example for the number of houses.

```{code-cell} python
d = h.values()
d1a = d.groupby("County")[
    ["nhousingUn", "recHouses", "nMobileHom", "nBadPlumbi",
     "nBadKitche", "Population", "Males", "Females", "Under5", "White",
     "Black", "AmericanIn", "Asian", "Hispanic", "PopInHouse", "nHousehold", "Families"]
].sum()
```

In other cases we need to use a weighted mean. For example for `houseValue`. We should weight it by the number of houses (households) in each tract.

```{code-cell} python
d2 = d[["houseValue", "yearBuilt", "nRooms", "nBedrooms",
        "medHHinc", "MedianAge", "householdS", "familySize"]]
hh = d["nHousehold"]
d2a = d2.multiply(hh, axis=0).groupby(d["County"]).sum()
d2a = d2a.divide(hh.groupby(d["County"]).sum(), axis=0)
```

Combine these two groups:

```{code-cell} python
d12 = d1a.join(d2a).reset_index()
```

And merge the aggregated (from census tract to county level) attribute data with the aggregated polygons.

```{code-cell} python
hh = hha.subset(cols="County").merge(d12, on="County")
```

Let's make some maps, at the original Census tract level. First the house value, using a legend with 9 intervals that each have the same number of tracts.

```{code-cell} python
def quantile_map(v, name, n=9, **kwargs):
    # classes with the same number of cases, from low to high
    q = pd.Series(pd.qcut(v[name], n, precision=0, duplicates="drop"))
    v = v.subset(cols=name)
    v[name] = [f"{i.left:.0f} - {i.right:.0f}" for i in q]
    i = np.argsort(q.cat.codes.to_numpy())
    return v[i].plot(name, col="RdBu_r", figsize=(7, 7), **kwargs)

ax = quantile_map(h[~np.isnan(h["houseValue"])], "houseValue", border="none")
hh.lines(ax=ax, col="white", lwd=1);
```

A map of the median household income.

```{code-cell} python
ax = quantile_map(h[~np.isnan(h["medHHinc"])], "medHHinc", border="none")
hh.lines(ax=ax, col="white", lwd=1);
```

## Basic OLS model

I now make some models with the county-level data. I first compute some new variables (not all of which I use).

```{code-cell} python
import statsmodels.formula.api as smf

hh["fBadP"] = np.maximum(hh["nBadPlumbi"], hh["nBadKitche"]) / hh["nhousingUn"]
hh["fWhite"] = hh["White"] / hh["Population"]
hh["age"] = 2000 - hh["yearBuilt"]

f1 = "houseValue ~ age + nBedrooms"
m1 = smf.ols(f1, data=hh.values()).fit()
m1.summary()
```

Just for illustration, here is how you can do OLS with matrix algebra. First set up the data. I add a constant variable '1' to X, to get an intercept.

```{code-cell} python
y = hh["houseValue"]
X = np.column_stack([np.ones(len(hh)), hh["age"], hh["nBedrooms"]])
```

Then use matrix algebra.
```{code-cell} python
ols = np.linalg.inv(X.T @ X) @ X.T @ y
pd.Series(ols, index=["intercept", "age", "nBedroom"])
```

So, according to this simple model, "age" is highly significant. The older a house, the more expensive. You pay 1,269,475  dollars more for a house that is 100 years old than for a new house! The p-value for the number of bedrooms is not impressive, but every bedroom adds about 200,000 dollars to the value of a house.

__Question 1__: *What would be the price of a house built in 1999 with three bedrooms?*

(the answer may surprise you).

Let's see if the errors (model residuals) appear to be randomly distributed in space.

```{code-cell} python
hh["residuals"] = m1.resid.to_numpy()
quantile_map(hh, "residuals");
```

What do you think? Is this a random pattern? Let's see what Mr. Moran would say. First find the neighbors of each county. I add a link between San Francisco and Marin County (to consider the Golden Gate bridge).

```{code-cell} python
# the polygons overlap a little bit because of the buffer
nb = np.argwhere(hh.relate(hh, "intersects"))
nb = nb[nb[:, 0] != nb[:, 1]]

name = hh["County"].tolist()
sf, marin = name.index("San Francisco"), name.index("Marin")
nb = np.vstack([nb, [sf, marin], [marin, sf]])
nb = np.unique(nb, axis=0)
# number of links
len(nb)
```

```{code-cell} python
xy = hh.centroids().crds()
ax = hh.plot(figsize=(6, 6))
for i, j in nb:
    ax.plot(xy[[i, j], 0], xy[[i, j], 1], color="red")
```

We can use these pairs of neighbors to get the average value for the neighbors of each polygon.

```{code-cell} python
res = hh["residuals"]
resnb = np.array([res[nb[nb[:, 0] == i, 1]].mean() for i in range(len(hh))])
np.corrcoef(res, resnb)[0, 1]
```

```{code-cell} python
plt.plot(res, resnb, "o", color="black", ms=4)
slope, intercept = np.polyfit(res, resnb, 1)
plt.axline((0, intercept), slope=slope, color="black", ls="--")
plt.xlabel("Residuals")
plt.ylabel("Mean adjacent residuals");
```

The residuals also appear to be autocorrelated. For a formal test we use the `esda` package, and we make an object with row-standardized weights (`transform="r"`):

```{code-cell} python
from esda.moran import Moran
from libpysal.weights import W

lw = W({i: nb[nb[:, 0] == i, 1].tolist() for i in range(len(hh))})
lw.transform = "r"

np.random.seed(0)
mc = Moran(res, lw, permutations=999, two_tailed=False)
mc.I, mc.p_sim
```

Clearly, there is spatial autocorrelation. Our model cannot be trusted. So let's try SAR models.

## Spatial lag model

Here I show how to do spatial regression with a spatial lag model (`ML_Lag`), using the `spreg` package.

```{code-cell} python
import spreg

x = np.column_stack([hh["age"], hh["nBedrooms"]])
names = {"name_y": "houseValue", "name_x": ["age", "nBedrooms"]}
```

```{code-cell} python
m1s = spreg.ML_Lag(y, x, w=lw, **names)
print(m1s.summary)
```

```{code-cell} python
hh["residuals"] = m1s.u.ravel()
mc = Moran(hh["residuals"], lw, permutations=999, two_tailed=False)
mc.I, mc.p_sim
```

```{code-cell} python
quantile_map(hh, "residuals");
```

## Spatial error model

And now with a "spatial error" model (`ML_Error`). In this model it is the error term, not the response variable, that is spatially autoregressive.

```{code-cell} python
m1e = spreg.ML_Error(y, x, w=lw, **names)
print(m1e.summary)
```

```{code-cell} python
mc = Moran(m1e.e_filtered, lw, permutations=999, two_tailed=False)
mc.I, mc.p_sim
```

Are the residuals spatially autocorrelated for either of these models? Let's plot them for the spatial error model.

```{code-cell} python
hh["residuals"] = m1e.e_filtered.ravel()
quantile_map(hh, "residuals");
```

## Questions

__Question 2__: *The last two maps still seem to show a lot of spatial autocorrelation. But according to the tests there is none. Now why might that be?*

__Question 3__: *One of the most important, or perhaps THE most important aspect of modeling is variable selection. A misspecified model is never going to be any good, no matter how much you do to, e.g., correct for spatial autocorrelation.*

a) Which variables would you choose from the list?

b) Which new variables could you propose to create from the variables in the list?

c) Which other variables could you add, created from the geometries/location (perhaps other geographic data)?

d) Add a lot of variables and use stepwise selection, based on the AIC, to find an 'optimal' OLS model

e) Check for spatial autocorrelation in the residuals of that model
