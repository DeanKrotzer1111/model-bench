# ModelBench Python SDK

Python client for the ModelBench LLM Evaluation & Observability Platform.

## Installation

```bash
pip install -e .
```

## Quick Start

```python
from modelbench import ModelBenchClient

client = ModelBenchClient(base_url="http://localhost:8000")

# Create a dataset
ds = client.create_dataset("my-eval-set", description="QA pairs")

# Add datapoints
client.add_datapoints(ds["id"], version=1, datapoints=[
    {"input": "What is 2+2?", "expected_output": "4"},
    {"input": "Capital of France?", "expected_output": "Paris"},
])

# Run evaluation
run = client.start_eval(
    dataset_id=ds["id"],
    model="claude-sonnet-4-20250514",
    scorer_names=["exact_match", "bleu"],
)

print(f"Status: {run['status']}")
print(f"Scores: {run['aggregate_scores']}")
```

## Decorator Usage

```python
from modelbench import eval_fn

@eval_fn(
    dataset_id="your-dataset-uuid",
    scorer_names=["exact_match", "rouge"],
    fail_on_regression=True,
)
def my_eval(input_text: str) -> str:
    return call_my_model(input_text)

result = my_eval()
```

## CI Integration

```bash
python -m modelbench.ci \
  --dataset-id "your-dataset-uuid" \
  --model "claude-sonnet-4-20250514" \
  --scorers exact_match bleu \
  --threshold 0.05
```

Or via environment variables:

```bash
export MODELBENCH_URL=http://localhost:8000
export MODELBENCH_THRESHOLD=0.05
modelbench-ci --dataset-id "..." --model "..."
```
