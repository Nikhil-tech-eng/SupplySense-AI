import torch
import pprint

ckpt = torch.load(r"ml_improved\tft-best.ckpt", map_location="cpu", weights_only=False)
hp = ckpt.get("hyper_parameters", {})
print("--- HYPERPARAMETERS ---")
for k in sorted(hp.keys()):
    if k != "dataset_parameters":
        print(f"{k}: {repr(hp[k])[:120]}")

print("\n--- DATASET PARAMETERS ---")
dp = hp.get("dataset_parameters", {})
for k in sorted(dp.keys()):
    if k not in ["categorical_encoders", "scalers", "embedding_labels"]:
        print(f"{k}: {repr(dp[k])[:120]}")

print("\n--- CATEGORICAL ENCODERS ---")
for k, v in dp.get("categorical_encoders", {}).items():
    print(f"{k}: {v} (classes: {getattr(v, 'classes_', None)})")

print("\n--- SCALERS ---")
for k, v in dp.get("scalers", {}).items():
    print(f"{k}: {v}")

print("\n--- EMBEDDING LABELS ---")
for k, v in dp.get("embedding_labels", {}).items():
    print(f"{k}: {len(v)} classes -> sample: {list(v.items())[:5]}")
