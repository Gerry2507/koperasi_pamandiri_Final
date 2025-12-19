import os
import django
import numpy as np
import pandas as pd

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'koperasi_pamandiri.settings')
django.setup()

from prediction.ml_model import ProfitPredictor

# Test dengan data sample yang sama dengan notebook
print("🧪 TESTING WITH SAMPLE DATA")

# Create sample data yang mirip dengan data asli
sample_data = np.array([
    8.5, 9.2, 7.8, 10.1, 8.9, 9.5, 11.2, 8.7, 9.8, 10.5,
    9.1, 8.4, 10.8, 9.7, 8.2, 11.5, 9.9, 10.2, 8.8, 9.4,
    10.7, 9.3, 8.6, 11.1, 9.6, 10.3, 8.9, 9.7, 10.9, 9.2,
    8.7, 10.4, 9.8, 11.3, 9.1, 10.6, 8.5, 9.9, 10.8, 9.4
])

print(f"Sample data: {sample_data}")
print(f"Sample data stats - Min: {sample_data.min():.2f}, Max: {sample_data.max():.2f}, Mean: {sample_data.mean():.2f}")

predictor = ProfitPredictor()
predictions = predictor.predict_future_enhanced(sample_data)

print(f"🎯 PREDICTIONS: {predictions}")
print(f"🎯 TOTAL: {predictions.sum():.2f} juta")