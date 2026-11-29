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

Python. The course handbook permits any software and requires a reproducible analysis workflow. The team approved Python on 21 November 2026.

## Project Structure

- `data/` — raw and processed data
- `analysis/` — Python analysis workflow and reusable functions
- `figures/` — generated analytical figures
- `docs/` — project documentation and analytical decisions
- `report/` — final report files
- `slides/` — presentation files

See `docs/FOLDER_STRUCTURE_GUIDE.md` for full details.

## How to Run

1. Download MovieLens 25M from the official GroupLens source.
2. Place the original dataset files in `data/raw/`.
3. Open the project folder in a Python-capable editor and select the project virtual environment. Install the project dependencies from `requirements.txt` when setting up a new environment.
4. Follow the documented analysis workflow in `analysis/`.
5. Save generated processed datasets in `data/processed/`.
6. Save generated analytical figures in `figures/`.

The exact script execution order will be documented once the analysis workflow is finalised.

## G02 and G08 handover

- [Replay the data audit and popularity-baseline verification](docs/G02_G08_Reproduction.md)

## G05 handover

- [Final evaluation protocol and technical appendix](docs/G05_Evaluation_Technical_Appendix.html)
- [Frozen model configuration](docs/G05_Frozen_Model_Configuration.json)
- [Aggregate validation and held-out results](docs/G05_Aggregate_Evaluation_Results.json)

## G06 handover

- [Shared recommendation and evaluation protocol](docs/G06_Shared_Recommendation_Evaluation_Protocol.md)

## Important Rules

- Do not manually modify files in `data/raw/`.
- Use relative paths within the project.
- All transformations must be reproducible from the documented Python workflow.
- Update `AI_USE.md` whenever generative AI is materially used.
