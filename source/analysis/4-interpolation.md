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

# Interpolation

## Introduction

Almost any geographic variable of interest has [spatial autocorrelation](3-spauto.md). That can be a problem in statistical tests, but it is a very useful feature when we want to predict values at locations where no measurements have been made; as we can generally safely assume that values at nearby locations will be similar. There are several spatial interpolation techniques. We show some of them in this chapter.

## Precipitation in California

We will be working with precipitation data for California, USA.

```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import spat

DATA = "../../data/"
d = pd.read_csv(DATA + "precipitation.csv")
d.head()
```

Compute annual precipitation.

```{code-cell} python
mnts = d.columns[5:17]
d["prec"] = d[mnts].sum(axis=1)
plt.plot(np.sort(d["prec"]), "o", mfc="none", color="black")
plt.xlabel("Stations")
plt.ylabel("Annual precipitation (mm)");
```

Now make a quick map.
```{code-cell} python
dsp = spat.vect(d, geom=["LONG", "LAT"], crs="+proj=longlat +datum=NAD83")
CA = spat.vect(DATA + "counties.gpkg")

# define groups for mapping
cuts = [0, 200, 300, 500, 1000, 3000]
cols = ["yellow", "orange", "lightblue", "blue", "darkblue"]
group = pd.cut(dsp["prec"], cuts)

ax = CA.plot(border="darkgray", figsize=(7, 7))
for g, col in zip(group.categories, cols):
    dsp[group == g].points(ax=ax, col=col, label=f"{g.left} - {g.right}")
ax.legend(title="precipitation");
```

Transform longitude/latitude to planar coordinates, using the commonly used coordinate reference system for California ("Teale Albers") to assure that our interpolation results will align with other data sets we have.

```{code-cell} python
TA = "+proj=aea +lat_1=34 +lat_2=40.5 +lat_0=0 +lon_0=-120 +x_0=0 +y_0=-4000000 +datum=WGS84 +units=m"
dta = dsp.project(TA)
cata = CA.project(TA)
```

### NULL model

We are going to interpolate (estimate for unsampled locations) the precipitation values. The simplest way would be to take the mean of all observations. We can consider that a "Null-model" that we can compare other approaches to. We'll use the Root Mean Square Error (RMSE) as evaluation statistic.

```{code-cell} python
def RMSE(observed, predicted):
    return np.sqrt(np.nanmean((predicted - observed)**2))
```

Get the RMSE for the Null-model
```{code-cell} python
null = RMSE(dsp["prec"].mean(), dsp["prec"])
null
```

So 435 is our target. Can we do better (have a smaller RMSE)?

### Proximity polygons

Proximity polygons can be used to interpolate categorical variables. Another term for this is "nearest neighbour" interpolation.

```{code-cell} python
v = dta.voronoi()
ax = v.plot()
dta.points(ax=ax, col="black", cex=0.25);
```

Let's cut out what is not California, and map precipitation.

```{code-cell} python
vca = v.crop(cata)
vca.plot("prec");
```

Now we can `rasterize` the results like this.

```{code-cell} python
r = spat.rast(vca, resolution=10000)
vr = vca.rasterize(r, "prec")
vr.plot();
```

And use 5-fold cross-validation to evaluate this model.

```{code-cell} python
rng = np.random.default_rng(5132015)
kf = rng.integers(0, 5, len(dta))

rmse = np.zeros(5)
for k in range(5):
    test = dta[kf == k]
    train = dta[kf != k]
    v = train.voronoi()
    p = v.extract(test)
    rmse[k] = RMSE(test["prec"], p["prec"])
rmse
```

```{code-cell} python
rmse.mean()
```

```{code-cell} python
# relative model performance
perf = 1 - (rmse.mean() / null)
perf.round(3)
```

__Question 1__: *Describe what each step in the code chunk above does (that is, how does cross-validation work?)*

__Question 2__: *How does the proximity-polygon approach compare to the NULL model?*

__Question 3__: *You would not typically use proximity polygons for rainfall data. For what kind of data might you use them?*

### Nearest neighbour interpolation

Here we do nearest neighbour interpolation considering multiple (5) neighbours.

We can use a "k-nearest neighbors" model from the `scikit-learn` package for this. First we fit a model, using the 'x' and 'y' coordinates as predictor variables. We set the number of neighbors to 5. By default, all five neighbors are equally weighted.

The `interpolate` method makes a prediction for each cell of a SpatRaster, using the coordinates of the cells.

```{code-cell} python
from sklearn.neighbors import KNeighborsRegressor

d = dta.values()
d[["x", "y"]] = dta.crds()

nnmodel = KNeighborsRegressor(5).fit(d[["x", "y"]], d["prec"])
nn = r.interpolate(nnmodel)
nn = nn.mask(vr)
nn.plot(main="prediction");
```

Again we cross-validate the result. We write a function for this, such that we can also use it for other models. Note that we can use the `predict` method of the model to get predictions for the locations of the test points.

```{code-cell} python
def crossvalidate(model, d, y, kf):
    rmse = np.zeros(5)
    for k in range(5):
        test = d[kf == k]
        train = d[kf != k]
        m = model.fit(train[["x", "y"]], train[y])
        p = m.predict(test[["x", "y"]])
        rmse[k] = RMSE(test[y], p)
    return rmse

rmsenn = crossvalidate(nnmodel, d, "prec", kf)
rmsenn
```

```{code-cell} python
rmsenn.mean()
```

```{code-cell} python
1 - (rmsenn.mean() / null)
```

### Inverse distance weighted

A more commonly used method is "inverse distance weighted" interpolation. The only difference with the nearest neighbour approach is that points that are further away get less weight in predicting a value at a location. The weight is `1 / distance^p`. The "inverse distance power" `p` is often set to 2. Here we use all points as neighbors. The function below makes a model with these weights. (There is also a method `interp_idw` that is faster if you have a lot of data, see the [chapter on prediction](../pkg/9-predict.md)).

```{code-cell} python
class IDW:
    def __init__(self, n_neighbors=None, power=2):
        self.n_neighbors = n_neighbors
        self.power = power

    def weight(self, distance):
        # avoid dividing by zero
        return 1 / np.maximum(distance, 1e-6)**self.power

    def fit(self, x, y):
        # by default, use all points
        n = self.n_neighbors or len(x)
        self.names = list(x.columns)
        self.model = KNeighborsRegressor(n, weights=self.weight).fit(x, y)
        return self

    def predict(self, x):
        return self.model.predict(x[self.names])

idwmodel = IDW().fit(d[["x", "y"]], d["prec"])
idw = r.interpolate(idwmodel)
idwr = idw.mask(vr)
idwr.plot(main="prediction");
```

__Question 4__: *IDW generated rasters tend to have a noticeable artefact. What is that and what causes that?*

Cross-validate again.

```{code-cell} python
rmse = crossvalidate(idwmodel, d, "prec", kf)
rmse
```

```{code-cell} python
rmse.mean()
```

```{code-cell} python
1 - (rmse.mean() / null)
```

__Question 5__: *Inspect the arguments used for the IDW model below, and make a map with it. What other name could you give to this method (IDW with these parameters)? Why?*

```{code-cell} python
idw2 = IDW(n_neighbors=1, power=1)
```

## California Air Pollution data

We use California Air Pollution data to illustrate geostatistical (Kriging) interpolation.

### Data preparation

We use the `airqual` dataset to interpolate ozone levels for California (averages for 1980-2009). Use the variable `OZDLYAV` (the unit is parts per million). The data are from the [California Air Resources Board](https://ww2.arb.ca.gov/node/3321).

Read the data file. To get easier numbers to read, I multiply `OZDLYAV` with 1000, so that the unit becomes parts per billion.

```{code-cell} python
x = pd.read_csv(DATA + "airqual.csv")
x["OZDLYAV"] = x["OZDLYAV"] * 1000
x = spat.vect(x, geom=["LONGITUDE", "LATITUDE"], crs="+proj=longlat +datum=WGS84")
```

Transform to Teale Albers. Note the `units=km`, which was needed to fit the variogram.

```{code-cell} python
TAkm = "+proj=aea +lat_1=34 +lat_2=40.5 +lat_0=0 +lon_0=-120 +x_0=0 +y_0=-4000000 +datum=WGS84 +units=km"
aq = x.project(TAkm)
```

Create a template SpatRaster to interpolate to.

```{code-cell} python
ca = CA.project(TAkm)
r = spat.rast(ca, resolution=10)  # 10 km because the CRS's units are in km
```

### Fit a variogram

First we create an empirical variogram `v`. For all pairs of points we compute the distance between the points, and half of the squared difference between the values (the semi-variance). We then compute the average of these for groups of pairs that are at a similar distance (here in steps of 20 km), up to a maximum distance (`cutoff`).
```{code-cell} python
from scipy.spatial.distance import pdist

p = pd.DataFrame(aq.crds(), columns=["x", "y"])
p["OZDLYAV"] = aq["OZDLYAV"]

def variogram(xy, z, width, cutoff):
    d = pdist(xy)
    # half of the squared difference
    g = pdist(z.reshape(-1, 1))**2 / 2
    x = pd.DataFrame({"dist": d, "gamma": g})
    x = x[(d > 0) & (d <= cutoff)]
    b = x.groupby(np.ceil(x["dist"] / width))
    v = b.mean()
    v.insert(0, "np", b.size())
    return v.reset_index(drop=True)

v = variogram(p[["x", "y"]].to_numpy(), p["OZDLYAV"].to_numpy(), width=20, cutoff=450)
v
```

```{code-cell} python
v.plot.scatter("dist", "gamma", ylim=(0, 120));
```

Now, fit a model variogram. We define a function for the exponential model, with three parameters: the partial sill, the range, and the nugget. We use `curve_fit` to find the best values for the parameters, starting from an initial guess (`p0`). Distance classes with more pairs, and that are for shorter distances, get more weight.
```{code-cell} python
from scipy.optimize import curve_fit

def exponential(h, psill, range, nugget):
    return nugget + psill * (1 - np.exp(-h / range))

def fit_variogram(v, model, p0):
    # weights: number of pairs / distance squared
    sigma = v["dist"] / np.sqrt(v["np"])
    return curve_fit(model, v["dist"], v["gamma"], p0=p0, sigma=sigma)[0]

fve = fit_variogram(v, exponential, [85, 75, 20])
fve
```

```{code-cell} python
h = np.arange(1, 401)
plt.plot(h, exponential(h, *fve), color="black")
plt.plot(v["dist"], v["gamma"], "o", color="red")
plt.ylim(0, 120)
plt.xlabel("distance")
plt.ylabel("semivariance");
```

Try a different type (spherical instead of exponential)
```{code-cell} python
def spherical(h, psill, range, nugget):
    x = np.minimum(h / range, 1)
    return nugget + psill * (1.5 * x - 0.5 * x**3)

fvs = fit_variogram(v, spherical, [85, 75, 20])
fvs
```

Both look pretty good in this case.

Here are both models together
```{code-cell} python
plt.plot(h, exponential(h, *fve), color="black", label="exponential")
plt.plot(h, spherical(h, *fvs), color="blue", label="spherical")
plt.plot(v["dist"], v["gamma"], "o", color="red")
plt.ylim(0, 120)
plt.xlabel("distance")
plt.ylabel("semivariance")
plt.legend();
```

### Ordinary kriging

We use variogram `fve` in a kriging interpolation, with the `pykrige` package. (Note that in `pykrige` the range of the exponential model is the "effective range", which is three times larger.) The model returns the predicted value, and the kriging variance.
```{code-cell} python
from pykrige.ok import OrdinaryKriging

def krige(d):
    psill, rng, nugget = fve
    return OrdinaryKriging(
        d["x"].to_numpy(), d["y"].to_numpy(), d["OZDLYAV"].to_numpy(),
        variogram_model="exponential",
        variogram_parameters={"psill": psill, "range": 3 * rng, "nugget": nugget}
    )

def predkrige(m, d):
    pred, var = m.execute("points", d["x"].to_numpy(), d["y"].to_numpy())
    return pd.DataFrame({"prediction": pred, "variance": var})

k = krige(p)
# predicted values
kp = r.interpolate(k, predkrige)
ok = kp.mask(ca)
ok.plot(figsize=(9, 4.5));
```

### Compare with other methods

Let's use IDW interpolation again. The basic approach first.

```{code-cell} python
idm = IDW().fit(p[["x", "y"]], p["OZDLYAV"])
idp = r.interpolate(idm)
idp = idp.mask(ca)
idp.plot(main="prediction");
```

We can find good values for the idw parameters (distance decay and number of neighbours) through optimization. For simplicity's sake I only do that once here, not *k* times. We simply try a number of combinations of values, and use the combination that has the lowest RMSE.

```{code-cell} python
rng = np.random.default_rng(20150518)
i = rng.random(len(p)) < 0.2
tst = p[i]
trn = p[~i]

opt = []
for n in [2, 4, 6, 8, 10, 12, 16, 20]:
    for power in [0.5, 1, 1.5, 2, 2.5, 3]:
        m = IDW(n, power).fit(trn[["x", "y"]], trn["OZDLYAV"])
        opt.append([n, power, RMSE(tst["OZDLYAV"], m.predict(tst))])

opt = pd.DataFrame(opt, columns=["n", "power", "RMSE"]).sort_values("RMSE")
opt.head()
```

Our optimal IDW model
```{code-cell} python
best = opt.iloc[0]
idwbest = IDW(int(best["n"]), best["power"]).fit(p[["x", "y"]], p["OZDLYAV"])
idw = r.interpolate(idwbest)
idw = idw.mask(ca)
idw.plot(main="prediction");
```

And now, for something completely different, a thin plate spline model. The `smoothing` parameter determines how closely the surface follows the data. With zero smoothing, the surface goes exactly through all the points. We use the same approach to find a good value.

```{code-cell} python
from scipy.interpolate import RBFInterpolator

def TPS(d, smoothing):
    return RBFInterpolator(d[["x", "y"]], d["OZDLYAV"], kernel="thin_plate_spline", smoothing=smoothing)

smooth = [0, 10, 100, 1000, 10000, 100000]
e = [RMSE(tst["OZDLYAV"], TPS(trn, s)(tst[["x", "y"]])) for s in smooth]
pd.DataFrame({"smoothing": smooth, "RMSE": e})
```

```{code-cell} python
s = smooth[np.argmin(e)]
tps = r.interpolate(TPS(p, s), lambda m, d: m(d[["x", "y"]]))
tps = tps.mask(ca)
tps.plot(main="prediction");
```

### Cross-validation

Cross-validate the three methods (IDW, Ordinary kriging, TPS) and add an ensemble model. In the ensemble, the predictions are weighted by the inverse of the RMSE, such that better models get more weight. (To keep things simple, we use the test data to compute the weights; that makes the ensemble look a bit better than it really is).

```{code-cell} python
rng = np.random.default_rng(1)
k = rng.integers(0, 5, len(p))
y = p["OZDLYAV"]

rms = pd.DataFrame(np.zeros((5, 4)), columns=["IDW", "OK", "TPS", "Ensemble"])
for i in range(5):
    test = p[k == i]
    train = p[k != i]
    obs = test["OZDLYAV"]

    p1 = idwbest.fit(train[["x", "y"]], train["OZDLYAV"]).predict(test)
    p2 = predkrige(krige(train), test)["prediction"].to_numpy()
    p3 = TPS(train, s)(test[["x", "y"]])
    e = np.array([RMSE(obs, x) for x in [p1, p2, p3]])

    w = 1 / e
    weights = w / w.sum()
    ensemble = p1 * weights[0] + p2 * weights[1] + p3 * weights[2]
    rms.loc[i] = [*e, RMSE(obs, ensemble)]

rms.mean()
```

__Question 6__: *Which method performed best?*

We can use the RMSE values to make a weighted ensemble. Here I use the normalized difference between a model's RMSE and that of the NULL model as weights. Note that the weights must be in the same order as the layers.

```{code-cell} python
nullrmse = RMSE(y, y.mean())
w = nullrmse - rms.mean()[["IDW", "OK", "TPS"]]
# normalize weights to sum to 1
weights = w / w.sum()
weights
```

```{code-cell} python
s = spat.rast([idw, ok["prediction"], tps])
ensemble = (s * weights.tolist()).sum()
```

And compare maps.
```{code-cell} python
s = spat.rast([s, ensemble])
s.names = ["IDW", "OK", "TPS", "Ensemble"]
s.plot(figsize=(10, 9));
```

__Question 7__: *Show where the largest differences exist between IDW and OK.*

__Question 8__: *Show the 95% confidence interval of the OK prediction.*
