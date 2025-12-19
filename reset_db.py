import os
import sys
import subprocess

def reset_database():
    print("🔄 Resetting database...")
    
    try:
        # Hapus database file
        if os.path.exists('db.sqlite3'):
            os.remove('db.sqlite3')
            print("✅ db.sqlite3 dihapus")
        
        # Hapus migrations (kecuali __init__.py)
        for root, dirs, files in os.walk('.'):
            if 'migrations' in root:
                for file in files:
                    if file.endswith('.py') and file != '__init__.py':
                        file_path = os.path.join(root, file)
                        os.remove(file_path)
                        print(f"✅ Menghapus {file_path}")
        
        # Hapus pycache
        for root, dirs, files in os.walk('.'):
            if '__pycache__' in root:
                for file in files:
                    file_path = os.path.join(root, file)
                    os.remove(file_path)
                print(f"✅ Membersihkan {root}")
        
        # Buat migrations dan migrate
        print("🔄 Membuat migrations...")
        subprocess.run([sys.executable, 'manage.py', 'makemigrations'], check=True)
        
        print("🔄 Running migrate...")
        subprocess.run([sys.executable, 'manage.py', 'migrate'], check=True)
        
        print("🎉 Database berhasil direset!")
        
        # Tanya mau buat superuser?
        create_superuser = input("Buat superuser? (y/N): ")
        if create_superuser.lower() == 'y':
            subprocess.run([sys.executable, 'manage.py', 'createsuperuser'])
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    reset_database()