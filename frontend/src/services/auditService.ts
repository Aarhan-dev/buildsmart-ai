import api from './api';
import { AuditLogEntry, AuditStats } from '../types';

export interface AuditQueryOptions {
  projectId?: number | string;
  project_id?: number | string;
  module?: string;
  action?: string;
  status?: string;
  search?: string;
  startDate?: string;
  endDate?: string;
  skip?: number;
  limit?: number;
}

export const auditService = {
  async getLogs(options: AuditQueryOptions = {}): Promise<AuditLogEntry[]> {
    try {
      const params: Record<string, any> = {};
      const projId = options.project_id || options.projectId;
      if (projId) params.project_id = projId;
      if (options.module) params.module = options.module;
      if (options.action) params.action = options.action;
      if (options.status) params.status = options.status;
      if (options.search) params.search = options.search;
      if (options.startDate) params.start_date = options.startDate;
      if (options.endDate) params.end_date = options.endDate;
      if (options.skip !== undefined) params.skip = options.skip;
      if (options.limit !== undefined) params.limit = options.limit;

      const res = await api.get('/audit-logs', { params });
      return res.data;
    } catch (err) {
      console.warn('Backend audit logs fetch error, returning fallback:', err);
      return [];
    }
  },

  async list(options: AuditQueryOptions = {}): Promise<{ items: AuditLogEntry[]; total: number }> {
    const items = await this.getLogs(options);
    return { items, total: items.length };
  },

  async getStats(projectId?: number | string): Promise<AuditStats> {
    try {
      const params: Record<string, any> = {};
      if (projectId) params.project_id = projectId;
      const res = await api.get('/audit-logs/stats', { params });
      return res.data;
    } catch (err) {
      return {
        total_activities: 0,
        today_activities: 0,
        critical_actions: 0,
        failed_actions: 0
      };
    }
  },

  async record(entry: {
    action: string;
    module?: string;
    project_id?: number | string;
    entity_type?: string;
    entity_id?: string;
    description: string;
    old_value?: string;
    new_value?: string;
    status?: 'success' | 'warning' | 'failed' | string;
    user_name?: string;
    user_id?: string;
    details?: Record<string, any> | string;
  }): Promise<AuditLogEntry | null> {
    try {
      const payload = {
        action: entry.action,
        module: entry.module || 'General',
        project_id: typeof entry.project_id === 'number' ? entry.project_id : (entry.project_id ? parseInt(entry.project_id.replace(/\D/g, '')) || null : null),
        entity_type: entry.entity_type,
        entity_id: entry.entity_id,
        description: entry.description,
        old_value: entry.old_value,
        new_value: entry.new_value,
        status: entry.status || 'success',
        user_name: entry.user_name,
        details: typeof entry.details === 'object' ? JSON.stringify(entry.details) : (entry.details || '{}')
      };
      const res = await api.post('/audit-logs', payload);
      return res.data;
    } catch (err) {
      console.warn('Backend audit record API error:', err);
      return null;
    }
  }
};
