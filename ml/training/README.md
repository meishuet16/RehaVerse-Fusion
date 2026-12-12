# Training

Follow the [reproduction guide](../../docs/experiments/p2/REPRODUCTION.md).
run_common.py checks local use grants and validates frozen splits. run_baselines.py
uses configs/baselines_v1.json and run_cnn.py uses configs/cnn_v2.json.
The dataset configuration is configs/datasets_v2.json. Both runners write restricted
outputs to artifacts/. Use --help for task and resume options. The two SYNTHETIC tasks
exercise full binary and regression paths. Real schemas are blocked.
