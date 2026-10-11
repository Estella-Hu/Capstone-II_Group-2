# 打分方法（harness/score.py）

来源：KramaBench 官方评测代码 https://github.com/mitdbg/Kramabench，commit `b2e0d77540263f8b6119f977fe79a8c4386b5a02`（2026-07-24）。官方仓库未见 LICENSE 文件，这里复制了指标逻辑，如需公开 repo 请留意。

| answer_type | 官方指标 | 判对条件 | 来源 |
|---|---|---|---|
| numeric_exact（28 题） | success | 相等；或相对误差 <1e-6；或绝对差 <1e-6；或差值 < 数量级×1e-4；`%` 会被去掉后按数值比较 | 官方 |
| string_exact（17） | success | 去空白、小写后相等 | 官方 |
| list_exact（5） | f1 / precision / recall | **f1 == 1.0** 算对（大小写不敏感，数值容差 1e-6） | 指标官方，判对线为我们定 |
| string_approximate（7） | llm_paraphrase | few-shot 判官 + **gpt-5-mini** 答 yes | 官方 |
| numeric_approximate（6） | MAE / MSE / rae_score（=1/(1+相对误差)） | **相对误差 ≤ 1%**（≈ rae_score ≥ 0.990），同时保留连续指标 | 官方只给连续分数，阈值为我们定（人类已确认） |

数字为 legal+environment+wildfire 共 63 题的分布。

## 我们自己加的部分（报告里需说明）
1. **答案抽取**：官方期望系统返回 JSON `{"answer": ...}`，Pneuma 返回自由文本，所以用 `gpt-4.1-mini`（temperature 0）抽取。**每题都保存抽取前的原始回复 `raw_response` 和抽取结果 `extracted`**，便于人工核对抽取错误。抽取模型有错误率，批量运行后要抽样检查。
2. 抽取不到答案（null）视为错误。
3. 与 `CLAUDE.md` 最初草稿的差异：numeric_exact 用官方容差（万分之一），而不是“按小数位数四舍五入”；因此正确率可能略高于草稿规则。

## 已知细节
- 官方对百分比字符串先去掉 `%` 再比较：`"38.42%"` 等同 `38.42`，不是 0.3842。题目若以小数形式作答，需注意口径。
- 有 1 道 string_exact 题的标准答案是 list，官方 success 走 `predicted == target` 分支。
- 单元测试：`python -m pytest harness/test_score.py -q`（10 项，抽取器和判官用 mock，不调用 API）。
- 真实 LLM 验证（冒烟题）：抽取得到 758，标准答案 52 -> 判错（正确）。

## Token 记录（harness/client.py）
后端日志每轮写每个组件的 OVERALL：Conductor 与 Materializer 各一行，客户端相加并保留分组件明细。单题冒烟：Conductor 37,912 / 9,157，Materializer 5,170 / 700，合计 43,082 / 9,857。OpenAI 面板当时只显示 37,912 输入，Materializer 部分是否计入、Context Extraction 等其他调用是否在日志里，均 (unverified)，需要再对账。
