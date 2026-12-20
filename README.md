# 3D-scene-design

使用 Blender 和 Python 构建三维场景。各项目的建模脚本放在自己的 `scripts/`，工程及预览放在同级的 `outputs/`。直接打开已有的 Blender 工程即可查看场景。

| 项目 | 目录 | 本地工程 |
| --- | --- | --- |
| 银芒岛 · 环岛游戏场景原型 | [island](projects/island/) | `island.blend` |
| 银芒海滩 · 水彩草地 | [silvergrass](projects/silvergrass/) | `silvergrass_beach.blend`、`silvergrass.blend` |
| 地中海黄昏 · 广角与初版 | [coast](projects/coast/) | `coast_aerial.blend`、`coast.blend` |
| Blender 环境验证 | [demo](projects/demo/) | `demo.blend` |

根目录的 `scripts/` 存放共用启动器和渲染辅助脚本。Git 版本管理包含各项目 `outputs/` 下的 `.blend` 工程文件。渲染图片、视频、其他生成产物、`ref/` 参考资料及本地 Blender 缓存 `.blender/` 均保留在本地。

## 开发与操作记录

- [项目操作记录](docs/OPERATIONS.md) — 环境配置、场景开发、构建与渲染、执行结果及历史补录。
- [项目维护约定](AGENTS.md) — 后续任务的记录要求，包含可复现命令、变更内容和验证结果。

## 快速开始

已验证 Windows、PowerShell 和 Blender 5.2.0 LTS。脚本使用 Blender 内置 Python 3.13.13，无需单独安装 Python 或 bpy。

在仓库根目录选择一条命令运行。重建会覆盖该项目的同名工程和预览，手动修改请先另存。

```powershell
.\scripts\run_blender.ps1 -Project island
.\scripts\run_blender.ps1 -Project silvergrass
.\scripts\run_blender.ps1 -Project coast
.\scripts\run_blender.ps1 -Project demo
```

不带参数时运行 demo，生成立方体场景和 640 × 480 预览。启动器依次查找 `BLENDER_EXE`、系统 PATH 和默认安装位置 `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`。也可以指定安装路径或单独运行检查脚本。

```powershell
.\scripts\run_blender.ps1 -Project island -BlenderPath 'D:\Blender\blender.exe'
.\scripts\run_blender.ps1 -Script .\projects\coast\scripts\check_coast.py
```

## 银芒海滩

单独导出主机位的 5 秒视频时，先确保已有 `silvergrass_beach.blend`，然后运行 `.\scripts\run_blender.ps1 -Script .\projects\silvergrass\scripts\render_main.py`。视频保存在同目录的 `silvergrass_main_0001-0120.mp4`，分辨率 1280 × 720，24 fps。常规项目构建仍只输出工程和静帧。

`-Project silvergrass` 默认构建约 104 米长的开放岸段，输出到 `projects/silvergrass/outputs/silvergrass_beach.blend`。同目录的五张 PNG 对应俯拍、近景浪花、花坡、沿岸和回望内陆。选择相机后按 Ctrl + 小键盘 0 切换，F12 渲染。工程采用米制，+Y 朝海面。仅制作了海滩段，远海网格用于延伸视野。

- `silvergrass.py` 定义沙坡、潮线、岩石、相机和简化地面碰撞网格。
- `surf.py` 用离岸属性 `From shore`、水面形态键和程序材质驱动浅海与泡沫。
- `dune_plants.py` 生成共享网格的芒草和野花。移植到游戏时可用 `WindWeight` 控制风动；引擎侧需要重建海水和植被材质，设置碰撞与分级细节。

原水彩版本保留在 `silvergrass.blend`，使用 `.\scripts\run_blender.ps1 -Script .\projects\silvergrass\scripts\watercolor.py` 重建。参考图为本地的 `ref/草地.png`。

## 地中海黄昏 · 广角俯瞰

在项目根目录运行以下命令，生成可编辑的 `projects/coast/outputs/coast_aerial.blend` 和静态预览 `projects/coast/outputs/coast_aerial.png`。重建会覆盖这两个文件，手动修改请另存。

```powershell
.\scripts\run_blender.ps1 -Project coast
```

默认广角场景只渲染静帧。工程保留草地、海浪和船体动画，可在 Blender 中按空格预览。按 F12 查看当前帧的渲染效果。模型和材质均内置，无需外部素材。

| 脚本 | 可调整的内容 |
| --- | --- |
| `coast.py` | 相机、天空、日照、沙滩、礁石和远山 |
| `meadow.py` | 草甸、野花和沙径 |
| `sea.py` | 波长、浪高、细波、浅海颜色与泡沫 |
| `boat.py` | 木船结构、旧漆、桨和随浪摇摆的关键帧 |
| `render_coast.py` | 渲染设备和输出设置 |

如需重建初版低机位场景，在运行命令前将环境变量 `COAST_VIEW` 设为 `original`。初版使用 `grass.py`，输出为 `coast.blend` 和 `coast.png`，可用 `check_coast.py` 验证初版动画。

## 银芒岛 · 可环绕查看的三维场景

运行 `.\scripts\run_blender.ps1 -Project island` 生成 `projects/island/outputs/island.blend`、主视角 `island.png` 和沿岸、内陆、全岛三个静态视角。重建会覆盖同名输出，手动修改请另存。场景采用米制，Z 轴朝上，主海滩位于北侧。打开工程按小键盘 0 退出相机，按 Shift 加反引号进入漫游。草穗、野花和海浪可以在时间轴中播放。

- `island.py` 定义陆地高度、岸线、岩石、松林、飞鸟、光照和四台相机。隐藏的 `04 • Physics guides` 集合内有简化地形网格，可作为游戏地面碰撞体的输入。
- `islandgrass.py` 与 `silverplants.py` 提供共享网格的植被。点属性 `WindWeight` 由根到梢递增。当前按区域分配细节等级，游戏端还需设置动态 LOD、实例渲染及剔除。
- `islandsea.py` 使用 `From shore` 浮点属性控制泡沫和浅海颜色。移植时请保留顶点属性并在目标引擎重建海面、风动和天空材质。

### Silvergrass GLB 网页预览

从项目根目录执行：

```powershell
.\scripts\run_blender.ps1 -Script .\projects\silvergrass\scripts\export_glb.py
node .\projects\silvergrass\web\server.cjs
```

浏览器打开 http://127.0.0.1:8765/ ，支持拖动旋转、滚轮缩放、右键或 Shift 拖动平移，以及鸟瞰、海岸、草甸、沿岸视角。仅在本机监听，不依赖 CDN。也可以直接打开 web/index.html，在页面中选择本地 GLB 文件。

导出文件为 projects/silvergrass/outputs/silvergrass.glb，源为 silvergrass_beach.blend，第 1 帧静态快照；保留可见网格和植被顶点颜色，排除碰撞代理、灯光、相机及 Blender 专用动画，海水的程序化材质使用近似顶点颜色替代。预览器针对本场景导出的无纹理 GLB，不是通用 glTF 渲染引擎。

还可以生成完全离线版本（内嵌 GLB，双击即可打开）：

```powershell
node .\projects\silvergrass\web\build_offline.cjs
```

结果为 projects/silvergrass/outputs/silvergrass_preview.html。
