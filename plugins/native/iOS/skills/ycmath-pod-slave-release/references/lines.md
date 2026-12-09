# 产线配置（lines）

权威数据：`config/lines.json`。由 `line_config.load_lines_config` / `get_line` 读取。

## 全局

| 字段 | 含义 |
|------|------|
| `gitlab_host` | 默认 `https://gitlab.yc345.tv`（可被 `GITLAB_HOST` / `YC_GITLAB_HOST` 覆盖） |
| `platform_specs_project_id` | 含 `YCPlatform` 的 pod 使用的 specs 仓库（默认 `1044`） |

## 三线 groups 表

| line | specs_project_id | host_project_id | groups（键 → GitLab group id） | 备注 |
|------|------------------|-----------------|--------------------------------|------|
| `middleschool` | `175` | `216` | `business`→89，`libraries`→85，`vendors`→68，`third`→71，`platform`→236 | 中学业务默认产线；含 `name_aliases` |
| `platform` | `1044` | `216` | `facadePods`→269，`privateLibs`→266，`middlewares`→2902 | 平台私有库（对齐 publish_platform.js） |
| `teacher` | `175` | `216` | `business`→135 | 教师线；与中学共用 specs `175`（对齐 publish_teacher.js） |

每条产线另有：

- `host_project_id` / `host_podfile_path`：主工程合入用（`integrate.py`）；三线暂均为 `216` / `Podfile`，若教师主工程不同只改 `lines.json`
- `groups`：`find_project_in_groups` / `--group` 批量操作的搜索范围
- `name_aliases`：CLI `--name` → 真实 pod / 仓库名

## specs 选择规则

`resolve_specs_project_id(config, line_cfg, pod_name)`：

- pod 名包含 `YCPlatform` → `config.platform_specs_project_id`（`1044`）
- 否则 → 当前 line 的 `specs_project_id`

## middleschool 别名（摘录）

| 输入 | 解析后 |
|------|--------|
| `UpdateVersionComponent` | `YCVersionCheckComponent` |
| `YCUtils` | `YCMathUtils` |

未命中 alias 时原样使用 `--name`。

## 改配置

只改 `config/lines.json`，勿在脚本里硬编码 group / specs id。改完跑：

```bash
cd ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-pod-slave-release/scripts
python3 test_line_config.py
```
