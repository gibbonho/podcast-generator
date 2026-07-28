#!/usr/bin/env python3
"""
播客生成器 - 网页部署版 (Web / GitHub-ready build)
- 通过 imageio_ffmpeg 捆绑静态 ffmpeg,托管平台无需预装 ffmpeg/ffprobe
- 音频时长由 ffmpeg 解析得到,不再依赖独立的 ffprobe
- 监听端口读取环境变量 $PORT(Hugging Face Spaces 固定 7860;Render/Railway 自动注入)
- 无密钥、无需数据库,edge-tts 为免费公共服务
"""
import os
import sys
import re
import asyncio
import subprocess
import gradio as gr

import edge_tts

# ---------------------------------------------------------------------------
# 解析 ffmpeg 可执行文件路径(优先使用捆绑的静态二进制)
# ---------------------------------------------------------------------------
def _resolve_ffmpeg():
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        try:
            os.chmod(exe, 0o755)
        except Exception:
            pass
        return exe
    except Exception:
        return "ffmpeg"  # 回退到系统 PATH 中的 ffmpeg


FFMPEG = _resolve_ffmpeg()

# 输出目录:放在应用同级 output/ 下,便携且易找
if getattr(sys, "frozen", False):
    BASE = os.path.dirname(sys.executable)
else:
    BASE = os.path.dirname(os.path.abspath(__file__))

OUTPUT_DIR = os.path.join(BASE, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

CHINESE_VOICES = [
    ("晓萱 - 年轻女声", "zh-CN-XiaoxiaoNeural"),
    ("晓依 - 活泼女声", "zh-CN-XiaoyiNeural"),
    ("云健 - 成熟男声", "zh-CN-YunjianNeural"),
    ("云溪 - 沉稳男声", "zh-CN-YunxiNeural"),
    ("云夏 - 温暖男声", "zh-CN-YunxiaNeural"),
    ("云阳 - 磁性男声", "zh-CN-YunyangNeural"),
]


async def text_to_speech(text, voice, rate):
    communicate = edge_tts.Communicate(text, voice, rate=rate)
    temp_file = f"/tmp/tts_temp_{os.urandom(8).hex()}.wav"
    await communicate.save(temp_file)

    duration = get_audio_duration(temp_file)
    return temp_file, duration


def get_audio_duration(file_path):
    """用捆绑的 ffmpeg 解析时长(替代 ffprobe)。"""
    try:
        result = subprocess.run(
            [FFMPEG, "-hide_banner", "-i", file_path],
            capture_output=True, text=True,
        )
        m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", result.stderr or "")
        if m:
            h, mi, s = map(float, m.groups())
            return h * 3600 + mi * 60 + s
        return 0.0
    except Exception:
        return 0.0


def concatenate_audio_files(audio_files, output_path):
    if not audio_files:
        return None

    concat_list = "/tmp/audio_concat_list.txt"
    with open(concat_list, "w") as f:
        for audio_file in audio_files:
            f.write(f"file '{os.path.abspath(audio_file)}'\n")

    cmd = [
        FFMPEG, "-f", "concat", "-safe", "0",
        "-i", concat_list,
        "-c", "copy",
        output_path,
    ]

    try:
        subprocess.run(cmd, check=True, capture_output=True)
        os.remove(concat_list)
        duration = get_audio_duration(output_path)
        return duration
    except Exception as e:
        print(f"Failed to concatenate audio: {e}")
        return None


def split_text_to_dialogue(text, voice1, voice2, rate1, rate2):
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]

    dialogues = []
    current_speaker = 0

    for para in paragraphs:
        content = para
        speaker = voice1
        rate = rate1

        if para.startswith("【") and "】" in para:
            role_end = para.index("】")
            role = para[1:role_end].strip()
            content = para[role_end + 1:].strip()
            if role == "男" or role == "男声" or role == "主持人2":
                speaker = voice2
                rate = rate2
            else:
                speaker = voice1
                rate = rate1
        else:
            speaker = voice1 if current_speaker % 2 == 0 else voice2
            rate = rate1 if current_speaker % 2 == 0 else rate2
            current_speaker += 1

        if content:
            dialogues.append({
                "speaker": speaker,
                "rate": rate,
                "text": content,
            })

    return dialogues


def generate_podcast(text_content, voice1, voice2, rate1, rate2, output_format="wav", progress=gr.Progress()):
    if isinstance(voice1, tuple):
        voice1 = voice1[1]
    if isinstance(voice2, tuple):
        voice2 = voice2[1]

    progress(0, desc="开始生成播客...")

    rate1_str = f"+{rate1}%" if rate1 >= 0 else f"{rate1}%"
    rate2_str = f"+{rate2}%" if rate2 >= 0 else f"{rate2}%"

    dialogues = split_text_to_dialogue(text_content, voice1, voice2, rate1_str, rate2_str)

    if not dialogues:
        return None, "❌ 没有有效的对话内容"

    progress(0.1, desc=f"共有 {len(dialogues)} 个对话片段...")

    temp_files = []
    total_duration = 0

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    for i, dialogue in enumerate(dialogues, 1):
        progress(0.1 + 0.7 * (i / len(dialogues)), desc=f"[{i}/{len(dialogues)}] 正在生成音频...")

        try:
            temp_file, duration = loop.run_until_complete(
                text_to_speech(dialogue["text"], dialogue["speaker"], dialogue["rate"])
            )
            if duration > 0:
                temp_files.append(temp_file)
                total_duration += duration
        except Exception as e:
            print(f"Failed to generate audio for segment {i}: {e}")

    loop.close()

    if not temp_files:
        return None, "❌ 未能生成任何音频"

    progress(0.85, desc="合并音频文件...")

    temp_wav = os.path.join(OUTPUT_DIR, f"podcast_{os.urandom(8).hex()}_temp.wav")
    merged_duration = concatenate_audio_files(temp_files, temp_wav)

    for f in temp_files:
        os.remove(f)

    if merged_duration is None:
        return None, "❌ 合并音频失败"

    output_file = temp_wav
    if output_format.lower() == "mp3":
        progress(0.9, desc="转换为 MP3 格式...")
        output_file = temp_wav.replace("_temp.wav", ".mp3")
        try:
            subprocess.run(
                [FFMPEG, "-i", temp_wav, "-acodec", "libmp3lame", "-q:a", "2", output_file],
                check=True, capture_output=True,
            )
            os.remove(temp_wav)
        except Exception as e:
            print(f"Failed to convert to MP3: {e}")
            output_file = temp_wav

    progress(0.95, desc="完成！")

    return output_file, f"✅ 播客生成成功！\n总时长: {merged_duration:.2f}秒\n对话片段: {len(dialogues)}个"


def process_file(file):
    if file is None:
        return ""
    try:
        with open(file.name, "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""


def main():
    with gr.Blocks(title="播客生成器") as demo:
        gr.Markdown("# 🎙️ 播客生成器")
        gr.Markdown("输入文字内容或上传文件，选择语音和语速，生成双人对播播客")

        with gr.Row():
            with gr.Column(scale=1):
                voice1 = gr.Dropdown(
                    choices=CHINESE_VOICES,
                    value="zh-CN-XiaoyiNeural",
                    label="说话人1 (女声)",
                    interactive=True,
                )
                rate1 = gr.Slider(
                    minimum=-30, maximum=50, value=0, step=5,
                    label="语速1 (%)",
                    info="负值减慢，正值加快",
                )

            with gr.Column(scale=1):
                voice2 = gr.Dropdown(
                    choices=CHINESE_VOICES,
                    value="zh-CN-YunjianNeural",
                    label="说话人2 (男声)",
                    interactive=True,
                )
                rate2 = gr.Slider(
                    minimum=-30, maximum=50, value=-10, step=5,
                    label="语速2 (%)",
                    info="负值减慢，正值加快",
                )

        with gr.Row():
            output_format = gr.Dropdown(
                choices=[("WAV", "wav"), ("MP3", "mp3")],
                value="wav",
                label="输出格式",
                interactive=True,
            )

        with gr.Row():
            with gr.Column(scale=2):
                text_input = gr.Textbox(
                    lines=15,
                    label="输入内容",
                    placeholder="请输入播客内容，每行一段，系统会自动分配对话角色。\n\n也可以使用格式：【男】内容\n【女】内容\n来自定义角色。",
                    interactive=True,
                )

            with gr.Column(scale=1):
                file_input = gr.File(
                    label="上传文件 (.txt)",
                    file_types=[".txt"],
                    interactive=True,
                )
                gr.Markdown("**提示:**\n- 每行一段自动交替对话\n- 使用【男】【女】标签指定角色\n- 支持中文标点：。！？；")

        with gr.Row():
            generate_btn = gr.Button("🎬 生成播客", variant="primary", size="lg")

        with gr.Row():
            audio_output = gr.Audio(label="生成的播客", type="filepath")

        status_output = gr.Textbox(label="状态", interactive=False)

        file_input.change(
            fn=process_file,
            inputs=[file_input],
            outputs=[text_input],
        )

        generate_btn.click(
            fn=generate_podcast,
            inputs=[text_input, voice1, voice2, rate1, rate2, output_format],
            outputs=[audio_output, status_output],
            concurrency_limit=1,
        )

    # 部署适配:端口读 $PORT(HF Spaces 为 7860;Render/Railway 自动注入);
    # 默认不在服务端弹浏览器(无头环境),本地调试可设 GRADIO_INBROWSER=1。
    port = int(os.environ.get("PORT", 7860))
    demo.launch(
        server_name="0.0.0.0",
        server_port=port,
        share=False,
        inbrowser=os.environ.get("GRADIO_INBROWSER", "0") == "1",
        allowed_paths=[OUTPUT_DIR],
        theme=gr.themes.Soft(),
    )


if __name__ == "__main__":
    main()
