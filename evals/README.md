# Decision checks

[Eight cases](cases.json) test CPU attribution, memory accounting, waiting, freshness, p95, uncertainty, parallel work and stopping. These are short reasoning probes. They do not measure application speed or the quality of a patch.

Generate each prompt in a separate session. Give the model only the emitted text. Disable tools, save its JSON answer array and score it offline.

```sh
python -X utf8 evals/evaluate.py --prompt baseline
python -X utf8 evals/evaluate.py --prompt guided
python evals/evaluate.py --score answers.json
```

The guided condition includes the coordinator text. The baseline omits it. The scorer never calls a model. To avoid leaking the key, keep the repository out of the model's working directory.

| Model | Order | Baseline | Guided |
| --- | --- | ---: | ---: |
| gpt-6.3-astra, low | Baseline first | 8/8 | 8/8 |
| gemini-4-neon-low | Guided first | 8/8 | 8/8 |

All four responses gave `["C","A","B","C","A","B","C","A"]`. One run per condition, same questions, default client context. Both baselines reached the maximum. This trial shows **no measured improvement** from adding the coordinator. It leaves tool selection, actual measurement and recovery from errors untested. For stronger evidence, repeat on unseen tasks and score the resulting artifacts against a preregistered rubric.
