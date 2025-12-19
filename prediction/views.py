# prediction/views.py - PERBAIKI PATH DAN DATA AKTUAL
import pandas as pd
import numpy as np
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import datetime, timedelta
from django.conf import settings
import os
import json

from .models import ProfitPrediction, MonthlyStockPrediction, ModelConfig
from .ml_model import ProfitPredictor, MonthlyStockPredictor

def check_numpy_availability():
    """Cek ketersediaan numpy dan dependencies"""
    try:
        import numpy as np
        print(f"✅ NumPy version: {np.__version__}")
        # Test numpy operation
        test_array = np.array([1, 2, 3])
        result = test_array * 2
        print(f"✅ NumPy test passed: {result}")
        return True
    except Exception as e:
        print(f"❌ NumPy check failed: {e}")
        return False

# Panggil di awal module
print("🔍 Checking NumPy availability...")
numpy_available = check_numpy_availability()

@login_required
def prediction_dashboard(request):
    """Dashboard untuk prediksi profit dan stok bulanan"""
    print("🔍 DEBUG: Mengakses prediction_dashboard")
    
    # Get latest profit predictions untuk bulan Januari 2024 (default)
    profit_predictions = ProfitPrediction.objects.filter(
        tanggal__year=2024, 
        tanggal__month=1
    ).order_by('tanggal')[:31]
    
    # Get monthly stock predictions
    monthly_predictions = MonthlyStockPrediction.objects.all().order_by('nama_barang', 'bulan_prediksi')
    
    # Group monthly predictions by product
    monthly_stock_data = {}
    for pred in monthly_predictions:
        if pred.nama_barang not in monthly_stock_data:
            monthly_stock_data[pred.nama_barang] = []
        monthly_stock_data[pred.nama_barang].append(pred)
    
    # Hitung summary untuk Januari 2024
    total_predicted = sum([p.predicted_profit_juta for p in profit_predictions]) if profit_predictions else 0
    
    context = {
        'profit_predictions': profit_predictions,
        'monthly_stock_data': monthly_stock_data,
        'total_predicted': total_predicted,
        'average_daily': total_predicted / len(profit_predictions) if profit_predictions else 0,
        'prediction_count': len(profit_predictions),
        'active_tab': request.GET.get('tab', 'profit')
    }
    return render(request, 'prediction/dashboard.html', context)

@login_required
def generate_prediction(request):
    """Generate prediksi profit untuk semua bulan 2024 menggunakan N-BEATS"""
    print("🔍 DEBUG: Memulai generate_prediction untuk 2024")
    
    if request.method == 'POST':
        try:
            # STEP 1: Load historical data - PERBAIKI PATH DENGAN CARI FILE OTOMATIS
            possible_paths = [
                os.path.join(settings.BASE_DIR, 'profit2022_2024.xlsx'),
                os.path.join(settings.BASE_DIR, 'profit2022_2023.xlsx'),
                os.path.join(settings.BASE_DIR, 'data', 'profit2022_2024.xlsx'),
                os.path.join(settings.BASE_DIR, 'data', 'profit2022_2023.xlsx'),
            ]
            
            excel_path = None
            for path in possible_paths:
                if os.path.exists(path):
                    excel_path = path
                    break
            
            print(f"📁 STEP 1 - Mencari file data...")
            for path in possible_paths:
                exists = os.path.exists(path)
                print(f"   {path}: {'✅ ADA' if exists else '❌ TIDAK ADA'}")
            
            if not excel_path:
                error_msg = f"File data historis tidak ditemukan. Cari di: {', '.join(possible_paths)}"
                print(f"❌ {error_msg}")
                return JsonResponse({'error': error_msg}, status=400)
            
            print(f"✅ File ditemukan: {excel_path}")
            
            # STEP 2: Load dan preprocess data
            df = pd.read_excel(excel_path)
            print(f"📊 STEP 2 - Dataset loaded. Shape: {df.shape}")
            print(f"📊 Columns: {df.columns.tolist()}")
            
            # Validasi kolom yang diperlukan
            required_columns = ['tanggal', 'profit']
            missing_columns = [col for col in required_columns if col not in df.columns]
            if missing_columns:
                return JsonResponse({'error': f'Kolom yang diperlukan tidak ditemukan: {missing_columns}'}, status=400)
            
            df['tanggal'] = pd.to_datetime(df['tanggal'])
            df = df.sort_values('tanggal').reset_index(drop=True)
            
            # Handle missing values
            df['profit'] = df['profit'].replace(0, np.nan)
            df['profit'] = df['profit'].ffill()
            df['profit'] = df['profit'].bfill()
            
            # Jika masih ada NaN, isi dengan mean
            if df['profit'].isna().any():
                df['profit'] = df['profit'].fillna(df['profit'].mean())
            
            # Simplifikasi data
            df['profit_simplified'] = df['profit'] / 1000000
            historical_data = df['profit_simplified'].values
            
            print(f"📈 STEP 3 - Data preprocessing completed")
            print(f"   Rows: {len(df)}")
            print(f"   Date range: {df['tanggal'].min()} to {df['tanggal'].max()}")
            print(f"   Profit range: {df['profit_simplified'].min():.2f} to {df['profit_simplified'].max():.2f} juta")
            
            # STEP 4: Initialize predictor
            print("🔧 STEP 4 - Initializing ProfitPredictor...")
            predictor = ProfitPredictor()
            
            if predictor.model is None:
                return JsonResponse({'error': 'Model N-BEATS tidak dapat dimuat. Pastikan file model tersedia.'}, status=400)
            
            print(f"🔧 Model status: Loaded successfully")
            
            # STEP 5: Generate predictions menggunakan N-BEATS
            print("🚀 STEP 5 - Generating N-BEATS predictions untuk semua bulan 2024...")
            monthly_predictions = predictor.predict_2024_monthly(historical_data)
            print(f"✅ STEP 5 - Predictions generated for {len(monthly_predictions)} months")
            
            # STEP 6: Clear old predictions
            print("🗑️ STEP 6 - Clearing old predictions...")
            ProfitPrediction.objects.filter(tanggal__year=2024).delete()
            
            # STEP 7: Create new predictions
            print("💾 STEP 7 - Creating new predictions...")
            prediction_objects = []
            total_2024 = 0
            
            for month_num, month_data in monthly_predictions.items():
                year = 2024
                month = month_num
                
                # Tentukan jumlah hari dalam bulan
                if month == 2:  # Februari
                    days_in_month = 29  # 2024 adalah tahun kabisat
                elif month in [4, 6, 9, 11]:
                    days_in_month = 30
                else:
                    days_in_month = 31
                
                # Buat prediksi untuk setiap hari
                predictions_to_use = month_data['predictions'][:days_in_month]
                month_total = sum(predictions_to_use)
                total_2024 += month_total
                
                for day in range(days_in_month):
                    date = datetime(year, month, day + 1).date()
                    daily_profit = predictions_to_use[day] if day < len(predictions_to_use) else month_data['average_profit']
                    
                    prediction_objects.append(
                        ProfitPrediction(
                            tanggal=date,
                            predicted_profit_juta=float(daily_profit),
                            predicted_profit_rupiah=int(float(daily_profit) * 1000000)
                        )
                    )
                
                print(f"✅ {month_data['nama_bulan']}: {month_total:.2f} juta ({days_in_month} hari)")
            
            # Bulk create semua predictions
            ProfitPrediction.objects.bulk_create(prediction_objects)
            
            print(f"✅ STEP 7 - Saved {len(prediction_objects)} predictions for 2024")
            print(f"💰 Total profit 2024: {total_2024:.2f} juta")
            
            return JsonResponse({
                'success': True,
                'message': f'Berhasil generate prediksi 2024 menggunakan N-BEATS - Total: {total_2024:.2f} juta',
                'total_2024': float(total_2024),
                'months_generated': len(monthly_predictions),
                'days_generated': len(prediction_objects),
                'model_used': 'N-BEATS'
            })
            
        except Exception as e:
            error_msg = f"Error generating prediction: {str(e)}"
            print(f"❌ ERROR: {error_msg}")
            import traceback
            print(f"🔍 Stack trace: {traceback.format_exc()}")
            return JsonResponse({'error': error_msg}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

@login_required
def prediction_data_api(request):
    """API untuk data prediksi profit dengan filter bulan DAN data aktual"""
    month = request.GET.get('month', '2024-01')  # Default Januari 2024
    
    print(f"🔍 DEBUG: Mengakses prediction_data_api - month: {month}")
    
    try:
        # Parse bulan dari parameter (format: YYYY-MM)
        year, month_num = map(int, month.split('-'))
        
        # Filter predictions berdasarkan bulan
        predictions = ProfitPrediction.objects.filter(
            tanggal__year=year,
            tanggal__month=month_num
        ).order_by('tanggal')
        
        print(f"📊 API - Bulan: {month}, Jumlah prediksi: {len(predictions)}")
        
        # Load data aktual dari file Excel - PERBAIKI CARI FILE
        actual_profits = []
        actual_data_available = False
        
        try:
            # Cari file data aktual
            possible_paths = [
                os.path.join(settings.BASE_DIR, 'profit2022_2024.xlsx'),
                os.path.join(settings.BASE_DIR, 'profit2022_2023.xlsx'),
                os.path.join(settings.BASE_DIR, 'data', 'profit2022_2024.xlsx'),
                os.path.join(settings.BASE_DIR, 'data', 'profit2022_2023.xlsx'),
            ]
            
            excel_path = None
            for path in possible_paths:
                if os.path.exists(path):
                    excel_path = path
                    break
            
            if excel_path and os.path.exists(excel_path):
                print(f"📁 Loading actual data from: {excel_path}")
                df_actual = pd.read_excel(excel_path)
                df_actual['tanggal'] = pd.to_datetime(df_actual['tanggal'])
                
                # Filter data aktual untuk bulan yang diminta
                actual_data = df_actual[
                    (df_actual['tanggal'].dt.year == year) & 
                    (df_actual['tanggal'].dt.month == month_num)
                ].sort_values('tanggal')
                
                print(f"📊 Data aktual ditemukan: {len(actual_data)} records untuk {month}")
                
                # Map actual data ke dates predictions
                pred_dates = [p.tanggal for p in predictions]
                actual_profits = [None] * len(pred_dates)  # Initialize with None
                
                for i, pred_date in enumerate(pred_dates):
                    # Cari data aktual untuk tanggal yang sama
                    actual_row = actual_data[actual_data['tanggal'].dt.date == pred_date]
                    if not actual_row.empty:
                        actual_profit = actual_row.iloc[0]['profit'] / 1000000  # Convert to juta
                        actual_profits[i] = float(actual_profit)
                        actual_data_available = True
                
                print(f"📊 Data aktual mapped: {len([x for x in actual_profits if x is not None])} hari")
            else:
                print("⚠️ File data aktual tidak ditemukan")
        except Exception as e:
            print(f"⚠️ Error loading actual data: {e}")
        
        # Hitung summary
        total_profit = sum(p.predicted_profit_juta for p in predictions) if predictions else 0
        average_profit = total_profit / len(predictions) if predictions else 0
        
        # Hitung total aktual jika ada
        total_actual = sum([x for x in actual_profits if x is not None]) if actual_data_available else None
        
        data = {
            'dates': [p.tanggal.strftime('%Y-%m-%d') for p in predictions],
            'profits': [float(p.predicted_profit_juta) for p in predictions],
            'profits_rupiah': [int(p.predicted_profit_rupiah) for p in predictions],
            'actual_profits': actual_profits,  # Tambahkan data aktual
            'summary': {
                'total_profit': float(total_profit),
                'average_profit': float(average_profit),
                'total_actual': float(total_actual) if total_actual is not None else None,
                'prediction_count': len(predictions),
                'month': month,
                'has_actual_data': actual_data_available,
                'actual_data_count': len([x for x in actual_profits if x is not None])
            }
        }
        
        print(f"✅ API Response - Prediksi: {len(predictions)} hari, Aktual: {data['summary']['actual_data_count']} hari")
        
        return JsonResponse(data)
        
    except Exception as e:
        print(f"❌ Error in prediction_data_api: {e}")
        return JsonResponse({'error': str(e)}, status=500)

# ... (fungsi lainnya tetap sama, hanya perbaiki generate_2024_prediction)

@login_required
def generate_2024_prediction(request):
    """Generate prediksi profit bulanan untuk tahun 2024"""
    print("🔍 DEBUG: Memulai generate_2024_prediction")
    
    if request.method == 'POST':
        try:
            # Cari file data historis
            possible_paths = [
                os.path.join(settings.BASE_DIR, 'profit2022_2024.xlsx'),
                os.path.join(settings.BASE_DIR, 'profit2022_2023.xlsx'),
                os.path.join(settings.BASE_DIR, 'data', 'profit2022_2024.xlsx'),
                os.path.join(settings.BASE_DIR, 'data', 'profit2022_2023.xlsx'),
            ]
            
            excel_path = None
            for path in possible_paths:
                if os.path.exists(path):
                    excel_path = path
                    break
            
            print(f"📁 Dataset path: {excel_path}")
            
            if not excel_path:
                return JsonResponse({'error': 'File data historis tidak ditemukan'}, status=400)
            
            # Load dan preprocess data
            df = pd.read_excel(excel_path)
            df['tanggal'] = pd.to_datetime(df['tanggal'])
            df = df.sort_values('tanggal').reset_index(drop=True)
            
            # Handle missing values
            df['profit'] = df['profit'].replace(0, np.nan)
            df['profit'] = df['profit'].fillna(method='ffill')
            df['profit'] = df['profit'].fillna(method='bfill')
            
            # Jika masih ada NaN, isi dengan mean
            if df['profit'].isna().any():
                df['profit'] = df['profit'].fillna(df['profit'].mean())
            
            # Simplifikasi data
            df['profit_simplified'] = df['profit'] / 1000000
            historical_data = df['profit_simplified'].values
            
            print(f"📊 Historical data loaded: {len(historical_data)} days")
            print(f"📈 Range: {historical_data.min():.2f} to {historical_data.max():.2f} juta")
            
            # Initialize predictor
            predictor = ProfitPredictor()
            
            if predictor.model is None:
                return JsonResponse({'error': 'Model N-BEATS tidak dapat dimuat'}, status=400)
            
            # Generate predictions 2024
            monthly_predictions = predictor.predict_2024_monthly(historical_data)
            
            # Clear old predictions
            print("🗑️ Clearing old 2024 predictions...")
            ProfitPrediction.objects.filter(tanggal__year=2024).delete()
            
            # Save to database
            saved_count = 0
            prediction_objects = []
            
            for month_num, month_data in monthly_predictions.items():
                # Buat tanggal untuk setiap hari di bulan tersebut
                year = 2024
                month = month_num
                
                # Tentukan jumlah hari dalam bulan
                if month == 2:  # Februari
                    days_in_month = 29 if (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0) else 28
                elif month in [4, 6, 9, 11]:  # April, Juni, September, November
                    days_in_month = 30
                else:  # Januari, Maret, Mei, Juli, Agustus, Oktober, Desember
                    days_in_month = 31
                
                # Buat prediksi untuk setiap hari
                predictions_to_use = month_data['predictions'][:days_in_month]
                
                for day in range(days_in_month):
                    date = datetime(year, month, day + 1).date()
                    daily_profit = predictions_to_use[day] if day < len(predictions_to_use) else month_data['average_profit']
                    
                    prediction_objects.append(
                        ProfitPrediction(
                            tanggal=date,
                            predicted_profit_juta=float(daily_profit),
                            predicted_profit_rupiah=int(float(daily_profit) * 1000000)
                        )
                    )
                    saved_count += 1
            
            # Bulk create
            ProfitPrediction.objects.bulk_create(prediction_objects)
            
            # Hitung total 2024
            total_2024 = sum(month_data['total_profit'] for month_data in monthly_predictions.values())
            
            print(f"✅ Saved {saved_count} daily predictions for 2024")
            print(f"💰 Total profit 2024: {total_2024:.2f} juta")
            
            return JsonResponse({
                'success': True,
                'message': f'Berhasil generate prediksi 2024 - Total: {total_2024:.2f} juta',
                'total_2024': float(total_2024),
                'months_generated': len(monthly_predictions),
                'days_generated': saved_count
            })
            
        except Exception as e:
            error_msg = f"Error generating 2024 prediction: {str(e)}"
            print(f"❌ {error_msg}")
            import traceback
            print(f"🔍 Stack trace: {traceback.format_exc()}")
            return JsonResponse({'error': error_msg}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

@login_required
def generate_2024_prediction(request):
    """Generate prediksi profit bulanan untuk tahun 2024"""
    print("🔍 DEBUG: Memulai generate_2024_prediction")
    
    if request.method == 'POST':
        try:
            # Load historical data 2022-2023
            excel_path = os.path.join(settings.BASE_DIR, 'profit2022_2024.xlsx')
            print(f"📁 Dataset path: {excel_path}")
            
            if not os.path.exists(excel_path):
                return JsonResponse({'error': 'File data historis tidak ditemukan'}, status=400)
            
            # Load dan preprocess data
            df = pd.read_excel(excel_path)
            df['tanggal'] = pd.to_datetime(df['tanggal'])
            df = df.sort_values('tanggal').reset_index(drop=True)
            
            # Handle missing values
            df['profit'] = df['profit'].replace(0, np.nan)
            df['profit'] = df['profit'].fillna(method='ffill')
            df['profit'] = df['profit'].fillna(method='bfill')
            
            # Simplifikasi data
            df['profit_simplified'] = df['profit'] / 1000000
            historical_data = df['profit_simplified'].values
            
            print(f"📊 Historical data 2022-2023: {len(historical_data)} days")
            print(f"📈 Range: {historical_data.min():.2f} to {historical_data.max():.2f} juta")
            
            # Initialize predictor
            predictor = ProfitPredictor()
            
            if predictor.model is None:
                return JsonResponse({'error': 'Model N-BEATS tidak dapat dimuat'}, status=400)
            
            # Generate predictions 2024
            monthly_predictions = predictor.predict_2024_monthly(historical_data)
            
            # Clear old predictions
            print("🗑️ Clearing old 2024 predictions...")
            ProfitPrediction.objects.filter(tanggal__year=2024).delete()
            
            # Save to database
            saved_count = 0
            prediction_objects = []
            
            for month_num, month_data in monthly_predictions.items():
                # Buat tanggal untuk setiap hari di bulan tersebut
                year = 2024
                month = month_num
                
                # Tentukan jumlah hari dalam bulan
                if month == 2:  # Februari
                    days_in_month = 29 if (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0) else 28
                elif month in [4, 6, 9, 11]:  # April, Juni, September, November
                    days_in_month = 30
                else:  # Januari, Maret, Mei, Juli, Agustus, Oktober, Desember
                    days_in_month = 31
                
                # Buat prediksi untuk setiap hari
                predictions_to_use = month_data['predictions'][:days_in_month]
                
                for day in range(days_in_month):
                    date = datetime(year, month, day + 1).date()
                    daily_profit = predictions_to_use[day] if day < len(predictions_to_use) else month_data['average_profit']
                    
                    prediction_objects.append(
                        ProfitPrediction(
                            tanggal=date,
                            predicted_profit_juta=float(daily_profit),
                            predicted_profit_rupiah=int(float(daily_profit) * 1000000)
                        )
                    )
                    saved_count += 1
            
            # Bulk create
            ProfitPrediction.objects.bulk_create(prediction_objects)
            
            # Hitung total 2024
            total_2024 = sum(month_data['total_profit'] for month_data in monthly_predictions.values())
            
            print(f"✅ Saved {saved_count} daily predictions for 2024")
            print(f"💰 Total profit 2024: {total_2024:.2f} juta")
            
            return JsonResponse({
                'success': True,
                'message': f'Berhasil generate prediksi 2024 - Total: {total_2024:.2f} juta',
                'total_2024': float(total_2024),
                'months_generated': len(monthly_predictions),
                'days_generated': saved_count
            })
            
        except Exception as e:
            error_msg = f"Error generating 2024 prediction: {str(e)}"
            print(f"❌ {error_msg}")
            import traceback
            print(f"🔍 Stack trace: {traceback.format_exc()}")
            return JsonResponse({'error': error_msg}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

@login_required
def monthly_2024_data_api(request):
    """API untuk data prediksi bulanan 2024"""
    try:
        # Ambil semua prediksi 2024
        predictions_2024 = ProfitPrediction.objects.filter(tanggal__year=2024).order_by('tanggal')
        
        # Group by bulan
        monthly_data = {}
        for pred in predictions_2024:
            month_key = pred.tanggal.strftime('%Y-%m')
            if month_key not in monthly_data:
                monthly_data[month_key] = {
                    'nama_bulan': pred.tanggal.strftime('%B'),
                    'tahun': 2024,
                    'daily_predictions': [],
                    'total_profit': 0,
                    'average_profit': 0
                }
            
            monthly_data[month_key]['daily_predictions'].append({
                'tanggal': pred.tanggal.strftime('%Y-%m-%d'),
                'profit_juta': float(pred.predicted_profit_juta)
            })
            monthly_data[month_key]['total_profit'] += float(pred.predicted_profit_juta)
        
        # Hitung rata-rata
        for month_data in monthly_data.values():
            month_data['average_profit'] = month_data['total_profit'] / len(month_data['daily_predictions'])
        
        return JsonResponse({
            'yearly_total': sum(data['total_profit'] for data in monthly_data.values()),
            'monthly_data': monthly_data
        })
        
    except Exception as e:
        print(f"❌ Error in monthly_2024_data_api: {e}")
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def generate_stock_prediction(request):
    """Generate prediksi stok menggunakan Linear Regression dengan evaluasi metrik"""
    print("🔍 DEBUG: Memulai generate_stock_prediction")
    
    if request.method == 'POST':
        try:
            excel_path = os.path.join(settings.BASE_DIR, 'data_stok_preprocessed_3.xlsx')
            
            if not os.path.exists(excel_path):
                return JsonResponse({'error': 'File data stok tidak ditemukan'}, status=400)
            
            # Clear existing predictions
            print("🗑️ Clearing old monthly predictions...")
            MonthlyStockPrediction.objects.all().delete()
            
            # Generate predictions menggunakan approach baru dengan evaluasi
            predictor = MonthlyStockPredictor()
            predictions = predictor.predict_all_stocks(excel_path)
            
            # Save to database - simpan semua data (training + prediksi)
            saved_count = 0
            
            for product_name, prediction_data in predictions.items():
                # Simpan data training (bulan 1-3)
                for training in prediction_data['training_data']:
                    try:
                        first_day = datetime.strptime(training['bulan_actual'], '%B %Y')
                    except:
                        # Fallback jika parsing gagal
                        first_day = datetime.now() - timedelta(days=90 - (training['bulan'] * 30))
                    
                    MonthlyStockPrediction.objects.create(
                        nama_barang=product_name,
                        bulan_prediksi=first_day,
                        predicted_stock=training['actual_stock'],
                        confidence_low=training['confidence_low'],
                        confidence_high=training['confidence_high'],
                        is_training_data=True
                    )
                    saved_count += 1
                
                # Simpan prediksi (bulan 4)
                prediction = prediction_data['prediction']
                try:
                    first_day = datetime.strptime(prediction['bulan_actual'], '%B %Y')
                except:
                    first_day = datetime.now()
                
                MonthlyStockPrediction.objects.create(
                    nama_barang=product_name,
                    bulan_prediksi=first_day,
                    predicted_stock=prediction['predicted_stock'],
                    confidence_low=prediction['confidence_low'],
                    confidence_high=prediction['confidence_high'],
                    is_training_data=False
                )
                saved_count += 1
            
            print(f"✅ Saved {saved_count} records ({len(predictions)} products)")
            
            # Hitung metrik rata-rata
            all_metrics = []
            for p in predictions.values():
                if 'prediction' in p and 'metrics' in p['prediction']:
                    all_metrics.append(p['prediction']['metrics'])
            
            if all_metrics:
                avg_mae = np.mean([m.get('mae', 0) for m in all_metrics])
                avg_r2 = np.mean([m.get('r2', 0) for m in all_metrics])
            else:
                avg_mae = 0
                avg_r2 = 0
            
            return JsonResponse({
                'success': True,
                'message': f'Berhasil generate {len(predictions)} prediksi produk dengan Linear Regression',
                'products_processed': len(predictions),
                'total_records': saved_count,
                'average_mae': round(avg_mae, 3),
                'average_r2': round(avg_r2, 3)
            })
            
        except Exception as e:
            error_msg = f"Error generating prediction: {str(e)}"
            print(f"❌ {error_msg}")
            import traceback
            print(f"🔍 Stack trace: {traceback.format_exc()}")
            return JsonResponse({'error': error_msg}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

@login_required
def stock_data_api(request):
    """API untuk data prediksi stok - tampilkan 3 bulan + 1 bulan prediksi"""
    product_name = request.GET.get('product_name')
    
    print(f"🔍 DEBUG stock_data_api: product_name = '{product_name}'")
    
    if not product_name:
        return JsonResponse({'error': 'Product name required'}, status=400)
    
    try:
        # Cari semua data untuk produk ini
        all_predictions = MonthlyStockPrediction.objects.filter(
            nama_barang=product_name
        ).order_by('bulan_prediksi')
        
        print(f"📊 Found {len(all_predictions)} total predictions for '{product_name}'")
        
        if len(all_predictions) < 4:
            return JsonResponse({
                'error': f'Data tidak cukup untuk {product_name}. Butuh minimal 4 bulan data.',
                'available_products': list(MonthlyStockPrediction.objects.values_list(
                    'nama_barang', flat=True
                ).distinct())
            }, status=404)
        
        # Ambil 3 bulan data training dan 1 bulan prediksi
        training_data = all_predictions.filter(is_training_data=True).order_by('bulan_prediksi')[:3]
        prediction_data = all_predictions.filter(is_training_data=False).order_by('bulan_prediksi').first()
        
        if len(training_data) < 3 or not prediction_data:
            return JsonResponse({
                'error': f'Data training atau prediksi tidak lengkap untuk {product_name}'
            }, status=404)
        
        # Format response
        data = {
            'product_name': product_name,
            'training_data': [],
            'prediction': {}
        }
        
        # Format training data (3 bulan pertama)
        bulan_names = ['Bulan 1', 'Bulan 2', 'Bulan 3']
        
        for i, pred in enumerate(training_data):
            data['training_data'].append({
                'bulan': bulan_names[i],
                'actual_stock': pred.predicted_stock,  # Ini adalah data aktual
                'confidence_low': pred.confidence_low,
                'confidence_high': pred.confidence_high,
            })
        
        # Format prediction data (bulan ke-4)
        data['prediction'] = {
            'bulan': 'Bulan 4 (Prediksi)',
            'predicted_stock': prediction_data.predicted_stock,  # Ini adalah hasil prediksi
            'confidence_low': prediction_data.confidence_low,
            'confidence_high': prediction_data.confidence_high,
        }
        
        print(f"✅ Returning data: {len(data['training_data'])} training + 1 prediction")
        print(f"📊 Training data: {[t['actual_stock'] for t in data['training_data']]}")
        print(f"🎯 Prediction: {data['prediction']['predicted_stock']}")
        
        return JsonResponse(data)
        
    except Exception as e:
        print(f"❌ Error in stock_data_api: {e}")
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def prediction_settings(request):
    """Halaman settings model"""
    try:
        config = ModelConfig.objects.filter(is_active=True).first()
        
        if request.method == 'POST':
            lookback = request.POST.get('lookback_days', 60)
            forecast_horizon = request.POST.get('forecast_horizon', 30)
            
            if config:
                config.lookback_days = lookback
                config.forecast_horizon = forecast_horizon
                config.save()
            else:
                ModelConfig.objects.create(
                    lookback_days=lookback,
                    forecast_horizon=forecast_horizon,
                    is_active=True
                )
            
            messages.success(request, 'Settings berhasil disimpan')
            return redirect('prediction:settings')
        
        context = {
            'config': config or ModelConfig(is_active=True, lookback_days=60, forecast_horizon=30)
        }
        return render(request, 'prediction/settings.html', context)
        
    except Exception as e:
        print(f"❌ Error in prediction_settings: {e}")
        messages.error(request, f'Error loading settings: {e}')
        return redirect('prediction:dashboard')