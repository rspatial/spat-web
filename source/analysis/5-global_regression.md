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

# Spatial distribution models

This page shows how you can use the Random Forest algorithm to make spatial predictions. This approach is widely used, for example to classify remote sensing data into different land cover classes. But here our objective is to predict the entire range of a species based on a set of locations where it has been observed. As an example, we use the hominid species *Imaginus magnapedum* (also known under the vernacular names of "bigfoot" and "sasquatch"). This species is believed to occur in the United States, but it is so hard to find by scientists that its very existence is commonly denied by the mainstream media --- despite the many reports on Twitter! For more information about this controversy, see the article by Lozier, Aniello and Hickerson: [Predicting the distribution of Sasquatch in western North America: anything goes with ecological niche modelling](https://doi.org/10.1111/j.1365-2699.2009.02152.x).

We will use "citizen-science" data to find out:

   a) What the complete range of the species might be.

   b) How good (general) our model is by predicting the range of the Eastern sub-species, with data from the Western sub-species.

   c) How climate change might affect its distribution.

In this context, this type of analysis is often referred to as 'species distribution modeling' or 'ecological niche modeling'. [Here is a more in-depth discussion](../sdm/index.rst) of this technique.

## Data

### Observations

We get a data set of reported Bigfoot observations.

```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import spat

DATA = "../../data/"
bf = pd.read_csv(DATA + "bigfoot.csv")
bf.shape
```

```{code-cell} python
bf.head()
```

It is always good to first plot the locations to see what we are dealing with.

```{code-cell} python
bnds = spat.vect(DATA + "north_america.gpkg")
xy = bf[["lon", "lat"]].to_numpy()

ax = bnds.plot(col="none", figsize=(8, 5))
ax.plot(xy[:, 0], xy[:, 1], ".", color="red", ms=3)
ax.set_xlim(-160, -50)
ax.set_ylim(20, 70);
```

So they are in Canada and in the United States, but no reports from Mexico, so far.

### Predictor variables

Here, as is common in species distribution modeling, we use climate data as predictor variables in our model. Specifically, we use "bioclimatic variables", see [this page](https://www.worldclim.org/data/bioclim.html). Here we use a spatial resolution of 10 minutes (one sixth of a degree). That is relatively coarse but it makes downloading and processing faster.

```{code-cell} python
wc = spat.rast(DATA + "wc_na.tif")
wc.names = [f"bio{i}" for i in range(1, 20)]
wc[["bio1", "bio12"]].plot(figsize=(9, 3.5));
```

(This file has the data for North America.) Now extract climate data for the locations of our observations. In that way, we can find out what the climate conditions are that the species likes, apparently.

```{code-cell} python
bfc = wc.extract(xy, id=False)
bfc.head(3)
```

Now we can plot the species' distribution in a part of the *environmental* space. Here is a plot of temperature vs rainfall of sites where Bigfoot was observed.

```{code-cell} python
plt.plot(bfc["bio1"], bfc["bio12"], "o", mfc="none", color="red")
plt.xlabel("Annual mean temperature (°C)")
plt.ylabel("Annual precipitation (mm)");
```

### Background data

Normally, one would build a model that would compare the values of the predictor variables at the locations where something was observed, with those values at the locations where it was not observed. But we do not have data from a systematic survey that determined presence and absence. We have presence-only data. (And, determining absence is not that simple. You blink and Bigfoot is gone!).

The common approach to deal with this type of data is to not model presence versus absence, but presence versus "background". The "background" is the random (or maximum entropy) expectation; it is what you would get if the species had no preference for any of the predictor variables (or to other variables that are not in the model, but correlated with the predictor variables).

There is not much point in taking absence data from very far away (tropical Africa or Antarctica). Typically they are taken from more or less the entire study area for which we have presence data.

To do so, I first get the extent of all points, and expand it with one degree on each side.
```{code-cell} python
ext_bf = spat.vect(xy).extent.extend(1)
ext_bf
```

And then I take 5000 random samples (excluding missing values) from SpatExtent `ext_bf`, by using it as a "window" (blacking out all other areas) on the climate SpatRaster.

```{code-cell} python
wc.window = ext_bf
bg = wc.spat_sample(5000, "random", na_rm=True, xy=True)
bg.head()
```

Instead of using `window` you could also subset the climate data like this: `wc = wc.crop(ext_bf)`.

Above, with `spat_sample`, I used the argument `xy=True` to be able to show where these points are from:

```{code-cell} python
bg.plot.scatter("x", "y", s=2);
```

But we otherwise do not need them so I remove them again.

```{code-cell} python
bg = bg[wc.names]
```

We can now compare the climate of the presence and background points, for example, for temperature and rainfall.

```{code-cell} python
plt.plot(bg["bio1"], bg["bio12"], "o", mfc="none", color="black", ms=3, label="background")
plt.plot(bfc["bio1"], bfc["bio12"], "+", color="red", ms=4, label="observed")
plt.xlabel("Annual mean temperature (°C)")
plt.ylabel("Annual precipitation (mm)")
plt.legend(loc="upper left");
```

So we see that while Bigfoot is widespread, it is not common in cold areas, nor in hot and dry areas.

### East vs West

I am first going to split the data into East and West. This is because I believe there are two sub-species (The Eastern Sasquatch is darker, less hairy, and has more pointy ears). I am principally interested in the western sub-species. Note how I use the original coordinates to subset the climate data. We can do this because they are in the same order.

```{code-cell} python
# eastern points
bfe = bfc[bf["lon"] > -102]
# western points
bfw = bfc[bf["lon"] <= -102]
```

And now I combine the presence ("1") with the background ("0") data (I use the same background data for both sub-species).

```{code-cell} python
def combine(presence, background):
    x = pd.concat([presence, background], ignore_index=True)
    x.insert(0, "pa", np.repeat([1, 0], [len(presence), len(background)]))
    return x.dropna()

dw = combine(bfw, bg)
de = combine(bfe, bg)
dw.shape, de.shape
```

## Fit a model

Now we have the data to fit a model. Let's first look at a Classification and Regression Trees (CART) model.

### CART

```{code-cell} python
from sklearn.tree import DecisionTreeRegressor

xvars = wc.names
cart = DecisionTreeRegressor(random_state=0).fit(dw[xvars], dw["pa"])
cart.get_n_leaves()
```

The "complexity parameter" (`ccp_alpha`) can be used to avoid overfitting. We can use cross-validation to see how the quality of the predictions changes with the value of this parameter.

```{code-cell} python
from sklearn.model_selection import KFold, cross_val_score

alpha = [0, 0.0001, 0.0002, 0.0005, 0.001, 0.002, 0.005, 0.01]
folds = KFold(10, shuffle=True, random_state=0)
err = []
for a in alpha:
    m = DecisionTreeRegressor(ccp_alpha=a, random_state=0)
    err.append(-cross_val_score(m, dw[xvars], dw["pa"], cv=folds, scoring="neg_mean_squared_error").mean())

pd.DataFrame({"ccp_alpha": alpha, "mean squared error": err})
```

The tree without any pruning (complexity of zero) is not the best one. Fit the model again, with fewer splits.

```{code-cell} python
cart = DecisionTreeRegressor(ccp_alpha=0.002, random_state=0).fit(dw[xvars], dw["pa"])
cart.get_n_leaves()
```

And here is the tree:

```{code-cell} python
from sklearn.tree import plot_tree

fig, ax = plt.subplots(figsize=(10, 6))
plot_tree(cart, feature_names=xvars, filled=True, impurity=False, precision=2, ax=ax);
```

__Question 1__: *What are the environmental conditions that Bigfoot appears to enjoy most?*

And now we can use the model to show how attractive the climate is for this species.

```{code-cell} python
x = wc.predict(cart, na_rm=True)
x = x.round(2)
x.plot(type="classes", main="CART");
```

Notice that there are only a few values, one for each leaf of the regression tree.

### Random Forest

CART gives us a nice result to look at that can be easily interpreted (as you just illustrated with your answer to Question 1). But the approach suffers from high variance (meaning that the model tends to be over-fit; it is different each time a somewhat different dataset is used); and the quality of its predictions suffers from that. Random Forest does not have that problem as much. Above, with CART, we used regression; let's do both regression and classification here.

But first I set some points aside for validation (normally we would do k-fold cross-validation, but we keep it simple here).

```{code-cell} python
test = dw.sample(frac=0.2, random_state=123)
train = dw.drop(index=test.index)
```

First we do classification. We use a character variable for presence/background.

```{code-cell} python
fpa = train["pa"].map({0: "background", 1: "presence"})
```

Now fit the Random Forest model.

```{code-cell} python
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor

crf = RandomForestClassifier(500, oob_score=True, n_jobs=-1, random_state=1)
crf.fit(train[xvars], fpa)

# OOB error rate
1 - crf.oob_score_
```

```{code-cell} python
# confusion matrix, using the OOB predictions
pred = crf.classes_[crf.oob_decision_function_.argmax(axis=1)]
conf = pd.crosstab(fpa, pred, rownames=["observed"], colnames=["predicted"])
conf["class.error"] = [conf.iloc[0, 1] / conf.iloc[0].sum(), conf.iloc[1, 0] / conf.iloc[1].sum()]
conf
```

The Out-Of-Bag (OOB) error rate is small. But note that the error rate for the presence points is much higher than for the background points.

The variable importance plot shows which variables are most important in fitting the model.
This is computed by randomizing each variable one by one, and then evaluating the decline in the quality of the predictions. We do that with the test data.

```{code-cell} python
from sklearn.inspection import permutation_importance

imp = permutation_importance(crf, test[xvars], test["pa"].map({0: "background", 1: "presence"}),
                             n_repeats=10, random_state=1)
imp = pd.Series(imp.importances_mean, index=xvars).sort_values()
imp.plot.barh(xlabel="decrease in accuracy");
```

Now we use regression, rather than classification. First we tune a parameter.

```{code-cell} python
trf = []
for m in [2, 4, 6, 9, 12]:
    x = RandomForestRegressor(250, max_features=m, oob_score=True, n_jobs=-1, random_state=1)
    x.fit(train[xvars], train["pa"])
    trf.append([m, np.mean((train["pa"] - x.oob_prediction_)**2)])

trf = pd.DataFrame(trf, columns=["max_features", "OOB error"])
trf
```

```{code-cell} python
mt = int(trf["max_features"][trf["OOB error"].argmin()])
mt
```

__Question 2__: *What did we find here? What does the value of `mt` represent?*

```{code-cell} python
ntree = [25, 50, 100, 150, 200, 250]
err = []
for n in ntree:
    rrf = RandomForestRegressor(n, max_features=mt, min_samples_leaf=5, oob_score=True, n_jobs=-1, random_state=1)
    rrf.fit(train[xvars], train["pa"])
    err.append(np.mean((train["pa"] - rrf.oob_prediction_)**2))

plt.plot(ntree, err, color="black")
plt.xlabel("trees")
plt.ylabel("Error");
```

__Question 3__: *What does this plot show us?*

## Predict

We can use the model to make predictions to any other place for which we have values for the predictor variables. Our climate data is global so we could find suitable areas for Bigfoot in Australia, but let's stick to North America for now.

### Regression

```{code-cell} python
rp = wc.predict(rrf, na_rm=True)
rp.plot(main="suitability");
```

Note that the regression predictions are well-behaved, in the sense that they are between 0 and 1. However, they are continuous within that range, and if you wanted presence/absence, you would need a threshold. To get the optimal threshold, you need data that were not used to fit the model. Here I use the test data that we set aside above. The function below computes the AUC (see the section on [species distribution modeling](../sdm/5-models.md)), and the threshold for which the sum of the sensitivity and specificity is highest.

```{code-cell} python
from sklearn.metrics import roc_curve, roc_auc_score

def pa_evaluate(model, d):
    pred = model.predict(d[xvars])
    fpr, tpr, threshold = roc_curve(d["pa"], pred)
    return {
        "pred": pred,
        "auc": roc_auc_score(d["pa"], pred),
        "max_spec_sens": threshold[(tpr - fpr).argmax()],
        "fpr": fpr,
        "tpr": tpr
    }

eva = pa_evaluate(rrf, test)
eva["auc"], eva["max_spec_sens"]
```

We can make a [ROC plot](https://en.wikipedia.org/wiki/Receiver_operating_characteristic).
```{code-cell} python
def plotroc(e, ax):
    ax.plot(e["fpr"], e["tpr"], color="red")
    ax.axline((0, 0), slope=1, color="gray")
    ax.set(xlabel="False positive rate", ylabel="True positive rate", title=f"AUC = {e['auc']:.3f}")

fig, ax = plt.subplots(figsize=(5, 5))
plotroc(eva, ax)
```

This suggests that the model is very good at distinguishing presence from background points. This is perhaps better illustrated with these plots:

```{code-cell} python
def plotbox(e, d, ax):
    p = e["pred"]
    ax.boxplot([p[d["pa"] == 0], p[d["pa"] == 1]], tick_labels=["background", "presence"])

fig, axes = plt.subplots(1, 2, figsize=(9, 4))
plotbox(eva, test, axes[0])
for pa, col in zip([0, 1], ["blue", "red"]):
    axes[1].hist(eva["pred"][test["pa"] == pa], bins=20, density=True, histtype="step", color=col)
```

To determine presence/absence and plot the prediction, we can use the "max specificity + sensitivity" threshold.
```{code-cell} python
tr = eva["max_spec_sens"]
(rp > tr).plot(type="classes", main="presence");
```

### Classification

We can also use the classification Random Forest model to make a prediction.

```{code-cell} python
rc = wc.predict(crf, na_rm=True)
rc.plot(main="classification");
```

They are different because the classification used a threshold of 0.5, which is not necessarily appropriate.

You can get probabilities for the classes (in this case there are 2 classes, background and presence, and I only plot presence).

```{code-cell} python
rc2 = wc.predict(crf, lambda m, d: m.predict_proba(d)[:, 1], na_rm=True)
rc2.plot(main="presence");
```

## Extrapolation

Now, let's see if our model is general enough to predict the distribution of the Eastern sub-species.

```{code-cell} python
eva2 = pa_evaluate(rrf, de)
eva2["auc"], eva2["max_spec_sens"]
```

```{code-cell} python
fig, axes = plt.subplots(1, 2, figsize=(9, 4))
plotroc(eva2, axes[0])
plotbox(eva2, de, axes[1])
```

By this measure, it is a *terrible* model -- as we already saw on the map. So our model is really good in predicting the range of the West, but it cannot extrapolate at all to the East.

```{code-cell} python
ax = rc.plot(main="classification")
ax.plot(xy[:, 0], xy[:, 1], ".", color="black", ms=2);
```

__Question 4__: *Why would it be that the model does not extrapolate well?*

An important question in the biogeography of the Bigfoot would be if it can survive in other parts of the world (it has been spotted trying to get on commercial flights leaving North America).

Let's see. For this we use climate data for the entire world (with a spatial resolution of 30 minutes).

```{code-cell} python
wrld = spat.vect(DATA + "sdm/world.gpkg")
wcg = spat.rast(DATA + "wc_world_30m.tif")
wcg.names = wc.names
pm = wcg.predict(rrf, na_rm=True)
ax = pm.plot(main="suitability", figsize=(10, 5))
wrld.lines(ax=ax, col="black", lwd=0.5);
```

__Question 5__: *What are some countries that should consider Bigfoot as a potential invasive species?*

## Climate change

We can also estimate range shifts due to climate change. We can use the same model, but now extrapolate in time (and space). We use the climate for 2061-2080, as projected with the climate model CNRM-CM6-1 for the scenario "SSP5-8.5". These data are also from [WorldClim](https://www.worldclim.org/data/cmip6/cmip6climate.html).

```{code-cell} python
fut = spat.rast(DATA + "wc_na_2070.tif")
fut.names = wc.names
fut.window = ext_bf
pfut = fut.predict(rrf, na_rm=True)
pfut.plot(main="suitability");
```

__Question 6__: *Make a map to show where conditions are improving for western bigfoot, and where they are not. Is the species headed toward extinction?*

## Further reading

More on [Species distribution modeling](../sdm/index.rst).
