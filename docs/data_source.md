# Data Source

## Dataset Name

MovieLens 25M

## Provider

GroupLens Research, University of Minnesota

## Source URL

https://grouplens.org/datasets/movielens/25m/

## Access Date

6 October 2026

## Dataset Version

MovieLens 25M

## Available Files

- `ratings.csv`
- `movies.csv`
- `tags.csv`
- `links.csv`
- `genome-scores.csv`
- `genome-tags.csv`

## Core Files Used

- `ratings.csv` — primary interaction data used for user–movie histories, temporal splitting, model training, and held-out evaluation.
- `movies.csv` — movie metadata used to identify catalogue items, interpret recommendations, and support catalogue-level analysis. Movie genres are not assumed to be core model inputs unless later justified.

## Optional Files

- `tags.csv` — optional exploratory metadata. It may be used later for supplementary analysis or content features if justified, but it is not required for the core recommender comparison.
- `links.csv` — optional linking metadata that maps MovieLens movies to external identifiers such as IMDb/TMDb. It is not required for the core analysis and would only be used if an external-data extension is later justified.
- `genome-scores.csv` and `genome-tags.csv` — optional content metadata from the MovieLens Tag Genome. These files are not used in the core analysis because their catalogue coverage is partial and they are not required for the baseline, neighbourhood collaborative filtering, or SVD/matrix-factorisation comparison. They may be considered only as a later extension if clearly justified.

## Time Coverage

The MovieLens 25M dataset contains rating and tagging activity created between 9 January 1995 and 21 November 2019. The dataset was generated on 21 November 2019.

## Intended Use

To compare a popularity-based recommender baseline with personalised recommender approaches using temporally held-out evaluation, focusing on both ranking relevance and the effects on catalogue coverage and exposure of less-popular movies.

## Licence / Usage Terms

MovieLens 25M is provided by GroupLens Research for research use subject to its published usage conditions. The dataset should be acknowledged in research outputs, must not be redistributed without separate permission, and must not be used for commercial or revenue-bearing purposes without permission. Use of the dataset must not imply endorsement by GroupLens Research or the University of Minnesota. The dataset is provided without warranty.

## Redistribution Notes

The original MovieLens 25M raw files should not be redistributed as part of the project package unless permission allows it. For reproducibility, the project should instead document the official download source and provide clear instructions for obtaining the dataset. All derived data and analysis outputs should be reproducible from the original source through the project's R scripts.

## Dataset Citation

Harper, F. M., & Konstan, J. A. (2015). *The MovieLens Datasets: History and Context.* ACM Transactions on Interactive Intelligent Systems, 5(4), Article 19. https://doi.org/10.1145/2827872

## Raw Data Handling Notes

Raw files stored in `data/raw/` must remain unchanged. All cleaning, filtering, recoding, sampling, feature construction, and other transformations must be performed through documented R code.
