# Capstone II — Pneuma-Seeker Baseline 复现 (Group 2)

研究问题：用户的长期记忆能否帮助 Pneuma-Seeker 更快推断潜在数据需求。当前阶段只复现 baseline 和 Knowledge Store。详见 `CLAUDE.md`、`docs/`、`PROGRESS.md`。

## 准备上游代码（不在本 repo 内）
```bash
git clone https://github.com/TheDataStation/pneuma-seeker.git pneuma-seeker
cd pneuma-seeker && git checkout de2ef5c4eefba2658cb7960574c595b1a67db2d2
```
然后复制 `configs/baseline.env` 为 `pneuma-seeker/.env`，填入自己的 `OPENAI_API_KEY`（切勿提交）。

## 目录
- `harness/` 实验脚本　`patches/` 对上游的补丁　`configs/` env 模板　`results/` 每次运行的结果　`notes/` 分析笔记

## 一键复跑
待 harness 完成后补充。
