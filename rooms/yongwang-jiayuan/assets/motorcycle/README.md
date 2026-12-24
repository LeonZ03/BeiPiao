# 永旺家园楼下的 GSX250R

## moto63 · 车主源 r74

当前[独立展示资产](GSX250R-courtyard.blend)来自相邻 GSX 工程的 `reconstruction_v2/model_history/GSX250R.blend`。原始场景名为 `GSX250R_Owner_r74`。[来源及接地点](gsx53-source.json)记录了文件指纹、三角面和灯组清单。沿用 gsx53 系列的资源路径和停车节点。停车姿态依照既有场景估计，车辆尺寸来自用户模型。

通过官方 Blender Lab MCP 分三步复现。前两步设置 `GSX63_INPUT` 指向上述只读车主工程。

1. 在独立后台进程执行 [freeze-gsx63.py](../../scripts/freeze-gsx63.py)，按原始精度求值车壳，保留可见零件。检查输入文件指纹及父版本后，在 `analysis/moto63/` 生成可再生的中间工程。
2. 打开该目录下的 `evaluated.blend`，执行 [prepare-gsx63.py](../../scripts/prepare-gsx63.py)。保留反光碗和上部棱纹，单独分配灯罩面数，复用边撑解算。使用 3072² 的 sRGB 颜色图和 2048² 的线性金属度图。风挡区域的蓝通道保留金属度，绿通道存储源图印字遮罩。座下两侧保留各自的原车投影。
3. 在 `cotton59` 完整工程与同版网页包上执行 [refine-motorcycle63.py](../../scripts/refine-motorcycle63.py)。这一步可直接读取已提交的独立展示资产与贴图。复用 22 个绘制批次，保持周围车辆、停车位、地面阴影和交互。脚本在同次导出中调用无损压紧步骤。

网页通过 [exterior-surface.js](../../../../room-site/dist/exterior-surface.js) 在已有院落光照下近似日间熄灯效果。透明外壳只画朝向观察者的正面，反光碗和遮光件写入深度。斜视反射随视线变化。尾灯沿用原型的深红实体材质。网页未计算离线路径追踪中的多次折射。运行 `node tests/motorcycle52.mjs` 检查模型、贴图、灯组、停车接触和窗缝往返。

## 历史 · moto52

用户指定来源：相邻 GSX 工程的 `reconstruction_v2/model_history/GSX250R.blend`。
来源指纹、求值面数和网页预算见 [gsx52-source.json](gsx52-source.json)。源文件由用户提供，未覆盖或修改。

- `GSX250R-courtyard.blend`：经官方 Blender Lab MCP 处理的独立网页展示资产，米制，车头沿 Blender +Y；保留车身、轮胎、仪表、镜子、机械附件及原有涂装。
- `textures/gsx52-albedo.png`：源程序材质的基础色烘焙，sRGB，无灯光和阴影。
- `textures/gsx52-metalness.png`：金属度遮罩，Non-Color。
- 老的 `motorcycle.js` 保留作历史资产，本轮不作为建模来源。

处理方法：保留源薄壳体素精度，求值修改器后减少轮胎与机械细分，在最终几何上展开 UV，再烘焙原投影涂装。绝不能先把 2 mm 薄壳改成 4 mm 体素：这会让整流罩破损和丢失。源中相机、灯光、切割工具及私人参考图不进入正式展示资产。

复现：通过官方 MCP 执行 `../../scripts/prepare-gsx52.py`；`GSX52_INPUT` 指向用户提供的文件。先以 `GSX52_STAGE=freeze` 生成临时求值工程，再打开该工程以 `GSX52_STAGE=bake` 保存本目录资产。临时文件只用于这个显式制作阶段；房间接入脚本仅依赖本目录已保存的正式源与贴图。

房间接入：从 `correction51c` 完整源执行 `../../scripts/refine-motorcycle52.py`，只替换旧车的子网格，保留原停车根节点、朝向、倾斜及附近场景；源和网页三份模型包同次保存。三维外形沿用用户工程，不另行声明实测或毫米级精度。

接入脚本最后调用 `compact-motorcycle52-pack.py`，清理未被任何节点引用的历史网格载荷，并保留几何编号。所有仍使用的数组逐字节相同；位置、法线和 UV 的16位传输编码使用已有解码器，源工程仍保留浮点数据。这里的编码误差上限仅描述传输精度，不代表模型具有实测精度。
