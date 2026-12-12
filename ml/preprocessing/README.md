# prep-v2

Linearly interpolate each channel to 128 evenly spaced points spanning the observed
timestamps, or use uniform intervals only for a documented sample rate. Preserve
elapsed duration and frame count. Reject non-finite values and gaps over 250 ms.
Fit channel scaling on inner-training sequences only. No DTW or assumed camera axes.
