function escapeXml(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/"/g, '&quot;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

function camelId(value) {
  const text = String(value ?? 'node')
    .replace(/[^a-zA-Z0-9]+/g, ' ')
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .map((part, index) => {
      const lower = part.toLowerCase();
      return index === 0 ? lower : lower.charAt(0).toUpperCase() + lower.slice(1);
    })
    .join('');
  return text || 'node';
}

function pascalCase(value) {
  return String(value ?? 'Generated')
    .replace(/[^a-zA-Z0-9]+/g, ' ')
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join('') || 'Generated';
}

function nodeId(node) {
  const suffix = String(node.id ?? '')
    .replace(/[^0-9a-zA-Z]+/g, ' ')
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join('');
  return `${camelId(node.kind)}${suffix}`;
}

function bindingClassName(layoutName) {
  return `${pascalCase(layoutName)}Binding`;
}

function layoutSize(ref, fallback = 'wrap_content') {
  if (!ref) {
    return fallback;
  }
  if (ref.value == null) {
    return fallback;
  }
  return `${ref.value}dp`;
}

function widthValue(node) {
  if (node.layout?.sizingPolicy?.widthMode === 'match-parent') {
    return 'match_parent';
  }
  return layoutSize(node.layout.width, node.layout?.sizingPolicy?.widthMode === 'wrap-content' ? 'wrap_content' : 'wrap_content');
}

function heightValue(node) {
  if (node.layout?.sizingPolicy?.heightMode === 'match-parent') {
    return 'match_parent';
  }
  return layoutSize(node.layout.height, node.layout?.sizingPolicy?.heightMode === 'wrap-content' ? 'wrap_content' : 'wrap_content');
}

function textSize(ref) {
  return ref?.value == null ? null : `${ref.value}sp`;
}

function paddingValue(ref) {
  if (!ref || ref.value == null) {
    return '0dp';
  }
  return `${ref.value}dp`;
}

function collectText(node) {
  if (node.text?.value) {
    return node.text.value;
  }
  const textChild = (node.children ?? []).find((child) => child.kind === 'text' && child.text?.value);
  return textChild?.text?.value ?? node.name ?? '';
}

function effectiveText(node) {
  if (node.kind === 'button') {
    return (node.children ?? []).find((child) => child.kind === 'text')?.text ?? node.text;
  }
  return node.text;
}

function viewTag(node) {
  if (node.kind === 'text') {
    return 'com.yangcong345.defaulttext.DefaultText';
  }
  if (node.kind === 'button') {
    return node.component?.androidView ?? 'com.yangcong345.defaulttext.DefaultButton';
  }
  if (node.kind === 'image') {
    return 'ImageView';
  }
  return node.layout.orientation === 'horizontal' || node.layout.orientation === 'vertical' ? 'LinearLayout' : 'FrameLayout';
}

function hasShape(node) {
  return Boolean(node.visual?.backgroundColor || node.visual?.borderColor || node.visual?.borderRadius);
}

function shapeName(node) {
  return `figma_bg_${nodeId(node)}`.toLowerCase();
}

function renderAttributes(attributes, indent) {
  return attributes.map(([name, value]) => `${indent}${name}="${escapeXml(value)}"`).join('\n');
}

function pushMarginAttributes(attrs, node) {
  const margin = node.layout?.margin;
  if (!margin) {
    return;
  }
  if (margin.left?.value) {
    attrs.push(['android:layout_marginLeft', paddingValue(margin.left)]);
  }
  if (margin.top?.value) {
    attrs.push(['android:layout_marginTop', paddingValue(margin.top)]);
  }
  if (margin.right?.value) {
    attrs.push(['android:layout_marginRight', paddingValue(margin.right)]);
  }
  if (margin.bottom?.value) {
    attrs.push(['android:layout_marginBottom', paddingValue(margin.bottom)]);
  }
}

function renderNode(node, depth = 1) {
  const indent = '    '.repeat(depth);
  const childIndent = '    '.repeat(depth + 1);
  const tag = viewTag(node);
  const attrs = [
    ...(depth === 0 ? [['xmlns:android', 'http://schemas.android.com/apk/res/android']] : []),
    ['android:id', `@+id/${nodeId(node)}`],
    ['android:layout_width', widthValue(node)],
    ['android:layout_height', heightValue(node)],
  ];
  pushMarginAttributes(attrs, node);

  if (tag === 'LinearLayout') {
    attrs.push(['android:orientation', node.layout.orientation === 'horizontal' ? 'horizontal' : 'vertical']);
  }
  if (node.kind === 'text' || node.kind === 'button') {
    attrs.push(['android:text', collectText(node)]);
    const text = effectiveText(node);
    if (text?.color?.value) {
      attrs.push(['android:textColor', text.color.value]);
    }
    const size = textSize(text?.fontSize);
    if (size) {
      attrs.push(['android:textSize', size]);
    }
    attrs.push(['android:gravity', 'center']);
  }
  if (node.kind === 'image' && node.asset?.resourceName) {
    attrs.push(['android:src', `@drawable/${node.asset.resourceName}`]);
  }
  if (hasShape(node)) {
    attrs.push(['android:background', `@drawable/${shapeName(node)}`]);
  }
  if (node.layout?.padding) {
    attrs.push(['android:paddingLeft', paddingValue(node.layout.padding.left)]);
    attrs.push(['android:paddingTop', paddingValue(node.layout.padding.top)]);
    attrs.push(['android:paddingRight', paddingValue(node.layout.padding.right)]);
    attrs.push(['android:paddingBottom', paddingValue(node.layout.padding.bottom)]);
  }

  if (node.kind === 'button' || node.kind === 'text' || node.kind === 'image' || (node.children ?? []).length === 0) {
    return `${indent}<${tag}\n${renderAttributes(attrs, childIndent)} />`;
  }

  return [
    `${indent}<${tag}`,
    renderAttributes(attrs, childIndent),
    `${indent}>`,
    ...(node.children ?? []).map((child) => renderNode(child, depth + 1)),
    `${indent}</${tag}>`,
  ].join('\n');
}

function renderShape(node) {
  const radius = node.visual?.borderRadius?.value === 'capsule' ? '999dp' : `${node.visual?.borderRadius?.value ?? 0}dp`;
  const fill = node.visual?.backgroundColor?.value ?? '#00000000';
  const strokeWidth = node.visual?.borderWidth?.value;
  const strokeColor = node.visual?.borderColor?.value;
  const stroke =
    strokeWidth != null && strokeColor
      ? `\n    <stroke android:width="${strokeWidth}dp" android:color="${escapeXml(strokeColor)}" />`
      : '';

  return `<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android"
    android:shape="rectangle">
    <solid android:color="${escapeXml(fill)}" />
    <corners android:radius="${escapeXml(radius)}" />${stroke}
</shape>
`;
}

function collectShapeFiles(nodes) {
  return nodes.flatMap((node) => [
    ...(hasShape(node)
      ? [
          {
            path: `res/drawable/${shapeName(node)}.xml`,
            content: renderShape(node),
          },
        ]
      : []),
    ...collectShapeFiles(node.children ?? []),
  ]);
}

function tokenApplyLine(bindingName, node, field, property) {
  const ref = field;
  if (!ref?.androidProperty) {
    return null;
  }
  return `    binding.${bindingName}.${property} = ${ref.androidProperty}`;
}

function tokenPxExpression(ref, fallback = '0f') {
  return ref?.androidProperty ? `${ref.androidProperty}.toPx()` : fallback;
}

function renderDynamicBackgroundLines(bindingName, node) {
  const background = node.visual?.backgroundColor;
  const radius = node.visual?.borderRadius;
  const borderColor = node.visual?.borderColor;
  const borderWidth = node.visual?.borderWidth;
  if (!background?.androidProperty && !radius?.androidProperty && !borderColor?.androidProperty && !borderWidth?.androidProperty) {
    return [];
  }

  const lines = [`    binding.${bindingName}.background = GradientDrawable().apply {`];
  if (background?.androidProperty) {
    lines.push(`        setColor(${background.androidProperty}.toColorInt())`);
  }
  if (radius?.androidProperty) {
    if (radius.value === 'capsule' && node.layout?.height?.androidProperty) {
      lines.push(`        cornerRadius = ${node.layout.height.androidProperty}.toPx() / 2f`);
    } else {
      lines.push(`        cornerRadius = ${radius.androidProperty}.toPx()`);
    }
  }
  if (borderColor?.androidProperty || borderWidth?.androidProperty) {
    lines.push(
      `        setStroke(${tokenPxExpression(borderWidth)}.toInt(), ${borderColor?.androidProperty ?? '"#00000000"'}.toColorInt())`,
    );
  }
  lines.push('    }');
  return lines;
}

function tokenApplyLinesForRoots(rootNodes) {
  return rootNodes.flatMap((node) => collectApplyLines(node));
}

function collectApplyLines(node) {
  const bindingName = nodeId(node);
  const lines = [];
  const height = tokenApplyLine(bindingName, node, node.layout.height, 'customHeight');
  if (height) {
    lines.push(height);
  }
  if (node.kind === 'text' || node.kind === 'button') {
    const text = effectiveText(node);
    const fontSize = tokenApplyLine(bindingName, node, text.fontSize, 'textSize');
    if (fontSize) {
      lines.push(fontSize);
    }
    if (text.color?.androidProperty) {
      lines.push(`    binding.${bindingName}.setTextColor(${text.color.androidProperty}.toColorInt())`);
    }
  }
  if (node.layout.padding?.left?.androidProperty || node.layout.padding?.right?.androidProperty) {
    lines.push(`    binding.${bindingName}.setPadding(`);
    lines.push(`        ${node.layout.padding.left.androidProperty ?? '0f'}.toPx().toInt(),`);
    lines.push(`        ${node.layout.padding.top.androidProperty ?? '0f'}.toPx().toInt(),`);
    lines.push(`        ${node.layout.padding.right.androidProperty ?? '0f'}.toPx().toInt(),`);
    lines.push(`        ${node.layout.padding.bottom.androidProperty ?? '0f'}.toPx().toInt()`);
    lines.push('    )');
  }
  lines.push(...renderDynamicBackgroundLines(bindingName, node));
  if (node.kind === 'button') {
    return lines;
  }
  return [...lines, ...(node.children ?? []).flatMap((child) => collectApplyLines(child))];
}

function renderApplyTokens(ir) {
  const lines = [
    'import android.graphics.drawable.GradientDrawable',
    'import androidx.core.graphics.toColorInt',
    'import com.yangcong345.platform.utils.ext.customHeight',
    'import com.yangcong345.platform.utils.ext.toPx',
    'import com.yangcong345.platform.view_utils.figmaToCode.OITokens',
    '',
    `private fun apply${ir.target.outputName}Tokens() {`,
    ...tokenApplyLinesForRoots(ir.rootNodes),
    '}',
    '',
  ];
  return `${lines.join('\n')}\n`;
}

function renderActivity(ir) {
  const packageLine = ir.target.packageName ? `package ${ir.target.packageName}\n\n` : '';
  const binding = bindingClassName(ir.target.layoutName);
  const bindingImport = ir.target.packageName ? [`import ${ir.target.packageName}.databinding.${binding}`] : [];
  const applyLines = tokenApplyLinesForRoots(ir.rootNodes);
  const lines = [
    `${packageLine}import android.os.Bundle`,
    'import android.graphics.drawable.GradientDrawable',
    'import androidx.core.graphics.toColorInt',
    'import com.yangcong.scaffold.BaseActivity',
    ...bindingImport,
    'import com.yangcong345.platform.utils.ext.customHeight',
    'import com.yangcong345.platform.utils.ext.toPx',
    'import com.yangcong345.platform.view_utils.figmaToCode.OITokens',
    'import com.yangcong345.platform.view_utils.screen.ScreenMode',
    '',
    `class ${ir.target.className} : BaseActivity() {`,
    '',
    `    private val binding by lazy { ${binding}.inflate(layoutInflater) }`,
    '',
    '    override fun onCreate(savedInstanceState: Bundle?) {',
    '        super.onCreate(savedInstanceState)',
    '        setContentView(binding.root)',
    '        observeScreenSize()',
    '    }',
    '',
    '    override fun onScreenSizeChanged(screenMode: ScreenMode) {',
    '        super.onScreenSizeChanged(screenMode)',
    '        applyTokens()',
    '    }',
    '',
    '    private fun applyTokens() {',
    ...(applyLines.length > 0 ? applyLines.map((line) => `    ${line}`) : ['        // No matched OITokens were available for this Figma node.']),
    '        binding.root.requestLayout()',
    '    }',
    '}',
    '',
  ];
  return `${lines.join('\n')}\n`;
}

export function renderXmlOutputs(ir) {
  const root = ir.rootNodes[0];
  if (!root) {
    throw new Error('Android IR has no root node.');
  }

  const files = [
    {
      path: `res/layout/${ir.target.layoutName}.xml`,
      content: `<?xml version="1.0" encoding="utf-8"?>\n${renderNode(root, 0)}\n`,
    },
    {
      path: `${ir.target.outputName}ApplyTokens.kt`,
      content: renderApplyTokens(ir),
    },
    ...collectShapeFiles(ir.rootNodes),
  ];
  if (ir.target.outputMode === 'page' || ir.target.outputMode === 'activity') {
    files.push({
      path: `kotlin/${ir.target.className}.kt`,
      content: renderActivity(ir),
    });
  }

  return {
    files,
  };
}
