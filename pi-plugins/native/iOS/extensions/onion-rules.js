import { readFileSync, readdirSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";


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
