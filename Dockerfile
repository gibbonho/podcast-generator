FROM python:3.13-slim

WORKDIR /app

# 复制并安装 Python 依赖
# imageio-ffmpeg 会自带静态 ffmpeg 二进制，无需在系统层安装 ffmpeg
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 平台要求服务监听 7860 端口（app.py 已读取 $PORT，默认 7860）
EXPOSE 7860

CMD ["python", "app.py"]
