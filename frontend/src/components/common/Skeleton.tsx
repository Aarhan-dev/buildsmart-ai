import React from 'react';

export const SkeletonText: React.FC<{ className?: string; width?: string; height?: string }> = ({ 
  className = '', 
  width = 'w-full', 
  height = 'h-4' 
}) => {
  return (
    <div className={`animate-pulse rounded-lg bg-slate-800/80 ${width} ${height} ${className}`} />
  );
};

export const SkeletonCard: React.FC<{ className?: string }> = ({ className = '' }) => {
  return (
    <div className={`p-5 rounded-2xl bg-slate-900/90 border border-slate-800 animate-pulse space-y-3 ${className}`}>
      <div className="flex items-center justify-between">
        <SkeletonText width="w-28" height="h-3.5" />
        <div className="h-8 w-8 rounded-xl bg-slate-800" />
      </div>
      <SkeletonText width="w-36" height="h-7" />
      <div className="flex items-center gap-2 pt-1">
        <SkeletonText width="w-20" height="h-3" />
        <SkeletonText width="w-16" height="h-3" />
      </div>
    </div>
  );
};

export const SkeletonChart: React.FC<{ className?: string; height?: string }> = ({ 
  className = '', 
  height = 'h-64' 
}) => {
  return (
    <div className={`p-5 rounded-3xl bg-slate-900/90 border border-slate-800 animate-pulse space-y-4 ${className}`}>
      <div className="flex items-center justify-between pb-3 border-b border-slate-800/80">
        <div className="space-y-1.5">
          <SkeletonText width="w-48" height="h-4" />
          <SkeletonText width="w-64" height="h-3" />
        </div>
        <SkeletonText width="w-20" height="h-4" />
      </div>
      <div className={`w-full rounded-2xl bg-slate-950/60 flex items-center justify-center ${height}`}>
        <div className="h-10 w-10 rounded-full border-2 border-slate-800 border-t-amber-500/60 animate-spin" />
      </div>
    </div>
  );
};

export const SkeletonTable: React.FC<{ rows?: number; cols?: number; className?: string }> = ({ 
  rows = 5, 
  cols = 5, 
  className = '' 
}) => {
  return (
    <div className={`p-5 rounded-3xl bg-slate-900 border border-slate-800 animate-pulse space-y-3 ${className}`}>
      <div className="flex items-center justify-between pb-3 border-b border-slate-800">
        <SkeletonText width="w-40" height="h-5" />
        <SkeletonText width="w-24" height="h-8" />
      </div>
      <div className="space-y-2">
        {Array.from({ length: rows }).map((_, r) => (
          <div key={r} className="flex items-center justify-between py-3 border-b border-slate-800/50 gap-4">
            {Array.from({ length: cols }).map((_, c) => (
              <SkeletonText key={c} width={c === 0 ? 'w-24' : c === 1 ? 'w-48' : 'w-20'} height="h-3.5" />
            ))}
          </div>
        ))}
      </div>
    </div>
  );
};

export const DashboardSkeleton: React.FC = () => {
  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto animate-fade-in">
      {/* Top Banner Skeleton */}
      <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-6 animate-pulse flex items-center justify-between">
        <div className="space-y-2">
          <SkeletonText width="w-32" height="h-4" />
          <SkeletonText width="w-64" height="h-6" />
          <SkeletonText width="w-80" height="h-3" />
        </div>
        <div className="flex gap-2">
          <div className="h-9 w-28 rounded-xl bg-slate-800" />
          <div className="h-9 w-28 rounded-xl bg-slate-800" />
        </div>
      </div>

      {/* KPI Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <SkeletonCard />
        <SkeletonCard />
        <SkeletonCard />
        <SkeletonCard />
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <SkeletonChart className="lg:col-span-2" />
        <SkeletonChart />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SkeletonChart height="h-52" />
        <SkeletonChart height="h-52" />
      </div>
    </div>
  );
};
