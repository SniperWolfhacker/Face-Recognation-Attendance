import os
import sys
import subprocess
import platform
import shutil

def print_step(step):
    print(f"\n🔵 {step}...")

def print_success(msg):
    print(f"✅ {msg}")

def print_error(msg):
    print(f"❌ {msg}")

def install_python_requirements():
    print_step("Checking Python Dependencies")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print_success("Python dependencies installed.")
    except subprocess.CalledProcessError:
        print_error("Failed to install Python dependencies. Please check your internet connection.")
        sys.exit(1)

def is_mongo_installed():
    return shutil.which("mongod") is not None

def install_mongodb():
    print_step("Checking MongoDB")
    
    if is_mongo_installed():
        print_success("MongoDB is already installed.")
        return

    print("⚠️ MongoDB not found. Attempting automatic installation...")
    system = platform.system()

    if system == "Windows":
        # Try using Winget (Windows Package Manager)
        if shutil.which("winget"):
            print("📦 Found Winget. Installing MongoDB...")
            try:
                # Install MongoDB Compass (includes Server usually) or just Server
                subprocess.check_call(["winget", "install", "MongoDB.Server"])
                print_success("MongoDB installed via Winget. Please restart your terminal!")
            except subprocess.CalledProcessError:
                print_error("Winget failed. Please install MongoDB manually from: https://www.mongodb.com/try/download/community")
        else:
            print_error("Winget not found. Please install MongoDB manually from: https://www.mongodb.com/try/download/community")

    elif system == "Darwin": # macOS
        if shutil.which("brew"):
            print("🍺 Found Homebrew. Installing MongoDB...")
            try:
                subprocess.check_call(["brew", "tap", "mongodb/brew"])
                subprocess.check_call(["brew", "install", "mongodb-community"])
                # Start service
                subprocess.check_call(["brew", "services", "start", "mongodb/brew/mongodb-community"])
                print_success("MongoDB installed and started.")
            except subprocess.CalledProcessError:
                print_error("Homebrew failed. Please install manually.")
        else:
            print_error("Homebrew not found. Install Docker or MongoDB manually.")
            
    else:
        print_error(f"Automatic installation not supported on {system}. Please install MongoDB manually.")

def download_models():
    print_step("Downloading AI Models (InsightFace)")
    print("⏳ This may take a while (approx 300MB)...")
    try:
        # Run a one-liner to trigger the download
        cmd = [
            sys.executable, "-c", 
            "import insightface; app=insightface.app.FaceAnalysis(name='buffalo_l'); app.prepare(ctx_id=0, det_size=(640,640)); print('✅ Models Cached.')"
        ]
        subprocess.check_call(cmd)
        print_success("AI Models are ready.")
    except Exception as e:
        print_error(f"Failed to download models: {e}")
        print("The app will attempt to download them again on first launch.")

def main():
    print("🚀 Starting Face Attendance System Setup\n")
    
    # 1. Install pip requirements
    install_python_requirements()
    
    # 2. Check/Install MongoDB
    install_mongodb()

    # 3. Download AI Models
    download_models()
    
    print("\n✨ Setup Complete!")
    print("👉 You can now run the system using: python run.py")

if __name__ == "__main__":
    main()
