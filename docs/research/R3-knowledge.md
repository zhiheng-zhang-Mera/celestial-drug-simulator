# 药理与代谢知识

在首页打开“药理与代谢知识”，选择来源并导入本机的解压 XML。DrugBank 使用药物导出文件，HMDB 使用代谢物导出文件或单个代谢物 XML。文件、索引与检索操作均在本机；完整数据库由使用者按各自的访问条件取得。

- 药物身份支持通用名、商品名、制剂、别名、外部标识与结构。检索两个 DrugBank 标识时以加号连接；若本地标签目录也有该药物对，详情会列出原研究、条件和出处。
- 查询底物、产物、酶、转运蛋白或通路时，结果保留来源所在的药物或代谢物记录。组织字段表示来源登记的位置。可用 Endogenous 查找来源本体中含该术语的代谢物，用 Serum 和浓度类别查找血清记录。
- 跨库身份核查依据 HMDB 卡片显式记录的 DrugBank 标识。可逐项核对 InChIKey、来源文件版本和 SHA-256。相同的药物或代谢物身份本身不能证明来源给出的临床效应相同。
- 导入成功后替换同来源的旧索引；原始 XML、另一来源的索引和既有研究报告各自保留。参考浓度的样本、单位、研究人群和引用与原值共同展示。当前模拟器不会自动采用这些参考值作为个体参数。

来源说明见 [DrugBank 数据发布页](https://go.drugbank.com/releases/latest) 和 [HMDB 下载页](https://hmdb.ca/downloads)。

## 人工研究断言

在来源列表选择 Manual Research，导入 UTF-8 JSONL，每行一个对象。每个主体和客体均提供带命名空间的 id、实体 type 和名称 name。还需填写 predicate、evidence_type、citation、source_version 和 source_record。conditions 可保存 population、route、formulation、dose、specimen、assay、statistic 和 uncertainty 等原始条件。同一药物的盐型、制剂、实际给药途径分别登记。研究者提出的假设使用 research_hypothesis。允许值见 `src/knowledge/model.py`。来源复核意见与当时的快照绑定。
