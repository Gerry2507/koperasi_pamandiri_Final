# fix_numpy_issue.py
import subprocess
import sys

def reinstall_packages():
    """Reinstall PyTorch dan NumPy untuk fix konflik"""
    packages = ['numpy', 'torch']
    
    for package in packages:
        print(f"🔄 Reinstalling {package}...")
        subprocess.check_call([sys.executable, "-m", "pip", "uninstall", "-y", package])
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
    
    print("✅ Reinstallation completed")

def test_imports():
    """Test semua imports"""
    try:
        import numpy as np
        import torch
        print(f"✅ NumPy: {np.__version__}")
        print(f"✅ PyTorch: {torch.__version__}")
        
        # Test numpy operations
        arr = np.array([1, 2, 3])
        result = arr * 2
        print(f"✅ NumPy operations: {result}")
        
        # Test torch to numpy conversion
        tensor = torch.tensor([1.0, 2.0, 3.0])
        numpy_arr = tensor.numpy()
        print(f"✅ Torch to NumPy: {numpy_arr}")
        
        return True
    except Exception as e:
        print(f"❌ Import test failed: {e}")
        return False

if __name__ == "__main__":
    print("🔧 Fixing NumPy/PyTorch compatibility...")
    reinstall_packages()
    print("\n🧪 Testing imports...")
    test_imports()