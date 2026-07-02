import os
import sys

os.chdir(r'C:\Users\nikhi\OneDrive\Desktop\JavaRoadmap\Projects\SupplySense')
sys.path.insert(0, os.getcwd())

from ml.tft_data_loader import load_and_preprocess_data, get_dataloaders
from pytorch_forecasting import TemporalFusionTransformer


df = load_and_preprocess_data()
_, _, _, dl = get_dataloaders(df, batch_size=1)
model = TemporalFusionTransformer.load_from_checkpoint('models/tft_best.ckpt', strict=False, map_location='cpu')
model.eval()
raw = model.predict(dl, mode='raw', return_x=True, trainer_kwargs={'accelerator': 'cpu', 'logger': False})
p = raw.output.prediction
print('type(raw)', type(raw))
print('type(raw.output)', type(raw.output))
print('prediction type', type(p))
print('prediction ndim', getattr(p, 'ndim', None))
print('prediction shape', getattr(p, 'shape', None))
print('first item type', type(p[0]))
print('first item shape', getattr(p[0], 'shape', None))
print('first item sample', p[0].detach().cpu().numpy()[:5] if hasattr(p[0], 'detach') else p[0][:5])
print('x keys', list(raw.x.keys()))
for k, v in raw.x.items():
    if hasattr(v, 'shape'):
        print(k, tuple(v.shape))
