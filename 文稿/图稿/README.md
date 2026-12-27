# 初期设计图

每张图的同名 DOT 文件可编辑，PNG 供报告排版。使用 Graphviz 16.1.2 和微软雅黑，运行 `dot -Gdpi=242 -Tpng usecase.dot -o usecase.png` 可重新出图。其他图替换文件名即可。

| 图 | 对应内容 | 阅读方式 |
|---|---|---|
| [用例图](usecase.png) | 任务书的目标业务 | 左侧仓管员办理业务，右侧库存主管核对差异与建议。角色授权、资料维护与审批尚待实现。 |
| [系统分层](architecture.png) | [前端](../../frontend/src)、[后端](../../backend/src/main/java/cn/spares)和[模型试验](../../tools/model_trial.py) | 实线为联机原型中的业务和试算，虚线为独立试验。分析结果没有写库路径。 |
| [记账流程](transaction.png) | [Inventory.post](../../backend/src/main/java/cn/spares/Inventory.java) | 图从找到库存行开始，列出同单重发、异常拒绝和正常提交三种分支。 |
| [类图](classes.png) | [Api 和 Inventory](../../backend/src/main/java/cn/spares) | 仅画核心成员。空心菱形一端汇集查询结果，虚线表示依赖。 |
| [数据表关系](schema.png) | [建表脚本](../../backend/src/main/resources/schema.sql) | 一条库存只对应一个仓库和一个备件，下面允许没有流水。 |

页面部分直接使用[浏览器运行截图](../../evidence/screens)。模拟时钟和请求顺序见[实验口径](../../evidence/实验口径.md)。
