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

# Exploration

In this chapter we describe how to explore satellite remote sensing data with *Python*. We also show how to use them to make maps.

We will primarily use a spatial subset of a Landsat 8 scene collected on June 14, 2017. The subset covers the area between [Concord and Stockton](https://www.google.com/maps/@37.940913,-121.7143556,55474m/data=!3m1!1e3), in California, USA.

All Landsat scenes have a unique product ID and metadata. You can find information on the Landsat sensor, satellite, [location on Earth (WRS path, WRS row)](https://landsat.gsfc.nasa.gov/about/worldwide-reference-system) and acquisition date from the product ID. For example, the product identifier of the data we will use is 'LC08_044034_20170614'. Based on [this guide](https://www.usgs.gov/faqs/what-naming-convention-landsat-collections-level-1-scenes), you can see that the Sensor-Satellite is OLI/TIRS combined Landsat 8, WRS Path 44, WRS Row 34 and that the data were collected on June 14, 2017. Landsat scenes are most commonly delivered as separate files for each band, combined into a single zip file.

We will start by exploring and visualizing the data (see [Chapter 1](1-introduction.md) for data downloading instructions if you have not already done so).

## Image properties

Create SpatRaster objects for single Landsat layers (bands).

```{code-cell} python
import os
import matplotlib.pyplot as plt
import spat

DATA = "../../data/"

# Blue
b2 = spat.rast(DATA + "rs/LC08_044034_20170614_B2.tif")

# Green
b3 = spat.rast(DATA + "rs/LC08_044034_20170614_B3.tif")

# Red
b4 = spat.rast(DATA + "rs/LC08_044034_20170614_B4.tif")

# Near Infrared (NIR)
b5 = spat.rast(DATA + "rs/LC08_044034_20170614_B5.tif")
```

Print the variables to check. For example:
```{code-cell} python
b2
```

You can see the spatial resolution, extent, number of layers, coordinate reference system and more.

## Image information and statistics

The code below shows how you can access various properties from a SpatRaster object.

```{code-cell} python
# coordinate reference system (CRS)
print(b2.crs)
```

```{code-cell} python
# Number of cells, rows, columns
b2.ncell, b2.nrow, b2.ncol
```

```{code-cell} python
# spatial resolution
b2.res
```

```{code-cell} python
# Number of layers (bands in remote sensing jargon)
b2.nlyr
```

```{code-cell} python
# Do the bands have the same extent, number of rows and columns, projection, resolution, and origin
b2.compare_geom(b3)
```

You can create a SpatRaster with multiple layers from the existing SpatRaster (single layer) objects.

```{code-cell} python
s = spat.rast([b5, b4, b3])
# Check the properties of the multi-band image
s
```

You can also create the multi-layer SpatRaster using the filenames.

```{code-cell} python
# first create a list of filenames
filenames = [DATA + f"rs/LC08_044034_20170614_B{i}.tif" for i in range(1, 12)]
filenames
```

```{code-cell} python
landsat = spat.rast(filenames)
landsat
```

Above we created a SpatRaster with 11 layers. The layers represent reflection intensity in the following wavelengths: Ultra Blue, Blue, Green, Red, Near Infrared (NIR), Shortwave Infrared (SWIR) 1, Shortwave Infrared (SWIR) 2, Panchromatic, Cirrus, Thermal Infrared (TIRS) 1, Thermal Infrared (TIRS) 2. The two thermal layers are different from the others: they have "brightness temperature" in Kelvin.

## Single band and composite maps

You can plot individual layers of a multi-spectral image.

```{code-cell} python
fig, axes = plt.subplots(2, 2, figsize=(9, 7), layout="constrained")
for x, name, ax in zip([b2, b3, b4, b5], ["Blue", "Green", "Red", "NIR"], axes.flat):
    x.plot(main=name, col="gray", ax=ax)
```

The legends of the maps created above can range between 0 and 1. Notice the difference in shading and range of legends between the different bands. This is because different surface features reflect the incident solar radiation differently. Each layer represents how much incident solar radiation is reflected for a particular wavelength range. For example, vegetation reflects more energy in NIR than other wavelengths and thus appears brighter. In contrast, water absorbs most of the energy in the NIR wavelength and it appears dark.

We do not gain that much information from these grey-scale plots; they are often combined into a "composite" to create more interesting plots. You can learn more about color composites in remote sensing [here](https://crisp.nus.edu.sg/~research/tutorial/opt_int.htm) and also in the section below.

To make a "true (or natural) color" image, that is, something that looks like a normal photograph (vegetation in green, water blue etc), we need bands in the red, green and blue regions. For this Landsat image, band 4 (red), 3 (green), and 2 (blue) can be used. With `plot_rgb` we can combine them into a single composite image. Note the use of `stretch="lin"` (otherwise the image will be pitch-dark).

```{code-cell} python
landsatRGB = spat.rast([b4, b3, b2])
landsatRGB.plot_rgb(stretch="lin");
```

The true-color composite reveals much more about the landscape than the earlier gray images. Another popular image visualization method in remote sensing is known as a "false color" image in which NIR, red, and green bands are combined. This representation is popular as it makes it easy to see the vegetation (in red).

```{code-cell} python
landsatFCC = spat.rast([b5, b4, b3])
landsatFCC.plot_rgb(stretch="lin");
```

__Question 1__: *Now use the* `plot_rgb` *function with the multi-band (11 layers)* `landsat` *SpatRaster to create a true and false color composite (hint: remember the position of the bands).*

## Subset and rename bands

You can select specific layers (bands) using the `subset` method, or via indexing. Remember that in *Python* the first layer is number 0. Thus, layer 0 has band 1.

```{code-cell} python
# select first 3 bands only
landsatsub1 = landsat.subset([0, 1, 2])
# same
landsatsub2 = landsat[[0, 1, 2]]

# Number of bands in the original and new data
landsat.nlyr, landsatsub1.nlyr, landsatsub2.nlyr
```

We won't use the last four bands in `landsat`. You can remove those by selecting the ones we want.

```{code-cell} python
landsat = landsat[list(range(7))]
```

For clarity, it is useful to set the names of the bands ([source](https://www.usgs.gov/faqs/what-are-band-designations-landsat-satellites)).

```{code-cell} python
landsat.names
```

```{code-cell} python
landsat.names = ["ultra-blue", "blue", "green", "red", "NIR", "SWIR1", "SWIR2"]
landsat.names
```

## Spatial subset or crop

Spatial subsetting can be used to limit analysis to a geographic subset of the image. Spatial subsets can be created with the `crop` function, using a `SpatExtent` object, or another spatial object from which an Extent can be extracted.

```{code-cell} python
landsat.extent
```

```{code-cell} python
e = spat.ext(624387, 635752, 4200047, 4210939)

# crop landsat by the extent
landsatcrop = landsat.crop(e)
```

__Question 2__: *Use the* `landsatcrop` *image to plot a true and false color composite.*

## Saving results to disk

At this stage we may want to save the raster to disk with `write`. Multiple file types are supported. We will use the commonly used GeoTiff format.

```{code-cell} python
landsatcrop.write("cropped-landsat.tif", overwrite=True)
```

```{code-cell} python
:tags: [remove-cell]
os.remove("cropped-landsat.tif")
```

*Note*: Check the package documentation (`help(spat.SpatRaster.write)`) for additional helpful arguments that can be added.

## Relation between bands

A scatterplot matrix can be helpful in exploring relationships between raster layers. This can be done with the `pairs` method.

A plot of reflection in the ultra-blue wavelength against reflection in the blue wavelength.

```{code-cell} python
landsatcrop[[0, 1]].pairs();
```

A plot of reflection in the red wavelength against reflection in the NIR wavelength.

```{code-cell} python
landsatcrop[[3, 4]].pairs();
```

The first plot reveals high correlations between the blue wavelength regions. Because of the high correlation, we can just use one of the blue bands without losing much information.

This distribution of points in the second plot (between NIR and red) is unique due to its triangular shape. Vegetation reflects much more in the NIR range than in the red range, and creates the upper corner close to the NIR (y) axis. Water absorbs energy from all the bands and occupies the location close to the origin. The furthest corner is created due to highly reflecting surface features like bright soil or concrete (see [Baret et al.](http://www.ipgp.fr/~jacquemoud/publications/baret1993a.pdf)).

## Extract cell values

Often we want to get the values of raster cells (pixels in remote sensing jargon) for specific geographic locations or areas. The `extract` function is used to get raster values at the locations of other spatial data. You can use points, lines, or polygons. When using points, `extract` returns the values of a `SpatRaster` object for the cells in which a set of points fall.

```{code-cell} python
# load the polygons with land use land cover information
samp = spat.vect(DATA + "rs/lcsamples.gpkg")

# generate 50 point samples from the polygons
ptsamp = samp.spat_sample(50, "regular")

# We use the x-y coordinates to extract the spectral values for the locations
df = landsat.extract(ptsamp)

# To see some of the reflectance values
df.head()
```

## Spectral profiles

A plot of the spectrum (all bands) for pixels representing a certain earth surface feature (e.g. water) is known as a spectral profile. Such profiles demonstrate the differences in spectral properties of various earth surface features and constitute the basis for image analysis. Spectral values can be extracted from any multispectral data set using the `extract` function. In the above example, we extracted values of Landsat data for the samples. These samples include: cropland, water, fallow, built and open. First we compute the mean reflectance values for each class and each band.

```{code-cell} python
ms = df[landsat.names].groupby(ptsamp["class"]).mean()
ms
```

Now we plot the mean spectra of these features. Here the numbers on the horizontal axis are the band numbers, starting at 1.

```{code-cell} python
mycolor = ["darkred", "yellow", "burlywood", "cyan", "blue"]

fig, ax = plt.subplots(figsize=(7, 5))
for name, color in zip(ms.index, mycolor):
    ax.plot(range(1, 8), ms.loc[name], lw=3, color=color, label=name)
ax.set(ylim=(0, 0.6), xlabel="Bands", ylabel="Reflectance", title="Spectral Signatures")
ax.legend(loc="upper left", frameon=False);
```

The spectral signatures (profiles) show (dis)similarity in the reflectance of different features on the earth's surface (or above it). 'Water' shows relatively low reflection in all wavelengths, and 'built', 'fallow' and 'open' have relatively high reflectance in the longer wavelengths.
