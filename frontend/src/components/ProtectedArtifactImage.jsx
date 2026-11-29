import React, { useEffect, useState } from 'react';
import { apiClient } from '../services/api';

export default function ProtectedArtifactImage({
  src,
  alt,
  className,
  style,
}) {
  const [artifact, setArtifact] = useState(null);

  useEffect(() => {
    let active = true;
    let loadedUrl = '';
    if (!src) return undefined;

    const requestUrl =
      typeof src === 'string' && src.startsWith('/api/v1/')
        ? src.slice('/api/v1'.length)
        : src;
    apiClient
      .get(requestUrl, { responseType: 'blob', timeout: 60000 })
      .then((response) => {
        loadedUrl = URL.createObjectURL(response.data);
        if (active) {
          setArtifact({ src, objectUrl: loadedUrl, failed: false });
        } else {
          URL.revokeObjectURL(loadedUrl);
        }
      })
      .catch(() => {
        if (active) setArtifact({ src, objectUrl: '', failed: true });
      });

    return () => {
      active = false;
      if (loadedUrl) URL.revokeObjectURL(loadedUrl);
    };
  }, [src]);

  if (!src) return null;
  const currentArtifact = artifact?.src === src ? artifact : null;
  if (currentArtifact?.failed) {
    return (
      <div
        className={`flex items-center justify-center bg-slate-100 text-xs text-slate-500 ${className || ''}`}
        role="img"
        aria-label={`${alt || 'Stored image'} unavailable`}
      >
        Stored image unavailable
      </div>
    );
  }
  if (!currentArtifact?.objectUrl) {
    return (
      <div
        className={`animate-pulse bg-slate-100 ${className || ''}`}
        aria-label={`Loading ${alt || 'stored image'}`}
      />
    );
  }

  return (
    <img
      src={currentArtifact.objectUrl}
      alt={alt || 'Stored analysis artifact'}
      className={className}
      style={style}
    />
  );
}
