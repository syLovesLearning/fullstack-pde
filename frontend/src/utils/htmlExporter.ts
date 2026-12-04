import type { EntityField, PdeSchema } from '../types/pde';

function esc(val: unknown): string {
  return String(val ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

function formatFieldSpec(f: EntityField): string {
  if (f.sourceType === 'external_api' && f.apiSource?.endpoint) {
    const dep = f.apiSource.dependsOn?.length ? ` · 依赖: ${f.apiSource.dependsOn.join(', ')}` : '';
    const path = f.apiSource.valuePath ? ` → 取值: <code>${esc(f.apiSource.valuePath)}</code>` : '';
    const trig = f.apiSource.trigger ? ` (${esc(f.apiSource.trigger)})` : '';
    return `<b>[${esc(f.apiSource.method)}]</b> <code>${esc(f.apiSource.endpoint)}</code>${path}${trig}${esc(dep)}`;
  }
  if (f.sourceType === 'computed' && f.computeSpec?.expression) {
    const dep = f.computeSpec.dependsOn?.length ? f.computeSpec.dependsOn.join(', ') : '-';
    const prec = f.computeSpec.precision ?? 2;
    return `公式: <code>${esc(f.computeSpec.expression)}</code> · 依赖: [${esc(dep)}] · 精度: ${prec}位${f.computeSpec.readonly !== false ? ' · 只读' : ''}`;
  }
  return esc(f.externalSourceDesc || f.interaction || '-');
}

export function exportStandaloneHtml(schema: PdeSchema): void {
  const ent = schema.domainModel.entities[0];
  const fields = ent?.fields || [];

  const fieldsRows = fields
    .map(
      (f) => `<tr>
        <td><code>${esc(f.key)}</code></td>
        <td><strong>${esc(f.label)}</strong></td>
        <td>${esc(f.type)}</td>
        <td>${f.required ? '是' : '否'}</td>
        <td>${esc(f.sourceType || 'user_input')}</td>
        <td>${formatFieldSpec(f)}${f.rule ? `<div class="sub-rule">校验: <code>${esc(f.rule)}</code></div>` : ''}</td>
        <td><span class="st st-${esc(f.statusState || 'confirmed')}">${esc(f.statusNote || f.statusState || '已确认')}</span></td>
      </tr>`,
    )
    .join('');

  const blocksRows = schema.blocks
    .map((b) => {
      const btns = [
        ...(b.props?.buttons || []),
        ...(b.props?.rowActions || []),
      ]
        .map((btn: any) => `<span class="pill">${esc(btn.label)}${btn.targetApi ? ` (${esc(btn.targetApi)})` : ''}</span>`)
        .join(' ');
      const bound = (b.props?.columns || b.props?.formFields || b.props?.displayFields || b.props?.fields || []).join(', ');
      return `<tr>
        <td><code>${esc(b.id)}</code></td>
        <td><strong>${esc(b.type)}</strong></td>
        <td>${esc(b.title)}</td>
        <td>x=${b.grid.x}, y=${b.grid.y}, w=${b.grid.w}, h=${b.grid.h}</td>
        <td>${bound ? `<code>${esc(bound)}</code>` : '-'} ${btns}</td>
      </tr>`;
    })
    .join('');

  const flowHtml = schema.workflow?.nodes?.length
    ? `<h2>三、审批流程节点与流转 (${esc(schema.workflow.name)})</h2>
       <table><thead><tr><th>节点 ID</th><th>类型</th><th>名称</th><th>配置</th></tr></thead>
       <tbody>${schema.workflow.nodes.map((n) => `<tr><td><code>${esc(n.id)}</code></td><td>${esc(n.type)}</td><td>${esc(n.title)}</td><td><code>${esc(JSON.stringify(n.config))}</code></td></tr>`).join('')}</tbody></table>`
    : '';

  const rawJson = JSON.stringify(schema, null, 2);

  const html = `<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <title>${esc(schema.meta.pageName)} - PDE 开发需求契约</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #f8fafc; color: #0f172a; margin: 0; padding: 28px; line-height: 1.55; }
    .doc { max-width: 1120px; margin: 0 auto; background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 28px; }
    h1 { margin: 0 0 6px; font-size: 22px; }
    h2 { margin: 24px 0 10px; font-size: 16px; border-left: 4px solid #2563eb; padding-left: 10px; }
    .meta-bar { display: flex; flex-wrap: wrap; gap: 10px; font-size: 12px; color: #475569; margin-bottom: 14px; }
    .meta-tag { background: #eff6ff; color: #1d4ed8; padding: 2px 8px; border-radius: 999px; font-weight: 600; }
    table { width: 100%; border-collapse: collapse; font-size: 12px; margin-bottom: 12px; }
    th, td { border: 1px solid #e2e8f0; padding: 8px 10px; text-align: left; vertical-align: top; }
    th { background: #f1f5f9; font-weight: 600; }
    code { background: #f1f5f9; padding: 1px 5px; border-radius: 4px; font-family: monospace; font-size: 11px; }
    .pill { display: inline-block; background: #f1f5f9; border: 1px solid #cbd5e1; padding: 1px 6px; border-radius: 4px; font-size: 11px; margin: 2px 4px 2px 0; }
    .sub-rule { margin-top: 4px; color: #b45309; font-size: 11px; }
    .st { padding: 2px 6px; border-radius: 4px; font-size: 11px; }
    .st-confirmed { background: #dcfce7; color: #15803d; }
    .st-pending_api, .st-pending_confirm { background: #fef3c7; color: #b45309; }
    .json-head { display: flex; justify-content: space-between; align-items: center; margin-top: 24px; }
    .copy-btn { padding: 6px 12px; background: #2563eb; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-size: 12px; }
    pre { background: #0f172a; color: #e2e8f0; padding: 14px; border-radius: 8px; font-size: 12px; overflow: auto; max-height: 460px; }
  </style>
</head>
<body>
  <div class="doc">
    <h1>${esc(schema.meta.pageName)}</h1>
    <div class="meta-bar">
      <span class="meta-tag">${esc(schema.meta.pageKind)}</span>
      <span>路由: <code>${esc(schema.meta.routePath)}</code></span>
      <span>版本: v${esc(schema.meta.version)}</span>
      <span>主实体: <code>${esc(ent?.name || '-')} (${esc(ent?.tableName || '-')})</code></span>
    </div>
    <p>${esc(schema.meta.prdSummary)}</p>

    <h2>一、页面区块与接口交互清单</h2>
    <table>
      <thead><tr><th>区块 ID</th><th>类型</th><th>标题</th><th>布局网格</th><th>绑定字段 / 动作接口</th></tr></thead>
      <tbody>${blocksRows || '<tr><td colspan="5">当前页面无网格区块</td></tr>'}</tbody>
    </table>

    <h2>二、字段数据契约（含接口来源与公式计算规范）</h2>
    <table>
      <thead><tr><th>字段 Key</th><th>中文名</th><th>类型</th><th>必填</th><th>来源类型</th><th>开发实现规范（接口 / 公式 / 校验）</th><th>确认状态</th></tr></thead>
      <tbody>${fieldsRows}</tbody>
    </table>

    ${flowHtml}

    <div class="json-head">
      <h2 style="margin:0;">完整开发契约 JSON (pde-spec-v1)</h2>
      <button class="copy-btn" onclick="navigator.clipboard.writeText(document.getElementById('pde-schema-data').textContent).then(()=>this.textContent='已复制 JSON')">一键复制开发 JSON</button>
    </div>
    <pre id="pde-schema-data">${esc(rawJson)}</pre>
  </div>
</body>
</html>`;

  const blob = new Blob([html], { type: 'text/html;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${schema.meta.pageId}_v${schema.meta.version}_spec.html`;
  a.click();
  URL.revokeObjectURL(url);
}
