# Honest Alpha · MS4 presenter script

**Target: 13:15 of presentation, with 1:45 for transitions or a short delay before Q&A.** The times below are elapsed targets from the start. Slides 11–13 are for questions.

### Set up before the meeting

- The submitted commit `3273b07` is running privately on GKE. Over the localhost tunnel, open the [fresh prepared dataset](http://127.0.0.1:18781/#dataset/df33aabb4111952acaf8d951769f66e6257fab8fed9dc363056e91c451eb53f2) and a [completed investigation](http://127.0.0.1:18781/#run/r-8598d4af4068) as the fallback. If the tunnel needs to be restarted, load the GKE kubeconfig and use `kubectl --context gke_ac215-508515_us-central1-a_honest-alpha-ms4-demo -n honest-alpha port-forward service/api 18781:80`. Docker Compose with `make ms4-up` is the local fallback.
- Pre-open the [successful Kubernetes job](https://github.com/roshan-k-patel/AC215_honest-alpha/actions/runs/47234956821/job/144711496532), its [run artifacts](https://github.com/roshan-k-patel/AC215_honest-alpha/actions/runs/47234956821#artifacts), and the [code for the acceptance test](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/3273b0748f92e9983646783af8669591bfaf1aad/tests/e2e/workflow.spec.cjs). Expand the Kubernetes step named **Test upload, counted research, holdout and restart in Kubernetes**.
- Assign one person to share the screen. If the run stalls, use the completed tab immediately. The deck includes the screenshot from the submitted commit’s CI run if the app is unavailable.

## 1. Honest Alpha · 0:00–0:25

“Imagine you’ve tried twenty ways to predict next month’s returns and one finally looks promising. How do you tell a colleague what that result is worth? Honest Alpha gives a quant researcher a record of the search. We’ll show one investigation, then follow it through the system and the tests that check it.”

## 2. A quant researcher needs a record of the search · 0:25–1:25

“Take a simple example. I try profitability, then profit margin, then change the date window. The best-looking result can change each time. If I hand you just the final statistic, you can’t see how much searching went into it.

“The researcher supplies a monthly firm panel and can add definitions or hypotheses. The agent proposes candidates and reviews results. Our test service computes the statistics, records the search, and enforces the count, so a reviewer can see which ideas were dropped and why. The workspace also gives the researcher a separate result from reserved months.”

## 3. From wireframe to working investigation · 1:25–2:10

“The early wireframe already had an upload and a research memo. MS4 connects those screens to a working investigation. The app prepares the data, shows the date split, queues the investigation, and brings the evidence back to the browser. An invalid upload gets an actionable message and leaves the form editable. Let’s follow the successful path.”

## 4. Live demo · 2:10–4:35

**On screen:** Open the fresh prepared synthetic dataset in the GKE demo, show the date split, and start the investigation. Open the completed result. Show one candidate, the test ledger, then the holdout receipt.

“We’re using fixed model replies here. The statistics, database, queue, and browser are the same components the application uses. That gives us a repeatable demonstration.”

**On the result:** “This is one candidate. Here is what the harness decided, and here are the counted tests behind that decision. Repeating an identical test retrieves the saved result and adds zero new looks.”

**On holdout:** “Now we freeze the finding and open the reserved months. The app keeps this as a separate receipt and closes the family to further research. The original finding stays visible beside the validation. A correlated copy can still pass this check, because it can preserve a marginal association.”

**Timebox:** If the run hasn’t completed after about 30 seconds, use the saved run. At 4:35, advance to slide 5 even if you skipped a UI action.

## 5. CI repeats the investigation we just showed · 4:35–5:45

**Switch to the pre-opened green Kubernetes job.** “This is the automated acceptance test for the workflow we just used, on the same commit submitted to Canvas. Playwright drives the browser. The code compares the exported tests with the ledger and checks that the frozen claim in the holdout receipt is the original claim. It also checks that a new investigation in that closed family gets a conflict response.”

“Another check restarts the API and worker. After restart it compares the saved investigation, test list, and holdout receipt with what existed before. The artifact from this run shows 11 counted looks and a completed validation.” **Return to the deck.** If GitHub is slow, show the slide and make the same point without switching tabs.

## 6. The test service owns statistics and counting · 5:45–7:15

“Here’s where the control comes from. FastAPI serves the browser UI and prepares the upload. It publishes a job in the shared queue. The worker gets the job and runs the harness. The model can propose ideas, but the harness has to request the actual statistic through the test service over MCP.”

“Why agentic? The agent adapts candidate hypotheses and follow-up choices to earlier evidence. A fixed list of tests can be scripted. The LLM helps explore an open-ended set of ideas, while deterministic services compute the statistics and enforce the test count.

“The worker has no raw-data mount or database credentials. The test service can read prepared data and writes the count to PostgreSQL. The API serves the saved run back to the browser. A better model could make better proposals. We’d still want the statistical record to come from outside the model.”

## 7. One investigation from upload to evidence · 7:15–8:35

“Here’s one request in slow motion. The upload prepares and registers the dataset. Starting the run gives the browser a run ID, which it polls for progress. The worker submits a structured test specification. The test service commits a new look before returning the statistic. If a request repeats the same specification, the service returns the recorded result.”

“That matters for retries. Retrying a launch with the same request ID returns the original run. If a run fails partway through, the app keeps the evidence and withholds a valid finding. A counted look that already committed stays in the ledger.”

## 8. The submitted commit passes automated checks · 8:35–9:40

“The acceptance test is one layer. We also use unit tests for statistics and schemas, and integration tests with real PostgreSQL for accounting and holdout reservations. GitHub Actions builds and lints the code, runs those checks, and exercises the browser flow under both Compose and Kubernetes.”

“The submitted commit reached 86.22% overall backend line coverage. The course threshold is 50%. That figure measures executed code. For research quality, we use a separate comparison.”

## 9. Conditional checks reduced false claims · 9:40–11:05

“We used the same 24 synthetic cases per arm and held the model and evidence-audit wording fixed. Turning on conditional checks cut the number of cases with a false claim from eight to three. It also reduced genuine predictors retained from 32 to 26 out of 32.”

“The gain is fewer unsupported claims in this sample. The cost is that some real predictors drop out, especially when predictors overlap. The study reuses four seed blocks, so I’d describe the result as evidence on these cases. In the shipped audit configuration separately, one run failed schema validation before it reached the audit step. We kept it in the denominator.”

## 10. The MS4 application runs on GKE · 11:05–13:15

“Here is the deployment we just demonstrated. The browser connects through a private tunnel to the API service, which serves the UI and publishes a job to the persistent queue. One worker picks it up and calls the test service over MCP. That service reads prepared data and records tests in PostgreSQL. The API also reads the ledger to show results. All four workloads run on one GKE node.”

**Point to the storage line:** “The prepared data, queue and run artifacts, and database use persistent volumes. Replacing a pod preserves that evidence. The worker has access to the queue and artifacts, but cannot read the raw data or access PostgreSQL directly.”

“Why cloud? We want a shared service and research record that lives beyond one researcher’s laptop process. Teammates can connect to the same deployed system and inspect the same evidence. Today that access requires an authorized tunnel.”

“All five browser tests passed on GKE. We scaled the API from one pod to two and back. Both replicas returned the same holdout receipt and count of 11. That demonstrates consistency across API replicas on one node. It does not yet establish resilience across multiple nodes.”

“For MS5, we’ll add storage suitable for multiple nodes, repeat those checks across nodes, and verify automatic releases. Happy to take questions.”

## Q&A reference

| Likely question | Answer to lead with | Where to go |
|---|---|---|
| Why agentic instead of a script? | The agent adapts hypotheses and follow-up choices to prior evidence. Deterministic services compute the statistics and enforce the count. A fixed test list can be scripted. | Slide 6 |
| Why cloud instead of a laptop? | A shared deployment keeps jobs and evidence independent of one laptop process. Today teammates need an authorized tunnel. Multi-node resilience remains MS5 work. | Slide 10 |
| Can the public console launch the old GCP job? | The earlier public service could prepare uploads and display records. A project operator launched the private job and published its results. The submitted app wires launch to its own worker queue. | Slide 10, [Cloud Run deployment](https://github.com/roshan-k-patel/AC215_honest-alpha/blob/3273b0748f92e9983646783af8669591bfaf1aad/docs/deployment.md) |
| What happens if two requests hit different API pods? | The GKE replicas share the persisted ledger and artifacts. The scaling check verified that both returned the same saved run, receipt, and count of 11. This is one storage node with one research worker. | Slide 12, [CI artifacts](https://github.com/roshan-k-patel/AC215_honest-alpha/actions/runs/47234956821#artifacts) |
| Does a stronger model replace the harness? | It can improve proposals and review. The test service still supplies independently recorded statistics, repeat handling, and failure behavior. | Slides 6–7 and 13 |
| Do reruns give identical results? | A valid repeated test specification on the same prepared data gets the recorded result. A new live model run can choose different candidates, and the ledger preserves what actually happened. | Slides 7 and 13 |
| Could a copied predictor pass holdout? | Yes. A correlated copy can still have a marginal association in reserved months. That leaves unique attribution and causality open. | Slides 4, 9, and 13 |
| Does the deterministic demo prove model quality? | It exercises the real services with fixed model replies. The synthetic planted-signal experiment uses real model calls and answers the separate research-quality question. | Slides 4–5 and 9 |
| What counts as MS5 model validation? | The hosted model can be evaluated on a versioned benchmark with preset limits on invalid runs and false claims and a retention threshold. We should confirm the expected automation with Patrick. | [Patrick’s December 4 feedback](https://notes.wisprflow.ai/shared/z7-evVRU2wUpRb9uenCq2BBg2_aEH5FHGoIbNO-lXsw), [MS5 rubric](https://harvard-iacs.github.io/2026-AC215/milestone5/) |

## Sources

- [AC215 Milestone 4 rubric](https://harvard-iacs.github.io/2026-AC215/milestone4/)
- [Patrick’s December 4 meeting](https://notes.wisprflow.ai/shared/z7-evVRU2wUpRb9uenCq2BBg2_aEH5FHGoIbNO-lXsw)
- [Submitted MS4 commit and design](https://github.com/roshan-k-patel/AC215_honest-alpha/tree/3273b0748f92e9983646783af8669591bfaf1aad/docs/ms4)
- [Verified GKE cluster](https://console.cloud.google.com/kubernetes/clusters/details/us-central1-a/honest-alpha-ms4-demo/details?project=ac215-508515)
- [Exact-commit CI and artifacts](https://github.com/roshan-k-patel/AC215_honest-alpha/actions/runs/47234956821)
