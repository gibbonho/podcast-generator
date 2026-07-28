---
title: 播客生成器
emoji: "🎙️"
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 6.19.0
app_file: app.py
pinned: false
---

# 🎙️ 播客生成器 (Podcast Generator)

输入文字内容，自动生成双人对播的中文播客音频（基于微软 edge-tts 免费语音服务）。

## 功能
- 支持多种中文语音（女声 / 男声）与自定义语速
- 每行一段自动交替对话；也可用 `【男】` / `【女】` 标签指定角色
- 输出 WAV 或 MP3
- 浏览器内试听与下载

## 部署（国内可访问方案）

> ⚠️ Hugging Face Spaces 在国内无法访问，请改用下面任意一种**国内可直连**的方案。

### 方案 A：魔搭 ModelScope 创空间（推荐，免费、国内直连）
1. 打开 https://modelscope.cn/studios → 点「我要创建」
2. SDK 类型选 **Gradio**，云资源选 **CPU basic（免费）**，可见性选「公开」
3. 上传本仓库文件：`app.py` / `requirements.txt` / `README.md`（直接把这三个文件拖进上传区即可）
4. 等待构建完成，即可获得国内可直连的公开链接（形如 `https://modelscope.cn/studios/<用户名>/<空间名>`）
5. 后续更新：把改动 `git push` 到 GitHub，再到创空间重新部署即可

### 方案 B：Sealos 国内集群（Docker 镜像，自动域名 + HTTPS）
1. 打开 https://cloud.sealos.top 注册并进入「应用管理」
2. 新建应用 → 部署方式选「Docker 镜像」→ 镜像地址填你构建并推送到镜像仓库的地址（如阿里云 ACR / Docker Hub）
3. 端口填 **7860**，实例规格 1C1G 即可
4. 创建后 Sealos 自动分配 `*.sealos.run` 公开域名并开启 HTTPS

### 方案 C：腾讯云 / 阿里云轻量应用服务器（最稳、最可控，需付费）
- 购买一台轻量服务器（2C2G 约 ¥40–60/月）
- `git clone` 本仓库后 `docker compose up -d`（或 `pip install -r requirements.txt && python app.py`）
- 在防火墙/安全组放行 **7860** 端口，即可用公网 IP 访问

> 也可用 Render / Railway（海外平台，国内访问可能较慢或不稳定，仅作备选）。

## 容器化（Docker）
```bash
docker build -t podcast-generator .
docker run -p 7860:7860 podcast-generator
# 浏览器打开 http://localhost:7860
```

## 本地运行
```bash
pip install -r requirements.txt
python app.py
# 打开 http://localhost:7860
```

## 说明
- 运行时需要联网（edge-tts 调用微软语音服务）。
- ffmpeg 通过 `imageio-ffmpeg` 随包安装，无需在系统中单独安装。
- 无密钥、无需数据库。
