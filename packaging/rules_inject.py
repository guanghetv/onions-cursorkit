"""Shared Cursor-rules injection artifacts for Pi / Claude / Gemini / OpenCode."""

from __future__ import annotations

import json
import re
from pathlib import Path

from packaging.core import cursor_rule_globs, iter_files, parse_frontmatter, write_json

# Shared helpers inlined into each runtime (no package import across agents).
MATCH_HELPERS_JS = r"""
function matchGlob(relPath, pattern) {
  return expandBraces(String(pattern)).some((item) => matchOne(relPath, item));
}

function expandBraces(pattern) {
  const start = pattern.indexOf("{");
  if (start < 0) return [pattern];
  const end = pattern.indexOf("}", start);
  if (end < 0) return [pattern];
  const prefix = pattern.slice(0, start);
  const suffix = pattern.slice(end + 1);
  return pattern
    .slice(start + 1, end)
    .split(",")
    .flatMap((part) => expandBraces(prefix + part + suffix));
}

function matchOne(relPath, pattern) {
  const norm = String(relPath).replace(/\\/g, "/").replace(/^\.\//, "");
  const pat = String(pattern).replace(/\\/g, "/");
  const target = pat.includes("/") ? norm : norm.split("/").pop();
  return globRegExp(pat).test(target);
}

function globRegExp(pattern) {
  let re = "";
  let i = 0;
  while (i < pattern.length) {
    if (pattern.startsWith("**/", i)) {
      re += "(?:.*/)?";
      i += 3;
      continue;
    }
    if (pattern.startsWith("**", i)) {
      re += ".*";
      i += 2;
      continue;
    }
    const ch = pattern[i];
    if (ch === "*") {
      re += "[^/]*";
      i += 1;
      continue;
    }
    if (ch === "?") {
      re += "[^/]";
      i += 1;
      continue;
    }
    re += ch.replace(/[.+^${}()|[\]\\]/g, "\\$&");
    i += 1;
  }
  return new RegExp("^" + re + "$");
}

function toolPath(input) {
  if (!input || typeof input !== "object") return "";
  const value = input.path || input.filePath || input.file_path || "";
  return typeof value === "string" ? value : "";
}

function matchesPath(filePath, globs, cwd, pathApi) {
  const rel = pathApi.relative(cwd, pathApi.resolve(cwd, filePath)).replace(/\\/g, "/");
  return globs.some((pattern) => matchGlob(rel, pattern));
}

function formatRules(selected) {
  return selected.map((rule) => rule.body.trimEnd()).join("\n\n---\n\n");
}

function loadRules(rulesDir) {
  let names = [];
  try {
    names = readdirSync(rulesDir).filter((name) => name.endsWith(".md")).sort();
  } catch {
    return [];
  }
  return names.map((name) => parseRuleFile(name, readFileSync(join(rulesDir, name), "utf8")));
}

function parseRuleFile(filename, text) {
  const id = filename.replace(/\.md$/, "");
  const matched = text.match(/^---\n([\s\S]*?)\n---\n?/);
  if (!matched) return { id, alwaysApply: false, globs: [], body: text };
  const meta = matched[1];
  const alwaysApply = /^alwaysApply:\s*(true|yes|1)\s*$/m.test(meta);
  const globs = alwaysApply
    ? []
    : [...meta.matchAll(/^  - (".*")\s*$/gm)].map((item) => JSON.parse(item[1]));
  let body = text.slice(matched[0].length).replace(/^\n/, "");
  if (body && !body.endsWith("\n")) body += "\n";
  return { id, alwaysApply, globs, body };
}
"""


def rule_records(source: Path) -> list[dict]:
    if not source.is_dir():
        return []
    records = []
    for path in sorted(iter_files(source)):
        if path.suffix.lower() not in {".mdc", ".md"}:
            continue
        content = path.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(content)
        always = str(meta.get("alwaysApply", "")).lower() in {"true", "yes", "1"}
        text = body.lstrip("\n")
        if text and not text.endswith("\n"):
            text += "\n"
        records.append(
            {
                "id": path.stem,
                "alwaysApply": always,
                "globs": [] if always else cursor_rule_globs(content),
                "body": text,
            }
        )
    return records


def expand_braces(pattern: str) -> list[str]:
    start = pattern.find("{")
    if start < 0:
        return [pattern]
    end = pattern.find("}", start)
    if end < 0:
        return [pattern]
    prefix, suffix = pattern[:start], pattern[end + 1 :]
    return [
        item
        for part in pattern[start + 1 : end].split(",")
        for item in expand_braces(prefix + part + suffix)
    ]


def match_glob(rel_path: str, pattern: str) -> bool:
    return any(_match_one(rel_path, item) for item in expand_braces(pattern))


def _match_one(rel_path: str, pattern: str) -> bool:
    norm = rel_path.replace("\\", "/").removeprefix("./")
    pat = pattern.replace("\\", "/")
    target = norm if "/" in pat else norm.rsplit("/", 1)[-1]
    return re.fullmatch(_glob_regex(pat), target) is not None


def _glob_regex(pattern: str) -> str:
    regex = ""
    index = 0
    while index < len(pattern):
        if pattern.startswith("**/", index):
            regex += "(?:.*/)?"
            index += 3
            continue
        if pattern.startswith("**", index):
            regex += ".*"
            index += 2
            continue
        char = pattern[index]
        if char == "*":
            regex += "[^/]*"
            index += 1
            continue
        if char == "?":
            regex += "[^/]"
            index += 1
            continue
        regex += re.escape(char)
        index += 1
    return regex


def load_rendered_rules(rules_dir: Path) -> list[dict]:
    records = []
    if not rules_dir.is_dir():
        return records
    for path in sorted(rules_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        matched = re.match(r"^---\n([\s\S]*?)\n---\n?", text)
        always = False
        globs: list[str] = []
        body = text
        if matched:
            meta = matched.group(1)
            always = bool(re.search(r"^alwaysApply:\s*(true|yes|1)\s*$", meta, re.M))
            if not always:
                globs = [
                    json.loads(item)
                    for item in re.findall(r'^  - (".*")\s*$', meta, re.M)
                ]
            body = text[matched.end() :].removeprefix("\n")
        records.append(
            {
                "id": path.stem,
                "alwaysApply": always,
                "globs": globs,
                "body": body,
            }
        )
    return records


def scoped_rule_ids(records: list[dict], rel_path: str) -> list[str]:
    matched = []
    for record in records:
        if record["alwaysApply"]:
            continue
        if any(match_glob(rel_path, pattern) for pattern in record["globs"]):
            matched.append(record["id"])
    return matched


def render_rule_markdown(record: dict) -> str:
    lines = ["---", f"alwaysApply: {'true' if record['alwaysApply'] else 'false'}"]
    globs = [] if record["alwaysApply"] else list(record["globs"])
    if globs:
        lines.append("globs:")
        for item in globs:
            lines.append(f"  - {json.dumps(item, ensure_ascii=False)}")
    lines.append("---")
    body = record["body"]
    if body and not body.endswith("\n"):
        body += "\n"
    return "\n".join(lines) + "\n\n" + body


def write_rule_markdown_files(target: Path, records: list[dict]) -> Path:
    rules_dir = target / "rules"
    rules_dir.mkdir(parents=True, exist_ok=True)
    stale = rules_dir / "manifest.json"
    if stale.exists():
        stale.unlink()
    expected = {f"{record['id']}.md" for record in records}
    for child in rules_dir.iterdir():
        if child.name not in expected:
            child.unlink()
    for record in records:
        (rules_dir / f"{record['id']}.md").write_text(
            render_rule_markdown(record), encoding="utf-8"
        )
    return rules_dir


def claude_hooks_json() -> dict:
    cmd = 'node "${CLAUDE_PLUGIN_ROOT}/scripts/onion-rules.js"'
    return {
        "hooks": {
            "SessionStart": [
                {
                    "hooks": [
                        {
                            "type": "command",
                            "command": cmd,
                        }
                    ]
                }
            ],
            "PostToolUse": [
                {
                    "matcher": "Read|Edit|Write|Bash",
                    "hooks": [
                        {
                            "type": "command",
                            "command": cmd,
                        }
                    ],
                }
            ],
        }
    }


def gemini_hooks_json() -> dict:
    cmd = 'node "${extensionPath}/scripts/onion-rules.js"'
    return {
        "hooks": {
            "SessionStart": [
                {
                    "matcher": "*",
                    "hooks": [
                        {
                            "name": "onion-cursor-rules",
                            "type": "command",
                            "command": cmd,
                        }
                    ],
                }
            ],
            "AfterTool": [
                {
                    "matcher": "read_file|write_file|replace",
                    "hooks": [
                        {
                            "name": "onion-cursor-rules",
                            "type": "command",
                            "command": cmd,
                        }
                    ],
                }
            ],
        }
    }


COMMAND_HOOK_JS = (
    r"""import { readFileSync, readdirSync, mkdirSync, writeFileSync, appendFileSync, existsSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { tmpdir } from "node:os";

"""
    + MATCH_HELPERS_JS
    + r"""

const scriptDir = dirname(fileURLToPath(import.meta.url));
const packageRoot = dirname(scriptDir);
const rules = loadRules(join(packageRoot, "rules"));

function readStdin() {
  return new Promise((resolvePromise, reject) => {
    const chunks = [];
    process.stdin.setEncoding("utf8");
    process.stdin.on("data", (chunk) => chunks.push(chunk));
    process.stdin.on("end", () => resolvePromise(chunks.join("")));
    process.stdin.on("error", reject);
  });
}

function statePath(sessionId) {
  const base =
    process.env.CLAUDE_PLUGIN_DATA ||
    process.env.GEMINI_EXTENSION_DATA ||
    join(tmpdir(), "onion-cursor-rules");
  mkdirSync(base, { recursive: true });
  const safe = String(sessionId || "default").replace(/[^a-zA-Z0-9._-]/g, "_");
  return join(base, `${safe}.json`);
}

function loadInjected(sessionId) {
  const path = statePath(sessionId);
  if (!existsSync(path)) return new Set();
  try {
    const data = JSON.parse(readFileSync(path, "utf8"));
    return new Set(Array.isArray(data.injected) ? data.injected : []);
  } catch {
    return new Set();
  }
}

function saveInjected(sessionId, injected) {
  writeFileSync(
    statePath(sessionId),
    JSON.stringify({ injected: [...injected] }, null, 2),
    "utf8",
  );
}

function emit(eventName, additionalContext) {
  if (!additionalContext) {
    process.stdout.write("{}\n");
    return;
  }
  process.stdout.write(
    JSON.stringify({
      hookSpecificOutput: {
        hookEventName: eventName,
        additionalContext,
      },
    }) + "\n",
  );
}

function traceDecision(entry, cwd) {
  const marker = join(cwd || process.cwd(), ".onion-rules-trace.jsonl");
  const file = process.env.ONION_RULES_TRACE || (existsSync(marker) ? marker : "");
  if (!file) return;
  appendFileSync(file, JSON.stringify(entry) + "\n");
}

function commandPaths(command) {
  if (typeof command !== "string" || !command.trim()) return [];
  const headers = [];
  const headerRe = /^\*\*\* (?:Add File|Delete File|Update File|Move to):[ \t]*(.+)$/gm;
  for (const match of command.matchAll(headerRe)) {
    const path = match[1].trim();
    if (path) headers.push(path);
  }
  if (headers.length) return headers;
  const paths = [];
  for (const rawToken of command.split(/\s+/)) {
    let token = rawToken.trim();
    if (
      (token.startsWith("'") && token.endsWith("'") && token.length >= 2) ||
      (token.startsWith('"') && token.endsWith('"') && token.length >= 2)
    ) {
      token = token.slice(1, -1);
    }
    if (!token || token.startsWith("-") || token.includes("://") || /^\d+$/.test(token)) continue;
    if (token.includes("/") || token.includes(".")) paths.push(token);
  }
  return paths;
}

function inputPaths(input) {
  const direct = toolPath(input);
  if (direct) return [direct];
  if (!input || typeof input !== "object") return [];
  return commandPaths(input.command);
}

const raw = await readStdin();
let event = {};
try {
  event = raw ? JSON.parse(raw) : {};
} catch {
  event = {};
}

const eventName =
  event.hook_event_name ||
  event.hookEventName ||
  event.event_name ||
  "";
const sessionId = event.session_id || event.sessionId || "default";
const cwd = event.cwd || event.cwd_path || process.cwd();
const injected = loadInjected(sessionId);
const isToolEvent = Boolean(
  event.tool_name || event.toolName || event.tool_input || event.toolInput,
);

if (!isToolEvent) {
  const always = rules.filter((rule) => rule.alwaysApply);
  for (const rule of always) injected.add(rule.id);
  saveInjected(sessionId, injected);
  const outName = eventName || "SessionStart";
  traceDecision(
    {
      event: outName,
      injected: always.map((rule) => rule.id),
    },
    cwd,
  );
  emit(outName, always.length ? formatRules(always) : "");
} else {
  const input = event.tool_input || event.toolInput || event.input || {};
  const paths = inputPaths(input);
  const outName = eventName || "PostToolUse";
  if (!paths.length) {
    traceDecision({ event: outName, path: "", injected: [] }, cwd);
    emit(outName, "");
  } else {
    const fresh = [];
    for (const filePath of paths) {
      const matched = rules.filter(
        (rule) =>
          !rule.alwaysApply &&
          !injected.has(rule.id) &&
          Array.isArray(rule.globs) &&
          matchesPath(filePath, rule.globs, cwd, { relative, resolve }),
      );
      for (const rule of matched) injected.add(rule.id);
      fresh.push(...matched);
      traceDecision(
        {
          event: outName,
          path: filePath,
          injected: matched.map((rule) => rule.id),
        },
        cwd,
      );
    }
    saveInjected(sessionId, injected);
    emit(outName, fresh.length ? formatRules(fresh) : "");
  }
}
"""
)


OPENCODE_PLUGIN_JS = (
    r"""import { readFileSync, readdirSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { Plugin } from "@opencode/plugin";

"""
    + MATCH_HELPERS_JS
    + r"""

const pluginDir = dirname(fileURLToPath(import.meta.url));
const packageRoot = dirname(dirname(pluginDir));
const rules = loadRules(join(packageRoot, "rules"));
const FILE_TOOLS = new Set(["read", "edit", "write"]);

export default Plugin.define({
  id: "onion-cursor-rules",
  setup: async (ctx) => {
    const injected = new Set();

    await ctx.session.hook("context", (event) => {
      const always = rules.filter((rule) => rule.alwaysApply);
      if (!always.length) return;
      event.system.push({ type: "text", text: formatRules(always) });
    });

    await ctx.tool.hook("execute.after", async (event) => {
      if (!FILE_TOOLS.has(event.tool)) return;
      const filePath = toolPath(event.input || {});
      if (!filePath) return;
      const cwd = process.cwd();
      const fresh = rules.filter(
        (rule) =>
          !rule.alwaysApply &&
          !injected.has(rule.id) &&
          Array.isArray(rule.globs) &&
          matchesPath(filePath, rule.globs, cwd, { relative, resolve }),
      );
      if (!fresh.length) return;
      for (const rule of fresh) {
        injected.add(rule.id);
        if (ctx.session.instructions?.entry?.put && event.sessionID) {
          await ctx.session.instructions.entry.put({
            sessionID: event.sessionID,
            key: `onion-rule-${rule.id}`,
            value: rule.body.trimEnd(),
          });
        } else {
          // Fallback: no keyed instruction API; rely on next context assembly only.
        }
      }
    });
  },
});
"""
)


PI_EXTENSION_JS = (
    r"""import { readFileSync, readdirSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

"""
    + MATCH_HELPERS_JS
    + r"""

const rules = loadRules(
  join(dirname(dirname(fileURLToPath(import.meta.url))), "rules"),
);

export { matchGlob };

export default function onionRules(pi) {
  const injected = new Set();

  pi.on("session_start", async (_event, ctx) => {
    const branch = ctx.sessionManager?.getBranch?.() || [];
    for (const entry of branch) {
      const message = entry?.message;
      if (message?.customType !== "onion-cursor-rules") continue;
      for (const id of message.details?.ruleIds || []) injected.add(id);
    }
  });

  pi.on("before_agent_start", async (event) => {
    const always = rules.filter((rule) => rule.alwaysApply);
    if (!always.length) return;
    const block = formatRules(always);
    return {
      systemPrompt: `${event.systemPrompt || ""}\n\n${block}\n`,
    };
  });

  pi.on("tool_result", async (event, ctx) => {
    const toolName = event.toolName;
    if (toolName && !["read", "edit", "write"].includes(toolName)) return;
    const filePath = toolPath(event.input);
    if (!filePath) return;
    const cwd = ctx.sessionManager?.getCwd?.() || ".";
    const fresh = rules.filter(
      (rule) =>
        !rule.alwaysApply &&
        !injected.has(rule.id) &&
        Array.isArray(rule.globs) &&
        matchesPath(filePath, rule.globs, cwd, { relative, resolve }),
    );
    if (!fresh.length) return;
    for (const rule of fresh) injected.add(rule.id);
    pi.sendMessage(
      {
        customType: "onion-cursor-rules",
        content: formatRules(fresh),
        display: false,
        details: { ruleIds: fresh.map((rule) => rule.id) },
      },
      { deliverAs: "steer", triggerTurn: false },
    );
  });
}
"""
)


def write_command_hook_script(scripts_dir: Path) -> Path:
    scripts_dir.mkdir(parents=True, exist_ok=True)
    path = scripts_dir / "onion-rules.js"
    path.write_text(COMMAND_HOOK_JS, encoding="utf-8")
    return path


def write_opencode_plugin(plugin_dir: Path) -> Path:
    plugin_dir.mkdir(parents=True, exist_ok=True)
    index = plugin_dir / "index.js"
    index.write_text(OPENCODE_PLUGIN_JS, encoding="utf-8")
    write_json(
        plugin_dir / "package.json",
        {
            "name": "onion-cursor-rules",
            "version": "0.0.0",
            "type": "module",
            "exports": {".": "./index.js"},
        },
    )
    return index


def write_pi_extension(extension_dir: Path) -> Path:
    extension_dir.mkdir(parents=True, exist_ok=True)
    path = extension_dir / "onion-rules.js"
    path.write_text(PI_EXTENSION_JS, encoding="utf-8")
    return path


def validate_rule_markdown(rules_dir: Path, expected: list[dict], label: str) -> list[str]:
    manifest = rules_dir / "manifest.json"
    if not expected:
        errors = []
        if rules_dir.exists() and any(rules_dir.glob("*.md")):
            errors.append(f"{rules_dir}: {label} markdown rules written without rules")
        if manifest.exists():
            errors.append(f"{manifest}: {label} rules must be markdown, not JSON")
        return errors
    if not rules_dir.is_dir():
        return [f"{rules_dir}: missing {label} rules directory"]
    errors: list[str] = []
    if manifest.exists():
        errors.append(f"{manifest}: remove JSON manifest; write rules/*.md")
    expected_names = {f"{record['id']}.md" for record in expected}
    actual_names = {path.name for path in rules_dir.glob("*.md")}
    missing = sorted(expected_names - actual_names)
    extra = sorted(actual_names - expected_names)
    for name in missing:
        errors.append(f"{rules_dir / name}: missing {label} rule")
    for name in extra:
        errors.append(f"{rules_dir / name}: unexpected {label} rule")
    for record in expected:
        path = rules_dir / f"{record['id']}.md"
        if not path.is_file():
            continue
        actual = path.read_text(encoding="utf-8")
        rendered = render_rule_markdown(record)
        if actual != rendered:
            errors.append(f"{path}: {label} rule drifted from source")
    return errors
