# Time / Token / Tool-Call / Retry Budget — CUMCM2026D Rubric Pipeline

> 数据来源与精度说明：
> - **Time**：来自本地 `.dsh` session 日志（`C:\Users\culle\.dsh\sessions\--C-Users-culle-Documents-PythonProjects-OPT-MCM--\session-4deffa78-...\session.jsonl.zstd`）解压后的工具调用时间戳，精确到秒级（后台任务以最后一次 `job_output` 或产物文件时间作为完成时间）。
> - **Tool-call**：本流水线无 function-calling，这里统计 OpenAI 兼容 API 的 chat-completions 调用次数。有效调用按最终保留产物的执行路径精确计数；废弃/测试调用按日志时间线与文件进度计数。
> - **Token**：脚本未持久化 API 响应的 `usage` 字段；已检索 `C:\Users\culle\.dsh` 与 `C:\Users\culle\Documents\deepseek-harness` 的 json/jsonl/log，未发现任何 `prompt_tokens` / `completion_tokens` 记录。因此 **Token used 无法精确，只能给出（a）max_tokens 预算消耗（精确）与（b）按输出字节的估算**。
> - **Retry**：按脚本日志与产物重建。

## 总览

| 阶段 | Time (精确) | Tool-calls (API) | Token budget used (max_tokens，精确) | Token used (est., completion) | Retry used |
|---|---|---|---|---|---|
| 1. Problem Analysis | 5m09s（18:58:30→19:03:39） | 2 成功 | 40,000 | 14k–22k | 0 |
| 2. Init Rubric (Branch Rubric Bootstrap) | 3m05s 失败轮 + 2m25s 成功轮（19:22:24→19:25:29；19:30:51→19:33:13） | 6 成功 + 1 失败 | 84,000 | 17k–26k | 1（坏 JSON 结构后重跑） |
| 3. Multi-route Solution-CoEvolution (solver 侧) | 有效运行：~1h46m（20:14:07→22:00 前 5 分支完成 + 22:06:24→22:28:00 分支6） | 有效 18；废弃约 18 | 有效 216,000；废弃约 216,000 | 有效 50k–85k | 0 |
| 4. Rubric Refinement (single-pass eval + refined rubric) | 含在阶段 3 内 | 有效 36；废弃约 36 | 有效 432,000；废弃约 432,000 | 有效 220k–330k | 0 |
| 5. Final Rubric Fusion | ~1m10s（22:28:00→22:29:10） | 1 成功 | 12,000 | 2k–3k | 0 |
| 6. Rubric Aggregate (mapping) | ~7m01s（23:25:17→23:32:18） | 1 成功 | 12,000 | 9k–14k（仅 LLM plan；aggregated/mapping 为代码生成） | 0 |
| **合计（最终有效）** | **~2h03m** | **64 成功 + 1 失败** | **796,000** | **约 312k–480k** | **1** |
| 废弃/测试调用（不计入最终产物） | — | 约 57（旧版 coevolve 约 48 + smoke 4 + 测试 5? 见下） | — | — | — |

## 分阶段明细（时间戳来自 .dsh session 日志）

### 1. Problem Analysis
- 启动 `18:58:30`，完成 `19:03:39`（job_output 完成），耗时 **5m09s**
- API 调用：2 次（analysis 1 + direction synthesis 1），max_tokens=20000/次
- Retry：0

### 2. Init Rubric（Branch Rubric Bootstrap）
- 第一轮（含 bug）：`19:22:24 → 19:25:29`，3m05s，5 次调用（4 成功 + `direction_05` 返回缺 `dimensions` 的坏 JSON）
- 第二轮（修复后 `--skip-existing`）：`19:30:51 → 19:33:13`，2m22s，2 次调用（`direction_05`、`direction_06` 成功）
- 有效 API 调用：**6 成功 + 1 失败**；max_tokens=12000/次
- Retry used：1（坏 JSON 结构触发一次任务级重跑；API 级网络重试 0）

### 3+4. Multi-route Solution-CoEvolution & Rubric Refinement
同一脚本 `run_rubric_coevolve_api.py` 内执行。每轮每分支 3 次 API：solver 1 + single-pass 2（evaluation+feedback、refined rubric）。

最终有效执行路径：
- `20:14:07` 启动修复版完整 coevolve（当时为串行版），完成分支 1–5 各 3 轮（分支 1 final `20:36:46` … 分支 5 final `21:56:23`）
- `22:04` 前后因用户要求停止等待，kill 分支 6 尚未完成的任务
- `22:06:24` `--resume` 补跑分支 6 三轮，分支 6 final `22:28:00`
- 有效 API 调用：solver 18 + single-pass 36 = **54 成功**，max_tokens=12000/次
- Retry：0

废弃/开发调用（已删除，不计入最终产物）：
- `19:33:13` 启动的旧版（含 `evaluation_md` 解包 bug）运行约 20–30 分钟，按进度重建约 **18 次**调用（约 2 个分支×3 轮×3 次）
- `20:06:15` smoke 测试 1 分支×1 轮 + fusion = **4 次**
- 小计：约 22 次废弃调用

### 5. Final Rubric Fusion
- 分支 6 final `22:28:00` → final_rubric.json `22:29:10`，约 **1m10s**
- API 调用：1 次，max_tokens=12000
- Retry：0

### 6. Rubric Aggregate（aggregated_refined_rubric mapping）
- 启动 `23:25:17`，mapping 产物 `23:32:18`，约 **7m01s**
- API 调用：1 次（planner，无 audit），max_tokens=12000
- LLM 实际输出仅 `aggregated_refined_rubric_plan.json`（28 KB）；`aggregated_refined_rubric.json`（42 KB）与 `_mapping.json`（33 KB）由代码克隆/生成
- Retry：0

## 精确的 max_tokens 预算消耗

| 阶段 | 调用次数 | max_tokens/次 | 预算消耗 |
|---|---|---|---|
| Problem Analysis | 2 | 20,000 | 40,000 |
| Init Rubric | 7（含 1 失败） | 12,000 | 84,000 |
| Solution-CoEvolution（solver，有效） | 18 | 12,000 | 216,000 |
| Rubric Refinement（single-pass，有效） | 36 | 12,000 | 432,000 |
| Final Rubric Fusion | 1 | 12,000 | 12,000 |
| Rubric Aggregate | 1 | 12,000 | 12,000 |
| **合计（有效）** | **64** | — | **784,000** |
| **合计（含 1 失败调用）** | **65** | — | **796,000** |

## Token used 估算（无法精确的原因）

- 已检索本地会话存储：`.dsh` 的 `session.jsonl` 只记录 harness 层的工具调用与输出（`tool/call`、`tool/result`、`assistant/chunk` 等），没有 `usage` 字段；`.dsh/storages` 与 `deepseek-harness` 的 json/jsonl/log 也未发现 `prompt_tokens`/`completion_tokens`。
- 流水线脚本直连 `https://api.deepseek.com/chat/completions`，响应中的 `usage` 未落盘，无法事后精确恢复。
- 估算依据：各阶段输出文件字节数（中文为主，约 1 token ≈ 1.5–2.5 字节），completion tokens 估算区间见总览表。
- 若要未来精确统计：在 `call_chat_api` / `call_chat_api_json` 返回处把 `response_data["usage"]` 写入 per-stage usage 日志。

## Retry budget 实际使用

| 类型 | 预算 | 实际使用 |
|---|---|---|
| HTTP/网络/JSON 解析重试（`call_chat_api` 内部） | 3 次退避（共 4 次尝试） | 0 |
| JSON schema 重试（`call_chat_api_json`） | 3 次 | 0 |
| Init Rubric `--max-retry` | 3 | 0（API 级）；1 次任务级重跑（坏 JSON 结构） |
| ProcessingThread `max_retries` | 1 | 0 |
| Aggregated planner 重试 | 3 | 0 |
