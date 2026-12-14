# ClinicalNote2Diagnoses

A proof of concept that reads a Hebrew clinical visit note and suggests ICD-10-CM codes, each
with a score and the supporting text from the note. It runs locally in Docker and needs no
internet access or external API once the images are built.

## Run

```bash
docker compose up --build
```

- Web UI: http://localhost:8080
- API docs: http://localhost:8001/docs

The build downloads the model weights and bakes them into the images (about 6 GB for the LLM
and the embedding and reranker models on the CPU default). The first start also builds the
ICD-10-CM search index, which takes several minutes on a CPU; later starts reuse it.

With an NVIDIA GPU (uses a larger LLM):

```bash
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up --build
```

No `.env` file or token is required. `.env.example` lists every setting that can be overridden.

## API

`POST /api/classify`

```json
{ "visit_id": "V0123", "note_text": "ביקור מרפאתי. בת 33. ..." }
```

Response:

```json
{
  "visit_id": "V0123",
  "predictions": [
    {
      "code": "E87.6",
      "score": 0.93,
      "evidence": "בנוסף, נדונה בעיה נפרדת: חולשה והתכווצויות לאחר הקאות מרובות.\nהממצא המחזק את התלונה הנוספת: אשלגן 2.9.",
      "description": "E87.6 Hypokalemia [Endocrine, nutritional and metabolic diseases (E00-E89) > ...]",
      "method": "labelled_example",
      "needs_review": false,
      "details": { "problem_text": "...", "example_similarity": 0.93, "example_visit_id": "V0008" }
    }
  ],
  "candidate_codes": ["E87.6"]
}
```

| Field | Meaning |
|---|---|
| `code`, `score`, `evidence` | The fields the assignment asks for |
| `method` | `labelled_example`: reused from a near-identical problem a physician coded. `llm_selection`: LLM diagnosis, ICD retrieval and LLM vote |
| `needs_review` | `true` when the score is below `REVIEW_SCORE_THRESHOLD`; shown in the UI as "Manual handling" |
| `details` | The signals behind the score, for audit |

Other endpoints: `GET /api/health`, `GET /api/visits?scope=test|unlabelled|all` (assignment
visits with the physicians' codes), `GET /api/evaluation` (the saved evaluation report).

## Approach

The approach I chose is:

1) Because the doctors never disagree on codes (they only sometimes leave a code out), I used the
union of their labels as the GT for evaluation purposes.

2) I used two kinds of indices. One is for vector search, which is used both for retrieving
similar cases (patient visit descriptions that the physicians already labelled) and for retrieving
ICD-10 codes by meaning. The other is a BM25 index for retrieving ICD-10 codes based on word
similarity rather than context similarity, because exact clinical terms matter in the ICD-10 code
descriptions. The two are combined, not used one instead of the other.

3) I used one DB with different collections and indexed the ICD-10 codes and the labelled
assignment cases in Qdrant (doesn't require web access, can be used with Docker and can withstand
the amount of data we have).

4) In the retrieval phase I retrieve the top 50 similar codes using embedding similarity and the
top 50 similar codes by BM25, use RRF where the top 40 are kept, use a reranker to get the top 8
relevant codes against the diagnosis, and combine those top 8 with the top 8 after RRF. The search
is done with the English diagnosis from phase one below, not with the Hebrew text.

5) Each visit note is first split into its separate problems, and each problem gets one code. The
generation has two phases. The first phase is an LLM that reads one Hebrew problem and returns: the
diagnosis in English, up to two alternative wordings, the side of the body, and a Hebrew quote from
the original note as evidence.
The second phase is an LLM that gets the original problem, the diagnosis from phase one and the
candidate codes from THE RETRIEVAL STEP, and chooses one code. It is asked three times with the
candidates in a different order, and the agreement between the answers is the confidence score.
The application then returns a JSON for a visit ID which contains a list of codes, their
confidence scores and the supporting evidence.

* The LLM logic for classifying the code doesn't always run. If a labelled problem with a
similarity over 0.88 exists, then we automatically use the code the physicians assigned to that
problem (indicating we trust more and prefer labels of cases labelled by physicians rather than LLM
classification).

6) I baked the local LLM, the embedding model and the reranker into the Docker images, so when
running the application no internet access is required (fully offline).

7) For the evaluation I used the GT union codes of the physicians and evaluated based on precision,
recall and F1, on 160 labelled visits that were held out and not used as similar cases.

* Every code with a confidence score less than 0.7 is flagged for "Manual handling" (the
`needs_review` field) so the physicians can review it.

## Evaluation

### Method

- **Ground truth.** The union of the three physicians' codes per visit. This was checked rather
  than assumed: in 409 of 510 labelled visits the three code sets are identical, and in the other
  101 the physicians differ only by a code one of them left out. No visit has two physicians
  giving different codes for the same problem.
- **Split.** 160 labelled visits (30%, chosen by a hash of the visit id) are held out as the test
  set. The labelled-example index used for the reported numbers contains only the other 350.
- **Metrics.** Micro and macro precision, recall and F1, exact-match ratio and mean Jaccard, at
  full-code level and at 3-character category level.
- **Two populations.** The notes reuse sentences, so a held-out visit often contains a problem
  that also appears in a training visit. Results are therefore reported separately for gold codes
  that have a training example and for codes never seen in training. The second number is the
  honest estimate for genuinely new conditions.
- **Human reference.** Each physician scored against the union.
- **Score quality.** Precision of predictions flagged for manual handling against those that are
  not, and calibration error of the score per method.

### Results

<!-- RESULTS:START -->
Test split: 160 visits, 254 gold codes. GPU configuration (`gemma3:12b`, 3 selection votes).

| Metric | Full code | 3-character category |
|---|---|---|
| Micro precision | 0.827 | 0.882 |
| Micro recall | 0.827 | 0.882 |
| Micro F1 | 0.827 | 0.882 |
| Macro F1 | 0.696 | 0.796 |
| Visits with exactly the right code set | 0.750 | 0.819 |

| Breakdown | Result |
|---|---|
| Recall, gold codes with a training example (130) | 0.992 |
| Recall, gold codes never seen in training (124) | 0.653 |
| Precision, labelled-example path (97 predictions) | 1.000 |
| Precision, LLM path (157 predictions) | 0.720 |
| Precision, auto-coded predictions (213) | 0.892 |
| Precision, predictions flagged for manual handling (41) | 0.488 |
| Share of gold codes among the candidates considered | 0.906 |
| Physicians against the union (recall) | 0.957 / 0.937 / 0.886 |
<!-- RESULTS:END -->

The full report is in `results/evaluation_report.json` and is shown on the Evaluation page of
the UI. To reproduce:

```bash
docker compose run --rm -e JOB_NAME=classify_visits -e CLASSIFY_SCOPE=test jobs
docker compose run --rm -e JOB_NAME=evaluate_visits jobs
```

## Assumptions and limitations

- **ICD-10-CM release.** FY2027 (effective October 1, 2026), from the CDC/NCHS XML release. It
  matches the visit dates (October 2026 to September 2027). The files used are in `data/`:
  the Tabular List XML, the Alphabetic Index and External Cause Index XML, and
  `icd10cm-codes-2027.txt` for the list of reportable codes.
- **The annotations follow an older release in places.** About 1.5% of annotation rows use codes
  that FY2027 no longer treats as reportable (`G35`, `I31.3`, `M72.2`) or does not contain
  (`M13.9`). They are kept as annotated; a prediction of the FY2027 replacement counts as wrong.
- **One code per clinical problem.** In 509 of 510 labelled visits the number of codes equals
  the number of problems in the note. The system outputs one code per problem and does not
  also code the symptoms of a diagnosed condition.
- **Problem splitting relies on the note template.** Notes are split at fixed Hebrew phrases that
  open an additional problem, and boilerplate lines are found by frequency. Free-form notes
  without these phrases would be treated as one problem.
- **The data is templated.** The 99% recall on codes with a training example reflects sentence
  reuse in this dataset and should not be expected on real notes. The 65% recall on unseen codes
  is the more transferable number.
- **Scores are not probabilities.** The labelled-example score is a cosine similarity and the
  LLM score is a vote-agreement rate. They rank predictions and drive the manual-handling flag;
  they are not calibrated.
- **CPU default is weaker.** Without a GPU the stack uses a smaller LLM (`gemma3:4b`). The
  results above were measured with the GPU configuration (`gemma3:12b`). On the same 55 test
  visits the small model reaches micro F1 0.647 against 0.839 for the large one: the
  labelled-example path is identical (31 of 31 correct for both), while the LLM path drops from
  42 of 56 correct to 25 of 55. On a CPU, a problem that needs the LLM takes about two minutes.
- **Unlabelled visits.** Predictions for the 90 unlabelled visits are in
  `results/predictions_unlabelled.jsonl` (GPU configuration, all 510 labelled visits used as
  precedents): 155 codes, 65 from the labelled-example path and 90 from the LLM path, 23 flagged
  for manual handling. They have no accuracy estimate; the flag is the only quality signal. Code sequencing and Excludes rules across the codes
  of one visit are not enforced.

## Repository layout

| Path | Contents |
|---|---|
| `app/domain/` | ICD-10-CM parsers and catalog, note segmentation, rank fusion, prompts, metrics |
| `app/services/` | Adapters: Qdrant, BM25, embedding and reranker models, Ollama, the pipeline |
| `app/jobs/` | `build_index`, `serve_api`, `classify_visits`, `evaluate_visits` |
| `app/api/` | FastAPI application |
| `frontend/` | React UI: code a visit, compare with the physicians, view the evaluation |
| `data/` | ICD-10-CM FY2027 source files |
| `assignment_data/` | The assignment's visits and physician annotations |
| `results/` | Evaluation report and saved predictions |
| `tests/` | Unit tests |

## Development

```bash
uv sync
uv run python -m pytest
uv run ruff check . && uv run ruff format . --check
uv run ty check
cd frontend && npm ci && npm run lint && npm run test:unit
```
