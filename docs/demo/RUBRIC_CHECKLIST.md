# Milestone 2 presentation checklist

Use the [official Advanced Practical Data Science Milestone 2 rubric](https://harvard-iacs.github.io/2026-AC215/milestone2/)
first. This checklist maps the requirements to this project; it does not replace
the rubric. Checked against the official page on October 21, 2026.

| Required evidence / preparation | What we show | Before presenting |
|---|---|---|
| Initial working data/ML or LLM pipeline, one-command execution, logs and sample input/output | Existing `make run`, saved genuine execution log; fresh `scripts/demo.py agent --retrieval` for the synthetic uploaded-data investigation | Obtain DVC access and rehearse `make run` on the actual presenting laptop if demonstrating a fresh benchmark/scorer run |
| Containers, setup and dependency management | Root Compose; each component's Dockerfile and uv lock; documented private configuration | Build images before the meeting; `make check` and `doctor` |
| Data versioning and pipeline | DVC stages, `dvc.lock`, frozen/released suite descriptions and synthetic sample | Confirm authenticated bucket access; a saved result does not verify a new DVC download |
| Retrieval: one complete query with source context | Live question over the new model transcript; real embeddings, pgvector and run/event citations | `rehearse --retrieval`, then repeat the query through the UI |
| Initial UI/backend interaction and design | Actual CSV upload, preparation response, dataset table, run details, test log, retrieval; screenshots | Use the real pages; explain the disabled analysis button and remaining integration |
| Presentation and project understanding | Five slides, operating runbook, implementation/evaluation explanation and twenty Q&A prompts | Every member operates the demo and explains another member's component |
| Group and individual questions | Trace input → preparation → agent code → claim; explain benchmark scoring, counting, retrieval and restrictions | Approximately 10 minutes group Q&A; approximately 5 minutes / 3–4 questions per individual; know the whole repository |

The presentation is 10–15 minutes. Aim for a four-minute walkthrough within it.
The milestone permits initial UI placeholders; a completed end-to-end product is
not required. The future harness should still have a precise application-driven
design and a credible evaluation plan. The instructor's harness guidance
supports that direction; it does not remove the milestone's concrete deliverables.

Everyone should be able to answer these five essentials without a slide:

1. What research task does the user bring, and what evidence would make our
   findings useful?
2. What ran today, what is saved evidence, and what is planned?
3. How do known-answer cases measure false claims and signal recovery without
   subjectively grading generated prose?
4. Which restrictions are actually enforced, and which can the free agent bypass?
5. What does a retrieved passage prove, and what does it not prove?
