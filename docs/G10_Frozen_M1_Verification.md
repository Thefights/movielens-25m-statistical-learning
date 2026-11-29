# Reproduce the G10 frozen M1 implementation checks

G10 verifies the existing neighbourhood recommender. The frozen settings are user-based binary cosine over fitting histories, weighted mean-centred rating deviations, up to 20 neighbours, shrinkage 0, and at least two common films. Equal similarity scores are ordered by ascending user ID.

Run from the project root in a Python environment with NumPy, SciPy and psutil:

```bash
python -B -m unittest discover -s tests -p test_g10_frozen_m1.py -v
```

The eight cases use synthetic data and cover sparse ID mapping, weights against hand calculations, the minimum overlap, tie-breaking, unsupported scores, and the shared Top-K interface. For strict byte-level reproduction use the source archive and manifest hashes linked in the [G10 evidence](https://app.notion.com/p/427232a28ded81d6b5d0f11747488777). The Git checkout and the frozen archive have the same Python source text after line-ending normalisation.

The original G10 run used Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, and psutil 7.2.2. Full-scale memory, runtime, and data counts in the G10 report refer to archived upstream runs. The synthetic suite requires no MovieLens input or protected evaluation artifacts.
