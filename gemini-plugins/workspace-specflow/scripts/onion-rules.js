import { readFileSync, readdirSync, mkdirSync, writeFileSync, appendFileSync, existsSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { tmpdir } from "node:os";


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
