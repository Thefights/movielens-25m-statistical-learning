# Data Dictionary

## `ratings.csv`

| Variable | Type | Description | Role in Project |
|---|---|---|---|
| `userId` | Integer identifier | Anonymous identifier for a MovieLens user. The value is an ID, not a numeric measurement. | Identifies users and supports user-level interaction histories and temporal splitting. |
| `movieId` | Integer identifier | Identifier for a movie in MovieLens. The value is an ID, not a numeric measurement. | Links ratings to movies and defines user–movie interactions. |
| `rating` | Numeric | Explicit movie rating on a 0.5–5.0 scale in 0.5-star increments. | Used to represent observed user preference and to define held-out relevance. |
| `timestamp` | Integer / Unix timestamp | Time when the rating was recorded, expressed as seconds since 1 January 1970 UTC. | Used to order user interactions and support temporal train/validation/test splitting. |

### Notes

- `userId` and `movieId` are identifiers, not numeric measurements.
- Missing user–movie combinations do not represent zero ratings or dislikes; they represent unobserved interactions.
- `timestamp` records when the rating was recorded and should not be interpreted as the exact time the movie was watched.

---

## `movies.csv`

| Variable | Type | Description | Role in Project |
|---|---|---|---|
| `movieId` | Integer identifier | Identifier for a movie in MovieLens. This ID is consistent with the `movieId` used in `ratings.csv`. | Used to link movie metadata to rating interactions and recommendation outputs. |
| `title` | String | Movie title, usually including the release year in parentheses. MovieLens documentation notes that titles may contain errors or inconsistencies. | Used mainly for interpretation, tables, figures, and checking recommendation outputs. It is not assumed to be a core model input. |
| `genres` | String / categorical list | Pipe-separated genre labels associated with each movie. A movie may belong to multiple genres. | Used for descriptive or exploratory analysis if needed. It is not assumed to be a core model input unless later justified. |

### Notes

- `movieId` provides the link between `movies.csv` and `ratings.csv`.
- `title` and `genres` are primarily metadata for interpretation and descriptive analysis.
- `genres` is not treated as a required predictor in the core recommender comparison unless later justified.

---

## Derived Variables

| Variable | Type | Definition | Role in Project |
|---|---|---|---|
| `rating_datetime` | Datetime | Human-readable UTC datetime converted directly from `timestamp`. | Used for temporal exploration, validation checks, and interpreting the timing of user interactions. |
| `is_relevant` | Binary indicator | Indicates whether a held-out rating is considered relevant for ranking evaluation. Defined as `1` when `rating >= 4.0` and `0` otherwise. | Used to calculate ranking metrics such as Precision@K and Recall@K. |
| `movie_popularity` | Integer count | Number of rating interactions associated with a movie in the training data only. | Used to construct the popularity baseline and to analyse recommendation concentration and exposure to less-popular movies. |
| `popularity_rank` | Integer rank | Rank of each movie based on `movie_popularity`, ordered from most popular to least popular using training data only. | Used to support the popularity baseline and analyse how recommendations are distributed across the popularity spectrum. |
| `head_tail_group` | Categorical | Classifies each eligible movie as `Short Head` or `Long Tail` based on training-data popularity. Movies are sorted from most popular to least popular, and the smallest set of movies whose combined training interactions reaches approximately 80% of all training interactions is classified as `Short Head`. All remaining eligible movies are classified as `Long Tail`. | Used to measure exposure of less-popular movies and analyse popularity bias in recommendation outputs. |
| `split` | Categorical | Indicates whether an interaction belongs to the `train`, `validation`, or `test` partition. The partition is assigned using a time-ordered split within each eligible user so that earlier interactions are used for training and later interactions are reserved for validation and final testing. | Used to separate model fitting, model selection, and final out-of-sample evaluation while preventing future interactions from entering earlier user histories. |

---

## Derived Variable Rules

- `rating_datetime` is a direct transformation of `timestamp` and can be created before the train/validation/test split.
- `is_relevant` uses the agreed threshold of `rating >= 4.0`.
- `movie_popularity`, `popularity_rank`, and `head_tail_group` must be derived using training data only.
- The exact proportions and detailed rule used to create `train`, `validation`, and `test` will be finalised during the validation-design stage.
- Any additional derived variables introduced later must be documented in this file when they are added to the analysis pipeline.
