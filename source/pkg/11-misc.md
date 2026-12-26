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

# Miscellaneous

## Session options

There are a number of session options that influence reading and writing files. These can be set with
`spat.options`. But you probably should not change the default values unless you have a pressing need to do so. You
can, for example, set the directory where temporary files are written, and set your preferred default file format and
data type. Some of these settings can be overwritten by arguments to methods where they apply (with arguments like
`filename`, `overwrite`, and `wopt`), except for operators like `+`, and methods like `sqrt`. These may write a file
when the result is too large to hold in memory and then these options can only be set through the session options. The
options `memfrac` (the fraction of the available RAM that may be used) and `memmax` (the maximum amount of RAM, in GB)
affect the size of the chunks of values that are read/written in chunk-by-chunk processing of very large files.

```{code-cell} python
import spat

spat.options()
```

```{code-cell} python
spat.options(memfrac=0.3, progress=0)
spat.options()["memfrac"]
```

## Library versions

You can check which versions of the GDAL, PROJ, and GEOS libraries are used.

```{code-cell} python
spat.lib_version()
```
