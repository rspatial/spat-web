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

# Supervised Classification

Here we explore supervised classification for a simple land use land cover (LULC) mapping task. Various supervised classification algorithms exist, and the choice of algorithm can affect the results. Here we explore two related algorithms (CART and Random Forest).

In supervised classification, we have prior knowledge about some of the land-cover types through, for example, fieldwork, reference spatial data or interpretation of high resolution imagery (such as available on Google maps). Specific sites in the study area that represent homogeneous examples of these known land-cover types are identified. These areas are commonly referred to as training sites because the spectral properties of these sites are used to train the classification algorithm.

The following example uses a Classification and Regression Trees (CART) classifier (Breiman et al. 1984) ([further reading](https://doi.org/10.1016/S0034-4257%2897%2900049-7)) to predict land use land cover classes in the study area.

We will take the following steps:

* Create sample sites used for classification
* Extract cell values from Landsat data for the sample sites
* Train the classifier using training samples
* Classify the Landsat data using the trained model
* Evaluate the accuracy of the model

## Landsat data to classify
Here is our Landsat data.

```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import spat

# We read the 6 bands from the Landsat image we previously used
DATA = "../../data/"
raslist = [DATA + f"rs/LC08_044034_20170614_B{i}.tif" for i in range(2, 8)]
landsat = spat.rast(raslist)
landsat.names = ["blue", "green", "red", "NIR", "SWIR1", "SWIR2"]
```

## Reference data

Training and/or validation data can come from a variety of sources. In this example, we use some training polygons we have already collected from other sources. We have already used this for making the spectral plots. There are 5 distinct classes --- built, cropland, fallow, open, and water --- and we hope to find the pixels that belong to these categories based on our knowledge of training sites.

```{code-cell} python
# load polygons with land use land cover information
samp = spat.vect(DATA + "rs/lcsamples.gpkg")

# check the distribution of the polygons
ax = samp.plot()
samp.text("class", ax=ax);
```

Next we generate random points within the polygons.

```{code-cell} python
# generate point samples from the polygons
ptsamp = samp.spat_sample(200, "random", seed=1)
ptsamp.plot("class", col="Set1");
```

Alternatively, we can generate the training and validation sample sites using reference land use land cover data. For example, the [National Land Cover Database 2011 (NLCD 2011)](https://www.mrlc.gov/nlcd2011.php) is a land cover product for the United States. NLCD is a 30-m Landsat-based land cover database spanning 4 epochs (1992, 2001, 2006 and 2011). NLCD 2011 is based primarily on a decision-tree classification of circa 2011 Landsat data.

Details of the classes mapped in NLCD 2011 can be found [here](https://www.mrlc.gov/node/181). It has two pairs of class values and names that correspond to the levels of land use and land cover classification system. These levels usually represent the level of complexity, level I being the simplest with broad land use land cover categories. Read [this report by Anderson et al](https://pubs.usgs.gov/pp/0964/report.pdf) to learn more about this land use and land cover classification system.

```{code-cell} python
nlcd = spat.rast(DATA + "rs/nlcd-L1.tif")
nlcd.names = ["nlcd2001", "nlcd2011"]

# assign class names as categories (levels)
nlcdclass = ["Water", "Developed", "Barren", "Forest", "Shrubland", "Herbaceous", "Cultivated", "Wetlands"]
classdf = pd.DataFrame({"value": [1, 2, 3, 4, 5, 7, 8, 9], "names": nlcdclass})
nlcd2011 = nlcd["nlcd2011"].set_levels(classdf)

# colors (as hexadecimal codes)
classcolor = ["#5475A8", "#B50000", "#D2CDC0", "#38814E", "#AF963C", "#D1D182", "#FBF65D", "#C8E6F8"]

# plot the locations on top of the original nlcd raster
ax = nlcd2011.plot(col=classcolor)
ptlonlat = ptsamp.project(nlcd2011.crs)
ptlonlat.points(ax=ax, col="black", cex=0.5);
```

Generate sample sites from the NLCD SpatRaster.

```{code-cell} python
# Sampling
samp2011 = nlcd2011.spat_sample(200, method="regular")

# Number of samples in each class
samp2011.value_counts()
```

## Extract reflectance values for the training sites

Once we have the training sites, we can extract the cell values from each layer in `landsat`. These values will be the predictor variables and "class" from `ptsamp` will be the response variable.

```{code-cell} python
# extract the reflectance values for the locations
df = landsat.extract(ptsamp, id=False)

# Quick check for the extracted values
df.head()
```

```{code-cell} python
# combine lulc class information with extracted values
sampdata = df.copy()
sampdata.insert(0, "class", ptsamp["class"])
```

## Train the classifier

Now we will train the classification algorithm using the `sampdata` dataset. We use the *scikit-learn* package.

```{code-cell} python
from sklearn.tree import DecisionTreeClassifier

# Train the model
xvars = landsat.names
cartmodel = DecisionTreeClassifier(min_samples_split=5, min_samples_leaf=2, max_depth=5, random_state=1)
cartmodel.fit(sampdata[xvars], sampdata["class"])
```

One of the primary reasons behind choosing a CART model is to have a closer look at the classification model. Unlike other models, CART provides a very simple way of inspecting and plotting the model structure.

```{code-cell} python
from sklearn.tree import export_text, plot_tree

# print trained model
print(export_text(cartmodel, feature_names=xvars))
```

```{code-cell} python
# Plot the trained classification tree
fig, ax = plt.subplots(figsize=(10, 7))
plot_tree(cartmodel, feature_names=xvars, class_names=cartmodel.classes_, filled=True, ax=ax);
```

See the [documentation](https://scikit-learn.org/stable/modules/generated/sklearn.tree.DecisionTreeClassifier.html) of `DecisionTreeClassifier` for the parameters that you can set for building the model. For example, `ccp_alpha` can be used to prune the tree, based on its cost-complexity.

## Classify

Now that we have our trained classification model (`cartmodel`), we can use it to make predictions, that is, to classify all cells in the `landsat` SpatRaster.

**Important** The layer names in the SpatRaster should exactly match those that were used to train the model. This will be the case if the same SpatRaster object was used (via extract) to obtain the values to fit the model. Otherwise you need to specify the matching names.

```{code-cell} python
classified = landsat.predict(cartmodel, lambda m, d: m.predict_proba(d), na_rm=True)
classified.names = cartmodel.classes_
classified
```

```{code-cell} python
classified.plot(type="continuous", figsize=(10, 6));
```

Observe that there are 5 layers in the `classified` object, each layer representing the probability of a particular LULC class. Below, we make a SpatRaster that shows, for each grid cell, the LULC class with the highest probability. (You can get this directly with `landsat.predict(cartmodel, na_rm=True)`.)

```{code-cell} python
lulc = classified.which_max()
lulc
```

The values are the numbers of the layers, starting at zero. To make a nice map, we make the raster categorical, using `set_levels`; and we provide custom colors.

```{code-cell} python
cls = ["built", "cropland", "fallow", "open", "water"]
lulc = lulc.set_levels(pd.DataFrame({"id": range(5), "class": cls}))
lulc.names = ["class"]
lulc
```

```{code-cell} python
mycolor = ["darkred", "yellow", "burlywood", "cyan", "blue"]
lulc.plot(col=mycolor);
```

If you are not satisfied with the results, you can select more samples and use additional predictor variables to see if you can improve the classification. The choice of classifier (algorithm) also plays an important role. Next we show how to test the performance of the classification model.

## Model evaluation

This section discusses how to assess the accuracy of the model to get an idea of how accurate the classified map might be. Two widely used measures in remote sensing are "overall accuracy" and "kappa". You can perform the accuracy assessment using the independent samples.

To evaluate any model, you can use k-fold cross-validation (you can also do single-fold). In this technique the data used to fit the model is split into `k` groups (typically 5 groups). In turn, one of the groups will be used for model testing, while the rest of the data is used for model training (fitting).

```{code-cell} python
rng = np.random.default_rng(99)

# number of folds
k = 5
j = rng.permutation(np.arange(len(sampdata)) % k)
np.bincount(j)
```

Now we train and test the model five times, each time computing the predictions and storing that with the actual values in a list. Later we use the list to compute the final accuracy.

```{code-cell} python
x = []
for i in range(k):
    train = sampdata[j != i]
    test = sampdata[j == i]
    cart = DecisionTreeClassifier(min_samples_split=5, min_samples_leaf=2, max_depth=5, random_state=1)
    cart.fit(train[xvars], train["class"])
    pc = cart.predict(test[xvars])
    # create a DataFrame using the reference and prediction
    x.append(pd.DataFrame({"observed": test["class"], "predicted": pc}))
```

Now combine the five list elements into a single `DataFrame`, and compute a confusion matrix.

```{code-cell} python
y = pd.concat(x)

# confusion matrix
conmat = pd.crosstab(y["observed"], y["predicted"])
conmat
```

__Question 1__: *Comment on the misclassification between different classes.*

__Question 2__: *Can you think of ways to improve the accuracy?*

Compute the overall accuracy and the "kappa" statistic.

Overall accuracy:

```{code-cell} python
# number of total cases/samples
n = conmat.to_numpy().sum()
n
```

```{code-cell} python
# number of correctly classified cases per class
diag = np.diag(conmat)

# Overall Accuracy
OA = diag.sum() / n
OA
```

Kappa:

```{code-cell} python
# observed (true) cases per class
rowsums = conmat.sum(axis=1)
p = rowsums / n

# predicted cases per class
colsums = conmat.sum(axis=0)
q = colsums / n

expAccuracy = (p * q).sum()
kappa = (OA - expAccuracy) / (1 - expAccuracy)
kappa
```

Producer and user accuracy. The producer accuracy is the fraction of the observed (true) cases of a class that was predicted correctly. The user accuracy is the fraction of the cases predicted to be of a class that really are of that class.

```{code-cell} python
# Producer accuracy
PA = diag / rowsums

# User accuracy
UA = diag / colsums

outAcc = pd.DataFrame({"producerAccuracy": PA, "userAccuracy": UA})
outAcc
```

__Question 3__: *Perform the classification using the Random Forest classifier (`RandomForestClassifier`) from the* `scikit-learn` *package.*

__Question 4__: *Plot the results of the CART and Random Forest classifiers side-by-side.*

__Question 5 (optional)__: *Repeat the steps for other years using Random Forest*. For example you can use the cloud-free composite image `data/rs/centralvalley-2001LE7.tif`. This data is collected by the [Landsat 7](https://landsat.gsfc.nasa.gov/landsat-7/) platform. You can use the [National Land Cover Database 2001 (NLCD 2001)](https://www.mrlc.gov/nlcd2011.php) subset of the California Central Valley for generating training sites.

__Question 6 (optional)__: *We have trained the classifiers using unequal samples for each class. Investigate the effect of sample size on classification. Repeat the steps with different subsets, e.g. a sample size of 100, 50, 25 per class, and compare the results. Use the same holdout samples for model evaluation.*
