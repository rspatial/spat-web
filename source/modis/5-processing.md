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

# Processing

Here we crop an image to the extent of our area of interest, and then we compute the Normalized Difference Vegetation Index (NDVI).

Get the polygon boundary.

```{code-cell} python
import spat

DATA = "../../data/"
ken = spat.vect(DATA + "modis/kenya.gpkg")
pol = ken[ken["NAME_1"] == "Marsabit"]
```

Change the coordinate reference system of the vector boundary, so that it matches that of the MODIS data.

```{code-cell} python
rmask = spat.rast(DATA + "modis/modis_qualmasked.tif")
prj = rmask.crs
poly = pol.project(prj)
```

**Question**: Why do we not change the coordinate system of the MODIS data?

Crop the image using the transformed vector boundaries.

```{code-cell} python
rcrop = rmask.crop(poly)
```

Plot cropped MODIS and add the boundary. We use `plot_rgb` to make a *false color composite* (near-infrared, red, green).

```{code-cell} python
ax = rcrop[["sur_refl_b02", "sur_refl_b01", "sur_refl_b04"]].plot_rgb(stretch="lin")
poly.lines(ax=ax, col="blue");
```

## NDVI

We have so far masked out bad quality pixels and cropped the image to the extent of the area of interest. Let us now use the processed image to compute an index measure. The Normalized Difference Vegetation Index (NDVI) is a common measure of greenness. It is computed as follows:

$$
NDVI = \frac{(NIR - Red)}{(NIR + Red)}.
$$

We expect the reflectance to be between 0 (very dark areas) and 1 (very bright areas). For various reasons, there may be values slightly outside this range. We first clamp the values of the image between 0 and 1.

```{code-cell} python
r = rcrop.clamp(0, 1)
```

```{code-cell} python
nir = r["sur_refl_b02"]
red = r["sur_refl_b01"]
ndvi = (nir - red) / (nir + red)
ndvi.names = ["ndvi"]
ndvi.plot(main="NDVI", col="YlGn");
```

*Exercise:* Write a function to compute `NDVI` type two-band spectral indices and compute `NDVI` using the function.
