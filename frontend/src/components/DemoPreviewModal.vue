<template>
  <div class="demo-overlay">
    <header class="demo-header">
      <div class="dh-left">
        <button
          v-if="pageHistory.length"
          type="button"
          class="back-nav-btn"
          @click="goBackPage"
        >
          ← 返回上一页 ({{ pageHistory[pageHistory.length - 1].page.meta.pageName }})
        </button>
        <span class="demo-badge">▶ 实时交互演示模式</span>
        <strong>{{ activePage.meta.pageName }}</strong>
        <div class="mode-pills" title="切换当前页面的运行模式（新增 / 编辑 / 查看只读）">
          <button type="button" :class="{ active: activePageMode === 'create' }" @click="switchMainPageMode('create')">新增态</button>
          <button type="button" :class="{ active: activePageMode === 'edit' }" @click="switchMainPageMode('edit')">编辑态</button>
          <button type="button" :class="{ active: activePageMode === 'view' }" @click="switchMainPageMode('view')">只读态</button>
        </div>
        <span v-if="modalStack.length" class="breadcrumb-tip">（当前已打开 {{ modalStack.length }} 层子页面弹窗）</span>
      </div>
      <div class="dh-right">
        <select v-model="previewRole" class="rbac-sel" title="预览角色（RBAC 按钮显隐/只读裁剪）">
          <option v-for="r in RBAC_ROLES" :key="r" :value="r">👤 预览角色: {{ r }}</option>
        </select>
        <select v-model="previewGroup" class="rbac-sel" title="预览分组（RBAC 字段级裁剪）">
          <option v-for="g in RBAC_GROUPS" :key="g" :value="g">👥 预览分组: {{ g }}</option>
        </select>
        <button class="tool-btn" :class="{ active: showMockDrawer }" @click="showMockDrawer = !showMockDrawer">
          🗄️ Mock 数据与接口模拟 ({{ apiLogs.length }})
        </button>
        <button class="tool-btn" @click="regenerateMock(5)">🎲 重新生成 5 条 Mock</button>
        <button class="close-demo-btn" @click="$emit('close')">✕ 退出演示</button>
      </div>
    </header>

    <div v-if="toastMsg" class="demo-toast">{{ toastMsg }}</div>

    <div class="demo-body">
      <!-- 主页面渲染区 -->
      <main class="demo-stage">
        <div class="stage-container">
          <!-- 007b: 绑定审批流时在主画布顶部渲染演示态审批栏（真运行分流/通过/驳回） -->
          <DemoWorkflowBar
            v-if="boundFlowPage"
            :workflow="boundFlowPage.workflow"
            :current-status="workflowStatus"
            :role="previewRole"
            :row="workflowRow"
            @action="handleWorkflowAction"
          />
          <!-- 页面顶部面包屑/返回条（跳转后方便在页面内直接返回） -->
          <div v-if="pageHistory.length" class="stage-breadcrumb">
            <button type="button" class="inline-back-btn" @click="goBackPage">
              ← 返回「{{ pageHistory[pageHistory.length - 1].page.meta.pageName }}」
            </button>
            <span class="bc-sep">/</span>
            <span class="bc-cur">{{ activePage.meta.pageName }}</span>
          </div>

          <div v-for="blk in activePage.blocks" :key="blk.id" class="demo-card">
            <div class="dc-title">{{ blk.title }}</div>

            <!-- 0. TabGroup 多标签页容器 -->
            <div v-if="blk.type === 'TabGroup'" class="rt-tabgroup">
              <div class="rt-tg-bar">
                <button
                  v-for="tb in blk.props.tabs || []"
                  :key="tb.id"
                  type="button"
                  class="rt-tg-tab"
                  :class="{ active: getActiveTabId(blk) === tb.id }"
                  @click="blk.props.activeTabId = tb.id; loadPageRuntimeState(activePage)"
                >
                  {{ tb.label }}
                </button>
              </div>
              <div class="rt-tg-body">
                <div v-for="sub in getActiveTabBlocks(blk)" :key="sub.id" class="rt-sub-card">
                  <div class="dc-sub-title">{{ sub.title }}</div>

                  <div v-if="sub.type === 'ButtonBar'" class="dc-btn-bar">
                    <button
                      v-for="btn in visibleBtns(sub.props.buttons)"
                      :key="btn.id"
                      type="button"
                      class="rt-btn"
                      :class="btn.variant || 'default'"
                      @click="triggerButton(btn)"
                    >
                      {{ btn.label }}
                    </button>
                  </div>

                  <div v-else-if="sub.type === 'FilterBar'" class="dc-filter">
                    <div v-for="fk in sub.props.fields || sub.props.filterFields || []" :key="fk" class="df-item">
                      <label>{{ getFieldLabel(activePage, fk) }}</label>
                      <input
                        v-model="filterState[fk]"
                        :placeholder="`请输入${getFieldLabel(activePage, fk)}`"
                        @input="onFieldTrigger(activePage, fk, filterState[fk], 'onChange')"
                        @keyup.enter="handleFilterSearch"
                      />
                    </div>
                    <div class="df-ops">
                      <button type="button" class="rt-btn primary" @click="handleFilterSearch">查询</button>
                      <button type="button" class="rt-btn default" @click="handleFilterReset">重置</button>
                    </div>
                  </div>

                  <div v-else-if="sub.type === 'DataTable'" class="dc-table-wrap">
                    <table class="rt-table">
                      <thead>
                        <tr>
                          <th style="width: 34px; text-align: center;">
                            <input type="checkbox" :checked="isAllSelected" @change="toggleSelectAll" />
                          </th>
                          <th v-if="visibleBtns(sub.props.rowActions).length">操作</th>
                          <th v-for="col in visibleCols(activePage, sub.props.columns)" :key="col">{{ getFieldLabel(activePage, col) }}</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr v-for="(row, rIdx) in displayedRows" :key="row.id || rIdx" :class="{ selected: selectedRowIds.includes(row.id ?? rIdx) }">
                          <td style="text-align: center;">
                            <input type="checkbox" :checked="selectedRowIds.includes(row.id ?? rIdx)" @change="toggleSelectRow(row.id ?? rIdx)" />
                          </td>
                          <td v-if="(sub.props.rowActions || []).length" class="act-td">
                            <button
                              v-for="act in visibleBtns(sub.props.rowActions)"
                              :key="act.id"
                              type="button"
                              class="mini-rt-btn"
                              :class="act.variant || 'default'"
                              @click="triggerButton(act, row)"
                            >
                              {{ act.label }}
                            </button>
                          </td>
                          <td v-for="col in visibleCols(activePage, sub.props.columns)" :key="col">
                            <template v-for="tag in [resolveDictTag(activePage, col, row[col])]" :key="col + '_tag'">
                              <span v-if="tag" class="dict-tag" :class="tag.color">{{ tag.label }}</span>
                              <span v-else>{{ row[col] ?? '-' }}</span>
                            </template>
                            <button
                              v-for="cb in sub.props.columnButtons?.[col] || []"
                              :key="cb.id"
                              type="button"
                              class="mini-rt-btn"
                              :class="cb.variant || 'default'"
                              @click="triggerButton(cb, row)"
                            >
                              {{ cb.label }}
                            </button>
                          </td>
                        </tr>
                      </tbody>
                    </table>
                  </div>

                  <div v-else-if="sub.type === 'FormSection'" class="dc-form">
                    <div class="rt-form-grid" :style="{ gridTemplateColumns: `repeat(${sub.props.columns || 2}, 1fr)` }">
                      <template v-for="fk in sub.props.formFields || []" :key="fk">
                        <div
                          v-if="fieldStates[fk]?.visible !== false && canReadField(getFieldObj(activePage, fk))"
                          class="rt-form-cell"
                          :class="{ 'full-span': getFieldObj(activePage, fk)?.uiComponent === 'textarea' }"
                        >
                          <label>
                            {{ getFieldLabel(activePage, fk) }}
                            <span v-if="fieldStates[fk]?.required ?? getFieldObj(activePage, fk)?.required" class="req">*</span>
                            <span v-if="getFieldObj(activePage, fk)?.sourceType === 'computed'" class="calc-tag">自动计算</span>
                            <span v-else-if="getFieldObj(activePage, fk)?.sourceType === 'external_api'" class="api-tag">接口回填</span>
                          </label>
                          <select
                            v-if="getFieldObj(activePage, fk)?.uiComponent === 'select'"
                            v-model="formState[fk]"
                            :disabled="isFieldReadonly(getFieldObj(activePage, fk), activePageMode, fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(activePage, fk))"
                            @change="onFieldTrigger(activePage, fk, formState[fk], 'onChange')"
                          >
                            <option value="">请选择{{ getFieldLabel(activePage, fk) }}</option>
                            <option v-for="opt in resolveFieldDictOptions(activePage, fk)" :key="String(opt.value)" :value="opt.value">{{ opt.label }}</option>
                          </select>
                          <div v-else-if="getFieldObj(activePage, fk)?.uiComponent === 'relation_picker'" class="rp-cell">
                            <input :value="formState[fk]" readonly placeholder="请选择..." :disabled="isFieldReadonly(getFieldObj(activePage, fk), activePageMode, fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(activePage, fk))" />
                            <button type="button" class="rp-pick-btn" :disabled="isFieldReadonly(getFieldObj(activePage, fk), activePageMode, fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(activePage, fk))" @click="openRelationPicker('main', fk)">🔍 选择</button>
                          </div>
                          <textarea
                            v-else-if="getFieldObj(activePage, fk)?.uiComponent === 'textarea'"
                            v-model="formState[fk]"
                            rows="2"
                            :disabled="isFieldReadonly(getFieldObj(activePage, fk), activePageMode, fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(activePage, fk))"
                            :placeholder="`请输入${getFieldLabel(activePage, fk)}`"
                            @input="onFieldTrigger(activePage, fk, formState[fk], 'onChange')"
                            @blur="onFieldTrigger(activePage, fk, formState[fk], 'onBlur')"
                          ></textarea>
                          <input
                            v-else-if="getFieldObj(activePage, fk)?.uiComponent === 'number' || getFieldObj(activePage, fk)?.type === 'decimal'"
                            v-model.number="formState[fk]"
                            type="number"
                            step="any"
                            :disabled="isFieldReadonly(getFieldObj(activePage, fk), activePageMode, fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(activePage, fk))"
                            :placeholder="`请输入${getFieldLabel(activePage, fk)}`"
                            @input="onFieldTrigger(activePage, fk, formState[fk], 'onChange')"
                            @blur="onFieldTrigger(activePage, fk, formState[fk], 'onBlur')"
                          />
                          <input
                            v-else-if="getFieldObj(activePage, fk)?.uiComponent === 'date'"
                            v-model="formState[fk]"
                            type="date"
                            :disabled="isFieldReadonly(getFieldObj(activePage, fk), activePageMode, fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(activePage, fk))"
                            @change="onFieldTrigger(activePage, fk, formState[fk], 'onChange')"
                          />
                          <input
                            v-else
                            v-model="formState[fk]"
                            :disabled="isFieldReadonly(getFieldObj(activePage, fk), activePageMode, fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(activePage, fk))"
                            :placeholder="`请输入${getFieldLabel(activePage, fk)}`"
                            @input="onFieldTrigger(activePage, fk, formState[fk], 'onChange')"
                            @blur="onFieldTrigger(activePage, fk, formState[fk], 'onBlur')"
                            @keyup.enter="onFieldTrigger(activePage, fk, formState[fk], 'onEnter')"
                          />
                        </div>
                      </template>
                    </div>
                    <div class="rt-form-footer">
                      <button type="button" class="rt-btn primary" @click="submitFormMock(sub)">
                        {{ sub.props.submitText || '提交保存' }}
                      </button>
                    </div>
                  </div>

                  <div v-else-if="sub.type === 'StatCards'" class="rt-kpi-row">
                    <div v-for="it in sub.props.items || []" :key="it.label" class="rt-kpi">
                      <strong>{{ it.value }}</strong>
                      <span>{{ it.label }}</span>
                    </div>
                  </div>

                  <div v-else-if="sub.type === 'StepFlow'" class="rt-steps">
                    <span v-for="(st, idx) in sub.props.steps || []" :key="idx" class="rt-step" :class="{ active: idx === (sub.props.currentStep ?? 0) }">
                      {{ idx + 1 }}. {{ st }}
                    </span>
                  </div>

                  <div v-else class="rt-detail-grid">
                    <div v-for="df in sub.props.displayFields || []" :key="df" class="rt-detail-item">
                      <span>{{ getFieldLabel(activePage, df) }}：</span>
                      <strong>{{ formState[df] ?? displayedRows[0]?.[df] ?? '-' }}</strong>
                    </div>
                  </div>
                </div>
                <div v-if="!getActiveTabBlocks(blk).length" class="empty-td">当前 Tab 暂无子区块</div>
              </div>
            </div>

            <!-- 1. ButtonBar -->
            <div v-else-if="blk.type === 'ButtonBar'" class="dc-btn-bar">
              <button
                v-for="btn in visibleBtns(blk.props.buttons)"
                :key="btn.id"
                type="button"
                class="rt-btn"
                :class="btn.variant || 'default'"
                @click="triggerButton(btn)"
              >
                {{ btn.label }}
              </button>
            </div>

            <!-- 2. FilterBar -->
            <div v-else-if="blk.type === 'FilterBar'" class="dc-filter">
              <div v-for="fk in blk.props.fields || blk.props.filterFields || []" :key="fk" class="df-item">
                <label>{{ getFieldLabel(activePage, fk) }}</label>
                <input
                  v-model="filterState[fk]"
                  :placeholder="`请输入${getFieldLabel(activePage, fk)}`"
                  @input="onFieldTrigger(activePage, fk, filterState[fk], 'onChange')"
                  @keyup.enter="handleFilterSearch"
                />
              </div>
              <div class="df-ops">
                <button type="button" class="rt-btn primary" @click="handleFilterSearch">查询</button>
                <button type="button" class="rt-btn default" @click="handleFilterReset">重置</button>
              </div>
            </div>

            <!-- 3. DataTable -->
            <div v-else-if="blk.type === 'DataTable'" class="dc-table-wrap">
              <table class="rt-table">
                <thead>
                  <tr>
                    <th style="width: 34px; text-align: center;">
                      <input type="checkbox" :checked="isAllSelected" @change="toggleSelectAll" />
                    </th>
                    <th v-if="visibleBtns(blk.props.rowActions).length">操作</th>
                    <th v-for="col in visibleCols(activePage, blk.props.columns)" :key="col">{{ getFieldLabel(activePage, col) }}</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(row, rIdx) in displayedRows" :key="row.id || rIdx" :class="{ selected: selectedRowIds.includes(row.id ?? rIdx) }">
                    <td style="text-align: center;">
                      <input type="checkbox" :checked="selectedRowIds.includes(row.id ?? rIdx)" @change="toggleSelectRow(row.id ?? rIdx)" />
                    </td>
                    <td v-if="(blk.props.rowActions || []).length" class="act-td">
                      <button
                        v-for="act in visibleBtns(blk.props.rowActions)"
                        :key="act.id"
                        type="button"
                        class="mini-rt-btn"
                        :class="act.variant || 'default'"
                        @click="triggerButton(act, row)"
                      >
                        {{ act.label }}
                      </button>
                    </td>
                    <td v-for="col in visibleCols(activePage, blk.props.columns)" :key="col">
                      <template v-for="tag in [resolveDictTag(activePage, col, row[col])]" :key="col + '_tag'">
                        <span v-if="tag" class="dict-tag" :class="tag.color">{{ tag.label }}</span>
                        <span v-else>{{ row[col] ?? '-' }}</span>
                      </template>
                      <button
                        v-for="cb in blk.props.columnButtons?.[col] || []"
                        :key="cb.id"
                        type="button"
                        class="mini-rt-btn"
                        :class="cb.variant || 'default'"
                        @click="triggerButton(cb, row)"
                      >
                        {{ cb.label }}
                      </button>
                    </td>
                  </tr>
                  <tr v-if="!displayedRows.length">
                    <td :colspan="visibleCols(activePage, blk.props.columns).length + 2" class="empty-td">暂无匹配数据，可点击右上角「重新生成 5 条 Mock」</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <!-- 4. FormSection -->
            <div v-else-if="blk.type === 'FormSection'" class="dc-form">
              <div class="rt-form-grid" :style="{ gridTemplateColumns: `repeat(${blk.props.columns || 2}, 1fr)` }">
                <template v-for="fk in blk.props.formFields || []" :key="fk">
                  <div
                    v-if="fieldStates[fk]?.visible !== false && canReadField(getFieldObj(activePage, fk))"
                    class="rt-form-cell"
                    :class="{ 'full-span': getFieldObj(activePage, fk)?.uiComponent === 'textarea' }"
                  >
                    <label>
                      {{ getFieldLabel(activePage, fk) }}
                      <span v-if="fieldStates[fk]?.required ?? getFieldObj(activePage, fk)?.required" class="req">*</span>
                      <span v-if="getFieldObj(activePage, fk)?.sourceType === 'computed'" class="calc-tag">自动计算</span>
                            <span v-else-if="getFieldObj(activePage, fk)?.sourceType === 'external_api'" class="api-tag">接口回填</span>
                    </label>
                    <select
                      v-if="getFieldObj(activePage, fk)?.uiComponent === 'select'"
                      v-model="formState[fk]"
                      :disabled="isFieldReadonly(getFieldObj(activePage, fk), activePageMode, fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(activePage, fk))"
                      @change="onFieldTrigger(activePage, fk, formState[fk], 'onChange')"
                    >
                      <option value="">请选择{{ getFieldLabel(activePage, fk) }}</option>
                      <option v-for="opt in resolveFieldDictOptions(activePage, fk)" :key="String(opt.value)" :value="opt.value">{{ opt.label }}</option>
                    </select>
                    <div v-else-if="getFieldObj(activePage, fk)?.uiComponent === 'relation_picker'" class="rp-cell">
                      <input :value="formState[fk]" readonly placeholder="请选择..." :disabled="isFieldReadonly(getFieldObj(activePage, fk), activePageMode, fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(activePage, fk))" />
                      <button type="button" class="rp-pick-btn" :disabled="isFieldReadonly(getFieldObj(activePage, fk), activePageMode, fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(activePage, fk))" @click="openRelationPicker('main', fk)">🔍 选择</button>
                    </div>
                    <textarea
                      v-else-if="getFieldObj(activePage, fk)?.uiComponent === 'textarea'"
                      v-model="formState[fk]"
                      rows="2"
                      :disabled="isFieldReadonly(getFieldObj(activePage, fk), activePageMode, fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(activePage, fk))"
                      :placeholder="`请输入${getFieldLabel(activePage, fk)}`"
                      @input="onFieldTrigger(activePage, fk, formState[fk], 'onChange')"
                      @blur="onFieldTrigger(activePage, fk, formState[fk], 'onBlur')"
                    ></textarea>
                    <input
                      v-else-if="getFieldObj(activePage, fk)?.uiComponent === 'number' || getFieldObj(activePage, fk)?.type === 'decimal'"
                      v-model.number="formState[fk]"
                      type="number"
                      step="any"
                      :disabled="isFieldReadonly(getFieldObj(activePage, fk), activePageMode, fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(activePage, fk))"
                      :placeholder="`请输入${getFieldLabel(activePage, fk)}`"
                      @input="onFieldTrigger(activePage, fk, formState[fk], 'onChange')"
                      @blur="onFieldTrigger(activePage, fk, formState[fk], 'onBlur')"
                    />
                    <input
                      v-else-if="getFieldObj(activePage, fk)?.uiComponent === 'date'"
                      v-model="formState[fk]"
                      type="date"
                      :disabled="isFieldReadonly(getFieldObj(activePage, fk), activePageMode, fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(activePage, fk))"
                      @change="onFieldTrigger(activePage, fk, formState[fk], 'onChange')"
                    />
                    <input
                      v-else
                      v-model="formState[fk]"
                      :disabled="isFieldReadonly(getFieldObj(activePage, fk), activePageMode, fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(activePage, fk))"
                      :placeholder="`请输入${getFieldLabel(activePage, fk)}`"
                      @input="onFieldTrigger(activePage, fk, formState[fk], 'onChange')"
                      @blur="onFieldTrigger(activePage, fk, formState[fk], 'onBlur')"
                      @keyup.enter="onFieldTrigger(activePage, fk, formState[fk], 'onEnter')"
                    />
                  </div>
                </template>
              </div>
              <div v-if="activePageMode !== 'view'" class="rt-form-footer">
                <button type="button" class="rt-btn primary" @click="submitFormMock(blk)">
                  {{ activePageMode === 'edit' ? '保存修改 (PUT)' : (blk.props.submitText || '提交新增 (POST)') }}
                </button>
              </div>
            </div>

            <!-- 5. DetailCard / StatCards / StepFlow -->
            <div v-else-if="blk.type === 'StatCards'" class="rt-kpi-row">
              <div v-for="it in blk.props.items || []" :key="it.label" class="rt-kpi">
                <strong>{{ it.value }}</strong>
                <span>{{ it.label }}</span>
              </div>
            </div>
            <div v-else-if="blk.type === 'StepFlow'" class="rt-steps">
              <span v-for="(st, idx) in blk.props.steps || []" :key="idx" class="rt-step" :class="{ active: idx === (blk.props.currentStep ?? 0) }">
                {{ idx + 1 }}. {{ st }}
              </span>
            </div>

            <!-- 4.5 EditableSubTable 主子表行内编辑明细 -->
            <div v-else-if="blk.type === 'EditableSubTable'" class="dc-form">
              <EditableSubTable
                :title="blk.title"
                :columns="blk.props.columns || []"
                :fields="activePage.domainModel.entities[0]?.fields || []"
                v-model="formState[subFieldKeyOf(blk)]"
                :readonly="activePageMode === 'view'"
                :allow-add="blk.props.allowAdd"
                :allow-delete="blk.props.allowDelete"
                :project-dicts="projectDicts"
                @update:modelValue="refreshSubtableComputed(activePage, formState, fieldStates, $event)"
                @cell-change="onSubCellChange($event, activePage, formState, fieldStates)"
              />
            </div>

            <div v-else class="rt-detail-grid">
              <div v-for="df in blk.props.displayFields || []" :key="df" class="rt-detail-item">
                <span>{{ getFieldLabel(activePage, df) }}：</span>
                <strong>{{ formState[df] ?? displayedRows[0]?.[df] ?? '-' }}</strong>
              </div>
            </div>
          </div>
        </div>
      </main>

      <!-- 右侧：Mock 数据中心 & 全接口模拟器抽屉 -->
      <aside v-if="showMockDrawer" class="mock-drawer">
        <div class="md-tabs">
          <button :class="{ active: drawerTab === 'apis' }" @click="drawerTab = 'apis'">
            🔌 接口模拟 ({{ pageEndpoints.length }})
          </button>
          <button :class="{ active: drawerTab === 'data' }" @click="drawerTab = 'data'">
            📊 Mock 数据 ({{ mockRows.length }})
          </button>
          <button :class="{ active: drawerTab === 'logs' }" @click="drawerTab = 'logs'">
            📜 调用日志 ({{ apiLogs.length }})
          </button>
        </div>

        <div v-if="drawerTab === 'apis'" class="md-pane">
          <div class="md-tip">自动扫描当前页字段 `apiSource` 与按钮 `targetApi/actionConfig`，点击「模拟调用」实时响应并联动表格：</div>
          <div v-for="(ep, idx) in pageEndpoints" :key="idx" class="ep-card">
            <div class="ep-top">
              <span class="m-tag" :class="ep.method.toLowerCase()">{{ ep.method }}</span>
              <code class="ep-url">{{ ep.url }}</code>
            </div>
            <div class="ep-meta">{{ ep.source }} · {{ ep.desc }}</div>
            <button type="button" class="ep-run-btn" @click="testEndpointMock(ep)">▶ 模拟调用此接口</button>
          </div>
        </div>

        <div v-else-if="drawerTab === 'data'" class="md-pane">
          <div class="md-ops">
            <button type="button" class="mini-op-btn" @click="regenerateMock(5)">+ 生成 5 条</button>
            <button type="button" class="mini-op-btn" @click="regenerateMock(10)">+ 生成 10 条</button>
            <button type="button" class="mini-op-btn primary" @click="applyMockJson">应用 JSON</button>
          </div>
          <textarea v-model="mockJsonText" class="mock-json-editor"></textarea>
        </div>

        <div v-else class="md-pane">
          <div class="md-ops">
            <span>共拦截 {{ apiLogs.length }} 次模拟调用</span>
            <button type="button" class="mini-op-btn" @click="apiLogs.splice(0)">清空日志</button>
          </div>
          <div v-if="!apiLogs.length" class="md-empty">点击画布按钮或接口测试后，在此查看完整请求体与返回 JSON。</div>
          <div v-for="lg in apiLogs" :key="lg.id" class="log-card">
            <div class="log-head">
              <span class="m-tag" :class="lg.method.toLowerCase()">{{ lg.method }}</span>
              <strong>{{ lg.url }}</strong>
              <span class="ok-pill">{{ lg.status }} · {{ lg.durationMs }}ms</span>
            </div>
            <div class="log-sum">{{ lg.time }} · {{ lg.summary }}</div>
            <details>
              <summary>查看 Request / Response JSON</summary>
              <pre>REQ: {{ JSON.stringify(lg.requestPayload, null, 2) }}
RES: {{ JSON.stringify(lg.responseBody, null, 2) }}</pre>
            </details>
          </div>
        </div>
      </aside>
    </div>

    <!-- 子页面弹窗栈（支持完整组件类型、下拉框、自动计算公式联动及 TabGroup） -->
    <div v-if="topModal" class="subpage-modal-mask" @click.self="closeTopModal">
      <div class="subpage-modal">
        <div class="sm-head">
          <div class="sm-title-row">
            <span class="demo-badge">子页面弹窗</span>
            <strong>{{ topModal.page.meta.pageName }}</strong>
            <div class="mode-pills dark-text">
              <button type="button" :class="{ active: topModal.mode === 'create' }" @click="switchModalMode('create')">新增态</button>
              <button type="button" :class="{ active: topModal.mode === 'edit' }" @click="switchModalMode('edit')">编辑态</button>
              <button type="button" :class="{ active: topModal.mode === 'view' }" @click="switchModalMode('view')">只读态</button>
            </div>
            <small class="sm-params">入参: {{ JSON.stringify(topModal.params) }}</small>
          </div>
          <button type="button" class="del-sm-btn" @click="closeTopModal">← 返回 / 关闭</button>
        </div>
        <div class="sm-body">
          <div v-for="blk in topModal.page.blocks" :key="blk.id" class="demo-card">
            <div class="dc-title">{{ blk.title }}</div>

            <!-- 子页面内的 TabGroup 支持 -->
            <div v-if="blk.type === 'TabGroup'" class="rt-tabgroup">
              <div class="rt-tg-bar">
                <button
                  v-for="tb in blk.props.tabs || []"
                  :key="tb.id"
                  type="button"
                  class="rt-tg-tab"
                  :class="{ active: getActiveTabId(blk) === tb.id }"
                  @click="blk.props.activeTabId = tb.id; runComputedFields(topModal.page.domainModel.entities[0]?.fields, { formState: topModal.formState, fieldStates: topModal.fieldStates })"
                >
                  {{ tb.label }}
                </button>
              </div>
              <div class="rt-tg-body">
                <div v-for="sub in getActiveTabBlocks(blk)" :key="sub.id" class="rt-sub-card">
                  <div class="dc-sub-title">{{ sub.title }}</div>
                  <div v-if="sub.type === 'FormSection'" class="dc-form">
                    <div class="rt-form-grid" :style="{ gridTemplateColumns: `repeat(${sub.props.columns || 2}, 1fr)` }">
                      <template v-for="fk in sub.props.formFields || []" :key="fk">
                        <div
                          v-if="topModal.fieldStates[fk]?.visible !== false && canReadField(getFieldObj(topModal.page, fk))"
                          class="rt-form-cell"
                          :class="{ 'full-span': getFieldObj(topModal.page, fk)?.uiComponent === 'textarea' }"
                        >
                          <label>
                            {{ getFieldLabel(topModal.page, fk) }}
                            <span v-if="topModal.fieldStates[fk]?.required ?? getFieldObj(topModal.page, fk)?.required" class="req">*</span>
                            <span v-if="getFieldObj(topModal.page, fk)?.sourceType === 'computed'" class="calc-tag">自动计算</span>
                            <span v-else-if="getFieldObj(topModal.page, fk)?.sourceType === 'external_api'" class="api-tag">接口回填</span>
                          </label>
                          <select
                            v-if="getFieldObj(topModal.page, fk)?.uiComponent === 'select'"
                            v-model="topModal.formState[fk]"
                            :disabled="isFieldReadonly(getFieldObj(topModal.page, fk), topModal.mode, topModal.fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(topModal.page, fk))"
                            @change="onModalFieldTrigger(fk, topModal.formState[fk], 'onChange')"
                          >
                            <option value="">请选择{{ getFieldLabel(topModal.page, fk) }}</option>
                            <option v-for="opt in resolveFieldDictOptions(topModal.page, fk)" :key="String(opt.value)" :value="opt.value">{{ opt.label }}</option>
                          </select>
                          <div v-else-if="getFieldObj(topModal.page, fk)?.uiComponent === 'relation_picker'" class="rp-cell">
                            <input :value="topModal.formState[fk]" readonly placeholder="请选择..." :disabled="isFieldReadonly(getFieldObj(topModal.page, fk), topModal.mode, topModal.fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(topModal.page, fk))" />
                            <button type="button" class="rp-pick-btn" :disabled="isFieldReadonly(getFieldObj(topModal.page, fk), topModal.mode, topModal.fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(topModal.page, fk))" @click="openRelationPicker('modal', fk)">🔍 选择</button>
                          </div>
                          <textarea
                            v-else-if="getFieldObj(topModal.page, fk)?.uiComponent === 'textarea'"
                            v-model="topModal.formState[fk]"
                            rows="2"
                            :disabled="isFieldReadonly(getFieldObj(topModal.page, fk), topModal.mode, topModal.fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(topModal.page, fk))"
                            :placeholder="`请输入${getFieldLabel(topModal.page, fk)}`"
                            @input="onModalFieldTrigger(fk, topModal.formState[fk], 'onChange')"
                            @blur="onModalFieldTrigger(fk, topModal.formState[fk], 'onBlur')"
                          ></textarea>
                          <input
                            v-else-if="getFieldObj(topModal.page, fk)?.uiComponent === 'number' || getFieldObj(topModal.page, fk)?.type === 'decimal'"
                            v-model.number="topModal.formState[fk]"
                            type="number"
                            step="any"
                            :disabled="isFieldReadonly(getFieldObj(topModal.page, fk), topModal.mode, topModal.fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(topModal.page, fk))"
                            :placeholder="`请输入${getFieldLabel(topModal.page, fk)}`"
                            @input="onModalFieldTrigger(fk, topModal.formState[fk], 'onChange')"
                            @blur="onModalFieldTrigger(fk, topModal.formState[fk], 'onBlur')"
                          />
                          <input
                            v-else-if="getFieldObj(topModal.page, fk)?.uiComponent === 'date'"
                            v-model="topModal.formState[fk]"
                            type="date"
                            :disabled="isFieldReadonly(getFieldObj(topModal.page, fk), topModal.mode, topModal.fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(topModal.page, fk))"
                            @change="onModalFieldTrigger(fk, topModal.formState[fk], 'onChange')"
                          />
                          <input
                            v-else
                            v-model="topModal.formState[fk]"
                            :disabled="isFieldReadonly(getFieldObj(topModal.page, fk), topModal.mode, topModal.fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(topModal.page, fk))"
                            :placeholder="`请输入${getFieldLabel(topModal.page, fk)}`"
                            @input="onModalFieldTrigger(fk, topModal.formState[fk], 'onChange')"
                            @blur="onModalFieldTrigger(fk, topModal.formState[fk], 'onBlur')"
                            @keyup.enter="onModalFieldTrigger(fk, topModal.formState[fk], 'onEnter')"
                          />
                        </div>
                      </template>
                    </div>
                    <div class="rt-form-footer">
                      <button type="button" class="rt-btn primary" @click="submitModalForm(sub)">
                        {{ sub.props.submitText || '保存并关闭' }}
                      </button>
                    </div>
                  </div>
                  <div v-else class="rt-detail-grid">
                    <div v-for="df in sub.props.displayFields || sub.props.columns || []" :key="df" class="rt-detail-item">
                      <span>{{ getFieldLabel(topModal.page, df) }}：</span>
                      <strong>{{ topModal.formState[df] ?? '-' }}</strong>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <div v-else-if="blk.type === 'FormSection'" class="dc-form">
              <div class="rt-form-grid" :style="{ gridTemplateColumns: `repeat(${blk.props.columns || 2}, 1fr)` }">
                <template v-for="fk in blk.props.formFields || []" :key="fk">
                  <div
                    v-if="topModal.fieldStates[fk]?.visible !== false && canReadField(getFieldObj(topModal.page, fk))"
                    class="rt-form-cell"
                    :class="{ 'full-span': getFieldObj(topModal.page, fk)?.uiComponent === 'textarea' }"
                  >
                    <label>
                      {{ getFieldLabel(topModal.page, fk) }}
                      <span v-if="topModal.fieldStates[fk]?.required ?? getFieldObj(topModal.page, fk)?.required" class="req">*</span>
                      <span v-if="getFieldObj(topModal.page, fk)?.sourceType === 'computed'" class="calc-tag">自动计算</span>
                            <span v-else-if="getFieldObj(topModal.page, fk)?.sourceType === 'external_api'" class="api-tag">接口回填</span>
                    </label>
                    <select
                      v-if="getFieldObj(topModal.page, fk)?.uiComponent === 'select'"
                      v-model="topModal.formState[fk]"
                      :disabled="isFieldReadonly(getFieldObj(topModal.page, fk), topModal.mode, topModal.fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(topModal.page, fk))"
                      @change="onModalFieldTrigger(fk, topModal.formState[fk], 'onChange')"
                    >
                      <option value="">请选择{{ getFieldLabel(topModal.page, fk) }}</option>
                      <option v-for="opt in resolveFieldDictOptions(topModal.page, fk)" :key="String(opt.value)" :value="opt.value">{{ opt.label }}</option>
                    </select>
                    <div v-else-if="getFieldObj(topModal.page, fk)?.uiComponent === 'relation_picker'" class="rp-cell">
                      <input :value="topModal.formState[fk]" readonly placeholder="请选择..." :disabled="isFieldReadonly(getFieldObj(topModal.page, fk), topModal.mode, topModal.fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(topModal.page, fk))" />
                      <button type="button" class="rp-pick-btn" :disabled="isFieldReadonly(getFieldObj(topModal.page, fk), topModal.mode, topModal.fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(topModal.page, fk))" @click="openRelationPicker('modal', fk)">🔍 选择</button>
                    </div>
                    <textarea
                      v-else-if="getFieldObj(topModal.page, fk)?.uiComponent === 'textarea'"
                      v-model="topModal.formState[fk]"
                      rows="2"
                      :disabled="isFieldReadonly(getFieldObj(topModal.page, fk), topModal.mode, topModal.fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(topModal.page, fk))"
                      :placeholder="`请输入${getFieldLabel(topModal.page, fk)}`"
                      @input="onModalFieldTrigger(fk, topModal.formState[fk], 'onChange')"
                      @blur="onModalFieldTrigger(fk, topModal.formState[fk], 'onBlur')"
                    ></textarea>
                    <input
                      v-else-if="getFieldObj(topModal.page, fk)?.uiComponent === 'number' || getFieldObj(topModal.page, fk)?.type === 'decimal'"
                      v-model.number="topModal.formState[fk]"
                      type="number"
                      step="any"
                      :disabled="isFieldReadonly(getFieldObj(topModal.page, fk), topModal.mode, topModal.fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(topModal.page, fk))"
                      :placeholder="`请输入${getFieldLabel(topModal.page, fk)}`"
                      @input="onModalFieldTrigger(fk, topModal.formState[fk], 'onChange')"
                      @blur="onModalFieldTrigger(fk, topModal.formState[fk], 'onBlur')"
                    />
                    <input
                      v-else-if="getFieldObj(topModal.page, fk)?.uiComponent === 'date'"
                      v-model="topModal.formState[fk]"
                      type="date"
                      :disabled="isFieldReadonly(getFieldObj(topModal.page, fk), topModal.mode, topModal.fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(topModal.page, fk))"
                      @change="onModalFieldTrigger(fk, topModal.formState[fk], 'onChange')"
                    />
                    <input
                      v-else
                      v-model="topModal.formState[fk]"
                      :disabled="isFieldReadonly(getFieldObj(topModal.page, fk), topModal.mode, topModal.fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(topModal.page, fk))"
                      :placeholder="`请输入${getFieldLabel(topModal.page, fk)}`"
                      @input="onModalFieldTrigger(fk, topModal.formState[fk], 'onChange')"
                      @blur="onModalFieldTrigger(fk, topModal.formState[fk], 'onBlur')"
                      @keyup.enter="onModalFieldTrigger(fk, topModal.formState[fk], 'onEnter')"
                    />
                  </div>
                </template>
              </div>
              <div v-if="topModal.mode !== 'view'" class="rt-form-footer">
                <button type="button" class="rt-btn primary" @click="submitModalForm(blk)">
                  {{ topModal.mode === 'edit' ? '保存修改并关闭 (PUT)' : (blk.props.submitText || '提交新增并关闭 (POST)') }}
                </button>
              </div>
            </div>

            <!-- EditableSubTable 子页面行内编辑明细 -->
            <div v-else-if="blk.type === 'EditableSubTable'" class="dc-form">
              <EditableSubTable
                :title="blk.title"
                :columns="blk.props.columns || []"
                :fields="topModal.page.domainModel.entities[0]?.fields || []"
                v-model="topModal.formState[subFieldKeyOf(blk)]"
                :readonly="topModal.mode === 'view'"
                :allow-add="blk.props.allowAdd"
                :allow-delete="blk.props.allowDelete"
                :project-dicts="projectDicts"
                @update:modelValue="refreshSubtableComputed(topModal.page, topModal.formState, topModal.fieldStates, $event)"
                @cell-change="onSubCellChange($event, topModal.page, topModal.formState, topModal.fieldStates)"
              />
            </div>

            <div v-else class="rt-detail-grid">
              <div v-for="df in blk.props.displayFields || blk.props.columns || []" :key="df" class="rt-detail-item">
                <span>{{ getFieldLabel(topModal.page, df) }}：</span>
                <strong>{{ topModal.formState[df] ?? '-' }}</strong>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 006b: 关联主数据弹窗选择器（relation_picker），选中后回填主/子页面表单 -->
    <RelationPickerModal
      :visible="!!pickerState"
      :title="pickerFieldObj ? `选择${pickerFieldObj.label || pickerState?.fk}` : '选择主数据'"
      :target-table="pickerFieldObj?.uiProps?.relationTargetTable || 'master_data'"
      :value-field="pickerFieldObj?.uiProps?.relationValueField"
      :display-field="pickerFieldObj?.uiProps?.relationDisplayField"
      @close="pickerState = null"
      @select="onRelationPicked"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue';
import type { ActionButtonItem, EntityField, FieldOptionItem, PageOpenMode, PdeBlock, PdeSchema } from '../types/pde';
import type { ProjectDictItem } from '../api/pdeDictClient';
import { isFieldReadonly, runButtonAction, runComputedFields, runFieldEvents, runOnLoadApiFields, type PageRuntimeContext } from '../utils/actionRunner';
import { recomputeSubtableRows } from '../utils/subtableCompute';
import { isButtonVisibleByStatus, runWorkflowAction } from '../utils/workflowRunner';
import DemoWorkflowBar from './DemoWorkflowBar.vue';
import EditableSubTable from './EditableSubTable.vue';
import RelationPickerModal from './RelationPickerModal.vue';
import {
  extractPageEndpoints,
  generateMockDataset,
  simulateFieldInitApi,
  simulateMockApiCall,
  type MockApiLog,
} from '../utils/mockApiEngine';
import { exportRowsAsCsvDownload } from '../utils/excelFrontendSnippet';

const props = withDefaults(
  defineProps<{
    currentPage: PdeSchema;
    allPages: PdeSchema[];
    projectDicts?: ProjectDictItem[];
    /** 007b: 演示者角色（admin 可审批所有节点，否则需匹配节点配置角色），缺省 admin。 */
    role?: string;
  }>(),
  { role: 'admin' },
);

const emit = defineEmits<{
  (e: 'close'): void;
  (e: 'sync-mock-data', rows: Record<string, any>[]): void;
}>();

const activePage = ref<PdeSchema>(JSON.parse(JSON.stringify(props.currentPage)));
const activePageMode = ref<PageOpenMode>(props.currentPage.meta.pageKind === 'form' ? 'create' : 'edit');
const pageHistory = reactive<Array<{ page: PdeSchema; mode: PageOpenMode }>>([]);
const showMockDrawer = ref(true);
const drawerTab = ref<'apis' | 'data' | 'logs'>('apis');
const toastMsg = ref('');

const entId = computed(() => activePage.value.domainModel.entities[0]?.entityId || 'ent_default');
const mockRows = ref<Record<string, any>[]>(
  JSON.parse(JSON.stringify(activePage.value.mockData?.[entId.value] || []))
);
if (!mockRows.value.length) {
  mockRows.value = generateMockDataset(activePage.value, 5, props.projectDicts);
}

const mockJsonText = ref(JSON.stringify(mockRows.value, null, 2));
watch(mockRows, (val) => {
  mockJsonText.value = JSON.stringify(val, null, 2);
  emit('sync-mock-data', JSON.parse(JSON.stringify(val)));
}, { deep: true });

const filterState = reactive<Record<string, any>>({});
const appliedFilters = reactive<Record<string, any>>({});
function collectFormKeys(pg: PdeSchema): string[] {
  const keys = new Set<string>();
  for (const blk of pg.blocks || []) {
    if (blk.type === 'FormSection' && Array.isArray(blk.props?.formFields)) {
      blk.props.formFields.forEach((k: string) => keys.add(k));
    } else if (blk.type === 'TabGroup' && Array.isArray(blk.props?.tabs)) {
      const activeId = blk.props.activeTabId || blk.props.tabs[0]?.id;
      const tab = blk.props.tabs.find((t: any) => t.id === activeId) || blk.props.tabs[0];
      for (const sub of tab?.blocks || []) {
        if (sub.type === 'FormSection' && Array.isArray(sub.props?.formFields)) {
          sub.props.formFields.forEach((k: string) => keys.add(k));
        }
      }
    }
  }
  return Array.from(keys);
}

// 006a1: 收集页面全部 EditableSubTable 明细键（含 TabGroup 嵌套，缺省 items）
function collectSubTableKeys(pg: PdeSchema): string[] {
  const keys: string[] = [];
  const scan = (blocks: PdeBlock[]) => {
    for (const blk of blocks || []) {
      if (blk.type === 'EditableSubTable') keys.push(blk.props?.subFieldKey || 'items');
      else if (blk.type === 'TabGroup') for (const tab of blk.props?.tabs || []) scan(tab?.blocks || []);
    }
  };
  scan(pg.blocks || []);
  return keys;
}

function initScopedFormState(pg: PdeSchema, seedRow: Record<string, any>, extraParams?: Record<string, any>): Record<string, any> {
  const boundKeys = collectFormKeys(pg);
  const scoped: Record<string, any> = {};
  for (const k of boundKeys) {
    scoped[k] = seedRow?.[k] ?? undefined;
  }
  // 006a1: 明细键初始化为数组，编辑态回填已有明细行
  for (const sfk of collectSubTableKeys(pg)) {
    scoped[sfk] = Array.isArray(seedRow?.[sfk]) ? JSON.parse(JSON.stringify(seedRow[sfk])) : [];
  }
  if (extraParams) {
    Object.assign(scoped, extraParams);
  }
  return scoped;
}

const formState = reactive<Record<string, any>>(initScopedFormState(activePage.value, mockRows.value[0] || {}));
const fieldStates = reactive<Record<string, { visible: boolean; disabled: boolean; required: boolean }>>({});
const selectedRowIds = ref<any[]>([]);
const apiLogs = reactive<MockApiLog[]>([]);

interface ModalStackItem {
  page: PdeSchema;
  mode: PageOpenMode;
  rowId?: any;
  sourceRow: Record<string, any>;
  params: Record<string, any>;
  formState: Record<string, any>;
  fieldStates: Record<string, { visible: boolean; disabled: boolean; required: boolean }>;
}
const modalStack = reactive<ModalStackItem[]>([]);
const topModal = computed(() => modalStack[modalStack.length - 1]);

const flashToast = (msg: string) => {
  toastMsg.value = msg;
  setTimeout(() => {
    if (toastMsg.value === msg) toastMsg.value = '';
  }, 3200);
};

const getActiveTabId = (blk: PdeBlock): string => {
  const tabs = blk.props?.tabs || [];
  return blk.props?.activeTabId || tabs[0]?.id || '';
};

const getActiveTabBlocks = (blk: PdeBlock): PdeBlock[] => {
  const tabs = blk.props?.tabs || [];
  const activeId = getActiveTabId(blk);
  return tabs.find((t: any) => t.id === activeId)?.blocks || [];
};

const initExternalFieldsForCtx = async (pg: PdeSchema, targetForm: Record<string, any>, targetFieldStates: any, mode: PageOpenMode) => {
  await runOnLoadApiFields(
    pg.domainModel.entities[0]?.fields,
    { formState: targetForm, fieldStates: targetFieldStates },
    mode,
    async (field) => {
      const res = await simulateFieldInitApi(field);
      apiLogs.unshift(res.log);
      return res.value;
    }
  );
};

const loadPageRuntimeState = (pg: PdeSchema, incomingParams?: Record<string, any>, rowData?: Record<string, any>, modeOverride?: PageOpenMode) => {
  const mode: PageOpenMode = modeOverride || (incomingParams?.mode as PageOpenMode) || (pg.meta.pageKind === 'form' ? 'create' : 'edit');
  activePageMode.value = mode;
  const eid = pg.domainModel.entities[0]?.entityId || 'ent_default';
  const existing = JSON.parse(JSON.stringify(pg.mockData?.[eid] || []));
  mockRows.value = existing.length ? existing : generateMockDataset(pg, 5, props.projectDicts);
  Object.keys(fieldStates).forEach((k) => delete fieldStates[k]);
  Object.keys(formState).forEach((k) => delete formState[k]);
  const seed = mode === 'create' ? {} : (rowData || mockRows.value[0] || {});
  Object.assign(formState, initScopedFormState(pg, seed, incomingParams));
  runComputedFields(pg.domainModel.entities[0]?.fields, { formState, fieldStates });
  void initExternalFieldsForCtx(pg, formState, fieldStates, mode);
  Object.keys(filterState).forEach((k) => delete filterState[k]);
  Object.keys(appliedFilters).forEach((k) => delete appliedFilters[k]);
  selectedRowIds.value = [];
};

const switchMainPageMode = (mode: PageOpenMode) => {
  loadPageRuntimeState(activePage.value, { mode }, mockRows.value[0] || {}, mode);
  flashToast(`已切换为「${mode === 'create' ? '新增态' : mode === 'edit' ? '编辑态' : '只读态'}」`);
};

const switchModalMode = (mode: PageOpenMode) => {
  if (!topModal.value) return;
  topModal.value.mode = mode;
  const seed = mode === 'create' ? {} : topModal.value.sourceRow;
  const fresh = initScopedFormState(topModal.value.page, seed, { ...topModal.value.params, mode });
  Object.keys(topModal.value.formState).forEach((k) => delete topModal.value!.formState[k]);
  Object.assign(topModal.value.formState, fresh);
  runComputedFields(topModal.value.page.domainModel.entities[0]?.fields, { formState: topModal.value.formState, fieldStates: topModal.value.fieldStates });
  void initExternalFieldsForCtx(topModal.value.page, topModal.value.formState, topModal.value.fieldStates, mode);
};

const goBackPage = () => {
  if (!pageHistory.length) return;
  const prev = pageHistory.pop()!;
  activePage.value = prev.page;
  loadPageRuntimeState(prev.page, undefined, undefined, prev.mode);
  flashToast(`已返回「${prev.page.meta.pageName}」`);
};

const getFieldObj = (pg: PdeSchema, key: string) =>
  pg.domainModel.entities[0]?.fields.find((f) => f.key === key);
const getFieldLabel = (pg: PdeSchema, key: string) =>
  getFieldObj(pg, key)?.label || key;

// 005b1: 字段字典绑定 —— 表单下拉选项与表格彩色 Tag 的字典解析（未绑定时逐级回退）
const resolveFieldDictOptions = (pg: PdeSchema, fk: string): FieldOptionItem[] => {
  const f = getFieldObj(pg, fk);
  if (f?.dictCode) {
    const dict = (props.projectDicts || []).find((d) => d.dict_code === f.dictCode);
    if (dict?.options?.length) {
      return dict.options.map((o) => ({ label: o.label, value: o.value }));
    }
  }
  if (f?.uiProps?.options?.length) return f.uiProps.options;
  return [
    { label: '标准选项A', value: '标准选项A' },
    { label: '特批选项B', value: '特批选项B' },
    { label: '企业级选项C', value: '企业级选项C' },
  ];
};

const resolveDictTag = (pg: PdeSchema, fk: string, rawVal: any): { label: string; color: string } | undefined => {
  const f = getFieldObj(pg, fk);
  if (!f?.dictCode) return undefined;
  const dict = (props.projectDicts || []).find((d) => d.dict_code === f.dictCode);
  const hit = dict?.options?.find((o) => String(o.value) === String(rawVal ?? ''));
  return hit ? { label: hit.label, color: hit.color } : undefined;
};

const pageEndpoints = computed(() => extractPageEndpoints(activePage.value));

const displayedRows = computed(() => {
  const entries = Object.entries(appliedFilters).filter(([, v]) => v !== undefined && v !== null && String(v).trim() !== '');
  if (!entries.length) return mockRows.value;
  return mockRows.value.filter((r) =>
    entries.every(([k, v]) => String(r[k] ?? '').toLowerCase().includes(String(v).toLowerCase()))
  );
});

const isAllSelected = computed(
  () => displayedRows.value.length > 0 && displayedRows.value.every((r, idx) => selectedRowIds.value.includes(r.id ?? idx))
);

const toggleSelectAll = () => {
  if (isAllSelected.value) {
    selectedRowIds.value = [];
  } else {
    selectedRowIds.value = displayedRows.value.map((r, idx) => r.id ?? idx);
  }
};

const toggleSelectRow = (id: any) => {
  const idx = selectedRowIds.value.indexOf(id);
  if (idx >= 0) selectedRowIds.value.splice(idx, 1);
  else selectedRowIds.value.push(id);
};

// 007b: 绑定审批流的演示态真运行 —— 审批栏渲染、按钮显隐过滤与审批动作落地
const boundFlowPage = computed(() => {
  const bindId = activePage.value.meta.boundWorkflowPageId;
  if (!bindId) return undefined;
  return props.allPages.find((p) => p.meta.pageId === bindId && p.meta.pageKind === 'flow');
});
const workflowStatus = computed(() => String(formState.status || ''));
const workflowRow = computed(() => ({
  ...(displayedRows.value[0] || mockRows.value[0] || {}),
  status: workflowStatus.value,
}));
// 008b1: RBAC 权限矩阵演示态裁剪 —— 预览分组/角色切换；未配置 permissions 时全放行（向后兼容历史页面）
const RBAC_ROLES = ['admin', 'user', 'readonly'];
const RBAC_GROUPS = ['public', 'engineering', 'product', 'finance'];
const previewRole = ref(props.role || 'admin');
const previewGroup = ref(RBAC_GROUPS[0]);
const canReadField = (field?: EntityField): boolean => {
  if (!field || previewRole.value === 'admin') return true;
  const groups = field.permissions?.readGroups;
  return !groups?.length || groups.includes(previewGroup.value);
};
const canWriteField = (field?: EntityField): boolean => {
  if (!field) return true;
  if (previewRole.value === 'readonly') return false;
  const groups = field.permissions?.writeGroups;
  return !groups?.length || groups.includes(previewGroup.value);
};
const canSeeButton = (btn?: ActionButtonItem): boolean => {
  const roles = btn?.permissions?.allowRoles;
  return !roles?.length || roles.includes(previewRole.value);
};
const visibleCols = (pg: PdeSchema, cols?: string[]) =>
  (cols || []).filter((c) => canReadField(getFieldObj(pg, c)));

const visibleBtns = (list?: ActionButtonItem[]) =>
  (list || []).filter((btn) => isButtonVisibleByStatus(btn, workflowStatus.value) && canSeeButton(btn));

const handleWorkflowAction = (payload: { action: 'submit' | 'approve' | 'reject'; comment: string }) => {
  if (!boundFlowPage.value) return;
  const fromStatus = workflowStatus.value;
  const res = runWorkflowAction(boundFlowPage.value.workflow, payload.action, workflowRow.value, payload.comment);
  formState.status = res.nextStatus;
  const targets = mockRows.value.filter((r, i) => selectedRowIds.value.includes(r.id ?? i));
  const first = displayedRows.value[0] || mockRows.value[0];
  if (!targets.length && first) targets.push(first);
  for (const r of targets) r.status = res.nextStatus;
  apiLogs.unshift({
    id: `log_wf_${Date.now()}`,
    time: new Date().toLocaleTimeString(),
    method: 'POST',
    url: `/api/workflow/${payload.action}`,
    status: 200,
    durationMs: 9,
    requestPayload: { action: payload.action, comment: payload.comment, fromStatus },
    responseBody: { nextStatus: res.nextStatus, nodeTitle: res.nodeTitle, trace: res.trace },
    summary: res.trace,
  });
  flashToast(`🔀 ${res.trace}`);
};

const buildCtx = (row?: Record<string, any>): PageRuntimeContext => ({
  formState,
  fieldStates,
  currentRow: row || displayedRows.value[0] || {},
  selectedRows: mockRows.value.filter((r, i) => selectedRowIds.value.includes(r.id ?? i)),
  onReloadTable: () => {
    Object.assign(appliedFilters, JSON.parse(JSON.stringify(filterState)));
    flashToast('已按当前条件刷新列表数据');
  },
  onReloadOptions: (target, val) => flashToast(`[联动] 已根据 ${val} 刷新 ${target} 下拉数据源`),
  onOpenModal: (pageKey, params, passedRow) => {
    const target = props.allPages.find((p) => p.meta.pageId === pageKey) || props.allPages.find((p) => p.meta.parentPageId === activePage.value.meta.pageId);
    if (!target) {
      flashToast(`未找到目标子页面 (${pageKey})，请在左侧页面树新建子页面`);
      return;
    }
    const targetCopy: PdeSchema = JSON.parse(JSON.stringify(target));
    const effectiveRow = passedRow || row || {};
    const inferredMode: PageOpenMode = (params?.mode as PageOpenMode) || (passedRow || row ? 'edit' : 'create');
    const seed = inferredMode === 'create' ? {} : effectiveRow;
    const initData = initScopedFormState(targetCopy, seed, params);
    const mFieldStates: Record<string, { visible: boolean; disabled: boolean; required: boolean }> = {};
    runComputedFields(targetCopy.domainModel.entities[0]?.fields, { formState: initData, fieldStates: mFieldStates });
    void initExternalFieldsForCtx(targetCopy, initData, mFieldStates, inferredMode);
    modalStack.push({
      page: targetCopy,
      mode: inferredMode,
      rowId: effectiveRow?.id,
      sourceRow: JSON.parse(JSON.stringify(effectiveRow)),
      params: { mode: inferredMode, ...params },
      formState: initData,
      fieldStates: mFieldStates,
    });
  },
  onNavigate: (pageKey, params, passedRow) => {
    const target = props.allPages.find((p) => p.meta.pageId === pageKey);
    if (target) {
      pageHistory.push({ page: JSON.parse(JSON.stringify(activePage.value)), mode: activePageMode.value });
      const nextPg = JSON.parse(JSON.stringify(target));
      const effectiveRow = passedRow || row;
      const inferredMode: PageOpenMode = (params?.mode as PageOpenMode) || (effectiveRow ? 'edit' : 'create');
      activePage.value = nextPg;
      loadPageRuntimeState(nextPg, { mode: inferredMode, ...params }, effectiveRow, inferredMode);
      flashToast(`已进入「${target.meta.pageName}」(${inferredMode === 'create' ? '新增态' : inferredMode === 'edit' ? '编辑态' : '只读态'})`);
    } else {
      flashToast(`未找到目标页面 (${pageKey})`);
    }
  },
  onCloseModal: () => {
    if (modalStack.length) modalStack.pop();
  },
  onApiRequest: async (cfg, payload) => {
    const res = await simulateMockApiCall({
      method: cfg.apiMethod || 'POST',
      url: cfg.apiUrl || '/api/mock/action',
      payload,
      rowsStore: mockRows.value,
      fields: activePage.value.domainModel.entities[0]?.fields || [],
    });
    apiLogs.unshift(res.log);
    if (res.updatedRows) mockRows.value = res.updatedRows;
    flashToast(`✅ ${res.message}`);
  },
  onInvokeHook: (hookName) => {
    flashToast(`⚡ [Hook 钩子] 已触发 ${hookName}(ctx)（生产环境将执行 *.logic.ts 原生逻辑）`);
  },
  onNotify: (_type, msg) => flashToast(msg),
  onConfirm: async (msg) => window.confirm(msg),
});

const onFieldTrigger = (pg: PdeSchema, fk: string, val: any, trigger: 'onChange' | 'onBlur' | 'onEnter') => {
  const field = getFieldObj(pg, fk);
  const ctx = buildCtx();
  runFieldEvents(field?.events, trigger, val, ctx);
  runComputedFields(pg.domainModel.entities[0]?.fields, ctx, fk);
};

const onModalFieldTrigger = (fk: string, val: any, trigger: 'onChange' | 'onBlur' | 'onEnter') => {
  if (!topModal.value) return;
  const pg = topModal.value.page;
  const field = getFieldObj(pg, fk);
  const ctx: PageRuntimeContext = {
    ...buildCtx(),
    formState: topModal.value.formState,
    fieldStates: topModal.value.fieldStates,
  };
  runFieldEvents(field?.events, trigger, val, ctx);
  runComputedFields(pg.domainModel.entities[0]?.fields, ctx, fk);
};

// 006c2: Excel 按钮演示态 —— 导出下载当前筛选数据 CSV；导入生成模拟校验日志（含错误行示例）
const handleDemoExcelExport = () => {
  const fields = activePage.value.domainModel.entities[0]?.fields || [];
  const dtBlk = activePage.value.blocks.find((b) => b.type === 'DataTable');
  const columns: string[] = dtBlk?.props?.columns || fields.map((f) => f.key);
  exportRowsAsCsvDownload(`${activePage.value.meta.pageId}-mock.csv`, columns, fields, displayedRows.value, props.projectDicts);
  apiLogs.unshift({
    id: `log_xls_export_${Date.now()}`,
    time: new Date().toLocaleTimeString(),
    method: 'GET',
    url: `/api/${activePage.value.meta.pageId}/excel/export`,
    status: 200,
    durationMs: 12,
    requestPayload: { filteredRows: displayedRows.value.length },
    responseBody: { format: 'csv', rows: displayedRows.value.length },
    summary: `演示态导出：已下载 ${displayedRows.value.length} 条筛选后 Mock 数据的 CSV 文件`,
  });
  flashToast('📤 已导出当前筛选数据 CSV（演示态一键下载）');
};

const handleDemoExcelImport = () => {
  const errField = activePage.value.domainModel.entities[0]?.fields?.[0]?.key || 'name';
  const simRes = { inserted: 2, updated: 1, errors: [{ row: 4, field: errField, message: '示例校验错误' }] };
  apiLogs.unshift({
    id: `log_xls_import_${Date.now()}`,
    time: new Date().toLocaleTimeString(),
    method: 'POST',
    url: `/api/${activePage.value.meta.pageId}/excel/import`,
    status: 200,
    durationMs: 18,
    requestPayload: { file: 'demo-import.xlsx' },
    responseBody: simRes,
    summary: `模拟导入校验：新增 ${simRes.inserted} 条 / 更新 ${simRes.updated} 条 / 错误 ${simRes.errors.length} 条`,
  });
  flashToast('📥 模拟导入完成：新增 2、更新 1、错误 1（第 4 行字段校验失败，详见接口日志）');
};

const triggerButton = (btn: ActionButtonItem, row?: Record<string, any>) => {
  // 006c2: Excel 导入/导出按钮演示态拦截（文案 + actionConfig 双通道识别）
  const cfgApi = `${btn.actionConfig?.apiUrl || ''}${btn.targetApi || ''}`;
  if (btn.label.includes('导出 Excel') || btn.actionConfig?.uiCommand === 'exportStream' || cfgApi.includes('/excel/export')) {
    handleDemoExcelExport();
    return;
  }
  if (btn.label.includes('导入 Excel') || cfgApi.includes('/excel/import')) {
    handleDemoExcelImport();
    return;
  }
  const defaultChild = props.allPages.find((p) => p.meta.parentPageId === activePage.value.meta.pageId);
  const inferredMode: PageOpenMode = btn.label.includes('详情') || btn.label.includes('查看') ? 'view' : row ? 'edit' : 'create';
  const cfg = btn.actionConfig || {
    actionType: btn.targetApi ? 'apiRequest' : (row && defaultChild) ? 'openModal' : 'hook',
    targetPageKey: defaultChild?.meta.pageId,
    pageMode: inferredMode,
    paramMapping: row ? { mode: inferredMode, id: '{{row.id}}' } : { mode: 'create' },
    apiUrl: btn.targetApi,
    payloadMode: row ? 'rowId' : selectedRowIds.value.length ? 'selectedIds' : 'form',
    confirmText: btn.confirmRequired ? `确认执行「${btn.label}」？` : undefined,
    onClickHook: `on${btn.id.replace(/[^a-zA-Z0-9]/g, '')}`,
  };
  void runButtonAction(cfg, buildCtx(row));
};

const handleFilterSearch = async () => {
  Object.assign(appliedFilters, JSON.parse(JSON.stringify(filterState)));
  const res = await simulateMockApiCall({
    method: 'GET',
    url: pageEndpoints.value.find((e) => e.method === 'GET')?.url || `/api${activePage.value.meta.routePath}`,
    payload: { ...filterState },
    rowsStore: mockRows.value,
    fields: activePage.value.domainModel.entities[0]?.fields || [],
  });
  apiLogs.unshift(res.log);
  flashToast(`🔍 ${res.message}`);
};

const handleFilterReset = () => {
  Object.keys(filterState).forEach((k) => delete filterState[k]);
  Object.keys(appliedFilters).forEach((k) => delete appliedFilters[k]);
  flashToast('已重置搜索条件');
};

function pickBlockPayload(blk: any, sourceState: Record<string, any>): Record<string, any> {
  const fields: string[] = Array.isArray(blk?.props?.formFields) ? blk.props.formFields : Object.keys(sourceState);
  const picked: Record<string, any> = {};
  for (const fk of fields) {
    picked[fk] = sourceState[fk] ?? null;
  }
  return picked;
}

// 006a1: 提交请求体自动附带全部 EditableSubTable 明细数组（缺省 items）
function buildSubTablePayload(pg: PdeSchema, sourceState: Record<string, any>): Record<string, any> {
  const out: Record<string, any> = {};
  for (const sfk of collectSubTableKeys(pg)) out[sfk] = Array.isArray(sourceState[sfk]) ? sourceState[sfk] : [];
  return out;
}

const subFieldKeyOf = (blk: PdeBlock) => blk.props?.subFieldKey || 'items';

// 006a2: 子表变更联动 —— 先重算子表行内公式，再刷新主表聚合字段（SUM/COUNT/AVG）
const refreshSubtableComputed = (
  pg: PdeSchema,
  form: Record<string, any>,
  fs: Record<string, { visible: boolean; disabled: boolean; required: boolean }>,
  changedRows?: Record<string, any>[]
) => {
  const fields = pg.domainModel.entities[0]?.fields || [];
  const rowSets = Array.isArray(changedRows)
    ? [changedRows]
    : collectSubTableKeys(pg).map((k) => form[k]).filter((r) => Array.isArray(r));
  for (const rows of rowSets) recomputeSubtableRows(rows, fields);
  runComputedFields(fields, { formState: form, fieldStates: fs });
};

const onSubCellChange = (
  payload: { rowIndex: number; fieldKey: string; value: any },
  pg: PdeSchema,
  form: Record<string, any>,
  fs: Record<string, { visible: boolean; disabled: boolean; required: boolean }>
) => {
  flashToast(`[子表联动] 第 ${payload.rowIndex + 1} 行 ${payload.fieldKey} 已改为 ${String(payload.value)}`);
  refreshSubtableComputed(pg, form, fs);
};

const submitFormMock = async (blk: any) => {
  const isEdit = activePageMode.value === 'edit';
  const payload = {
    ...(isEdit && mockRows.value[0]?.id ? { id: mockRows.value[0].id } : {}),
    ...pickBlockPayload(blk, formState),
    ...buildSubTablePayload(activePage.value, formState),
  };
  const res = await simulateMockApiCall({
    method: isEdit ? 'PUT' : 'POST',
    url: isEdit ? `/api${activePage.value.meta.routePath}/${payload.id || 'update'}` : `/api${activePage.value.meta.routePath}`,
    payload,
    rowsStore: mockRows.value,
    fields: activePage.value.domainModel.entities[0]?.fields || [],
  });
  apiLogs.unshift(res.log);
  if (res.updatedRows) mockRows.value = res.updatedRows;
  flashToast(`✅ [${blk.title}] ${res.message}`);
};

const submitModalForm = async (blk: any) => {
  if (!topModal.value) return;
  const isEdit = topModal.value.mode === 'edit';
  const payload = {
    ...(isEdit && topModal.value.rowId !== undefined ? { id: topModal.value.rowId } : {}),
    ...pickBlockPayload(blk, topModal.value.formState),
    ...buildSubTablePayload(topModal.value.page, topModal.value.formState),
  };
  const res = await simulateMockApiCall({
    method: isEdit ? 'PUT' : 'POST',
    url: isEdit ? `/api${topModal.value.page.meta.routePath}/${payload.id || 'update'}` : `/api${topModal.value.page.meta.routePath}`,
    payload,
    rowsStore: mockRows.value,
    fields: activePage.value.domainModel.entities[0]?.fields || [],
  });
  apiLogs.unshift(res.log);
  if (res.updatedRows) mockRows.value = res.updatedRows;
  modalStack.pop();
  flashToast(`✅ 子页面 [${blk.title}] ${res.message}`);
};

const closeTopModal = () => {
  if (modalStack.length) modalStack.pop();
};

// 006b: relation_picker 关联主数据弹窗（scope 区分主页面表单与子页面弹窗表单）
const pickerState = ref<{ scope: 'main' | 'modal'; fk: string } | null>(null);
const openRelationPicker = (scope: 'main' | 'modal', fk: string) => {
  pickerState.value = { scope, fk };
};
const pickerFieldObj = computed(() => {
  if (!pickerState.value) return undefined;
  const pg = pickerState.value.scope === 'modal' ? topModal.value?.page : activePage.value;
  return pg ? getFieldObj(pg, pickerState.value.fk) : undefined;
});
const onRelationPicked = (row: Record<string, any>) => {
  const cur = pickerState.value;
  if (!cur) return;
  const pg = cur.scope === 'modal' ? topModal.value?.page : activePage.value;
  const form = cur.scope === 'modal' ? topModal.value?.formState : formState;
  if (!pg || !form) return;
  const up = getFieldObj(pg, cur.fk)?.uiProps || {};
  form[cur.fk] = row[up.relationValueField || up.relationDisplayField || 'id'];
  for (const [srcKey, targetFk] of Object.entries(up.backfillMap || {})) {
    form[targetFk] = row[srcKey];
  }
  pickerState.value = null;
  if (cur.scope === 'modal') onModalFieldTrigger(cur.fk, form[cur.fk], 'onChange');
  else onFieldTrigger(pg, cur.fk, form[cur.fk], 'onChange');
};

if (activePageMode.value === 'create') { Object.keys(formState).forEach((k) => delete formState[k]); Object.assign(formState, initScopedFormState(activePage.value, {})); }
runComputedFields(activePage.value.domainModel.entities[0]?.fields, { formState, fieldStates });
void initExternalFieldsForCtx(activePage.value, formState, fieldStates, activePageMode.value);

const regenerateMock = (count: number) => {
  mockRows.value = generateMockDataset(activePage.value, count, props.projectDicts);
  Object.assign(formState, JSON.parse(JSON.stringify(mockRows.value[0] || {})));
  flashToast(`🎲 已自动生成 ${count} 条仿真 Mock 数据`);
};

const applyMockJson = () => {
  try {
    const parsed = JSON.parse(mockJsonText.value);
    if (!Array.isArray(parsed)) throw new Error('必须是数组');
    mockRows.value = parsed;
    flashToast('✅ 已应用自定义 Mock JSON');
  } catch {
    alert('Mock JSON 格式有误，请确保是合法的 JSON 数组');
  }
};

const testEndpointMock = async (ep: { method: string; url: string }) => {
  const res = await simulateMockApiCall({
    method: ep.method,
    url: ep.url,
    payload: ep.method === 'GET' ? { ...filterState } : { ...formState },
    rowsStore: mockRows.value,
    fields: activePage.value.domainModel.entities[0]?.fields || [],
  });
  apiLogs.unshift(res.log);
  if (res.updatedRows) mockRows.value = res.updatedRows;
  flashToast(`🔌 ${res.message}`);
};
</script>

<style scoped>
.demo-overlay { position: fixed; inset: 0; z-index: 100; background: #f1f5f9; display: flex; flex-direction: column; }
.demo-header { display: flex; justify-content: space-between; align-items: center; padding: 10px 18px; background: #0f172a; color: #fff; border-bottom: 1px solid #1e293b; }
.dh-left, .dh-right { display: flex; align-items: center; gap: 10px; }
.back-nav-btn { padding: 5px 12px; border: 1px solid #38bdf8; background: #172554; color: #38bdf8; border-radius: 6px; cursor: pointer; font-size: 12px; font-weight: 600; }
.back-nav-btn:hover { background: #1e3a8a; color: #fff; }
.stage-breadcrumb { display: flex; align-items: center; gap: 8px; padding: 8px 12px; background: #fff; border: 1px solid #cbd5e1; border-radius: 8px; font-size: 12px; }
.inline-back-btn { padding: 4px 10px; border: 1px solid #2563eb; background: #eff6ff; color: #1d4ed8; border-radius: 5px; cursor: pointer; font-size: 12px; font-weight: 600; }
.inline-back-btn:hover { background: #dbeafe; }
.bc-sep { color: #94a3b8; }
.bc-cur { color: #334155; font-weight: 600; }
.demo-badge { background: #10b981; color: #052e16; font-weight: 700; font-size: 11px; padding: 2px 8px; border-radius: 999px; }
.route-pill { background: #1e293b; color: #38bdf8; padding: 2px 8px; border-radius: 4px; font-size: 11px; }
.breadcrumb-tip { font-size: 12px; color: #fde68a; }
.tool-btn { padding: 5px 10px; border: 1px solid #334155; background: #1e293b; color: #e2e8f0; border-radius: 6px; cursor: pointer; font-size: 12px; }
.rbac-sel { padding: 5px 8px; border: 1px solid #334155; background: #1e293b; color: #e2e8f0; border-radius: 6px; font-size: 12px; }
.tool-btn.active { border-color: #38bdf8; background: #172554; color: #fff; }
.close-demo-btn { padding: 5px 12px; border: none; background: #ef4444; color: #fff; border-radius: 6px; cursor: pointer; font-size: 12px; font-weight: 600; }
.demo-toast { position: fixed; top: 58px; left: 50%; transform: translateX(-50%); z-index: 130; background: #0f172a; color: #38bdf8; border: 1px solid #38bdf8; padding: 7px 16px; border-radius: 999px; font-size: 12px; box-shadow: 0 8px 24px rgba(0,0,0,.25); }
.demo-body { flex: 1; display: flex; overflow: hidden; }
.demo-stage { flex: 1; overflow: auto; padding: 20px; }
.stage-container { max-width: 1280px; margin: 0 auto; display: flex; flex-direction: column; gap: 14px; }
.demo-card { background: #fff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px 16px; box-shadow: 0 1px 3px rgba(0,0,0,.04); }
.dc-title { font-size: 13px; font-weight: 700; color: #1e293b; margin-bottom: 10px; padding-bottom: 6px; border-bottom: 1px solid #f1f5f9; }
.dc-sub-title { font-size: 12px; font-weight: 600; color: #334155; margin-bottom: 8px; padding-bottom: 4px; border-bottom: 1px dashed #e2e8f0; }
.rt-tabgroup { display: flex; flex-direction: column; gap: 12px; }
.rt-tg-bar { display: flex; gap: 6px; border-bottom: 1px solid #cbd5e1; padding-bottom: 8px; flex-wrap: wrap; }
.rt-tg-tab { border: 1px solid #cbd5e1; background: #f8fafc; color: #475569; padding: 6px 14px; border-radius: 6px; cursor: pointer; font-size: 12px; font-weight: 500; }
.rt-tg-tab.active { background: #2563eb; color: #fff; border-color: #2563eb; font-weight: 600; }
.rt-tg-body { display: flex; flex-direction: column; gap: 12px; }
.rt-sub-card { border: 1px solid #e2e8f0; border-radius: 6px; padding: 12px; background: #fcfcfd; }
.dc-btn-bar { display: flex; gap: 8px; flex-wrap: wrap; }
.rt-btn { padding: 6px 14px; border-radius: 6px; font-size: 12px; border: 1px solid #cbd5e1; background: #fff; color: #1e293b; cursor: pointer; }
.rt-btn.primary { background: #2563eb; color: #fff; border-color: #2563eb; }
.rt-btn.danger { background: #dc2626; color: #fff; border-color: #dc2626; }
.rt-btn.ghost { background: #f8fafc; border-style: dashed; }
.dc-filter { display: flex; flex-wrap: wrap; gap: 12px; align-items: flex-end; }
.df-item { display: flex; flex-direction: column; gap: 4px; font-size: 12px; }
.df-item input { padding: 6px 10px; border: 1px solid #cbd5e1; border-radius: 5px; font-size: 12px; width: 170px; }
.df-ops { display: flex; gap: 8px; }
.dc-table-wrap { overflow-x: auto; }
.rt-table { width: 100%; border-collapse: collapse; font-size: 12px; }
.rt-table th, .rt-table td { border: 1px solid #e2e8f0; padding: 8px 10px; text-align: left; }
.rt-table th { background: #f8fafc; font-weight: 600; color: #334155; }
.rt-table tr.selected { background: #eff6ff; }
.act-td { white-space: nowrap; }
.mini-rt-btn { padding: 2px 8px; margin-right: 4px; border-radius: 4px; font-size: 11px; border: 1px solid #cbd5e1; background: #fff; cursor: pointer; }
.mini-rt-btn.primary { background: #2563eb; color: #fff; border-color: #2563eb; }
.mini-rt-btn.danger { background: #dc2626; color: #fff; border-color: #dc2626; }
.empty-td { text-align: center !important; color: #94a3b8; padding: 20px !important; }
.rt-form-grid { display: grid; gap: 12px; }
.rt-form-cell { display: flex; flex-direction: column; gap: 5px; font-size: 12px; }
.rt-form-cell.full-span { grid-column: 1 / -1; }
.rt-form-cell input, .rt-form-cell select, .rt-form-cell textarea { padding: 7px 10px; border: 1px solid #cbd5e1; border-radius: 5px; font-size: 12px; }
.req { color: #ef4444; }
.calc-tag { margin-left: 6px; padding: 1px 6px; border-radius: 4px; background: #dcfce7; color: #166534; font-size: 10px; font-weight: 600; }
.api-tag { margin-left: 6px; padding: 1px 6px; border-radius: 4px; background: #dbeafe; color: #1e40af; font-size: 10px; font-weight: 600; }
.rp-cell { display: flex; gap: 6px; align-items: stretch; }
.rp-cell input { flex: 1; }
.rp-cell input:disabled { background: #f8fafc; cursor: not-allowed; }
.rp-pick-btn { padding: 0 12px; border: 1px solid #cbd5e1; background: #f8fafc; color: #2563eb; border-radius: 5px; cursor: pointer; font-size: 12px; white-space: nowrap; }
.rp-pick-btn:hover:not(:disabled) { background: #eff6ff; }
.rp-pick-btn:disabled { color: #94a3b8; cursor: not-allowed; }
.sm-title-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.mode-pills { display: inline-flex; border: 1px solid #334155; border-radius: 6px; overflow: hidden; }
.mode-pills button { border: none; background: #1e293b; color: #94a3b8; padding: 3px 9px; font-size: 11px; cursor: pointer; }
.mode-pills button.active { background: #2563eb; color: #fff; font-weight: 600; }
.mode-pills.dark-text { border-color: #cbd5e1; }
.mode-pills.dark-text button { background: #fff; color: #475569; }
.mode-pills.dark-text button.active { background: #2563eb; color: #fff; }
.rt-form-footer { margin-top: 14px; text-align: right; }
.rt-kpi-row { display: flex; gap: 12px; }
.rt-kpi { flex: 1; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 12px; display: flex; flex-direction: column; align-items: center; }
.rt-kpi strong { font-size: 18px; color: #0f172a; }
.rt-steps { display: flex; gap: 8px; }
.rt-step { flex: 1; text-align: center; padding: 8px; background: #f1f5f9; border-radius: 6px; font-size: 12px; color: #64748b; }
.rt-step.active { background: #dbeafe; color: #1d4ed8; font-weight: 600; }
.rt-detail-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; font-size: 12px; }
.rt-detail-item { padding: 8px; background: #f8fafc; border-radius: 6px; }
.mock-drawer { width: 410px; background: #fff; border-left: 1px solid #cbd5e1; display: flex; flex-direction: column; }
.md-tabs { display: grid; grid-template-columns: repeat(3, 1fr); border-bottom: 1px solid #e2e8f0; background: #f8fafc; }
.md-tabs button { padding: 10px 4px; border: none; background: transparent; font-size: 12px; cursor: pointer; color: #64748b; border-bottom: 2px solid transparent; }
.md-tabs button.active { color: #2563eb; font-weight: 600; border-bottom-color: #2563eb; background: #fff; }
.md-pane { flex: 1; overflow: auto; padding: 12px; display: flex; flex-direction: column; gap: 10px; font-size: 12px; }
.md-tip { color: #475569; background: #f8fafc; padding: 8px; border-radius: 6px; border: 1px solid #e2e8f0; font-size: 11px; }
.ep-card { border: 1px solid #e2e8f0; border-radius: 6px; padding: 8px 10px; display: flex; flex-direction: column; gap: 6px; }
.ep-top { display: flex; align-items: center; gap: 6px; }
.m-tag { padding: 1px 6px; border-radius: 4px; font-size: 10px; font-weight: 700; background: #e2e8f0; color: #1e293b; }
.m-tag.get { background: #dcfce7; color: #166534; }
.m-tag.post { background: #dbeafe; color: #1e40af; }
.m-tag.put { background: #fef3c7; color: #92400e; }
.m-tag.delete { background: #fee2e2; color: #991b1b; }
.ep-url { font-size: 11px; color: #0f172a; word-break: break-all; }
.ep-meta { font-size: 11px; color: #64748b; }
.ep-run-btn { align-self: flex-start; padding: 4px 10px; border: 1px solid #2563eb; background: #eff6ff; color: #1d4ed8; border-radius: 4px; cursor: pointer; font-size: 11px; }
.md-ops { display: flex; justify-content: space-between; align-items: center; gap: 6px; }
.mini-op-btn { padding: 4px 8px; border: 1px solid #cbd5e1; background: #fff; border-radius: 4px; cursor: pointer; font-size: 11px; }
.mini-op-btn.primary { background: #2563eb; color: #fff; border-color: #2563eb; }
.mock-json-editor { flex: 1; min-height: 360px; font-family: monospace; font-size: 11px; padding: 8px; border: 1px solid #cbd5e1; border-radius: 6px; }
.md-empty { text-align: center; color: #94a3b8; padding: 24px 8px; }
.log-card { border: 1px solid #e2e8f0; border-radius: 6px; padding: 8px; display: flex; flex-direction: column; gap: 4px; background: #f8fafc; }
.log-head { display: flex; align-items: center; gap: 6px; font-size: 11px; }
.ok-pill { margin-left: auto; background: #dcfce7; color: #166534; padding: 1px 6px; border-radius: 999px; font-size: 10px; }
.log-sum { font-size: 11px; color: #475569; }
.log-card pre { background: #0f172a; color: #e2e8f0; padding: 6px; border-radius: 4px; font-size: 10px; overflow-x: auto; margin-top: 4px; }
.subpage-modal-mask { position: fixed; inset: 0; z-index: 120; background: rgba(15, 23, 42, 0.55); display: flex; align-items: center; justify-content: center; }
.subpage-modal { width: 760px; max-width: 92vw; max-height: 85vh; background: #fff; border-radius: 10px; overflow: hidden; display: flex; flex-direction: column; box-shadow: 0 20px 40px rgba(0,0,0,.3); }
.sm-head { display: flex; justify-content: space-between; align-items: center; padding: 12px 16px; background: #f8fafc; border-bottom: 1px solid #e2e8f0; }
.sm-params { margin-left: 8px; color: #64748b; font-size: 11px; }
.del-sm-btn { border: none; background: #fee2e2; color: #dc2626; padding: 4px 10px; border-radius: 5px; cursor: pointer; font-size: 12px; }
.sm-body { padding: 16px; overflow: auto; display: flex; flex-direction: column; gap: 12px; }
.dict-tag { padding: 1px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; white-space: nowrap; }
.dict-tag.blue { background: #dbeafe; color: #1d4ed8; }
.dict-tag.green { background: #dcfce7; color: #166534; }
.dict-tag.amber { background: #fef3c7; color: #92400e; }
.dict-tag.red { background: #fee2e2; color: #991b1b; }
.dict-tag.gray { background: #e2e8f0; color: #475569; }
</style>
