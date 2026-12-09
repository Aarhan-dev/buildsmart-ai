import React, { useEffect, useState } from 'react';
import { CloudOff, Loader2, RefreshCw } from 'lucide-react';
import { subscribeConnectionState, ConnectionState } from '../../services/api';

/**
 * Thin top banner shown only while a request is unusually slow (typically the backend
 * waking up after inactivity) or when the workspace failed to sync.
 */
export const ConnectionStatusBanner: React.FC<{
  syncError?: string | null;
  onRetry?: () => void;
}> = ({ syncError, onRetry }) => {
  const [state, setState] = useState<ConnectionState>('ok');

  useEffect(() => subscribeConnectionState(setState), []);

  if (state === 'slow') {
    return (
      <div
        role="status"
        aria-live="polite"
        className="w-full bg-amber-500/10 border-b border-amber-500/30 text-amber-200 text-xs px-4 py-2 flex items-center justify-center gap-2 text-center"
      >
        <Loader2 className="h-3.5 w-3.5 animate-spin shrink-0" aria-hidden="true" />
        <span>Connecting to the server… after a period of inactivity this can take up to a minute.</span>
      </div>
    );
  }

  if (syncError) {
    return (
      <div
        role="alert"
        className="w-full bg-rose-500/10 border-b border-rose-500/30 text-rose-300 text-xs px-4 py-2 flex flex-wrap items-center justify-center gap-2 text-center"
      >
        <CloudOff className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span>{syncError} Changes made now may not be saved.</span>
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-rose-500/20 hover:bg-rose-500/30 font-semibold text-rose-200"
          >
            <RefreshCw className="h-3 w-3" aria-hidden="true" /> Retry
          </button>
        )}
      </div>
    );
  }

  return null;
};
