# GSX250R 停放与出窗漫游

永旺家园从 93276b7 的 moto52 更新到 moto53b。从 gap55 起，自由探索只允许通过右上窗扇把手侧的小缝进出。面向窗外拉开窗帘，靠近中框左侧，在微开窗扇和固定窗框之间向右横移，避开防护横杆再向前飞。出窗后向右飞并下降。按住 ↓ 可持续下降，滚轮可微调。可原路返回或点复位。开放范围限于已有院落，远处楼体和后侧仍保留外景简模。

## 来源和复现

1. 用户提供的 reconstruction_v2/model_history/GSX250R.blend 内含 GSX250R_Owner_r73 场景。校验值与姿态见[来源记录](../assets/motorcycle/gsx53-source.json)。源车文件只读，私人参考照片不随网站分发。
2. 通过 Blender Lab 官方 MCP 运行 [prepare-gsx53.py](../scripts/prepare-gsx53.py)。令 GSX53_INPUT 指向输入工程。先以 GSX53_STAGE=freeze 在临时场景求值，再以 GSX53_STAGE=bake 打开本次生成的中间工程并执行同一脚本。保留薄壳求值精度，先减面，再单独展开车壳涂装。基础色 3072²，金属度 2048²。
3. [park-gsx53.py](../scripts/park-gsx53.py) 保持上挂点不动，移动下挂点并调整回位弹簧。根据轮胎和脚板最低点求解俯仰和边撑展开角。左倾 11°、支架前摆 13° 和停车朝向左转 24° 均为摆放估计。
4. [独立展示资产](../assets/motorcycle/GSX250R-courtyard.blend) 和贴图可直接用于整合。在官方 MCP 中打开父版本完整工程，运行 [refine-motorcycle53.py](../scripts/refine-motorcycle53.py)。常规重放不设置 GSX53_STAGE。程序沿用停车中心，补齐路缘和前轮铺装之间的落差，复用原阴影平面。接触阴影为静态近似。repack 仅用于从本次未发布的 moto53a 试样刷新涂装，保留已验证的几何和接地点。

## 座下版画修正

moto54 从 moto53b 增量更新。上次展开高清涂装时遗漏了 `COL_R72_FactorySeat`，该侧板只分到约 128 像素/米。原车的两张图案分别是右侧 RightUZ 和左侧 LeftZUI。

1. 通过官方 Blender Lab MCP 打开父版本的独立展示资产，设置同一 GSX53_INPUT，运行 [prepare-gsx54.py](../scripts/prepare-gsx54.py)。从源材质读取两张遮罩和原始投影，分别烘入现有颜色与金属度图集的空白区域。先校验旧 UV 边界和留白。保留原尺寸和其他区域的像素。
2. 通过同一 MCP 打开 moto53b 完整工程，运行 [refine-motorcycle54.py](../scripts/refine-motorcycle54.py)。按三角面匹配 2,238 个面，更新 760 号节点的 UV 与 UV1。顶点、法线、索引、批次和停车姿态不变。网页为两张贴图单独刷新缓存。当前完整工程和独立资产已包含这次修正。
3. 网页用 `navigate_room` 的 `motorcyclePrint` 机位复核右侧，`motorcycleStand` 复核左侧。运行 `node tests/motorcycle52.mjs` 验证映射，`node tests/input-mirror.mjs` 验证 Shift 配合方向键与滚轮两倍升降，以及总览缩放不受影响。

## moto53b 验收

- 1,537 个可见零件求值后共 6,424,286 个三角面。网页车辆保留 319,999 个三角面和 22 批材质，均与 moto52 持平。移动碰撞按连续三角面分块筛选，复用渲染缓冲。
- 官方 MCP 重开完整工程检查缺图、最低点和相邻自行车网格相交。node tests/motorcycle52.mjs 验证实际网页包三点接地、倾向、往返路径及实体阻挡。资源、Pages 打包、衣柜碰撞、会话和本地启动检查通过。
- 本地网页 1280×720，车左侧和右后方各做一次 5.5 秒转动采样，平均帧间隔约 20.4 和 21.3 毫秒，P90 为 31 和 35.8 毫秒。未取得同机位旧版样本，不能据此推断帧率提升，未测试手机硬件。
- 浏览器实看飞出左窗、车身两侧及车头，连续飞行验收中途超时。完整往返由实际网页模型的导航测试覆盖。
- tests/check.ps1 在 43 号院旧版本命名检查处停止。npm run test:scene 在旧门楣高度断言处停止。两处均未改动。
