#!/usr/bin/env bash
# sessionStart：注入踩坑库路径；强调写后编译/逻辑自检须先 pitfall-search 再修。
set -euo pipefail
cat <<'EOF'
{
  "additional_context": "YCMath 踩坑库闭环：1) 开写前可扫 `~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/references/pitfalls/`；2) 写完代码后编译/逻辑自检发现问题 → 先跑 `python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/scripts/pitfall-search.py --error \"…\"`，命中则按 fix_hint 修复并复检；3) 纠错沉淀：价值判定+`pitfall-dedup.py` 查重，有价值才写入 ui/biz-pitfalls。详见 ycmath-ios-dev-assistant SKILL「踩坑库钩子」。"
}
EOF
