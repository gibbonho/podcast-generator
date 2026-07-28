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

## 部署
本仓库可直接部署到 **Hugging Face Spaces**（推荐，免费、无需信用卡）：
1. 在 HF 新建一个 Space，SDK 选 **Gradio**
2. 把本仓库文件（`app.py` / `requirements.txt` / `README.md`）上传或 Git 推送过去
3. 等待构建完成，即可获得公开访问链接

也可部署到 Render / Railway / 任意支持 Python 的云平台（读取 `$PORT` 环境变量）。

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
