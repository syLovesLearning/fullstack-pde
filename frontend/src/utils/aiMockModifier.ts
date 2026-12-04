import type { PdeSchema } from '../types/pde';

export function applySimulatedAiInstruction(page: PdeSchema, prompt: string): string {
  const text = prompt.trim();
  if (!text) return '请输入修改指令';

  if (text.includes('新增') && (text.includes('按钮') || text.includes('导出'))) {
    const targetBlk = page.blocks.find((b) => b.type === 'ButtonBar') || page.blocks[0];
    if (targetBlk && targetBlk.type === 'ButtonBar') {
      targetBlk.props.buttons = targetBlk.props.buttons || [];
      targetBlk.props.buttons.push({
        id: `ai_btn_${Date.now().toString().slice(-4)}`,
        label: text.includes('导出') ? '导出 Excel' : 'AI 动作按钮',
        variant: 'primary',
        interaction: `根据指令生成：${text}`,
        targetApi: 'POST /api/ai-action',
        confirmRequired: false
      });
      return `已为按钮栏新增动作：${text}`;
    }
  }

  if (text.includes('字段') || text.includes('列')) {
    const ent = page.domainModel.entities[0];
    if (ent) {
      const key = `ai_field_${Date.now().toString().slice(-3)}`;
      ent.fields.push({
        key,
        label: text.replace(/新增|字段|列/g, '').trim() || 'AI扩展字段',
        type: 'string',
        required: false,
        interaction: '由 AI 对话补充生成',
        sourceType: 'pending_confirm',
        externalSourceDesc: '待确认接口或来源',
        statusState: 'pending_confirm',
        statusNote: 'AI 模拟生成，待确认'
      });
      const tbl = page.blocks.find((b) => b.type === 'DataTable' || b.type === 'FormSection');
      if (tbl) {
        const propKey = tbl.type === 'DataTable' ? 'columns' : 'formFields';
        tbl.props[propKey] = [...(tbl.props[propKey] || []), key];
      }
      return `已新增字段并同步至当前页面区块：${key}`;
    }
  }

  if (text.includes('大屏') || text.includes('主题') || text.includes('浅色')) {
    page.screenView.canvas.theme = page.screenView.canvas.theme === 'dark-tech' ? 'light-clean' : 'dark-tech';
    return `已切换大屏主题为：${page.screenView.canvas.theme}`;
  }

  page.meta.prdSummary = `${page.meta.prdSummary} [AI补充: ${text}]`;
  return `已将需求要点写入页面 PRD 概述：${text}`;
}
