# movie_agent：电影剪辑解说 Agent（低成本/CPU友好/FFmpeg输出）

## 功能
输入一部电影（mp4/mkv）+ 可选字幕（srt/ass），自动生成：
- 分段 scenes.json（带时间码、摘要、重要性）
- 分集规划 episode_plan.json（按目标单集时长或集数）
- 每集解说稿 narration.json（按scene对齐）
- 每集配音 wav（Piper，离线）
- 每集粗剪成片 mp4（FFmpeg，原片画面为主 + 旁白覆盖 + 原声降低）

## 依赖
### 必装
- Python 3.10+
- FFmpeg（命令行可用：ffmpeg -version）
- Piper TTS（离线 TTS，可选：如果你只想先出脚本可不装）
- （可选）faster-whisper：无字幕时转写用（CPU可跑但慢）

### 安装 Python 依赖
```bash
pip install -r requirements.txt