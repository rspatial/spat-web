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

# Model fitting, prediction, and evaluation

## Model fitting

Model fitting is technically quite similar across the modeling methods that exist in *Python*. In the *scikit-learn* package, models have a method `fit` that takes a matrix or `DataFrame` with the independent variables, and an array with the dependent variable. In the *statsmodels* package you can use a formula that identifies the dependent and independent variables, accompanied with a `DataFrame` that holds these variables.

A simple formula could look like: `y ~ x1 + x2 + x3`, i.e., y is a function of x1, x2, and x3. See the [documentation](https://www.statsmodels.org/stable/example_formulas.html) for more details about the formula syntax. In the example below, the function `glm` is used to fit generalized linear models. We use the binomial family (logistic regression) because the dependent variable `pb` can only be 0 or 1. The `fit` method returns an object with the fitted model.

Note that in the examples below, we are using the `DataFrame` 'sdmdata' again. First read `sdmdata` from disk (we saved it at the end of the previous chapter). `presvals` has the values for the presence points only.

```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import spat

DATA = "../../data/"
sdmdata = pd.read_csv(DATA + "sdm/sdmdata.csv")
presvals = sdmdata[sdmdata["pb"] == 1].drop(columns="pb")
```

```{code-cell} python
import statsmodels.formula.api as smf
import statsmodels.api as sm

m1 = smf.glm("pb ~ bio1 + bio5 + bio12", data=sdmdata, family=sm.families.Binomial()).fit()
m1.summary()
```

```{code-cell} python
f = "pb ~ " + " + ".join(presvals.columns)
f
```

```{code-cell} python
m2 = smf.glm(f, data=sdmdata, family=sm.families.Binomial()).fit()
m2.params
```

Some models only use presence points. The envelope model (a.k.a. "Bioclim") is an example. For each variable, it computes the percentile of a value in the distribution of the values at the presence locations. The closer to the 50th percentile (the median), the more suitable the location is. The tails of the distribution are not distinguished, that is, the 10th percentile is treated as equivalent to the 90th percentile. The final score is the lowest score across all variables, multiplied by two, such that the scores are between 0 and 1. That is easy to implement. Here we define a class with a `fit` and a `predict` method, as in *scikit-learn*.

```{code-cell} python
class Envelope:
    """The Bioclim (climate envelope) model"""

    def fit(self, x):
        self.names = list(x.columns)
        self.presence = {n: np.sort(x[n].dropna()) for n in self.names}
        return self

    def predict(self, x):
        scores = []
        for n in self.names:
            p, v = self.presence[n], x[n].to_numpy()
            # fraction of the presence values that are smaller
            # (values that are the same count for half)
            r = (np.searchsorted(p, v, "left") + np.searchsorted(p, v, "right")) / (2 * len(p))
            scores.append(2 * np.minimum(r, 1 - r))
        return np.min(scores, axis=0)
```

It only uses presence data, so we use 'presvals' instead of 'sdmdata'.

```{code-cell} python
bc = Envelope().fit(presvals[["bio1", "bio5", "bio12"]])
```

## Model prediction

Different modeling methods return different types of 'model' objects. All of these 'model' objects, irrespective of their exact class, have a `predict` method to make predictions for any combination of values of the independent variables. This is illustrated in the example below where we make predictions with the glm model object 'm1' and for envelope model 'bc', for four records with values for variables bio1, bio5 and bio12 (the variables used in the example above to create the model objects). The predicted values are between 0 and 1.

```{code-cell} python
d = pd.DataFrame({
    "bio1": [40, 150, 200, 260],
    "bio5": [150, 250, 290, 320],
    "bio12": [600, 1600, 1700, 2500],
})
d
```

```{code-cell} python
m1.predict(d)
```

```{code-cell} python
bc.predict(d)
```

Making such predictions for a few environments can be very useful to explore and understand model predictions. For example, to create a response plot for a variable, with the other variables at their median value.

```{code-cell} python
# 100 values for bio1
x = pd.DataFrame({"bio1": np.linspace(presvals["bio1"].min(), presvals["bio1"].max(), 100)})
# median for the other variables
x["bio5"] = presvals["bio5"].median()
x["bio12"] = presvals["bio12"].median()

plt.plot(x["bio1"], bc.predict(x))
plt.xlabel("bio1")
plt.ylabel("predicted value");
```

In most cases, however, the purpose of SDM is to create a map of suitability scores. We can do that with the `predict` method of a SpatRaster, as long as the variable names in the model object are available as layers in the SpatRaster object.

```{code-cell} python
predictors = spat.rast(DATA + "sdm/bio.tif")
predictors.names
```

```{code-cell} python
p = predictors.predict(m1)
p.plot(figsize=(7, 6), main="suitability");
```

## Model evaluation

It is much easier to create a model and make a prediction than to assess how good the model is, and whether it can be used for a specific purpose. Most model types have different measures that can help to assess how good the model fits the data. It is worth becoming familiar with these and understanding their role, because they help you to assess whether there is anything substantially wrong with your model. Most statistics or machine learning texts will provide some details. For instance, for a GLM one can look at how much deviance is explained, whether there are patterns in the residuals, whether there are points with high leverage and so on. However, since many models are to be used for prediction, much evaluation is focused on how well the model predicts to points not used in model training (see following section on data partitioning).  Before we start to give some examples of statistics used for this evaluation, it is worth considering what else can be done to evaluate a model. Useful questions include:

- Does the model seem sensible, ecologically?

- Do the fitted functions (the shapes of the modeled relationships) make sense?

- Do the predictions seem reasonable? (map them, and think about them)

- Are there any spatial patterns in model residuals? (see Leathwick and Whitehead 2001 for an interesting example)

Most modelers rely on cross-validation. This consists of creating a model with one 'training' data set, and testing it with another data set of known occurrences. Typically, training and testing data are created through random sampling (without replacement) from a single data set. Only in a few cases, e.g. Elith *et al.*, 2006, training and test data are from different sources and pre-defined.

Different measures can be used to evaluate the quality of a prediction (Fielding and Bell, 1997, Liu et al., 2011; and Potts and Elith (2006) for abundance data), perhaps depending on the goal of the study. Many measures for evaluating models based on presence-absence or presence-only data are 'threshold dependent'. That means that a threshold must be set first (e.g., 0.5, though 0.5 is rarely a sensible choice – e.g. see Liu et al. 2005). Predicted values above that threshold indicate a prediction of 'presence', and values below the threshold indicate 'absence'. Some measures emphasize the weight of false absences; others give more weight to false presences.

Much used statistics that are threshold independent are the correlation coefficient and the Area Under the Receiver Operator Curve (AUROC, generally further abbreviated to AUC). AUC is a measure of rank-correlation. In unbiased data, a high AUC indicates that sites with high predicted suitability values tend to be areas of known presence and locations with lower model prediction values tend to be areas where the species is not known to be present (absent or a random point). An AUC score of 0.5 means that the model is as good as a random guess. See Phillips *et al.* (2006) for a discussion on the use of AUC in the context of presence-only rather than presence/absence data.

Here we illustrate the computation of the correlation coefficient and AUC with two random variables. `p` (presence) has higher values, and represents the predicted value for 50 known cases (locations) where the species is present, and `a` (absence) has lower values, and represents the predicted value for 50 known cases (locations) where the species is absent.

```{code-cell} python
rng = np.random.default_rng(1)
p = rng.normal(0.7, 0.3, 50)
a = rng.normal(0.4, 0.4, 50)

fig, axes = plt.subplots(1, 2, figsize=(9, 4))
axes[0].plot(np.sort(p), "o", color="red", label="presence")
axes[0].plot(np.sort(a), "^", color="blue", label="absence")
axes[0].legend()
axes[1].boxplot([a, p], tick_labels=["absence", "presence"]);
```

We created two variables with random normally distributed values, but with different mean and standard deviation. The two variables clearly have different distributions, and the values for 'presence' tend to be higher than for 'absence'. Here is how you can compute the correlation coefficient and the AUC:

```{code-cell} python
from scipy.stats import mannwhitneyu

comb = np.concatenate([p, a])
group = np.repeat([1, 0], [len(p), len(a)])
np.corrcoef(comb, group)[0, 1]
```

```{code-cell} python
auc = mannwhitneyu(p, a).statistic / (len(p) * len(a))
auc
```

Below we write a function, `pa_evaluate`, to compute these, and other statistics, more conveniently. It also computes the threshold at which the sum of the sensitivity (true positive rate) and specificity (true negative rate) is highest. We use the `roc_curve` function from *scikit-learn*. It returns the false positive rate (`fpr`), and the true positive rate (`tpr`) for all relevant thresholds.

```{code-cell} python
from sklearn.metrics import roc_curve, roc_auc_score

def pa_evaluate(p, a):
    pred = np.concatenate([p, a])
    obs = np.repeat([1, 0], [len(p), len(a)])
    fpr, tpr, threshold = roc_curve(obs, pred)
    return {
        "np": len(p),
        "na": len(a),
        "cor": np.corrcoef(pred, obs)[0, 1],
        "auc": roc_auc_score(obs, pred),
        "max_spec_sens": threshold[(tpr - fpr).argmax()],
    }

pd.Series(pa_evaluate(p, a))
```

```{code-cell} python
fig, ax = plt.subplots(figsize=(6, 4))
ax.hist([a, p], bins=15, histtype="step", density=True, color=["blue", "red"], label=["absence", "presence"])
ax.legend(loc="upper left");
```

Back to some real data, presence-only in this case. We'll divide the data into two random sets, one for training a Bioclim model, and one for evaluating the model.

```{code-cell} python
traindata = sdmdata.sample(frac=0.75, random_state=1)
testdata = sdmdata.drop(index=traindata.index)
traindata = traindata[traindata["pb"] == 1].drop(columns="pb")

bc = Envelope().fit(traindata)
p = bc.predict(testdata[testdata["pb"] == 1])
a = bc.predict(testdata[testdata["pb"] == 0])
pd.Series(pa_evaluate(p, a))
```

```{code-cell} python
from sklearn.metrics import RocCurveDisplay

obs = np.repeat([1, 0], [len(p), len(a)])
RocCurveDisplay.from_predictions(obs, np.concatenate([p, a]), plot_chance_level=True);
```

In real projects, you would want to use "k-fold" data partitioning instead of a single random sample. To do that, we create an array that assigns each row in the data matrix to a group (between 0 and k-1). You can also use the `KFold` class in *scikit-learn*.

Let's first create presence and background data.

```{code-cell} python
pres = sdmdata[sdmdata["pb"] == 1].drop(columns="pb")
back = sdmdata[sdmdata["pb"] == 0].drop(columns="pb")
```

The background data will only be used for model testing and does not need to be partitioned. We now partition the data into 5 groups.

```{code-cell} python
k = 5
rng = np.random.default_rng(2)
group = rng.permutation(np.arange(len(pres)) % k)
group[0:10]
```

```{code-cell} python
np.unique(group, return_counts=True)
```

Now we can fit and test our model five times. In each run, the records corresponding to one of the five groups are only used to evaluate the model, while the other four groups are only used to fit the model. The results are stored in a list called `e`.

```{code-cell} python
e = []
for i in range(k):
    train = pres[group != i]
    test = pres[group == i]
    bc = Envelope().fit(train)
    p = bc.predict(test)
    a = bc.predict(back)
    e.append(pa_evaluate(p, a))
```

Let's look at the AUC values and at the "maximum of the sum of the sensitivity (true positive rate) and specificity (true negative rate)" threshold "max_spec_sens" (this is sometimes used as a threshold for setting cells to presence or absence).

```{code-cell} python
e = pd.DataFrame(e)
e
```

```{code-cell} python
e.mean()
```

The use of AUC in evaluating SDMs has been criticized (Lobo et al. 2008, Jiménez-Valverde 2011). A particularly sticky problem is that the values of AUC vary with the spatial extent used to select background points. Generally, the larger that extent, the higher the AUC value. Therefore, AUC values are generally biased and cannot be directly compared. Hijmans (2012) suggests that one could remove "spatial sorting bias" (the difference between the distance from testing-presence to training-presence and the distance from testing-absence to training-presence points) through "point-wise distance sampling".

First we split the presence locations and a sample of background locations into data for training and for testing.

```{code-cell} python
bradypus = pd.read_csv(DATA + "sdm/bradypus.csv")[["lon", "lat"]].to_numpy()
backgr = predictors.spat_sample(5000, na_rm=True, as_points=True).crds()

def split(x, seed, f=0.25):
    i = np.random.default_rng(seed).permutation(len(x))
    n = int(f * len(x))
    return x[i[n:]], x[i[:n]]

pres_train, pres_test = split(bradypus, 0)
back_train, back_test = split(backgr, 9)
```

```{code-cell} python
def mindist(x, y):
    # distance from each point in x to the nearest point in y
    return spat.distance_points(x, y, lonlat=True).min(axis=1)

pdist = mindist(pres_test, pres_train)
bdist = mindist(back_test, pres_train)

pdist.mean() / bdist.mean()
```

This ratio is an indicator of spatial sorting bias (SSB). If there is no SSB this value should be 1; in these data it is close to zero, indicating that SSB is very strong.

Let's create a subsample in which SSB is removed. For each testing-presence point, we select the background point for which the distance to the nearest training-presence point is most similar. Pairs for which the difference between these distances is more than 10% (`tr=0.1`) are not used, and each background point is used only once.

```{code-cell} python
def pwd_sample(fixed, sample, tr=0.33, seed=0):
    sample = sample.copy()
    out = np.full(len(fixed), -1)
    for i in np.random.default_rng(seed).permutation(len(fixed)):
        d = np.abs(sample - fixed[i])
        j = d.argmin()
        if d[j] <= tr * fixed[i]:
            out[i] = j
            # do not use this one again
            sample[j] = np.inf
    return out

i = pwd_sample(pdist, bdist, tr=0.1)
pres_test_pwd = pres_test[i >= 0]
back_test_pwd = back_test[i[i >= 0]]
len(pres_test_pwd)
```

```{code-cell} python
mindist(pres_test_pwd, pres_train).mean() / mindist(back_test_pwd, pres_train).mean()
```

Spatial sorting bias is much reduced now; but notice how the AUC dropped.

```{code-cell} python
def values(xy):
    return predictors.extract(xy, id=False).dropna()

bc = Envelope().fit(values(pres_train))
pd.Series(pa_evaluate(bc.predict(values(pres_test)), bc.predict(values(back_test))))
```

```{code-cell} python
pd.Series(pa_evaluate(bc.predict(values(pres_test_pwd)), bc.predict(values(back_test_pwd))))
```
