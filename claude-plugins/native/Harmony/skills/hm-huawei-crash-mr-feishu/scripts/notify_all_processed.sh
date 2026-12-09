#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
REPORT_FILE=""
SELECTION_JSON=""

usage() {
  cat <<'EOF'
Usage:
  notify_all_processed.sh --report <report.json> --selection-json <json>
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --report)
      REPORT_FILE="${2:-}"
      shift 2
      ;;
    --selection-json)
      SELECTION_JSON="${2:-}"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "ERROR: unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ ! -f "${REPORT_FILE}" || -z "${SELECTION_JSON}" ]]; then
  usage >&2
  exit 2
fi

card_file="$(mktemp)"
trap 'rm -f "${card_file}"' EXIT

node -e '
const fs = require("fs");
const report = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
const selection = JSON.parse(process.argv[2]);
const outFile = process.argv[3];
if (selection.status !== "all_processed") {
  console.error(`ERROR: expected all_processed, got ${selection.status || "unknown"}`);
  process.exit(2);
}

const cleanText = (value, maxLen = 0) => {
  let text = String(value ?? "").replace(/\r?\n/g, " ").trim();
  if (maxLen > 0 && text.length > maxLen) {
    text = `${text.slice(0, Math.max(1, maxLen - 1))}…`;
  }
  return text;
};
const mrLabel = (url, iid) => {
  if (!url) return "";
  const number = iid || /\/merge_requests\/(\d+)/.exec(url)?.[1] || /\/mr\/(\d+)/.exec(url)?.[1];
  return `[MR${number ? ` !${number}` : ""}](${url})`;
};
const markerStatus = (marker) => {
  if (!marker || !fs.existsSync(marker)) return "已处理";
  const raw = fs.readFileSync(marker, "utf8").trim();
  if (/^https?:\/\//.test(raw)) return `已提交待处理 — ${mrLabel(raw)}`;
  try {
    const value = JSON.parse(raw);
    const result = (value.mrResults || []).find((item) => item.type === "app")
      || (value.mrResults || []).at(-1);
    return `已提交待处理${result?.mrUrl ? ` — ${mrLabel(result.mrUrl)}` : ""}`;
  } catch {
    return "已处理（本地完成记录）";
  }
};
const statusText = (issue, skipped) => {
  const delivery = issue.sharedDelivery || {};
  const reason = issue.processedReason || delivery.status || skipped?.reason || "";
  if (reason === "in_progress") return `修复中${delivery.mrUrl ? ` — ${mrLabel(delivery.mrUrl, delivery.mrIid)}` : ""}`;
  if (reason === "merged_waiting_release") {
    return `已修复待发版${delivery.mrUrl ? ` — ${mrLabel(delivery.mrUrl, delivery.mrIid)}` : ""}`;
  }
  if (skipped?.completedMarker) return markerStatus(skipped.completedMarker);
  if (reason === "external-har") return "第三方 HAR 无法规避（已跳过）";
  if (reason === "system-issue") return "不可修系统问题（已跳过）";
  return reason ? `已跳过 — ${reason}` : "已处理或跳过";
};

const skippedByRank = new Map((selection.skipped || []).map((item) => [item.rank, item]));
const issues = (report.issues || []).slice(0, 5);
const version = issues.find((issue) => issue.version)?.version
  || report.source?.requestedVersion
  || "未知";
const rows = issues.map((issue, index) => {
  const rank = index + 1;
  return {
    rank: `Top${rank}`,
    summary: cleanText(issue.title || issue.id || "未知崩溃", 80),
    count: Number(issue.crashCount || 0),
    status: cleanText(statusText(issue, skippedByRank.get(rank))),
  };
});

const elements = [
  {
    tag: "markdown",
    content: [
      `影响版本：${version}`,
      "原因：过去 7 天 Top 5 崩溃均已有处理结果或符合跳过条件，为避免重复修复，本次不创建分支和 MR。",
    ].join("\n"),
  },
  {
    tag: "table",
    page_size: 5,
    row_height: "low",
    header_style: {
      text_align: "left",
      text_size: "normal",
      background_style: "grey",
      text_color: "default",
      bold: true,
      lines: 1,
    },
    columns: [
      {
        name: "rank",
        display_name: "排名",
        width: "80px",
        data_type: "text",
        horizontal_align: "left",
      },
      {
        name: "summary",
        display_name: "崩溃摘要",
        width: "auto",
        data_type: "text",
        horizontal_align: "left",
      },
      {
        name: "count",
        display_name: "次数",
        width: "80px",
        data_type: "number",
        horizontal_align: "right",
      },
      {
        name: "status",
        display_name: "状态",
        width: "auto",
        data_type: "lark_md",
        horizontal_align: "left",
      },
    ],
    rows,
  },
];

const agcUrl = report.source?.url;
if (typeof agcUrl === "string" && /^https?:\/\//.test(agcUrl)) {
  elements.push({
    tag: "button",
    text: {
      tag: "plain_text",
      content: "打开 AGC 崩溃详情",
    },
    type: "primary",
    width: "default",
    size: "medium",
    behaviors: [
      {
        type: "open_url",
        default_url: agcUrl,
        pc_url: "",
        ios_url: "",
        android_url: "",
      },
    ],
  });
}

const payload = {
  msg_type: "interactive",
  card: {
    schema: "2.0",
    header: {
      title: {
        tag: "plain_text",
        content: "【鸿蒙线上崩溃检查完成：Top 5 均已处理或跳过】",
      },
      template: "blue",
    },
    body: {
      elements,
    },
  },
};

fs.writeFileSync(outFile, `${JSON.stringify(payload)}\n`);
' "${REPORT_FILE}" "${SELECTION_JSON}" "${card_file}"

"${SCRIPT_DIR}/feishu_webhook_post.sh" --card-file "${card_file}"
echo "FEISHU_ALL_PROCESSED_NOTIFICATION=sent"
