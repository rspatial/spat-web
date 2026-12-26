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

# Parallelization

## Introduction

Many computations on `SpatRaster` (and to a lesser extent `SpatVector`) objects are slow
because of the large (file) size of the raster. The computations are also embarrassingly
parallel: the same operation is applied to many cells, many features, or many tiles, and the
work for each piece is independent. There are several ways to take advantage of multiple cores
and/or multiple machines in a cluster when working with `spat`, and the right one depends on (a)
the nature of the operation, (b) whether you are on a single computer or on a cluster, and (c)
whether the data are in memory, in a single file, or scattered across many files.

In some cases parallelization is essential and easy -- for example when processing many files on
a cluster, or for tasks that are repeated often enough that the setup cost is amortized. In other
cases the gain is marginal and not worth the effort, because setting up a parallel workflow can
take a while (sometimes making it slower than a sequential process!), introduce subtle errors, and
complicate debugging. It pays to first time a single-threaded run, estimate the best-case
speed-up, and only then decide whether to parallelize. Sometimes it makes more sense to let the
computer run and have some fun while it is working for you.

This chapter discusses the available approaches and their trade-offs for parallelization support
in `spat`.

## Processes and threads

In *Python*, computations in parallel are normally done with multiple processes, for example with
`ProcessPoolExecutor` from the *concurrent.futures* module. Each process ("worker") has its own
memory. The objects that a worker needs must be sent to it, and the results must be sent back. That
is done with `pickle`, and it can be the slowest part of a parallel computation.

The code examples below are scripts. On Windows and macOS each worker starts a new *Python*
process that imports the script. For that reason, functions that are used by the workers must be
defined at the top level of the script (or in a module that is imported), and the code that
starts the workers must be inside `if __name__ == "__main__":`. You cannot use functions that are
defined in a Jupyter notebook.

## Strategy 1 -- send objects to the workers

You can send `spat` objects to workers, because they can be pickled. This example does the same
thing four times (not something you would want to do in practice!), in parallel.

```python
from concurrent.futures import ProcessPoolExecutor
import spat

def fsum(r):
    return r.global_("sum", na_rm=True)["sum"][0]

if __name__ == "__main__":
    r = spat.rast("elev.tif")
    with ProcessPoolExecutor(4) as pool:
        results = list(pool.map(fsum, [r] * 4))
    print(results)
```

If the values of a `SpatRaster` are in memory, all the values are sent to the worker. If the values
are in a file, only the filename (and other metadata) is sent. That is efficient, but it assumes that
the workers can read from the same (shared) file system as the parent process.

The same applies to the results: if the function that is run by a worker returns a `SpatRaster` with
the values in memory, then these values are sent back to the parent process. If they are in a
temporary file, that will not work, because the temporary files of a worker are removed when the
worker stops. In that case you should write the result to a file (see below).

## Strategy 2 -- pass filenames, open them on the worker

When the data live in a file (GeoTIFF, NetCDF, ...) you can also send the filename. Each worker creates
its own `SpatRaster` from the file(s) it gets. Only the grid cells that are actually needed by a worker
are read from disk.

```python
def fmean(filename):
    r = spat.rast(filename)
    return r.global_("mean", na_rm=True)["mean"][0]

if __name__ == "__main__":
    files = ["elev.tif"] * 4
    with ProcessPoolExecutor(4) as pool:
        results = list(pool.map(fmean, files))
```

This pattern is a good choice when

- the dataset is too large to comfortably fit in worker memory,
- you have many files (one per worker, or one per task), or
- you are on an HPC cluster where all nodes can see the same shared file system.

## Strategy 3 -- partition by tiles

`spat` facilitates this approach with the `tile_apply` method.

In its simplest form:

```{code-cell} python
import spat

DATA = "../../data/"
r = spat.rast(DATA + "elev.tif")
out = r.tile_apply(lambda x: x * 2)
out
```

```{code-cell} python
(r * 2).minmax()
```

This splits `r` into a small number of tiles, applies the function to each (with a "window" set
under the hood, so no values are copied), writes every per-tile result to a temporary GeoTIFF, and
returns a `SpatRaster` backed by a VRT that stitches those files together. No cell values cross the
worker boundary; the parent process only sees filenames.

### Picking tiles automatically

The default tile size is chosen to align with the source's GDAL block size when one is reported, to
fit `cores` workers concurrently in the available memory, and to leave a few tiles per worker for load
balancing.

```python
def fsqrt(x):
    return x.sqrt() * 10

out = r.tile_apply(fsqrt, cores=8)
```

You can override the default by passing `tiles=` (a list of `SpatExtent` objects, a four-column matrix of
extents, a template `SpatRaster` or `SpatVector`, or one or two integers giving the number of rows and
columns *per tile*); see `get_tile_extents`.

### Edge effects: `buffer=` for `focal`-style operations

For neighborhood operations like `focal`, processing each tile in isolation produces erroneous results at
tile boundaries (cells near the seam see fewer neighbors than they should). Use argument `buffer` to read
the additional number of rows/columns that are needed around each tile. The function is then run on the
enlarged region, and the results are cropped back to the original tile before writing.

```python
def fmean11(x):
    return x.focal(w=11, fun="mean")

out = r.tile_apply(fmean11, buffer=5, cores=4)
```

`buffer` is only used if the tiles are created automatically. If you supply `tiles` yourself, build the
overlap into the tiles with `get_tile_extents(..., buffer=)` and use argument `overlap_fun` (e.g.
`"mean"`) to blend the overlap.

### Memory safety

Workers (and the sequential code when `cores=1`) write each tile result straight to disk, so the peak
memory use in any one process is just one tile's worth of values -- independent of how big the raster is.

### Writing the final result

Use argument `filename` to write the assembled raster to disk in one step:

```python
def fslope(x):
    return x.terrain("slope")

spat.rast("/data/big.tif").tile_apply(fslope, cores=8, buffer=1, filename="/data/slope.tif")
```

When `filename` is empty, the per-tile files are kept for the rest of the session because they back the
returned VRT.

### Doing it by hand

`tile_apply` is just a convenience over the manual pattern below that uses the `window` property to set
*read windows*: subsequent operations on `x` behave as if `x` had only that extent, but no data are copied
or moved. This is the natural way to split a large raster into tiles that are processed independently and
then assembled back together. Build it yourself when you need bespoke control (e.g. a different back-end or
per-tile bookkeeping):

```python
def ftile(i, e, filename):
    x = spat.rast(filename)
    x.window = spat.ext(*e)
    fout = f"tile_{i}.tif"
    x.focal(w=11, fun="mean", filename=fout, overwrite=True)
    return fout

if __name__ == "__main__":
    fname = "elev.tif"
    tiles = spat.rast(fname).get_tile_extents(50, buffer=5)
    n = len(tiles)
    with ProcessPoolExecutor(4) as pool:
        files = list(pool.map(ftile, range(n), tiles.tolist(), [fname] * n))

    # blend the overlap
    x = [spat.rast(f) for f in files]
    result = x[0].mosaic(*x[1:], fun="mean")
```

Do not use temporary files for the output of the workers, because these are removed when the workers stop.

## Strategy 4 -- exchange raw values

For some workflows it is simplest to step out of the `spat` type system entirely: extract the cell values as
a *numpy* array, send those numbers to the workers, do the computation, send the numbers back, and put them
back in a `SpatRaster` on the parent.

For rasters that fit comfortably in memory you can extract everything at once with `values` (which returns a
matrix with one column per layer) or `as_array` (which returns a 3-D array: layers, rows, columns), split the
data along whichever dimension makes sense, process the pieces in parallel, and assign the result back with
`set_values`.

```python
import numpy as np

if __name__ == "__main__":
    r = spat.rast("elev.tif")
    chunks = np.array_split(r.values(), 4)
    with ProcessPoolExecutor(4) as pool:
        parts = list(pool.map(np.sqrt, chunks))
    out = r.set_values(np.concatenate(parts))
```

For rasters that do *not* fit in memory the same idea applies, but you process one block at a time, with
`write_start`, `read_values`, `write_values`, and `write_stop`. The workers never see a `SpatRaster`, only
numbers.

```python
if __name__ == "__main__":
    r = spat.rast("/data/big.tif")
    out = spat.rast(r)
    b = out.write_start("/data/big_out.tif", overwrite=True)

    # read a block, split it over the workers, and write the result
    with ProcessPoolExecutor(4) as pool:
        for row, nrows in zip(b["row"], b["nrows"]):
            v = r.read_values(row, nrows)
            parts = list(pool.map(np.sqrt, np.array_split(v, 4)))
            out.write_values(np.concatenate(parts), row, nrows)
    out.write_stop()
```

This approach is attractive when:

- the per-cell computation is slow, but can be expressed with *numpy*,
- you want to use another parallel back-end (such as *dask* or *joblib*),
- the workers should not need `spat` installed at all.

(It makes no sense for a function as fast as `sqrt`, that we use here to keep the example simple.)

## Function-level parallelism: the `cores` argument

The `predict` and `interpolate` methods have a `cores` argument. With `cores=4` the prediction is made with four
processes. The model must be picklable, and that is the case for models from most packages. You can also use a
`ProcessPoolExecutor` that you created yourself. That avoids the cost of starting new processes for each call.

```python
if __name__ == "__main__":
    p = r.predict(model, cores=4)

    with ProcessPoolExecutor(4) as pool:
        p1 = r1.predict(model, cores=pool)
        p2 = r2.predict(model, cores=pool)
```

For other methods, such as `app` and `lapp`, use `tile_apply` to run them in parallel.

Note that many models can use multiple cores themselves (see, for example, argument `n_jobs` in
*scikit-learn*). In that case you should not also use `cores`.

## Within-process parallelism: TBB

A growing number of the C++ code paths are parallelized internally with
[Intel Threading Building Blocks](https://github.com/uxlfoundation/oneTBB). This is used if TBB was available
when the package was built, and if the option `parallel` is `True` (that is the default).

```{code-cell} python
opt = spat.options()
opt["parallel"], opt["threads"]
```

You can change that for a single computation, or for the session.

```python
# per call
r.focal(w=21, fun="mean", wopt={"parallel": False})

# session-wide default
spat.options(parallel=False)
```

The `threads` option caps the number of threads that are used. The default is 16 (or the number of logical CPU
cores if there are fewer). You can set it to a lower number, for example to leave room for other processes.
`threads=0` means "no cap, use all CPUs".

```python
spat.options(threads=4)
```

Methods that currently benefit from TBB include parts of raster algebra, distance calculations with a
`SpatVector`, and `focal` with internal functions such as `"mean"` and `"sum"`. TBB has no per-call setup cost and
shares the process memory, so it is the most efficient way to use multiple cores **on a single machine** for one
operation. It can be combined with Strategy 2 or 3 to use multi-core processing across machines.

## Single computer vs. HPC cluster

The right choice depends on where the cores are.

### One computer, multiple cores

In rough order of preference:

1. TBB -- zero setup cost, no serialization, lowest overhead. It is used by default whenever the operation
   supports it.
2. The `cores` argument in `predict` and `interpolate`.
3. `tile_apply` -- when one operation on one large raster can be split spatially. Particularly effective for
   methods with user-defined *Python* functions.
4. `ProcessPoolExecutor` -- for custom workflows that loop over rasters, layers, models, or tiles.
5. Raw values via `values` or `read_values` -- when you would rather not move `spat` objects across process
   boundaries at all.

### HPC cluster of nodes (each with multiple cores)

On an HPC system you typically combine **two levels** of parallelism:

- **Across nodes**: one *Python* process per node (or per task), launched via the scheduler (SLURM, PBS, ...), or
  with packages such as *dask* and *mpi4py*, or simply by partitioning input filenames or tiles across array jobs.
- **Within node**: TBB, `cores=`, and/or `tile_apply`.

The most reliable inter-node "serialization" of raster data is **the filename on a shared file system**. Build the
`SpatRaster` on each node from the path; never ship raster values across the network if the file is reachable.

```python
# slurm_array.py, dispatched as one task per tile
import sys
import spat

i = int(sys.argv[1])
r = spat.rast("/shared/dem.tif")
tiles = r.get_tile_extents(5000, buffer=5)
r.window = spat.ext(*tiles[i])
r.focal(w=11, fun="mean", filename=f"/shared/out/tile_{i:03d}.tif")
```

Then mosaic the tiles in a final, single-process step.
