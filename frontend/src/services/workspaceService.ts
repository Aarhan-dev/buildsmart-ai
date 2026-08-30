import api from './api';

export interface WorkspaceData {
  [key: string]: any;
}

export const workspaceService = {
  async load(): Promise<WorkspaceData> {
    const res = await api.get('/workspace');
    return res.data?.data ?? {};
  },

  async save(data: WorkspaceData) {
    const res = await api.put('/workspace', { data });
    return res.data;
  },
};
