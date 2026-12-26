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

# Data preparation

## Species occurrence data

Importing occurrence data into *Python* is easy. But collecting, georeferencing, and cross-checking coordinate data is tedious. Discussions about species distribution modeling often focus on comparing modeling methods, but if you are dealing with species with few and uncertain records, your focus probably ought to be on improving the quality of the occurrence data (Lobo, 2008). All methods do better if your occurrence data is unbiased and free of error (Graham *et al.*, 2007) and you have a relatively large number of records (Wisz *et al.*, 2008).

## Importing occurrence data

In most cases you will have a file with point locality data representing the known distribution of a species. Below is an example of using *pandas* to read records that are stored in a text file. `DATA` is the folder with the example data; you can replace that with your own (remember to use forward slashes in the path of filenames!).

```{code-cell} python
import numpy as np
import pandas as pd
import spat

DATA = "../../data/"
filename = DATA + "sdm/bradypus.csv"
```

Now read the file and inspect the values.

```{code-cell} python
bradypus = pd.read_csv(filename)
# first rows
bradypus.head()
```

```{code-cell} python
# we only need the second and third column
bradypus = bradypus[["lon", "lat"]]
bradypus.head()
```

You can also read such data from Excel files, with `pd.read_excel`. No matter how you do it, the objective is to get a matrix (or a `DataFrame`) with at least 2 columns that hold the coordinates of the locations where a species was observed. Coordinates are typically expressed as longitude and latitude (i.e. angular), but they could also be Easting and Northing in UTM or another planar coordinate reference system (map projection). The convention used here is to organize the coordinate columns so that longitude is the first and latitude the second column (think x and y axes in a plot; longitude is x, latitude is y); they often are in the reverse order, leading to undesired results. In many cases you will have additional columns, e.g., a column to indicate the species if you are modeling multiple species; and a column to indicate whether this is a 'presence' or an 'absence' record (a much used convention is to code presence with a 1 and absence with a 0).

If you do not have any species distribution data you can get started by downloading data from the [Global Biodiversity Information Facility (GBIF)](https://www.gbif.org/). You can use the [pygbif](https://pygbif.readthedocs.io/) package for this. For example, to get the first 300 records for *Solanum acaule* you can do

```python
from pygbif import occurrences

x = occurrences.search(scientificName="Solanum acaule", limit=300)
x = pd.DataFrame(x["results"])
```

Use argument `offset` to get the next 300 records. If you need a large number of records, it is better to request a download, as explained in the documentation of the package. The data used below were downloaded earlier, and saved to a file.

Many occurrence records may not have geographic coordinates. In the data we use here, out of the 1366 records that GBIF returned (in January 2013), there were 1082 records with coordinates.

```{code-cell} python
# read the saved S. acaule data
acaule = pd.read_csv(DATA + "sdm/acaule.csv", encoding="latin-1", low_memory=False)

# how many rows and columns?
acaule.shape
```

```{code-cell} python
# select the records that have longitude and latitude data
acaule.columns
```

```{code-cell} python
acgeo = acaule.dropna(subset=["lon", "lat"])
acgeo.shape
```

```{code-cell} python
# show some values
acgeo.iloc[0:5, [0, 1, 2, 3, 4, 6, 7, 8, 9]]
```

Below is a simple way to make a map of the occurrence localities of *Solanum acaule*. It is important to make such maps to assure that the points are, at least roughly, in the right location.

```{code-cell} python
wrld = spat.vect(DATA + "sdm/world.gpkg")
ax = wrld.plot(col="lightyellow", border="lightgray", figsize=(9, 6))
ax.set_xlim(-110, 90)
ax.set_ylim(-80, 40)
# add the points
ax.plot(acgeo["lon"], acgeo["lat"], ".", color="red");
```

The `wrld` dataset contains rough country outlines. You can use other datasets of polygons (or lines or points) as well. For example, you can download higher resolution country and subnational administrative boundaries from [GADM](https://gadm.org/). You can read these, and your own spatial data files, with `spat.vect`.

## Data cleaning

Data 'cleaning' is particularly important for data sourced from species distribution data warehouses such as GBIF. Such efforts do not specifically gather data for the purpose of species distribution modeling, so you need to understand the data and clean them appropriately, for your application. Here we provide an example.

*Solanum acaule* is a species that occurs in the higher parts of the Andes mountains of southern Peru, Bolivia and northern Argentina. Do you see any errors on the map?

There are a few records that map in the ocean just south of Pakistan. Any idea why that may have happened? It is a common mistake, missing minus signs. The coordinates are around (65.4, 23.4) but they should be in Northern Argentina, around (-65.4, -23.4) There are two records (rows 302 and 884, counting from zero) that map to the same spot in Antarctica (-76.3, -76.3). The locality description says that it should be in Huarochiri, near Lima, Peru. So the longitude is probably correct, and erroneously copied to the latitude. Interestingly, the record occurs twice. The original source is the International Potato Center, and a copy is provided by "SINGER" that along the way appears to have "corrected" the country to Antarctica:

```{code-cell} python
acaule.iloc[[302, 884], 0:10]
```

The point in Brazil (row 97) should be in southern Bolivia, so this is probably due to a typo in the longitude. Likewise, there are also three records that have plausible latitudes, but longitudes that are clearly wrong, as they are in the Atlantic Ocean, south of West Africa. It looks like they have a longitude that is zero. In many data-bases you will find values that are 'zero' where 'no data' was intended. Let's see if we find them by searching for records with longitudes of zero.

Let's have a look at these records:

```{code-cell} python
lonzero = acgeo[acgeo["lon"] == 0]
# show all records, only the first 13 columns
lonzero.iloc[:, 0:13]
```

The records are from Bolivia, Peru and Argentina, confirming that the coordinates are in error. Alternatively, it could have been that the coordinates were correct, perhaps referring to a location in the Atlantic Ocean where a fish was caught rather than a place where *S. acaule* was collected. Records with the wrong species name can be among the hardest to correct (e.g., distinguishing between brown bears and sasquatch, Lozier *et al.*, 2009). The one location in Ecuador is like that; there is some debate whether that is actually a specimen of *S. albicans* or an anomalous hexaploid variety of *S. acaule*.

## Duplicate records

Interestingly, another data quality issue is revealed above: each record in 'lonzero' occurs twice. This could happen because plant samples are often split and sent to multiple herbaria. But in this case it seems that the IPK (The Leibniz Institute of Plant Genetics and Crop Plant Research) provided these data twice to the GBIF database (perhaps from separate databases at IPK?). The *pandas* method `duplicated` can sometimes be used to remove duplicates.

```{code-cell} python
# which records are duplicates (only for the first 10 columns)?
dups = lonzero.iloc[:, 0:10].duplicated()
# remove duplicates
lonzero = lonzero[~dups]
lonzero.iloc[:, 0:13]
```

Another approach might be to detect duplicates for the same species and the same coordinates in the data, even if the records were from collections by different people or in different years (in our case, using species is redundant as we have data for only one species).

```{code-cell} python
# differentiating by (sub) species
# dups2 = acgeo[["species", "lon", "lat"]].duplicated()
# ignoring (sub) species and other naming variation
dups2 = acgeo[["lon", "lat"]].duplicated()
# number of duplicates
dups2.sum()
```

```{code-cell} python
# keep the records that are _not_ duplicated
acg = acgeo[~dups2].copy()
```

Let's repatriate the records near Pakistan to Argentina, and remove the records in Brazil, Antarctica, and with longitude=0.

```{code-cell} python
i = (acg["lon"] > 0) & (acg["lat"] > 0)
acg.loc[i, ["lon", "lat"]] = -1 * acg.loc[i, ["lon", "lat"]]
acg = acg[(acg["lon"] < -60) & (acg["lat"] > -50)]
```

## Cross-checking

It is important to cross-check coordinates by visual and other means. One approach is to compare the country (and lower level administrative subdivisions) of the site as specified by the records, with the country implied by the coordinates (Hijmans *et al.*, 1999).

We first make a `SpatVector`.

```{code-cell} python
acv = spat.vect(acg, geom=["lon", "lat"], crs="+proj=longlat +datum=WGS84")
type(acv)
```

We can now do a spatial query of the polygons in `wrld`.

```{code-cell} python
ovr = wrld.extract(acv)
```

Object `ovr` has, for each point, the matching record from `wrld`. We need the variable 'NAME_0' of `wrld`.

```{code-cell} python
ovr.head()
```

```{code-cell} python
cntr = ovr["NAME_0"].to_numpy()
```

We should ask these two questions: (1) Which points (identified by their record numbers) do not match any country (that is, they are in an ocean)? There are none, because we already removed the points that mapped in the ocean. (2) Which points have coordinates that are in a different country than listed in the 'country' field of the GBIF record?

```{code-cell} python
np.flatnonzero(pd.isna(cntr))
```

```{code-cell} python
j = np.flatnonzero(cntr != acv["country"])
# for the mismatches, combine the country names of the polygons and points
pd.DataFrame({"polygons": cntr[j], "acaule": acv["country"][j]})
```

In this case the mismatch is probably because `wrld` is not very precise, as the records map to locations very close to the border between Bolivia and its neighbors.

```{code-cell} python
ax = acv.plot(figsize=(6, 6))
wrld.lines(ax=ax, col="blue", lwd=2)
acv[j].points(ax=ax, col="red", cex=2)
ax.set_xlim(-80, -60)
ax.set_ylim(-30, 0);
```

The `wrld` polygons that we used in the example above are not very precise, and they probably should not be used in a real analysis. See [GADM](https://gadm.org/) for more detailed administrative division files, or for data that are distributed under other terms, [Natural Earth](https://www.naturalearthdata.com/).

## Georeferencing

If you have records with locality descriptions but no coordinates, you should consider georeferencing these. Not all the records can be georeferenced. Sometimes even the country is unknown (country=="UNK"). Here we select only records that do not have coordinates, but that do have a locality description.

```{code-cell} python
nocoords = acaule["lon"].isna() | acaule["lat"].isna()
georef = acaule[nocoords & acaule["locality"].notna()]
georef.shape
```

```{code-cell} python
georef.iloc[0:3, 0:13]
```

For georeferencing, you can try to use the [geopy](https://geopy.readthedocs.io/) package that sends requests to a geocoding service, such as Nominatim (that uses data from OpenStreetMap) or Google (for which you need an "API key"). We demonstrate below, but its use is generally not recommended because for accurate georeferencing you need a detailed map interface, and ideally one that allows you to capture the uncertainty associated with each georeference (Wieczorek *et al.*, 2004).

Here is an example for one of these records, using Nominatim. Note that we use the "cloc" (concatenated locality) field.

```{code-cell} python
georef["cloc"].iloc[3]
```

```python
from geopy.geocoders import Nominatim

geolocator = Nominatim(user_agent="my_project")
b = geolocator.geocode(georef["cloc"].iloc[3])
```

Before you georeference records like this, it is best to write the records to a table and "clean" them in a spreadsheet. Cleaning involves translation, expanding abbreviations, correcting misspellings, and making duplicates exactly the same so that they can be georeferenced only once. Then read the table back into *Python*, and create unique localities, georeference these and merge them with the original data.

## Sampling bias

Sampling bias is frequently present in occurrence records (Hijmans *et al.*, 2001). One can attempt to remove some of the bias by subsampling records, and this is illustrated below. However, subsampling reduces the number of records, and it cannot correct the data for areas that have not been sampled at all. It also suffers from the problem that locally dense records might in fact be a true reflection of the relative suitability of the habitat. As in many steps in SDM, you need to understand something about your data and species to implement them well. See Phillips *et al.* (2009) for an approach with MaxEnt to deal with bias in occurrence records for a group of species.

```{code-cell} python
# create a SpatRaster with the extent of acv, and a cell size of (for example) 1 degree
r = spat.rast(acv, resolution=1)

# extend (expand) the extent of the SpatRaster a little
r = r.extend(1)

# sample:
acsel = acv[acv.grid_sample(r, n=1)]

# to illustrate the method and show the result
p = r.as_polygons(aggregate=False, values=False, na_rm=False)
ax = p.plot(col="none", border="gray", figsize=(6, 6))
acv.points(ax=ax, col="black")
# selected points in red
acsel.points(ax=ax, col="red", marker="x");
```

With the `chess` argument of the `grid_sample` method you can also do 'chess-board' sampling. This can be useful to split the data in 'training' and 'testing' sets (see the model evaluation chapter).

At this point, it could be useful to save the cleaned data set so that we can use it later. For example, you can use `acsel.write("acaule.gpkg")` to save it as spatial data, or `acsel.values().to_csv("acaule.csv")` to save the attributes. We did something like that, and the file can be read like this:

```{code-cell} python
acsel = pd.read_csv(DATA + "sdm/acaule_clean.csv")
acsel = spat.vect(acsel, geom=["lon", "lat"], crs="+proj=longlat +datum=WGS84")
```

In a real research project you would want to spend much more time on this first data-cleaning and completion step, partly with *Python*, but also with other programs.

## Exercises

1. Use the *pygbif* package to download records for the African elephant (or another species of your preference, try to get one with between 10 and 100 records). Also get records with no (numerical) georeference.

2. Summarize the data: how many records are there, how many have coordinates, how many records without coordinates have a textual georeference (locality description)?

3. Use the *geopy* package to georeference up to 10 records without coordinates.

4. Make a simple map of all the records, using a color and symbol to distinguish between the coordinates from GBIF and the ones returned by the geocoding service. Use, for example, the *contextily* package to create a basemap.

5. Do you think the observations are a reasonable representation of the distribution (and ecological niche) of the species?

More advanced:

6. Use the 'rasterize' function to create a raster of the number of observations and make a map. Use `wrld` for the country boundaries.

7. Map the uncertainty associated with the georeferences. Some records in data returned by GBIF have that.
