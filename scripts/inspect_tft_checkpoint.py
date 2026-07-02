import os
os.chdir(r'C:\Users\nikhi\OneDrive\Desktop\JavaRoadmap\Projects\SupplySense')
from pytorch_forecasting import TemporalFusionTransformer
import torch

path = r'.\ml_improved\tft-best.ckpt'
ckpt = torch.load(path, map_location='cpu', weights_only=False)
print('CHECKPOINT_TYPE', type(ckpt))
print('CKPT_KEYS', list(ckpt.keys())[:20])
if isinstance(ckpt, dict):
    for key in ['hyper_parameters', 'hparams', 'state_dict']:
        if key in ckpt:
            print('HAS', key, type(ckpt[key]))
            if isinstance(ckpt[key], dict):
                print('HP_KEYS', list(ckpt[key].keys())[:50])
                for k in ['hidden_size', 'learning_rate', 'dropout', 'n_hidden', 'embedding_sizes', 'max_encoder_length', 'max_prediction_length']:
                    if k in ckpt[key]:
                        print('HP', k, ckpt[key][k])

model = TemporalFusionTransformer.load_from_checkpoint(path, map_location='cpu', strict=False)
print('MODEL_CLASS', type(model))
print('MODEL_HPARAMS', model.hparams)
print('INPUT_SIZE', getattr(model, 'input_size', None))
print('HIDDEN_SIZE', getattr(model, 'hidden_size', None))
print('MAX_ENCODER_LEN', getattr(model, 'max_encoder_length', None))
print('MAX_PRED_LEN', getattr(model, 'max_prediction_length', None))
print('N_CATEGORICAL', getattr(model, 'n_categorical', None))
print('N_REALS', getattr(model, 'n_reals', None))
print('CATEGORICAL_EMB_SIZE', getattr(model, 'categorical_emb_sizes', None))
print('NETWORK', type(model.network))
