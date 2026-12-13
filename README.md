# arcloom-library

在同级目录安装 `python -m pip install ../arcloom ../arcloom-skills .`，再运行 `python -m unittest discover -s tests -v`。真实安装后从仓库外用 `python -m arcloom_cli "东馆《海底两万里》" --profile library-guided` 验证打包的 Skill 与查询顺序。另需安装 CLI。模型与馆藏是确定性示例。加载 Skill 和发出查询都有独立工具记录，示例不证明语言模型会遵循所有步骤。

普通 library 需要两次主决策和两次子决策，实际调用为一次委派和一次查询。独立服务 catalog 与 catalog-updated 均提供 library.reader@1，catalog-context 负责读取服务、注入来源并注册委派工具。更换提供者后东馆记录从 east#7 变为 east#9。缺分馆时先追问，其他书目返回空结果，《故障样本》保留 catalog_unavailable。

安装配置和进程执行器后，运行 `python -m arcloom_config examples/isolated.json "东馆《海底两万里》"` 在新进程查表。`examples/library.json` 用于跨运行预算实验，先保留两次工具额度，再改成一次观察 tree_tool_limit。要带入会话偏好，在 `chat.bind(library(), memory_keys=("pickup",))` 前设置当前用户的 pickup。
