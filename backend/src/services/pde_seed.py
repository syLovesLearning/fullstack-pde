"""PDE 默认演示种子数据：与前端 PDE v1.5 四类画布模板保持一致。"""

from copy import deepcopy
from typing import Any

_BASE_ENTITY: dict[str, Any] = {
    "entityId": "ent_quote_order",
    "name": "QuoteOrder",
    "tableName": "quote_orders",
    "fields": [
        {
            "key": "quote_no", "label": "单据编号", "type": "string", "required": True, "searchable": True,
            "interaction": "支持输入检索，新建时自动生成单号", "sourceType": "user_input", "statusState": "confirmed", "statusNote": "已确认",
        },
        {
            "key": "customer_name", "label": "客户名称", "type": "string", "required": True, "searchable": True,
            "interaction": "下拉搜索客户主数据并联动带出等级", "sourceType": "external_api",
            "externalSourceDesc": "GET /api/crm/customers", "statusState": "pending_api", "statusNote": "待补接口",
        },
        {
            "key": "total_amount", "label": "总金额(元)", "type": "decimal", "required": True,
            "interaction": "由明细行汇总，支持微调", "sourceType": "computed",
            "externalSourceDesc": "明细成本汇总", "statusState": "confirmed", "statusNote": "已确认",
        },
        {
            "key": "gross_margin", "label": "毛利率", "type": "decimal", "rule": ">= 0.15", "required": True,
            "interaction": "低于 0.15 时触发特批提示", "sourceType": "pending_confirm",
            "externalSourceDesc": "需确认税费口径", "statusState": "pending_confirm", "statusNote": "等待确认",
        },
        {
            "key": "status", "label": "审批状态", "type": "enum", "required": True, "searchable": True,
            "interaction": "随审批流状态机流转", "sourceType": "external_api",
            "externalSourceDesc": "流程引擎回调", "statusState": "confirmed", "statusNote": "已确认",
        },
    ],
}

_BASE_MOCK: dict[str, list[dict[str, Any]]] = {
    "ent_quote_order": [
        {"quote_no": "QT-202611-001", "customer_name": "华东智能装备", "total_amount": 486000, "gross_margin": 0.215, "status": "待主管审批"},
        {"quote_no": "QT-202611-002", "customer_name": "浙南精密制造", "total_amount": 920000, "gross_margin": 0.128, "status": "待总监特批"},
    ],
}


def build_default_pages(project_code: str = "proj_pde_demo") -> list[dict[str, Any]]:
    return [
        {
            "$schema": "pde-spec-v1",
            "meta": {
                "projectId": project_code, "pageId": "page_quote_list", "pageName": "业务单据审批工作台",
                "pageKind": "admin", "routePath": "/order/list", "version": "1.5.0", "prdSummary": "中后台列表与审批工作台。",
            },
            "domainModel": {"entities": [deepcopy(_BASE_ENTITY)]},
            "layout": {"gridCols": 12, "rowHeight": 44, "gap": 12},
            "blocks": [
                {
                    "id": "blk_btn_01", "type": "ButtonBar", "title": "动作栏", "grid": {"x": 0, "y": 0, "w": 12, "h": 2},
                    "bindEntity": "ent_quote_order",
                    "props": {
                        "align": "left",
                        "buttons": [
                            {"id": "b1", "label": "查询列表", "variant": "primary", "interaction": "刷新列表", "targetApi": "GET /api/orders", "confirmRequired": False},
                            {"id": "b2", "label": "新建单据", "variant": "default", "interaction": "跳转新建页", "targetApi": "POST /api/orders", "confirmRequired": False},
                        ],
                    },
                },
                {
                    "id": "blk_table_02", "type": "DataTable", "title": "业务单据列表", "grid": {"x": 0, "y": 2, "w": 8, "h": 7},
                    "bindEntity": "ent_quote_order",
                    "props": {"columns": ["quote_no", "customer_name", "total_amount", "gross_margin", "status"], "pagination": True},
                },
                {
                    "id": "blk_detail_03", "type": "DetailCard", "title": "审批详情", "grid": {"x": 8, "y": 2, "w": 4, "h": 7},
                    "bindEntity": "ent_quote_order",
                    "props": {"displayFields": ["quote_no", "customer_name", "gross_margin"], "alertRule": "gross_margin < 0.15"},
                },
            ],
            "workflow": {"workflowId": "wf_none", "name": "未启用", "nodes": [], "edges": []},
            "screenView": {"screenId": "scr_none", "title": "未启用", "canvas": {"width": 1920, "height": 1080, "theme": "dark-tech"}, "blocks": []},
            "mockData": deepcopy(_BASE_MOCK),
        },
        {
            "$schema": "pde-spec-v1",
            "meta": {
                "projectId": project_code, "pageId": "page_quote_form", "parentPageId": "page_quote_list",
                "pageName": "新建单据表单页", "pageKind": "form", "routePath": "/order/create",
                "version": "1.0.0", "prdSummary": "标准表单录入页面（业务单据审批工作台的子页面）。",
            },
            "domainModel": {"entities": [deepcopy(_BASE_ENTITY)]},
            "layout": {"gridCols": 12, "rowHeight": 44, "gap": 12},
            "blocks": [
                {"id": "blk_step_01", "type": "StepFlow", "title": "填报向导", "grid": {"x": 0, "y": 0, "w": 12, "h": 2}, "props": {"steps": ["基础信息", "毛利校验", "提交审批"], "currentStep": 0}},
                {"id": "blk_form_02", "type": "FormSection", "title": "单据表单", "grid": {"x": 0, "y": 2, "w": 12, "h": 7}, "bindEntity": "ent_quote_order", "props": {"columns": 2, "formFields": ["quote_no", "customer_name", "total_amount", "gross_margin"], "submitText": "提交保存"}},
            ],
            "workflow": {"workflowId": "wf_none", "name": "未启用", "nodes": [], "edges": []},
            "screenView": {"screenId": "scr_none", "title": "未启用", "canvas": {"width": 1920, "height": 1080, "theme": "dark-tech"}, "blocks": []},
            "mockData": deepcopy(_BASE_MOCK),
        },
        {
            "$schema": "pde-spec-v1",
            "meta": {
                "projectId": project_code, "pageId": "page_quote_flow", "pageName": "分级审批流程页",
                "pageKind": "flow", "routePath": "/order/flow", "version": "1.0.0", "prdSummary": "毛利率红线分流审批流编排。",
            },
            "domainModel": {"entities": [deepcopy(_BASE_ENTITY)]},
            "layout": {"gridCols": 12, "rowHeight": 44, "gap": 12},
            "blocks": [],
            "workflow": {
                "workflowId": "wf_quote_approval_v1", "name": "分级审批流",
                "nodes": [
                    {"id": "wf_start", "type": "start", "title": "提交单据", "position": {"x": 40, "y": 140}, "config": {}},
                    {"id": "wf_check", "type": "condition", "title": "毛利率 >= 15%?", "position": {"x": 240, "y": 140}, "config": {"expression": "gross_margin >= 0.15"}},
                    {"id": "wf_mgr", "type": "approval", "title": "部门主管审批", "position": {"x": 480, "y": 50}, "config": {"role": "sales_manager"}},
                    {"id": "wf_dir", "type": "approval", "title": "总监特批", "position": {"x": 480, "y": 230}, "config": {"role": "director"}},
                    {"id": "wf_end", "type": "end", "title": "审批归档", "position": {"x": 720, "y": 140}, "config": {}},
                ],
                "edges": [
                    {"id": "e1", "source": "wf_start", "target": "wf_check", "label": ""},
                    {"id": "e2", "source": "wf_check", "target": "wf_mgr", "label": "达标"},
                    {"id": "e3", "source": "wf_check", "target": "wf_dir", "label": "低毛利"},
                    {"id": "e4", "source": "wf_mgr", "target": "wf_end", "label": "通过"},
                    {"id": "e5", "source": "wf_dir", "target": "wf_end", "label": "特批通过"},
                ],
            },
            "screenView": {"screenId": "scr_none", "title": "未启用", "canvas": {"width": 1920, "height": 1080, "theme": "dark-tech"}, "blocks": []},
            "mockData": deepcopy(_BASE_MOCK),
        },
        {
            "$schema": "pde-spec-v1",
            "meta": {
                "projectId": project_code, "pageId": "page_quote_screen", "pageName": "业务实时监控大屏",
                "pageKind": "screen", "routePath": "/order/screen", "version": "1.0.0", "prdSummary": "管理层核心指标与趋势大屏。",
            },
            "domainModel": {"entities": [deepcopy(_BASE_ENTITY)]},
            "layout": {"gridCols": 12, "rowHeight": 44, "gap": 12},
            "blocks": [],
            "workflow": {"workflowId": "wf_none", "name": "未启用", "nodes": [], "edges": []},
            "screenView": {
                "screenId": "scr_quote_01", "title": "业务与审批实时监控大屏", "canvas": {"width": 1920, "height": 1080, "theme": "dark-tech"},
                "blocks": [
                    {"id": "scr_kpi_01", "type": "StatCards", "title": "核心指标总览", "grid": {"x": 0, "y": 0, "w": 12, "h": 2}, "props": {"items": [{"label": "本月业务总额", "value": "¥4,820,000"}, {"label": "平均毛利率", "value": "21.8%"}]}},
                    {"id": "scr_chart_01", "type": "ChartPanel", "title": "近14日业务趋势", "grid": {"x": 0, "y": 2, "w": 12, "h": 6}, "props": {"chartType": "line", "xAxis": "date", "yAxis": "total_amount"}},
                ],
            },
            "mockData": deepcopy(_BASE_MOCK),
        },
    ]
