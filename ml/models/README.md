# ml/models (P2)

| Module | Version | Models |
|---|---|---|
| `baselines.py` | `baseline-v1` | training-fold mean (KIMORE cTS), majority class (UI-PRMD) |
| `feature_models.py` | `featmodel-v1` | scaler → Ridge (alpha grid 0.01–100); scaler → balanced logistic regression (C grid 0.01–10); grouped inner CV |
| `cnn.py` | `cnn-v1` | compact 1D CNN from random initialisation (PyTorch CPU) |

## cnn-v1

`[batch, C, 128]` input passes through three blocks of `Conv1d(k=5) → ReLU → MaxPool(2) →
Dropout(0.1)` (16/32/64 channels), then global average pooling and `Linear(64, 1)`, giving one
output per recording.

- **Regression:** the output is cTS in training-standardised units. The trainer inverts the
  scaling, so predictions and the validation MAE are in original cTS units. The loss is Huber
  (delta 1), and there is no clipping.
- **Binary:** the output is a class-1 (suboptimal) logit, trained with `BCEWithLogitsLoss`, and
  the predicted class is `logit > 0`.
- **Parameters:** 18,257 for 66 UI-PRMD Kinect channels; 13,937 for 12 synthetic channels. It
  is kept compact for datasets with tens of subjects. There is no batch norm (small, uneven
  batches) and there are no pretrained weights. Frozen MOMENT is a stretch option outside these
  phases; fine-tuning is out of scope.
