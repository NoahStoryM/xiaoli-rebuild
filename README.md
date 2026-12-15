# Xiaoli Rebuild：公开首版预览

这里演示一条不需要建模经验的流程：**动作描述 → 一小份 JSON → 独立的 Blender 工程和预览**。内置角色是用几何体生成的原创方块机器人，不是小黎，也没有使用旧模型、贴图、骨骼、测量数据或成图。

## 本地跑一次

准备 Python 3.11+ 和 Blender 4.3.2。无需额外 Python 包、账号、API 密钥或联网。在本目录运行：

```sh
python3 demo.py --output out-demo
```

如果 Blender 不在 PATH，加上 `--blender "/你的路径/blender"`。输出目录必须是新的或空的，失败重试换一个目录。

- `out-demo/demo.blend`：可以单独打开的工程，时间轴 0–48 帧。
- `out-demo/preview.png`：动作中点。打开工程后按空格可播放。
- `out-demo/check.json`：重开检查结果，包含帧数、首尾归位与外部素材检查。失败时先看终端，再看输出目录的日志。

当前实测环境是 Linux；未验证原生 Windows 或其他 Blender 版本。Windows 用户可尝试用 `py -3.11` 代替 `python3`，并给出 Blender 4.3.2 的 `blender.exe` 路径，但请不要把这视为已通过验收。

## 不会写 JSON？直接把这个交给 AI

把本目录交给一个能运行本地命令的 AI，再发这段话：

> 读 README 和 `examples/wave.json`。做个两秒小动作：机器人先往画面左边挪一点，再抬右手挥一下，最后归位。请新建 cue 文件，按 README 生成工程与预览。不要覆盖原样例、安装依赖或上传文件。如果这台电脑缺 Blender，只告诉我缺哪一步。

用 `python3 demo.py --cue your-cue.json --output out-custom` 试新动作。格式为 `rebuild-demo-cue/v1`，24 fps、3–240 帧、至少三个关键帧；每行是 `[帧, 左右位移米, 挥手角度]`。负位移向左（按角色正面观察），位移限 ±0.4 m，角度限 ±100°。帧从 0 开始、严格递增，首尾两个值都归零，中间帧不能是中立姿势。

## 真实小黎模型

这个演示验证交接和运行流程，不包含真实小黎，也不是旧 Max 模型的替代构建器。真实模型需要另有再分发授权的独立数据包和对应的重建入口。[提取与归档说明](docs/source-notes.md)解释为什么这两条线分开。
