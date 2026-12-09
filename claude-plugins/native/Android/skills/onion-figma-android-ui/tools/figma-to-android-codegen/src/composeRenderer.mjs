function escapeKotlin(value) {
  return String(value ?? '').replace(/\\/g, '\\\\').replace(/"/g, '\\"');
}

function composableName(value) {
  const text = String(value ?? 'FigmaGenerated')
    .replace(/[^a-zA-Z0-9]+/g, ' ')
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join('');
  return text || 'FigmaGenerated';
}

function modifierParts(node) {
  const parts = ['Modifier'];
  if (node.layout.width?.androidProperty && node.layout.height?.androidProperty) {
    parts.push(`.size(width = ${node.layout.width.androidProperty}.dp, height = ${node.layout.height.androidProperty}.dp)`);
  } else if (node.layout.height?.androidProperty) {
    parts.push(`.height(${node.layout.height.androidProperty}.dp)`);
  } else if (node.layout.width?.androidProperty) {
    parts.push(`.width(${node.layout.width.androidProperty}.dp)`);
  }

  const padding = node.layout.padding;
  if (padding?.left?.androidProperty || padding?.right?.androidProperty || padding?.top?.androidProperty || padding?.bottom?.androidProperty) {
    parts.push(
      `.padding(start = ${(padding.left.androidProperty ?? '0f')}.dp, top = ${(padding.top.androidProperty ?? '0f')}.dp, end = ${(padding.right.androidProperty ?? '0f')}.dp, bottom = ${(padding.bottom.androidProperty ?? '0f')}.dp)`,
    );
  }

  const radius = node.visual?.borderRadius?.androidProperty;
  const background = node.visual?.backgroundColor?.androidProperty;
  if (background) {
    const shape = radius ? `, shape = RoundedCornerShape(${radius}.dp)` : '';
    parts.push(`.background(${background}.toComposeColor()${shape})`);
  }
  return parts.join('');
}

function renderText(node, depth) {
  const indent = '    '.repeat(depth);
  const args = [
    `text = "${escapeKotlin(node.text.value)}"`,
    `modifier = ${modifierParts(node)}`,
  ];
  if (node.text.color?.androidProperty) {
    args.push(`color = ${node.text.color.androidProperty}.toComposeColor()`);
  }
  if (node.text.fontSize?.androidProperty) {
    args.push(`fontSize = ${node.text.fontSize.androidProperty}.sp`);
  }
  if (node.text.fontWeight?.value) {
    args.push(`fontWeight = FontWeight(${node.text.fontWeight.value})`);
  }
  return `${indent}Text(\n${args.map((arg) => `${indent}    ${arg}`).join(',\n')}\n${indent})`;
}

function renderImage(node, depth) {
  const indent = '    '.repeat(depth);
  const painter =
    node.asset?.resourceName != null
      ? `painterResource(id = R.drawable.${node.asset.resourceName})`
      : 'painterResource(id = android.R.drawable.ic_menu_gallery)';
  return `${indent}Image(\n${indent}    painter = ${painter},\n${indent}    contentDescription = "${escapeKotlin(node.name)}",\n${indent}    modifier = ${modifierParts(node)}\n${indent})`;
}

function renderContainer(node, depth) {
  const indent = '    '.repeat(depth);
  const childDepth = depth + 1;
  const children = (node.children ?? []).map((child) => renderNode(child, childDepth)).join('\n');
  if (node.layout.orientation === 'horizontal') {
    return `${indent}Row(modifier = ${modifierParts(node)}, verticalAlignment = Alignment.CenterVertically) {\n${children}\n${indent}}`;
  }
  if (node.layout.orientation === 'vertical') {
    return `${indent}Column(modifier = ${modifierParts(node)}) {\n${children}\n${indent}}`;
  }
  return `${indent}Box(modifier = ${modifierParts(node)}) {\n${children}\n${indent}}`;
}

function effectiveText(node) {
  if (node.kind === 'button') {
    return (node.children ?? []).find((child) => child.kind === 'text')?.text ?? node.text;
  }
  return node.text;
}

function renderButton(node, depth) {
  const indent = '    '.repeat(depth);
  const text = effectiveText(node);
  const args = [`text = "${escapeKotlin(text.value || node.name)}"`];
  if (text.color?.androidProperty) {
    args.push(`color = ${text.color.androidProperty}.toComposeColor()`);
  }
  if (text.fontSize?.androidProperty) {
    args.push(`fontSize = ${text.fontSize.androidProperty}.sp`);
  }
  if (text.fontWeight?.value) {
    args.push(`fontWeight = FontWeight(${text.fontWeight.value})`);
  }
  return `${indent}Box(modifier = ${modifierParts(node)}, contentAlignment = Alignment.Center) {\n${indent}    Text(\n${args.map((arg) => `${indent}        ${arg}`).join(',\n')}\n${indent}    )\n${indent}}`;
}

function renderNode(node, depth = 1) {
  if (node.kind === 'text') {
    return renderText(node, depth);
  }
  if (node.kind === 'image') {
    return renderImage(node, depth);
  }
  if (node.kind === 'button') {
    return renderButton(node, depth);
  }
  return renderContainer(node, depth);
}

export function renderComposeOutputs(ir) {
  const name = composableName(ir.target.outputName);
  const body = ir.rootNodes.map((node) => renderNode(node, 1)).join('\n');
  const content = `import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.yangcong345.platform.view_utils.figmaToCode.OITokens

@Composable
fun ${name}(modifier: Modifier = Modifier) {
${body || '    Box(modifier = modifier)'}
}

@Preview(showBackground = true)
@Composable
private fun ${name}Preview() {
    ${name}()
}

private fun String.toComposeColor(): Color = Color(android.graphics.Color.parseColor(this))
`;

  return {
    files: [
      {
        path: `${name}.kt`,
        content,
      },
    ],
  };
}
