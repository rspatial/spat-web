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

# Quality control

Not all pixels in a MODIS image are suitable for analysis of land areas. For example, pixel quality can be negatively affected by clouds or other atmospheric conditions. For that reason, each image needs to be pre-processed to remove the values that cannot be used.

Each MODIS file contains quality assurance (QA) information that can be used to identify the pixels to remove. The QA information is stored in a somewhat complicated bit-encoding format. This allows for very efficient storage, but it makes it much harder to use.

A single bit can represent two values --- 0 (no) or 1 (yes); a combination of two bits can represent 2^2^ = 4 values (00, 01, 10, and 11), and with three bits you can store 2^3^ = 8 values. [This video by USGS](https://www.usgs.gov/media/videos/getting-started-modis-v6-surface-reflectance-data-part-3) explains the QA encoding.

The table below shows the State QA description (16-bit) for 500 m, 1 km and lower resolution MODIS surface reflectance products. For product specific QA attributes, see the [MODIS Surface Reflectance User’s Guide](https://lpdaac.usgs.gov/documents/306/MOD09_User_Guide_V6.pdf).

| bit | variable | value | description |
|---|---|---|---|
| 0-1 | cloud state | 00 | clear |
|  |  | 01 | cloudy |
|  |  | 10 | mixed |
|  |  | 11 | not set, assumed clear |
| 2 | cloud shadow | 1 | yes |
|  |  | 0 | no |
| 3-5 | land/water flag | 000 | shallow ocean |
|  |  | 001 | land |
|  |  | 010 | ocean coastlines and lake shorelines |
|  |  | 011 | shallow inland water |
|  |  | 100 | ephemeral water |
|  |  | 101 | deep inland water |
|  |  | 110 | continental/moderate ocean |
|  |  | 111 | deep ocean |
| 6-7 | aerosol quantity | 00 | climatology |
|  |  | 01 | low |
|  |  | 10 | average |
|  |  | 11 | high |
| 8-9 | cirrus detected | 00 | none |
|  |  | 01 | small |
|  |  | 10 | average |
|  |  | 11 | high |
| 10 | cloud flag | 1 | cloud |
|  |  | 0 | no cloud |
| 11 | fire flag | 1 | fire |
|  |  | 0 | no fire |
| 12 | snow/ice flag | 1 | yes |
|  |  | 0 | no |
| 13 | is adjacent to cloud | 1 | yes |
|  |  | 0 | no |
| 14 | Salt pan | 1 | yes |
|  |  | 0 | no |
| 15 | Snow mask | 1 | yes |
|  |  | 0 | no |

Note that here the first bit is referred to as "1", whereas in the MODIS documentation it is referred to as "0". In the code below we start counting at zero, as is common in *Python*. The first bit is the least significant (right-most) bit.

To interpret the pixel level QA values, we need to convert them from decimal to binary format. That is easy to do with *numpy*. We first specify (`qa_bits`) the first bit and the number of bits of the quality assessment (QA) variables considered, and the values to be rejected. Following the table above, we use these to exclude pixels affected by cloud and cloud shadow, or that are adjacent to a cloud.

```{code-cell} python
import numpy as np
import spat

# first bit, number of bits, values to reject
qa_bits = [
    (0, 2, [0b01, 0b10]),   # cloudy, or mixed
    (2, 1, [1]),            # cloud shadow
    (10, 1, [1]),           # cloud flag
    (13, 1, [1]),           # adjacent to cloud
]
```

Pixels with bits 0 and 1 with values "01" or "10" will be rejected. All other combinations ("00" and "11" in this case) are not rejected.

We use the MODIS file that we downloaded in a previous step.

```{code-cell} python
DATA = "../../data/"
mf = DATA + "modis/MOD09A1.A2009361.h21v08.061.2021149144347.hdf"
r = spat.rast(mf)
```

Generate the quality mask. We will use layer `sur_refl_state_500m` that has the quality data. We use the name of the layer, not its number, because the order of the layers can vary.

```{code-cell} python
qc = r["sur_refl_state_500m"]
qc.plot(main="Quality");
```

Here is a function to create a mask from the quality band and the parameters defined above.

```{code-cell} python
def modis_mask(qc, qa_bits):
    q = qc.values().ravel()
    ok = ~np.isnan(q)
    v = q[ok].astype("int64")
    reject = np.zeros(len(v), dtype=bool)
    for first, n, values in qa_bits:
        # shift the bits to the right, and keep the last n bits
        b = (v >> first) & (2**n - 1)
        reject |= np.isin(b, values)

    out = np.full(len(q), np.nan)
    out[ok] = np.where(reject, np.nan, 1)
    return qc.set_values(out)

quality_mask = modis_mask(qc, qa_bits)
quality_mask.plot(main="Quality mask");
```

The plot shows the pixels we want to retain. Now that we have the quality mask, we can apply it to all the bands. It is always useful to visually check the result of the masking because pixels may be wrongly flagged as "poor" quality. Residual noise can be filtered in subsequent gap-filling and smoothing operations.

```{code-cell} python
rmask = r.mask(quality_mask)
```

And we can plot the results, here as a "false color composite" (NIR:Red:Green)

```{code-cell} python
rmask[["sur_refl_b02", "sur_refl_b01", "sur_refl_b04"]].plot_rgb(stretch="lin");
```

Finally we save the result after cloud masking.

```{code-cell} python
rmask.write(DATA + "modis/modis_qualmasked.tif", overwrite=True)
```
