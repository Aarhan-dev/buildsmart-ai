import { Project } from '../types';
import api from './api';

export const projectService = {
  // Legacy localStorage support
  getAll(): Project[] {
    const raw = localStorage.getItem('buildsmart_projects');
    return raw ? JSON.parse(raw) : [];
  },

  // Legacy localStorage support
  saveAll(projects: Project[]) {
    localStorage.setItem('buildsmart_projects', JSON.stringify(projects));
  },

  // Create project through FastAPI backend
  async create(project: {
    project_code: string;
    name: string;
    client: string;
    location: string;
    project_type: string;
    status?: string;
    start_date: string;
    expected_end_date: string;
    budget: number;
    spent?: number;
    planned_progress?: number;
    actual_progress?: number;
    manager_id?: number;
    description?: string;
    cover_image?: string;
  }) {
    const response = await api.post('/projects', {
      project_code: project.project_code,
      name: project.name,
      client: project.client,
      location: project.location,
      project_type: project.project_type,
      status: project.status || 'active',
      start_date: project.start_date,
      expected_end_date: project.expected_end_date,
      budget: project.budget,
      spent: project.spent || 0,
      planned_progress: project.planned_progress || 0,
      actual_progress: project.actual_progress || 0,
      manager_id: project.manager_id,
      description: project.description || '',
      cover_image: project.cover_image || ''
    });

    return response.data;
  },

  // Get projects from FastAPI backend
  async getFromBackend(): Promise<Project[]> {
    const response = await api.get('/projects');
    return response.data;
  },

  // Update project through FastAPI backend
  async update(
    projectId: number | string,
    updates: Partial<{
      name: string;
      client: string;
      location: string;
      project_type: string;
      status: string;
      start_date: string;
      expected_end_date: string;
      budget: number;
      spent: number;
      planned_progress: number;
      actual_progress: number;
      manager_id: number;
      description: string;
      cover_image: string;
    }>
  ) {
    const response = await api.put(`/projects/${projectId}`, updates);
    return response.data;
  },

  // Delete project through FastAPI backend
  async delete(projectId: number | string) {
    const response = await api.delete(`/projects/${projectId}`);
    return response.data;
  },

  // Get project summary
  async getSummary(projectId: number | string) {
    const response = await api.get(`/projects/${projectId}/summary`);
    return response.data;
  }
};