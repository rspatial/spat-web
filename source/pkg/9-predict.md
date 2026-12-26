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

# Spatial prediction

This chapter shows some examples of making spatial predictions with different types of
models, using the `predict` and `interpolate` methods.

These are the data we use.

```{code-cell} python
import numpy as np
import pandas as pd
import spat

DATA = "../../data/"
logo = spat.rast(DATA + "logo.tif")
logo.names
```

```{code-cell} python
# locations (x, y) where something is present
p = np.array([[48, 48, 48, 53, 50, 46, 54, 70, 84, 85, 74, 84, 95, 85, 66, 42, 26, 4, 19, 17],
              [7, 14, 26, 29, 39, 45, 51, 56, 46, 38, 31, 22, 34, 60, 70, 73, 63, 46, 43, 28]]).T

# and where it is absent
a = np.array([[22, 33, 64, 85, 92, 94, 59, 27, 30, 64, 60, 33, 31, 9, 99, 67, 15, 5, 4, 30],
              [8, 37, 42, 27, 19, 69, 60, 73, 3, 5, 21, 37, 52, 70, 74, 9, 13, 4, 17, 47]]).T

# extract predictor values for points
v = logo.extract(np.vstack([p, a]), id=False)
# combine with response
v["pa"] = np.repeat([1, 0], 20)
v.head()
```

## Predict

By default, `predict` uses the `predict` method of the model. The names of the layers of the
`SpatRaster` must be the same as the names of the predictor variables that were used to fit
the model.

### GLM

A generalized linear model (GLM), with the *statsmodels* package.

```{code-cell} python
import statsmodels.formula.api as smf
import statsmodels.api as sm

model = smf.glm("pa ~ red + green + blue", data=v).fit()

# predict to a raster
r1 = logo.predict(model)

ax = r1.plot()
spat.vect(p).points(ax=ax, col="blue")
spat.vect(a).points(ax=ax, col="red");
```

Logistic regression. (*statsmodels* warns that the two groups can be separated perfectly
with these data; we do not show that here.)

```{code-cell} python
:tags: [remove-stderr]
logit = smf.glm("pa ~ red + green + blue", data=v, family=sm.families.Binomial()).fit()
r1log = logo.predict(logit)
r1log.minmax()
```

You can use your own function to do something else. For example, to get the predicted values and
their standard error. The function gets the model and a `DataFrame` with the values of the
raster. It should return a matrix or a `DataFrame`, with a column for each layer of the
output.

```{code-cell} python
def predfun(model, data):
    x = model.get_prediction(data).summary_frame()
    return x[["mean", "mean_se"]]

r2 = logo.predict(model, predfun)
r2.plot(figsize=(9, 3.5));
```

### Principal components

There are two methods for principal component analysis: `princomp` (computed from the
covariance of the layers) and `prcomp` (computed from the cell values).

```{code-cell} python
pca = logo.prcomp()
pca
```

```{code-cell} python
x = logo.predict(pca)
x.plot(figsize=(9, 7));
```

You can also use other packages. With a very large raster you may want to use a sample of the
cells to fit the model. In this case we need to use a function because the method to compute
the components is not called `predict`.

```{code-cell} python
from sklearn.decomposition import PCA

sr = logo.spat_sample(100, "regular")
pca = PCA().fit(sr)
x = logo.predict(pca, lambda m, d: m.transform(d))
x
```

### Random Forest

```{code-cell} python
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier

rfmod = RandomForestRegressor(random_state=1).fit(v[logo.names], v["pa"])
r3 = logo.predict(rfmod)

# get class membership probabilities
rfmod2 = RandomForestClassifier(random_state=1).fit(v[logo.names], v["pa"])
r4 = logo.predict(rfmod2, lambda m, d: m.predict_proba(d))
r4 = r4.set_names(["absent", "present"])
r4.plot(figsize=(9, 3.5));
```

### k-nearest neighbors

```{code-cell} python
from sklearn.neighbors import KNeighborsClassifier

knn = KNeighborsClassifier(1).fit(v[logo.names], v["pa"])
k = logo.predict(knn)
k.plot();
```

## Interpolate

The `interpolate` method is like `predict`, but it is for models that have the coordinates of
the cells as predictor variables. These variables are called "x" and "y" (you can change that
with argument `xy_names`).

### Thin plate spline interpolation with x and y only

```{code-cell} python
from scipy.interpolate import RBFInterpolator

# example data
r = spat.rast(DATA + "meuse.tif")
ra = r.aggregate(5, na_rm=True)
d = ra.as_data_frame(xy=True)
d.head()
```

```{code-cell} python
# thin plate spline model
tps = RBFInterpolator(d[["x", "y"]], d["meuse"], kernel="thin_plate_spline")

# use the model to predict values at all locations
x = spat.rast(r)
p = x.interpolate(tps, lambda m, d: m(d))
p = p.mask(r)
p.plot();
```

### With another predictor variable

A Gaussian process (kriging) model also provides the standard error of the prediction. Here we
use the coordinates, and another predictor variable, let's call it elevation. The variables have
very different scales, so we first standardize them.

```{code-cell} python
elevation = (r.init("x") * r.init("y")) / 100000000
elevation = elevation.set_names(["elev"]).mask(r)

d["elev"] = elevation.extract(d[["x", "y"]].to_numpy())["elev"]
d = d.dropna()
```

```{code-cell} python
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, WhiteKernel
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

vars = ["x", "y", "elev"]
gp = make_pipeline(
    StandardScaler(),
    GaussianProcessRegressor(RBF() + WhiteKernel(), normalize_y=True, random_state=1)
)
gp.fit(d[vars], d["meuse"])

def predse(m, d):
    y, se = m.predict(d[vars], return_std=True)
    return pd.DataFrame({"prediction": y, "se": se})

p3 = elevation.interpolate(gp, predse, na_rm=True)
p3.plot(figsize=(9, 5));
```

### Inverse distance weighted (IDW)

The `meuse` data has the concentrations of heavy metals in the top soil at 155 locations in a
flood plain of the river Meuse. Here we use the concentration of zinc (ppm).

```{code-cell} python
meuse = pd.read_csv(DATA + "meuse.csv")
meuse.head()
```

There are methods for simple interpolation of points. `interp_idw` uses all points within a
distance (`radius`) of the center of a cell.

```{code-cell} python
r = spat.rast(DATA + "meuse.tif")
xyz = meuse[["x", "y", "zinc"]].to_numpy()
idw = r.interp_idw(xyz, radius=1000, power=2)
idw = idw.set_names(["zinc"])
idw.mask(r).plot();
```

### Kriging

Kriging with the *pykrige* package. We first fit a spherical variogram.

Ordinary kriging

```{code-cell} python
from pykrige.ok import OrdinaryKriging

xy = meuse[["x", "y"]].to_numpy(dtype=float)
z = np.log(meuse["zinc"].to_numpy())
ok = OrdinaryKriging(xy[:, 0], xy[:, 1], z, variogram_model="spherical", nlags=30, weight=True)

# partial sill, range, nugget
ok.variogram_model_parameters
```

The predict function returns the predicted value and the kriging variance.

```{code-cell} python
def predok(m, d):
    y, var = m.execute("points", d["x"].to_numpy(), d["y"].to_numpy())
    return pd.DataFrame({"prediction": y, "variance": var})

OK = r.interpolate(ok, predok)
OK.mask(r).plot(figsize=(9, 5));
```

Universal kriging, using elevation as a covariate. This requires a raster with the elevation,
which we create by interpolating the elevation of the sample points.

```{code-cell} python
from pykrige.uk import UniversalKriging

elev = r.interp_idw(meuse[["x", "y", "elev"]].to_numpy(), radius=1000, power=2)
elev = elev.set_names(["elev"])

uk = UniversalKriging(xy[:, 0], xy[:, 1], z, variogram_model="spherical", nlags=30,
                      weight=True, drift_terms=["specified"],
                      specified_drift=[meuse["elev"].to_numpy()])

def preduk(m, d):
    y, var = m.execute("points", d["x"].to_numpy(), d["y"].to_numpy(),
                       specified_drift_arrays=[d["elev"].to_numpy()])
    return pd.DataFrame({"prediction": y, "variance": var})

UK = elev.mask(r).interpolate(uk, preduk, na_rm=True)
UK.plot(figsize=(9, 5));
```

See the chapter on [interpolation](../analysis/4-interpolation.md) for more about these methods
and how to evaluate them.
