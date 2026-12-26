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

# Unsupervised Classification

In this chapter we explore unsupervised classification. Various unsupervised classification algorithms exist, and the choice of algorithm affects the results. Here we use the k-means algorithm to illustrate the general principle.

For this example, we will follow the [National Land Cover Database 2011 (NLCD 2011)](https://www.mrlc.gov/nlcd2011.php) classification scheme for a subset of the Central Valley region. We use a cloud-free composite image from [Landsat 5](https://landsat.gsfc.nasa.gov/landsat-5/) with 6 bands.

```{code-cell} python
import numpy as np
import matplotlib.pyplot as plt
import spat

DATA = "../../data/"
landsat5 = spat.rast(DATA + "rs/centralvalley-2011LT5.tif")
landsat5.names = ["blue", "green", "red", "NIR", "SWIR1", "SWIR2"]
```

__Question 1__: *Make a 3-band False Color Composite plot of* `landsat5`.

In unsupervised classification, we use the reflectance data, but we don't supply any response data (that is, we do not identify any pixel as belonging to a particular class). This may seem odd, but it can be useful when we don't have much prior knowledge of a study area. Or if you have broad knowledge of the distribution of land cover classes of interest, but no specific ground data.

The algorithm puts pixels with similar spectral characteristics into groups.

Learn more about K-means and other unsupervised-supervised algorithms [here](http://nptel.ac.in/courses/105108077/module5/lecture19.pdf).

We will perform unsupervised classification on a spatial subset of the `ndvi` layer. Here is yet another way to compute NDVI. In this case we do not use a separate function, but we use a direct algebraic notation.

```{code-cell} python
ndvi = (landsat5["NIR"] - landsat5["red"]) / (landsat5["NIR"] + landsat5["red"])
ndvi.names = ["ndvi"]
```

We will do k-means clustering of the `ndvi` data. First we use `crop` to make a spatial subset of the `ndvi`, to allow for faster processing.

## kmeans classification
```{code-cell} python
# SpatExtent to crop ndvi layer
e = spat.ext(-121.807, -121.725, 38.004, 38.072)

# crop ndvi by the extent
ndvi = ndvi.crop(e)
ndvi
```

```{code-cell} python
# get the cell values
nr = ndvi.values()
nr.shape, np.isnan(nr).sum()
```

We now have a one-column matrix with the values of all cells (there are no missing values). Now we will perform the k-means clustering and inspect the output.

```{code-cell} python
from sklearn.cluster import KMeans

# Create 10 clusters, allow 500 iterations, start with 5 random sets
# It is important to set the random state because the centers are initiated in random locations
km = KMeans(n_clusters=10, max_iter=500, n_init=5, random_state=99)
km.fit(nr)
km.labels_
```

`labels_` has the cluster label for each pixel. The length of `labels_` is the same as the number of rows of `nr` created from the `ndvi`. The values range between 0 and 9, corresponding to the number of clusters we asked for. We need to convert the labels back to a `SpatRaster` with the same geometry as `ndvi`.

```{code-cell} python
# Number the clusters by their average NDVI, from low to high
rank = km.cluster_centers_[:, 0].argsort().argsort()
cluster = rank[km.labels_]

# Use the ndvi object to set the cluster values to a new raster
knr = ndvi.set_values(cluster)
knr.names = ["cluster"]
knr
```

We can see that `knr` is a SpatRaster but we do not know which cluster (0-9) belongs to which land cover class (and if it does belong to a class that we would recognize). You can find that out by plotting them side-by-side with a reference layer and using a unique color for each cluster.

```{code-cell} python
# Define a color vector for 10 clusters
# clusters 0 and 1 are both water
mycolor = ["#0000ff", "#0000ff", "#808080", "#cbbeb5", "#daa520", "#ff7373", "#fef65b",
           "#c3ff5b", "#00ff00", "#ff0000"]

fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
ndvi.plot(col="YlGn", main="Landsat-NDVI", ax=axes[0])
knr.plot(col=mycolor, type="classes", main="Unsupervised classification", ax=axes[1]);
```

You can also look at the average NDVI of each cluster. Water has negative values.

```{code-cell} python
np.sort(km.cluster_centers_[:, 0]).round(2)
```

While for other purposes it is usually better to define more classes (and possibly merge classes later), a simple classification like this one could be useful, e.g., merge clusters 0 and 1 to construct a water mask for the year 2011.

You can change the colors in `mycolor`. Learn more about [specifying colors](https://matplotlib.org/stable/users/explain/colors/colors.html) in the *Matplotlib* documentation.

__Question 2__: *Plot a true-color image of 'landsat5' for the subset (extent 'e') and result of 'kmeans' clustering side-by-side and make a table of land-use land-cover labels for the clusters (based on visual inspection). E.g. clusters 0 and 1 are water.*
