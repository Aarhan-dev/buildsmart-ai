import { Project } from '../types';

export const projectService = {
  getAll(): Project[] {
    const raw = localStorage.getItem('buildsmart_projects');
    return raw ? JSON.parse(raw) : [];
  },
  saveAll(projects: Project[]) {
    localStorage.setItem('buildsmart_projects', JSON.stringify(projects));
  }
};
