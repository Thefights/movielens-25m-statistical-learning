# MovieLens Recommender Project

## Project Title

Improving Movie Recommendation Relevance Without Amplifying Popularity Bias

## Course

42.510 Statistical Learning for Data Science  
Academic Year 2026

## Primary Research Question

Compared with a popularity baseline, how much does a personalised movie recommender improve held-out relevance, and what happens to catalogue coverage and exposure of less-popular films?

## Dataset

- Dataset: MovieLens 25M
- Provider: GroupLens Research, University of Minnesota
- Detailed source documentation: `docs/data_source.md`

## Primary Language

R

## Project Structure

- `data/` — raw and processed data
- `analysis/` — R analysis workflow and reusable functions
- `figures/` — generated analytical figures
- `docs/` — project documentation and analytical decisions
- `report/` — final report files
- `slides/` — presentation files

See `docs/FOLDER_STRUCTURE_GUIDE.md` for full details.

## How to Run

1. Download MovieLens 25M from the official GroupLens source.
2. Place the original dataset files in `data/raw/`.
3. Open the project folder in R or RStudio.
4. Follow the documented analysis workflow in `analysis/`.
5. Save generated processed datasets in `data/processed/`.
6. Save generated analytical figures in `figures/`.

The exact script execution order will be documented once the analysis workflow is finalised.

## Important Rules

- Do not manually modify files in `data/raw/`.
- Use relative paths within the project.
- All transformations must be reproducible through R code.
- Update `AI_USE.md` whenever generative AI is materially used.
