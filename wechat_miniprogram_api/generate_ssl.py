"""
生成自签名 SSL 证书（仅用于本地测试）
强制使用 Git 自带的 OpenSSL，彻底解决 Windows 配置文件问题
"""
import os
import subprocess
import sys


def generate_self_signed_cert():
    """使用 Git 自带的 OpenSSL 生成自签名证书"""
    ssl_dir = "ssl"
    os.makedirs(ssl_dir, exist_ok=True)
    
    key_file = os.path.join(ssl_dir, "key.pem")
    cert_file = os.path.join(ssl_dir, "cert.pem")
    
    # 如果证书已存在，直接返回
    if os.path.exists(key_file) and os.path.exists(cert_file):
        print("证书已存在，跳过生成")
        return key_file, cert_file
    
    # ========== 关键修改：指定 Git 自带的 openssl.exe 路径 ==========
    # Git 默认安装路径（如果你的 Git 装在其他盘，自行修改）
    git_openssl_path = "C:\\Program Files\\Git\\usr\\bin\\openssl.exe"
    
    # 检查 Git 的 openssl 是否存在
    if not os.path.exists(git_openssl_path):
        git_openssl_path = "D:\\develop\\Git\\usr\\bin\\openssl.exe"  # 32位 Git 路径
        if not os.path.exists(git_openssl_path):
            print("错误: 未找到 Git 自带的 OpenSSL！")
            print("请先安装 Git for Windows: https://git-scm.com/download/win")
            sys.exit(1)
    
    # 构建命令（使用 Git 自带的 openssl，无需手动指定配置文件）
    cmd = [
        git_openssl_path,  # 用 Git 的 openssl 替代系统的 openssl
        "req", "-x509", "-newkey", "rsa:4096",
        "-keyout", key_file,
        "-out", cert_file,
        "-days", "365",
        "-nodes",
        "-subj", "/CN=localhost"
    ]
    
    try:
        # 执行命令
        result = subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8"
        )
        print(f"✅ 证书生成成功！")
        print(f"私钥路径: {os.path.abspath(key_file)}")
        print(f"证书路径: {os.path.abspath(cert_file)}")
        return key_file, cert_file
    except subprocess.CalledProcessError as e:
        print(f"❌ 生成证书失败: {e}")
        print(f"错误详情: {e.stderr}")
        sys.exit(1)


if __name__ == "__main__":
    generate_self_signed_cert()
    print("\n📖 使用方法:")
    print("1. 在 .env 文件中添加:")
    print("   SSL_KEYFILE=./ssl/key.pem")
    print("   SSL_CERTFILE=./ssl/cert.pem")
    print("2. 运行 python main.py")
    print("3. 访问 https://localhost:8000")