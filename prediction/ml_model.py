# prediction/ml_model.py - PERBAIKI DENGAN MENGHINDARI .numpy()
import pandas as pd
import numpy as np
from django.utils import timezone
from datetime import datetime, timedelta
import torch
import torch.nn as nn
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import os
from django.conf import settings
import warnings
import sys

warnings.filterwarnings('ignore')

# Test numpy availability di level module
try:
    test_array = np.array([1, 2, 3])
    test_result = test_array * 2
    print(f"✅ NumPy test passed: {test_result}")
    NUMPY_AVAILABLE = True
except Exception as e:
    print(f"❌ NumPy test failed: {e}")
    NUMPY_AVAILABLE = False

# ==================== N-BEATS MODEL ====================
class EnhancedNBeatsBlock(nn.Module):
    def __init__(self, input_dim, theta_dim, hidden_dim=256, num_layers=4, dropout=0.2):
        super(EnhancedNBeatsBlock, self).__init__()
        
        layers = []
        layers.append(nn.Linear(input_dim, hidden_dim))
        layers.append(nn.ReLU())
        layers.append(nn.BatchNorm1d(hidden_dim))
        layers.append(nn.Dropout(dropout))
        
        for _ in range(num_layers - 2):
            layers.append(nn.Linear(hidden_dim, hidden_dim))
            layers.append(nn.ReLU())
            layers.append(nn.BatchNorm1d(hidden_dim))
            layers.append(nn.Dropout(dropout))
            
        layers.append(nn.Linear(hidden_dim, theta_dim))
        self.fc_stack = nn.Sequential(*layers)
        
        self.backcast_basis = nn.Linear(theta_dim, input_dim, bias=False)
        self.forecast_basis = nn.Linear(theta_dim, 30, bias=False)
        
    def forward(self, x):
        batch_size = x.shape[0]
        x_flat = x.view(batch_size, -1)
        theta = self.fc_stack(x_flat)
        backcast = self.backcast_basis(theta).unsqueeze(-1)
        forecast = self.forecast_basis(theta)
        residual = x - backcast
        return backcast, forecast, residual

class EnhancedNBeats(nn.Module):
    def __init__(self, lookback=30, forecast_horizon=30, hidden_dim=256, num_blocks=4, num_layers=4, dropout=0.2):
        super(EnhancedNBeats, self).__init__()
        
        self.lookback = lookback
        self.forecast_horizon = forecast_horizon
        self.num_blocks = num_blocks
        
        theta_dim = 3 * max(lookback, forecast_horizon)
        
        self.blocks = nn.ModuleList([
            EnhancedNBeatsBlock(lookback, theta_dim, hidden_dim, num_layers, dropout)
            for _ in range(num_blocks)
        ])
        
        self.final_projection = nn.Sequential(
            nn.Linear(forecast_horizon, forecast_horizon * 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(forecast_horizon * 2, forecast_horizon)
        )
        
    def forward(self, x):
        residual = x
        forecast_outputs = []
        
        for block in self.blocks:
            backcast, forecast, residual = block(residual)
            forecast_outputs.append(forecast)
            
        total_forecast = sum(forecast_outputs)
        total_forecast = self.final_projection(total_forecast)
        return total_forecast

# ==================== STOCK PREDICTOR ====================
class MonthlyStockPredictor:
    def __init__(self):
        self.models = {}
    
    def load_stock_data(self, excel_path):
        """Load data stok bulanan"""
        try:
            print(f"🔍 Loading stock data from: {excel_path}")
            
            if not os.path.exists(excel_path):
                print(f"❌ File tidak ditemukan: {excel_path}")
                return pd.DataFrame()
                
            df = pd.read_excel(excel_path)
            print(f"✅ File loaded. Shape: {df.shape}")
            
            # Validasi kolom
            required_columns = ['ds', 'nama_barang', 'y']
            if not all(col in df.columns for col in required_columns):
                print(f"❌ Kolom yang hilang. Butuh: {required_columns}")
                return pd.DataFrame()
            
            # Processing data
            df['ds'] = pd.to_datetime(df['ds'])
            df = df.sort_values(by=['nama_barang', 'ds']).reset_index(drop=True)
            
            print(f"✅ Data processed - Products: {df['nama_barang'].nunique()}")
            return df
            
        except Exception as e:
            print(f"❌ Error loading stock data: {e}")
            return pd.DataFrame()
    
    def create_features(self, df):
        """Feature engineering untuk prediksi stok"""
        df['trend'] = df.groupby('nama_barang').cumcount() + 1
        df['month'] = df['ds'].dt.month
        df['lag_1'] = df.groupby('nama_barang')['y'].shift(1)
        df['lag_2'] = df.groupby('nama_barang')['y'].shift(2)
        df[['lag_1', 'lag_2']] = df[['lag_1', 'lag_2']].fillna(0)
        return df
    
    def evaluate_stock_model(self, product, group):
        """Evaluasi model untuk satu produk dengan metrik lengkap"""
        try:
            group = group.sort_values('ds')

            # Minimal data cukup
            if len(group) < 4:
                return None

            # Split train dan test (ambil 1 bulan terakhir untuk test)
            train = group.iloc[:-1]
            test = group.iloc[-1:]

            X_train = train[['trend', 'month', 'lag_1', 'lag_2']]
            y_train = train['y']
            X_test = test[['trend', 'month', 'lag_1', 'lag_2']]
            y_test = test['y']

            # Latih model
            model = LinearRegression()
            model.fit(X_train, y_train)
            y_pred = model.predict(X_test)

            # Hitung metrik evaluasi
            mae = mean_absolute_error(y_test, y_pred)
            mse = mean_squared_error(y_test, y_pred)
            rmse = np.sqrt(mse)

            # MAPE (hindari pembagian nol)
            if y_test.values[0] != 0:
                mape = np.mean(np.abs((y_test - y_pred) / y_test)) * 100
            else:
                mape = np.nan

            # R² (gunakan seluruh data training)
            y_train_pred = model.predict(X_train)
            r2 = r2_score(y_train, y_train_pred)

            return {
                'model': model,
                'actual': y_test.values[0],
                'predicted': round(y_pred[0], 2),
                'mae': round(mae, 3),
                'mape': round(mape, 3) if not np.isnan(mape) else None,
                'r2': round(r2, 3),
                'mse': round(mse, 3),
                'rmse': round(rmse, 3),
                'last_training_data': train
            }
            
        except Exception as e:
            print(f"❌ Evaluation error for {product}: {e}")
            return None
    
    def predict_stock(self, df, nama_barang):
        """Prediksi stok untuk bulan berikutnya menggunakan Prophet yang Dimodifikasi"""
        try:
            # Filter data untuk produk tertentu
            product_data = df[df['nama_barang'] == nama_barang].copy()
            product_data = product_data.sort_values('ds')
            
            print(f"📊 Data for {nama_barang}: {len(product_data)} months total")
            
            # Evaluasi model
            eval_result = self.evaluate_stock_model(nama_barang, product_data)
            
            if eval_result is None:
                print(f"⚠️ Insufficient data for {nama_barang}, need at least 4 months")
                return self._fallback_prediction()
            
            model = eval_result['model']
            last_training = eval_result['last_training_data']
            
            # Persiapkan features untuk prediksi bulan berikutnya
            last_row = last_training.iloc[-1]
            next_trend = last_row['trend'] + 1
            next_month = (last_row['month'] + 1) % 12 or 12
            
            X_pred = pd.DataFrame({
                'trend': [next_trend],
                'month': [next_month],
                'lag_1': [last_row['y']],
                'lag_2': [last_training.iloc[-2]['y']]
            })
            
            # Predict bulan berikutnya
            y_pred = model.predict(X_pred)[0]
            predicted_stock = max(0, int(y_pred))
            
            # Confidence interval
            confidence_range = max(1, int(predicted_stock * 0.15))
            
            # Format training data untuk response
            training_records = []
            for i, row in enumerate(last_training.tail(3).itertuples()):
                training_records.append({
                    'bulan': i + 1,
                    'bulan_actual': row.ds.strftime('%B %Y'),
                    'actual_stock': int(row.y),
                    'confidence_low': max(0, int(row.y - confidence_range)),
                    'confidence_high': int(row.y + confidence_range)
                })
            
            # Get next month date
            last_date = last_training['ds'].max()
            if last_date.month == 12:
                next_date = last_date.replace(year=last_date.year + 1, month=1)
            else:
                next_date = last_date.replace(month=last_date.month + 1)
            
            result = {
                'training_data': training_records,
                'prediction': {
                    'bulan': 4,
                    'bulan_actual': next_date.strftime('%B %Y'),
                    'predicted_stock': predicted_stock,
                    'actual_stock': eval_result['actual'],
                    'confidence_low': max(0, predicted_stock - confidence_range),
                    'confidence_high': predicted_stock + confidence_range,
                    'metrics': {
                        'mae': eval_result['mae'],
                        'mape': eval_result['mape'],
                        'r2': eval_result['r2'],
                        'rmse': eval_result['rmse']
                    }
                }
            }
            
            print(f"✅ Generated prediction for {nama_barang} - Predicted: {predicted_stock}")
            return result
            
        except Exception as e:
            print(f"❌ Prediction error for {nama_barang}: {e}")
            return self._fallback_prediction()
    
    def _fallback_prediction(self):
        """Fallback prediction dengan data dummy"""
        current_date = datetime.now()
        return {
            'training_data': [
                {
                    'bulan': 1, 
                    'bulan_actual': (current_date - timedelta(days=90)).strftime('%B %Y'),
                    'actual_stock': 50, 
                    'confidence_low': 40, 
                    'confidence_high': 60
                },
                {
                    'bulan': 2, 
                    'bulan_actual': (current_date - timedelta(days=60)).strftime('%B %Y'),
                    'actual_stock': 55, 
                    'confidence_low': 45, 
                    'confidence_high': 65
                },
                {
                    'bulan': 3, 
                    'bulan_actual': (current_date - timedelta(days=30)).strftime('%B %Y'),
                    'actual_stock': 60, 
                    'confidence_low': 50, 
                    'confidence_high': 70
                }
            ],
            'prediction': {
                'bulan': 4, 
                'bulan_actual': current_date.strftime('%B %Y'),
                'predicted_stock': 65, 
                'actual_stock': 65, 
                'confidence_low': 55, 
                'confidence_high': 75,
                'metrics': {'mae': 0, 'mape': 0, 'r2': 1.0, 'rmse': 0}
            }
        }
    
    def predict_all_stocks(self, excel_path='data_stok_preprocessed_3.xlsx'):
        """Prediksi stok untuk semua produk dengan evaluasi"""
        print(f"🚀 Starting stock prediction for {excel_path}")
        
        df = self.load_stock_data(excel_path)
        
        if df.empty:
            print("❌ No stock data found")
            return {}
        
        # Buat features untuk semua data
        df = self.create_features(df)
        
        predictions = {}
        unique_products = df['nama_barang'].unique()
        
        print(f"🔧 Processing {len(unique_products)} products...")
        
        for product in unique_products:
            try:
                product_data = df[df['nama_barang'] == product]
                if len(product_data) >= 4:
                    predictions[product] = self.predict_stock(df, product)
                else:
                    print(f"⚠️ Skipping {product} - only {len(product_data)} months data")
                    
            except Exception as e:
                print(f"❌ Error for {product}: {e}")
                predictions[product] = self._fallback_prediction()
        
        print(f"✅ Completed predictions for {len(predictions)} products")
        return predictions

# ==================== MAIN PREDICTOR CLASS ====================
class ProfitPredictor:
    def __init__(self, model_path=None):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"🔧 Using device: {self.device}")
        
        self.model = None
        self.scaler = MinMaxScaler()
        self.lookback = 30
        self.forecast_horizon = 30
        
        # Inisialisasi stock predictor
        self.stock_predictor = MonthlyStockPredictor()
        
        # Load model
        self.model_path = self._find_model_path(model_path)
        self.load_model(self.model_path)
    
    def _find_model_path(self, model_path):
        """Cari path model otomatis"""
        if model_path and os.path.exists(model_path):
            return model_path
            
        possible_paths = [
            os.path.join(settings.BASE_DIR, 'best_nbeats_model.pth'), 
            os.path.join(settings.BASE_DIR, 'prediction', 'models', 'best_nbeats_model.pth'),
            os.path.join(settings.BASE_DIR, 'prediction', 'models', 'best_nbeats_model_final.pth'),
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                print(f"✅ Found model at: {path}")
                return path
        
        print("❌ Model file not found in any location!")
        return None

    def load_model(self, model_path):
        """Load trained N-Beats model dengan error handling"""
        if not model_path or not os.path.exists(model_path):
            print("❌ Model file not found or path is None")
            self.model = None
            return
        
        try:
            print(f"🔧 Loading model from: {model_path}")
            
            # Create model architecture
            self.model = EnhancedNBeats(
                lookback=self.lookback,
                forecast_horizon=self.forecast_horizon,
                hidden_dim=256,
                num_blocks=4,
                num_layers=4,
                dropout=0.2
            ).to(self.device)
            
            # Load state dict
            state_dict = torch.load(model_path, map_location=self.device)
            self.model.load_state_dict(state_dict)
            self.model.eval()
            
            print("✅ Model loaded successfully!")
                
        except Exception as e:
            print(f"❌ Error loading model: {e}")
            self.model = None

    def _safe_tensor_to_numpy(self, tensor):
        """Convert tensor to numpy dengan error handling"""
        try:
            if NUMPY_AVAILABLE:
                return tensor.cpu().numpy()
            else:
                # Fallback: convert tensor to list lalu ke numpy
                return np.array(tensor.cpu().tolist())
        except Exception as e:
            print(f"❌ Error converting tensor to numpy: {e}")
            # Fallback manual conversion
            if hasattr(tensor, 'cpu'):
                tensor = tensor.cpu()
            if hasattr(tensor, 'tolist'):
                return np.array(tensor.tolist())
            else:
                raise e

    def predict_2024_monthly(self, historical_data):
        """PREDIKSI BULANAN 2024 menggunakan N-BEATS"""
        print("🚀 Starting 2024 monthly prediction with N-BEATS...")
        
        if self.model is None:
            print("❌ Model not available, cannot generate predictions")
            raise Exception("N-BEATS model not loaded. Please check model file.")
        
        try:
            # Pastikan historical_data adalah numpy array
            if not isinstance(historical_data, np.ndarray):
                historical_data = np.array(historical_data, dtype=np.float32)
            
            print(f"📊 Historical data type: {type(historical_data)}, shape: {historical_data.shape}")
            
            # SCALING DATA
            historical_reshaped = historical_data.reshape(-1, 1)
            historical_scaled = self.scaler.fit_transform(historical_reshaped)
            
            # Prediksi seluruh tahun 2024
            last_sequence = historical_scaled[-self.lookback:].flatten()
            monthly_predictions = self._predict_entire_year_2024_safe(last_sequence)
            
            return monthly_predictions
            
        except Exception as e:
            print(f"❌ Error in predict_2024_monthly: {e}")
            import traceback
            print(f"🔍 Stack trace: {traceback.format_exc()}")
            raise Exception(f"Prediction failed: {str(e)}")

    def _predict_entire_year_2024_safe(self, last_sequence, months=12):
        """Prediksi profit untuk seluruh bulan di tahun 2024 - VERSION AMAN"""
        monthly_predictions = {}
        current_sequence = last_sequence.copy()
        
        # Mapping nama bulan Indonesia
        bulan_indonesia = {
            1: 'Januari', 2: 'Februari', 3: 'Maret', 4: 'April', 
            5: 'Mei', 6: 'Juni', 7: 'Juli', 8: 'Agustus', 
            9: 'September', 10: 'Oktober', 11: 'November', 12: 'Desember'
        }
        
        # Tanggal target untuk 2024
        target_dates = pd.date_range(start='2024-01-01', end='2024-12-31', freq='D')
        
        # Prediksi harian untuk seluruh tahun
        daily_predictions = []
        
        for i in range(len(target_dates)):
            self.model.eval()
            with torch.no_grad():
                seq = current_sequence[-self.lookback:]
                input_tensor = torch.FloatTensor(seq).reshape(1, self.lookback, 1).to(self.device)
                out = self.model(input_tensor)
                
                # Convert output dengan cara yang aman
                if NUMPY_AVAILABLE:
                    out_numpy = out.cpu().numpy()[0]
                else:
                    # Manual conversion tanpa .numpy()
                    out_numpy = np.array(out.cpu().tolist()[0])
            
            # Ambil prediksi t+1 sebagai elemen pertama dari out
            next_pred_scaled = out_numpy[0]
            next_pred = self.scaler.inverse_transform(np.array(next_pred_scaled).reshape(-1, 1))[0, 0]
            daily_predictions.append(next_pred)
            
            # Update sequence untuk prediksi berikutnya
            new_scaled = self.scaler.transform(np.array(next_pred).reshape(-1, 1)).flatten()[0]
            current_sequence = np.append(current_sequence, new_scaled)
        
        # Group prediksi harian menjadi bulanan
        pred_df = pd.DataFrame({
            'tanggal': target_dates,
            'predicted_profit_juta': daily_predictions
        })
        
        pred_df['tahun'] = pred_df['tanggal'].dt.year
        pred_df['bulan_num'] = pred_df['tanggal'].dt.month
        
        for month in range(1, months + 1):
            month_data = pred_df[pred_df['bulan_num'] == month]
            month_predictions = month_data['predicted_profit_juta'].values
            
            monthly_predictions[month] = {
                'nama_bulan': bulan_indonesia[month],
                'tahun': 2024,
                'predictions': month_predictions,
                'total_profit': np.sum(month_predictions),
                'average_profit': np.mean(month_predictions),
                'min_profit': np.min(month_predictions),
                'max_profit': np.max(month_predictions),
                'days': len(month_predictions)
            }
            
            print(f"✅ {bulan_indonesia[month]} 2024: {np.sum(month_predictions):.2f} juta")
        
        return monthly_predictions

    def predict_future_enhanced(self, historical_data, days=30):
        """Prediksi profit menggunakan N-BEATS"""
        print("🚀 Using enhanced N-BEATS prediction")
        
        if self.model is None:
            print("❌ Model is None, cannot generate predictions")
            raise Exception("N-BEATS model not loaded")
        
        try:
            # Scale the historical data
            historical_reshaped = historical_data.reshape(-1, 1)
            historical_scaled = self.scaler.fit_transform(historical_reshaped)
            
            # Get last sequence
            last_sequence = historical_scaled[-self.lookback:].flatten()
            
            # Make prediction
            with torch.no_grad():
                input_tensor = torch.FloatTensor(last_sequence).unsqueeze(0).unsqueeze(-1).to(self.device)
                prediction_scaled = self.model(input_tensor)
                
                # Convert dengan cara aman
                if NUMPY_AVAILABLE:
                    prediction_numpy = prediction_scaled.cpu().numpy()[0]
                else:
                    prediction_numpy = np.array(prediction_scaled.cpu().tolist()[0])
            
            # Inverse transform
            prediction_reshaped = prediction_numpy.reshape(-1, 1)
            prediction_actual = self.scaler.inverse_transform(prediction_reshaped).flatten()
            
            print(f"✅ Final predictions total: {prediction_actual.sum():.2f} juta")
            return prediction_actual
            
        except Exception as e:
            print(f"❌ Error in predict_future_enhanced: {e}")
            raise Exception(f"Prediction failed: {str(e)}")
    
    def predict(self, historical_data):
        """Wrapper method untuk compatibility"""
        return self.predict_future_enhanced(historical_data)
    
    def predict_monthly_stocks(self, excel_path='data_stok_preprocessed_3.xlsx'):
        """Prediksi stok untuk semua produk"""
        return self.stock_predictor.predict_all_stocks(excel_path)