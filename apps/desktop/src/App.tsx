import { isTauri } from '@tauri-apps/api/core';
import { useCallback, useEffect, useRef, useState } from 'react';
import type { ChangeEvent } from 'react';
import {
  deleteRole,
  exportRoleVersion,
  importMarkdown,
  listRoles,
  readRole,
  readRoleVersion,
  renameRole,
  saveRoleVersion,
} from './roles';
import type { Role, RoleSummary, RoleVersion } from './roles';

interface Editor {
  role: Role;
  selected: RoleVersion;
  draft: string;
  name: string;
}

function openEditor(role: Role): Editor {
  return { role, selected: role.latest, draft: role.latest.content, name: role.summary.name };
}

export function App() {
  const desktop = isTauri();
  const [roles, setRoles] = useState<RoleSummary[]>([]);
  const [editor, setEditor] = useState<Editor>();
  const [loadingLibrary, setLoadingLibrary] = useState(desktop);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const contentDirty = !!editor && editor.draft !== editor.role.latest.content;
  const nameDirty = !!editor && editor.name.trim() !== editor.role.summary.name;
  const unsaved = contentDirty || nameDirty;
  const editing = !!editor && editor.selected.number === editor.role.latest.number;
  const disabled = busy || loadingLibrary || !desktop;

  const run = useCallback(async (action: () => Promise<void>) => {
    setBusy(true);
    setNotice('');
    setError('');
    try {
      await action();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : String(reason));
    } finally {
      setBusy(false);
    }
  }, []);

  const editorRef = useRef(editor);
  editorRef.current = editor;

  const loadLibrary = useCallback(async () => {
    setLoadingLibrary(true);
    try {
      await run(async () => {
        const items = await listRoles();
        setRoles(items);
        const currentId = editorRef.current?.role.summary.id;
        const target = items.find(item => item.id === currentId) ?? items[0];
        setEditor(target ? openEditor(await readRole(target.id)) : undefined);
      });
    } finally {
      setLoadingLibrary(false);
    }
  }, [run]);

  useEffect(() => {
    if (desktop) void loadLibrary();
  }, [desktop, loadLibrary]);

  useEffect(() => {
    if (!unsaved) return;
    function warn(event: BeforeUnloadEvent) {
      event.preventDefault();
      event.returnValue = true;
    }
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [unsaved]);

  function canReplaceDraft() {
    return !unsaved || window.confirm('放弃当前未保存的修改？');
  }

  function handleImport(event: ChangeEvent<HTMLInputElement>) {
    const file = event.currentTarget.files?.[0];
    event.currentTarget.value = '';
    if (!file || !canReplaceDraft()) return;

    void run(async () => {
      const role = await importMarkdown(file);
      setRoles(items => [role.summary, ...items]);
      setEditor(openEditor(role));
      setNotice('已导入并保存为版本 1。');
    });
  }

  function handleOpen(id: number) {
    if (!canReplaceDraft()) return;
    void run(async () => setEditor(openEditor(await readRole(id))));
  }

  function handleSelectVersion(event: ChangeEvent<HTMLSelectElement>) {
    if (!editor) return;
    const number = Number(event.currentTarget.value);
    if (!Number.isInteger(number) || number === editor.selected.number) return;
    if (contentDirty && !window.confirm('放弃当前未保存的修改？')) return;
    const { role } = editor;
    const discardDraft = contentDirty;
    void run(async () => {
      const selected = number === role.latest.number
        ? role.latest
        : await readRoleVersion(role.summary.id, number);
      setEditor(current => {
        if (!current || current.role.summary.id !== role.summary.id) return current;
        return {
          ...current,
          selected,
          draft: discardDraft ? current.role.latest.content : current.draft,
        };
      });
    });
  }

  function handleRename() {
    if (!editor || !nameDirty) return;
    const { role, name } = editor;
    void run(async () => {
      const renamed = await renameRole(role.summary.id, name);
      setRoles(items => items.map(item => item.id === renamed.summary.id ? renamed.summary : item));
      setEditor(current => current && current.role.summary.id === renamed.summary.id
        ? { ...current, role: { ...current.role, summary: renamed.summary }, name: renamed.summary.name }
        : current);
      setNotice('名称已保存。');
    });
  }

  function handleDelete() {
    if (!editor) return;
    const { role } = editor;
    if (!window.confirm(`删除角色「${role.summary.name}」及其全部版本？`)) return;
    void run(async () => {
      await deleteRole(role.summary.id);
      const items = await listRoles();
      setRoles(items);
      const next = items.find(item => item.id !== role.summary.id) ?? items[0];
      setEditor(next ? openEditor(await readRole(next.id)) : undefined);
      setNotice('角色已删除。');
    });
  }

  function handleSave() {
    if (!editor || !editing || !contentDirty) return;
    const { role, draft } = editor;
    void run(async () => {
      const saved = await saveRoleVersion(role.summary.id, role.latest.number, draft);
      setEditor(current => {
        const next = openEditor(saved);
        return { ...next, name: current?.name ?? next.name };
      });
      setNotice('新版本已保存。');
    });
  }

  function handleExport() {
    if (!editor) return;
    void run(async () => {
      const exported = await exportRoleVersion(editor.role.summary.id, editor.selected.number);
      if (exported) setNotice('Markdown 已导出。');
    });
  }

  return (
    <div className="layout">
      <aside>
        <h1>Prompt Squad</h1>
        <label className="import">
          导入 Markdown
          <input type="file" accept=".md,.markdown" disabled={disabled} onChange={handleImport} />
        </label>
        <nav aria-label="角色">
          {roles.map(({ id, name }) => (
            <button
              key={id}
              disabled={disabled || id === editor?.role.summary.id}
              aria-current={id === editor?.role.summary.id ? 'true' : undefined}
              onClick={() => handleOpen(id)}
            >
              {name}
            </button>
          ))}
        </nav>
      </aside>

      <main>
        {editor ? (
          <>
            <div className="actions">
              <input
                className="text"
                aria-label="角色名称"
                value={editor.name}
                disabled={disabled}
                onChange={event => setEditor({ ...editor, name: event.target.value })}
              />
              <button disabled={disabled || !nameDirty} onClick={handleRename}>保存名称</button>
              <button disabled={disabled} onClick={handleDelete}>删除角色</button>
            </div>
            <div className="actions">
              <select
                aria-label="版本"
                value={editor.selected.number}
                disabled={disabled}
                onChange={handleSelectVersion}
              >
                {editor.role.versionNumbers.map(number => (
                  <option key={number} value={number}>版本 {number}</option>
                ))}
              </select>
              <button disabled={disabled} onClick={handleExport}>导出此版本</button>
              <button className="primary" disabled={disabled || !editing || !contentDirty || editor.draft.trim() === ''} onClick={handleSave}>
                保存新版本
              </button>
              {error && (
                <button disabled={disabled} onClick={() => handleOpen(editor.role.summary.id)}>
                  重新读取角色
                </button>
              )}
            </div>
            <textarea
              aria-label="Markdown 内容"
              spellCheck={false}
              disabled={disabled}
              readOnly={!editing}
              value={editing ? editor.draft : editor.selected.content}
              onChange={event => setEditor({ ...editor, draft: event.target.value })}
            />
            {contentDirty && <small>有未保存的修改。导出使用已保存的版本。</small>}
          </>
        ) : (
          <>
            {!desktop && <p>网页预览没有本地角色库。在仓库根目录运行 pnpm dev 打开桌面应用。</p>}
            {loadingLibrary && <p>正在读取角色…</p>}
            {desktop && !loadingLibrary && !error && <p>导入一份 Markdown 提示词开始编辑。</p>}
            {desktop && error && <button disabled={disabled} onClick={() => void loadLibrary()}>重新读取</button>}
          </>
        )}
        {error && <p role="alert">{error}</p>}
        {notice && <p role="status">{notice}</p>}
      </main>
    </div>
  );
}
