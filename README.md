# arcloom-library

把馆藏查询、证据投影和包内 Skill 交付为可独立安装的场景，演示只读子任务与总预算。

**Python 3.9+** · [版本 0.1.2](pyproject.toml) · [源码](src/) · [ArcLoom 内核](https://github.com/ArcLoomHQ/arcloom) · [Apache-2.0](LICENSE)

## 安装

在 [ArcLoomHQ](https://github.com/ArcLoomHQ) 下检出以下依赖仓库，与本仓库放在同一级目录。安装命令包含下方示例和测试所需的本地组件。

[arcloom](https://github.com/ArcLoomHQ/arcloom)、[arcloom-skills](https://github.com/ArcLoomHQ/arcloom-skills)

激活虚拟环境，在本仓库根目录执行。

```shell
python -m pip install ../arcloom ../arcloom-skills .
```

## 快速开始

运行带操作说明的查询，用工具次数确认加载和检索都发生过。将以下代码保存到临时目录下的 `demo.py`，用当前环境执行 `python demo.py`。

```python
from arcloom.contracts import Task
from arcloom_library import guided

result = guided().build().run(Task("one", "东馆《海底两万里》"))
print(result.answer, result.tree_steps, result.tree_tool_calls)
```

预期输出

```text
东馆 可借 [east#7] 5 3
```

## 使用说明

### 两份独立只读证据

通过 `library-review` 或 `reviewed(second)` 同时查询两个显式只读的 Profile，并按输入顺序收集结果。证据相同才交付，有冲突时返回 needs_input 交给人处理。共享额度不足返回 review_incomplete。示例用的是确定性读者，不能据此推断多模型质量。

安装后从仓库外用 `python -m arcloom_cli "东馆《海底两万里》" --profile library-guided` 验证打包的 Skill 与查询顺序。另需安装 CLI。模型与馆藏是确定性示例。加载 Skill 和发出查询都有独立工具记录，示例不证明语言模型会遵循所有步骤。

普通 library 需要两次主决策和两次子决策，实际调用为一次委派和一次查询。独立服务 catalog 与 catalog-updated 均提供 library.reader@1，catalog-context 负责读取服务、注入来源并注册委派工具。更换提供者后东馆记录从 east#7 变为 east#9。缺分馆时先追问，其他书目返回空结果，《故障样本》保留 catalog_unavailable。

安装配置和进程执行器后，运行 `python -m arcloom_config examples/isolated.json "东馆《海底两万里》"` 在新进程查表。`examples/library.json` 用于跨运行预算实验，先保留两次工具额度，再改成一次观察 tree_tool_limit。要带入会话偏好，在 `chat.bind(library(), memory_keys=("pickup",))` 前设置当前用户的 pickup。

## 测试与验证

在仓库根目录运行[测试用例](tests/)。

```shell
python -m unittest discover -s tests -v
```

上面的快速示例和回归测试不需要远程模型凭据。提交问题时请附上 Python 版本、最小输入和预期结果，并删去本地凭据与用户数据。

## 许可证

本项目采用 [Apache License 2.0](LICENSE)，SPDX 标识为 `Apache-2.0`。
