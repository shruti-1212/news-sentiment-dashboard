"""
Simple setup script for News Sentiment Dashboard
"""
import subprocess
import sys
import os

def install_dependencies():
    """Install required Python packages"""
    print("📦 Installing dependencies...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def create_env_file():
    """Create .env file from template"""
    if os.path.exists('.env'):
        print("✅ .env file already exists")
        return True
    
    if os.path.exists('env.example'):
        try:
            with open('env.example', 'r') as src:
                content = src.read()
            with open('.env', 'w') as dst:
                dst.write(content)
            print("✅ .env file created from template")
            print("⚠️  Please edit .env file with your API keys and AWS credentials")
            return True
        except Exception as e:
            print(f"❌ Failed to create .env file: {e}")
            return False
    return False

def main():
    """Main setup function"""
    print("🚀 News Sentiment Dashboard Setup")
    print("=" * 40)
    
    success = True
    success &= install_dependencies()
    success &= create_env_file()
    
    if success:
        print("\n🎉 Setup completed successfully!")
        print("\nNext steps:")
        print("1. Edit .env file with your API keys and AWS credentials")
        print("2. Run 'python aws_setup.py' to create AWS resources")
        print("3. Run 'python deploy.py' to deploy the application")
        print("4. Run 'python news_collector.py' to start collecting news")
    else:
        print("\n⚠️  Setup completed with issues")
    
    return success

if __name__ == "__main__":
    main()
