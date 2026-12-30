"""
Templates oficiais Rayfin v2.2.0 gerados em app/rayfin-app/ pelo generate_generic_app.py.

Separa estritamente:
- Modo Preview (app/index.html com dados simulados claramente identificados)
- Modo Produção (app/rayfin-app/ usando RayfinClient, AuthGate, connectorsService
  com autenticação delegada e PostgreSQL opcional via client.data)
"""

from __future__ import annotations


def build_rayfin_dax_ts() -> str:
    return """// Utilitários DAX gerados automaticamente — zero nomes de tabelas ou medidas fixos.

export interface KpiDescriptor {
  id: string;
  label: string;
  formatKind: 'currency' | 'percent' | 'number' | 'id' | 'date' | 'boolean' | 'text';
  isMeasure: boolean;
  source: string;
  measureName?: string;
  tableName?: string;
  columnName?: string;
  aggregation?: 'SUM' | 'AVERAGE' | 'COUNTROWS';
}

export interface TableColumnSchema {
  name: string;
  dataType: string;
  formatKind: 'currency' | 'percent' | 'number' | 'id' | 'date' | 'boolean' | 'text';
  isKey?: boolean;
}

export interface TableSchema {
  name: string;
  mode: string;
  tableRole: 'fato' | 'dimensao';
  columns: TableColumnSchema[];
}

export interface MeasureSchema {
  name: string;
  table: string;
  formatString?: string | null;
  displayFolder?: string | null;
}

export interface RelationshipSchema {
  fromTable: string;
  fromColumn: string;
  toTable: string;
  toColumn: string;
  isActive: boolean;
  crossFilteringBehavior: string;
}

export interface ModelSchema {
  app: {
    appName: string;
    licenseMode: string;
    culture: string;
    sourceFormat: string;
  };
  summary: {
    tablesCount: number;
    factTablesCount: number;
    dimTablesCount: number;
    measuresCount: number;
    relationshipsCount: number;
    reportPagesCount: number;
  };
  kpis: KpiDescriptor[];
  tables: TableSchema[];
  measures: MeasureSchema[];
  relationships: RelationshipSchema[];
  reportPages: string[];
}

export interface RuntimeConfig {
  mode: 'production';
  connectorName: string | null;
  postgresEnabled: boolean;
  semanticModelName: string;
  licenseMode: string;
}

export function escapeDaxTable(name: string): string {
  return `'${String(name).replace(/'/g, "''")}'`;
}

export function escapeDaxBracket(name: string): string {
  return `[${String(name).replace(/]/g, ']]')}]`;
}

export function escapeDaxStringLiteral(value: string): string {
  return `"${String(value).replace(/"/g, '""')}"`;
}

/**
 * Monta uma consulta DAX única `EVALUATE ROW(...)` para os KPIs.
 * Quando `isMeasure === true`, referencia diretamente a medida do modelo
 * sem duplicar nenhum cálculo DAX no frontend.
 */
export function buildKpiQuery(kpis: KpiDescriptor[]): string {
  const valid = kpis.filter(
    (k) =>
      (k.isMeasure && Boolean(k.measureName)) ||
      (!k.isMeasure && Boolean(k.tableName))
  );
  if (valid.length === 0) return '';

  const pairs = valid.map((kpi) => {
    const alias = escapeDaxStringLiteral(kpi.id);
    if (kpi.isMeasure && kpi.measureName) {
      return `${alias}, ${escapeDaxBracket(kpi.measureName)}`;
    }
    const tbl = escapeDaxTable(kpi.tableName!);
    if (kpi.aggregation === 'COUNTROWS' || !kpi.columnName) {
      return `${alias}, COUNTROWS(${tbl})`;
    }
    const col = `${tbl}${escapeDaxBracket(kpi.columnName)}`;
    const fn = kpi.aggregation === 'AVERAGE' ? 'AVERAGE' : 'SUM';
    return `${alias}, ${fn}(${col})`;
  });

  return `EVALUATE\\nROW(\\n  ${pairs.join(',\\n  ')}\\n)`;
}

/**
 * Monta consulta DAX limitada via `TOPN` para leitura segura de amostras
 * sem risco de truncamento silencioso ou travamento do navegador.
 */
export function buildTableSampleQuery(
  tableName: string,
  columns: string[],
  limit = 100
): string {
  if (!tableName || columns.length === 0) return '';
  const safeLimit = Math.max(1, Math.min(500, Math.floor(limit)));
  const tbl = escapeDaxTable(tableName);
  const projections = columns.map(
    (col, idx) => `${escapeDaxStringLiteral(`c${idx}`)}, ${tbl}${escapeDaxBracket(col)}`
  );
  return `EVALUATE\\nTOPN(\\n  ${safeLimit},\\n  SELECTCOLUMNS(\\n    ${tbl},\\n    ${projections.join(',\\n    ')}\\n  )\\n)`;
}

/**
 * Lê o valor de uma célula do retorno tabular do conector Power BI,
 * aceitando chaves com ou sem colchetes (`[alias]`, `alias` ou `Tabela[Coluna]`).
 */
export function extractCellValue(
  row: Record<string, unknown>,
  alias: string,
  fallbackTable?: string,
  fallbackCol?: string
): unknown {
  const candidates = [
    `[${alias}]`,
    alias,
    ...(fallbackTable && fallbackCol
      ? [`${fallbackTable}[${fallbackCol}]`, `'${fallbackTable}'[${fallbackCol}]`]
      : []),
  ];
  for (const key of candidates) {
    if (Object.prototype.hasOwnProperty.call(row, key)) {
      return row[key];
    }
  }
  return null;
}
"""


def build_rayfin_app_css() -> str:
    return """/* Design System Padrão — Fabric Apps (Produção Rayfin v2.2.0) */
:root {
  --bg: #F6F7F5;
  --surface: #FFFFFF;
  --surface-muted: #EFF2F0;
  --surface-hover: #E9EFEC;
  --border: #DCE3DF;
  --accent: #185B50;
  --accent-hover: #134A41;
  --accent-soft: #E6F2EF;
  --text: #172D27;
  --text-secondary: #52665E;
  --warning: #B45309;
  --warning-soft: #FEF3C7;
  --danger: #B42318;
  --danger-soft: #FEE4E2;
  --shadow-sm: 0 1px 2px rgba(23, 45, 39, 0.05);
}

[data-theme="dark"] {
  --bg: #0E1513;
  --surface: #15201D;
  --surface-muted: #1B2925;
  --surface-hover: #21322D;
  --border: #273A35;
  --accent: #2EA893;
  --accent-hover: #3BC0A8;
  --accent-soft: rgba(46, 168, 147, 0.16);
  --text: #E7F0EC;
  --text-secondary: #98AEA6;
  --warning: #F59E0B;
  --warning-soft: rgba(245, 158, 11, 0.16);
  --danger: #F87171;
  --danger-soft: rgba(248, 113, 113, 0.16);
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.28);
}

.fa-shell {
  min-height: 100vh;
  background: var(--bg);
  color: var(--text);
  padding: 20px 24px 48px;
  font-family: Inter, "Segoe UI", system-ui, -apple-system, sans-serif;
  font-size: 14px;
}
.fa-inner { max-width: 1360px; margin: 0 auto; }
.fa-header {
  display: flex; align-items: flex-start; justify-content: space-between;
  gap: 16px; flex-wrap: wrap; padding-bottom: 16px;
  border-bottom: 1px solid var(--border); margin-bottom: 18px;
}
.fa-title-row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.fa-mark {
  width: 34px; height: 34px; border-radius: 10px; background: var(--accent);
  color: #fff; font-weight: 700; display: inline-flex; align-items: center; justify-content: center;
}
.fa-title { margin: 0; font-size: 22px; font-weight: 700; }
.fa-badges { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 8px; }
.fa-badge {
  display: inline-flex; align-items: center; padding: 3px 10px; border-radius: 999px;
  font-size: 12px; font-weight: 500; border: 1px solid var(--border);
  background: var(--surface); color: var(--text-secondary);
}
.fa-badge-accent { background: var(--accent-soft); border-color: transparent; color: var(--accent); }
.fa-badge-warn { background: var(--warning-soft); border-color: transparent; color: var(--warning); }
.fa-badge-danger { background: var(--danger-soft); border-color: transparent; color: var(--danger); }
.fa-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.fa-btn {
  height: 36px; padding: 0 14px; border-radius: 8px; border: 1px solid var(--border);
  background: var(--surface); color: var(--text); font-size: 13px; font-weight: 500; cursor: pointer;
}
.fa-btn:hover { background: var(--surface-hover); }
.fa-btn-primary { background: var(--accent); border-color: var(--accent); color: #fff; }
.fa-btn-primary:hover { background: var(--accent-hover); }
.fa-btn-sm { height: 30px; padding: 0 10px; font-size: 12px; }
.fa-banner {
  padding: 12px 16px; border-radius: 12px; border: 1px solid var(--border);
  background: var(--surface); margin-bottom: 18px; display: flex;
  justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap;
}
.fa-banner-warn { background: var(--warning-soft); color: var(--warning); border-color: transparent; }
.fa-banner-danger { background: var(--danger-soft); color: var(--danger); border-color: transparent; }
.fa-tabs {
  display: flex; gap: 4px; padding: 4px; background: var(--surface-muted);
  border: 1px solid var(--border); border-radius: 12px; width: fit-content; max-width: 100%;
  overflow-x: auto; margin-bottom: 20px;
}
.fa-tab {
  border: 0; background: transparent; color: var(--text-secondary); padding: 8px 16px;
  border-radius: 8px; font-size: 13px; font-weight: 500; cursor: pointer; white-space: nowrap;
}
.fa-tab.active { background: var(--surface); color: var(--accent); font-weight: 600; box-shadow: var(--shadow-sm); }
.fa-kpi-grid {
  display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; margin-bottom: 20px;
}
@media (max-width: 1024px) { .fa-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 560px) { .fa-kpi-grid { grid-template-columns: 1fr; } }
.fa-card {
  background: var(--surface); border: 1px solid var(--border); border-radius: 14px;
  box-shadow: var(--shadow-sm); overflow: hidden; margin-bottom: 20px;
}
.fa-kpi-card { padding: 18px; margin-bottom: 0; }
.fa-kpi-label { font-size: 12px; font-weight: 600; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.03em; }
.fa-kpi-value { font-size: 24px; font-weight: 700; margin-top: 8px; font-variant-numeric: tabular-nums; }
.fa-kpi-meta { font-size: 11.5px; color: var(--text-secondary); margin-top: 6px; }
.fa-card-head {
  padding: 16px 20px; border-bottom: 1px solid var(--border);
  display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap;
}
.fa-card-title { margin: 0; font-size: 16px; font-weight: 700; }
.fa-card-sub { margin: 3px 0 0; font-size: 12.5px; color: var(--text-secondary); }
.fa-pills { display: flex; flex-wrap: wrap; gap: 8px; padding: 14px 20px 8px; }
.fa-pill {
  padding: 6px 12px; border-radius: 999px; border: 1px solid var(--border);
  background: var(--surface-muted); color: var(--text-secondary); cursor: pointer; font-size: 12.5px;
}
.fa-pill.active { background: var(--accent); border-color: var(--accent); color: #fff; font-weight: 600; }
.fa-input, .fa-select, .fa-textarea {
  padding: 8px 12px; border: 1px solid var(--border); border-radius: 8px;
  background: var(--surface); color: var(--text); font-size: 13px;
}
.fa-table-wrap { width: 100%; overflow-x: auto; }
.fa-table { width: 100%; border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums; }
.fa-table th, .fa-table td {
  padding: 11px 14px; border-bottom: 1px solid var(--border); text-align: left; white-space: nowrap;
}
.fa-table th { background: var(--surface-muted); font-size: 12px; color: var(--text-secondary); font-weight: 600; }
.fa-table tbody tr:hover { background: var(--surface-hover); }
.fa-empty { padding: 28px 20px; text-align: center; color: var(--text-secondary); }
.fa-form { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; padding: 18px 20px; }
.fa-field { display: flex; flex-direction: column; gap: 5px; }
.fa-field.full { grid-column: 1 / -1; }
.fa-field label { font-size: 12px; font-weight: 600; color: var(--text-secondary); }
"""


def build_rayfin_app_tsx() -> str:
    return """import { useCallback, useEffect, useMemo, useState } from 'react';
import { querySemanticModel } from '@/hooks/use-semantic-model-query';
import { getRayfinClient } from '@/lib/rayfin-client';
import { useAppTheme } from '@/hooks/use-theme';
import {
  buildKpiQuery,
  buildTableSampleQuery,
  extractCellValue,
  type KpiDescriptor,
  type ModelSchema,
  type RuntimeConfig,
} from './dax';
import rawSchema from './model-schema.json';
import rawRuntime from './runtime-config.json';
import './app.css';

const MODEL_SCHEMA = rawSchema as ModelSchema;
const RUNTIME = rawRuntime as RuntimeConfig;

type TabKey = 'analytics' | 'structure' | 'actions';

interface ActionRow {
  id: string;
  entityTable: string;
  entityLabel: string;
  title: string;
  description?: string;
  owner: string;
  dueDate: string;
  status: string;
  createdBy?: string;
  createdAt: Date | string;
}

type QueryFailureInfo = {
  category: string;
  message: string;
  hint?: string;
  httpStatus?: number;
};

function formatValue(val: unknown, kind: string): string {
  if (val === null || val === undefined || val === '') return '—';
  if (kind === 'currency' && typeof val === 'number') {
    return val.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
  }
  if (kind === 'percent' && typeof val === 'number') {
    const pct = Math.abs(val) <= 1 ? val * 100 : val;
    return `${pct.toFixed(1).replace('.', ',')}%`;
  }
  if (kind === 'number' && typeof val === 'number') {
    return val.toLocaleString('pt-BR', { maximumFractionDigits: 2 });
  }
  if (kind === 'boolean') {
    return val === true || val === 'true' ? 'Sim' : 'Não';
  }
  if (kind === 'date') {
    const d = new Date(String(val));
    if (!Number.isNaN(d.getTime())) return d.toLocaleDateString('pt-BR');
  }
  return String(val);
}

function classifyError(err: { category?: string; message?: string; code?: string; httpStatus?: number; recoveryHint?: string }): QueryFailureInfo {
  const status = err.httpStatus;
  const code = err.code ?? '';
  if (code === 'UNKNOWN_CONNECTOR') {
    return {
      category: 'config',
      message: 'Conector do modelo semântico não está registrado neste aplicativo.',
      hint: 'Execute deploy-fabric-app.ps1 -ConnectSemanticModel ou npx rayfin connector add --type fabric-semanticmodel.',
      httpStatus: status,
    };
  }
  if (status === 401 || status === 403 || code.includes('GroupNotAccessible')) {
    return {
      category: 'permission',
      message: 'Acesso negado ao modelo semântico para o usuário atual (autenticação delegada / RLS).',
      hint: 'Verifique se o usuário possui permissão Build/Read no modelo semântico e se a política tenant "Semantic Model Execute Queries REST API" está habilitada.',
      httpStatus: status,
    };
  }
  return {
    category: err.category ?? 'unknown',
    message: err.message || 'Falha ao consultar o modelo semântico.',
    hint: err.recoveryHint,
    httpStatus: status,
  };
}

function exportCsv(filename: string, columns: string[], rows: Record<string, unknown>[]) {
  const esc = (v: unknown) => `"${String(v ?? '').replace(/"/g, '""')}"`;
  const lines = [
    columns.map(esc).join(';'),
    ...rows.map((r) => columns.map((c) => esc(r[c])).join(';')),
  ];
  const blob = new Blob(['\\uFEFF' + lines.join('\\r\\n')], { type: 'text/csv;charset=utf-8;' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  URL.revokeObjectURL(a.href);
}

export function GeneratedFabricApp() {
  const { isDark, toggleTheme } = useAppTheme();
  const [activeTab, setActiveTab] = useState<TabKey>('analytics');
  const [selectedTable, setSelectedTable] = useState<string>(MODEL_SCHEMA.tables[0]?.name ?? '');
  const [search, setSearch] = useState('');

  // Estado dos KPIs reais
  const [kpiValues, setKpiValues] = useState<Record<string, unknown>>({});
  const [kpiLoading, setKpiLoading] = useState(false);
  const [kpiError, setKpiError] = useState<QueryFailureInfo | null>(null);

  // Estado da tabela real
  const [tableRows, setTableRows] = useState<Record<string, unknown>[]>([]);
  const [tableLoading, setTableLoading] = useState(false);
  const [tableError, setTableError] = useState<QueryFailureInfo | null>(null);

  // Estado das ações (PostgreSQL opcional)
  const [actions, setActions] = useState<ActionRow[]>([]);
  const [actionsLoading, setActionsLoading] = useState(false);
  const [actionsError, setActionsError] = useState<string | null>(null);
  const [newAction, setNewAction] = useState({
    entityTable: MODEL_SCHEMA.tables[0]?.name ?? '',
    entityLabel: '',
    title: '',
    owner: '',
    dueDate: new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 10),
    description: '',
  });

  const connectorName = RUNTIME.connectorName?.trim() || '';
  const isConnectorConfigured = connectorName.length > 0;

  const activeTableSchema = useMemo(
    () => MODEL_SCHEMA.tables.find((t) => t.name === selectedTable) ?? MODEL_SCHEMA.tables[0],
    [selectedTable]
  );

  const loadKpis = useCallback(async () => {
    if (!isConnectorConfigured) return;
    const dax = buildKpiQuery(MODEL_SCHEMA.kpis);
    if (!dax) return;
    setKpiLoading(true);
    setKpiError(null);
    const res = await querySemanticModel(connectorName, dax);
    if (res.status === 'error') {
      setKpiError(classifyError(res.error));
      setKpiValues({});
    } else {
      const colNames = res.table.columns.map((c) => c.name);
      const firstRowArr = res.table.rows[0] ?? [];
      const firstRow: Record<string, unknown> = {};
      colNames.forEach((name, idx) => {
        firstRow[name] = firstRowArr[idx];
      });
      const mapped: Record<string, unknown> = {};
      MODEL_SCHEMA.kpis.forEach((k: KpiDescriptor) => {
        mapped[k.id] = extractCellValue(firstRow, k.id);
      });
      setKpiValues(mapped);
    }
    setKpiLoading(false);
  }, [connectorName, isConnectorConfigured]);

  const loadTable = useCallback(async () => {
    if (!isConnectorConfigured || !activeTableSchema) return;
    const cols = activeTableSchema.columns.slice(0, 12).map((c) => c.name);
    const dax = buildTableSampleQuery(activeTableSchema.name, cols, 100);
    if (!dax) return;
    setTableLoading(true);
    setTableError(null);
    const res = await querySemanticModel(connectorName, dax);
    if (res.status === 'error') {
      setTableError(classifyError(res.error));
      setTableRows([]);
    } else {
      const colNames = res.table.columns.map((c) => c.name);
      const normalized = res.table.rows.map((rawArr) => {
        const src: Record<string, unknown> = {};
        colNames.forEach((name, idx) => {
          src[name] = rawArr[idx];
        });
        const obj: Record<string, unknown> = {};
        cols.forEach((col, idx) => {
          obj[col] = extractCellValue(src, `c${idx}`, activeTableSchema.name, col);
        });
        return obj;
      });
      setTableRows(normalized);
    }
    setTableLoading(false);
  }, [activeTableSchema, connectorName, isConnectorConfigured]);

  const loadActions = useCallback(async () => {
    if (!RUNTIME.postgresEnabled) return;
    setActionsLoading(true);
    setActionsError(null);
    try {
      const client = await getRayfinClient();
      const dataApi = (client as unknown as { data?: Record<string, unknown> }).data;
      const entity = dataApi?.['FabricAppAction'] as
        | {
            select: (cols: string[]) => {
              orderBy: (o: Record<string, 'asc' | 'desc'>) => {
                first: (n: number) => {
                  executePaginated: () => Promise<{ items: ActionRow[] }>;
                };
              };
            };
          }
        | undefined;
      if (!entity) {
        throw new Error('Entidade FabricAppAction não registrada no schema de dados.');
      }
      const page = await entity
        .select(['id', 'entityTable', 'entityLabel', 'title', 'description', 'owner', 'dueDate', 'status', 'createdBy', 'createdAt'])
        .orderBy({ createdAt: 'desc' })
        .first(100)
        .executePaginated();
      setActions(page.items ?? []);
    } catch (err) {
      setActionsError(err instanceof Error ? err.message : String(err));
    } finally {
      setActionsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadKpis();
  }, [loadKpis]);

  useEffect(() => {
    void loadTable();
  }, [loadTable]);

  useEffect(() => {
    if (activeTab === 'actions') {
      void loadActions();
    }
  }, [activeTab, loadActions]);

  const filteredRows = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return tableRows;
    return tableRows.filter((row) =>
      Object.values(row).some((v) => String(v ?? '').toLowerCase().includes(q))
    );
  }, [tableRows, search]);

  const visibleCols = activeTableSchema?.columns.slice(0, 12) ?? [];

  async function handleCreateAction(e: React.FormEvent) {
    e.preventDefault();
    if (!RUNTIME.postgresEnabled) return;
    setActionsError(null);
    try {
      const client = await getRayfinClient();
      const session = client.auth.getSession() as {
        isAuthenticated?: boolean;
        user?: { id?: string; email?: string };
      };
      const createdBy = session.user?.email || session.user?.id || 'authenticated';
      const dataApi = (client as unknown as { data?: Record<string, unknown> }).data;
      const entity = dataApi?.['FabricAppAction'] as
        | { create: (payload: Record<string, unknown>) => Promise<unknown> }
        | undefined;
      if (!entity) throw new Error('Entidade FabricAppAction indisponível.');

      const now = new Date();
      await entity.create({
        ...newAction,
        status: 'Aberto',
        createdBy,
        createdAt: now,
        updatedAt: now,
      });
      setNewAction((prev) => ({ ...prev, entityLabel: '', title: '', description: '' }));
      await loadActions();
    } catch (err) {
      setActionsError(err instanceof Error ? err.message : String(err));
    }
  }

  async function handleUpdateStatus(id: string, status: string) {
    setActionsError(null);
    try {
      const client = await getRayfinClient();
      const dataApi = (client as unknown as { data?: Record<string, unknown> }).data;
      const entity = dataApi?.['FabricAppAction'] as
        | { update: (filter: { id: string }, data: Record<string, unknown>) => Promise<unknown> }
        | undefined;
      if (!entity) throw new Error('Entidade FabricAppAction indisponível.');
      await entity.update({ id }, { status, updatedAt: new Date() });
      await loadActions();
    } catch (err) {
      setActionsError(err instanceof Error ? err.message : String(err));
    }
  }

  async function handleDeleteAction(id: string) {
    setActionsError(null);
    try {
      const client = await getRayfinClient();
      const dataApi = (client as unknown as { data?: Record<string, unknown> }).data;
      const entity = dataApi?.['FabricAppAction'] as
        | { delete: (filter: { id: string }) => Promise<unknown> }
        | undefined;
      if (!entity) throw new Error('Entidade FabricAppAction indisponível.');
      await entity.delete({ id });
      await loadActions();
    } catch (err) {
      setActionsError(err instanceof Error ? err.message : String(err));
    }
  }

  return (
    <div className="fa-shell" data-theme={isDark ? 'dark' : 'light'}>
      <div className="fa-inner">
        <header className="fa-header">
          <div>
            <div className="fa-title-row">
              <div className="fa-mark" aria-hidden="true">FA</div>
              <h1 className="fa-title">{MODEL_SCHEMA.app.appName}</h1>
              <span className="fa-badge fa-badge-accent">{RUNTIME.licenseMode}</span>
              <span className="fa-badge">Produção · Dados Reais</span>
            </div>
            <div className="fa-badges">
              <span className="fa-badge">Modelo: {RUNTIME.semanticModelName}</span>
              <span className="fa-badge">
                Conector: {isConnectorConfigured ? connectorName : 'Pendente'}
              </span>
              <span className="fa-badge">
                PostgreSQL: {RUNTIME.postgresEnabled ? 'Habilitado' : 'Somente leitura'}
              </span>
            </div>
          </div>

          <div className="fa-actions">
            {isConnectorConfigured && (
              <button
                type="button"
                className="fa-btn"
                onClick={() => {
                  void loadKpis();
                  void loadTable();
                }}
              >
                Atualizar dados
              </button>
            )}
            <button
              type="button"
              className="fa-btn"
              onClick={() => exportCsv(`${selectedTable || 'dados'}.csv`, visibleCols.map((c) => c.name), filteredRows)}
              disabled={filteredRows.length === 0}
            >
              Exportar CSV
            </button>
            <button type="button" className="fa-btn" onClick={toggleTheme}>
              {isDark ? 'Modo Claro' : 'Modo Escuro'}
            </button>
          </div>
        </header>

        {!isConnectorConfigured && (
          <div className="fa-banner fa-banner-warn" role="status">
            <div>
              <strong>Conexão pendente com o modelo semântico.</strong> Este aplicativo está em{' '}
              <strong>Modo Produção</strong> e nunca substitui dados reais por valores simulados.
              Publique novamente passando <code>-ConnectSemanticModel</code> ou registre o conector{' '}
              <code>fabric-semanticmodel</code> via CLI.
            </div>
            <span className="fa-badge fa-badge-warn">Aguardando conector</span>
          </div>
        )}

        <nav className="fa-tabs" role="tablist" aria-label="Seções do aplicativo">
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'analytics'}
            className={`fa-tab ${activeTab === 'analytics' ? 'active' : ''}`}
            onClick={() => setActiveTab('analytics')}
          >
            Visão Analítica
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'structure'}
            className={`fa-tab ${activeTab === 'structure' ? 'active' : ''}`}
            onClick={() => setActiveTab('structure')}
          >
            Estrutura do Modelo ({MODEL_SCHEMA.summary.tablesCount})
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'actions'}
            className={`fa-tab ${activeTab === 'actions' ? 'active' : ''}`}
            onClick={() => setActiveTab('actions')}
          >
            Gestão de Ações
          </button>
        </nav>

        {activeTab === 'analytics' && (
          <>
            {kpiError && (
              <div className="fa-banner fa-banner-danger" role="alert">
                <div>
                  <strong>Erro nos KPIs ({kpiError.category}):</strong> {kpiError.message}
                  {kpiError.hint ? <div style={{ marginTop: 4 }}>{kpiError.hint}</div> : null}
                </div>
                <button type="button" className="fa-btn fa-btn-sm" onClick={() => void loadKpis()}>
                  Tentar novamente
                </button>
              </div>
            )}

            <div className="fa-kpi-grid">
              {MODEL_SCHEMA.kpis.map((kpi) => (
                <div key={kpi.id} className="fa-card fa-kpi-card">
                  <div className="fa-kpi-label">{kpi.label}</div>
                  <div className="fa-kpi-value">
                    {!isConnectorConfigured
                      ? '—'
                      : kpiLoading
                        ? 'Carregando...'
                        : kpiError
                          ? 'Indisponível'
                          : formatValue(kpiValues[kpi.id], kpi.formatKind)}
                  </div>
                  <div className="fa-kpi-meta">{kpi.source}</div>
                </div>
              ))}
            </div>

            <section className="fa-card">
              <div className="fa-card-head">
                <div>
                  <h2 className="fa-card-title">{activeTableSchema?.name ?? 'Tabelas'}</h2>
                  <p className="fa-card-sub">
                    Consulta real limitada a 100 registros via autenticação delegada (respeita RLS).
                  </p>
                </div>
                <input
                  type="search"
                  className="fa-input"
                  placeholder="Filtrar registros carregados..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
              </div>

              <div className="fa-pills">
                {MODEL_SCHEMA.tables.map((t) => (
                  <button
                    key={t.name}
                    type="button"
                    className={`fa-pill ${selectedTable === t.name ? 'active' : ''}`}
                    onClick={() => setSelectedTable(t.name)}
                  >
                    {t.name}
                  </button>
                ))}
              </div>

              {tableError && (
                <div className="fa-banner fa-banner-danger" style={{ margin: '12px 20px' }} role="alert">
                  <div>
                    <strong>Erro na consulta ({tableError.category}):</strong> {tableError.message}
                    {tableError.hint ? <div style={{ marginTop: 4 }}>{tableError.hint}</div> : null}
                  </div>
                  <button type="button" className="fa-btn fa-btn-sm" onClick={() => void loadTable()}>
                    Tentar novamente
                  </button>
                </div>
              )}

              <div className="fa-table-wrap">
                {!isConnectorConfigured ? (
                  <div className="fa-empty">
                    Conecte o modelo semântico para carregar dados reais desta tabela.
                  </div>
                ) : tableLoading ? (
                  <div className="fa-empty">Consultando modelo semântico...</div>
                ) : tableError ? (
                  <div className="fa-empty">Não foi possível exibir os registros.</div>
                ) : filteredRows.length === 0 ? (
                  <div className="fa-empty">Nenhum registro retornado para esta seleção.</div>
                ) : (
                  <table className="fa-table">
                    <thead>
                      <tr>
                        {visibleCols.map((c) => (
                          <th key={c.name}>{c.name}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {filteredRows.map((row, idx) => (
                        <tr key={idx}>
                          {visibleCols.map((c) => (
                            <td key={c.name}>{formatValue(row[c.name], c.formatKind)}</td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </section>
          </>
        )}

        {activeTab === 'structure' && (
          <>
            <section className="fa-card">
              <div className="fa-card-head">
                <h2 className="fa-card-title">Medidas Visíveis ({MODEL_SCHEMA.measures.length})</h2>
              </div>
              <div className="fa-table-wrap">
                {MODEL_SCHEMA.measures.length === 0 ? (
                  <div className="fa-empty">Nenhuma medida explícita visível neste modelo.</div>
                ) : (
                  <table className="fa-table">
                    <thead>
                      <tr><th>Medida</th><th>Tabela</th><th>Pasta</th><th>Formato</th></tr>
                    </thead>
                    <tbody>
                      {MODEL_SCHEMA.measures.map((m) => (
                        <tr key={`${m.table}.${m.name}`}>
                          <td><strong>{m.name}</strong></td>
                          <td>{m.table}</td>
                          <td>{m.displayFolder || '—'}</td>
                          <td>{m.formatString || '—'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </section>

            <section className="fa-card">
              <div className="fa-card-head">
                <h2 className="fa-card-title">Tabelas e Relacionamentos</h2>
              </div>
              <div className="fa-table-wrap">
                <table className="fa-table">
                  <thead>
                    <tr><th>Tabela</th><th>Papel</th><th>Modo</th><th>Colunas visíveis</th></tr>
                  </thead>
                  <tbody>
                    {MODEL_SCHEMA.tables.map((t) => (
                      <tr key={t.name}>
                        <td><strong>{t.name}</strong></td>
                        <td>{t.tableRole}</td>
                        <td>{t.mode}</td>
                        <td>{t.columns.length}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </>
        )}

        {activeTab === 'actions' && (
          <section className="fa-card">
            <div className="fa-card-head">
              <div>
                <h2 className="fa-card-title">Gestão de Ações</h2>
                <p className="fa-card-sub">
                  {RUNTIME.postgresEnabled
                    ? 'Persistência real no banco PostgreSQL integrado do Fabric App.'
                    : 'Modo somente leitura analítica — PostgreSQL não habilitado.'}
                </p>
              </div>
            </div>

            {!RUNTIME.postgresEnabled ? (
              <div className="fa-empty">
                <p>
                  Este deploy foi publicado <strong>sem PostgreSQL</strong> (ideal para aplicativos
                  exclusivamente analíticos).
                </p>
                <p style={{ marginTop: 8 }}>
                  Para ativar persistência transacional em produção, republique com:{' '}
                  <code>.\\scripts\\deploy-fabric-app.ps1 -EnablePostgres</code>
                </p>
              </div>
            ) : (
              <>
                {actionsError && (
                  <div className="fa-banner fa-banner-danger" style={{ margin: '12px 20px' }} role="alert">
                    <span>{actionsError}</span>
                    <button type="button" className="fa-btn fa-btn-sm" onClick={() => void loadActions()}>
                      Tentar novamente
                    </button>
                  </div>
                )}

                <form className="fa-form" onSubmit={(e) => void handleCreateAction(e)}>
                  <div className="fa-field">
                    <label>Tabela / Entidade</label>
                    <select
                      className="fa-select"
                      value={newAction.entityTable}
                      onChange={(e) => setNewAction((p) => ({ ...p, entityTable: e.target.value }))}
                    >
                      {MODEL_SCHEMA.tables.map((t) => (
                        <option key={t.name} value={t.name}>{t.name}</option>
                      ))}
                    </select>
                  </div>
                  <div className="fa-field">
                    <label>Item / Referência</label>
                    <input
                      className="fa-input"
                      required
                      value={newAction.entityLabel}
                      onChange={(e) => setNewAction((p) => ({ ...p, entityLabel: e.target.value }))}
                    />
                  </div>
                  <div className="fa-field full">
                    <label>Título da ação</label>
                    <input
                      className="fa-input"
                      required
                      value={newAction.title}
                      onChange={(e) => setNewAction((p) => ({ ...p, title: e.target.value }))}
                    />
                  </div>
                  <div className="fa-field">
                    <label>Responsável</label>
                    <input
                      className="fa-input"
                      required
                      value={newAction.owner}
                      onChange={(e) => setNewAction((p) => ({ ...p, owner: e.target.value }))}
                    />
                  </div>
                  <div className="fa-field">
                    <label>Prazo</label>
                    <input
                      type="date"
                      className="fa-input"
                      required
                      value={newAction.dueDate}
                      onChange={(e) => setNewAction((p) => ({ ...p, dueDate: e.target.value }))}
                    />
                  </div>
                  <div className="fa-field full">
                    <label>Descrição</label>
                    <textarea
                      className="fa-textarea"
                      rows={2}
                      value={newAction.description}
                      onChange={(e) => setNewAction((p) => ({ ...p, description: e.target.value }))}
                    />
                  </div>
                  <div className="fa-field full" style={{ flexDirection: 'row', justifyContent: 'flex-end' }}>
                    <button type="submit" className="fa-btn fa-btn-primary">Salvar no PostgreSQL</button>
                  </div>
                </form>

                <div className="fa-table-wrap">
                  {actionsLoading ? (
                    <div className="fa-empty">Carregando ações do PostgreSQL...</div>
                  ) : actions.length === 0 ? (
                    <div className="fa-empty">Nenhuma ação cadastrada ainda.</div>
                  ) : (
                    <table className="fa-table">
                      <thead>
                        <tr><th>Entidade</th><th>Título</th><th>Responsável</th><th>Prazo</th><th>Status</th><th></th></tr>
                      </thead>
                      <tbody>
                        {actions.map((a) => (
                          <tr key={a.id}>
                            <td>{a.entityLabel}</td>
                            <td>{a.title}</td>
                            <td>{a.owner}</td>
                            <td>{a.dueDate}</td>
                            <td>
                              <select
                                className="fa-select"
                                value={a.status}
                                onChange={(e) => void handleUpdateStatus(a.id, e.target.value)}
                              >
                                <option value="Aberto">Aberto</option>
                                <option value="Em andamento">Em andamento</option>
                                <option value="Concluído">Concluído</option>
                              </select>
                            </td>
                            <td>
                              <button
                                type="button"
                                className="fa-btn fa-btn-sm"
                                onClick={() => void handleDeleteAction(a.id)}
                              >
                                Excluir
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </div>
              </>
            )}
          </section>
        )}
      </div>
    </div>
  );
}
"""


def build_rayfin_data_entity_ts() -> str:
    return """import {
  authenticated,
  date,
  entity,
  text,
  uuid,
} from '@microsoft/rayfin-core';

/**
 * Entidade de Gestão de Ações para PostgreSQL integrado (Power BI Pro).
 * Sem acesso anônimo — exige usuário autenticado.
 * Todos os campos `@text` possuem `max` explícito para compatibilidade com Rayfin/DAB.
 */
@entity()
@authenticated('*')
export class FabricAppAction {
  @uuid() id!: string;
  @text({ min: 1, max: 128 }) entityTable!: string;
  @text({ min: 1, max: 255 }) entityLabel!: string;
  @text({ min: 1, max: 255 }) title!: string;
  @text({ optional: true, max: 2000 }) description?: string;
  @text({ min: 1, max: 160 }) owner!: string;
  @text({ min: 1, max: 32 }) dueDate!: string;
  @text({ min: 1, max: 40, default: 'Aberto' }) status!: string;
  @text({ optional: true, max: 255 }) createdBy?: string;
  @date() createdAt!: Date;
  @date() updatedAt!: Date;
}
"""


def build_rayfin_data_index_ts() -> str:
    return """import { FabricAppAction } from './FabricAppAction.js';
import type { UniversalAppSchema } from '@rayfin-app/shared';

export type { UniversalAppSchema };
export { FabricAppAction };

export const schema = [FabricAppAction];
"""


def build_rayfin_shared_index_ts() -> str:
    return """export interface FabricAppActionRecord {
  id: string;
  entityTable: string;
  entityLabel: string;
  title: string;
  description?: string;
  owner: string;
  dueDate: string;
  status: string;
  createdBy?: string;
  createdAt: Date;
  updatedAt: Date;
}

export type UniversalAppSchema = {
  FabricAppAction: FabricAppActionRecord;
};
"""


def build_rayfin_empty_data_index_ts() -> str:
    return """import type { UniversalAppSchema } from '@rayfin-app/shared';

export type { UniversalAppSchema };

export const schema = [];
"""


def build_rayfin_empty_shared_index_ts() -> str:
    return """export type UniversalAppSchema = Record<string, never>;
"""
