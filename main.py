import subprocess
import sys

if __name__ == "__main__":
    print("Iniciando JARVIS Web Server...")
    subprocess.run([sys.executable, "server.py"])