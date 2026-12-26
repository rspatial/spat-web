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

# Basic mathematical operations

The `spat` package supports many mathematical operations. Math operations are generally performed per pixel (grid cell). First we will do some basic arithmetic operations to combine bands. In the first example we write a custom math function to calculate the Normalized Difference Vegetation Index (NDVI). Learn more about [vegetation indices here](http://www.un-spider.org/links-and-resources/data-sources/daotm/daotm-vegetation) and [NDVI](https://www.usgs.gov/special-topics/remote-sensing-phenology/science/ndvi-foundation-remote-sensing-phenology).

We use the same Landsat data as in Chapter 2.

```{code-cell} python
import numpy as np
import matplotlib.pyplot as plt
import spat

DATA = "../../data/"
rfiles = [DATA + f"rs/LC08_044034_20170614_B{i}.tif" for i in range(1, 12)]
landsat = spat.rast(rfiles)
landsat.names = [f"B{i}" for i in range(1, 12)]
landsatRGB = landsat[["B4", "B3", "B2"]]
landsatFCC = landsat[["B5", "B4", "B3"]]
```

## Vegetation indices

Let's define a general function for a ratio based (vegetation) index. In the function below, `img` is a multi-layer SpatRaster object and `k` and `i` are the names (or the numbers) of the layers used to compute the vegetation index. We use names that match the band numbers of Landsat 8.

```{code-cell} python
def vi(img, k, i):
    bk = img[k]
    bi = img[i]
    return (bk - bi) / (bk + bi)
```

```{code-cell} python
# For Landsat 8 NIR = 5, red = 4.
ndvi = vi(landsat, "B5", "B4")
ndvi.names = ["ndvi"]
ndvi.plot(col="YlGn", main="NDVI");
```

You can see the variation in greenness from the plot.

Below is an alternative way to accomplish this. First write a general function that can compute 2-layer NDVI type indices.

```{code-cell} python
def vi2(x, y):
    return (x - y) / (x + y)
```

And use that function as an argument in `lapp`. The function gets a *numpy* array for each layer.

```{code-cell} python
ndvi2 = landsat[["B5", "B4"]].lapp(vi2)
ndvi2.plot(col="YlGn", main="Landsat-NDVI");
```

__Question 1__: *Adapt the code shown above to compute indices to identify i) water and ii) built-up. Hint: Use the spectral profile plot to find the bands having maximum and minimum reflectance for these two classes. Or read about it [here](https://www.harrisgeospatial.com/docs/BackgroundOtherIndices.htm).*

## Histogram

We can explore the distribution of values contained within our raster using `hist` to produce a histogram. We use a `maxcell` that is large enough to use all the cells, not just a sample. Histograms are often useful in identifying outliers and bad data values in our raster data.

```{code-cell} python
ax = ndvi.hist(bins=30, range=(-0.5, 1), color="wheat", main="NDVI values", maxcell=ndvi.ncell)
ax.set_xlabel("NDVI");
```

We will refer to this histogram for the following sub-section on thresholding.

__Question 2__: *Make histograms of the values of the vegetation indices developed in question 1.*

## Thresholding

We can apply basic rules to get an estimate of spatial extent of different Earth surface features. Note that NDVI values are standardized and range between -1 to +1. Higher values indicate more green cover.

Cells with NDVI values greater than 0.4 are definitely vegetation. The following operation masks all cells that are perhaps not vegetation (NDVI < 0.4).

```{code-cell} python
veg = ndvi.clamp(0.4, values=False)
veg.plot(main="Vegetation");
```

Let's map the area that corresponds to the peak between 0.25 and 0.3 in the NDVI histogram.

```{code-cell} python
rcl = [[-np.inf, 0.25, np.nan],
       [0.25, 0.3, 1],
       [0.3, np.inf, np.nan]]
land = ndvi.classify(rcl)
land.plot(main="What is it?");
```

You can plot `land` on top of the `landsatRGB` raster to find out.

```{code-cell} python
ax = landsatRGB.plot_rgb(stretch="lin", axes=True)
land.plot(col=["yellow"], ax=ax, legend=False, main=" ", na_color=None);
```

You can also create classes for different intensity of vegetation.

```{code-cell} python
vegc = ndvi.classify([-1, 0.25, 0.3, 0.4, 0.5, 1])
vegc.plot(col="YlGn", main="NDVI based thresholding");
```

__Question 3__: *Is it possible to find water using thresholding of NDVI or any other indices?*

## Principal component analysis

Multi-spectral data are sometimes transformed to help reduce the dimensionality and noise in the data. The principal components transform is a generic data reduction method that can be used to create a few uncorrelated bands from a larger set of correlated bands.

You can calculate the same number of principal components as the number of input bands. The first principal component (PC) explains the largest percentage of variance and other PCs explain the additional variance in decreasing order.

```{code-cell} python
sr = landsat.spat_sample(10000)
sr.plot.scatter("B4", "B5", s=1, title="NIR-Red plot");
```

This is known as a vegetation and soil-line plot (the same as the scatter plot in the previous chapter).

```{code-cell} python
from sklearn.decomposition import PCA
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

# standardize the values, and compute the principal components
pca = make_pipeline(StandardScaler(), PCA())
pca.fit(sr)

# variance of the components
pca[-1].explained_variance_.round(3)
```

```{code-cell} python
plt.bar(range(1, 12), pca[-1].explained_variance_)
plt.xlabel("Component")
plt.ylabel("Variance");
```

We use a function to restrict prediction to the first two principal components.

```{code-cell} python
def pca_predict2(model, data):
    return model.transform(data)[:, 0:2]

pci = landsat.predict(pca, pca_predict2)
pci.names = ["PC1", "PC2"]
pci.plot(figsize=(9, 3.5));
```

The first principal component highlights the boundaries between different land use classes. It is difficult to understand what the second principal component is highlighting. Let's try thresholding again:

```{code-cell} python
# quick look at the histogram of second component
pci["PC2"].hist(maxcell=pci.ncell);
```

```{code-cell} python
rcl = [[-np.inf, -3, np.nan],
       [-3, -2, 0],
       [-2, -1, 1],
       [-1, 0, 2],
       [0, 1, 3],
       [1, 2, 4],
       [2, 6, 5],
       [6, np.inf, np.nan]]
pcClass = pci["PC2"].classify(rcl)
```

Now plot the results.
```{code-cell} python
fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
landsatFCC.plot_rgb(stretch="lin", ax=axes[0])
axes[0].set_title("False Color")
pcClass.plot(type="classes", main="PCA", ax=axes[1]);
```

To learn more about the information contained in the vegetation and soil line plots read this paper by [Gitelson et al.](https://www.tandfonline.com/doi/abs/10.1080/01431160110107806). Also see these details about [PCA](http://cires.colorado.edu/esoc/sites/default/files/class-files/GEOG%204110_5100%20Lecture%2015%20%28Mahsa%29.pdf) and an extension of PCA in remote sensing, [Tasseled-cap Transformation](http://wiki.landscapetoolbox.org/doku.php/remote_sensing_methods:tasseled-cap_transformation).
