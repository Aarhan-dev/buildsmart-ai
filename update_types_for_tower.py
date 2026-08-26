with open("frontend/src/types/index.ts", "r") as f:
    code = f.read()

# Enhance Tower interface
code = code.replace(
    """export interface Tower {
  basement_floors?: number;
  podium_floors?: number;
  ground_floor?: boolean;
  notes?: string;""",
    """export interface Tower {
  basement_floors?: number;
  podium_floors?: number;
  ground_floor?: boolean;
  parking_capacity?: number;
  description?: string;
  notes?: string;"""
)

# Enhance Floor interface
code = code.replace(
    """export interface Floor {
  notes?: string;
  id: string;
  tower_id: string;
  floor_number: number; // e.g. 1, 2, 3...
  floor_name?: string; // e.g. "1st Floor", "Podium", "Terrace"
  floor_type: 'Residential' | 'Commercial' | 'Parking' | 'Amenity' | 'Refuge';""",
    """export interface Floor {
  notes?: string;
  id: string;
  tower_id: string;
  floor_number: number; // e.g. -2, -1, 0, 1, 2, 3...
  floor_name?: string; // e.g. "Basement 2", "Ground Floor", "Podium 1", "Floor 1", "Penthouse Level"
  floor_type: string; // 'Residential' | 'Commercial' | 'Parking' | 'Amenity' | 'Refuge' | 'Service' | 'Penthouse' | 'Terrace' | 'Basement' | 'Podium' | 'Ground' | 'Custom';
  pricing_rate_per_sqft?: number;"""
)

# Enhance Unit interface
code = code.replace(
    """export interface Unit {
  unit_type?: string;
  custom_notes?: string;
  id: string;
  project_id: string;
  tower_id: string;
  floor_id?: string;
  flat_no: string; // e.g. "A-101", "102"
  floor_number: number;
  bhk: string; // 1 BHK, 2 BHK, 3 BHK, 4 BHK, Penthouse, Office, Shop
  carpet_area: number; // in sq.ft
  built_up_area: number;
  super_built_up_area: number;
  facing?: string; // North, East, North-East, West, South
  parking?: string; // 1 Covered, 2 Covered, Open, None
  base_price: number;
  other_charges: number; // PLC, Clubhouse, Parking, GST
  total_price: number;""",
    """export interface Unit {
  unit_type?: string;
  custom_notes?: string;
  id: string;
  project_id: string;
  tower_id: string;
  floor_id?: string;
  flat_no: string; // e.g. "A-101", "102"
  floor_number: number;
  bhk: string; // Studio, 1 BHK, 2 BHK, 3 BHK, 4 BHK, 5 BHK, 6 BHK, Penthouse, Duplex, Triplex, Villa, Commercial, Shop, Office, Custom
  carpet_area: number; // in sq.ft
  built_up_area: number;
  super_built_up_area: number;
  rate_per_sqft?: number;
  pricing_area_basis?: 'carpet' | 'super_built_up' | 'custom';
  is_manual_price?: boolean;
  facing?: string; // North, East, North-East, West, South, etc.
  parking?: string; // 1 Covered, 2 Covered, Open, None, etc.
  base_price: number;
  other_charges: number; // PLC, Clubhouse, Parking, GST
  total_price: number;"""
)

with open("frontend/src/types/index.ts", "w") as f:
    f.write(code)

print("types/index.ts enhanced for comprehensive tower and unit calculations.")
