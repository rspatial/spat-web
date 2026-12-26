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

# Pitfalls and potential

## Introduction

This page shows how you can implement the examples provided in Chapter 2 of [O'Sullivan and Unwin (2010)](https://www.wiley.com/en-us/Geographic+Information+Analysis%2C+2nd+Edition-p-9780470288573). To get the most out of this, go through the examples slowly, line by line. You should inspect the objects created and read the documentation of the functions used.

## The Modifiable Areal Unit Problem

Below we recreate the data shown on page 37. There is one region that is divided into 6 x 6 = 36 grid cells. For each cell we have values for two variables. These gridded data can be represented as a matrix. I used line breaks for ease of comparison with the book.

```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# independent variable
ind = np.array([[87, 95, 72, 37, 44, 24],
                [40, 55, 55, 38, 88, 34],
                [41, 30, 26, 35, 38, 24],
                [14, 56, 37, 34,  8, 18],
                [49, 44, 51, 67, 17, 37],
                [55, 25, 33, 32, 59, 54]])

# dependent variable
dep = np.array([[72, 75, 85, 29, 58, 30],
                [50, 60, 49, 46, 84, 23],
                [21, 46, 22, 42, 45, 14],
                [19, 36, 48, 23,  8, 29],
                [38, 47, 52, 52, 22, 48],
                [58, 40, 46, 38, 35, 55]])
```

Now that we have the values, we can make a scatter plot.

```{code-cell} python
plt.plot(ind, dep, "o", mfc="none", color="black")
plt.xlabel("ind")
plt.ylabel("dep");
```

And here is how you can fit a linear regression model using the `ols` function in the *statsmodels* package. `dep ~ ind` means *'dep' is a function of 'ind'*. We need to have the data in a `DataFrame`; the `ravel` method makes a one-dimensional array from a matrix.

```{code-cell} python
import statsmodels.formula.api as smf

d = pd.DataFrame({"ind": ind.ravel(), "dep": dep.ravel()})
m = smf.ols("dep ~ ind", data=d).fit()
```

Now let's look at the coefficients of our model `m`.

```{code-cell} python
m.params
```

To get a bit more information about `m`, we can use the `summary` method.

```{code-cell} python
m.summary()
```

We can use `m` to add a regression line to our scatter plot.

```{code-cell} python
plt.plot(ind, dep, "o", mfc="none", color="black")
plt.axline((0, m.params["Intercept"]), slope=m.params["ind"], color="black")
plt.xlabel("ind")
plt.ylabel("dep");
```

OK. But let's see how to make a plot that looks more like the one in the book. To get filled diamond symbols, I use `"D"`. I set the limits of the axes, and remove the top and the right side of the box. Then I add the formula by using the coefficients of the model. With `$R^2$` you get a superscript.

The regression line should only cover the range (min to max value) of variable `ind`. An easy way to do that is to use the regression model to predict values for these extremes and draw a line between these. We do this in a function because we will use it again below.

```{code-cell} python
def plotreg(d, ax):
    m = smf.ols("dep ~ ind", data=d).fit()
    ax.plot(d["ind"], d["dep"], "D", color="black", ms=4)

    # the regression line, for the range of values of ind
    px = pd.DataFrame({"ind": [d["ind"].min(), d["ind"].max()]})
    ax.plot(px["ind"], m.predict(px), color="black", lw=2)

    # regression formula, and r-squared
    ax.text(3, 93, f"y = {m.params['ind']:.4f}x + {m.params['Intercept']:.4f}")
    ax.text(3, 84, f"$R^2$ = {m.rsquared:.4f}")

    ax.set(xlim=(0, 100), ylim=(0, 100))
    ax.spines[["top", "right"]].set_visible(False)

fig, ax = plt.subplots(figsize=(5, 5))
plotreg(d, ax)
```

Now the aggregation.

__Question 1__: *Show how you can get* `ind` *as a matrix from* `d["ind"]`. *Hint: use the* `reshape` *method.*

The type of aggregation as shown in Figure 2.1 is not a very typical operation in the context of matrix manipulation. However, it is very common to do this with raster data. So let's first transform the matrices to objects that represent raster data, `SpatRaster` objects in this case. This class is defined in the `spat` package.

```{code-cell} python
import spat

# turn matrices into SpatRaster objects
ri = spat.rast(ind, crs="local")
rd = spat.rast(dep, crs="local")
```

Inspect one of these new objects.
```{code-cell} python
ri
```

```{code-cell} python
def plotvalues(r, ax=None):
    # plot the raster cells, and their values
    p = r.as_polygons(aggregate=False, digits=1)
    ax = p.plot(col="none", axes=False, ax=ax)
    p.text([f"{v:g}" for v in r.values().ravel().round(1)], ax=ax)
    return ax

plotvalues(ri);
```

The "spat" package has an `aggregate` method that we will use. We specify that we want to aggregate sets of 2 columns, but not aggregate rows. The values for the new cells should be computed from the original cells using the `mean` function.

__Question 2__: *Instead of the* `mean` *function, what other functions could, in principle, reasonably be used in an aggregation of raster cells?*

```{code-cell} python
ai1 = ri.aggregate([1, 2], fun="mean")
ad1 = rd.aggregate([1, 2], fun="mean")
```

Inspect the results.

```{code-cell} python
ai1.as_matrix(wide=True)
```

```{code-cell} python
plotvalues(ai1);
```

To be able to do the regression as we did above, I first combine the two `SpatRaster` objects into a (multi-layer) object.

```{code-cell} python
s1 = spat.rast([ai1, ad1])
s1.names = ["ind", "dep"]
s1
```

```{code-cell} python
s1.plot(type="continuous", figsize=(9, 4));
```

Below I coerce the `SpatRaster` into a `DataFrame`.

```{code-cell} python
d1 = s1.as_data_frame()
d1.head()
```

To recap: each matrix was used to create a `SpatRaster` that we aggregated and then combined. Each of the aggregated `SpatRaster` layers became a single variable (column) in the `DataFrame`.
It would perhaps have been more efficient to first make a `SpatRaster` with two layers, and then `aggregate` that.

__Question 3__: *There are other ways to do the above (converting two* `SpatRaster` *objects to a* `DataFrame`*). Show how to obtain the same result (*`d1`*) using* `values` *and* `np.column_stack`.

Let's fit a regression model again, now with these aggregated data:
```{code-cell} python
ma1 = smf.ols("dep ~ ind", data=d1).fit()
```

Same idea for the other aggregation ('Aggregation scheme 2'). But note that the arguments to the `aggregate` method are, of course, different.

```{code-cell} python
ai2 = ri.aggregate([2, 1], fun="mean")
ad2 = rd.aggregate([2, 1], fun="mean")
plotvalues(ai2)

s2 = spat.rast([ai2, ad2])
s2.names = ["ind", "dep"]
d2 = s2.as_data_frame()
ma2 = smf.ols("dep ~ ind", data=d2).fit()
```

Now we have three regression model objects. We first created object `m`, and then the two models with aggregated data: `ma1` and `ma2`. Compare the regression model coefficients.

```{code-cell} python
pd.DataFrame({"original": m.params, "scheme 1": ma1.params, "scheme 2": ma2.params})
```

Re-creating figure 2.1 takes some effort. We want to make a similar figure three times (two matrices and a plot). That makes it efficient and practical to use a function.

```{code-cell} python
def plotMAUP(r1, r2, axes, title):
    plotvalues(r1, axes[0])
    axes[0].set_title(title)
    plotvalues(r2, axes[1])
    d = pd.DataFrame({"ind": r1.values().ravel(), "dep": r2.values().ravel()})
    plotreg(d, axes[2])
```

To use the `plotMAUP` function, I first set up a figure with 3 rows and 3 columns.

```{code-cell} python
fig, axes = plt.subplots(3, 3, figsize=(10, 10), layout="constrained")

# Now call plotMAUP 3 times
plotMAUP(ri, rd, axes[0], "Independent variable")
axes[0, 1].set_title("Dependent variable")
# aggregation scheme 1
plotMAUP(ai1, ad1, axes[1], "Aggregation scheme 1")
# aggregation scheme 2
plotMAUP(ai2, ad2, axes[2], "Aggregation scheme 2")
```

## Distance, adjacency, interaction, neighborhood

Here we explore the data in Figure 2.2 (page 46). The values used are not exactly the same (as they were not provided in the text), but it is all very similar.

Set up the data, using x-y coordinates for each point:
```{code-cell} python
names = list("ABCDEF")
pts = np.array([[40, 43], [1, 101], [54, 111], [104, 65], [60, 22], [20, 2]])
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

### Distance

It is easy to make a distance matrix (see page 47).
```{code-cell} python
from scipy.spatial.distance import pdist, squareform

dis = pdist(pts)
dis
```

```{code-cell} python
D = squareform(dis)
D.round()
```

Distance matrices are used in all kinds of non-geographical applications. For example, they are often used to create cluster diagrams (dendrograms).

__Question 4__: *Show Python code to make a cluster dendrogram summarizing the distances between these six sites, and plot it. See* `scipy.cluster.hierarchy.dendrogram`.

### Adjacency

#### Distance based adjacency

To get the adjacency matrix, here defined as points within a distance of 50 from each other is trivial given that we have the distances `D`.
```{code-cell} python
a = D < 50
a
```

To make this match matrix 2.6 on page 48, set the diagonal values to `nan` (we do not consider a point to be adjacent to itself). Also change the `True/False` values to `1/0` by changing the data type to `float`.

```{code-cell} python
adj50 = a.astype(float)
np.fill_diagonal(adj50, np.nan)
adj50
```

#### Three nearest neighbors

Computing the "three nearest neighbors" adjacency-matrix requires a bit more advanced understanding of *numpy*.

For each row, we first get the column numbers in order of the values in that row (that is, the numbers indicate how the values are ordered).

```{code-cell} python
cols = D.argsort(axis=1)
```

And then get the second to the fourth column (why not the first one?)
```{code-cell} python
cols = cols[:, 1:4]
cols
```

As we now have the column numbers, we can make the row-column pairs that we want.

```{code-cell} python
rows = np.repeat(range(6), 3)
cols = cols.ravel()
np.column_stack([rows, cols])[0:6]
```

We use these pairs as indices to change the values in matrix `Ak3`.
```{code-cell} python
Ak3 = adj50 * 0
Ak3[rows, cols] = 1
Ak3
```

#### Weights matrix

Getting the weights matrix is simple.
```{code-cell} python
with np.errstate(divide="ignore"):
    W = 1 / D
W.round(4)
```

Row-normalization is not that difficult either. First get rid of the `inf` values by changing them to `nan`. (Where did the `inf` values come from?)

```{code-cell} python
W[~np.isfinite(W)] = np.nan
```

Then compute the row sums.
```{code-cell} python
rtot = np.nansum(W, axis=1)
rtot
```

Divide the rows by their totals and check if the row sums add up to 1.
```{code-cell} python
W = W / rtot[:, None]
np.nansum(W, axis=1)
```

The values in the columns do not add up to 1.
```{code-cell} python
np.nansum(W, axis=0)
```

__Question 5__: *Show how you can do 'column-normalization' (just an exercise, in spatial data analysis this is not a typical thing to do).*

### Proximity polygons

Proximity polygons are discussed on pages 50-52. Here I show how you can compute these with the `voronoi` method. We use the data from the previous example.

```{code-cell} python
vp = spat.vect(pts)
vp["name"] = names
v = vp.voronoi()
```

Here is a plot of our proximity polygons (also known as a Voronoi diagram).

```{code-cell} python
v["id"] = names
ax = v.plot("id", col="rainbow", border="gray", lwd=3, axes=False, legend=False)
vp.points(ax=ax, col="black")
for name, (x, y) in zip(names, pts):
    ax.text(x + 3, y + 3, name, fontsize=14)
```

Note that the `voronoi` method returns a `SpatVector`. This is a class (type of object) that can be used to represent geospatial polygons in *Python*.

```{code-cell} python
type(v)
```

```{code-cell} python
v
```
