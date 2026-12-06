# 项目长期记忆 — thNylHx/Tools

## 规则更新来源优先级（2026-12-05 更新，当前有效）

用户于 2026-12-05 明确：**ikelee 为主要更新来源，loonlab 为辅助来源**。

1. `ikelee`：主要更新来源，优先采用。
2. `loonlab`：辅助更新来源，用于补充、核对。

历史（已被取代）：2026-12-01 至 12-04 的多轮任务中，用户设定的优先级相反——loonlab 为主要来源、ikelee 为辅助。以 2026-12-05 的上述约定为准。

注：模块识别一律以来源文件头部的 `#!name=` 为准，不以文件名判断。此约定在多轮任务中稳定，继续有效。

## 目标文件

- 规则聚合目标文件：`Surge/Module/Blockads.sgmodule`。
- 来源目录：`Surge/ikelee/`、`Surge/loonlab/`（均按 App 拆分的独立模块）。
- 目标文件为聚合模块（6 个 section：Rule / URL Rewrite / Body Rewrite / Map Local / Script / MITM），按 A-Z 分组，模块段按 `# App名` 注释分段。
- 该文件的 `#!date`：2026-12-06 用户明确要求「更改完成后按修改时间修改」。此后每次改动 Blockads.sgmodule 后，需同步把 `#!date` 更新为写入时刻（与文件 mtime 秒级一致），再提交。历史：曾由 auto sync 自动维护，2026-12-04 曾手动同步一次被覆盖，属旧约定，已被取代。

## 文件格式注意

- `Surge/Module/Blockads.sgmodule`：UTF-8 无 BOM，LF 换行，仓库存储与工作区一致。
- `README.md`：工作区与仓库均为 LF（2026-12-05 实测工作区 0 CRLF；局部 `core.autocrlf=input`，全局 true）。改写时按当前文件实际换行符保持 LF，写入后核对 0 CRLF。
- 分组格式约定（2026-12-04 用户确认）：每个 `# ======= X ======= #` 分组内部不留空行（组头紧接内容、模块间无空行），分组之间保留 1 个空行，section 之间保留原有空行。

## Git 提交约定

- 遵循 `D:\AiWork\AGENT_RULES\GIT_AGENTS.md`：提交格式 `<type>: <中文说明>`，使用 `git -c` 单次配置 `github-actions[bot]` 署名，不写全局配置。
- 默认不自动 Push，需用户明确授权。
