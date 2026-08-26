import os
from pathlib import Path

def write(filepath, content):
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"Wrote {filepath}")

# 1. vite.config.ts
write("frontend/vite.config.ts", '''
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true
      },
      '/uploads': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true
      }
    }
  }
})
''')

# 2. src/index.css
write("frontend/src/index.css", '''
@import "tailwindcss";

@layer base {
  body {
    @apply bg-slate-950 text-slate-100 antialiased font-sans;
    margin: 0;
    padding: 0;
  }
}

/* Custom scrollbar styling */
::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}
::-webkit-scrollbar-track {
  background: #0f172a;
}
::-webkit-scrollbar-thumb {
  background: #334155;
  border-radius: 3px;
}
::-webkit-scrollbar-thumb:hover {
  background: #475569;
}

@media print {
  body {
    background: white !important;
    color: black !important;
  }
  .no-print {
    display: none !important;
  }
}
''')

# 3. src/types/index.ts
write("frontend/src/types/index.ts", '''
export interface User {
  id: number;
  email: string;
  full_name: string;
  role: 'builder' | 'pm' | 'site_engineer' | 'contractor' | 'worker' | 'admin';
  phone?: string;
  avatar_url?: string;
  is_active: boolean;
  created_at: string;
}

export interface Project {
  id: number;
  project_code: string;
  name: string;
  client: string;
  location: string;
  project_type: string;
  status: 'planning' | 'active' | 'on_hold' | 'delayed' | 'completed';
  start_date: string;
  expected_end_date: string;
  budget: number;
  spent: number;
  planned_progress: number;
  actual_progress: number;
  manager_id?: number;
  description?: string;
  cover_image?: string;
  created_at: string;
  updated_at: string;
}

export interface Task {
  id: number;
  project_id: number;
  name: string;
  description?: string;
  assigned_user_id?: number;
  contractor_id?: number;
  start_date: string;
  deadline: string;
  priority: 'low' | 'medium' | 'high' | 'urgent';
  status: 'not_started' | 'in_progress' | 'completed' | 'delayed';
  completion_percentage: number;
  dependencies?: string;
  notes?: string;
  created_at: string;
  updated_at: string;
}

export interface Milestone {
  id: number;
  project_id: number;
  title: string;
  description?: string;
  target_date: string;
  completed_date?: string;
  status: string;
  order_index: number;
  completion_percentage: number;
}

export interface Material {
  id: number;
  project_id: number;
  name: string;
  category: string;
  quantity: number;
  unit: string;
  min_stock_level: number;
  current_stock: number;
  unit_price: number;
  storage_location: string;
  supplier_id?: number;
  consumption_rate: number;
}

export interface InventoryTransaction {
  id: number;
  material_id: number;
  project_id: number;
  type: 'purchase' | 'consumption' | 'adjustment';
  quantity: number;
  unit_cost: number;
  date: string;
  notes?: string;
  logged_by: string;
  created_at: string;
}

export interface Worker {
  id: number;
  worker_code: string;
  name: string;
  photo?: string;
  role: string;
  contractor_id?: number;
  contact_info?: string;
  joining_date?: string;
  project_id?: number;
  status: 'active' | 'on_leave' | 'inactive';
  is_currently_on_site: boolean;
  safety_violations_count: number;
}

export interface Contractor {
  id: number;
  name: string;
  company: string;
  contact_info: string;
  trade: string;
  contract_value: number;
  payment_status: string;
  rating: number;
}

export interface Vendor {
  id: number;
  name: string;
  company: string;
  contact_person?: string;
  phone?: string;
  email?: string;
  category: string;
  rating: number;
  payment_status: string;
}

export interface Expense {
  id: number;
  project_id: number;
  category: string;
  amount: number;
  date: string;
  vendor_id?: number;
  contractor_id?: number;
  description: string;
  payment_status: 'paid' | 'pending' | 'overdue';
  receipt_url?: string;
  is_anomalous: boolean;
}

export interface DocumentItem {
  id: number;
  project_id: number;
  title: string;
  category: string;
  file_url: string;
  file_type: string;
  file_size: string;
  uploaded_by: string;
  created_at: string;
}

export interface DailyReport {
  id: number;
  project_id: number;
  date: string;
  weather: string;
  workers_count: number;
  work_completed: string;
  materials_used?: string;
  equipment_used?: string;
  problems_encountered?: string;
  safety_notes?: string;
  photos?: string;
  created_by_id?: number;
  created_at: string;
}

export interface Camera {
  id: number;
  project_id: number;
  camera_code: string;
  name: string;
  location: string;
  stream_type: 'mock_feed' | 'uploaded_video' | 'live_webcam' | 'rtsp_stream';
  stream_url?: string;
  status: 'online' | 'offline' | 'error';
  fps: number;
  resolution: string;
}

export interface RestrictedZone {
  id: number;
  camera_id: number;
  zone_name: string;
  polygon_coords: string;
  severity: string;
  is_active: boolean;
}

export interface Incident {
  id: number;
  incident_code: string;
  project_id: number;
  camera_id?: number;
  type: string;
  severity: 'low' | 'medium' | 'high' | 'critical';
  timestamp: string;
  snapshot_url?: string;
  description: string;
  status: 'new' | 'acknowledged' | 'resolved';
  assigned_to: string;
  resolution_notes?: string;
}

export interface AIInsight {
  id: number;
  project_id: number;
  category: string;
  title: string;
  insight_text: string;
  severity: 'info' | 'warning' | 'danger' | 'success';
  metric_impact?: string;
  data_source_meta?: string;
  created_at: string;
}

export interface NotificationItem {
  id: number;
  project_id?: number;
  title: string;
  message: string;
  type: string;
  priority: 'low' | 'medium' | 'high' | 'critical';
  is_read: boolean;
  created_at: string;
}
''')

# 4. src/services/api.ts
write("frontend/src/services/api.ts", '''
import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('buildsmart_token');
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Don't loop redirect if already on login
      if (!window.location.pathname.includes('/login')) {
        localStorage.removeItem('buildsmart_token');
        localStorage.removeItem('buildsmart_user');
      }
    }
    return Promise.reject(error);
  }
);

export default api;
''')

print("Frontend base types and api client generated.")
