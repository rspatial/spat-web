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

# Downloading MODIS data

MODIS data can be acquired through multiple services, and it can be confusing to find out what to get where. This [website](https://modis.gsfc.nasa.gov/tools/) has a lot of information on MODIS resources.

Websites are great for preliminary data exploration, but they are not ideal for accessing a large number of files or when automatic updates are required. Manually downloading also makes workflows less reproducible. So once you know what data you need, it is better to use automatic downloading methods. Here we show how to use the [earthaccess](https://earthaccess.readthedocs.io/) package (`pip install earthaccess`) to download MODIS data for a geographic area and time period.

A large number of MODIS products is available. We first need to find data for the product that we deem best suited for our study.

```{code-cell} python
import os
import earthaccess
import spat

# search for datasets
prod = earthaccess.search_datasets(keyword="MODIS surface reflectance", count=10)
for p in prod:
    print(p.summary()["short-name"], p.summary()["version"])
```

We will use "MOD09A1" for this tutorial.

```{code-cell} python
product = "MOD09A1"
```

To learn more about a specific product you can have a look at its [webpage](https://www.earthdata.nasa.gov/data/catalog/lpcloud-mod09a1-061).

Note that the entire MODIS archive is regularly re-processed for overall improvement and revision. We use version 6 or later for our analysis.

Once we finalize the product we want to use, we define some parameters for the data we want: product name, start and end date, and area of interest.

```{code-cell} python
start = "2010-01-01"
end = "2010-01-07"
```

We will download example MODIS 8-day composite data. Our area of interest is Marsabit county, Kenya. To define the area of interest, we can define a spatial extent, or use an object that has an extent. Here we use a polygon for Marsabit.

```{code-cell} python
DATA = "../../data/"
ken = spat.vect(DATA + "modis/kenya.gpkg")
ken
```

`ken` is a `SpatVector` of polygons. We can subset it to get the polygon for Marsabit:

```{code-cell} python
aoi = ken[ken["NAME_1"] == "Marsabit"]
```

And to check our results we make a map.

```{code-cell} python
ax = ken.plot(col="lightgray")
aoi.lines(ax=ax, col="red", lwd=2);
```

Let's now find out what MODIS data are available for this area. We can search the data available from a NASA server. We ask for version 6.1 ("061") of the data.

```{code-cell} python
e = aoi.extent
mf = earthaccess.search_data(
    short_name=product,
    version="061",
    temporal=(start, end),
    bounding_box=(e.xmin, e.ymin, e.xmax, e.ymax)
)
[x["meta"]["native-id"] for x in mf]
```

We download the tiles to a folder where we save the data for this project.

```{code-cell} python
datadir = DATA + "modis"
os.makedirs(datadir, exist_ok=True)
```

You also need a (free) Earthdata account. If you do not have an account, you can sign up [here](https://urs.earthdata.nasa.gov/users/new). With `login` you are asked for your username and password, unless you have stored these in a ".netrc" file, or in the environment variables `EARTHDATA_USERNAME` and `EARTHDATA_PASSWORD`. Use argument `persist=True` to store them in a ".netrc" file. You only need to do that once.

```{code-cell} python
auth = earthaccess.login()
```

Now we are ready to download the data.

```{code-cell} python
files = earthaccess.download(mf, datadir)
[os.path.basename(f) for f in files]
```

In the next chapters we will use the downloaded files.
