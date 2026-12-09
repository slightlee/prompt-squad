import { invoke } from '@tauri-apps/api/core';

export interface RoleSummary {
  id: number;
  name: string;
}

export interface RoleVersion {
  number: number;
  content: string;
}

export interface Role {
  summary: RoleSummary;
  latest: RoleVersion;
  versionNumbers: number[];
}

const MAX_MARKDOWN_BYTES = 1024 * 1024;

export function listRoles() {
  return invoke<RoleSummary[]>('list_roles');
}

export function readRole(id: number) {
  return invoke<Role>('read_role', { id });
}

export function readRoleVersion(id: number, number: number) {
  return invoke<RoleVersion>('read_role_version', { id, number });
}

export async function importMarkdown(file: File) {
  if (!/\.(md|markdown)$/i.test(file.name)) {
    throw new Error('请选择 .md 或 .markdown 文件。');
  }
  if (file.size > MAX_MARKDOWN_BYTES) {
    throw new Error('Markdown 文件不能超过 1 MiB。');
  }

  const bytes = await file.arrayBuffer();
  let content: string;
  try {
    content = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(bytes);
  } catch {
    throw new Error('请选择以 UTF-8 编码保存的 Markdown 文件。');
  }
  if (content.trim() === '') {
    throw new Error('Markdown 内容不能为空。');
  }
  const name = file.name.replace(/\.(md|markdown)$/i, '');
  return invoke<Role>('import_role', { name, content });
}

export function renameRole(id: number, name: string) {
  return invoke<Role>('rename_role', { id, name });
}

export function deleteRole(id: number) {
  return invoke<void>('delete_role', { id });
}

export function saveRoleVersion(id: number, expected: number, content: string) {
  return invoke<Role>('save_version', { id, expected, content });
}

export function exportRoleVersion(id: number, number: number) {
  return invoke<boolean>('export_version', { id, number });
}
