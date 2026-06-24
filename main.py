import os
import sys
import subprocess


PROJECT_PYTHON = r"D:\Miniconda3\envs\security\python.exe"


def check_python_deps():
    try:
        import fastapi
        import uvicorn
        import sqlalchemy
        import pymysql
        import httpx
        import multipart
        import tensorflow
        import transformers
        return True
    except ImportError as e:
        print(f"缺少Python依赖: {e}")
        return False


def install_python_deps():
    print("正在安装Python依赖...")
    req_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "requirements.txt")
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", req_file],
        shell=True
    )
    return result.returncode == 0


def start_server():
    print("\n" + "=" * 50)
    print("  气象谣言识别系统 启动中...")
    print("=" * 50 + "\n")

    base_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(base_dir)

    use_project_env = os.path.isfile(PROJECT_PYTHON)

    if use_project_env:
        print(f"使用项目环境: {PROJECT_PYTHON}")
        print("正在启动服务器...")
        print("请在浏览器中访问: http://localhost:8000")
        print("按 Ctrl+C 停止服务器\n")
        subprocess.run([
            PROJECT_PYTHON, "-m", "uvicorn",
            "app:app", "--host", "0.0.0.0", "--port", "8000"
        ])
    else:
        if not check_python_deps():
            print("正在自动安装缺失的依赖...")
            if not install_python_deps():
                print("依赖安装失败，请手动运行: pip install -r requirements.txt")
                sys.exit(1)

        print("正在启动服务器...")
        print("请在浏览器中访问: http://localhost:8000")
        print("按 Ctrl+C 停止服务器\n")

        import uvicorn
        uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=False)


if __name__ == "__main__":
    start_server()
