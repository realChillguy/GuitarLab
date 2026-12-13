# GuitarLab 开发指引

本文件适用于整个仓库。首次修改可先看 [README](README.md) 中的界面截图，再按下表定位代码。完整的出题流程和数据约定见[使用与开发指南](使用与开发指南.md#贡献指南)。

## 本地运行

在 Windows 上使用 Python 3.10 或更高版本，安装时包含 Tcl/Tk。应用只依赖标准库，音频播放使用 winsound。在仓库根目录执行以下命令。

```powershell
# 启动应用
python app.py

# 只运行乐理与出题基础测试，按需替换文件名
python -B -m unittest discover -s tests -p "test_core.py" -v

# 运行完整测试
python -B -m unittest discover -s tests -v
```

没有图形显示环境时，部分 Tk 测试会跳过。Windows 播放测试依赖 winsound。检查输出中的 skipped 记录，说明未验证的部分。

## 按修改目标定位

| 修改目标 | 主要文件 | 对应测试（位于 tests/） |
| --- | --- | --- |
| 音程、单音、和弦、基础指型 | `theory.py` | `test_core.py` |
| 调号、三度循环、三弦片段 | `curriculum.py`、`lesson_views.py` | `test_curriculum.py` |
| 调号入门课程、口诀与进度 | `staff_course.py`、`staff_course_views.py` | `test_staff_course.py` |
| 菜单、出题流程、计分和设置 | `training_modes.py`、`app.py` | `test_app.py` |
| 配色、字体、缩放与圆角 | `theme.py`、`display.py`、`app.py` | `test_app.py`，另需目视检查 |
| 播放顺序、合成与停止 | `app.py` 的 `_build_audio_events()`、`audio.py` | `test_core.py`、`test_playback.py`、`test_app.py` |
| 练琴内容、计时与跟练界面 | `practice.py`、`studio.py` | `test_studio.py` |

## 示例：增加一种问答训练

1. 在 `training_modes.py` 中添加枚举项和中文标签，保留已有枚举值。若只是增加现有训练的阶段，扩展相应阶段枚举即可。
2. 在乐理或课程模块中编写返回 `Question` 的函数。先测试正确答案、干扰项和边界音高，再接入界面。
3. 从 `app.py` 的 `GuitarLab.new_question()` 跟踪流程。在 `_generate_question()` 接入出题函数，在 `_configure_training_controls()` 配置可见控件。
4. 按需在 `draw_visual()` 添加图解，在 `_build_audio_events()` 编排声音。用 `test_app.py` 验证切换训练、答案揭晓和计分。

## 修改时注意

- **乐理**　复用 `theory.scale()`，保留调内拼写。例如 F♯ 大调的第七音写作 E♯。MIDI 中 C4 = 60、A4 = 69。弦下标 0 对应第六弦，品位 0 表示空弦，`None` 表示不弹。
- **答题**　四个选项位置中，正确答案只出现一次，有效选项互不重复。随机和弦题用 `EMPTY_OPTION` 补位时，同时禁用鼠标和数字键提交。每题只计分一次，学习图解和自由试听不计分。
- **音频**　后台线程通过队列回传结果，由 Tk 主线程的 `poll()` 更新界面。修改播放逻辑后检查连续点击、参照音中途停止、快速换题和停止后重播。
- **进度兼容**　旧成绩使用中文训练名称。改名或调整存储结构时，补充旧数据加载测试。参照 `tests/test_app.py`，给 `GuitarLab(data_path=...)` 传入临时路径，避免改写个人练习记录。

## 提交前

- 保持 Python 3.10 兼容和四空格缩进。Black 为可选工具，配置见 `pyproject.toml`。
- 修复问题时补充能复现问题的测试。先运行相关测试，再运行完整测试。界面或声音有变化时，手动检查对应场景。
- 用户操作发生变化时同步更新相关说明和截图。提交说明写明改动、验证结果和未覆盖的场景。
