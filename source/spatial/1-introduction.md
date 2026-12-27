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

# Introduction

This is an introduction to spatial data manipulation with *Python* and the
[spat](https://github.com/rspatial/spat) package. *spat* is the *Python* version
of the *R* [terra](https://github.com/rspatial/terra) package. It uses the same
C++ code and the same class names (`SpatRaster`, `SpatVector`), such that most of
what is shown in the [*R* version of these tutorials](https://rspatial.org/) can
be done in very much the same way. In this
context "spatial data" refers to data about geographical locations, that is,
places on earth. To be more precise we should speak about "geospatial" data, but
we use the shorthand "spatial".

You can install the latest released version of *spat* with

```bash
pip install spat
```

The development version is available from
[github](https://github.com/rspatial/spat), where you can also find
[installation instructions](https://github.com/rspatial/spat#readme). That is
also a good place to report what you believe to be bugs (errors in the software)
or to request new features. If you know *terra*, have a look at
[From R terra to spat](https://github.com/rspatial/spat/blob/main/docs/r-to-python.md); it
describes what is different, and what the *terra* functions are called in
*spat*. You can ask questions on how to use *spat* on
[stackoverflow](https://stackoverflow.com/search?tab=newest&q=spat).

This is the introductory part of a set of resources for learning about spatial
analysis and modeling with *Python*. Here we cover the basics of data
manipulation. Throughout the tutorials we use *spat* together with
[NumPy](https://numpy.org/), [pandas](https://pandas.pydata.org/), and
[Matplotlib](https://matplotlib.org/).

You need to know some of the basics of the *Python* language before you can
work with spatial data in *Python*. If you have not used *Python* before, the
[official tutorial](https://docs.python.org/3/tutorial/) is a good place to
start, and the
[Scientific Python lectures](https://lectures.scientific-python.org/) cover
NumPy and Matplotlib in depth.
