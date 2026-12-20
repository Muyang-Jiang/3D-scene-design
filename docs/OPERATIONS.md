# 项目操作记录

本文档用于追踪环境配置、场景开发、脚本修改、渲染和验证过程。时间统一使用本机日期与时区；历史文件时间来自文件系统，后续任务按实际执行时间追加。项目使用 Git 保留代码和文档历史，生成产物位于对应项目的 `outputs/` 中。

## 2026-12-19 17:57–17:59 +01:00 · Blender 基础开发环境配置

状态：完成，已验证。

### 环境检查

| 项目 | 实际结果 |
| --- | --- |
| 操作系统及 Shell | Windows，PowerShell 7.7.0 |
| Blender 安装路径 | `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe` |
| Blender 版本 | 5.2.0 LTS，构建哈希 `fbe6228777e7` |
| Blender 内置 Python | 3.13.13，64 位 |
| Blender Python 模块 | `bpy`、`mathutils` 可用 |
| Blender PATH | 检查时未配置，启动器通过默认安装路径定位 |

执行 `blender.exe --version`（使用安装路径）确认版本，随后用 `--background --factory-startup --python-expr` 导入 `sys` 和 `bpy`，验证后台执行能力。

### 配置与实现

1. 创建 `scripts/run_blender.ps1`，支持 `BLENDER_EXE` 环境变量、PATH、默认安装路径及 `-BlenderPath` 参数，使用 `--background --factory-startup --python-exit-code 1 --python` 执行指定脚本。
2. 创建 `scripts/create_demo_scene.py`，构建带圆角蓝色立方体、地面、相机、区域光和环境光的示例场景。使用 Cycles CPU、16 采样、降噪及 640 × 480 PNG 输出。
3. 创建 `.gitignore`，忽略 Python 字节码、项目 Blender 用户数据、生成产物及 Blender 备份文件；更新 `README.md`，补充环境、启动命令与文件位置。
4. 首次渲染成功，日志出现 Blender 5.2 的 `use_nodes` 弃用提示，以及用户扩展缓存、系统缩略图目录写入失败提示。移除已弃用的 `use_nodes` 赋值，为后台运行设置项目内 `.blender/` 用户数据目录，并关闭示例工程内嵌缩略图生成。再次执行后，日志正常结束。

### 执行和验证

```powershell
.\scripts\run_blender.ps1
```

- 生成当时的 `outputs/demo.blend` 和 `outputs/demo.png`，启动器退出码为 0。
- 使用 Blender 后台模式重新打开 `.blend`，确认四个对象 `Floor`、`Demo Cube`、`Camera` 和 `Key Light`，并检查相机、Cycles CPU、渲染分辨率与输出路径。
- 查看 PNG，确认立方体、材质、地面和光照正常呈现。
- 当时的 `git diff --check` 通过；生成产物和 `.blender/` 符合 Git 忽略规则。

补录依据：环境配置任务的实际命令输出和验证结果。后续目录整理已将示例移到 `projects/demo/`，当前路径见下一条记录。

## 2026-12-19 17:58–19:12 +01:00 · 场景开发与目录整理（历史补录）

依据当前 `README.md`、启动器、场景源码及本地生成文件的最后修改时间补录。原任务的逐条命令、失败重试及验证日志在本轮可查证的信息中缺失，因此这里只记录可确认的实现和产物；下列运行命令是当前版本提供的复现入口。

### 项目目录与入口

仓库现在通过 `projects/<项目>/scripts/` 和 `projects/<项目>/outputs/` 组织独立场景。`scripts/run_blender.ps1` 保留为共用入口，增加 `-Project demo|coast|island|silvergrass` 和旧脚本路径兼容处理。`scripts/render_coast.py` 提供共用渲染辅助功能。`ref/` 保存共享参考图，已纳入 `.gitignore`。

| 项目 | 当前入口 | 本地工程与产物 |
| --- | --- | --- |
| 环境示例 | `projects/demo/scripts/create_demo_scene.py` | `demo.blend`、`demo.png` |
| 地中海黄昏 | `projects/coast/scripts/coast.py` | `coast.blend`、`coast_aerial.blend`、两个 PNG 和视频 |
| 银芒海滩 | `projects/silvergrass/scripts/silvergrass.py` | `silvergrass_beach.blend`、五张 PNG 和主机位视频；水彩初版另存 |
| 银芒岛 | `projects/island/scripts/island.py` | `island.blend` 和四个视角 PNG |

### 现存开发产物时间线

以下时间为本轮检查时观察到的文件最后修改时间（+01:00），可供定位历史阶段。

| 时间 | 文件（位于对应项目的 `outputs/`） | 说明 |
| --- | --- | --- |
| 17:58:29–17:58:31 | `demo.blend`、`demo.png` | Blender 环境验证示例 |
| 18:10:30–18:10:46 | `coast.blend`、`coast.png` | 地中海黄昏低机位场景 |
| 18:14:45 | `coast0001-0192.mp4` | 地中海黄昏动画视频 |
| 18:18:41–18:18:53 | `coast_aerial.blend`、`coast_aerial.png` | 地中海黄昏广角版本 |
| 18:22:23 | `ref/草地.png`（仓库根目录下） | 本地参考图 |
| 18:27:20–18:27:23 | `silvergrass.blend`、`silvergrass.png` | 银芒海滩水彩初版 |
| 18:33:21–18:33:43 | `island.blend`、`island.png`、`island_shore.png`、`island_inland.png`、`island_overview.png` | 环岛场景及四个静态视角 |
| 19:02:21 | `silvergrass_main_0001-0120.mp4` | 海滩主机位视频，文件时间早于当前工程和 PNG，画面是否与当前工程一致尚待确认 |
| 19:10:36–19:11:55 | `silvergrass_beach.blend`、`silvergrass_beach.png`、`silvergrass_surf.png`、`silvergrass_dune.png`、`silvergrass_walk.png`、`silvergrass_inland.png` | 银芒海滩工程及五个静态视角 |

### 当前可复现命令

从项目根目录执行。重建将覆盖对应项目的同名生成文件。

```powershell
.\scripts\run_blender.ps1 -Project demo
.\scripts\run_blender.ps1 -Project coast
.\scripts\run_blender.ps1 -Project island
.\scripts\run_blender.ps1 -Project silvergrass
.\scripts\run_blender.ps1 -Script .\projects\silvergrass\scripts\watercolor.py
.\scripts\run_blender.ps1 -Script .\projects\silvergrass\scripts\render_main.py
```

各场景的脚本职责、相机使用方法及其他参数见 [README.md](../README.md)。本轮通过文件与代码检查确认上述目录、入口和产物存在。

## 2026-12-19 19:14 +01:00 · 建立持续操作记录

目的：根据用户要求补齐已有操作文档，建立后续可追溯维护流程。

- 检查工作树、Git 历史、README、启动器、忽略规则、项目源码入口和生成产物的文件时间。发现 README 记录了当前使用方法及场景说明，仓库尚无独立的操作日志。
- 创建 `docs/OPERATIONS.md`，补录实际确认的环境配置过程，以及基于现存代码、README 和产物时间的场景开发历史。
- 创建根目录 `AGENTS.md`，要求后续项目操作记录关键命令、变更、产物、验证结果和异常处理，并同步维护 README。
- 在 `README.md` 增加操作记录与维护约定的入口。
- 验证文档入口和所列脚本路径均存在，`git diff --check` 通过，Git 提示 README 后续可能发生 LF 到 CRLF 的换行转换。

## 2026-12-20 08:31 +01:00 · 同步源码与 Blender 工程到 GitHub

- 检查 `git status --short --branch`、`git remote -v`、`git ls-files` 和生成文件清单。既有远端为 `origin`，指向 `Muyang-Jiang/3D-scene-design`，当前分支为 `main`。
- 修改 `.gitignore`，允许各项目 `outputs/` 下的 `.blend` 工程文件进入 Git，持续忽略渲染图片、视频、其他输出、Blender 备份、缓存及 `ref/`。同步更新 `README.md` 的版本管理说明。
- 核对六个 Blender 工程：`coast_aerial.blend`、`coast.blend`、`demo.blend`、`island.blend`、`silvergrass_beach.blend`、`silvergrass.blend`，均位于对应项目的 `outputs/` 下。最大文件为 95,507,496 字节，按普通 Git 文件提交。
- 首次执行 `git ls-remote origin refs/heads/main` 时，此环境无法解析 `github.com`；通过获准的 Git 通道重试成功，确认远端 `main` 与本地初始提交 `f8b4ea2` 一致。
- 初次检查发现部分嵌套 `outputs/` 文件未被规则排除，修正为 `**/outputs/*` 和 `!**/outputs/*.blend` 后重新核对。
- 执行 `git add -- .gitignore AGENTS.md README.md docs projects scripts` 和 `git diff --cached --name-only`，确认暂存 35 个路径，其中 6 个为 `.blend`，无参考资料、图片、视频或其他生成产物。`git diff --cached --check` 发现 5 个既有 Python 脚本末尾空行（`sea.py`、`plumes.py`、`surf.py`、`watercolor.py`、`wildfield.py`）；本任务保留现有场景源码原样。未重建或渲染场景。
- `git commit -m "Add scene source code and Blender project files"` 成功，本地提交为 `cfd16e8`。执行 `git push origin main` 时，自动审批因尚缺对具体 GitHub 远端地址的明确上传授权而拒绝。等待用户确认 `https://github.com/Muyang-Jiang/3D-scene-design.git` 后重试；尚未完成远端上传。

### 2026-12-20 08:40 +01:00 · 上传完成

- 用户明确授权将源码及 Blender 工程上传至 `Muyang-Jiang/3D-scene-design` 的 `main` 分支。重试前通过 `git ls-tree -r --name-only HEAD` 核对 35 个版本管理文件，其中 6 个为 Blender 工程，无图片、视频、`ref/` 内容或其他生成产物。
- `git push origin main` 成功，将远端从 `f8b4ea2` 更新到 `20b1893`。GitHub 提示 `coast_aerial.blend`（91.08 MiB）超过 50 MiB 的建议大小，但接受上传。
- `git ls-remote origin refs/heads/main` 返回 `20b189371f59dad868f2e95e5066e2aea37583b5`，与本地 `HEAD` 一致；随后 `git status --short --branch` 确认分支同步、工作树干净。
