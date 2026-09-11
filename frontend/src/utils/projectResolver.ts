import { Project } from '../types';
import { projectService } from '../services/projectService';

/**
 * Resolves a frontend workspace Project to its corresponding backend integer ID.
 * 
 * 1. Checks if project.backend_project_id is already populated.
 * 2. Fetches existing backend projects and matches by project_code or name (case-insensitive).
 * 3. If no match is found on the backend, safely creates the matching backend project.
 * 4. If creation returns an existing project conflict, re-fetches to extract the ID.
 * 5. Updates the frontend project via updateProject() to persist backend_project_id.
 * 6. Returns the numeric backend ID or null if backend is unreachable.
 */
export async function resolveBackendProjectId(
  project: Project,
  updateProject?: (id: string, updates: Partial<Project>) => void
): Promise<number | null> {
  if (!project) return null;

  // 1. Return immediately if already cached/stored
  if (typeof project.backend_project_id === 'number' && project.backend_project_id > 0) {
    return project.backend_project_id;
  }

  const projectCode = (project.project_code || 'SVH-PUN-001').trim();
  const projectName = (project.name || 'SkyVista Heights').trim();

  try {
    // 2. Fetch backend projects and match by project_code or name
    const backendProjects = await projectService.getFromBackend();
    if (Array.isArray(backendProjects)) {
      const matched = backendProjects.find(
        (bp: any) =>
          (bp.project_code && bp.project_code.trim().toLowerCase() === projectCode.toLowerCase()) ||
          (bp.name && bp.name.trim().toLowerCase() === projectName.toLowerCase())
      );

      if (matched && matched.id) {
        const backendId = Number(matched.id);
        if (updateProject) {
          updateProject(project.id, { backend_project_id: backendId });
        }
        return backendId;
      }
    }

    // 3. If not found in backend, attempt to create the matching backend project
    try {
      const createdBackend = await projectService.create({
        project_code: projectCode,
        name: projectName,
        client: projectName,
        location: project.location || project.city || 'Baner, Pune',
        project_type: project.project_type || 'Residential',
        start_date: project.start_date || '2026-09-01',
        expected_end_date: project.expected_end_date || '2029-08-31',
        budget: project.budget || 850000000,
        description: project.description || '',
        cover_image: project.cover_image || ''
      });

      if (createdBackend && createdBackend.id) {
        const backendId = Number(createdBackend.id);
        if (updateProject) {
          updateProject(project.id, { backend_project_id: backendId });
        }
        return backendId;
      }
    } catch (createErr: any) {
      // If creation failed because project already exists on backend, re-fetch list to find it
      const retryList = await projectService.getFromBackend();
      if (Array.isArray(retryList)) {
        const matched = retryList.find(
          (bp: any) =>
            (bp.project_code && bp.project_code.trim().toLowerCase() === projectCode.toLowerCase()) ||
            (bp.name && bp.name.trim().toLowerCase() === projectName.toLowerCase())
        );

        if (matched && matched.id) {
          const backendId = Number(matched.id);
          if (updateProject) {
            updateProject(project.id, { backend_project_id: backendId });
          }
          return backendId;
        }
      }
    }
  } catch (err) {
    console.error('[projectResolver] Failed to resolve or sync project with backend:', err);
  }

  return null;
}
