import { useCallback, useEffect, useMemo, useState } from 'react';
import { ActivityRail } from './components/ActivityRail';
import { CommandPalette } from './components/CommandPalette';
import { ConfirmModal } from './components/ConfirmModal';
import { ExplorerPane } from './components/ExplorerPane';
import { StatusBar } from './components/StatusBar';
import { TopCommandBar, type WorkbenchViewId } from './components/TopCommandBar';
import {
  api,
  type DesktopUpdateCheckDto,
  type SummaryDto,
  type TableSchemaMeta,
  type WorkspaceConfigDto,
} from './lib/api';
import { ApReconciliationTab } from './tabs/ApReconciliationTab';
import { AuditSqlTab } from './tabs/AuditSqlTab';
import { ImportMapperTab } from './tabs/ImportMapperTab';
import { InventoryBomTab } from './tabs/InventoryBomTab';
import { SimulatorTab } from './tabs/SimulatorTab';
import { TriageTab } from './tabs/TriageTab';
import { safeNumber } from './lib/format';

const ACTION_VERDICTS = new Set([
  'UNMATCHED_PO',
  'SKU_REVIEW_REQUIRED',
  'INVALID_OR_MISSING_ETA',
  'CRITICAL_SHORT_SHIPMENT_EXPOSED',
  'SHORT_AGAINST_PO',
]);

export function App() {
  const [activeView, setActiveView] = useState<WorkbenchViewId>('triage');
  const [explorerOpen, setExplorerOpen] = useState(true);
  const [paletteOpen, setPaletteOpen] = useState(false);

  const [config, setConfig] = useState<WorkspaceConfigDto | null>(null);
  const [summary, setSummary] = useState<SummaryDto | null>(null);
  const [tables, setTables] = useState<TableSchemaMeta[]>([]);
  const [schemaName, setSchemaName] = useState('tonoplast');
  const [triageRows, setTriageRows] = useState<Record<string, unknown>[]>([]);
  const [bomRows, setBomRows] = useState<Record<string, unknown>[]>([]);
  const [inventoryRows, setInventoryRows] = useState<Record<string, unknown>[]>([]);
  const [apRows, setApRows] = useState<Record<string, unknown>[]>([]);
  const [apSummary, setApSummary] = useState<Record<string, unknown>>({});
  const [auditMeta, setAuditMeta] = useState<{ chainValid: boolean; count: number }>({
    chainValid: true,
    count: 0,
  });

  const [sqlPresetQuery, setSqlPresetQuery] = useState<string | undefined>(undefined);
  const [importTargetTable, setImportTargetTable] = useState<string | undefined>(undefined);
  const [triageVerdictFilter, setTriageVerdictFilter] = useState<string>('ALL');

  const [updateInfo, setUpdateInfo] = useState<DesktopUpdateCheckDto | null>(null);
  const [updateMsg, setUpdateMsg] = useState<string | null>(null);
  const [initialLoading, setInitialLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [confirmState, setConfirmState] = useState<{
    title: string;
    message: string;
    confirmLabel: string;
    danger: boolean;
    onConfirm: () => Promise<void>;
  } | null>(null);

  const refreshAll = useCallback(async () => {
    setErrorBanner(null);
    try {
      const [cfgRes, sumRes, triRes, invRes, bomRes, apRes, schRes, audRes] = await Promise.all([
        api.getWorkspaceConfig(),
        api.getSummary(),
        api.getTriage(),
        api.getInventory(),
        api.getStarvation(),
        api.getApDiscrepancies(),
        api.getSchemas(),
        api.getAudit(),
      ]);
      setConfig(cfgRes);
      setSummary(sumRes);
      setTriageRows(triRes.items);
      setInventoryRows(invRes.items);
      setBomRows(bomRes.items);
      setApRows(apRes.items);
      setApSummary(apRes.summary);
      setTables(schRes.tables);
      setSchemaName(schRes.schema || 'tonoplast');
      setAuditMeta({ chainValid: audRes.chain_valid, count: audRes.count });
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : 'Failed to load workspace analytics.');
    } finally {
      setInitialLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setPaletteOpen((prev) => !prev);
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'b') {
        e.preventDefault();
        setExplorerOpen((prev) => !prev);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  const runAction = async (fn: () => Promise<unknown>) => {
    setBusy(true);
    setErrorBanner(null);
    try {
      await fn();
      await refreshAll();
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : 'Action failed.');
    } finally {
      setBusy(false);
    }
  };

  const handleCheckUpdate = async () => {
    setUpdateMsg('Checking GitHub Releases...');
    try {
      const res = await api.checkDesktopUpdate();
      setUpdateInfo(res);
      if (res.status === 'offline') {
        setUpdateMsg('Offline — update check skipped.');
      } else if (!res.update_available) {
        setUpdateMsg(`Up to date (v${res.current_version}).`);
      } else {
        setUpdateMsg(`Update available: v${res.latest_version}`);
      }
    } catch (err) {
      setUpdateMsg(err instanceof Error ? err.message : 'Update check failed.');
    }
  };

  const handleApplyUpdate = async () => {
    if (!updateInfo?.update_available) return;
    setBusy(true);
    setUpdateMsg(`Downloading & verifying v${updateInfo.latest_version}...`);
    try {
      const res = await api.applyDesktopUpdate();
      setUpdateMsg(
        res.status === 'launching'
          ? `Installing v${res.latest_version} (SHA-256 verified)...`
          : `Already up to date (v${res.current_version}).`,
      );
    } catch (err) {
      setUpdateMsg(err instanceof Error ? err.message : 'Update failed.');
    } finally {
      setBusy(false);
    }
  };

  const totalWorkspaceRows = useMemo(() => {
    const counts = summary?.telemetry?.table_row_counts || {};
    const userTables = [
      'ASN_LINES_RAW',
      'PURCHASE_ORDER_LINES',
      'ITEM_MASTER',
      'BILL_OF_MATERIALS',
      'PRODUCTION_SCHEDULES',
      'WAREHOUSE_INVENTORY_LEDGER',
      'SUPPLIER_MASTER',
      'SUPPLIER_INVOICES',
      'SUPPLIER_CATALOG_CROSS_REF',
    ];
    return userTables.reduce((acc, tbl) => acc + safeNumber(counts[tbl]), 0);
  }, [summary]);

  const requestLoadDemo = async () => {
    if (totalWorkspaceRows === 0) {
      await runAction(() => api.loadDemo());
      return;
    }
    setConfirmState({
      title: 'Load Sample Demo Dataset',
      message: `This workspace currently has ${totalWorkspaceRows.toLocaleString()} row(s) loaded. Loading the sample plant dataset will replace existing tables in this workspace.`,
      confirmLabel: 'Replace & Load Demo',
      danger: false,
      onConfirm: async () => {
        setConfirmState(null);
        await runAction(() => api.loadDemo());
      },
    });
  };

  const requestResetApprovals = async () => {
    setConfirmState({
      title: 'Reset Manual Planner Approvals',
      message:
        'Reset all signed planner SKU/quantity/ETA overrides back to raw harmonized values and record a rollback event in the audit ledger?',
      confirmLabel: 'Reset Approvals',
      danger: true,
      onConfirm: async () => {
        setConfirmState(null);
        await runAction(() => api.resetOverrides());
      },
    });
  };

  const requestClearWorkspace = async () => {
    setConfirmState({
      title: 'Clear All Workspace Tables',
      message:
        'Permanently delete all uploaded POs, inventory counts, ASNs, BOMs, invoices, and overrides in this active workspace? This cannot be undone.',
      confirmLabel: 'Clear Workspace',
      danger: true,
      onConfirm: async () => {
        setConfirmState(null);
        await runAction(() => api.clearWorkspace());
      },
    });
  };

  const actionRequiredCount = useMemo(
    () => triageRows.filter((r) => ACTION_VERDICTS.has(String(r.operational_verdict || ''))).length,
    [triageRows],
  );

  const apFlaggedCount = safeNumber(apSummary.flagged_invoice_count);

  return (
    <div className="h-screen w-screen overflow-hidden flex flex-col bg-chrome text-ink">
      <TopCommandBar
        config={config}
        summary={summary}
        activeView={activeView}
        explorerOpen={explorerOpen}
        triageCount={triageRows.length}
        actionRequiredCount={actionRequiredCount}
        busy={busy}
        updateInfo={updateInfo}
        updateMsg={updateMsg}
        onSelectView={setActiveView}
        onToggleExplorer={() => setExplorerOpen((prev) => !prev)}
        onOpenPalette={() => setPaletteOpen(true)}
        onRefresh={refreshAll}
        onLoadDemo={requestLoadDemo}
        onResetApprovals={requestResetApprovals}
        onClearWorkspace={requestClearWorkspace}
        onSwitchWorkspace={(name, create) => runAction(() => api.switchWorkspace(name, create))}
        onCheckUpdate={handleCheckUpdate}
        onApplyUpdate={handleApplyUpdate}
      />

      {errorBanner && (
        <div
          role="alert"
          className="shrink-0 border-b border-danger/35 bg-danger-soft px-3 py-1.5 text-xs font-medium text-danger flex items-center justify-between"
        >
          <span>{errorBanner}</span>
          <button type="button" onClick={() => setErrorBanner(null)} className="underline text-[11px]">
            Dismiss
          </button>
        </div>
      )}

      <div className="flex-1 min-h-0 flex overflow-hidden">
        <ActivityRail
          activeView={activeView}
          explorerOpen={explorerOpen}
          actionRequiredCount={actionRequiredCount}
          apFlaggedCount={apFlaggedCount}
          onSelectView={setActiveView}
          onToggleExplorer={() => setExplorerOpen((prev) => !prev)}
        />

        {explorerOpen && (
          <ExplorerPane
            schemaName={schemaName}
            tables={tables}
            summary={summary}
            triageRows={triageRows}
            apRows={apRows}
            bomRows={bomRows}
            inventoryRows={inventoryRows}
            activeView={activeView}
            onSelectView={setActiveView}
            onInspectSql={(sql) => {
              setSqlPresetQuery(sql);
              setActiveView('audit');
            }}
            onImportTable={(tableName) => {
              setImportTargetTable(tableName);
              setActiveView('import');
            }}
            onFilterVerdict={(verdict) => {
              setTriageVerdictFilter(verdict);
              setActiveView('triage');
            }}
          />
        )}

        <main className="flex-1 min-w-0 min-h-0 bg-surface flex flex-col overflow-hidden">
          {initialLoading ? (
            <div className="flex-1 flex items-center justify-center bg-ivory text-xs font-mono text-moss">
              Loading workspace reconciliation tables...
            </div>
          ) : (
            <>
              {activeView === 'triage' && (
                <TriageTab
                  config={config}
                  summary={summary}
                  triageRows={triageRows}
                  externalVerdict={triageVerdictFilter}
                  onVerdictChange={setTriageVerdictFilter}
                  onGoImport={(tableName) => {
                    if (tableName) setImportTargetTable(tableName);
                    setActiveView('import');
                  }}
                  onLoadDemo={requestLoadDemo}
                  onRefresh={refreshAll}
                />
              )}
              {activeView === 'ap' && (
                <ApReconciliationTab
                  config={config}
                  apRows={apRows}
                  apSummary={apSummary}
                  onGoImport={() => {
                    setImportTargetTable('SUPPLIER_INVOICES');
                    setActiveView('import');
                  }}
                  onLoadDemo={requestLoadDemo}
                />
              )}
              {activeView === 'inventory' && (
                <InventoryBomTab
                  config={config}
                  bomRows={bomRows}
                  inventoryRows={inventoryRows}
                  onGoImport={() => setActiveView('import')}
                />
              )}
              {activeView === 'simulate' && <SimulatorTab config={config} />}
              {activeView === 'import' && (
                <ImportMapperTab
                  onRefresh={refreshAll}
                  initialTable={importTargetTable}
                  tableRowCounts={summary?.telemetry?.table_row_counts}
                />
              )}
              {activeView === 'audit' && (
                <AuditSqlTab summary={summary} externalSql={sqlPresetQuery} />
              )}
            </>
          )}
        </main>
      </div>

      <StatusBar
        config={config}
        summary={summary}
        auditCount={auditMeta.count}
        chainValid={auditMeta.chainValid}
      />

      <CommandPalette
        open={paletteOpen}
        schemaName={schemaName}
        tables={tables}
        onClose={() => setPaletteOpen(false)}
        onSelectView={setActiveView}
        onInspectSql={(sql) => {
          setSqlPresetQuery(sql);
          setActiveView('audit');
        }}
        onImportTable={(tableName) => {
          setImportTargetTable(tableName);
          setActiveView('import');
        }}
        onLoadDemo={requestLoadDemo}
        onResetApprovals={requestResetApprovals}
        onToggleExplorer={() => setExplorerOpen((prev) => !prev)}
      />

      <ConfirmModal
        open={confirmState !== null}
        title={confirmState?.title || ''}
        message={confirmState?.message || ''}
        confirmLabel={confirmState?.confirmLabel || 'Confirm'}
        danger={confirmState?.danger ?? false}
        busy={busy}
        onConfirm={() => {
          if (confirmState) void confirmState.onConfirm();
        }}
        onCancel={() => setConfirmState(null)}
      />
    </div>
  );
}

export default App;
