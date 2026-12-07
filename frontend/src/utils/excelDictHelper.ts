// 006c1: Excel 后端导出/导入的项目字典转译辅助 —— 纯函数，供 backendExporter 注入生成的 {slug}_excel.py。
// 导出：枚举 value 转译为中文 label；导入：中文 label 或原 value 统一映射回 value，非法枚举返回精确错误提示。
import type { EntityField } from '../types/pde';
import type { ProjectDictItem } from '../api/pdeDictClient';

/** 生成 Python 字典字面量（无内容时输出空 dict {}，保证未绑定字典时向后兼容） */
function pyDictOfDicts(data: Record<string, Record<string, string>>): string {
  const keys = Object.keys(data).sort();
  if (!keys.length) return '{}';
  const rows = keys.map((code) => {
    const inner = Object.entries(data[code])
      .map(([k, v]) => `${JSON.stringify(k)}: ${JSON.stringify(v)}`)
      .join(', ');
    return `    ${JSON.stringify(code)}: {${inner}}`;
  });
  return `{\n${rows.join(',\n')}\n}`;
}

/**
 * 扫描 fields 中含 dictCode 的字段，从 projectDicts 提取对应字典，生成两个 Python 常量：
 * DICT_VALUE_TO_LABEL / DICT_LABEL_TO_VALUE（均声明为 dict[str, dict[str, str]]，未绑定字典时为 {}）。
 */
export function buildExcelDictMapsPython(fields: EntityField[], projectDicts: ProjectDictItem[] = []): string {
  const codes = new Set<string>();
  for (const f of fields || []) {
    const code = String(f.dictCode || '').trim();
    if (code) codes.add(code);
  }
  const valueToLabel: Record<string, Record<string, string>> = {};
  const labelToValue: Record<string, Record<string, string>> = {};
  for (const code of codes) {
    const opts = (projectDicts || []).find((d) => d.dict_code === code)?.options || [];
    if (!opts.length) continue;
    const v2l: Record<string, string> = {};
    const l2v: Record<string, string> = {};
    for (const opt of opts) {
      v2l[String(opt.value)] = String(opt.label);
      l2v[String(opt.label)] = String(opt.value);
    }
    valueToLabel[code] = v2l;
    labelToValue[code] = l2v;
  }
  return [
    `DICT_VALUE_TO_LABEL: dict[str, dict[str, str]] = ${pyDictOfDicts(valueToLabel)}`,
    `DICT_LABEL_TO_VALUE: dict[str, dict[str, str]] = ${pyDictOfDicts(labelToValue)}`,
  ].join('\n');
}

/** 供 {slug}_excel.py 使用的 Python 辅助函数：_coerce_dict_value（导入校验映射）与 _format_dict_export（导出转译）。 */
export function buildExcelDictCoerceSnippet(): string {
  return `def _coerce_dict_value(raw: Any, spec: dict[str, Any]) -> tuple[Any, str | None]:
    """006c1: 导入字典转译 —— 允许填中文 label 或原 value，统一映射为 value；非法时返回错误与可选值提示。"""
    code = str(spec.get("dict_code") or "").strip()
    value_map = DICT_VALUE_TO_LABEL.get(code, {})
    label_map = DICT_LABEL_TO_VALUE.get(code, {})
    if not code or not value_map:
        return raw, None
    if isinstance(raw, list):
        out: list[Any] = []
        for item in raw:
            one, err = _coerce_dict_value(item, spec)
            if err:
                return None, err
            out.append(one)
        return out, None
    if raw is None:
        return raw, None
    text = str(raw).strip()
    if not text:
        return raw, None
    if text.startswith("[") or (spec.get("type") == "array" and ("," in text or "，" in text)):
        try:
            parsed = json.loads(text) if text.startswith("[") else [x.strip() for x in text.replace("，", ",").split(",") if x.strip()]
        except Exception:
            parsed = None
        if isinstance(parsed, list):
            return _coerce_dict_value(parsed, spec)
    if text in label_map:
        return label_map[text], None
    if text in value_map:
        return text, None
    allowed = "、".join(f"{v}({k})" for k, v in value_map.items())
    return None, f"字段「{spec['label']}」值无效({raw})，允许值: {allowed}"


def _format_dict_export(val: Any, spec: dict[str, Any]) -> Any:
    """006c1: 导出字典转译 —— 枚举 value 转译为中文 label；未绑定字典时原样返回。"""
    code = str(spec.get("dict_code") or "").strip()
    value_map = DICT_VALUE_TO_LABEL.get(code, {})
    if not code or not value_map:
        return val
    if isinstance(val, list):
        return [_format_dict_export(item, spec) for item in val]
    if val is None:
        return val
    return value_map.get(str(val), val)
`;
}
