$ErrorActionPreference = 'Stop'
$repo = 'C:\Users\nikhi\OneDrive\Desktop\JavaRoadmap\Projects\SupplySense'
Set-Location $repo
& "$repo\.venv\Scripts\python.exe" -c @'
import traceback
import os
os.chdir(r'C:\Users\nikhi\OneDrive\Desktop\JavaRoadmap\Projects\SupplySense')
from ml.tft_data_loader import load_and_preprocess_data, get_dataloaders
from pytorch_forecasting import TemporalFusionTransformer
import torch

try:
    df = load_and_preprocess_data()
    print('df_rows', len(df))
    _, _, _, val_loader = get_dataloaders(df, batch_size=8)
    model = TemporalFusionTransformer.load_from_checkpoint(r'.\ml_improved\tft-best.ckpt', map_location='cpu', strict=False)
    model.eval()
    print('loader created')
    out = model.predict(val_loader, mode='quantiles', return_index=True, return_x=False, trainer_kwargs={'accelerator':'cpu','logger':False})
    print('predict ok', type(out))
    if isinstance(out, tuple):
        print('tuple len', len(out))
        for idx, item in enumerate(out):
            print('tuple item', idx, type(item), getattr(item, 'shape', None))
    elif hasattr(out, 'output'):
        print('output type', type(out.output), getattr(out.output, 'shape', None))
    else:
        print('type', type(out), getattr(out, 'shape', None))
except Exception:
    traceback.print_exc()
'@
