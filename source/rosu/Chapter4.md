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

# Fundamentals

## Processes and patterns

This handout accompanies Chapter 4 in [O'Sullivan and Unwin (2010)](https://www.wiley.com/en-us/Geographic+Information+Analysis%2C+2nd+Edition-p-9780470288573) by working out the examples in *Python*. Figure 4.2 (on page 96) shows values for a deterministic spatial process z = 2x + 3y. Below are two ways to create such a plot in *Python*. The first one uses *numpy*. That is, it does not use explicitly spatial objects (classes). I use the `meshgrid` function to create matrices with all combinations of the x and y coordinates (each from 0 to 7):

```{code-cell} python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

x = np.arange(8)
y = np.arange(8)
xx, yy = np.meshgrid(x, y)
np.column_stack([xx.ravel(), yy.ravel()])[0:6]
```

Now we can use these values to compute the values of `z` that correspond to the values of `x` and `y`.

```{code-cell} python
z = 2 * xx + 3 * yy
```

Here I do the same thing, but using a *function* of my own making (called `detproc`); just to get used to the idea of writing and using your own functions.
```{code-cell} python
def detproc(x, y):
    z = 2 * x + 3 * y
    return z

z = detproc(xx, yy)
```

Instead of showing dots, I use the 'text' function to add the labels (as in the book).

```{code-cell} python
fig, ax = plt.subplots(figsize=(5, 5))
for i, j, k in zip(xx.ravel(), yy.ravel(), z.ravel()):
    ax.text(i, j, k, ha="center", va="center")
ax.contour(x, y, z, linestyles="dashed", colors="gray")
ax.set(xlim=(-0.5, 7.5), ylim=(-0.5, 7.5), xlabel="x", ylabel="y");
```

Now, let's do the same thing as above, but now by using a spatial data approach. Instead of a matrix, we use SpatRasters. First we create an empty raster with eight rows and columns, and with the x and y coordinates of the cell centers going from 0 to 7. To get that, the edges of the raster need to be half a cell further out. The `init` method sets the values of the cells to either the x or the y coordinate (or something else).

```{code-cell} python
import spat

r = spat.rast(xmin=-0.5, xmax=7.5, ymin=-0.5, ymax=7.5, ncols=8, nrows=8, crs="local")
X = r.init("x")
Y = r.init("y")

fig, axes = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
X.plot(type="continuous", main="x", ax=axes[0])
Y.plot(type="continuous", main="y", ax=axes[1]);
```

We can use algebraic expressions with SpatRasters.
```{code-cell} python
Z = 2 * X + 3 * Y
```

Do you think it is *possible* to do `Z = detproc(X, Y)`? (try it).

Plot the result.

```{code-cell} python
def plotfield(Z, ax=None):
    ax = Z.plot(type="continuous", main=" ", ax=ax)
    Z.as_points().text([f"{v:.0f}" for v in Z.values().ravel()], ax=ax, cex=0.75)
    Z.contour(ax=ax, colors="red")
    return ax

plotfield(Z);
```

The above does not seem very interesting. But, if the process is complex, a map of the outcome of a deterministic process can actually be very interesting. For example, in ecology and associated sciences there are many "mechanistic" (= process) models that dynamically (= over time) simulate ecosystem processes such as vegetation dynamics and soil greenhouse gas emissions that depend on the interaction of the weather, soil type, genotypes, and management; making it hard to predict the model outcome over space. In this context, stochasticity still exists through the input variables such as rainfall. Many other models exist that have both deterministic and stochastic components (for example, global climate models).

Below I follow the book by adding a stochastic element to the deterministic process by adding variable `r` to the equation: `z = 2x + 3y + r`; where r is a random value that can be -1 or +1. Many examples in software manuals use randomly generated values to illustrate how a particular function works. But much real data analysis also depends on randomly selected variables, for example, to create a "null model" (such as CSR) to compare with an observed data set.

There are different ways to get random numbers, and you should pay attention to that. In *numpy*, you first create a random number generator. Its `choice` method returns randomly selected values from a set that you provide (by default this is done with replacement). We need a random value for each cell of SpatRaster `r`, and assign these to a new SpatRaster with the same properties (spatial extent and resolution). When you work with random values, the results will be different each time you run some code (that is the point); but sometimes it is desirable to recreate exactly the same random sequence. You can do that by providing a "seed" when you create the random number generator.

```{code-cell} python
rng = np.random.default_rng(987)
s = rng.choice([-1, 1], r.ncell)
s[0:8]
```

```{code-cell} python
R = r.set_values(s)
R.plot();
```

Now we can solve the formula and look at the result.
```{code-cell} python
Z = 2 * X + 3 * Y + R
plotfield(Z);
```

The figure above is a pattern from a (partly) random process. The process can generate other patterns, as is shown below. Because we want to repeat the same thing (process, code) a number of times, it is convenient to define a (pattern generating) function.

```{code-cell} python
def f():
    s = rng.choice([-1, 1], r.ncell)
    S = r.set_values(s)
    return 2 * X + 3 * Y + S
```

We can call function `f` as many times as we like, below I use it four times. Note that the function has no arguments, but we still need to use the parentheses `f()` to distinguish it from `f`, which is the function itself.

```{code-cell} python
fig, axes = plt.subplots(2, 2, figsize=(9, 8), layout="constrained")
for ax in axes.flat:
    pattern = f()
    plotfield(pattern, ax)
```

As you can see, there is variation between the four plots, but not much. The deterministic process has an overriding influence as the random component only adds or subtracts a value of 1.

So far we have created regular, gridded, patterns. Locations of "events" normally do not follow such a pattern (but they may be summarized that way). Here is how you can create simple dot maps of random events (following box "All the way: a chance map"; OSU page 98). I first create a function for a complete spatial random (CSR) process. Note the use of the `uniform` method (there is also `normal`, `poisson`, ...) to create the x and y coordinates.

```{code-cell} python
def csr(n, r=99):
    x = rng.uniform(0, r, n)
    y = rng.uniform(0, r, n)
    return x, y
```

Let's run the function four times to create four realizations.

```{code-cell} python
fig, axes = plt.subplots(2, 2, figsize=(7, 7), layout="constrained")
for ax in axes.flat:
    x, y = csr(50)
    ax.plot(x, y, "o", mfc="none", color="black")
```

## Predicting patterns

I first show how you can recreate Table 4.1 with *Python*. Note the use of function `comb` to get the "binomial coefficients" from this formula.

$$\frac{n!}{k!(n-k)!} = \binom{n}{k}$$

Everything else is just basic math.
```{code-cell} python
from scipy.special import comb

events = np.arange(11)
combinations = comb(10, events)
prob1 = (1 / 8)**events
prob2 = (7 / 8)**(10 - events)
Pk = combinations * prob1 * prob2
d = pd.DataFrame({"events": events, "combinations": combinations, "prob1": prob1, "prob2": prob2, "Pk": Pk})
d.round(8)
```

```{code-cell} python
d["Pk"].sum()
```

Table 4.1 explains how values for the binomial distribution can be computed. As this is a "well-known" distribution (after all, it is the distribution you get when tossing a fair coin) there is a function to compute this directly. It is in the *scipy* package.

```{code-cell} python
from scipy.stats import binom

b = binom.pmf(range(11), 10, 1 / 8)
b.round(8)
```

Similar functions exist for other commonly used distributions such as the uniform, normal, and Poisson distribution.

Now generate some quadrat counts and then compare the generated (observed) frequencies with the theoretical expectation. First the random points.

```{code-cell} python
rng = np.random.default_rng(1234)
x = rng.uniform(0, 99, 50)
y = rng.uniform(0, 99, 50)
```

And the quadrats.

```{code-cell} python
r = spat.rast(xmin=0, xmax=99, ymin=0, ymax=99, ncols=10, nrows=10, crs="local")
quads = r.as_polygons(aggregate=False, values=False, na_rm=False)
```

And a plot to inspect them.

```{code-cell} python
ax = quads.plot(col="none", border="gray", figsize=(6, 6))
ax.plot(x, y, "o", color="red");
```

A standard question to ask is whether it is likely that this pattern was generated by a random process. We can do this by comparing the observed frequencies with the theoretically expected frequencies. Note that in a coin toss the probability of success is 1/2; here the probability of success (the random chance that a point lands in a particular quadrat) is 1/(number of quadrats).

First count the number of points by quadrat (grid cell).

```{code-cell} python
vxy = spat.vect(np.column_stack([x, y]))
p = vxy.rasterize(r, fun="count", background=0)

ax = p.plot(main="count")
quads.polys(ax=ax, border="gray")
ax.plot(x, y, "o", color="red", ms=3);
```

Get the frequency of the counts and make a barplot.

```{code-cell} python
f = p.freq()
f
```

```{code-cell} python
plt.bar(f["value"], f["count"], color="lightgray", edgecolor="black")
plt.xlabel("Number of points in a quadrat")
plt.ylabel("Number of quadrats");
```

To compare these observed values to the expected frequencies from the binomial distribution we can use `binom.pmf(n, size, prob)`. In the book, this is `P(k, n, x)`.

```{code-cell} python
n = np.arange(9)
prob = 1 / r.ncell
size = 50
expected = binom.pmf(n, size, prob)
expected.round(5)
```

```{code-cell} python
plt.plot(n, expected, "x", color="blue", ms=10)
plt.xlabel("n")
plt.ylabel("expected");
```

These numbers indicate that you would expect that most quadrats would have a point count of zero, a few would have 1 point, and very few more than that. Six or more points in a single cell is highly unlikely to happen if the data generating process is spatially random.

```{code-cell} python
d = pd.DataFrame({"Observed": f["count"] / 100, "Expected": expected[f["value"].astype(int)]})
d.index = f["value"].astype(int)
d.plot.bar(color=["red", "blue"], rot=0, xlabel="Number of points in a quadrat");
```

On page 106 it is discussed that the Poisson distribution can be a good approximation of the binomial distribution.
Let's get the expected values for the Poisson distribution. The intensity $\lambda$ (lambda) is the number of points divided by the number of quadrats.

```{code-cell} python
from scipy.stats import poisson

poisexp = poisson.pmf(range(9), 50 / 100)
poisexp.round(5)
```

```{code-cell} python
plt.plot(expected, poisexp, "o", mfc="none", color="black", ms=10)
plt.axline((0, 0), slope=1, color="black")
plt.xlabel("expected")
plt.ylabel("poisexp");
```

Pretty much the same, indeed.

## Random Lines

See pp 110-111. Here is a function that draws random lines through a rectangle.
It first takes a random point within the rectangle, and a random angle. Then it uses basic trigonometry to find the line segments (where the line intersects with the rectangle). It returns the line length, or the coordinates of the intersection and random point, for plotting.

```{code-cell} python
def randomLineInRectangle(xmn=0, xmx=0.8, ymn=0, ymx=0.6, retXY=False):
    x = rng.uniform(xmn, xmx)
    y = rng.uniform(ymn, ymx)
    angle = rng.uniform(0, 360)
    # note that the tangent would be infinite for an angle of exactly 90 or 270 degrees;
    # that is so unlikely that we ignore it here
    tang = np.tan(np.radians(angle))
    x1 = max(xmn, min(xmx, x - (y - ymn) / tang))
    x2 = max(xmn, min(xmx, x + (ymx - y) / tang))
    y1 = max(ymn, min(ymx, y - (x - x1) * tang))
    y2 = max(ymn, min(ymx, y + (x2 - x) * tang))
    if retXY:
        return np.array([[x1, y1], [x, y], [x2, y2]])
    return np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
```

We can test it:

```{code-cell} python
randomLineInRectangle(), randomLineInRectangle()
```

```{code-cell} python
fig, ax = plt.subplots(figsize=(6, 4.5))
for i in range(4):
    xy = randomLineInRectangle(retXY=True)
    ax.plot(xy[:, 0], xy[:, 1], lw=2)
ax.set(xlim=(0, 0.8), ylim=(0, 0.6));
```

And plot the density function.

```{code-cell} python
r = [randomLineInRectangle() for i in range(10000)]
plt.hist(r, bins=np.arange(0, 1.01, 0.01), density=True, color="lightgray", edgecolor="black")
plt.xlabel("Line length")
plt.ylabel("Density");
```

Note that the density function is similar to Fig 4.6, but not the same (e.g. for values near zero).

## Sitting comfortably?

See the box on page 110-111. There are four seats on the table. Let's number the seats 1, 2, 3, and 4. If two seats are occupied and the absolute difference between the seat numbers is 2, the customers sit straight across from each other. Otherwise, they sit across the corner from each other. What is the expected frequency of customers sitting straight across from each other? Let's simulate.

```{code-cell} python
x = []
for i in range(10000):
    a, b = rng.choice([1, 2, 3, 4], 2, replace=False)
    x.append(abs(a - b))

np.mean(np.array(x) == 2)
```

That is one third, as expected given that this represents two of the six ways you can sit.

## Random areas

Here is how you can create a function to create a "random chessboard" as described on page 114.

```{code-cell} python
r = spat.rast(xmin=0, xmax=1, ymin=0, ymax=1, ncols=8, nrows=8, crs="local")

def chess(ax):
    s = rng.choice([-1, 1], 64)
    r.set_values(s).plot(col=["black", "white"], legend=False, axes=False, main=" ", ax=ax)
    ax.set_frame_on(True)
```

And create four realizations:

```{code-cell} python
fig, axes = plt.subplots(2, 2, figsize=(6, 6), layout="constrained")
for ax in axes.flat:
    chess(ax)
```

This is how you can create a random field (page 114/115).

```{code-cell} python
r = spat.rast(xmin=0, xmax=1, ymin=0, ymax=1, ncols=20, nrows=20, crs="local")
r = r.set_values(rng.normal(0, 2, r.ncell))
ax = r.plot(main=" ")
r.contour(ax=ax);
```

But a more realistic random field will have some spatial autocorrelation. We can create that with the `focal` method.

```{code-cell} python
w = np.full((3, 3), 1 / 9)
ra = r.focal(w=w, fun="sum", na_rm=True)
ra = ra.focal(w=w, fun="sum", na_rm=True)
ra.plot(main=" ");
```

__Questions__

1. *Use the examples provided above to write a script that follows the "thought exercise to fix ideas" on page 98 of OSU. Use a function to generate the random numbers. Use vectorization, that is, avoid using a for-loop or if statements.*

2. *Use the example of the CSR point distribution to write a script that uses a normal distribution, rather than a random uniform distribution (also see box "different distributions"; on page 99 of OSU) and compares the generated pattern to the expected values.*

3. *How could you, conceptually, statistically test whether the real chessboard used in games is generated by an independent random process? What raster processing function might you use? (feel free to attempt to implement this, perhaps in simplified form).*

4. *Can you explain the odd distribution pattern of random line lengths inside a rectangle? It can be helpful to write some code to separate different cases.*
