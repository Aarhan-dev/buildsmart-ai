# 1. Update types/index.ts
with open("frontend/src/types/index.ts", "r") as f:
    types = f.read()

types += '''
export interface User {
  id: number | string;
  email: string;
  full_name: string;
  role: string;
  phone?: string;
  avatar_url?: string;
  is_active: boolean;
  created_at: string;
}
'''

types = types.replace(
    'status: \'online\' | \'offline\' | \'error\';',
    'status: \'online\' | \'offline\' | \'error\';\n  stream_type?: string;\n  fps?: number;\n  resolution?: string;'
)

with open("frontend/src/types/index.ts", "w") as f:
    f.write(types)

# 2. Fix ZoneEditorModal.tsx
with open("frontend/src/components/ai/ZoneEditorModal.tsx", "r") as f:
    zem = f.read()

zem = zem.replace('api.post(`/ai-monitoring/cameras/${camera.id}/zones`', 'api.post(`/ai-monitoring/cameras/${String(camera.id)}/zones`')

with open("frontend/src/components/ai/ZoneEditorModal.tsx", "w") as f:
    f.write(zem)

print("Final types updated.")
