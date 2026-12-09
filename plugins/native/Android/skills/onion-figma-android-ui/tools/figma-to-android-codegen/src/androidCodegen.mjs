import { buildAndroidIr } from './androidIr.mjs';
import { renderComposeOutputs } from './composeRenderer.mjs';
import { writeCodegenReport } from './codegenReport.mjs';
import { renderXmlOutputs } from './xmlRenderer.mjs';

function emptyManifest() {
  return {
    schemaVersion: 1,
    assets: [],
    summary: {
      total: 0,
      exported: 0,
      skipped: 0,
    },
  };
}

export function generateAndroidOutputs(model, tokenResult, options = {}) {
  const ir = buildAndroidIr(model, tokenResult, {
    assetManifest: options.assetManifest ?? emptyManifest(),
    packageName: options.packageName,
    outputName: options.outputName,
    className: options.className,
    layoutName: options.layoutName,
    outputMode: options.outputMode,
  });
  const xml = renderXmlOutputs(ir);
  const compose = renderComposeOutputs(ir);
  const report = writeCodegenReport({
    ir,
    xmlFiles: xml.files,
    composeFiles: compose.files,
  });

  return {
    ir,
    xml,
    compose,
    report,
  };
}
