# AI Use Log — MovieLens 25M

This log records material AI assistance documented in the project’s execution records, review notes, and team disclosures. Representative requests are paraphrased. Dates are included where supported by the records.

## Data quality audit and preprocessing

**AI tool:** OpenAI Codex  
**Representative request:** Audit the MovieLens 25M data and verify that the preprocessing workflow produces reproducible outputs while preserving the original records.

**AI contribution:** Codex assisted with reviewing and rerunning the data-quality checks and executing the preprocessing workflow. The workflow checked the six input tables, validated the ratings and their references, and generated compressed CSV files and a manifest containing row counts and checksums.

**Verification:** The review accepted on 21 November 2026 records two builds with identical compressed checksums for all six tables. Each output also decompressed byte for byte to its original CSV. The checks reconciled 25,000,095 ratings from 162,541 users, covering 59,047 rated movies in a catalogue of 62,423 movies. They found zero invalid, duplicate, or orphan rating records. An additional regression test confirmed that the verifier detects a change to the gzip timestamp even when the decompressed content is identical.

## Exploratory data analysis

**AI tool:** ChatGPT  
**Representative request:** Develop a Python script that validates the processed data against its manifest and produces five exploratory figures with supporting findings. Include instructions for running the analysis in VS Code.

**AI contribution:** ChatGPT helped write code for input validation, descriptive statistics, visualisations, and report outputs. The analysis covered rating distributions, user activity, movie activity, sparsity, and changes over time. ChatGPT also helped adapt the script to read compressed CSV files, explain the calculations, and prepare the README.

**Verification:** The analysis definitions were reviewed and the reported input counts and source hashes were compared with the preprocessing manifest. ChatGPT ran the initial analysis on the full original CSVs, checked that the aggregated rating counts summed to 25,000,095, and confirmed that the source hashes matched the manifest’s canonical hashes. During submission preparation, Codex also ran the exploratory notebook and confirmed that the dataset contained **287 months with at least one rating out of 299 months in its time span**.

## Evaluation protocol and popularity baseline

**AI tool:** OpenAI Codex  
**Representative request:** Check that the recommenders follow the same evaluation rules and verify the popularity baseline against the approved validation data.

**AI contribution:** Codex helped audit and document the shared rules for candidate selection, ranking, fallback, and metric calculation. It also helped repair the test paths and build a verifier for the popularity baseline using the 2018 validation data.

**Verification:** Both recorded invocations of the shared regression tests passed. The baseline verifier reconciled the top-20 recommendation lists, all five reported metrics, and the denominators for user subgroups. This verification used the approved 2018 validation data.

## Matrix factorisation and model selection

**AI tool:** OpenAI Codex  
**Representative request:** Check that the matrix factorisation code implements the intended objective and updates, then verify that the selected configuration follows from the recorded tuning results.

**AI contribution:** Codex assisted with reviewing the observed-rating objective and regularised updates, creating a synthetic ranking test, and preparing verification evidence. It also helped check the selected configuration against the results from six tuning configurations.

**Verification:** The matrix factorisation verification package passed 16 tests using synthetic ratings, recorded aggregate evidence, and source checksums. The tuning review reproduced the recorded selection from the six configurations and checked 30 published metric values against the saved results.

## Results, report, and figures

**AI tool:** OpenAI Codex  
**Recorded dates:** 23 November and 6 December 2026  
**Representative request:** Prepare the report’s results section, tables, and figures from the verified evaluation outputs, then check the integrated report against the recorded evidence.

**AI contribution:** Codex assisted with drafting and editing report text, formatting tables and figures, clarifying metric denominators, and checking evidence links and layout. It also helped reconcile the published 2019 comparison with the archived evaluation results.

**Verification:** The aggregate checks recalculated coverage, exposure, and differences relative to the popularity baseline. They compared the reported metrics and confidence interval endpoints with the archived values. The integrated report check matched all 15 held-out results to the available evidence.

## Reproducing the 2019 comparison

**AI tool:** OpenAI Codex  
**Date:** 6 December 2026  
**Representative request:** Make the 2019 comparison reproducible from a fresh download of the public MovieLens dataset without access to the original team workspace.

**AI contribution:** Codex implemented the replay script, extended the figure-generation script to use newly computed results, and updated the README and technical appendix. The replay uses the settings previously selected on the 2018 validation data.

**Verification:** Codex ran the replay on a freshly downloaded and checksum-verified dataset. The run refit all three models, generated their recommendation lists, evaluated them against the held-out 2019 ratings, and recomputed the paired bootstrap intervals. **All 15 reported table values and all six paired confidence intervals matched.** Both regenerated figures also matched the published plotted values.
