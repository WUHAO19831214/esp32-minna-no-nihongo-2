# 大家的日语初级 2 · ESP32 随身学习终端

这是《大家的日语 初级 2（第二版）》的**独立应用**，只包含第 26～50 课，不包含第一册，也不提供双册切换。网页、ESP32 界面和音轨标题均明确标注“初级 2”。

## 功能

- **词句闪卡**：每课单词、假名、中文释义、核心文型和教材例句；支持分类、翻面、日语朗读。
- **离线练习**：原句填空、改错、中译日、教材复习；题目保留课次、教材来源和稳定题目 ID。
- **225 首离线音轨**：喜马拉雅专辑 `67844970`《大家的日语初级2(第二版听力练习)》，第 26～50 课各 9 首，覆盖单词、文型、例文、会话、练习 A/B/C 和问题。
- **AB 复读**：网页可选课、试听和设置 A/B 循环；ESP32 支持触屏及右侧机械键打点、微调和循环。
- **25 课 ESP32 离线包**：`app/lessons/L26.json`～`L50.json`，切课后同时更新词句、题目和音轨。
- **独立学情档案**：默认使用 `minna2_default_student`，不混入第一册练习统计。
- **音频输出**：ESP32 机身喇叭、蓝牙音频及 HomePod／AirPlay。
- **完全独立标识**：设备应用 ID／目录为 `minna_nihongo_2`／`/apps/minna_nihongo_2`，Lua 路由为 `/api/lua/minna_nihongo_2/*`，后台服务为 `com.wuhao.esp-minna-nihongo-2`，ESP32 控制台端口为 `7866`；均不占用第一册标识。
- **安全共存**：后台不会抢占 ESP32 屏幕；上传、部署和激活只能显式执行。详见 `AGENTS.md`。

## 内容状态

主教材、学习辅导用书和标准习题集已完成本地扫描 OCR，并保留逐页缓存及 PDF 页码。第二册词句初稿由“教材 OCR＋第二版词表＋本机模型”生成；例句必须能在文型、例文或会话核心页找到 OCR 依据，训练候选保持 `pending`，不会自动用于 ANN 训练。

**OCR 和模型初稿不等于全书人工校勘。** 发布教学结论前仍应抽查词汇释义、汉字、文型和中文翻译。每课的原始 OCR、模型草稿及被过滤例句保存在配套项目的 `data/imports/minna2/`（本机缓存，不进入公开提交）。

音频验收脚本会逐首完整解码，并验证 AB 切片：

```bash
python3 scripts/validate_minna2_audio.py
```

报告写入 `evidence/audio-validation-minna2.json`。

## 目录

```text
.
├── app/
│   ├── assets/                 # 中日文 DFN1 字库
│   ├── lessons/                # L26.json～L50.json
│   └── scripts/                # Lua 状态机、渲染、接收器及安全交接
├── audio/minna_no_nihongo_2/
│   ├── manifest.json           # 225 首原始音轨 ID、课次和时长
│   └── lesson_026/ ...         # 本地 MP3，不进入 Git
├── host/
│   ├── bridge.py               # 网页控制台及可选 ESP32 桥接
│   ├── curriculum.py           # 独立第二册课次范围 26～50
│   ├── dataset.py              # 教材、题库和学情数据
│   ├── audio_engine.py         # 音频目录、AB 切片和 TTS
│   └── device.py               # 显式上传、部署及设备交接
├── scripts/
│   ├── build_grounded_lessons.py
│   ├── download_ximalaya_audio.py
│   └── validate_minna2_audio.py
└── tests/                      # Lua、题库、音频路由和共存模拟测试
```

配套教材项目位于相邻目录 `local-teaching-agent`；也可用环境变量 `MINNA_AGENT_ROOT` 指定其绝对路径。

## 在新 Mac 上运行网页复读台

```bash
git clone https://github.com/WUHAO19831214/esp32-minna-no-nihongo-2.git
git clone https://github.com/WUHAO19831214/local-teaching-agent.git
cd esp32-minna-no-nihongo-coach

cp bridge.example.json bridge.local.json
cp app/config.example.json app/config.json
# 生成新 token 并填入两个本地配置；网页模式不连接真实设备。

# 若尚未复制离线音频，可重新下载 225 首：
python3 scripts/download_ximalaya_audio.py

npm run dev -- --host 127.0.0.1 --port 7100
```

打开 `http://127.0.0.1:7100/`。`--web-only` 会隐藏并拒绝硬件、蓝牙和 AirPlay 操作，只允许本地选课与网页试听；后台不会发现或上传 ESP32。

## 重建第二册离线包

先在配套项目生成或复核第 26～50 课结构化内容，再执行：

```bash
python3 scripts/build_grounded_lessons.py
```

公开发布不含个人学情的题包：

```bash
python3 scripts/build_grounded_lessons.py --public-output /path/to/public-lessons
```

该命令只写本地文件，不连接 ESP32。不要提交令牌、学生记录、OCR 大文件、MP3 或运行时缓存。

## 无真机回归测试

```bash
python3 -m venv .venv
.venv/bin/python -m pip install lupa pillow
.venv/bin/python tests/coexistence_check.py
.venv/bin/python tests/test_airplay.py
.venv/bin/python tests/test_grounded_quiz.py
.venv/bin/python tests/web_ui_check.py
.venv/bin/python tests/web_server_check.py
.venv/bin/python tests/grounded_ui_check.py
.venv/bin/python tests/tts_check.py
.venv/bin/python tests/check.py
```

这些测试使用模拟设备或本地 Lua 运行时，不会操作真实 ESP32，也不会停用其他项目的 Mac 服务。网页逻辑检查额外调用本机 `node`，不会启动或遗留网页服务。

## 真机操作

真机上传和激活不属于网页预览或自动测试。确需操作时，先阅读 `AGENTS.md`，再显式执行相应命令；不得停用 Mini／Air／番茄钟的服务、文件或配对，也不得在后台抢屏。

## 2026-12-14 Mac mini M4 与 ESP32 真机部署验收

- 设备 `/apps/minna_nihongo_2` 独立部署 **42 个包文件**并逐字节校验通过（含第 26～50 课离线包、三大字库、7 个 Lua 脚本与音频种子），与第一册 `/apps/minna_nihongo`（端口 `7865`）及 AI 状态牌等服务完全隔离。
- 桌面图标「大家的日语初级二」发布成功，`minna_nihongo_2_receiver` 与 `minna_nihongo_2_ui` 仅占用 **2/4** Lua 槽位；ESP32 真机实测朗读课文与 AB 复读按序切换两节课均正常。
- `host/device.py` 增加首次安装判断、限速流式上传（`_paced_upload`）与回读重试；`host/service.py` 与 `启动大家的日语ESP32.command` 已适配外挂 SSD 运行环境（独立控制台监听 `http://127.0.0.1:7866/`）。
